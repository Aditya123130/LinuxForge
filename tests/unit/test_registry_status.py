"""Operation registry contracts and status precedence (CORE-006, CORE-017, ADR-10)."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import BaseModel

from linuxforge.core.errors import DefinitionError, OperationError
from linuxforge.core.registry import NoParams, OperationRegistry, OperationSpec
from linuxforge.core.status import STATUS_EXIT, ExitCode, Status, worst

pytestmark = pytest.mark.unit


def _h(ctx: Any, p: Any) -> dict[str, Any]:
    return {}


def spec(**kw: Any) -> OperationSpec:
    base: dict[str, Any] = dict(
        name="sample_op",
        description="d",
        backends=frozenset({"native"}),
        side_effect="read_only",
        params=NoParams,
        outputs={"n": int},
        handler=_h,
    )
    base.update(kw)
    return OperationSpec(**base)


def test_register_and_lookup() -> None:
    reg = OperationRegistry()
    reg.register(spec())
    assert "sample_op" in reg and len(reg) == 1 and reg.get("sample_op").name == "sample_op"


def test_unknown_operation_is_definition_error() -> None:
    with pytest.raises(DefinitionError, match="unknown operation"):
        OperationRegistry().get("shell")


@pytest.mark.parametrize(
    ("kw", "fragment"),
    [
        ({"name": "Bad-Name"}, "invalid operation name"),
        ({"backends": frozenset()}, "no backend"),
        ({"side_effect": "lab"}, "not allowed on 'native'"),
        ({"side_effect": "vm", "backends": frozenset({"docker"})}, "not allowed"),
        ({"default_timeout": 0}, "timeout"),
        ({"default_timeout": 10, "max_timeout": 5}, "timeout"),
        ({"max_timeout": 1000}, "timeout"),
    ],
)
def test_register_rejects_invalid_specs(kw: dict[str, Any], fragment: str) -> None:
    with pytest.raises(ValueError, match=fragment):
        OperationRegistry().register(spec(**kw))


def test_register_rejects_duplicates_and_permissive_params() -> None:
    reg = OperationRegistry()
    reg.register(spec())
    with pytest.raises(ValueError, match="twice"):
        reg.register(spec())

    class Loose(BaseModel):
        x: int = 0

    with pytest.raises(ValueError, match="forbid"):
        OperationRegistry().register(spec(name="loose_op", params=Loose))


@pytest.mark.parametrize(
    ("result", "fragment"),
    [
        ([1], "expected mapping"),
        ({}, "missing"),
        ({"n": 1, "extra": 2}, "unexpected"),
        ({"n": "1"}, "contract violated"),
        ({"n": True}, "contract violated"),  # bool must not satisfy int
    ],
)
def test_output_contract(result: object, fragment: str) -> None:
    with pytest.raises(OperationError, match=fragment):
        spec().check_output(result)


def test_output_contract_accepts_optional() -> None:
    s = spec(outputs={"v": (str, type(None))})
    assert s.check_output({"v": None}) == {"v": None}
    assert s.check_output({"v": "x"}) == {"v": "x"}


def test_params_reject_unknown_arguments() -> None:
    with pytest.raises(DefinitionError, match="invalid arguments"):
        spec().validate_params({"cmd": "rm -rf /"}, "t")


def test_status_precedence() -> None:
    assert worst(Status.PASS, Status.FAIL) == Status.FAIL
    assert worst(Status.FAIL, Status.TIMEOUT) == Status.TIMEOUT
    assert worst(Status.TIMEOUT, Status.ERROR) == Status.ERROR
    assert worst(Status.SKIP, Status.BLOCKED) == Status.BLOCKED
    assert worst(Status.PASS, Status.SKIP) == Status.SKIP
    assert worst(*Status) == Status.ERROR
    with pytest.raises(ValueError):
        worst()


def test_exit_codes_are_distinct_and_stable() -> None:
    assert STATUS_EXIT[Status.PASS] == 0 and STATUS_EXIT[Status.FAIL] == 1
    assert STATUS_EXIT[Status.ERROR] == 3 and STATUS_EXIT[Status.TIMEOUT] == 4
    assert STATUS_EXIT[Status.BLOCKED] == 5 and STATUS_EXIT[Status.SKIP] == 0
    assert ExitCode.USAGE == 2 and ExitCode.INTERRUPTED == 130
