"""Day 4 fault injectors, recovery actions and probes (FLT-01/02/06/07/10 building blocks)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest
from tests.conftest import make_ctx

from linuxforge.core.context import OpContext
from linuxforge.core.errors import DefinitionError, OperationError, SafetyViolation
from linuxforge.core.executor import ExecResult
from linuxforge.operations import default_registry, faults

pytestmark = pytest.mark.unit


def call(ctx: OpContext, op: str, **args: Any) -> dict[str, Any]:
    spec = default_registry().get(op)
    return spec.check_output(spec.handler(ctx, spec.validate_params(args, "t")))


@pytest.fixture
def fctx(tmp_path: Path) -> Any:
    ctx = make_ctx(tmp_path, seconds=30)
    yield ctx
    assert ctx.stop_processes() == []
    assert not ctx.executor.ledger.groups


# ---------------------------------------------------------------- files (FLT-07, FLT-06)
def test_snapshot_modify_restore_roundtrip(fctx: OpContext) -> None:
    call(fctx, "ws_write", path="cfg.txt", content="alpha\n")
    snap = call(fctx, "ws_snapshot", path="cfg.txt")
    assert snap["snapshot"] == "cfg.txt" + faults.SNAPSHOT_SUFFIX
    fault = call(fctx, "fault_file_modify", path="cfg.txt")
    assert fault["confirmed"] and fault["sha256_before"] == snap["sha256"] != fault["sha256_after"]
    assert call(fctx, "ws_sha256", path="cfg.txt")["sha256"] == fault["sha256_after"]
    restored = call(fctx, "ws_restore", path="cfg.txt")
    assert restored["restored"] and restored["sha256"] == snap["sha256"]


def test_restore_without_snapshot_fails(fctx: OpContext) -> None:
    call(fctx, "ws_write", path="cfg.txt", content="alpha\n")
    with pytest.raises((OperationError, SafetyViolation, OSError)):
        call(fctx, "ws_restore", path="cfg.txt")


def test_modify_line_is_constrained(fctx: OpContext) -> None:
    for bad in ("x\ny", "$(id)", "a;b", ""):
        with pytest.raises(DefinitionError, match="invalid arguments"):
            call(fctx, "fault_file_modify", path="cfg.txt", line=bad)


@pytest.mark.regression
def test_restore_refuses_symlink_target(fctx: OpContext) -> None:
    call(fctx, "ws_write", path="cfg.txt", content="alpha\n")
    call(fctx, "ws_snapshot", path="cfg.txt")
    ws = fctx.ensure_workspace()
    target = ws.root / "cfg.txt"
    target.unlink()
    target.symlink_to("/etc/hostname")
    with pytest.raises((SafetyViolation, OSError)):
        call(fctx, "ws_restore", path="cfg.txt")


def test_chmod_fault_and_recovery(fctx: OpContext) -> None:
    call(fctx, "ws_create_file", name="data.txt", mode="0644")
    fault = call(fctx, "fault_file_chmod", path="data.txt", mode="000")
    assert fault == {"path": "data.txt", "mode_before": "0644", "mode_after": "0000", "confirmed": True}
    if os.geteuid() != 0:  # root bypasses DAC; the probe is meaningful only for a regular user
        assert call(fctx, "ws_probe_access", name="data.txt")["readable"] is False
    call(fctx, "ws_chmod", name="data.txt", mode="0644")
    assert call(fctx, "ws_stat", name="data.txt")["mode"] == "0644"


def test_chmod_fault_not_confirmed_when_mode_unchanged(fctx: OpContext) -> None:
    call(fctx, "ws_create_file", name="data.txt", mode="0400")
    assert call(fctx, "fault_file_chmod", path="data.txt", mode="400")["confirmed"] is False


def test_chmod_fault_mode_is_allowlisted(fctx: OpContext) -> None:
    for bad in ("4755", "777", "0666"):
        with pytest.raises(DefinitionError, match="invalid arguments"):
            call(fctx, "fault_file_chmod", path="data.txt", mode=bad)


# ---------------------------------------------------------------- owned responder (FLT-02)
def test_listener_kill_replace_cycle(fctx: OpContext) -> None:
    started = call(fctx, "proc_listen", name="responder")
    assert started["listening"] and started["port"] in faults.LISTEN_PORTS
    assert call(fctx, "proc_tcp_probe", name="responder")["responds"] is True

    killed = call(fctx, "fault_proc_kill", name="responder")
    assert killed["confirmed"] and killed["returncode"] == -9 and killed["pid"] == started["pid"]
    assert "responder" not in fctx.processes and "responder" in fctx.retired
    assert not fctx.executor.ledger.groups  # the killed group left the ledger

    gone = call(fctx, "proc_tcp_probe", name="responder")
    assert gone["alive"] is False and gone["responds"] is False and gone["port"] == started["port"]

    new = call(fctx, "proc_replace", name="responder")
    assert new["previous_pid"] == started["pid"] and new["port"] == started["port"]
    assert new["pid"] != started["pid"]
    assert call(fctx, "proc_tcp_probe", name="responder")["responds"] is True
    # idempotent retry: a second replace returns the running replacement, spawns nothing
    again = call(fctx, "proc_replace", name="responder")
    assert again["pid"] == new["pid"] and len(fctx.processes) == 1


def test_listener_binds_loopback_only(fctx: OpContext) -> None:
    call(fctx, "proc_listen", name="responder")
    argv = fctx.processes["responder"].popen.args
    assert Path(argv[0]).name == "nc" and list(argv)[1:4] == ["-l", "-k", "127.0.0.1"]


def test_retired_process_is_never_signalled(fctx: OpContext, monkeypatch: pytest.MonkeyPatch) -> None:
    call(fctx, "proc_listen", name="responder")
    call(fctx, "fault_proc_kill", name="responder")
    sent: list[tuple[int, int]] = []
    monkeypatch.setattr(os, "kill", lambda pid, sig: sent.append((pid, sig)))
    monkeypatch.setattr(os, "killpg", lambda pid, sig: sent.append((pid, sig)))
    with pytest.raises(SafetyViolation, match="no process named"):
        call(fctx, "fault_proc_kill", name="responder")
    assert fctx.stop_processes() == []  # cleanup leaves the retired entry alone
    assert sent == []


def test_listener_names_are_single_use(fctx: OpContext) -> None:
    call(fctx, "proc_listen", name="responder")
    with pytest.raises(SafetyViolation, match="already used"):
        call(fctx, "proc_listen", name="responder")
    call(fctx, "fault_proc_kill", name="responder")
    with pytest.raises(SafetyViolation, match="already used"):  # a retired name is not reusable
        call(fctx, "proc_listen", name="responder")


def test_replace_and_probe_refuse_unknown_names(fctx: OpContext) -> None:
    with pytest.raises(SafetyViolation):
        call(fctx, "proc_replace", name="ghost")
    with pytest.raises(SafetyViolation):
        call(fctx, "proc_tcp_probe", name="ghost")
    call(fctx, "proc_start", name="sleeper", seconds=30)
    with pytest.raises(SafetyViolation, match="not a listener"):
        call(fctx, "proc_tcp_probe", name="sleeper")


def test_replace_refuses_a_listener_that_died_by_itself(fctx: OpContext) -> None:
    call(fctx, "proc_listen", name="responder")
    proc = fctx.processes["responder"]
    proc.popen.kill()
    proc.popen.wait(timeout=5)
    with pytest.raises(SafetyViolation, match="exited on its own"):
        call(fctx, "proc_replace", name="responder")


# ---------------------------------------------------------------- default lab service (FLT-01), faked docker
def _res(argv: list[str], rc: int = 0, out: str = "", err: str = "") -> ExecResult:
    return ExecResult(argv, rc, out.encode(), err.encode(), False, False, False, False, 0)


class FakeLab:
    """docker inspect returns the scripted states in order (the last one repeats)."""

    def __init__(self, states: list[str], start_rc: int = 0) -> None:
        self.states = states
        self.start_rc = start_rc
        self.calls: list[tuple[str, ...]] = []

    def _docker(self, *args: str, timeout: float = 0, check: bool = False) -> ExecResult:
        self.calls.append(args)
        if args[0] == "inspect":
            state = self.states.pop(0) if len(self.states) > 1 else self.states[0]
            return _res(list(args), out=state + "\n")
        if args[0] == "start":
            return _res(list(args), rc=self.start_rc, err="" if self.start_rc == 0 else "boom")
        if args[0] == "logs":
            return _res(list(args), err="line1\nlab-web: server.key missing\n")
        return _res(list(args))


@pytest.fixture
def fake_lab(monkeypatch: pytest.MonkeyPatch) -> Any:
    holder: dict[str, FakeLab] = {}

    def install(states: list[str], start_rc: int = 0) -> FakeLab:
        lab = FakeLab(states, start_rc)
        holder["lab"] = lab
        monkeypatch.setattr(faults, "_lab_container", lambda ctx, service: (lab, f"linuxforge-{service}"))
        monkeypatch.setattr(faults, "SETTLE_SECONDS", 0.01)
        return lab

    return install


def test_lab_service_start_is_idempotent(tmp_path: Path, fake_lab: Any) -> None:
    lab = fake_lab(["running"])
    out = call(make_ctx(tmp_path), "lab_service_start", service="web")
    assert out == {"service": "web", "state": "running", "started": False}
    assert not any(c[0] == "start" for c in lab.calls)


def test_lab_service_start_settles_and_confirms(tmp_path: Path, fake_lab: Any) -> None:
    lab = fake_lab(["exited", "running", "running"])
    out = call(make_ctx(tmp_path), "lab_service_start", service="web")
    assert out == {"service": "web", "state": "running", "started": True}
    assert [c[0] for c in lab.calls].count("inspect") == 3  # before, after start, after settling


@pytest.mark.regression
def test_d4_def_001_crash_looping_service_is_not_reported_started(tmp_path: Path, fake_lab: Any) -> None:
    """D4-DEF-001 regression: 'running' for a moment, then restarting/exited, must raise (never ok)."""
    fake_lab(["exited", "running", "restarting"])
    with pytest.raises(OperationError, match=r"did not stay running.*server\.key missing"):
        call(make_ctx(tmp_path), "lab_service_start", service="web")


def test_lab_service_start_reports_docker_failure(tmp_path: Path, fake_lab: Any) -> None:
    fake_lab(["exited"], start_rc=1)
    with pytest.raises(OperationError, match="docker start linuxforge-web failed: boom"):
        call(make_ctx(tmp_path), "lab_service_start", service="web")


def test_fault_lab_stop_confirms_only_running_to_exited(tmp_path: Path, fake_lab: Any) -> None:
    fake_lab(["running", "exited"])
    assert call(make_ctx(tmp_path), "fault_lab_stop", service="dns")["confirmed"] is True
    fake_lab(["exited", "exited"])  # already down: the fault did nothing, so it is not confirmed
    assert call(make_ctx(tmp_path), "fault_lab_stop", service="dns")["confirmed"] is False


def test_lab_service_set_excludes_the_database_and_client() -> None:
    spec = default_registry().get("fault_lab_stop")
    for bad in ("db", "client", "linuxforge-web", "../web"):
        with pytest.raises(DefinitionError, match="invalid arguments"):
            spec.validate_params({"service": bad}, "t")


def test_lab_container_refuses_unlabelled(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from linuxforge.lab import environment

    monkeypatch.setattr(
        environment.Lab, "owned_containers",
        lambda self: [{"name": environment.container_name("web"), "labels": "io.linuxforge.owned=true"}],
    )  # fmt: skip
    with pytest.raises(SafetyViolation, match="not a labelled LinuxForge lab container"):
        faults._lab_container(make_ctx(tmp_path), "web")


# ---------------------------------------------------------------- run container (FLT-10)
def test_container_probes_never_start_a_container(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path)
    for op in ("ctr_health", "fault_ctr_stop", "ctr_start"):
        with pytest.raises(OperationError, match="no lab container"):
            call(ctx, op)
    with pytest.raises(OperationError, match="no lab container"):
        call(ctx, "ctr_sha256", path="state.txt")
    assert ctx.lab_session is None


def test_listen_port_range_is_outside_the_lab_range() -> None:
    assert min(faults.LISTEN_PORTS) > 18998 and max(faults.LISTEN_PORTS) < 20000
