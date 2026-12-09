"""Docker backend failure paths with a scripted executor (SAFE-03, SAFE-07): no daemon is contacted.

Each scripted answer stands for what the docker CLI would print; the backend must refuse, report or
clean up exactly as it does against the real rootless daemon (tests/docker cover the live behaviour).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import pytest

import linuxforge.backends.docker as dk
from linuxforge.core.errors import OperationError, SafetyViolation
from linuxforge.core.executor import BoundedExecutor, ExecResult

pytestmark = pytest.mark.unit
RUN = "20261209T000000Z-0000d0c4"


def res(rc: int | None = 0, out: str = "", err: str = "", timed_out: bool = False) -> ExecResult:
    return ExecResult([], rc, out.encode(), err.encode(), False, False, timed_out, False, 1)


class Scripted(BoundedExecutor):
    """Answers each docker invocation through ``answer(argv)``; records every argv."""

    def __init__(self, answer: Callable[[list[str]], ExecResult]) -> None:
        super().__init__()
        self.answer = answer
        self.calls: list[list[str]] = []

    def run(self, argv: Sequence[str], **kw: Any) -> ExecResult:  # type: ignore[override]
        self.calls.append(list(argv))
        return self.answer(list(argv))


def backend(answer: Callable[[list[str]], ExecResult], verified: bool = True) -> tuple[dk.DockerBackend, Scripted]:
    ex = Scripted(answer)
    b = dk.DockerBackend(RUN, executor=ex)
    b._verified = verified
    return b, ex


def test_docker_env_without_runtime_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("XDG_RUNTIME_DIR", raising=False)
    assert set(dk.docker_env()) == {"HOME"}


def test_failed_docker_command_names_the_last_stderr_line_or_exit_code() -> None:
    b, _ = backend(lambda a: res(1, err="first\nError: no such image\n"))
    with pytest.raises(OperationError, match="docker pull failed: Error: no such image"):
        b._docker("pull", "x")
    b, _ = backend(lambda a: res(125))
    with pytest.raises(OperationError, match="exit 125"):
        b._docker("pull", "x")


@pytest.mark.parametrize(
    ("answers", "fragment"),
    [
        ({"context": res(1)}, "is not configured"),
        ({"context": res(0, '"unix:///var/run/docker.sock"')}, "not this user's rootless socket"),
        ({"context": None, "info": res(0, '["name=seccomp,profile=builtin"]')}, "does not report rootless mode"),
    ],
)
def test_verify_rootless_refusals(answers: dict[str, ExecResult | None], fragment: str) -> None:
    good_endpoint = res(0, f'"{dk.expected_endpoint()}"')

    def answer(argv: list[str]) -> ExecResult:
        if argv[1] == "context":
            return answers.get("context") or good_endpoint
        return answers.get("info") or res(0, '["name=rootless"]')

    b, _ = backend(answer, verified=False)
    with pytest.raises(SafetyViolation, match=fragment):
        b.verify_rootless()
    assert not b._verified


def test_timed_out_container_is_force_removed() -> None:
    def answer(argv: list[str]) -> ExecResult:
        if "run" in argv:
            return res(None, timed_out=True)
        if "inspect" in argv:
            return res(1)  # no state available
        return res(0)

    b, ex = backend(answer)
    out = b.run_container(dk.ContainerSpec(image=dk.LAB_IMAGE, command=("true",)))
    assert out.timed_out and out.exit_code is None
    assert any(c[3:5] == ["rm", "--force"] for c in ex.calls)


def test_cleanup_refuses_containers_without_both_labels() -> None:
    listing = (
        '{"ID":"a1","Names":"lf-x-1","Labels":"io.linuxforge.owned=true","State":"exited"}\n'
        f'{{"ID":"b2","Names":"lf-x-2","Labels":"io.linuxforge.owned=true,io.linuxforge.run={RUN}","State":"exited"}}\n'
    )

    def answer(argv: list[str]) -> ExecResult:
        if "ps" in argv:
            return res(0, listing)
        return res(1, err="cannot remove")

    b, ex = backend(answer)
    rep = b.cleanup()
    assert "lf-x-1: label check failed, left in place" in rep["failed"] and "lf-x-2" in rep["failed"]
    assert not rep["verified"]
    assert not any("a1" in c for c in ex.calls if "rm" in c)  # the unlabelled one is never removed


def test_lab_session_start_failure_and_exec_refusals() -> None:
    b, _ = backend(lambda a: res(125, err="docker: Error response from daemon: conflict\n") if "run" in a else res(0))
    s = dk.LabSession(b)
    with pytest.raises(OperationError, match="lab container did not start: docker: Error response"):
        s.start()
    assert s.started  # close() must still look for a half-created container
    b, _ = backend(lambda a: res(0, "sha256:abc\n"))
    s = dk.LabSession(b)
    with pytest.raises(SafetyViolation, match=r"1\.\.32 entries"):
        s.exec([])
    with pytest.raises(SafetyViolation, match="invalid container user name"):
        s.exec(["id"], user="root;id")
    assert s.exec(["id"], user="labuser", stdin=b"x").ok


def test_closing_a_session_that_never_started_is_trivially_clean() -> None:
    b, ex = backend(lambda a: res(0))
    assert dk.LabSession(b).close() == {"created": False, "verified": True, "remaining": []}
    assert ex.calls == []
