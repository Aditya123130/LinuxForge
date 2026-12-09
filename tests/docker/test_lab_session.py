"""Lab container (class B) operations and container-only Bash scripts, run in the rootless daemon.

Each test owns one labelled container (``lf-<run>-lab``) that is force-removed afterwards; the
teardown asserts that no container of the run remains.
"""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from linuxforge.backends.docker import LAB_IMAGE, ContainerSpec, DockerBackend
from linuxforge.core.capabilities import lab_image_check
from linuxforge.core.context import OpContext
from linuxforge.core.errors import LinuxForgeError, OperationError, SafetyViolation
from linuxforge.core.executor import BoundedExecutor
from linuxforge.evidence.writer import new_run_id
from linuxforge.operations import default_registry

pytestmark = pytest.mark.docker


@pytest.fixture
def lab_ctx(tmp_path: Path) -> Iterator[OpContext]:
    if os.environ.get("LINUXFORGE_SKIP_DOCKER"):
        pytest.skip("LINUXFORGE_SKIP_DOCKER set")
    ex = BoundedExecutor()
    try:
        DockerBackend(new_run_id(), ex).verify_rootless()
    except (LinuxForgeError, FileNotFoundError, OSError) as exc:
        pytest.skip(f"rootless Docker unavailable: {exc}")
    if lab_image_check(ex).state != "available":
        pytest.skip(f"{LAB_IMAGE} is not built (make lab-image)")
    ctx = OpContext(
        run_id=new_run_id(), executor=ex, state_dir=tmp_path / "state", step_deadline=time.monotonic() + 240
    )
    yield ctx
    report = ctx.close_lab()
    assert report["verified"] and report["remaining"] == [], report


def call(ctx: OpContext, op: str, **args: Any) -> dict[str, Any]:
    spec = default_registry().get(op)
    return spec.check_output(spec.handler(ctx, spec.validate_params(args, "t")))


@pytest.mark.regression
def test_lab_container_is_confined(lab_ctx: OpContext) -> None:
    lab = lab_ctx.lab()
    raw = lab.backend._docker("inspect", "--format", "{{json .HostConfig}}", lab.name).text()
    import json

    hc = json.loads(raw)
    assert hc["Privileged"] is False and hc["NetworkMode"] == "none" and hc["Init"] is True
    assert sorted(hc["CapAdd"]) == ["CAP_CHOWN", "CAP_DAC_OVERRIDE", "CAP_FOWNER", "CAP_SETGID", "CAP_SETUID"]
    assert hc["CapDrop"] == ["ALL"] and not hc["Binds"] and hc["PidMode"] == "" and hc["PidsLimit"] == 128
    assert hc["Memory"] == 128 * 1024 * 1024


def test_account_lifecycle(lab_ctx: OpContext) -> None:
    assert call(lab_ctx, "ctr_group_add", group="lfstaff")["gid"] >= 1000
    u = call(lab_ctx, "ctr_user_add", user="lfalice", groups=["lfstaff"], comment="Lab user")
    assert u["exists"] and u["home_exists"] and "lfstaff" in u["groups"] and u["comment"] == "Lab user"
    pw = call(lab_ctx, "ctr_user_password", user="lfalice")
    assert pw["password_set"] and pw["password_status"] == "P"
    assert all("secret" not in str(r.argv) for r in lab_ctx.exec_log)
    m = call(lab_ctx, "ctr_user_mod", user="lfalice", shell="/bin/sh")
    assert m["shell"] == "/bin/sh"
    lock = call(lab_ctx, "ctr_user_lock", user="lfalice", action="lock")
    assert lock["password_status"] == "L" and lock["shadow_marked"]
    assert call(lab_ctx, "ctr_user_lock", user="lfalice", action="unlock")["password_status"] == "P"
    d = call(lab_ctx, "ctr_user_del", user="lfalice")
    assert not d["exists"] and not d["home_exists"]
    assert not call(lab_ctx, "ctr_group_del", group="lfstaff")["exists"]
    with pytest.raises(OperationError):
        call(lab_ctx, "ctr_user_mod", user="lfnobody", shell="/bin/sh")


def test_ownership_permissions_and_acl(lab_ctx: OpContext) -> None:
    call(lab_ctx, "ctr_user_add", user="lfbob")
    call(lab_ctx, "ctr_user_add", user="lfcarol")
    f = call(lab_ctx, "ctr_create", path="report.txt", mode="0640")
    assert (f["mode"], f["owner"]) == ("0640", "root")
    assert call(lab_ctx, "ctr_chown", path="report.txt", user="lfbob", group="lfbob")["owner"] == "lfbob"
    assert call(lab_ctx, "ctr_access", path="report.txt", user="lfbob") == {
        "path": "report.txt",
        "user": "lfbob",
        "readable": True,
        "writable": True,
    }
    assert not call(lab_ctx, "ctr_access", path="report.txt", user="lfcarol")["readable"]
    acl = call(lab_ctx, "ctr_setfacl", path="report.txt", user="lfcarol", perms="r--")
    assert "user:lfcarol:r--" in acl["entries"] and acl["mask"] == "r--"
    assert call(lab_ctx, "ctr_access", path="report.txt", user="lfcarol")["readable"]
    assert "user:lfcarol:r--" not in call(lab_ctx, "ctr_removeacl", path="report.txt")["entries"]
    assert not call(lab_ctx, "ctr_access", path="report.txt", user="lfcarol")["readable"]


@pytest.mark.parametrize(("umask", "kind", "mode"), [("022", "file", "0644"), ("077", "dir", "0700")])
def test_umask(lab_ctx: OpContext, umask: str, kind: str, mode: str) -> None:
    assert call(lab_ctx, "ctr_umask_create", umask=umask, path="u", kind=kind)["mode"] == mode


def test_container_scripts_positive_paths(lab_ctx: OpContext) -> None:
    def run(script: str, *args: str) -> dict[str, Any]:
        return call(lab_ctx, "ctr_bash_lab_run", script=script, args=list(args))

    assert run("user_create.sh", "lfdave")["results"]["password_status"] == "P"
    assert run("user_create.sh", "lfdave")["exit_code"] == 1  # already exists
    mod = run("user_modify.sh", "lfdave", "lfops", "/bin/sh")["results"]
    assert mod == {"user": "lfdave", "groups": "lfdave,lfops", "shell": "/bin/sh"}
    assert run("user_lock.sh", "lock", "lfdave")["results"]["status"] == "L"
    assert run("user_lock.sh", "unlock", "lfdave")["results"]["status"] == "P"
    assert run("user_lock.sh", "status", "lfnobody")["exit_code"] == 1


@pytest.mark.parametrize(
    "bad",
    [
        {"script": "user_create.sh", "args": ["x"] * 17},
        {"script": "../user_create.sh"},
        {"script": "user_create.sh", "timeout": 999},
        {"script": "user_create.sh", "user": "root"},
    ],
)
def test_container_script_parameters_are_closed(bad: dict[str, Any]) -> None:
    from linuxforge.core.errors import DefinitionError

    with pytest.raises(DefinitionError):
        default_registry().get("ctr_bash_lab_run").validate_params(bad, "t")


@pytest.mark.parametrize(
    "args",
    [
        {"user": "root"},
        {"user": "alice"},
        {"user": "lf-bad"},
        {"user": "lfalice", "shell": "/usr/bin/python3"},
        {"user": "lfalice", "groups": ["wheel"]},
    ],
)
def test_account_names_are_lab_prefixed(args: dict[str, Any]) -> None:
    from linuxforge.core.errors import DefinitionError

    with pytest.raises(DefinitionError):
        default_registry().get("ctr_user_add").validate_params(args, "t")


@pytest.mark.parametrize("path", ["/etc/shadow", "../etc/passwd", "a/../../b"])
def test_lab_paths_stay_under_lab(path: str) -> None:
    from linuxforge.core.errors import DefinitionError

    with pytest.raises(DefinitionError):
        default_registry().get("ctr_stat").validate_params({"path": path}, "t")


def test_unknown_capability_profile_refused() -> None:
    be = DockerBackend(new_run_id())
    with pytest.raises(SafetyViolation, match="profile"):
        be.build_run_argv(ContainerSpec(image=LAB_IMAGE, command=("true",), profile="all"), "x")
    argv = be.build_run_argv(ContainerSpec(image=LAB_IMAGE, command=("true",), init=True), "x")
    assert "--init" in argv and "--privileged" not in argv and "--cap-add" not in argv
