"""Day 3 lab package: network planning, PKI, strict clients and the lab-service operations' validation.

No Docker is needed here. The PKI and TLS tests run the host ``openssl``/``ssh-keygen`` (argv fixed
in code) inside a temporary directory and a loopback-only TLS server owned by the test.
"""

from __future__ import annotations

import ipaddress
import json
import socket
import ssl
import stat
import struct
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError, SafetyViolation
from linuxforge.core.executor import BoundedExecutor
from linuxforge.lab import clients, environment, pki, plan
from linuxforge.operations import default_registry
from linuxforge.operations.lab_services import parse_dig, run_tag

pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------- plan
def _route_line(dest: str, mask: str) -> str:
    def hexip(ip: str) -> str:
        return f"{struct.unpack('<I', socket.inet_aton(ip))[0]:08X}"

    return f"eth0\t{hexip(dest)}\t00000000\t0001\t0\t0\t0\t{hexip(mask)}\t0\t0\t0"


def test_host_routes_parses_proc_net_route(tmp_path: Path) -> None:
    f = tmp_path / "route"
    header = "Iface\tDestination\tGateway\tFlags\tRefCnt\tUse\tMetric\tMask\tMTU\tWindow\tIRTT"
    f.write_text(
        "\n".join([header, _route_line("0.0.0.0", "0.0.0.0"), _route_line("10.213.7.0", "255.255.255.0")]) + "\n"
    )
    assert plan.host_routes(f) == [ipaddress.IPv4Network("10.213.7.0/24")]  # the default route is skipped
    assert plan.host_routes(tmp_path / "missing") == []


def test_choose_subnets_skips_every_collision() -> None:
    taken = [ipaddress.ip_network("10.213.7.0/24"), ipaddress.ip_network("10.213.8.128/25"),
             ipaddress.ip_network("fd00::/8")]  # fmt: skip
    front, back = plan.choose_subnets(taken)
    assert (str(front), str(back)) == ("10.213.9.0/24", "10.213.10.0/24")
    assert not any(n.overlaps(t) for n in (front, back) for t in taken if t.version == 4)


def test_choose_subnets_refuses_when_everything_collides() -> None:
    with pytest.raises(OperationError, match="no collision-free"):
        plan.choose_subnets([ipaddress.ip_network("10.0.0.0/8")])


def test_choose_ports_skips_a_bound_port() -> None:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        busy = s.getsockname()[1]
        assert not plan.port_is_free(busy)
        chosen = plan.choose_ports(1, [busy, *range(18900, 18999)])
        assert chosen != [busy] and len(chosen) == 1
    with pytest.raises(OperationError):
        plan.choose_ports(1, [])


def test_make_plan_and_compose_env() -> None:
    p = plan.make_plan([], [18000, 18001, 18002])
    assert p.backend_subnet == "10.213.8.0/24" and p.web_ip == "10.213.8.12" and p.client_ip == "10.213.8.20"
    env = p.compose_env()
    assert env["LF_LAB_HTTPS_PORT"] == "18001" and env["LF_LAB_BACKEND_SUBNET"] == "10.213.8.0/24"
    assert all(k.startswith("LF_LAB_") and isinstance(v, str) for k, v in env.items())
    for ip in (p.db_ip, p.dns_ip, p.web_ip, p.ssh_ip, p.client_ip):
        assert ipaddress.ip_address(ip) in ipaddress.ip_network(p.backend_subnet)


# ---------------------------------------------------------------------------- PKI
@pytest.fixture(scope="module")
def lab_pki(tmp_path_factory: pytest.TempPathFactory) -> pki.LabPki:
    root = tmp_path_factory.mktemp("pki")
    root.chmod(0o700)
    p = pki.generate(root, "20261208T000000Z-0000aaaa", BoundedExecutor())
    pki.write_known_hosts(p, 18002)
    return p


def test_pki_files_and_permissions(lab_pki: pki.LabPki) -> None:
    for name in pki.SECRET_FILES:
        mode = stat.S_IMODE(lab_pki.path(name).stat().st_mode)
        assert mode == 0o600, (name, oct(mode))
    assert stat.S_IMODE(lab_pki.path("ca.crt").stat().st_mode) == 0o644
    assert lab_pki.path("authorized_key").read_text() == lab_pki.path("lab_client_ed25519.pub").read_text()
    assert len(lab_pki.path("db_app_password").read_text()) == 48
    kh = lab_pki.path("known_hosts").read_text().split()
    assert kh[0] == "[127.0.0.1]:18002" and kh[1] == "ssh-ed25519"


def test_server_certificate_verifies_against_the_lab_ca(lab_pki: pki.LabPki) -> None:
    ex = BoundedExecutor()
    res = ex.run(
        ["openssl", "verify", "-CAfile", str(lab_pki.path("ca.crt")), str(lab_pki.path("server.crt"))], timeout=30
    )
    assert res.ok, res.text("stderr")
    txt = ex.run(["openssl", "x509", "-in", str(lab_pki.path("server.crt")), "-noout", "-text"], timeout=30).text()
    for name in ("DNS:web.lab.linuxforge.test", "DNS:www.lab.linuxforge.test", "IP Address:127.0.0.1"):
        assert name in txt
    assert "CA:FALSE" in txt and "TLS Web Server Authentication" in txt


# ---------------------------------------------------------------------------- strict TLS client
@pytest.fixture
def tls_server(lab_pki: pki.LabPki) -> Iterator[int]:
    """A loopback HTTPS server presenting the lab certificate (owned by this test)."""
    sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sctx.load_cert_chain(str(lab_pki.path("server.crt")), str(lab_pki.path("server.key")))
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(4)
    srv.settimeout(5)
    stop = threading.Event()

    def serve() -> None:
        while not stop.is_set():
            try:
                conn, _ = srv.accept()
            except OSError:
                return
            try:
                with sctx.wrap_socket(conn, server_side=True) as tls:
                    tls.recv(4096)
                    body = b"lab ok\n"
                    tls.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: "
                                + str(len(body)).encode() + b"\r\nConnection: close\r\n\r\n" + body)  # fmt: skip
            except (ssl.SSLError, OSError):
                continue

    t = threading.Thread(target=serve, daemon=True)
    t.start()
    yield srv.getsockname()[1]
    stop.set()
    srv.close()
    t.join(timeout=5)


def test_tls_context_trusts_only_the_lab_ca(lab_pki: pki.LabPki) -> None:
    ctx = clients.lab_tls_context(lab_pki.path("ca.crt"))
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname
    assert ctx.minimum_version >= ssl.TLSVersion.TLSv1_2
    cas = ctx.get_ca_certs()
    assert len(cas) == 1 and "LinuxForge Lab CA" in json.dumps(cas[0]["subject"])


def test_https_request_verifies_certificate_and_name(lab_pki: pki.LabPki, tls_server: int) -> None:
    r = clients.https_request(tls_server, lab_pki.path("ca.crt"), "/")
    assert r.status == 200 and r.body == "lab ok\n"
    assert r.cert_subject_cn == "web.lab.linuxforge.test" and r.tls_version.startswith("TLSv1.")
    assert "DNS:web.lab.linuxforge.test" in r.cert_san


def test_https_request_rejects_an_untrusted_certificate(lab_pki: pki.LabPki, tls_server: int) -> None:
    with pytest.raises(ssl.SSLCertVerificationError):
        clients.https_request(tls_server, lab_pki.path("ca.crt"), "/", context=ssl.create_default_context())


def test_https_request_rejects_a_wrong_ca(tmp_path: Path, lab_pki: pki.LabPki, tls_server: int) -> None:
    other = pki.generate(tmp_path, "20261208T000000Z-0000bbbb", BoundedExecutor())
    with pytest.raises(ssl.SSLCertVerificationError):
        clients.https_request(tls_server, other.path("ca.crt"), "/")


# ---------------------------------------------------------------------------- strict SSH client
def test_ssh_argv_ignores_user_configuration() -> None:
    argv = clients.ssh_argv(18002, Path("/k"), Path("/kh"), "whoami")
    assert argv[:3] == ["ssh", "-F", "/dev/null"]
    opts = {argv[i + 1] for i, a in enumerate(argv) if a == "-o"}
    for required in ("BatchMode=yes", "IdentitiesOnly=yes", "IdentityAgent=none", "StrictHostKeyChecking=yes",
                     "GlobalKnownHostsFile=/dev/null", "UserKnownHostsFile=/kh", "ForwardAgent=no",
                     "ForwardX11=no", "ClearAllForwardings=yes", "PreferredAuthentications=publickey"):  # fmt: skip
        assert required in opts, required
    assert argv[-2:] == ["lflab@127.0.0.1", "whoami"]
    assert not any(a.startswith(("ProxyCommand", "LocalCommand")) for a in argv)


def test_ssh_run_accepts_only_the_constant_commands() -> None:
    with pytest.raises(ValueError, match="unknown lab ssh command"):
        clients.ssh_run(BoundedExecutor(), 1, Path("/k"), Path("/kh"), "rm -rf /")
    with pytest.raises(ValueError, match="auth"):
        clients.ssh_run(BoundedExecutor(), 1, Path("/k"), Path("/kh"), "whoami", auth="none")
    assert set(clients.SSH_COMMANDS.values()) == {"whoami", "hostname", "uname -s", "id -un", "cat /etc/os-release"}


# ---------------------------------------------------------------------------- environment helpers
def test_container_names_are_closed() -> None:
    assert environment.container_name("web") == "linuxforge-web-1"
    with pytest.raises(SafetyViolation):
        environment.container_name("../../etc")


def test_label_double_check() -> None:
    assert environment._both_labels("a=b,io.linuxforge.owned=true,io.linuxforge.lab=default")
    assert not environment._both_labels("io.linuxforge.owned=true")
    assert not environment._both_labels("io.linuxforge.lab=default")


def test_fresh_lab_dir_refuses_foreign_directories(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    root = environment.lab_dir()
    root.mkdir(parents=True)
    (root / "precious.txt").write_text("not ours")
    lab = environment.Lab.__new__(environment.Lab)
    with pytest.raises(SafetyViolation, match="not a LinuxForge lab directory"):
        lab._fresh_lab_dir()
    assert (root / "precious.txt").exists()


def test_exec_in_bounds_argv() -> None:
    lab = environment.Lab.__new__(environment.Lab)
    with pytest.raises(SafetyViolation):
        lab.exec_in("client", [])
    with pytest.raises(SafetyViolation):
        lab.exec_in("host", ["id"])


# ---------------------------------------------------------------------------- lab-service operations
DIG_OK = """
; <<>> DiG 9.20 <<>> @10.213.8.11 www.lab.linuxforge.test A
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 1
;; ANSWER SECTION:
www.lab.linuxforge.test. 0 IN CNAME web.lab.linuxforge.test.
web.lab.linuxforge.test. 0 IN A 10.213.8.12

;; Query time: 0 msec
"""


def test_parse_dig() -> None:
    out = parse_dig(DIG_OK)
    assert out["status"] == "NOERROR"
    assert [a["type"] for a in out["answers"]] == ["CNAME", "A"]
    assert parse_dig(";; ->>HEADER<<- opcode: QUERY, status: REFUSED, id: 2\n") == {
        "status": "REFUSED",
        "answers": [],
    }
    assert parse_dig(";; connection timed out; no servers could be reached")["status"] == "NO_RESPONSE"


def test_run_tag() -> None:
    assert run_tag("20261208T112727Z-1b5468c7") == "lf-20261208t112727z-1b5468c7"
    with pytest.raises(OperationError):
        run_tag("x")


@pytest.mark.parametrize(
    ("op", "args"),
    [
        ("lab_https_get", {"path": "https://example.com/"}),
        ("lab_https_get", {"path": "/../../etc/passwd?x=1"}),
        ("lab_https_get", {"path": "/", "trust": "none"}),
        ("lab_https_get", {"path": "/", "verify": False}),
        ("lab_ssh_run", {"probe": "cat /etc/shadow"}),
        ("lab_ssh_run", {"command": "whoami"}),
        ("lab_ssh_run", {"auth": "none"}),
        ("lab_dns_lookup", {"name": "a; rm -rf /"}),
        ("lab_dns_lookup", {"name": "web.lab.linuxforge.test", "rtype": "AXFR"}),
        ("lab_tcp_check", {"host": "8.8.8.8", "port": 53}),
        ("lab_tcp_check", {"host": "db", "port": 0}),
        ("lab_dns_reverse", {"service": "client"}),
        ("lab_registry_register", {"experiment_id": "EXP-1; DROP"}),
        ("lab_registry_list", {"category": "a" * 41}),
    ],
)
def test_lab_operations_reject_bad_parameters(op: str, args: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        default_registry().get(op).params.model_validate(args)


def test_lab_operations_need_a_running_lab(tmp_path: Path) -> None:
    spec = default_registry().get("lab_status")
    ctx = OpContext(run_id="20261208T000000Z-0000cccc", executor=BoundedExecutor(), state_dir=tmp_path,
                    step_deadline=time.monotonic() + 30)  # fmt: skip
    with pytest.raises(OperationError, match="not up"):
        spec.handler(ctx, spec.params.model_validate({}))
