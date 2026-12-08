"""The production operation registry. Only operations registered here can be named in YAML."""

from __future__ import annotations

from functools import cache

from linuxforge.core.registry import OperationRegistry


@cache
def default_registry() -> OperationRegistry:
    from linuxforge.operations import system

    reg = OperationRegistry()
    system.register(reg)
    return reg
