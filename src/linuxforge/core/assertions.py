"""Deterministic assertion engine. Checks are a closed set; nothing from YAML is evaluated as code.

A missing output, a failed operation or a type mismatch is never treated as success: this holds for the
negative checks too (``not_equals``, ``not_contains``), which fail rather than pass on incompatible types
(LF-REV-002). int and float are comparable with each other; bool is never a number.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from linuxforge.core.schema import AssertionSpec

_MISSING = object()
_TYPES: dict[str, tuple[type, ...]] = {
    "str": (str,),
    "int": (int,),
    "float": (float, int),
    "bool": (bool,),
    "list": (list,),
    "null": (type(None),),
}


@dataclass(frozen=True)
class AssertionResult:
    id: str
    ref: str
    check: str
    expected: Any
    observed: Any
    outcome: str  # "pass" | "fail"
    reason: str
    mandatory: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _lookup(outputs: dict[str, dict[str, Any]], ref: str) -> Any:
    step, *keys = ref.split(".")
    value: Any = outputs.get(step, _MISSING)
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            return _MISSING
        value = value[key]
    return value


def _is_type(value: Any, name: str) -> bool:
    if name in ("int", "float") and isinstance(value, bool):
        return False
    return isinstance(value, _TYPES[name])


def _same_kind(a: Any, b: Any) -> bool:
    """Values that may be compared at all: the same type, or int/float (bool excluded) with each other."""
    if type(a) is type(b):
        return True
    return (
        isinstance(a, (int, float))
        and isinstance(b, (int, float))
        and not isinstance(a, bool)
        and not isinstance(b, bool)
    )


def evaluate(spec: AssertionSpec, outputs: dict[str, dict[str, Any]]) -> AssertionResult:
    observed = _lookup(outputs, spec.ref)
    expected: Any = spec.expected
    if spec.expected_ref is not None:
        expected = _lookup(outputs, spec.expected_ref)
    shown_obs = None if observed is _MISSING else observed
    shown_exp = None if expected is _MISSING else expected
    if spec.check == "type_is":
        shown_exp = spec.type
    elif spec.check == "int_range":
        shown_exp = {"min": spec.min, "max": spec.max}

    def result(ok: bool, reason: str) -> AssertionResult:
        return AssertionResult(
            spec.id,
            spec.ref,
            spec.check,
            shown_exp,
            shown_obs,
            "pass" if ok else "fail",
            reason,
            spec.mandatory,
        )

    if observed is _MISSING:
        return result(False, f"output {spec.ref!r} is missing (operation failed or did not produce it)")
    if spec.expected_ref is not None and expected is _MISSING:
        return result(False, f"reference output {spec.expected_ref!r} is missing")

    c = spec.check
    if c == "present":
        return result(True, "value present")
    if c == "non_empty":
        if observed is None:
            return result(False, "value is null")
        if isinstance(observed, (str, list, dict)):
            ok = len(observed.strip() if isinstance(observed, str) else observed) > 0
            return result(ok, "non-empty" if ok else "value is empty")
        return result(False, f"non_empty applies to strings/lists, got {type(observed).__name__}")
    if c == "type_is":
        if spec.type is None:  # schema guarantees it; fail closed anyway
            return result(False, "type_is without a type")
        ok = _is_type(observed, spec.type)
        return result(ok, "type matches" if ok else f"type is {type(observed).__name__}, expected {spec.type}")
    if c in ("equals", "not_equals"):
        if not _same_kind(observed, expected):  # LF-REV-002: a mismatch fails both checks, never passes one
            return result(False, f"type mismatch: {type(observed).__name__} vs {type(expected).__name__}")
        equal = observed == expected
        if c == "equals":
            return result(equal, "equal" if equal else "values differ")
        return result(not equal, "values differ as required" if not equal else "values are equal")
    if c == "one_of":
        options = expected if isinstance(expected, list) else []
        ok = any(type(observed) is type(o) and observed == o for o in options)
        return result(ok, "value is an allowed option" if ok else "value not in allowed options")
    if c in ("contains", "not_contains"):
        if isinstance(observed, str):
            if not isinstance(expected, str):
                return result(False, f"type mismatch: substring of a str must be a str, got {type(expected).__name__}")
            found = expected in observed
        elif isinstance(observed, list):
            if observed and not any(_same_kind(item, expected) for item in observed):
                return result(False, f"type mismatch: no list item is comparable with {type(expected).__name__}")
            found = any(_same_kind(item, expected) and item == expected for item in observed)
        else:
            return result(False, f"{c} applies to strings/lists, got {type(observed).__name__}")
        if c == "contains":
            return result(found, "contained" if found else "not contained")
        return result(not found, "absent as required" if not found else "unexpectedly contained")
    if c == "int_range":
        if not _is_type(observed, "int"):
            return result(False, f"int_range needs an integer, got {type(observed).__name__}")
        ok = (spec.min is None or observed >= spec.min) and (spec.max is None or observed <= spec.max)
        return result(ok, "within range" if ok else "out of range")
    return result(False, f"unsupported check {c!r}")  # unreachable: schema restricts checks
