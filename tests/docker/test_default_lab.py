"""The default Compose lab (G3, G4): up -> experiments -> FLT-01 -> down, twice from a clean state.

Every published port of every lab container must be bound to 127.0.0.1, the backend network must be
internal, EXP-028/029/033/034/035 must PASS with verified evidence, and `lab down` must leave no
labelled container, network or state directory. The test refuses to touch a lab it did not start.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from linuxforge.backends.docker import DockerBackend
from linuxforge.core.errors import LinuxForgeError
from linuxforge.core.executor import BoundedExecutor
from linuxforge.core.lifecycle import Runner
from linuxforge.core.status import Status
from linuxforge.evidence.verify import verify_bundle
from linuxforge.evidence.writer import new_run_id
from linuxforge.lab.environment import IMAGES, Lab, lab_dir
from linuxforge.operations import default_registry

pytestmark = pytest.mark.docker
DAY3 = ["EXP-028", "EXP-029", "EXP-033", "EXP-034", "EXP-035"]


@pytest.fixture
def clean_lab() -> Iterator[Lab]:
    if os.environ.get("LINUXFORGE_SKIP_DOCKER"):
        pytest.skip("LINUXFORGE_SKIP_DOCKER set")
    ex = BoundedExecutor()
    try:
        DockerBackend(new_run_id(), ex).verify_rootless()
    except (LinuxForgeError, FileNotFoundError, OSError) as exc:
        pytest.skip(f"rootless Docker unavailable: {exc}")
    lab = Lab(ex)
    missing = [i for i in IMAGES.values() if not lab._docker("image", "inspect", i, timeout=20).ok]
    if missing:
        pytest.skip(f"lab images not built (make lab-images): {missing}")
    if lab.owned_containers() or lab.owned_networks():
        pytest.skip("a LinuxForge lab is already up; this test never touches a lab it did not start")
    yield lab
    report = lab.down()
    assert report["verified"], report


def _assert_clean(lab: Lab) -> None:
    assert lab.owned_containers() == []
    assert lab.owned_networks() == []
    assert not lab_dir().exists()


@pytest.mark.timeout(900)
def test_lab_up_twice_from_clean_state(clean_lab: Lab, tmp_path: Path) -> None:
    lab = clean_lab
    for cycle in (1, 2):
        _assert_clean(lab)
        state = lab.up(timeout=180)
        assert set(state["ready"]) == {"db", "https", "registry", "ssh", "dns"}, cycle

        st = lab.status()
        assert st["up"], cycle
        if cycle == 1:  # D7-DEF-002: a second up is refused before creating anything; the lab stays up
            with pytest.raises(LinuxForgeError, match="already up"):
                lab.up(timeout=180)
            assert lab.torn_down is False and lab.status()["up"]
        bindings = lab.port_bindings()
        assert {(b["container"], b["port"]) for b in bindings} == {
            ("linuxforge-web-1", "8080/tcp"), ("linuxforge-web-1", "8443/tcp"), ("linuxforge-ssh-1", "2222/tcp"),
        }  # fmt: skip
        assert all(b["host_ip"] == "127.0.0.1" for b in bindings), bindings
        assert lab.network_internal() == {"frontend": False, "backend": True}

        if cycle == 1:
            runner = Runner(default_registry(), evidence_root=tmp_path / "ev", state_dir=tmp_path / "state")
            for exp_id in DAY3:
                rec = runner.run(exp_id)
                failed = [a.to_dict() for a in rec.assertions if a.outcome != "pass"]
                assert rec.status == Status.PASS, (exp_id, rec.reason, failed)
                assert verify_bundle(Path(rec.evidence_path or "")).ok, exp_id
                text = "".join(p.read_text(errors="replace") for p in Path(rec.evidence_path or "").iterdir())
                assert "PRIVATE KEY" not in text and "BEGIN CERTIFICATE" not in text, exp_id
                assert (lab_dir() / "db_app_password").read_text() not in text, exp_id

            # Day 4 (G4): FLT-01 stops the lab's web service, detects it, starts it again and its cleanup
            # leaves the web service running; the rest of the lab keeps working afterwards.
            rec = runner.run("FLT-01")
            failed = [a.to_dict() for a in rec.assertions if a.outcome != "pass"]
            assert rec.status == Status.PASS, ("FLT-01", rec.reason, failed)
            assert verify_bundle(Path(rec.evidence_path or "")).ok
            assert rec.recovery["recovered"] and rec.cleanup.get("verified") is True
            assert lab.status()["up"]
            again = runner.run("EXP-034")  # HTTPS through the restarted web service
            assert again.status == Status.PASS, again.reason
            _lamp_adversarial(lab)  # hardening campaign (2026-12-08): security campaign D

        report = lab.down()
        assert report["verified"] and report["remaining"] == [], report
        _assert_clean(lab)


@pytest.mark.timeout(300)
@pytest.mark.regression
def test_generic_cleanup_never_touches_the_compose_lab(clean_lab: Lab) -> None:
    """D3-DEF-001: `linuxforge cleanup` removes per-run containers only; the lab belongs to `lab down`."""
    lab = clean_lab
    lab.up(timeout=180)
    report = DockerBackend("cleanup").cleanup()
    assert not [n for n in report["removed"] if n.startswith("linuxforge-")], report
    assert lab.status()["up"]


def _lamp_adversarial(lab: Lab) -> None:
    """Security campaign D against the lab's own LAMP app (127.0.0.1 only, synthetic records, bounded).

    Injection, array parameters, file disclosure, methods, constraint handling (HRD-022), body bound
    (HRD-023), version disclosure (HRD-021) and TLS negative controls (lab CA only, hostname, version)."""
    import http.client
    import socket
    import ssl

    from linuxforge.lab import clients

    plan = lab.plan_from_state(lab.load_state() or {})
    port, ca = plan.https_port, lab_dir() / "ca.crt"

    def req(path: str, method: str = "GET", body: str | None = None) -> clients.HttpResult:
        return clients.https_request(port, ca, path, method=method, body=body)

    for path in (
        "/registry.php?category=system%27%20OR%201=1--",
        "/registry.php?runs=EXP-001%27%20OR%20%271%27=%271",
        "/registry.php?runs[]=EXP-001",
        "/registry.php?category[]=x",
        "/registry.php?category=%3Cscript%3Ealert(1)%3C/script%3E",
        "/registry.php?category=%D1%81ystem",
    ):
        r = req(path)
        assert r.status == 400 and "<script" not in r.body and "Warning" not in r.body, (path, r.status, r.body)
    for path in ("/db.inc", "/x/../db.inc", "/%64b.inc"):
        assert req(path).status == 403, path
    for method in ("PUT", "DELETE", "OPTIONS"):
        assert req("/registry.php", method=method).status == 405, method
    reg = "action=register&run_id=lf-hardening-test1&experiment_id=EXP-001&status=PASS"
    assert req("/registry.php", "POST", reg).status == 201
    dup = req("/registry.php", "POST", reg)
    assert dup.status == 409 and "already registered" in dup.body  # HRD-022 (was 503)
    unknown = req("/registry.php", "POST", reg.replace("EXP-001", "EXP-999").replace("test1", "test2"))
    assert unknown.status == 400 and "unknown experiment" in unknown.body
    assert '"deleted":1' in req("/registry.php", "POST", "action=delete&run_id=lf-hardening-test1").body
    assert req("/registry.php", "POST", "a=" + "x" * 100_000).status == 413  # HRD-023

    ctx = clients.lab_tls_context(ca)
    with socket.create_connection(("127.0.0.1", port), timeout=10) as raw:
        tls = ctx.wrap_socket(raw, server_hostname=clients.WEB_NAME)
        conn = http.client.HTTPConnection(clients.WEB_NAME, port, timeout=10)
        conn.sock = tls
        conn.request("GET", "/registry.php", headers={"Host": clients.WEB_NAME})
        resp = conn.getresponse()
        resp.read()
        assert resp.getheader("X-Powered-By") is None and resp.getheader("Server") == "Apache"  # HRD-021
        assert tls.version() in ("TLSv1.2", "TLSv1.3")
        tls.close()

    def handshake(context: ssl.SSLContext, name: str) -> None:
        with socket.create_connection(("127.0.0.1", port), timeout=10) as raw:
            context.wrap_socket(raw, server_hostname=name).close()

    with pytest.raises(ssl.SSLCertVerificationError):  # the system trust store does not know the lab CA
        handshake(ssl.create_default_context(), clients.WEB_NAME)
    with pytest.raises(ssl.SSLCertVerificationError):  # hostname verification is on
        handshake(clients.lab_tls_context(ca), "evil.example.test")
    old = clients.lab_tls_context(ca)
    old.minimum_version = ssl.TLSVersion.MINIMUM_SUPPORTED
    old.maximum_version = ssl.TLSVersion.TLSv1_1
    with pytest.raises(ssl.SSLError):  # TLS <= 1.1 refused by the server (or the client library)
        handshake(old, clients.WEB_NAME)
