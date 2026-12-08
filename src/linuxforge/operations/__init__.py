"""The production operation registry. Only operations registered here can be named in YAML."""

from __future__ import annotations

from functools import cache

from linuxforge.core.registry import OperationRegistry


@cache
def default_registry() -> OperationRegistry:
    from linuxforge.operations import (
        bash_lab,
        container,
        faults,
        files,
        inspect,
        lab_services,
        process,
        system,
        virtualization,
        workspace,
    )

    reg = OperationRegistry()
    for module in (
        system,
        workspace,
        inspect,
        files,
        process,
        bash_lab,
        container,
        lab_services,
        faults,
        virtualization,
    ):
        module.register(reg)
    return reg
