"""EXP-001/EXP-002 operation handlers against fixture trees (no host state is modified)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
from tests.conftest import make_ctx

from linuxforge.core.errors import OperationError
from linuxforge.core.executor import BoundedExecutor, ExecResult
from linuxforge.core.registry import NoParams
from linuxforge.operations import default_registry
from linuxforge.operations.system import parse_os_release

pytestmark = pytest.mark.unit


def call(op: str, ctx: Any) -> dict[str, Any]:
    spec = default_registry().get(op)
    return spec.check_output(spec.handler(ctx, NoParams()))


def tree(tmp_path: Path, etc: str | None = None, usr: str | None = None) -> Path:
    root = tmp_path / "root"
    (root / "etc").mkdir(parents=True)
    (root / "usr/lib").mkdir(parents=True)
    if etc is not None:
        (root / "etc/os-release").write_text(etc)
    if usr is not None:
        (root / "usr/lib/os-release").write_text(usr)
    return root


def test_parse_quoting_and_escapes() -> None:
    text = (
        "# comment\n\nNAME=\"Rocky Linux\"\nID=rocky\nPRETTY_NAME='Single quoted'\n"
        'VERSION="9.9 (Blue \\"Onyx\\")"\nHOME_URL="https://x/\\$HOME\\\\"\nEMPTY=\n'
    )
    f, bad = parse_os_release(text)
    assert bad == []
    assert f["NAME"] == "Rocky Linux" and f["ID"] == "rocky" and f["PRETTY_NAME"] == "Single quoted"
    assert f["VERSION"] == '9.9 (Blue "Onyx")' and f["HOME_URL"] == "https://x/$HOME\\" and f["EMPTY"] == ""


@pytest.mark.parametrize(
    "line",
    [
        'NAME="unterminated',
        "NAME='a'b'",
        "NAME=two words",
        "no equals sign",
        "9BAD=x",
        'X="a"b"',
        "X=$(touch /tmp/pwned)",
        "X=`id`",
        'X="trailing\\',
    ],
)
def test_parse_malformed_lines_are_counted_not_executed(line: str) -> None:
    f, bad = parse_os_release(f"ID=ok\n{line}\n")
    assert bad == [2] and f == {"ID": "ok"}


def test_values_are_never_expanded(tmp_path: Path) -> None:
    marker = tmp_path / "pwned"
    f, bad = parse_os_release(f'X="$(touch {marker})"\n')
    assert bad == [] and f["X"] == f"$(touch {marker})" and not marker.exists()


def test_later_assignment_wins() -> None:
    assert parse_os_release("ID=a\nID=b\n")[0]["ID"] == "b"


def test_read_os_release_primary(tmp_path: Path) -> None:
    root = tree(
        tmp_path, etc='ID=ubuntu\nNAME="Ubuntu"\nPRETTY_NAME="Ubuntu 26.04"\nVERSION_ID="26.04"\nID_LIKE=debian\n'
    )
    out = call("read_os_release", make_ctx(tmp_path, fs_root=root))
    assert out["source"] == "/etc/os-release" and out["id"] == "ubuntu" and out["version_id"] == "26.04"
    assert out["id_like"] == ["debian"] and out["id_defaulted"] is False and out["malformed_lines"] == 0


def test_read_os_release_falls_back_to_usr_lib(tmp_path: Path) -> None:
    root = tree(tmp_path, usr="ID=rocky\nVERSION_ID=9.9\n")
    out = call("read_os_release", make_ctx(tmp_path, fs_root=root))
    assert out["source"] == "/usr/lib/os-release" and out["id"] == "rocky"


def test_read_os_release_follows_standard_symlink(tmp_path: Path) -> None:
    root = tree(tmp_path, usr="ID=fedora\n")
    (root / "etc/os-release").symlink_to("../usr/lib/os-release")
    assert call("read_os_release", make_ctx(tmp_path, fs_root=root))["id"] == "fedora"


def test_read_os_release_defaults(tmp_path: Path) -> None:
    root = tree(tmp_path, etc="VERSION_ID=1\ngarbage line\n")
    out = call("read_os_release", make_ctx(tmp_path, fs_root=root))
    assert out["id"] == "linux" and out["id_defaulted"] is True and out["name"] == "Linux"
    assert out["pretty_name"] == "Linux" and out["malformed_lines"] == 1


def test_read_os_release_missing(tmp_path: Path) -> None:
    with pytest.raises(OperationError, match="no readable os-release"):
        call("read_os_release", make_ctx(tmp_path, fs_root=tree(tmp_path)))


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file permissions")
def test_read_os_release_unreadable_falls_back(tmp_path: Path) -> None:
    root = tree(tmp_path, etc="ID=hidden\n", usr="ID=visible\n")
    (root / "etc/os-release").chmod(0)
    try:
        out = call("read_os_release", make_ctx(tmp_path, fs_root=root))
    finally:
        (root / "etc/os-release").chmod(0o644)
    assert out["id"] == "visible"


def test_read_os_release_rejects_non_regular_and_oversize(tmp_path: Path) -> None:
    root = tree(tmp_path)
    (root / "etc/os-release").mkdir()
    with pytest.raises(OperationError, match="not a regular file"):
        call("read_os_release", make_ctx(tmp_path, fs_root=root))
    root2 = tree(tmp_path / "b", etc="ID=x\n" + "#" * 70000 + "\n")
    with pytest.raises(OperationError, match="exceeds"):
        call("read_os_release", make_ctx(tmp_path, fs_root=root2))


def test_kernel_identity_does_not_assume_x86(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = os.uname_result(("Linux", "h", "6.1.0-arm", "#1 SMP", "aarch64"))
    monkeypatch.setattr(os, "uname", lambda: fake)
    root = tmp_path / "r"
    (root / "proc/sys/kernel").mkdir(parents=True)
    (root / "proc/sys/kernel/osrelease").write_text("6.1.0-arm\n")
    (root / "proc/sys/kernel/ostype").write_text("Linux\n")
    out = call("read_kernel_identity", make_ctx(tmp_path, fs_root=root))
    assert out["machine"] == "aarch64" and out["proc_osrelease"] == "6.1.0-arm" and out["proc_ostype"] == "Linux"


def test_kernel_identity_missing_proc(tmp_path: Path) -> None:
    out = call("read_kernel_identity", make_ctx(tmp_path, fs_root=tmp_path / "empty"))
    assert out["proc_osrelease"] is None and out["proc_ostype"] is None and out["pointer_bits"] in (32, 64)


class FakeExecutor(BoundedExecutor):
    def __init__(self, stdout: bytes, rc: int = 0) -> None:
        super().__init__()
        self._out, self._rc = stdout, rc
        self.calls: list[list[str]] = []

    def run(self, argv: Any, **kw: Any) -> ExecResult:  # type: ignore[override]
        self.calls.append(list(argv))
        return ExecResult(list(argv), self._rc, self._out, b"", False, False, False, False, 1)


def test_run_uname_fixed_argv_and_parse(tmp_path: Path) -> None:
    ex = FakeExecutor(b"Linux 6.18.0 riscv64\n")
    out = call("run_uname", make_ctx(tmp_path, executor=ex))
    assert ex.calls == [["uname", "-s", "-r", "-m"]]
    assert out == {"sysname": "Linux", "release": "6.18.0", "machine": "riscv64", "exit_code": 0}


@pytest.mark.parametrize(("stdout", "rc", "fragment"), [(b"Linux 6.1\n", 0, "3"), (b"", 1, "status 1")])
def test_run_uname_errors(tmp_path: Path, stdout: bytes, rc: int, fragment: str) -> None:
    with pytest.raises(OperationError, match=fragment):
        call("run_uname", make_ctx(tmp_path, executor=FakeExecutor(stdout, rc)))


def _host_tree(tmp_path: Path, name: str, etc: str | None, hosts: str | None) -> Path:
    root = tmp_path / "root"
    (root / "proc/sys/kernel").mkdir(parents=True)
    (root / "etc").mkdir()
    (root / "proc/sys/kernel/hostname").write_text(name + "\n")
    if etc is not None:
        (root / "etc/hostname").write_text(etc + "\n")
    if hosts is not None:
        (root / "etc/hosts").write_text(hosts)
    return root


@pytest.mark.parametrize(
    ("name", "etc", "hosts", "expected"),
    [
        ("lab-box", "lab-box", "127.0.1.1 lab-box # local\n", (True, True, False, True, True)),
        ("lab-box.example.test", "other", "# lab-box.example.test\n", (True, True, True, False, False)),
        ("bad_name!", None, None, (True, False, False, False, False)),
        ("(none)", None, "127.0.0.1 localhost\n", (False, False, False, False, False)),
    ],
)
def test_inspect_hostname_records_only_properties(
    tmp_path: Path, name: str, etc: str | None, hosts: str | None, expected: tuple[bool, ...]
) -> None:
    out = call("inspect_hostname", make_ctx(tmp_path, fs_root=_host_tree(tmp_path, name, etc, hosts)))
    got = tuple(out[k] for k in ("hostname_set", "hostname_valid", "fully_qualified", "matches_etc_hostname",
                                 "listed_in_etc_hosts"))  # fmt: skip
    assert got == expected and out["hostname_length"] == len(name)
    assert name not in json.dumps(out)  # the name itself never enters the record
