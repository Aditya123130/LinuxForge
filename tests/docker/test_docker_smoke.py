"""Smoke tests: the rootless backend works at all. These prove reachability, not limit enforcement."""

from __future__ import annotations

import pytest

from linuxforge.backends.docker import OWNED_LABEL, RUN_LABEL, ContainerSpec, DockerBackend

pytestmark = pytest.mark.docker


def test_rootless_daemon_verified(docker_backend: DockerBackend) -> None:
    facts = docker_backend.verify_rootless()
    assert facts["endpoint"].startswith("unix:///run/user/") and any("rootless" in s for s in facts["security_options"])


def test_labelled_container_runs_and_is_cleaned(docker_backend: DockerBackend) -> None:
    r = docker_backend.run_container(ContainerSpec(image="alpine:latest", command=("echo", "linuxforge-smoke")))
    assert r.exit_code == 0 and "linuxforge-smoke" in r.stdout
    owned = docker_backend.list_owned(docker_backend.run_id)
    assert [c["name"] for c in owned] == [r.name]
    assert f"{OWNED_LABEL}=true" in owned[0]["labels"] and f"{RUN_LABEL}={docker_backend.run_id}" in owned[0]["labels"]
    report = docker_backend.cleanup(docker_backend.run_id)
    assert report["removed"] == [r.name] and report["verified"]


def test_cleanup_does_not_touch_other_runs(docker_backend: DockerBackend) -> None:
    other = DockerBackend(docker_backend.run_id[:-1] + ("0" if docker_backend.run_id[-1] != "0" else "1"))
    other.verify_rootless()
    mine = docker_backend.run_container(ContainerSpec(image="alpine:latest", command=("true",)))
    theirs = other.run_container(ContainerSpec(image="alpine:latest", command=("true",)))
    try:
        docker_backend.cleanup(docker_backend.run_id)
        assert [c["name"] for c in other.list_owned(other.run_id)] == [theirs.name]
        assert mine.name not in [c["name"] for c in docker_backend.list_owned()]
    finally:
        assert other.cleanup(other.run_id)["verified"]
