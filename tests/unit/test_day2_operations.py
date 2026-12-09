"""Day 2 operation handlers: owned processes, /proc parsers, packaged-script runs, executor additions."""

from __future__ import annotations

import ast
import os
import signal
import time
from pathlib import Path
from typing import Any

import pytest
from tests.conftest import make_ctx

from linuxforge.core.context import OpContext
from linuxforge.core.errors import DefinitionError, OperationError, SafetyViolation
from linuxforge.core.executor import MAX_STDIN, BoundedExecutor
from linuxforge.operations import default_registry
from linuxforge.operations.inspect import parse_free, parse_meminfo, parse_proc_stat

pytestmark = pytest.mark.unit


def call(ctx: OpContext, op: str, **args: Any) -> dict[str, Any]:
    spec = default_registry().get(op)
    return spec.check_output(spec.handler(ctx, spec.validate_params(args, "t")))


# ---------------------------------------------------------------- parsers
def test_parse_proc_stat_handles_parentheses_and_spaces_in_comm() -> None:
    rest = " ".join(["S", "10", "20", *["0"] * 13, "5", "1", "0", "12345", "0"])
    st = parse_proc_stat(f"42 (a) b (c)) {rest}")
    assert st == {"comm": "a) b (c)", "state": "S", "ppid": 10, "pgid": 20, "nice": 5, "start_ticks": 12345}
    with pytest.raises(OperationError):
        parse_proc_stat("garbage")


def test_parse_meminfo_and_free() -> None:
    mi = parse_meminfo("MemTotal:  1000 kB\nMemAvailable: 400 kB\nHugePages_Total: 0\nbad line\n")
    assert mi == {"MemTotal": 1024000, "MemAvailable": 409600, "HugePages_Total": 0}
    free = "  total used free shared buff/cache available\nMem: 100 40 30 1 29 55\nSwap: 7 0 7\n"
    assert parse_free(free) == {"total": 100, "used": 40, "free": 30, "available": 55, "swap_total": 7}
    with pytest.raises(OperationError):
        parse_free("nothing useful")


# ---------------------------------------------------------------- owned processes
@pytest.fixture
def pctx(tmp_path: Path) -> Any:
    ctx = make_ctx(tmp_path, seconds=30)
    yield ctx
    assert ctx.stop_processes() == []
    assert not ctx.executor.ledger.groups


def test_process_lifecycle_stop_continue_kill(pctx: OpContext) -> None:
    started = call(pctx, "proc_start", name="worker", seconds=30)
    assert started["own_process_group"] and started["parent_is_me"] and started["comm"] == "sleep"
    assert call(pctx, "proc_signal", name="worker", signal="SIGSTOP")["state_after"] == "T"
    assert call(pctx, "proc_status", name="worker")["ps_state"] == "T"
    assert call(pctx, "proc_signal", name="worker", signal="SIGCONT")["state_after"] in {"R", "S", "D"}
    assert call(pctx, "proc_signal", name="worker", signal="SIGKILL")["state_after"] == "Z"
    waited = call(pctx, "proc_wait", name="worker")
    assert waited["exited"] and waited["killed_by"] == "SIGKILL" and "worker" not in pctx.processes


def test_nice_and_renice_only_upwards(pctx: OpContext) -> None:
    assert call(pctx, "proc_start", name="low", nice=5)["nice"] == 5
    r = call(pctx, "proc_renice", name="low", increment=3)
    assert (r["before"], r["after"]) == (5, 8)
    if os.geteuid() != 0:
        assert r["lower_refused"]
    st = call(pctx, "proc_status", name="low")
    assert st["nice"] == st["ps_nice"] == 8


def test_unknown_or_duplicate_names_are_refused(pctx: OpContext) -> None:
    with pytest.raises(SafetyViolation, match="no process named"):
        call(pctx, "proc_signal", name="nobody", signal="SIGTERM")
    call(pctx, "proc_start", name="one", seconds=5)
    with pytest.raises(SafetyViolation, match="already used"):
        call(pctx, "proc_start", name="one", seconds=5)


def test_pid_reuse_guard_refuses_a_changed_identity(pctx: OpContext) -> None:
    call(pctx, "proc_start", name="victim", seconds=30)
    proc = pctx.processes["victim"]
    proc.start_ticks += 1  # simulate: the PID now denotes a different process
    with pytest.raises(SafetyViolation, match="no longer belongs"):
        call(pctx, "proc_signal", name="victim", signal="SIGKILL")
    assert proc.popen.poll() is None  # nothing was signalled


def test_process_operations_take_no_pid() -> None:
    reg = default_registry()
    for op in ("proc_start", "proc_status", "proc_renice", "proc_signal", "proc_wait"):
        assert "pid" not in reg.get(op).params.model_fields
    with pytest.raises(DefinitionError):
        reg.get("proc_signal").validate_params({"name": "x", "signal": "SIGHUP"}, "t")
    with pytest.raises(DefinitionError):
        reg.get("proc_signal").validate_params({"name": "x", "signal": "SIGKILL", "pid": 1}, "t")


def test_wait_times_out_without_reaping(pctx: OpContext) -> None:
    call(pctx, "proc_start", name="slow", seconds=30)
    r = call(pctx, "proc_wait", name="slow", timeout=0.2)
    assert not r["exited"] and "slow" in pctx.processes


def test_cleanup_terminates_whole_process_group(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path, seconds=30)
    pid = call(ctx, "proc_start", name="bg", seconds=60)["pid"]
    assert ctx.stop_processes() == []
    with pytest.raises(ProcessLookupError):
        os.killpg(pid, 0)


# ---------------------------------------------------------------- executor additions
def test_executor_stdin_is_bounded_and_delivered() -> None:
    ex = BoundedExecutor()
    assert (
        ex.run(["sha256sum"], timeout=5, stdin_data=b"abc")
        .text()
        .startswith("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    )
    with pytest.raises(SafetyViolation, match="stdin"):
        ex.run(["sha256sum"], timeout=5, stdin_data=b"x" * (MAX_STDIN + 1))


def test_bash_and_env_stay_off_the_allowlist() -> None:
    ex = BoundedExecutor()
    for prog in ("bash", "env", "sh"):
        with pytest.raises(SafetyViolation):
            ex.run([prog, "-c", "true"], timeout=5)


def test_spawn_records_group_and_stop_owned_reaps() -> None:
    ex = BoundedExecutor()
    proc = ex.spawn(["sleep", "30"])
    assert proc.pid in ex.ledger.groups and os.getpgid(proc.pid) == proc.pid
    rc = ex.stop_owned(proc)
    assert rc == -signal.SIGTERM and proc.pid not in ex.ledger.groups
    with pytest.raises(SafetyViolation):
        ex.spawn(["bash"])


def test_environment_allows_only_lf_prefixed_extras() -> None:
    ex = BoundedExecutor()
    out = ex.run(["printenv"], timeout=5, extra_env={"LF_DEMO": "1"}).text()
    assert "LF_DEMO=1" in out
    with pytest.raises(SafetyViolation):
        ex.run(["printenv"], timeout=5, extra_env={"LD_PRELOAD": "/x.so"})


# ---------------------------------------------------------------- packaged scripts via the operation
def test_bash_lab_run_adopts_files_created_in_owned_workdir(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path, seconds=30)
    call(ctx, "ws_mkdir", path="lab")
    call(ctx, "ws_write", path="lab/notes.txt", content="keep\ndrop me\n")
    r = call(ctx, "bash_lab_run", script="integrity_check.sh", args=["create", "m.sha256", "notes.txt"], workdir="lab")
    assert r["exit_code"] == 0 and r["results"]["files"] == "1"
    ws = ctx.ensure_workspace()
    assert "lab/m.sha256" in ws.kinds
    r = call(ctx, "bash_lab_run", script="delete_lines.sh", args=["drop", "notes.txt"], workdir="lab")
    assert r["results"] == {"removed": "1", "remaining": "1"}
    ws.teardown()
    assert not ws.root.exists()


def test_bash_lab_run_refuses_unknown_scripts_and_foreign_workdirs(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path, seconds=10)
    reg = default_registry()
    for bad in ({"script": "../x.sh"}, {"script": "rm -rf.sh"}, {"script": "a.sh", "env": {}}):
        with pytest.raises(DefinitionError):
            reg.get("bash_lab_run").validate_params(bad, "t")
    with pytest.raises(SafetyViolation):
        call(ctx, "bash_lab_run", script="nosuch.sh")
    with pytest.raises(SafetyViolation):
        call(ctx, "bash_lab_run", script="even_odd.sh", args=["2"], workdir="notmine")


def test_bash_lab_run_stdin_and_exit_code(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path, seconds=10)
    r = call(ctx, "bash_lab_run", script="awk_count.sh", args=["-"], stdin="one two\nthree\n")
    assert r["results"]["words"] == "3"
    r = call(ctx, "bash_lab_run", script="even_odd.sh", args=["x"])
    assert r["exit_code"] == 2 and r["results"] == {} and "not an integer" in r["stderr"]


def test_proc_start_waits_for_exec(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path, seconds=10)
    t0 = time.monotonic()
    try:
        assert call(ctx, "proc_start", name="n", nice=19)["comm"] == "sleep"
    finally:
        ctx.stop_processes()
    assert time.monotonic() - t0 < 5


def test_lab_operations_are_docker_only() -> None:
    for spec in default_registry():
        if spec.name.startswith("ctr_"):
            # Day 4: ctr_health / ctr_sha256 are read-only probes of the run's container
            assert spec.backends == frozenset({"docker"})
            assert spec.side_effect == ("read_only" if spec.name in {"ctr_health", "ctr_sha256"} else "lab")
            assert "docker_lab_image" in spec.requires
        if spec.side_effect == "lab":
            # run container (ctr_, fault_ctr_), the Compose lab registry (lab_registry_) or one default-lab
            # service (fault_lab_stop, lab_service_start)
            assert spec.name.startswith(("ctr_", "lab_registry_", "fault_ctr_", "fault_lab_", "lab_service_"))
            assert spec.backends == frozenset({"docker"})


def test_no_shell_strings_in_the_package() -> None:
    # no handler or backend builds a shell command line: shell=True appears nowhere in code
    src = Path(__file__).resolve().parents[2] / "src" / "linuxforge"
    offenders = [
        f"{p.name}:{node.lineno}"
        for p in src.rglob("*.py")
        for node in ast.walk(ast.parse(p.read_text()))
        if isinstance(node, ast.keyword) and node.arg == "shell"
    ]
    assert offenders == [], offenders


@pytest.mark.regression
def test_bash_lab_run_never_uses_the_callers_working_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Review finding D2-DEF-001: without ``workdir`` a script must not see LinuxForge's own cwd."""
    victim = tmp_path / "victim"
    victim.mkdir()
    (victim / "notes.txt").write_text("keep\ndrop\n")
    monkeypatch.chdir(victim)
    ctx = make_ctx(tmp_path, seconds=10)
    r = call(ctx, "bash_lab_run", script="delete_lines.sh", args=["drop", "notes.txt"])
    assert r["exit_code"] == 1  # no such file in the run-owned scratch directory
    assert (victim / "notes.txt").read_text() == "keep\ndrop\n"
    r = call(ctx, "bash_lab_run", script="cleanup.sh", args=[".", "*.txt", "--apply"])
    assert r["results"]["matched"] == "0" and (victim / "notes.txt").exists()
    ws = ctx.ensure_workspace()
    assert ws.kinds["bash-lab-scratch"] == "dir"
    ws.teardown()
    assert not ws.root.exists()
