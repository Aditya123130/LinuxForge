"""The production operation registry. Only operations registered here can be named in YAML."""

from __future__ import annotations

from functools import cache

from linuxforge.core.registry import OperationRegistry


@cache
def default_registry() -> OperationRegistry:
    from linuxforge.operations import bash_lab, container, files, inspect, process, system, workspace

    reg = OperationRegistry()
    for module in (system, workspace, inspect, files, process, bash_lab, container):
        module.register(reg)
    return reg
