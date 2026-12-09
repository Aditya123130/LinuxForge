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


READ_ONLY = {
    "read_os_release", "read_kernel_identity", "run_uname", "read_cpu_info", "read_memory_info",
    "list_processes", "read_uptime", "discover_devices", "inspect_network_interfaces", "inspect_hostname",
    "inspect_environment", "inspect_directory_layout",
    "package_inventory", "logged_in_users", "journal_recent", "disk_usage_root",
}  # fmt: skip
WORKSPACE = {
    "ws_create_file", "ws_chmod", "ws_stat", "ws_probe_access", "ws_remove", "ws_mkdir", "ws_write",
    "ws_append", "ws_read", "ws_try_read", "ws_copy", "ws_move", "ws_hardlink", "ws_symlink", "ws_stat_entry",
    "ws_list", "ws_remove_entry", "ws_find", "ws_grep", "ws_sha256", "ws_disk_usage", "ws_ownership",
    "ws_chown_to_root", "ws_lsattr", "ws_stat_tool", "ws_tar_create", "ws_tar_extract", "evidence_roundtrip",
    "proc_start", "proc_status", "proc_renice", "proc_signal", "proc_wait", "bash_lab_run",
}  # fmt: skip
LAB = {
    "ctr_group_add", "ctr_group_del", "ctr_user_add", "ctr_user_password", "ctr_user_info", "ctr_user_mod",
    "ctr_user_lock", "ctr_user_del", "ctr_create", "ctr_chown", "ctr_stat", "ctr_access", "ctr_setfacl",
    "ctr_getfacl", "ctr_removeacl", "ctr_umask_create", "ctr_bash_lab_run", "ctr_remove", "ctr_su",
    # Day 5 (EXP-053/054): isolation and cgroup-limit probes, fixed argv inside the run container
    "ctr_cgroup_limits", "ctr_pids_probe", "ctr_pids_reap", "ctr_memory_probe", "ctr_isolation",
}  # fmt: skip
# Default Compose lab (Day 3): probes of the running lab; the one write is undone by cleanup.
LAB_SERVICES_READ = {
    "lab_status", "lab_https_get", "lab_http_get", "lab_ssh_run", "lab_dns_lookup", "lab_dns_reverse",
    "lab_tcp_check", "lab_client_net", "lab_registry_list", "lab_registry_runs",
}  # fmt: skip
LAB_SERVICES_WRITE = {"lab_registry_register", "lab_registry_delete"}
# Day 4 fault injectors, recovery actions and probes (owned files, owned responder, owned containers).
FAULT_NATIVE = {
    "ws_snapshot", "ws_restore", "fault_file_modify", "fault_file_chmod", "proc_listen", "proc_tcp_probe",
    "fault_proc_kill", "proc_replace",
}  # fmt: skip
FAULT_LAB_SERVICE = {"fault_lab_stop", "lab_service_start"}  # one default-lab service, label-verified
FAULT_CTR_WRITE = {"fault_ctr_stop", "ctr_start"}  # this run's own lab container
CTR_PROBES = {"ctr_health", "ctr_sha256"}  # read-only; refuse unless the run already started its container
# Operations flagged probe=True (never mutate; may be a recovery health probe despite the workspace class).
PROBES = {"ws_sha256", "ws_stat", "ws_probe_access", "proc_tcp_probe"}
# Parameter names that would let YAML smuggle in commands, host paths, PIDs or raw options.
FORBIDDEN_PARAMS = {"pid", "command", "cmd", "argv", "shell_command", "script_text", "host_path", "options", "env"}


def test_production_registry_is_an_explicit_closed_set() -> None:
    """Adding an operation must be a deliberate, reviewed change to this list."""
    reg = default_registry()
    assert {s.name for s in reg} == (
        READ_ONLY | WORKSPACE | LAB | LAB_SERVICES_READ | LAB_SERVICES_WRITE
        | FAULT_NATIVE | FAULT_LAB_SERVICE | FAULT_CTR_WRITE | CTR_PROBES
    )  # fmt: skip
    assert {s.name for s in reg if s.probe} == PROBES
    for spec in reg:
        if spec.name in FAULT_LAB_SERVICE:
            assert spec.side_effect == "lab" and spec.backends == frozenset({"docker"})
            assert {"docker_rootless", "lab_running"} <= spec.requires
        elif spec.name in CTR_PROBES:
            assert spec.side_effect == "read_only" and spec.backends == frozenset({"docker"})
            assert {"docker_rootless", "docker_lab_image"} <= spec.requires
        elif spec.name in LAB_SERVICES_READ | LAB_SERVICES_WRITE:  # the Compose lab; never started by an op
            assert spec.backends == frozenset({"docker"})
            assert spec.side_effect == ("lab" if spec.name in LAB_SERVICES_WRITE else "read_only")
            assert {"docker_rootless", "lab_running"} <= spec.requires
        elif spec.name in READ_ONLY:
            assert spec.side_effect == "read_only" and spec.backends == frozenset({"native"})
        elif spec.name in WORKSPACE | FAULT_NATIVE:
            assert spec.side_effect == "workspace" and spec.backends == frozenset({"native"})
            assert "non_root" in spec.requires
        else:  # host-affecting class B work only happens inside the disposable lab container
            assert spec.side_effect == "lab" and spec.backends == frozenset({"docker"})
            assert {"docker_rootless", "docker_lab_image"} <= spec.requires
        assert not FORBIDDEN_PARAMS & set(spec.params.model_fields), spec.name
        assert spec.params.model_config.get("extra") == "forbid", spec.name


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
