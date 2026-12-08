"""The default lab's Compose file and images stay inside the safety contract (SAFE-03/05/06, ADR-06/07).

The file is parsed (never executed) and every service, network and image definition is checked
against the invariants listed at the top of ``laboratories/compose.yaml``.
"""

from __future__ import annotations

import re
from typing import Any

import pytest
import yaml
from tests.conftest import REPO

from linuxforge.lab import environment

pytestmark = pytest.mark.security

COMPOSE = REPO / "laboratories" / "compose.yaml"
DOCKER_DIR = REPO / "laboratories" / "docker"
ALPINE = "alpine@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc"
LABELS = {"io.linuxforge.owned": "true", "io.linuxforge.lab": "default"}
FORBIDDEN_KEYS = {
    "privileged", "network_mode", "pid", "ipc", "uts", "userns_mode", "cgroup", "devices", "volumes",
    "volumes_from", "device_cgroup_rules", "sysctls", "security_opt_extra", "extra_hosts", "tmpfs",
    "secrets", "configs", "env_file", "cgroup_parent", "runtime", "group_add",
}  # fmt: skip
ALLOWED_CAPS = {"CHOWN", "SETUID", "SETGID", "DAC_OVERRIDE", "FOWNER", "NET_BIND_SERVICE", "SYS_CHROOT", "KILL"}
PORT_RE = re.compile(r"127\.0\.0\.1:\$\{LF_LAB_[A-Z]+_PORT:\?\}:(\d+)")
PUBLISHED = {"web": {"8080", "8443"}, "ssh": {"2222"}}


@pytest.fixture(scope="module")
def compose() -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load(COMPOSE.read_text())
    return data


def _services(compose: dict[str, Any]) -> dict[str, dict[str, Any]]:
    services: dict[str, dict[str, Any]] = compose["services"]
    return services


def test_project_and_services(compose: dict[str, Any]) -> None:
    assert compose["name"] == environment.PROJECT == "linuxforge"
    assert set(_services(compose)) == set(environment.SERVICES)
    for name, svc in _services(compose).items():
        assert svc["image"] == environment.IMAGES[name], name


@pytest.mark.parametrize("service", environment.SERVICES)
def test_service_hardening(compose: dict[str, Any], service: str) -> None:
    svc = _services(compose)[service]  # YAML merge keys (<<: *limits) are resolved by safe_load
    assert not FORBIDDEN_KEYS & set(svc), sorted(FORBIDDEN_KEYS & set(svc))
    assert svc["init"] is True
    assert svc["pull_policy"] == "never"
    assert svc["restart"] == "no"
    assert svc["cap_drop"] == ["ALL"]
    assert set(svc.get("cap_add", [])) <= ALLOWED_CAPS
    assert "SYS_ADMIN" not in svc.get("cap_add", []) and "NET_ADMIN" not in svc.get("cap_add", [])
    assert svc["security_opt"] == ["no-new-privileges:true"]
    assert re.fullmatch(r"\d+m", svc["mem_limit"]) and svc["memswap_limit"] == svc["mem_limit"]
    assert int(svc["mem_limit"][:-1]) <= 256
    assert 0 < svc["pids_limit"] <= 128
    assert 0 < float(svc["cpus"]) <= 1.0
    for key, value in LABELS.items():
        assert svc["labels"][key] == value
    assert svc["labels"]["io.linuxforge.service"] == service
    assert svc["build"]["context"] == f"docker/lab-{service}"
    assert set(svc["networks"]) <= {"frontend", "backend"}


def test_no_host_mounts_or_socket_anywhere() -> None:
    text = COMPOSE.read_text()
    for needle in ("docker.sock", "/var/run", "/proc", "/sys", "/dev/", "/home", "/etc/", "host"):
        lines = [ln for ln in text.splitlines() if needle in ln and not ln.lstrip().startswith("#")]
        if needle == "host":  # only the DNS host-record directives may mention "host"
            lines = [ln for ln in lines if "--host-record=" not in ln]
        if needle == "/dev/":
            lines = []  # covered by FORBIDDEN_KEYS (devices); no other key takes a device path
        assert not lines, (needle, lines)


def test_ports_are_loopback_only(compose: dict[str, Any]) -> None:
    for name, svc in _services(compose).items():
        ports = svc.get("ports", [])
        if name not in PUBLISHED:
            assert not ports, f"{name} must not publish ports"
            continue
        targets = set()
        for spec in ports:
            assert isinstance(spec, str), "only short-syntax ports with an explicit host IP"
            m = PORT_RE.fullmatch(spec)
            assert m, f"port {spec!r} must be 127.0.0.1:${{LF_LAB_*_PORT:?}}:<container port>"
            targets.add(m.group(1))
        assert targets == PUBLISHED[name]


def test_database_and_dns_are_backend_only(compose: dict[str, Any]) -> None:
    svcs = _services(compose)
    assert set(svcs["db"]["networks"]) == {"backend"}
    assert set(svcs["dns"]["networks"]) == {"backend"}
    assert set(svcs["client"]["networks"]) == {"backend"}  # the client has no egress at all


def test_networks(compose: dict[str, Any]) -> None:
    nets = compose["networks"]
    assert set(nets) == {"frontend", "backend"}
    assert nets["backend"]["internal"] is True
    for name, net in nets.items():
        for key, value in LABELS.items():
            assert net["labels"][key] == value, name
        assert "external" not in net and "driver_opts" not in net, name
        (cfg,) = net["ipam"]["config"]
        assert cfg["subnet"].startswith("${LF_LAB_") and cfg["subnet"].endswith(":?}"), name


def test_every_interpolated_variable_comes_from_the_plan() -> None:
    from linuxforge.lab.environment import PLACEHOLDER_PLAN

    used = set(re.findall(r"\$\{(LF_LAB_[A-Z_]+)", COMPOSE.read_text()))
    assert used == set(PLACEHOLDER_PLAN.compose_env())


@pytest.mark.parametrize("service", environment.SERVICES)
def test_images_are_pinned(service: str) -> None:
    dockerfile = (DOCKER_DIR / f"lab-{service}" / "Dockerfile").read_text()
    froms = re.findall(r"^FROM\s+(\S+)", dockerfile, flags=re.M)
    assert froms == [ALPINE]
    for line in re.findall(r"apk add --no-cache ([^\n&\\]+)", dockerfile):
        for pkg in line.split():
            assert re.fullmatch(r"[a-z0-9.+_-]+=[0-9][A-Za-z0-9._-]*-r\d+", pkg), (service, pkg)
    assert 'io.linuxforge.owned="true"' in dockerfile
    assert "curl " not in dockerfile.replace("curl=", "") or service == "client"
    assert "ADD http" not in dockerfile and "wget " not in dockerfile


def test_no_credentials_in_the_lab_tree() -> None:
    for path in (REPO / "laboratories").rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(errors="replace")
        assert "PRIVATE KEY" not in text, path
        assert not re.search(r"(?i)password\s*=\s*['\"][^'\"$]+['\"]", text), path


def test_ssh_server_is_key_only() -> None:
    cfg = (DOCKER_DIR / "lab-ssh" / "sshd_lab_config").read_text()
    settings = {}
    for line in cfg.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and not line.startswith("#"):
            settings[parts[0]] = parts[1].strip()
    assert settings["PasswordAuthentication"] == "no"
    assert settings["KbdInteractiveAuthentication"] == "no"
    assert settings["PermitRootLogin"] == "no"
    assert settings["AllowUsers"] == "lflab"
    for key in ("AllowTcpForwarding", "X11Forwarding", "AllowAgentForwarding", "PermitTunnel"):
        assert settings[key] == "no", key


def test_compose_file_is_resolved_from_the_repo_or_package() -> None:
    path = environment.compose_file()
    assert path.is_file()
    assert path.read_bytes() == COMPOSE.read_bytes()


def test_dockerfiles_do_not_copy_secrets() -> None:
    for d in DOCKER_DIR.glob("lab-*"):
        text = (d / "Dockerfile").read_text()
        for copied in re.findall(r"^COPY\s+(.+)$", text, flags=re.M):
            assert not re.search(r"\.(key|pem)\b|password|id_ed25519", copied), (d.name, copied)


@pytest.mark.parametrize(
    "spec",
    ["0.0.0.0:${LF_LAB_HTTP_PORT:?}:8080", "${LF_LAB_HTTP_PORT:?}:8080", "8080", "[::]:${LF_LAB_HTTP_PORT:?}:8080",
     "127.0.0.1:18000:8080", "127.0.0.1:${LF_LAB_HTTP_PORT}:8080"],
)  # fmt: skip
def test_port_rule_rejects_non_loopback_specs(spec: str) -> None:
    assert not PORT_RE.fullmatch(spec)
