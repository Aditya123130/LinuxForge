"""EXP-009 workspace operations: typed, workspace-confined, no special mode bits."""

from __future__ import annotations

from typing import Any

import pytest

from linuxforge.core.errors import DefinitionError
from linuxforge.operations import default_registry

pytestmark = [pytest.mark.unit, pytest.mark.security]


@pytest.mark.parametrize(
    "args",
    [
        {"name": "probe.txt", "mode": 644},  # integers are refused: YAML would read 0644 as decimal 420
        {"name": "probe.txt", "mode": "4755"},  # setuid
        {"name": "probe.txt", "mode": "1777"},  # sticky
        {"name": "probe.txt", "mode": "0o644"},
        {"name": "probe.txt", "mode": "999"},
        {"name": "../escape", "mode": "0644"},
        {"name": "/etc/passwd", "mode": "0644"},
        {"name": "probe.txt"},
        {"name": "probe.txt", "mode": "0644", "path": "/tmp/x"},
    ],
)
def test_invalid_arguments_rejected(args: dict[str, Any]) -> None:
    with pytest.raises(DefinitionError, match="invalid arguments"):
        default_registry().get("ws_create_file").validate_params(args, "t")


@pytest.mark.parametrize("mode", ["0644", "644", "0000", "0777"])
def test_valid_modes(mode: str) -> None:
    default_registry().get("ws_chmod").validate_params({"name": "probe.txt", "mode": mode}, "t")


def test_workspace_operations_are_native_and_workspace_scoped() -> None:
    for spec in default_registry():
        if spec.name.startswith("ws_"):
            assert spec.side_effect == "workspace" and spec.backends == frozenset({"native"})
            assert "non_root" in spec.requires
            # only workspace-relative paths, modes and bounded data; never a host path or a command
            fields = set(spec.params.model_fields)
            allowed = {"name", "mode", "path", "src", "dst", "target", "content", "lines", "text", "ignore_case"}
            allowed |= {"type", "group", "follow", "archive", "members", "into"}
            assert fields <= allowed, (spec.name, fields)
