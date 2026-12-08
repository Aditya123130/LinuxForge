"""Default-lab service operations (class B: NET-*, SVC-*; EXP-028, 029, 033, 034, 035).

They act on the Compose lab started by ``linuxforge lab up`` (capability ``lab_running``) and never
start, stop or reconfigure it. Every request goes to a 127.0.0.1-bound lab port or runs a fixed argv
inside a lab container on the internal network:

* HTTPS trusts only the lab CA, with host-name checking on. A ``trust: system`` request exists only to
  show that a certificate the system store does not know is *rejected*; verification is never off.
* SSH uses the system client with ``-F /dev/null``, BatchMode, the lab key, a pinned known_hosts and a
  closed command enum (``linuxforge.lab.clients``).
* DNS queries go to the lab dnsmasq from the client container (``dig``); TCP checks use ``nc -z``
  from the client, whose only network is the internal backend (no egress).
* The one write (registering a run in the Experiment Registry) is ``lab`` class and is undone by a
  cleanup step that deletes the same deterministic run tag.

No key, password or certificate private material is ever returned (and so never reaches evidence).
"""

from __future__ import annotations

import ipaddress
import json
import re
import ssl
import tempfile
from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import urlencode

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError
from linuxforge.core.registry import NoParams, OperationRegistry
from linuxforge.lab import clients
from linuxforge.lab.environment import SERVICES, Lab, lab_dir
from linuxforge.lab.pki import LabPki
from linuxforge.lab.plan import LabPlan

LabPath = Annotated[str, StringConstraints(pattern=r"^/[A-Za-z0-9._/-]{0,64}$")]
QueryValue = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9 ._;'=*%-]{0,40}$")]
ExpId = Annotated[str, StringConstraints(pattern=r"^EXP-[0-9]{3}$")]
DnsName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,39}(\.[a-z0-9][a-z0-9-]{0,39}){0,5}\.?$")]
LabHost = Literal["db", "dns", "web", "ssh", "client", "192.0.2.1"]  # 192.0.2.1: TEST-NET-1 egress probe
SERVICE_NAMES = {
    "db": "db.lab.linuxforge.test",
    "dns": "dns.lab.linuxforge.test",
    "web": "web.lab.linuxforge.test",
    "ssh": "ssh.lab.linuxforge.test",
}
MAX_BODY_OUT = 4096
_STATUS_RE = re.compile(r"status: ([A-Z]+)")


class _P(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class HttpsP(_P):
    path: LabPath = "/"
    query: dict[Annotated[str, StringConstraints(pattern=r"^[a-z]{1,12}$")], QueryValue] = Field(
        default_factory=dict, max_length=4
    )
    trust: Literal["lab_ca", "system"] = "lab_ca"


class HttpP(_P):
    path: LabPath = "/"


class SshP(_P):
    probe: clients.SshCommand = "whoami"  # key into the constant command table (never a command string)
    auth: Literal["publickey", "password"] = "publickey"
    known_hosts: Literal["lab", "empty"] = "lab"
    # "unauthorized": a fresh ed25519 key generated for this call only (never in authorized_keys), to show
    # that the lab key - not the network position or the user name - is what grants access (SEC-017)
    client_key: Literal["lab", "unauthorized"] = "lab"


class DnsP(_P):
    name: DnsName
    rtype: Literal["A", "CNAME"] = "A"


class ReverseP(_P):
    service: Literal["db", "dns", "web", "ssh"]


class TcpP(_P):
    host: LabHost
    port: int = Field(ge=1, le=65535)


class RegisterP(_P):
    experiment_id: ExpId
    status: Literal["PASS", "FAIL", "ERROR"] = "PASS"


class RegistryListP(_P):
    category: QueryValue | None = None  # validated again (strictly) by the registry app itself


class RunsP(_P):
    experiment_id: ExpId


# ---------------------------------------------------------------------------- helpers
def _lab(ctx: OpContext) -> tuple[Lab, LabPlan, LabPki]:
    lab = Lab(ctx.executor)
    state = lab.load_state()
    if not state:
        raise OperationError("the default lab is not up (run `linuxforge lab up`)")
    return lab, lab.plan_from_state(state), LabPki(lab_dir())


def run_tag(run_id: str) -> str:
    """Deterministic registry run tag for this LinuxForge run (``lf-`` + lower-case run id)."""
    tag = "lf-" + run_id.lower()
    if not re.fullmatch(r"lf-[a-z0-9-]{8,40}", tag):
        raise OperationError(f"run id {run_id!r} cannot form a registry tag")
    return tag


def _http_out(r: clients.HttpResult) -> dict[str, Any]:
    return {
        "status": r.status,
        "content_type": r.content_type,
        "body": r.body[:MAX_BODY_OUT],
        "truncated": r.truncated or len(r.body) > MAX_BODY_OUT,
    }


def _json_body(r: clients.HttpResult) -> dict[str, Any]:
    try:
        data = json.loads(r.body)
    except json.JSONDecodeError as exc:
        raise OperationError(f"registry returned non-JSON (HTTP {r.status})") from exc
    if not isinstance(data, dict):
        raise OperationError("registry returned an unexpected document")
    return data


def _https(ctx: OpContext, path: str, *, method: str = "GET", body: str | None = None) -> clients.HttpResult:
    _, plan, pki = _lab(ctx)
    return clients.https_request(
        plan.https_port, pki.path("ca.crt"), path, method=method, body=body, timeout=min(10.0, ctx.remaining())
    )


def parse_dig(text: str) -> dict[str, Any]:
    """Status and answer records from ``dig`` default output."""
    m = _STATUS_RE.search(text)
    answers: list[dict[str, str]] = []
    in_answer = False
    for line in text.splitlines():
        if line.startswith(";; ANSWER SECTION:"):
            in_answer = True
            continue
        if in_answer:
            if not line.strip() or line.startswith(";;"):
                break
            parts = line.split()
            if len(parts) >= 5:
                answers.append({"name": parts[0], "type": parts[3], "data": parts[4]})
    return {"status": m.group(1) if m else "NO_RESPONSE", "answers": answers}


# ---------------------------------------------------------------------------- registration
def register(reg: OperationRegistry) -> None:
    ro: dict[str, Any] = {
        "backends": {"docker"},
        "side_effect": "read_only",
        "requires": {"docker_rootless", "lab_running"},
        "default_timeout": 20.0,
        "max_timeout": 60.0,
    }

    @reg.operation(
        "lab_status",
        description="state of the default lab: services running, networks, plan and port bindings",
        params=NoParams,
        outputs={
            "up": bool,
            "services": list,
            "backend_internal": bool,
            "frontend_subnet": str,
            "backend_subnet": str,
            "ips": dict,
            "published": list,
            "published_services": list,
            "all_loopback": bool,
        },
        **ro,
    )
    def lab_status(ctx: OpContext, _: NoParams) -> dict[str, Any]:
        lab, plan, _pki = _lab(ctx)
        st = lab.status()
        bindings = lab.port_bindings()
        internal = lab.network_internal()
        return {
            "up": st["up"],
            "services": sorted(
                c["name"].removeprefix("linuxforge-").removesuffix("-1")
                for c in st["containers"]
                if c["state"] == "running"
            ),
            "backend_internal": internal.get("backend", False),
            "frontend_subnet": plan.frontend_subnet,
            "backend_subnet": plan.backend_subnet,
            "ips": {
                "db": plan.db_ip,
                "dns": plan.dns_ip,
                "web": plan.web_ip,
                "ssh": plan.ssh_ip,
                "client": plan.client_ip,
            },
            "published": [
                {
                    "service": b["container"].removeprefix("linuxforge-").removesuffix("-1"),
                    "port": b["port"],
                    "host_ip": b["host_ip"],
                }
                for b in bindings
            ],
            "published_services": sorted(
                {b["container"].removeprefix("linuxforge-").removesuffix("-1") for b in bindings}
            ),
            "all_loopback": bool(bindings) and all(b["host_ip"] == "127.0.0.1" for b in bindings),
        }

    @reg.operation(
        "lab_https_get",
        description="HTTPS GET from the lab web server, certificate verified against the lab CA",
        params=HttpsP,
        outputs={
            "verified": bool,
            "error": str,
            "status": int,
            "content_type": str,
            "body": str,
            "truncated": bool,
            "tls_version": str,
            "cert_subject_cn": str,
            "cert_issuer_cn": str,
            "cert_san": list,
        },
        **ro,
    )
    def lab_https_get(ctx: OpContext, p: HttpsP) -> dict[str, Any]:
        _, plan, pki = _lab(ctx)
        path = p.path + ("?" + urlencode(sorted(p.query.items())) if p.query else "")
        context = None
        if p.trust == "system":
            context = ssl.create_default_context()  # system anchors only; the lab CA is unknown there
        empty = {"status": 0, "content_type": "", "body": "", "truncated": False, "tls_version": "",
                 "cert_subject_cn": "", "cert_issuer_cn": "", "cert_san": []}  # fmt: skip
        try:
            r = clients.https_request(
                plan.https_port, pki.path("ca.crt"), path, timeout=min(10.0, ctx.remaining()), context=context
            )
        except ssl.SSLCertVerificationError as exc:
            return {"verified": False, "error": f"certificate verification failed: {exc.verify_message}"} | empty
        return {
            "verified": True,
            "error": "",
            **_http_out(r),
            "tls_version": r.tls_version,
            "cert_subject_cn": r.cert_subject_cn,
            "cert_issuer_cn": r.cert_issuer_cn,
            "cert_san": list(r.cert_san),
        }

    @reg.operation(
        "lab_http_get",
        description="plain HTTP GET from the lab web server (127.0.0.1 port)",
        params=HttpP,
        outputs={"status": int, "content_type": str, "body": str, "truncated": bool},
        **ro,
    )
    def lab_http_get(ctx: OpContext, p: HttpP) -> dict[str, Any]:
        _, plan, _pki = _lab(ctx)
        return _http_out(clients.http_request(plan.http_port, p.path, timeout=min(10.0, ctx.remaining())))

    @reg.operation(
        "lab_ssh_run",
        description="run one constant command on the lab SSH server (key-only, pinned host key)",
        params=SshP,
        outputs={"exit_code": int, "ok": bool, "stdout": str, "refused": bool, "reason": str},
        **ro,
    )
    def lab_ssh_run(ctx: OpContext, p: SshP) -> dict[str, Any]:
        _, plan, pki = _lab(ctx)
        known = pki.path("known_hosts") if p.known_hosts == "lab" else Path("/dev/null")
        with tempfile.TemporaryDirectory(prefix="lf-unauth-key-") as tmp:  # 0700, removed on exit
            key = pki.path("lab_client_ed25519")
            if p.client_key == "unauthorized":
                key = Path(tmp) / "unauthorized_ed25519"
                gen = ctx.executor.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "linuxforge-unauthorized",
                                        "-f", str(key)], timeout=min(10.0, ctx.remaining()))  # fmt: skip
                if not gen.ok:
                    raise OperationError("could not generate the throwaway client key")
            res = clients.ssh_run(ctx.executor, plan.ssh_port, key, known, p.probe,
                                  auth=p.auth, timeout=ctx.remaining())  # fmt: skip
        ctx.exec_log.append(res)
        err = res.text("stderr")
        reason = ""
        if "Host key verification failed" in err:
            reason = "host_key_verification_failed"
        elif "Permission denied" in err:
            reason = "permission_denied"
        elif not res.ok:
            reason = "error"
        return {
            "exit_code": res.returncode,
            "ok": res.ok,
            "stdout": res.text().strip()[:MAX_BODY_OUT],
            "refused": reason in ("host_key_verification_failed", "permission_denied"),
            "reason": reason,
        }

    @reg.operation(
        "lab_dns_lookup",
        description="query the lab DNS server (dnsmasq) with dig from the lab client container",
        params=DnsP,
        outputs={"status": str, "answers": list, "addresses": list, "address": str, "target": str, "server": str},
        **ro,
    )
    def lab_dns_lookup(ctx: OpContext, p: DnsP) -> dict[str, Any]:
        lab, plan, _pki = _lab(ctx)
        res = lab.exec_in("client", ["dig", "+time=2", "+tries=1", f"@{plan.dns_ip}", p.name, p.rtype],
                          timeout=min(15.0, ctx.remaining()))  # fmt: skip
        ctx.exec_log.append(res)
        parsed = parse_dig(res.text())
        addresses = [a["data"] for a in parsed["answers"] if a["type"] == "A"]
        targets = [a["data"] for a in parsed["answers"] if a["type"] in ("CNAME", "PTR")]
        return {
            **parsed,
            "addresses": addresses,
            "address": addresses[0] if addresses else "",
            "target": targets[0] if targets else "",
            "server": plan.dns_ip,
        }

    @reg.operation(
        "lab_dns_reverse",
        description="reverse (PTR) lookup of a lab service's planned address on the lab DNS server",
        params=ReverseP,
        outputs={"status": str, "address": str, "target": str, "expected_name": str},
        **ro,
    )
    def lab_dns_reverse(ctx: OpContext, p: ReverseP) -> dict[str, Any]:
        lab, plan, _pki = _lab(ctx)
        ip = getattr(plan, f"{p.service}_ip")
        res = lab.exec_in("client", ["dig", "+time=2", "+tries=1", f"@{plan.dns_ip}", "-x", ip],
                          timeout=min(15.0, ctx.remaining()))  # fmt: skip
        ctx.exec_log.append(res)
        parsed = parse_dig(res.text())
        ptr = [a["data"] for a in parsed["answers"] if a["type"] == "PTR"]
        return {
            "status": parsed["status"],
            "address": ip,
            "target": ptr[0] if ptr else "",
            "expected_name": SERVICE_NAMES[p.service] + ".",
        }

    @reg.operation(
        "lab_tcp_check",
        description="TCP connect test (nc -z) from the lab client container on the internal network",
        params=TcpP,
        outputs={"host": str, "port": int, "reachable": bool},
        **ro,
    )
    def lab_tcp_check(ctx: OpContext, p: TcpP) -> dict[str, Any]:
        lab, plan, _pki = _lab(ctx)
        target = p.host if p.host == "192.0.2.1" else getattr(plan, f"{p.host}_ip")
        res = lab.exec_in("client", ["nc", "-z", "-w", "3", target, str(p.port)], timeout=min(10.0, ctx.remaining()))
        ctx.exec_log.append(res)
        return {"host": p.host, "port": p.port, "reachable": res.ok}

    @reg.operation(
        "lab_client_net",
        description="addresses and routes of the lab client container (ip -4 addr / ip -4 route)",
        params=NoParams,
        outputs={
            "addresses": list,
            "address": str,
            "in_backend_subnet": bool,
            "default_route": bool,
            "routes": list,
            "resolv_nameservers": list,
        },
        **ro,
    )
    def lab_client_net(ctx: OpContext, _: NoParams) -> dict[str, Any]:
        lab, plan, _pki = _lab(ctx)
        addr = lab.exec_in("client", ["ip", "-4", "-o", "addr", "show"], timeout=min(10.0, ctx.remaining()))
        route = lab.exec_in("client", ["ip", "-4", "route", "show"], timeout=min(10.0, ctx.remaining()))
        resolv = lab.exec_in("client", ["cat", "/etc/resolv.conf"], timeout=min(10.0, ctx.remaining()))
        for r in (addr, route, resolv):
            ctx.exec_log.append(r)
            if not r.ok:
                raise OperationError(f"{r.argv[2:]} failed in the lab client")
        addrs = [ln.split()[3].split("/")[0] for ln in addr.text().splitlines() if len(ln.split()) > 3]
        routes = [ln.strip() for ln in route.text().splitlines() if ln.strip()]
        ns = [
            ln.split()[1] for ln in resolv.text().splitlines() if ln.startswith("nameserver ") and len(ln.split()) > 1
        ]
        own = [a for a in addrs if not a.startswith("127.")]
        backend = ipaddress.ip_network(plan.backend_subnet)
        return {
            "addresses": own,
            "address": own[0] if own else "",
            "in_backend_subnet": bool(own) and all(ipaddress.ip_address(a) in backend for a in own),
            "default_route": any(r.startswith("default") for r in routes),
            "routes": routes,
            "resolv_nameservers": ns,
        }

    @reg.operation(
        "lab_registry_list",
        description="list experiments from the Experiment Registry (HTTPS -> PHP -> MariaDB)",
        params=RegistryListP,
        outputs={"status": int, "count": int, "ids": list, "database": str, "error": str},
        **ro,
    )
    def lab_registry_list(ctx: OpContext, p: RegistryListP) -> dict[str, Any]:
        path = "/registry.php" + ("?" + urlencode({"category": p.category}) if p.category is not None else "")
        r = _https(ctx, path)
        data = _json_body(r)
        return {
            "status": r.status,
            "count": int(data.get("count", 0)),
            "ids": [e["id"] for e in data.get("experiments", [])],
            "database": str(data.get("database", "")),
            "error": str(data.get("error", "")),
        }

    @reg.operation(
        "lab_registry_runs",
        description="query registered runs of one experiment from the Experiment Registry",
        params=RunsP,
        outputs={"status": int, "count": int, "this_run": bool, "this_run_status": str},
        **ro,
    )
    def lab_registry_runs(ctx: OpContext, p: RunsP) -> dict[str, Any]:
        r = _https(ctx, f"/registry.php?{urlencode({'runs': p.experiment_id})}")
        data = _json_body(r)
        tag = run_tag(ctx.run_id)
        mine = [row for row in data.get("runs", []) if row.get("run_id") == tag]
        return {
            "status": r.status,
            "count": int(data.get("count", 0)),
            "this_run": bool(mine),
            "this_run_status": str(mine[0]["status"]) if mine else "",
        }

    lab_write: dict[str, Any] = ro | {"side_effect": "lab"}

    @reg.operation(
        "lab_registry_register",
        description="register this run in the Experiment Registry (undone by lab_registry_delete)",
        params=RegisterP,
        outputs={"status": int, "run_tag": str, "registered": bool},
        **lab_write,
    )
    def lab_registry_register(ctx: OpContext, p: RegisterP) -> dict[str, Any]:
        tag = run_tag(ctx.run_id)
        body = urlencode({"action": "register", "run_id": tag, "experiment_id": p.experiment_id, "status": p.status})
        r = _https(ctx, "/registry.php", method="POST", body=body)
        data = _json_body(r)
        return {"status": r.status, "run_tag": tag, "registered": data.get("registered") == tag}

    @reg.operation(
        "lab_registry_delete",
        description="delete this run's registration from the Experiment Registry (cleanup)",
        params=NoParams,
        outputs={"status": int, "run_tag": str, "deleted": int},
        **lab_write,
    )
    def lab_registry_delete(ctx: OpContext, _: NoParams) -> dict[str, Any]:
        tag = run_tag(ctx.run_id)
        r = _https(ctx, "/registry.php", method="POST", body=urlencode({"action": "delete", "run_id": tag}))
        data = _json_body(r)
        if r.status != 200:
            raise OperationError(f"registry delete returned HTTP {r.status}: {data.get('error', '')}")
        return {"status": r.status, "run_tag": tag, "deleted": int(data.get("deleted", 0))}


__all__ = ["SERVICES", "SERVICE_NAMES", "parse_dig", "register", "run_tag"]
