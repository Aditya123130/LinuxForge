"""Enforcement tests: each limit is *exercised* and its effect observed (not just configured).

Kept separate from the smoke tests on purpose: passing smoke tests say nothing about enforcement.
Block-I/O throttling is not tested because the rootless daemon on this host reports no io.max
support (recorded as a known limitation, never emulated).
"""

from __future__ import annotations

import pytest

from linuxforge.backends.docker import ContainerSpec, DockerBackend

pytestmark = pytest.mark.docker


def test_memory_limit_triggers_oom_kill(docker_backend: DockerBackend) -> None:
    # dd allocates a 96 MiB buffer and touches it while reading /dev/zero; the limit is 32 MiB without swap.
    r = docker_backend.run_container(
        ContainerSpec(
            image="alpine:latest", memory="32m", command=("dd", "if=/dev/zero", "of=/dev/null", "bs=96M", "count=1")
        )
    )
    assert r.oom_killed is True and r.exit_code == 137, (r.exit_code, r.stderr)
    ok = docker_backend.run_container(
        ContainerSpec(
            image="alpine:latest", memory="32m", command=("dd", "if=/dev/zero", "of=/dev/null", "bs=4M", "count=1")
        )
    )
    assert ok.exit_code == 0 and not ok.oom_killed  # control: same limit, small allocation succeeds


def test_pids_limit_blocks_fork_bomb(docker_backend: DockerBackend) -> None:
    script = (
        "cat /sys/fs/cgroup/pids.max; n=0; for i in $(seq 1 30); do if sleep 5 & then n=$((n+1)); fi; done; "
        "echo started=$n; kill $(jobs -p) 2>/dev/null; exit 0"
    )
    limited = docker_backend.run_container(
        ContainerSpec(image="alpine:latest", pids_limit=8, command=("sh", "-c", script))
    )
    assert limited.stdout.split()[0] == "8"  # configured
    assert "can't fork" in limited.stderr and "started=30" not in limited.stdout  # enforced
    control = docker_backend.run_container(
        ContainerSpec(image="alpine:latest", pids_limit=64, command=("sh", "-c", script))
    )
    assert "started=30" in control.stdout  # same workload succeeds under a higher limit


def test_cpu_quota_throttles(docker_backend: DockerBackend) -> None:
    script = (
        "cat /sys/fs/cgroup/cpu.max; timeout 2 sh -c 'while :; do :; done'; "
        "grep -E '^(usage_usec|nr_throttled)' /sys/fs/cgroup/cpu.stat"
    )
    r = docker_backend.run_container(ContainerSpec(image="alpine:latest", cpus=0.25, command=("sh", "-c", script)))
    lines = r.stdout.splitlines()
    assert lines[0].split() == ["25000", "100000"]  # configured
    stats = dict(line.split() for line in lines[1:])
    usage_s = int(stats["usage_usec"]) / 1e6
    assert int(stats["nr_throttled"]) > 0 and usage_s < 1.0, stats  # 2 s busy loop got ~0.5 s of CPU


def test_network_none_has_only_loopback(docker_backend: DockerBackend) -> None:
    script = "ls /sys/class/net; wget -q -T 2 -O /dev/null http://1.1.1.1/ && echo reachable || echo unreachable"
    r = docker_backend.run_container(ContainerSpec(image="alpine:latest", command=("sh", "-c", script)))
    assert r.stdout.split() == ["lo", "unreachable"]


def test_root_filesystem_is_read_only(docker_backend: DockerBackend) -> None:
    r = docker_backend.run_container(
        ContainerSpec(image="alpine:latest", command=("sh", "-c", "touch /etc/x || echo denied"))
    )
    assert "denied" in r.stdout
