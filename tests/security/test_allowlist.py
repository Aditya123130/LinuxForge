"""No generic execution surface exists (ADR-03, SAFE-02, NEG-01)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from tests.conftest import REPO

from linuxforge.backends.docker import ContainerSpec, DockerBackend
from linuxforge.core.errors import SafetyViolation
from linuxforge.core.executor import DEFAULT_ALLOWED_PROGRAMS
from linuxforge.operations import default_registry

pytestmark = pytest.mark.security
SRC = REPO / "src" / "linuxforge"


def test_production_registry_is_minimal() -> None:
    reg = default_registry()
    read_only = {"read_os_release", "read_kernel_identity", "run_uname"}
    workspace = {"ws_create_file", "ws_chmod", "ws_stat", "ws_probe_access", "ws_remove"}
    assert {s.name for s in reg} == read_only | workspace
    for spec in reg:
        assert spec.backends == frozenset({"native"})
        if spec.name in read_only:
            assert spec.side_effect == "read_only" and spec.params.model_fields == {}
        else:  # only a plain file name and permission bits inside the owned workspace
            assert spec.side_effect == "workspace" and set(spec.params.model_fields) <= {"name", "mode"}


@pytest.mark.parametrize(
    "name",
    ["shell", "exec", "run_command", "read_file", "kill", "docker", "docker_run", "write_file", "delete", "sudo"],
)
def test_generic_operations_do_not_exist(name: str) -> None:
    assert name not in default_registry()


def test_allowed_programs_contain_no_interpreters() -> None:
    assert not DEFAULT_ALLOWED_PROGRAMS & {
        "sh",
        "bash",
        "dash",
        "zsh",
        "python3",
        "perl",
        "env",
        "sudo",
        "su",
        "rm",
        "kill",
        "chmod",
        "chown",
        "dd",
        "mount",
        "systemctl",
    }


def test_source_has_no_shell_true_eval_or_unsafe_yaml() -> None:
    for path in SRC.rglob("*.py"):
        tree = ast.parse(path.read_text(), str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "shell":
                pytest.fail(f"{path.name}: shell= keyword used")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                pytest.fail(f"{path.name}: {node.func.id}() used")
            if (
                isinstance(node, ast.Attribute)
                and node.attr in {"system", "popen"}
                and isinstance(node.value, ast.Name)
                and node.value.id == "os"
            ):
                pytest.fail(f"{path.name}: os.{node.attr} used")
            if (
                isinstance(node, ast.Attribute)
                and node.attr in {"load", "unsafe_load", "full_load", "Loader", "UnsafeLoader", "FullLoader"}
                and isinstance(node.value, ast.Name)
                and node.value.id == "yaml"
            ):
                pytest.fail(f"{path.name}: yaml.{node.attr} used")


def test_docker_argv_is_hardened() -> None:
    be = DockerBackend("20261208T000000Z-0000abcd")
    argv = be.build_run_argv(ContainerSpec(image="alpine:latest", command=("true",), cpus=0.5), "lf-x")
    joined = " ".join(argv)
    for required in (
        "--cap-drop ALL",
        "no-new-privileges",
        "--network none",
        "--pids-limit",
        "--memory 64m",
        "--memory-swap 64m",
        "--read-only",
        "--pull never",
        "io.linuxforge.owned=true",
        "io.linuxforge.run=20261208T000000Z-0000abcd",
    ):
        assert required in joined
    options = argv[: argv.index("--")]
    assert argv[argv.index("--") + 1 :] == ["alpine:latest", "true"]  # image and command after the terminator
    forbidden = {
        "--privileged",
        "--pid",
        "--ipc",
        "--uts",
        "--userns",
        "-v",
        "--volume",
        "--mount",
        "--device",
        "--cap-add",
        "--add-host",
        "--security-opt=seccomp=unconfined",
    }
    assert not forbidden & set(options)
    assert "host" not in options and not any("docker.sock" in o for o in options)


@pytest.mark.parametrize(
    "kw",
    [
        {"image": "ubuntu:latest"},
        {"image": "alpine:latest", "memory": "1g"},
        {"image": "alpine:latest", "pids_limit": 0},
        {"image": "alpine:latest", "cpus": 64.0},
        {"image": "alpine:latest", "command": ()},
        {"image": "alpine:latest", "env": {"LD_PRELOAD": "x", "lower": "y"}},
    ],
)
def test_docker_spec_validation(kw: dict[str, object]) -> None:
    args: dict[str, object] = {"command": ("true",)} | kw
    with pytest.raises(SafetyViolation):
        DockerBackend("r1").build_run_argv(ContainerSpec(**args), "lf-x")  # type: ignore[arg-type]


def test_docker_rejects_non_rootless_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    from linuxforge.core.executor import BoundedExecutor, ExecResult

    class Fake(BoundedExecutor):
        def run(self, argv, **kw):  # type: ignore[no-untyped-def,override]
            return ExecResult(list(argv), 0, b'"unix:///var/run/docker.sock"', b"", False, False, False, False, 1)

    with pytest.raises(SafetyViolation, match="not this user's rootless socket"):
        DockerBackend("r1", executor=Fake()).verify_rootless()


def test_catalogue_yaml_files_are_tracked_definitions_only() -> None:
    for p in (REPO / "experiments").rglob("*"):
        assert not p.is_symlink()
        if p.is_file():
            assert p.suffix == ".yaml" and Path(p.name).stem == p.stem
