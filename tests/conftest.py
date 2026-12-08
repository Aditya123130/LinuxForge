"""Shared fixtures. Tests never touch real user state: XDG_STATE_HOME and evidence roots are tmp dirs."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict

from linuxforge.core.capabilities import Check
from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError
from linuxforge.core.executor import BoundedExecutor
from linuxforge.core.lifecycle import Runner
from linuxforge.core.registry import NoParams, OperationRegistry
from linuxforge.safety.guards import Redactor

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _isolate_state(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path_factory.mktemp("state")))
    monkeypatch.delenv("LINUXFORGE_CATALOG", raising=False)


class NoteParams(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    name: str
    text: str = "x"


class SleepParams(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    seconds: float


def build_test_registry(cleanup_fails: bool = False) -> OperationRegistry:
    """Operations that exercise every lifecycle branch without touching the host."""
    reg = OperationRegistry()

    @reg.operation(
        "const_value",
        description="returns constants",
        backends={"native"},
        side_effect="read_only",
        outputs={"text": str, "number": int, "flag": bool},
    )
    def const_value(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        return {"text": "hello", "number": 42, "flag": True}

    @reg.operation(
        "broken_contract",
        description="violates its output contract",
        backends={"native"},
        side_effect="read_only",
        outputs={"text": str},
    )
    def broken_contract(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        return {"text": 1}

    @reg.operation("op_error", description="fails", backends={"native"}, side_effect="read_only", outputs={"text": str})
    def op_error(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        raise OperationError("simulated environmental failure")

    @reg.operation(
        "handler_bug",
        description="raises an unexpected exception",
        backends={"native"},
        side_effect="read_only",
        outputs={"text": str},
    )
    def handler_bug(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        raise ZeroDivisionError("bug")

    @reg.operation(
        "slow",
        description="sleeps cooperatively",
        backends={"native"},
        side_effect="read_only",
        params=SleepParams,
        outputs={"slept": float},
        default_timeout=1.0,
        max_timeout=5.0,
    )
    def slow(ctx: OpContext, p: SleepParams) -> dict[str, Any]:
        end = time.monotonic() + p.seconds
        while time.monotonic() < end:
            ctx.remaining()
            time.sleep(0.01)
        return {"slept": p.seconds}

    @reg.operation(
        "self_signal",
        description="delivers SIGINT to this process",
        backends={"native"},
        side_effect="read_only",
        outputs={"text": str},
    )
    def self_signal(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        import os
        import signal

        os.kill(os.getpid(), signal.SIGINT)
        time.sleep(1)
        return {"text": "not reached"}

    @reg.operation(
        "ws_note",
        description="writes a note into the owned workspace",
        backends={"native"},
        side_effect="workspace",
        params=NoteParams,
        outputs={"name": str},
    )
    def ws_note(ctx: OpContext, p: NoteParams) -> dict[str, Any]:
        ctx.ensure_workspace().write_file(p.name, p.text.encode())
        return {"name": p.name}

    @reg.operation(
        "ws_plant_foreign",
        description="creates an unledgered file in the workspace",
        backends={"native"},
        side_effect="workspace",
        outputs={"name": str},
    )
    def ws_plant_foreign(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        (ws.root / "foreign.txt").write_text("not in the ledger")
        return {"name": "foreign.txt"}

    @reg.operation("ws_cleanup", description="cleanup step", backends={"native"}, side_effect="workspace", outputs={})
    def ws_cleanup(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        if cleanup_fails:
            raise OperationError("simulated cleanup failure")
        return {}

    return reg


EXP_TEMPLATE = """\
schema_version: 1
id: {id}
name: Test experiment
description: A synthetic experiment used by the test suite.
backend: native
requires: []
timeout_seconds: {timeout}
syllabus: [U2-09]
requirements: [CORE-001]
operations:
{operations}
assertions:
{assertions}
{cleanup}
"""


def write_exp(
    root: Path,
    exp_id: str = "EXP-001",
    operations: str = "  - id: c\n    op: const_value",
    assertions: str = "  - id: a1\n    ref: c.number\n    check: equals\n    expected: 42",
    cleanup: str = "",
    timeout: float = 10,
    category: str = "system",
) -> Path:
    d = root / category
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{exp_id}.yaml"
    p.write_text(
        EXP_TEMPLATE.format(id=exp_id, operations=operations, assertions=assertions, cleanup=cleanup, timeout=timeout)
    )
    return p


def all_available(names: set[str]) -> list[Check]:
    return [Check(n, "configured", "available", "test probe") for n in sorted(names)]


@pytest.fixture
def catalogue_dir(tmp_path: Path) -> Path:
    d = tmp_path / "catalogue"
    d.mkdir()
    return d


@pytest.fixture
def make_runner(tmp_path: Path, catalogue_dir: Path) -> Iterator[Callable[..., Runner]]:
    def factory(
        registry: OperationRegistry | None = None, probe: Callable[[set[str]], list[Check]] = all_available, **kw: Any
    ) -> Runner:
        return Runner(
            registry or build_test_registry(),
            evidence_root=tmp_path / "evidence",
            state_dir=tmp_path / "state",
            catalogue_root=catalogue_dir,
            capability_probe=probe,
            redactor=Redactor(hostname="testhost", username="testuser", home="/home/testuser", ipv4=[]),
            **kw,
        )

    yield factory


def make_ctx(
    tmp_path: Path, fs_root: Path | None = None, executor: BoundedExecutor | None = None, seconds: float = 10.0
) -> OpContext:
    return OpContext(
        run_id="20261208T000000Z-0000abcd",
        executor=executor or BoundedExecutor(),
        state_dir=tmp_path / "state",
        step_deadline=time.monotonic() + seconds,
        fs_root=fs_root or Path("/"),
    )
