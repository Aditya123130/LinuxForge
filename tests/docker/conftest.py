from __future__ import annotations

import os

import pytest

from linuxforge.backends.docker import DockerBackend
from linuxforge.core.errors import LinuxForgeError
from linuxforge.evidence.writer import new_run_id


@pytest.fixture
def docker_backend() -> DockerBackend:
    if os.environ.get("LINUXFORGE_SKIP_DOCKER"):
        pytest.skip("LINUXFORGE_SKIP_DOCKER set")
    be = DockerBackend(new_run_id())
    try:
        be.verify_rootless()
    except (LinuxForgeError, FileNotFoundError, OSError) as exc:
        pytest.skip(f"rootless Docker unavailable: {exc}")
    yield be
    report = be.cleanup(be.run_id)
    assert report["verified"], report
