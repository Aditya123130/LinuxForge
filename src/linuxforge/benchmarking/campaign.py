"""Benchmark campaigns (BENCH-01...08, BM-01...10, EVD-008, CLI-12).

A campaign repeats one fixed target through the normal runner (so every trial is a real, verifiable
run) or, for BENCH-08, renders the report of one bundle. The method follows docs/test-strategy.md §5:

* 3 warm-ups (run and recorded, never summarised) and N measured trials (30 by default);
* ``time.monotonic_ns()`` for every elapsed time; UTC wall clock only for labels;
* every trial is kept in ``trials.csv`` - warm-ups, failures and the reason of each failure;
* the summary covers measured PASS trials: n, median, min, max and P95 (nearest rank); P99 is
  refused for fewer than 100 observations;
* recovery campaigns report confirmation, detection, restoration and cleanup separately; downtime is
  detection + restoration, an observed interval bounded by the probe poll interval (stated);
* CPU is ``getrusage`` user+system time (this process and, separately, its waited-for children);
  memory is the peak RSS ``ru_maxrss`` (KiB on Linux) of each - both stated as such.

Results describe this host and configuration only (BM-10).
"""

from __future__ import annotations

import csv
import hashlib
import importlib.metadata
import io
import itertools
import json
import math
import os
import platform
import resource
import signal
import statistics
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from linuxforge import __version__
from linuxforge.core import catalogue
from linuxforge.core.lifecycle import Runner, RunRecord
from linuxforge.core.registry import OperationRegistry
from linuxforge.core.status import Status
from linuxforge.evidence.provenance import source_revision
from linuxforge.evidence.report import render_campaign_report, render_run_report
from linuxforge.evidence.verify import verify_bundle
from linuxforge.evidence.writer import new_run_id, to_json, utc_now, write_bundle

DEFAULT_TRIALS = 30
DEFAULT_WARMUPS = 3
MAX_TRIALS = 200
MAX_WARMUPS = 10
P99_MIN_N = 100

Kind = Literal["run", "recovery", "report"]


@dataclass(frozen=True)
class BenchSpec:
    id: str
    title: str
    target: str
    kind: Kind
    measures: str


BENCHMARKS: dict[str, BenchSpec] = {
    b.id: b
    for b in (
        BenchSpec("BENCH-01", "Execution overhead", "EXP-001", "run",
                  "full lifecycle wall time of a read-only native experiment, split into the experiment's "
                  "executing phase and LinuxForge overhead (validation, preflight, assertions, evidence, cleanup)"),
        BenchSpec("BENCH-02", "Permission validation and restoration", "FLT-06", "recovery",
                  "mode-000 fault on an owned file: detection by the kernel's access answer, restoration by chmod"),
        BenchSpec("BENCH-03", "Process recovery", "FLT-02", "recovery",
                  "SIGKILL of an owned loopback responder: detection by TCP probe, replacement on the same port"),
        BenchSpec("BENCH-04", "Apache recovery", "FLT-01", "recovery",
                  "stop of the default lab's web service: detection by HTTPS probe, restart, verified HTTPS body"),
        BenchSpec("BENCH-05", "Container recovery", "FLT-10", "recovery",
                  "stop of the run's own lab container: detection by exec probe, start, file checksum verified"),
        BenchSpec("BENCH-06", "File restoration", "FLT-07", "recovery",
                  "modification of an owned file: detection by SHA-256 probe, restoration from a run-owned snapshot"),
        BenchSpec("BENCH-08", "Report generation", "EXP-001", "report",
                  "verify-evidence plus HTML rendering of one existing bundle (no subprocess)"),
    )
}  # fmt: skip
PLANNED_ONLY = {"BENCH-07": "Network detection (needs FLT-08/09, not implemented)"}

METRICS: dict[Kind, tuple[str, ...]] = {
    "run": ("total_ms", "executing_ms", "overhead_ms"),
    "recovery": ("total_ms", "confirmation_ms", "detection_ms", "restoration_ms", "cleanup_ms", "downtime_ms"),
    "report": ("total_ms", "verify_ms", "render_ms", "report_bytes"),
}
RESOURCE_COLUMNS = ("cpu_self_ms", "cpu_children_ms", "maxrss_self_kib", "maxrss_children_kib")


# ---------------------------------------------------------------------------------------- statistics
def percentile_nearest_rank(values: Iterable[float], q: float) -> float:
    """Nearest-rank percentile (q in (0, 1]). P99 needs at least 100 observations (BM-06)."""
    xs = sorted(values)
    if not xs:
        raise ValueError("no observations")
    if not 0 < q <= 1:
        raise ValueError("q must be in (0, 1]")
    if q > 0.95 and len(xs) < P99_MIN_N:
        raise ValueError(f"refusing P{q * 100:g} from {len(xs)} observations (needs >= {P99_MIN_N})")
    return xs[max(1, math.ceil(q * len(xs))) - 1]


def summarise(values: list[float]) -> dict[str, float | int]:
    return {
        "n": len(values),
        "median": statistics.median(values),
        "min": min(values),
        "max": max(values),
        "p95": percentile_nearest_rank(values, 0.95),
    }


# ---------------------------------------------------------------------------------------- environment
def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read(1 << 20)
    except OSError:
        return ""


def environment(backend: str) -> dict[str, Any]:
    """BM-01: OS, hardware, dependency versions and commit. No hostname, user name or address."""
    osr = dict(
        line.split("=", 1) for line in _read("/etc/os-release").splitlines() if "=" in line and not line.startswith("#")
    )
    cpu_model = next(
        (ln.split(":", 1)[1].strip() for ln in _read("/proc/cpuinfo").splitlines() if ln.startswith("model name")), None
    )
    mem_kib = next(
        (int(ln.split()[1]) for ln in _read("/proc/meminfo").splitlines() if ln.startswith("MemTotal:")), None
    )
    u = os.uname()
    deps: dict[str, str | None] = {}
    for name in ("typer", "rich", "pydantic", "PyYAML", "Jinja2"):
        try:
            deps[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            deps[name] = None
    return {
        "os": osr.get("PRETTY_NAME", "").strip('"') or None,
        "kernel_release": u.release,
        "machine": u.machine,
        "wsl": "microsoft" in u.release.lower(),
        "cpu_model": cpu_model,
        "logical_cpus": os.cpu_count(),
        "mem_total_kib": mem_kib,
        "python": f"{platform.python_implementation()} {platform.python_version()}",
        "dependencies": deps,
        "linuxforge": source_revision(),
        "docker": "rootless context (unix:///run/user/<uid>/docker.sock) used" if backend == "docker"
        else "not used by this campaign",
        "redaction": "no hostname, user name or address is recorded",
    }  # fmt: skip


# ---------------------------------------------------------------------------------------- trials
@dataclass
class Trial:
    index: int
    phase: Literal["warmup", "measured"]
    status: str
    run_id: str = ""
    reason: str = ""
    values: dict[str, float] = field(default_factory=dict)


def _rusage() -> tuple[resource.struct_rusage, resource.struct_rusage]:
    return resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)


def _cpu_ms(a: resource.struct_rusage, b: resource.struct_rusage) -> float:
    return ((b.ru_utime - a.ru_utime) + (b.ru_stime - a.ru_stime)) * 1000


def _phase_ms(rec: RunRecord, name: str) -> float | None:
    marks = [p for p in rec.phases if "t" in p]
    for a, b in itertools.pairwise(marks):
        if a["phase"] == name:
            return (float(b["t"]) - float(a["t"])) * 1000
    return None


@contextmanager
def _interrupts_as_keyboard_interrupt() -> Iterator[None]:
    """SIGTERM behaves like SIGINT while a campaign runs, so the campaign is still written (as ERROR).

    Inside a run the runner's own guard takes over and restores this handler afterwards."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return

    def handler(_signum: int, _frame: Any) -> None:
        raise KeyboardInterrupt

    old = signal.signal(signal.SIGTERM, handler)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, old)


def _measure_run(spec: BenchSpec, rec: RunRecord, total_ms: float) -> tuple[dict[str, float], str]:
    vals: dict[str, float] = {"total_ms": total_ms}
    if spec.kind == "run":
        executing = _phase_ms(rec, "EXECUTING")
        if executing is None:
            return vals, "no EXECUTING phase recorded"
        vals |= {"executing_ms": executing, "overhead_ms": total_ms - executing}
        return vals, ""
    t = (rec.recovery or {}).get("timings_seconds") or {}
    missing = [k for k in ("confirmation", "detection", "restoration", "cleanup") if k not in t]
    if missing:
        return vals, f"recovery timings missing: {missing}"
    vals |= {f"{k}_ms": float(t[k]) * 1000 for k in ("confirmation", "detection", "restoration", "cleanup")}
    vals["downtime_ms"] = vals["detection_ms"] + vals["restoration_ms"]
    return vals, ""


@dataclass
class CampaignResult:
    campaign_id: str
    bench_id: str
    status: Status
    path: Path | None
    record: dict[str, Any]
    trials: list[Trial]


def run_campaign(
    bench_id: str,
    registry: OperationRegistry,
    evidence_root: Path,
    *,
    trials: int = DEFAULT_TRIALS,
    warmups: int = DEFAULT_WARMUPS,
    runner_factory: Callable[[Path], Runner] | None = None,
    progress: Callable[[Trial], None] | None = None,
    catalogue_root: Path | None = None,
) -> CampaignResult:
    spec = BENCHMARKS[bench_id]
    if not 1 <= trials <= MAX_TRIALS or not 0 <= warmups <= MAX_WARMUPS:
        raise ValueError(f"trials must be 1..{MAX_TRIALS} and warm-ups 0..{MAX_WARMUPS}")
    loaded = catalogue.load(spec.target, registry, catalogue_root)
    campaign_id = new_run_id()
    bench_root = evidence_root / "benchmarks"
    trial_root = bench_root / f"{campaign_id}-trials"
    runner = (runner_factory or (lambda root: Runner(registry, evidence_root=root)))(trial_root)
    started_at = utc_now()
    t_start = time.monotonic_ns()
    env = environment(loaded.experiment.backend)
    out: list[Trial] = []
    stop: tuple[Status, str] | None = None
    setup: dict[str, Any] = {}

    report_bundle: Path | None = None
    if spec.kind == "report":  # one real bundle, rendered repeatedly
        rec = runner.run(spec.target)
        setup = {"run_id": rec.run_id, "status": rec.status.value, "purpose": "bundle rendered by every trial"}
        if rec.status != Status.PASS or not rec.evidence_path:
            stop = (Status.ERROR, f"setup run of {spec.target} did not PASS ({rec.status.value}): {rec.reason}")
        else:
            report_bundle = Path(rec.evidence_path)

    def _one_trial(phase: str, index: int) -> None:
        nonlocal stop
        r0 = _rusage()
        t0 = time.monotonic_ns()
        trial = Trial(index, "warmup" if phase == "warmup" else "measured", Status.ERROR.value)
        if report_bundle is not None:  # BENCH-08
            rep = verify_bundle(report_bundle)
            t1 = time.monotonic_ns()
            html = render_run_report(rep.contents, __version__) if rep.ok else b""
            t2 = time.monotonic_ns()
            trial.status = Status.PASS.value if rep.ok else Status.FAIL.value
            trial.reason = "" if rep.ok else "; ".join(rep.problems)[:300]
            trial.values = {"total_ms": (t2 - t0) / 1e6, "verify_ms": (t1 - t0) / 1e6,
                            "render_ms": (t2 - t1) / 1e6, "report_bytes": float(len(html))}  # fmt: skip
        else:
            rec = runner.run(spec.target)
            total_ms = (time.monotonic_ns() - t0) / 1e6
            trial.run_id, trial.status, trial.reason = rec.run_id, rec.status.value, rec.reason[:300]
            if rec.status == Status.PASS:
                trial.values, problem = _measure_run(spec, rec, total_ms)
                if problem:
                    trial.status, trial.reason = Status.ERROR.value, problem
            else:
                trial.values = {"total_ms": total_ms}
            if rec.interrupted:
                stop = (Status.ERROR, f"interrupted during {phase} trial {index}")
            elif rec.status == Status.BLOCKED and not out:
                stop = (Status.BLOCKED, f"first trial BLOCKED: {rec.reason}")
        r1 = _rusage()
        trial.values |= {
            "cpu_self_ms": _cpu_ms(r0[0], r1[0]),
            "cpu_children_ms": _cpu_ms(r0[1], r1[1]),
            "maxrss_self_kib": float(r1[0].ru_maxrss),
            "maxrss_children_kib": float(r1[1].ru_maxrss),
        }
        out.append(trial)
        if progress:
            progress(trial)

    schedule = [("warmup", i) for i in range(1, warmups + 1)] + [("measured", i) for i in range(1, trials + 1)]
    with _interrupts_as_keyboard_interrupt():
        for phase, index in schedule:
            if stop:
                break
            try:
                _one_trial(phase, index)
            except KeyboardInterrupt:  # D5-DEF-001: outside a run's own signal guard (between trials, BENCH-08)
                stop = (Status.ERROR, f"interrupted during {phase} trial {index} (outside a run)")

    measured = [t for t in out if t.phase == "measured"]
    passed = [t for t in measured if t.status == Status.PASS.value]
    metric_names = (*METRICS[spec.kind], *RESOURCE_COLUMNS)
    summary: list[Mapping[str, Any]] = []
    for m in metric_names:
        vals = [t.values[m] for t in passed if m in t.values]
        if vals:
            unit = "KiB" if m.endswith("_kib") else ("bytes" if m.endswith("_bytes") else "ms")
            summary.append({"metric": m, "unit": unit, **{k: _round(v) for k, v in summarise(vals).items()}})

    if stop:
        status, reason = stop
    elif len(passed) != len(measured):
        status, reason = Status.FAIL, f"{len(measured) - len(passed)} of {len(measured)} measured trials did not PASS"
    else:
        status, reason = Status.PASS, f"all {len(measured)} measured trials PASS"
    qualifying = status == Status.PASS and trials >= DEFAULT_TRIALS and warmups >= DEFAULT_WARMUPS
    resolution = None
    if spec.kind == "recovery" and loaded.recovery is not None:
        resolution = loaded.recovery.spec.poll_interval_seconds
    record: dict[str, Any] = {
        "campaign_id": campaign_id,
        "bench_id": spec.id,
        "title": spec.title,
        "target": spec.target,
        "target_definition_sha256": hashlib.sha256(loaded.raw).hexdigest(),
        "measures": spec.measures,
        "status": status.value,
        "reason": reason,
        "qualifying": qualifying,
        "qualifying_text": (
            f"{reason}; qualifying campaign ({warmups} warm-ups + {trials} measured trials, BM-02/BM-03)"
            if qualifying
            else f"{reason}; NOT a qualifying campaign (needs PASS with >= {DEFAULT_WARMUPS} "
            f"warm-ups and >= {DEFAULT_TRIALS} measured trials)"
        ),
        "warmups": warmups,
        "trials": trials,
        "measured_trials_run": len(measured),
        "failed_trials": len(measured) - len(passed),
        "setup": setup,
        "started_at": started_at,
        "finished_at": utc_now(),
        "elapsed_s": round((time.monotonic_ns() - t_start) / 1e9, 3),
        "trial_bundles": str(trial_root.name) if spec.kind != "report" else None,
        "downtime_resolution_seconds": resolution,
        "summary": summary,
        "trial_records": [
            {"trial": t.index, "phase": t.phase, "status": t.status, "run_id": t.run_id, "reason": t.reason}
            for t in out
        ],
        "environment": env,
        "method": [
            f"{warmups} warm-up trials are run and recorded but excluded from the summary (BM-02)",
            f"{trials} measured trials; every trial, including failures, is kept in trials.csv (BM-03, BM-04)",
            "elapsed times from time.monotonic_ns(); UTC wall clock only for labels (BM-05)",
            "summary over measured PASS trials: n, median, min, max, P95 by nearest rank; no P99 below "
            f"{P99_MIN_N} observations (BM-06)",
            "recovery: confirmation, detection, restoration and cleanup recorded separately; downtime = detection "
            "+ restoration, an observed interval bounded by the probe poll interval (BM-07, BM-08)",
            "CPU: getrusage user+system time of this process and, separately, of waited-for children; memory: "
            "peak resident set ru_maxrss in KiB of each (monotonic over the process lifetime) (BM-09); the children "
            "value is an upper bound, since a forked child counts the parent's pages until it execs",
            "recovery phase timings come from recovery.json, which stores seconds rounded to 0.1 ms",
        ],
        "limitations": [
            "results describe this host, its load and this configuration only; no extrapolation to production "
            "systems or other hosts (BM-10)",
            "WSL2 runs under a hypervisor; scheduling and timer noise affect sub-millisecond values",
            "each trial is a full LinuxForge run (validation, evidence writing with fsync, cleanup) unless the "
            "metric says otherwise",
        ],
    }
    files = {
        "campaign.json": to_json(record),
        "trials.csv": _trials_csv(out, metric_names),
        "summary.csv": _summary_csv(summary),
    }
    files["report.html"] = render_campaign_report(record, summary, __version__, files["trials.csv"])
    path = write_bundle(bench_root, campaign_id, files, {"bench_id": spec.id, "status": status.value},
                        kind="campaign")  # fmt: skip
    return CampaignResult(campaign_id, spec.id, status, path, record, out)


def _round(v: float | int) -> float | int:
    return v if isinstance(v, int) else round(v, 4)


# Spreadsheet applications evaluate a cell that starts with one of these as a formula (CSV injection).
_FORMULA_LEAD = ("=", "+", "-", "@", "\t", "\r")


def csv_text_cell(text: str) -> str:
    """Neutralise a free-text CSV cell for spreadsheets by prefixing an apostrophe (OWASP). Only free
    text goes through this; numbers are written as formatted by LinuxForge. The unmodified text stays
    in campaign.json ("trial_records")."""
    return "'" + text if text.startswith(_FORMULA_LEAD) else text


def _trials_csv(trials: list[Trial], metric_names: tuple[str, ...]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["trial", "phase", "status", "run_id", *metric_names, "reason"])
    for t in trials:
        w.writerow([t.index, t.phase, t.status, t.run_id,
                    *(f"{t.values[m]:.4f}" if m in t.values else "" for m in metric_names),
                    csv_text_cell(t.reason)])  # fmt: skip
    return buf.getvalue().encode("utf-8")


def _summary_csv(summary: list[Mapping[str, Any]]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["metric", "unit", "n", "median", "min", "max", "p95"])
    for s in summary:
        w.writerow([s[k] for k in ("metric", "unit", "n", "median", "min", "max", "p95")])
    return buf.getvalue().encode("utf-8")


def to_summary_json(res: CampaignResult) -> str:
    return json.dumps({k: res.record[k] for k in ("campaign_id", "bench_id", "status", "reason", "qualifying",
                                                   "summary")} | {"path": str(res.path)}, indent=2)  # fmt: skip
