"""Lab network planning (ADR-07): subnets that collide with nothing, ports free on 127.0.0.1.

Subnets are taken from a fixed candidate list of private /24s and rejected if they overlap any
IPv4 route of the host (``/proc/net/route``) or any subnet of an existing Docker network in the
rootless daemon. Ports are chosen by actually binding them on 127.0.0.1 (then releasing them).
Nothing here changes host or Docker state.
"""

from __future__ import annotations

import ipaddress
import socket
import struct
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

from linuxforge.core.errors import OperationError

CANDIDATE_SUBNETS = tuple(f"10.213.{n}.0/24" for n in range(7, 64))
PORT_RANGE = range(18000, 18999)
HOST_OFFSETS = {"db": 10, "dns": 11, "web": 12, "ssh": 13, "client": 20}


def host_routes(route_file: Path = Path("/proc/net/route")) -> list[ipaddress.IPv4Network]:
    """IPv4 destinations of the host routing table (the default route is skipped)."""
    nets: list[ipaddress.IPv4Network] = []
    try:
        lines = route_file.read_text().splitlines()[1:]
    except OSError:
        return nets
    for line in lines:
        f = line.split()
        if len(f) < 8:
            continue
        dest = socket.inet_ntoa(struct.pack("<I", int(f[1], 16)))
        mask = socket.inet_ntoa(struct.pack("<I", int(f[7], 16)))
        net = ipaddress.IPv4Network(f"{dest}/{mask}", strict=False)
        if net.prefixlen:
            nets.append(net)
    return nets


def choose_subnets(
    taken: Iterable[ipaddress.IPv4Network | ipaddress.IPv6Network], count: int = 2
) -> list[ipaddress.IPv4Network]:
    used = [n for n in taken if isinstance(n, ipaddress.IPv4Network)]
    chosen: list[ipaddress.IPv4Network] = []
    for cand in CANDIDATE_SUBNETS:
        net = ipaddress.IPv4Network(cand)
        if any(net.overlaps(u) for u in used + chosen):
            continue
        chosen.append(net)
        if len(chosen) == count:
            return chosen
    raise OperationError("no collision-free lab subnet left in the candidate list")


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def choose_ports(count: int = 3, candidates: Iterable[int] = PORT_RANGE) -> list[int]:
    ports = []
    for p in candidates:
        if port_is_free(p):
            ports.append(p)
            if len(ports) == count:
                return ports
    raise OperationError("no free 127.0.0.1 ports for the lab")


@dataclass(frozen=True)
class LabPlan:
    frontend_subnet: str
    backend_subnet: str
    db_ip: str
    dns_ip: str
    web_ip: str
    ssh_ip: str
    client_ip: str
    http_port: int
    https_port: int
    ssh_port: int

    def compose_env(self) -> dict[str, str]:
        """The LF_LAB_* variables that ``laboratories/compose.yaml`` interpolates."""
        return {f"LF_LAB_{k.upper()}": str(v) for k, v in asdict(self).items()}

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def make_plan(taken: Iterable[ipaddress.IPv4Network | ipaddress.IPv6Network], ports: list[int]) -> LabPlan:
    front, back = choose_subnets(taken, 2)
    ip = {name: str(back.network_address + off) for name, off in HOST_OFFSETS.items()}
    return LabPlan(
        frontend_subnet=str(front),
        backend_subnet=str(back),
        db_ip=ip["db"],
        dns_ip=ip["dns"],
        web_ip=ip["web"],
        ssh_ip=ip["ssh"],
        client_ip=ip["client"],
        http_port=ports[0],
        https_port=ports[1],
        ssh_port=ports[2],
    )
