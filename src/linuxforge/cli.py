"""`linuxforge` command-line interface (CLI-01..CLI-0x; exit codes per ADR-10).

Human output goes to stdout; errors go to stderr. ``--json`` prints one JSON document to stdout.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Annotated, Any, NoReturn

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from linuxforge import __version__
from linuxforge.core import catalogue
from linuxforge.core.errors import DefinitionError, LinuxForgeError, SafetyViolation, UnknownExperimentError
from linuxforge.core.status import STATUS_EXIT, ExitCode, Status
from linuxforge.core.workspace import default_state_dir, find_stale_workspaces, remove_stale_workspace
from linuxforge.operations import default_registry
from linuxforge.safety.guards import running_as_root

app = typer.Typer(
    name="linuxforge",
    help="LinuxForge 1.0 - educational Linux experimentation, fault-injection, recovery-benchmarking "
    "and validation tool (ETL403 Skill Lab Linux).",
    no_args_is_help=True,
    add_completion=False,
    pretty_exceptions_enable=False,
)
# Terminal output safety (HRD-025): text printed here comes partly from evidence bundles, run records,
# container logs and operation errors. None of it is parsed as Rich markup or emoji, and C0/C1 control
# characters (ESC sequences, CR, backspace) and bidirectional overrides are shown escaped, so a hostile
# bundle or log can neither crash the CLI nor rewrite the terminal. Styling is applied only through
# ``styled()`` (fixed styles on literal words) and ``Text(..., style=...)``.
_UNSAFE_CHARS = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")


def clean(text: str) -> str:
    """Make ``text`` inert on a terminal: control and bidi-override characters become visible escapes."""
    return _UNSAFE_CHARS.sub(lambda m: f"\\x{ord(m.group()):02x}" if ord(m.group()) < 0x100
                             else f"\\u{ord(m.group()):04x}", text)  # fmt: skip


def styled(*parts: str | tuple[str, str]) -> Text:
    """Build a line from plain parts and (text, style) parts; every text is cleaned, none is markup."""
    return Text.assemble(*(clean(p) if isinstance(p, str) else (clean(p[0]), p[1]) for p in parts))


class SafeConsole(Console):
    """A Rich console that never interprets markup or emoji codes and cleans every string it prints."""

    def print(self, *objects: Any, **kwargs: Any) -> None:
        kwargs["markup"], kwargs["emoji"] = False, False
        super().print(*(clean(o) if isinstance(o, str) else o for o in objects), **kwargs)


class SafeTable(Table):
    """A table whose string title and cells are cleaned and never parsed as markup."""

    def __init__(self, *args: Any, title: str | None = None, **kwargs: Any) -> None:
        super().__init__(*args, title=Text(clean(title)) if title is not None else None, **kwargs)

    def add_row(self, *cells: Any, **kwargs: Any) -> None:
        super().add_row(*(Text(clean(c)) if isinstance(c, str) else c for c in cells), **kwargs)


out = SafeConsole(highlight=False, soft_wrap=True, markup=False, emoji=False)
err = SafeConsole(stderr=True, highlight=False, soft_wrap=True, markup=False, emoji=False)

JsonOpt = Annotated[bool, typer.Option("--json", help="Print machine-readable JSON.")]


def _emit_json(obj: Any) -> None:
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n")


def _fail(message: str, code: int) -> typer.Exit:
    err.print(styled(("error:", "bold red"), f" {message}"))
    return typer.Exit(code)


def _version(value: bool) -> None:
    if value:
        out.print(f"linuxforge {__version__}")
        raise typer.Exit(0)


@app.callback()
def main_callback(
    version: Annotated[
        bool, typer.Option("--version", callback=_version, is_eager=True, help="Show the version and exit.")
    ] = False,
) -> None:
    """LinuxForge command group."""


@app.command()
def doctor(
    as_json: JsonOpt = False,
    no_docker: Annotated[bool, typer.Option("--no-docker", help="Skip the rootless Docker probe.")] = False,
    evidence_dir: Annotated[
        Path | None,
        typer.Option("--evidence-dir", help="Evidence root scanned for verified runs (default ./evidence)."),
    ] = None,
) -> None:
    """Read-only capability discovery. Never installs, changes settings or escalates privileges."""
    from linuxforge.core.capabilities import Check
    from linuxforge.core.capabilities import doctor as run_doctor
    from linuxforge.evidence.index import previously_verified, staleness
    from linuxforge.evidence.writer import default_evidence_root

    checks = run_doctor(include_docker=not no_docker)
    verified, scan_problems = previously_verified(evidence_dir or default_evidence_root())
    for exp_id in sorted(verified):
        run_ = verified[exp_id]
        stale = staleness(run_, _current_definition_sha256(exp_id), __version__)
        detail = f"PASS bundle {run_.run_id}; integrity re-checked now"
        checks.append(
            Check(
                f"previously_verified:{exp_id}",
                "verified",
                "limited" if stale else "available",
                f"{detail}; STALE: {'; '.join(stale)}" if stale else f"{detail}; matches current definition",
            )
        )
    for prob in scan_problems:
        checks.append(Check("evidence_scan", "verified", "limited", prob))
    if as_json:
        _emit_json(
            {
                "linuxforge": __version__,
                "checks": [c.to_dict() for c in checks],
                "note": "installed/accessible/supported/configured are probed now; 'verified' entries come only "
                "from local PASS evidence bundles whose integrity is re-checked by this command",
            }
        )
        return
    t = SafeTable(title=f"linuxforge doctor ({__version__})", show_lines=False)
    for col in ("capability", "kind", "state", "detail"):
        t.add_column(col, overflow="fold")
    colours = {"available": "green", "limited": "yellow", "unavailable": "red", "unknown": "magenta"}
    for c in checks:
        t.add_row(c.name, c.kind, Text(c.state, style=colours[c.state]), c.detail)
    out.print(t)
    out.print(
        "Kinds: installed / accessible / supported / configured are probed now. 'verified' rows come only from "
        "local PASS evidence bundles whose integrity was re-checked; doctor itself never runs an experiment."
    )


@app.command("list")
def list_cmd(as_json: JsonOpt = False) -> None:
    """List the fixed experiment plan with each experiment's honest implementation state."""
    rows = catalogue.entries(default_registry())
    if as_json:
        _emit_json(
            [{"id": e.id, "title": e.title, "env_class": e.env_class, "state": e.state, "error": e.error} for e in rows]
        )
        return
    t = SafeTable(title="LinuxForge experiment catalogue")
    for col in ("id", "title", "class", "state"):
        t.add_column(col)
    for e in rows:
        colour = {"implemented": "green", "invalid": "red", "planned": "dim"}[e.state]
        t.add_row(e.id, e.title, e.env_class, Text(e.state, style=colour))
    out.print(t)
    impl = sum(e.state == "implemented" for e in rows)
    out.print(
        f"{impl} implemented, {sum(e.state == 'invalid' for e in rows)} invalid, "
        f"{sum(e.state == 'planned' for e in rows)} planned. 'implemented' means a valid definition "
        "exists; it is not a claim that the experiment has been verified on this host."
    )
    for e in rows:
        if e.state == "invalid":
            err.print(styled((e.id, "red"), f": {e.error}"))


def _current_definition_sha256(exp_id: str) -> str | None:
    """Checksum of the definition the catalogue would run now, or None if it is missing or invalid."""
    from linuxforge.evidence.provenance import definition_sha256

    try:
        return definition_sha256(catalogue.load(exp_id, default_registry()).raw)
    except LinuxForgeError:
        return None


def _load(exp_id: str) -> catalogue.LoadedExperiment:
    try:
        return catalogue.load(exp_id.upper(), default_registry())
    except UnknownExperimentError as exc:
        raise _fail(str(exc), ExitCode.USAGE) from None
    except DefinitionError as exc:
        raise _fail(f"invalid definition: {exc}", ExitCode.USAGE) from None


@app.command()
def inspect(
    exp_id: Annotated[str, typer.Argument(help="Experiment ID, e.g. EXP-001")], as_json: JsonOpt = False
) -> None:
    """Validate and describe an experiment without executing anything."""
    loaded = _load(exp_id)
    exp = loaded.experiment
    steps = [
        {
            "kind": kind,
            "id": r.step.id,
            "op": r.spec.name,
            "description": r.spec.description,
            "side_effect": r.spec.side_effect,
            "timeout_seconds": r.timeout,
            "args": r.params.model_dump(),
            "requires": sorted(r.spec.requires),
            "outputs": sorted(r.spec.outputs),
        }
        for kind, group in (("operation", loaded.operations), ("cleanup", loaded.cleanup))
        for r in group
    ]
    requires = sorted(set(exp.requires).union(*(r.spec.requires for r in loaded.operations)))
    info = {
        "id": exp.id,
        "name": exp.name,
        "description": exp.description.strip(),
        "backend": exp.backend,
        "schema_version": exp.schema_version,
        "timeout_seconds": exp.timeout_seconds,
        "requires": requires,
        "syllabus": list(exp.syllabus),
        "requirements": list(exp.requirements),
        "steps": steps,
        "assertions": [a.model_dump(exclude_defaults=True) | {"mandatory": a.mandatory} for a in exp.assertions],
        "definition": f"{loaded.path.parent.name}/{loaded.path.name}",
        "valid": True,
    }
    if as_json:
        _emit_json(info)
        return
    detail = f" {exp.name}  (backend={exp.backend}, timeout={exp.timeout_seconds:g}s, valid)"
    out.print(styled((exp.id, "bold"), detail))
    out.print(exp.description.strip())
    out.print(f"syllabus: {', '.join(exp.syllabus)}\nrequirements: {', '.join(exp.requirements)}")
    out.print(f"capabilities: {', '.join(requires) or 'none'}")
    for s in steps:
        out.print(f"  {s['kind']:9} {s['id']:<12} {s['op']:<22} {s['side_effect']:<9} {s['timeout_seconds']:g}s")
    for a in exp.assertions:
        exp_txt = a.expected_ref or (a.expected if "expected" in a.model_fields_set else "")
        extra = a.type or (f"[{a.min},{a.max}]" if a.check == "int_range" else exp_txt)
        out.print(f"  assert    {a.id:<12} {a.ref} {a.check} {extra}{'' if a.mandatory else '  (advisory)'}".rstrip())


def _record_history(rec: Any, suite: str | None = None, suite_run_id: str | None = None) -> str | None:
    """Append a finished run to the history database; returns an error text instead of raising."""
    from linuxforge.core.history import History, HistoryError, default_history_path

    if rec.dry_run:
        return None
    try:
        History(default_history_path()).record(rec, suite=suite, suite_run_id=suite_run_id)
    except (HistoryError, OSError) as exc:
        return str(exc)
    return None


def _docker_residue(run_ids: list[str]) -> list[str]:
    from linuxforge.backends.docker import DockerBackend

    found: list[str] = []
    try:
        be = DockerBackend("residue-check")
        for rid in run_ids:
            found.extend(f"container {c['name']} of run {rid} still present" for c in be.list_owned(rid))
    except (LinuxForgeError, OSError) as exc:
        return [f"docker residue check failed: {exc}"]
    return found


@app.command()
def run(
    exp_id: Annotated[str | None, typer.Argument(help="Experiment ID, e.g. EXP-001")] = None,
    suite: Annotated[str | None, typer.Option("--suite", help="Run a named suite from suites.yaml.")] = None,
    all_: Annotated[
        bool, typer.Option("--all", help="Run every implemented EXP experiment (fault scenarios: `linuxforge fault`).")
    ] = False,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Validate and preflight only; execute nothing.")] = False,
    evidence_dir: Annotated[
        Path | None, typer.Option("--evidence-dir", help="Evidence root (default: ./evidence).")
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Run one experiment, a suite (--suite NAME) or every experiment (--all) and write evidence."""
    from linuxforge.core.lifecycle import Runner
    from linuxforge.evidence.writer import default_evidence_root

    if sum((exp_id is not None, suite is not None, all_)) != 1:
        raise _fail("give exactly one of EXP_ID, --suite NAME or --all", ExitCode.USAGE)
    if running_as_root():
        raise _fail("refusing to run as root (SAFE-01); run LinuxForge as an unprivileged user", ExitCode.BLOCKED)
    runner = Runner(default_registry(), evidence_root=(evidence_dir or default_evidence_root()).absolute())
    if exp_id is None:
        if dry_run:
            raise _fail("--dry-run applies to a single experiment", ExitCode.USAGE)
        _run_suite(runner, suite, all_, as_json)
    _load(exp_id)  # surface definition errors with exit code 2 before the lifecycle starts
    try:
        rec = runner.run(exp_id.upper(), dry_run=dry_run)
    except (UnknownExperimentError, DefinitionError) as exc:
        raise _fail(str(exc), ExitCode.USAGE) from None
    except LinuxForgeError as exc:
        raise _fail(str(exc), ExitCode.ERROR) from None
    history_error = _record_history(rec)
    code = ExitCode.INTERRUPTED if rec.interrupted else STATUS_EXIT[rec.status]
    if as_json:
        summary = rec.summary() | {"history_error": history_error}
        _emit_json(summary | {"plan": rec.plan} if dry_run else summary)
        raise typer.Exit(code)
    colour = {Status.PASS: "green", Status.SKIP: "cyan", Status.BLOCKED: "yellow"}.get(rec.status, "red")
    out.print(styled((rec.experiment_id, "bold"), f" {rec.experiment_name}: ", (f"{rec.status}", f"bold {colour}")))
    out.print(f"run id: {rec.run_id}\nreason: {rec.reason}")
    if dry_run:
        for p in rec.plan:
            out.print(f"  would run {p['kind']} {p['id']} -> {p['op']} ({p['side_effect']}, {p['timeout_seconds']:g}s)")
    for a in rec.assertions:
        mark = ("pass", "green") if a.outcome == "pass" else ("FAIL", "red")
        out.print(styled("  ", mark, f" {a.id}: {a.reason}"))
    for s in rec.steps:
        if s.error:
            out.print(f"  step {s.id}: {s.outcome}: {s.error}")
    if rec.recovery.get("executed"):
        t = rec.recovery.get("timings_seconds", {})
        out.print(
            f"recovery: detected={rec.recovery.get('detected')} recovered={rec.recovery.get('recovered')} "
            f"attempts={rec.recovery.get('attempts_used', 0)} "
            + " ".join(f"{k}={v:.3f}s" for k, v in sorted(t.items()))
        )
    if rec.cleanup.get("applicable"):
        out.print(f"cleanup verified: {rec.cleanup.get('verified')}")
    if rec.evidence_path:
        out.print(f"evidence: {rec.evidence_path}")
    if rec.evidence_error:
        err.print(styled(("evidence error:", "red"), f" {rec.evidence_error}"))
    if history_error:
        err.print(styled(("history not recorded:", "yellow"), f" {history_error}"))
    raise typer.Exit(code)


def _run_suite(runner: Any, suite: str | None, all_: bool, as_json: bool) -> NoReturn:
    from linuxforge.core import suites as suites_mod

    try:
        label, ids = suites_mod.resolve(default_registry(), suite=suite, all_=all_)
    except (UnknownExperimentError, DefinitionError) as exc:
        raise _fail(str(exc), ExitCode.USAGE) from None
    needs_docker = any(catalogue.load(i, default_registry()).experiment.backend == "docker" for i in ids)
    res = suites_mod.run_suite(
        runner,
        label,
        ids,
        on_record=lambda rec, lbl, sid: _record_history(rec, lbl, sid),
        docker_residue=_docker_residue if needs_docker else None,
    )
    code = ExitCode.INTERRUPTED if res.interrupted else STATUS_EXIT[res.status]
    if as_json:
        _emit_json(res.to_dict())
        raise typer.Exit(code)
    t = SafeTable(title=f"suite {label} ({res.suite_run_id}): {res.status}")
    for col in ("experiment", "status", "run id", "reason"):
        t.add_column(col, overflow="fold")
    for m in res.members:
        t.add_row(m["experiment"], m["status"], m.get("run_id", "-"), m.get("reason", ""))
    out.print(t)
    out.print("counts: " + ", ".join(f"{k}={v}" for k, v in sorted(res.counts().items())))
    for r in res.residue:
        err.print(styled(("residue:", "red"), f" {r}"))
    for m in res.members:
        if m.get("history_error"):
            err.print(styled((f"history not recorded for {m['experiment']}:", "yellow"), f" {m['history_error']}"))
    raise typer.Exit(code)


@app.command()
def fault(
    flt_id: Annotated[str | None, typer.Argument(help="Fault scenario ID, e.g. FLT-07")] = None,
    list_: Annotated[bool, typer.Option("--list", help="List the fixed fault plan and implementation state.")] = False,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Validate and preflight only; inject nothing.")] = False,
    evidence_dir: Annotated[
        Path | None, typer.Option("--evidence-dir", help="Evidence root (default: ./evidence).")
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Run one fault scenario (inject, detect, recover, verify; REC-001...012) or list them (--list)."""
    if list_:
        if flt_id is not None or dry_run:
            raise _fail("--list takes no FLT_ID and no --dry-run", ExitCode.USAGE)
        rows = catalogue.entries(default_registry(), kind="faults")
        if as_json:
            _emit_json([{"id": e.id, "title": e.title, "env_class": e.env_class, "state": e.state,
                         "error": e.error} for e in rows])  # fmt: skip
            return
        t = SafeTable(title="LinuxForge fault scenarios")
        for col in ("id", "title", "class", "state"):
            t.add_column(col)
        for e in rows:
            colour = {"implemented": "green", "invalid": "red", "planned": "dim"}[e.state]
            t.add_row(e.id, e.title, e.env_class, Text(e.state, style=colour))
        out.print(t)
        out.print(f"{sum(e.state == 'implemented' for e in rows)} implemented (a valid definition exists; not a claim "
                  "that it has been verified on this host)")  # fmt: skip
        return
    if flt_id is None or not flt_id.upper().startswith("FLT-"):
        raise _fail("give a fault scenario ID (FLT-NN) or --list", ExitCode.USAGE)
    run(exp_id=flt_id.upper(), suite=None, all_=False, dry_run=dry_run, evidence_dir=evidence_dir, as_json=as_json)


@app.command()
def history(
    experiment: Annotated[str | None, typer.Option("--experiment", help="Only this experiment ID.")] = None,
    status: Annotated[str | None, typer.Option("--status", help="Only runs with this status.")] = None,
    suite_run: Annotated[str | None, typer.Option("--suite-run", help="Only runs of this suite run ID.")] = None,
    limit: Annotated[int, typer.Option("--limit", help="Maximum rows (1-1000).")] = 20,
    as_json: JsonOpt = False,
) -> None:
    """Show recorded runs (newest first) from the local SQLite history. Read-only."""
    from linuxforge.core.history import MAX_QUERY_LIMIT, History, HistoryError, default_history_path

    if not 1 <= limit <= MAX_QUERY_LIMIT:
        raise _fail(f"--limit must be between 1 and {MAX_QUERY_LIMIT}", ExitCode.USAGE)
    if status is not None and status.upper() not in {st.value for st in Status}:
        raise _fail(f"unknown status {status!r}", ExitCode.USAGE)
    try:
        rows = History(default_history_path()).query(
            experiment=experiment.upper() if experiment else None,
            status=status.upper() if status else None,
            suite_run_id=suite_run,
            limit=limit,
        )
    except HistoryError as exc:
        raise _fail(str(exc), ExitCode.ERROR) from None
    if as_json:
        _emit_json({"runs": rows})
        return
    t = SafeTable(title=f"linuxforge history ({len(rows)} run(s))")
    for col in ("started", "run id", "experiment", "backend", "status", "ms", "cleanup", "suite"):
        t.add_column(col, overflow="fold")
    for r in rows:
        cleanup_txt = {1: "verified", 0: "FAILED", None: "-"}[r["cleanup_verified"]]
        t.add_row(
            r["started_at"], r["run_id"], r["experiment_id"], r["backend"], r["status"],
            f"{r['duration_ms']:.0f}", cleanup_txt, r["suite"] or "-",
        )  # fmt: skip
    out.print(t)


@app.command("verify-evidence")
def verify_evidence(
    path: Annotated[Path, typer.Argument(help="Path to an evidence bundle directory")],
    as_json: JsonOpt = False,
) -> None:
    """Verify an evidence bundle's integrity (read-only; never modifies the bundle)."""
    from linuxforge.evidence.verify import verify_bundle

    if not path.exists() and not path.is_symlink():
        raise _fail(f"no such bundle: {path}", ExitCode.USAGE)
    rep = verify_bundle(path)
    if as_json:
        _emit_json(rep.to_dict())
    else:
        if rep.ok:
            out.print(
                styled(("OK", "green"), f" {path}: {rep.files_checked} files match SHA256SUMS; run {rep.run_id} "
                       f"status {rep.status} (integrity only, not authenticity)")
            )  # fmt: skip
        else:
            out.print(styled(("INVALID", "red"), f" {path}"))
            for prob in rep.problems:
                out.print(f"  - {prob}")
        for w in rep.warnings:
            out.print(f"  warning: {w}")
    raise typer.Exit(ExitCode.OK if rep.ok else ExitCode.FAIL)


@app.command()
def benchmark(
    bench_id: Annotated[str | None, typer.Argument(help="Benchmark ID, e.g. BENCH-01")] = None,
    list_: Annotated[bool, typer.Option("--list", help="List the benchmark campaigns.")] = False,
    repeat: Annotated[int, typer.Option("--repeat", help="Measured trials (30 for a qualifying campaign).")] = 30,
    warmups: Annotated[int, typer.Option("--warmups", help="Warm-up trials (3 for a qualifying campaign).")] = 3,
    evidence_dir: Annotated[
        Path | None, typer.Option("--evidence-dir", help="Evidence root (default: ./evidence).")
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Run one benchmark campaign: warm-ups + N measured trials, raw CSV, median/min/max/P95 (BENCH-*, BM-*)."""
    from linuxforge.benchmarking import campaign as bench
    from linuxforge.evidence.writer import default_evidence_root

    if list_:
        if bench_id is not None:
            raise _fail("--list takes no BENCH_ID", ExitCode.USAGE)
        rows: list[dict[str, str | None]] = [
            {"id": b.id, "title": b.title, "target": b.target, "kind": b.kind, "measures": b.measures,
             "state": "implemented"} for b in bench.BENCHMARKS.values()
        ]  # fmt: skip
        rows += [{"id": k, "title": v, "target": None, "kind": None, "measures": None, "state": "planned"}
                 for k, v in bench.PLANNED_ONLY.items()]  # fmt: skip
        rows.sort(key=lambda r: str(r["id"]))
        if as_json:
            _emit_json(rows)
            return
        t = SafeTable(title="LinuxForge benchmark campaigns")
        for col in ("id", "title", "target", "state"):
            t.add_column(col)
        for r in rows:
            t.add_row(str(r["id"]), str(r["title"]), str(r["target"] or "-"), str(r["state"]))
        out.print(t)
        return
    if bench_id is None:
        raise _fail("give a benchmark ID (BENCH-NN) or --list", ExitCode.USAGE)
    bid = bench_id.upper()
    if bid in bench.PLANNED_ONLY:
        raise _fail(f"{bid} is planned but not implemented: {bench.PLANNED_ONLY[bid]}", ExitCode.USAGE)
    if bid not in bench.BENCHMARKS:
        raise _fail(f"unknown benchmark {bench_id!r} (see --list)", ExitCode.USAGE)
    if not 1 <= repeat <= bench.MAX_TRIALS or not 0 <= warmups <= bench.MAX_WARMUPS:
        raise _fail(f"--repeat must be 1..{bench.MAX_TRIALS} and --warmups 0..{bench.MAX_WARMUPS}", ExitCode.USAGE)
    root = evidence_dir or default_evidence_root()

    def progress(t: Any) -> None:
        if not as_json:
            err.print(f"  {t.phase:8} {t.index:3d} {t.status:7} {t.values.get('total_ms', 0):9.2f} ms {t.reason[:80]}")

    try:
        res = bench.run_campaign(bid, default_registry(), root, trials=repeat, warmups=warmups, progress=progress)
    except (DefinitionError, UnknownExperimentError) as exc:
        raise _fail(str(exc), ExitCode.USAGE) from None
    except LinuxForgeError as exc:
        raise _fail(str(exc), ExitCode.ERROR) from None
    if as_json:
        out.print_json(bench.to_summary_json(res))
    else:
        out.print(f"{res.bench_id} {res.record['title']}: {res.status.value} - {res.record['qualifying_text']}")
        out.print(f"campaign: {res.path}")
        t = SafeTable(title="measured PASS trials")
        for col in ("metric", "unit", "n", "median", "min", "max", "P95"):
            t.add_column(col)
        for srow in res.record["summary"]:
            t.add_row(*(str(srow[k]) for k in ("metric", "unit", "n", "median", "min", "max", "p95")))
        out.print(t)
    raise typer.Exit(STATUS_EXIT[res.status])


@app.command()
def coverage(
    evidence_dir: Annotated[
        Path | None,
        typer.Option("--evidence-dir", help="Evidence root scanned for verified runs (default ./evidence)."),
    ] = None,
    syllabus: Annotated[bool, typer.Option("--syllabus", help="Show the per-syllabus-ID table.")] = False,
    as_json: JsonOpt = False,
    html: Annotated[
        Path | None,
        typer.Option("--html", help="Also write a static offline overview page to this new file."),
    ] = None,
) -> None:
    """Planned vs implemented vs verified-on-this-host, per experiment, fault scenario and syllabus ID."""
    from linuxforge.evidence.coverage import coverage as compute
    from linuxforge.evidence.writer import default_evidence_root

    root = evidence_dir or default_evidence_root()
    if html is not None:
        from linuxforge.evidence.overview import render_overview

        if html.exists() or html.is_symlink():
            raise _fail(f"refusing to overwrite {html}", ExitCode.USAGE)
        if (html.resolve().parent / "SHA256SUMS").exists():
            raise _fail("refusing to write into an evidence bundle (it would no longer verify)", ExitCode.USAGE)
        page = render_overview(default_registry(), root, __version__, html)
        try:
            with open(html, "xb") as fh:
                fh.write(page)
        except OSError as exc:
            raise _fail(f"cannot write {html}: {exc.strerror or exc}", ExitCode.ERROR) from None
        err.print(f"wrote {html}")
        if not as_json:
            return
    data = compute(default_registry(), root, __version__)
    if as_json:
        _emit_json(data)
        return
    for kind in ("experiment", "fault"):
        tot = data["totals"][kind]
        out.print(f"{kind}s: planned {tot['planned']}, implemented {tot['implemented']}, verified here "
                  f"{tot['verified_here']} (stale here {tot['stale_here']}, invalid {tot['invalid']})")  # fmt: skip
    syl = data["totals"]["syllabus"]
    out.print(f"syllabus IDs referenced by implemented definitions: {syl['ids_referenced_by_implemented_definitions']};"
              f" referenced by an item verified here: {syl['ids_referenced_by_an_item_verified_here']} "
              f"({syl['caveat']})")  # fmt: skip
    if syllabus:
        t = SafeTable(title="syllabus IDs referenced by implemented definitions")
        for col in ("syllabus ID", "implemented by", "verified here by"):
            t.add_column(col, overflow="fold")
        for r in data["syllabus"]:
            t.add_row(r["id"], ", ".join(r["items"]), ", ".join(r["verified_by"]) or "-")
        out.print(t)
    else:
        t = SafeTable(title="experiments and fault scenarios")
        for col in ("id", "class", "state", "verified here"):
            t.add_column(col)
        for i in data["items"]:
            if i["state"] == "planned":
                continue
            vh = "yes" if i["verified_here"] else ("STALE" if i["stale"] else "-")
            t.add_row(i["id"], i["env_class"], i["state"], vh)
        out.print(t)
    for prob in data["scan_problems"]:
        out.print(styled(("evidence scan:", "yellow"), f" {prob}"))
    out.print(styled((data["note"], "dim")))


@app.command()
def report(
    path: Annotated[Path, typer.Argument(help="Evidence bundle (or benchmark campaign) directory")],
    fmt: Annotated[str, typer.Option("--format", help="html or json")] = "html",
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write to this new file (default: stdout)")
    ] = None,
) -> None:
    """Render a static, offline report of a verified bundle (EVD-011/015). The bundle is verified first."""
    from linuxforge.evidence import report as report_mod
    from linuxforge.evidence.verify import verify_bundle

    if fmt not in ("html", "json"):
        raise _fail("--format must be html or json", ExitCode.USAGE)
    if not path.is_dir() or path.is_symlink():
        raise _fail(f"no such bundle directory: {path}", ExitCode.USAGE)
    if output is not None:
        if output.exists() or output.is_symlink():
            raise _fail(f"refusing to overwrite {output}", ExitCode.USAGE)
        if output.resolve().parent == path.resolve():
            raise _fail("refusing to write into the bundle (it would no longer verify)", ExitCode.USAGE)
    rep = verify_bundle(path)
    if not rep.ok:
        out.print(styled(("INVALID", "red"), f" {path}: not rendered"))
        for prob in rep.problems:
            out.print(f"  - {prob}")
        raise typer.Exit(ExitCode.FAIL)
    if "campaign.json" in rep.contents:
        data = report_mod.campaign_report_from_files(rep.contents, fmt, __version__)
    else:
        data = report_mod.run_report_from_files(rep.contents, fmt, __version__)
    if output is None:
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
    else:
        try:
            with open(output, "xb") as fh:
                fh.write(data)
        except OSError as exc:  # D5-DEF-002: e.g. missing directory, no permission - no traceback
            raise _fail(f"cannot write {output}: {exc.strerror or exc}", ExitCode.ERROR) from None
        err.print(f"wrote {output}")


@app.command()
def cleanup(
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Only report what would be removed.")] = False,
    docker: Annotated[
        bool, typer.Option("--docker/--no-docker", help="Also remove labelled rootless containers.")
    ] = True,
    as_json: JsonOpt = False,
) -> None:
    """Remove leftovers that LinuxForge owns (marked workspaces, labelled containers). Never prunes."""
    if running_as_root():
        raise _fail("refusing to run as root (SAFE-01)", ExitCode.BLOCKED)
    report: dict[str, Any] = {"dry_run": dry_run, "workspaces": [], "docker": None, "problems": []}
    for ws in find_stale_workspaces(default_state_dir()):
        if dry_run:
            report["workspaces"].append({"path": ws.name, "action": "would remove"})
            continue
        left = remove_stale_workspace(ws)
        report["workspaces"].append(
            {"path": ws.name, "action": "removed" if not left else "partial", "leftovers": left}
        )
        report["problems"].extend(left)
    if docker:
        from linuxforge.backends.docker import DockerBackend

        try:
            be = DockerBackend("cleanup")
            if dry_run:
                report["docker"] = {"would_remove": [c["name"] for c in be.list_owned()]}
            else:
                report["docker"] = be.cleanup()
                report["problems"].extend(report["docker"]["failed"])
        except (SafetyViolation, LinuxForgeError, FileNotFoundError) as exc:
            report["docker"] = {"skipped": str(exc)}
    ok = not report["problems"]
    if as_json:
        _emit_json(report | {"ok": ok})
    else:
        out.print(f"workspaces: {len(report['workspaces'])} {'found' if dry_run else 'processed'}")
        for w in report["workspaces"]:
            out.print(f"  {w['action']}: {w['path']}")
        out.print(f"docker: {report['docker']}")
        for prob in report["problems"]:
            err.print(styled(("problem:", "red"), f" {prob}"))
    raise typer.Exit(ExitCode.OK if ok else ExitCode.FAIL)


lab_app = typer.Typer(help="The default Compose lab (rootless Docker; ports on 127.0.0.1 only).", no_args_is_help=True)
app.add_typer(lab_app, name="lab")


def _lab_guard() -> Any:
    if running_as_root():
        raise _fail("refusing to run as root (SAFE-01)", ExitCode.BLOCKED)
    from linuxforge.lab.environment import Lab

    return Lab()


@lab_app.command("up")
def lab_up(
    as_json: JsonOpt = False,
    timeout: Annotated[int, typer.Option("--timeout", min=30, max=600, help="Readiness timeout in seconds.")] = 180,
) -> None:
    """Create and start the default lab; wait until HTTPS, SSH, the DB and DNS answer."""
    lab = _lab_guard()
    try:
        state = lab.up(timeout=timeout)
    except SafetyViolation as exc:
        raise _fail(str(exc), ExitCode.BLOCKED) from exc
    except LinuxForgeError as exc:
        logs = getattr(lab, "_last_logs", "")
        if logs and not as_json:
            err.print(logs, markup=False)
        if as_json:
            _emit_json({"ok": False, "error": str(exc)})
        # D7-DEF-002: say "torn down" only when a partial lab was created and removed; a refusal before
        # anything was created (lab already up, images missing) leaves any running lab untouched.
        what = "lab up failed (torn down again)" if getattr(lab, "torn_down", False) else "lab up refused"
        raise _fail(f"{what}: {exc}", ExitCode.ERROR) from exc
    if as_json:
        _emit_json({"ok": True, "state": state})
        return
    plan = state["plan"]
    out.print(f"lab {state['lab_id']} is up (ready in {max(state['ready'].values()):.1f}s)")
    out.print(f"  https://127.0.0.1:{plan['https_port']}/  (lab CA only; name web.lab.linuxforge.test)")
    out.print(f"  http://127.0.0.1:{plan['http_port']}/   ssh: 127.0.0.1:{plan['ssh_port']} (key only)")
    out.print(f"  networks: frontend {plan['frontend_subnet']}, backend {plan['backend_subnet']} (internal)")


@lab_app.command("down")
def lab_down(as_json: JsonOpt = False) -> None:
    """Remove the default lab and verify by label that nothing remains (images are kept)."""
    lab = _lab_guard()
    try:
        rep = lab.down()
    except LinuxForgeError as exc:
        raise _fail(f"lab down failed: {exc}", ExitCode.ERROR) from exc
    if as_json:
        _emit_json(rep)
    else:
        out.print(f"compose down: {'ok' if rep['compose_down_ok'] else 'failed'}")
        for name in rep["removed_by_label"]:
            out.print(f"  removed by label: {name}")
        for name in rep["remaining"]:
            err.print(styled(("still present:", "red"), f" {name}"))
        out.print(f"verified clean: {rep['verified']}")
    raise typer.Exit(ExitCode.OK if rep["verified"] else ExitCode.FAIL)


@lab_app.command("status")
def lab_status(as_json: JsonOpt = False) -> None:
    """Show whether the default lab is up, its containers, networks and published ports."""
    lab = _lab_guard()
    try:
        st = lab.status()
        st["ports"] = lab.port_bindings()
    except LinuxForgeError as exc:
        raise _fail(f"lab status failed: {exc}", ExitCode.ERROR) from exc
    if as_json:
        _emit_json(st)
        return
    out.print(f"lab up: {st['up']}" + (f" (lab {st['state']['lab_id']})" if st["state"] else ""))
    for c in st["containers"]:
        out.print(f"  {c['name']}: {c['state']}")
    for n in st["networks"]:
        out.print(f"  network {n['name']}")
    for b in st["ports"]:
        out.print(f"  {b['container']} {b['port']} -> {b['host_ip']}:{b['host_port']}")


def main() -> None:
    try:
        app()
    except KeyboardInterrupt:
        err.print("interrupted")
        sys.exit(ExitCode.INTERRUPTED)
