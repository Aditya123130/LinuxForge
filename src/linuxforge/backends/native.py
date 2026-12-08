"""Native backend (environment class A): read-only host inspection plus a project-owned workspace.

The native backend never writes outside ``$XDG_STATE_HOME/linuxforge/work/<run-id>/`` and the
evidence directory, never runs as root and never escalates. Operations bound to this backend are
restricted by the registry to the ``read_only`` and ``workspace`` side-effect classes.
"""

from __future__ import annotations

import sys

from linuxforge.core.registry import BACKEND_ALLOWED_EFFECTS
from linuxforge.safety.guards import running_as_root

NAME = "native"
ALLOWED_EFFECTS = BACKEND_ALLOWED_EFFECTS[NAME]


def available() -> tuple[bool, str]:
    if not sys.platform.startswith("linux"):
        return False, "native backend requires Linux"
    if running_as_root():
        return False, "native backend refuses to run as root"
    return True, "read-only inspection and owned workspace"
