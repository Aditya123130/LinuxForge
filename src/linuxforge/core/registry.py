"""Allowlisted operation registry (ADR-03, CORE-006, CORE-017, SAFE-02).

YAML may only *name* an operation registered here. Each operation declares:
  * the backends it may run on and its side-effect class,
  * a pydantic parameter model (unknown/invalid arguments are rejected at validation time),
  * an output contract (field -> type) enforced on every result,
  * the capabilities it needs (checked before execution),
  * default and maximum timeouts.
There is no generic shell, file-read, kill or Docker-passthrough operation.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from linuxforge.core.errors import DefinitionError, OperationError

if TYPE_CHECKING:
    from linuxforge.core.context import OpContext

SideEffect = Literal["read_only", "workspace", "lab", "vm"]
Backend = Literal["native", "docker", "vm"]

# Which side-effect classes each backend may perform (docs/safety-boundaries.md section 2).
BACKEND_ALLOWED_EFFECTS: Mapping[str, frozenset[str]] = {
    "native": frozenset({"read_only", "workspace"}),
    "docker": frozenset({"read_only", "lab"}),
    "vm": frozenset({"read_only", "vm"}),
}

OP_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,47}$")
MAX_OP_TIMEOUT = 300.0


class NoParams(BaseModel):
    """Parameter model for operations that accept no arguments."""

    model_config = ConfigDict(extra="forbid", frozen=True)


OutputType = type | tuple[type, ...]


@dataclass(frozen=True)
class OperationSpec:
    name: str
    description: str
    backends: frozenset[str]
    side_effect: SideEffect
    params: type[BaseModel]
    outputs: Mapping[str, OutputType]
    handler: Callable[[OpContext, Any], dict[str, Any]]
    requires: frozenset[str] = field(default_factory=frozenset)
    default_timeout: float = 10.0
    max_timeout: float = 60.0
    # True: never changes state (beyond creating the run's own workspace), so the recovery engine may
    # poll it as a health probe or run it as a verify step (side_effect must be read_only or workspace).
    probe: bool = False

    def validate_params(self, args: Mapping[str, Any], source: str) -> BaseModel:
        try:
            return self.params.model_validate(dict(args))
        except ValidationError as exc:
            problems = "; ".join(
                f"{'.'.join(str(p) for p in err['loc']) or '<args>'}: {err['msg']}" for err in exc.errors()
            )
            raise DefinitionError(f"invalid arguments for operation {self.name!r}: {problems}", source) from None

    def check_output(self, result: object) -> dict[str, Any]:
        """Enforce the output contract: exactly the declared keys, each of the declared type."""
        if not isinstance(result, dict):
            raise OperationError(f"operation {self.name!r} returned {type(result).__name__}, expected mapping")
        missing = set(self.outputs) - set(result)
        extra = set(result) - set(self.outputs)
        if missing or extra:
            raise OperationError(
                f"operation {self.name!r} violated its output contract "
                f"(missing={sorted(missing)}, unexpected={sorted(extra)})"
            )
        for key, expected in self.outputs.items():
            value = result[key]
            # bool is a subclass of int: do not let True satisfy an int field or vice versa.
            exp_types = expected if isinstance(expected, tuple) else (expected,)
            ok = any(
                (isinstance(value, t) and not (t is int and isinstance(value, bool)))
                or (value is None and t is type(None))
                for t in exp_types
            )
            if not ok:
                raise OperationError(
                    f"operation {self.name!r} output {key!r} has type {type(value).__name__}, contract violated"
                )
        return result


class OperationRegistry:
    def __init__(self) -> None:
        self._ops: dict[str, OperationSpec] = {}

    def register(self, spec: OperationSpec) -> OperationSpec:
        if not OP_NAME_RE.match(spec.name):
            raise ValueError(f"invalid operation name {spec.name!r}")
        if spec.name in self._ops:
            raise ValueError(f"operation {spec.name!r} registered twice")
        if not spec.backends:
            raise ValueError(f"operation {spec.name!r} declares no backend")
        for backend in spec.backends:
            allowed = BACKEND_ALLOWED_EFFECTS.get(backend)
            if allowed is None or spec.side_effect not in allowed:
                raise ValueError(
                    f"operation {spec.name!r}: side effect {spec.side_effect!r} not allowed on {backend!r}"
                )
        if spec.probe and spec.side_effect not in ("read_only", "workspace"):
            raise ValueError(f"operation {spec.name!r}: a probe must be read_only or workspace class")
        if not (0 < spec.default_timeout <= spec.max_timeout <= MAX_OP_TIMEOUT):
            raise ValueError(f"operation {spec.name!r}: invalid timeout bounds")
        if spec.params.model_config.get("extra") != "forbid":
            raise ValueError(f"operation {spec.name!r}: parameter model must forbid extra fields")
        self._ops[spec.name] = spec
        return spec

    def operation(
        self,
        name: str,
        *,
        description: str,
        backends: frozenset[str] | set[str],
        side_effect: SideEffect,
        outputs: Mapping[str, OutputType],
        params: type[BaseModel] = NoParams,
        requires: frozenset[str] | set[str] = frozenset(),
        default_timeout: float = 10.0,
        max_timeout: float = 60.0,
        probe: bool = False,
    ) -> Callable[[Callable[[OpContext, Any], dict[str, Any]]], Callable[[OpContext, Any], dict[str, Any]]]:
        """Decorator form of :meth:`register`."""

        def deco(
            fn: Callable[[OpContext, Any], dict[str, Any]],
        ) -> Callable[[OpContext, Any], dict[str, Any]]:
            self.register(
                OperationSpec(
                    name=name,
                    description=description,
                    backends=frozenset(backends),
                    side_effect=side_effect,
                    params=params,
                    outputs=dict(outputs),
                    handler=fn,
                    requires=frozenset(requires),
                    default_timeout=default_timeout,
                    max_timeout=max_timeout,
                    probe=probe,
                )
            )
            return fn

        return deco

    def get(self, name: str, source: str | None = None) -> OperationSpec:
        try:
            return self._ops[name]
        except KeyError:
            raise DefinitionError(f"unknown operation {name!r} (not in the allowlisted registry)", source) from None

    def __contains__(self, name: object) -> bool:
        return name in self._ops

    def __iter__(self) -> Iterator[OperationSpec]:
        return iter(sorted(self._ops.values(), key=lambda s: s.name))

    def __len__(self) -> int:
        return len(self._ops)
