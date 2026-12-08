"""Assertion engine (CORE-010): a missing value, error or type mismatch is never success."""

from __future__ import annotations

from typing import Any

import pytest

from linuxforge.core.assertions import evaluate
from linuxforge.core.schema import AssertionSpec

pytestmark = pytest.mark.unit

OUT: dict[str, dict[str, Any]] = {
    "s": {"text": "abc", "empty": "  ", "n": 5, "f": 1.5, "flag": True, "none": None, "lst": [1], "same": "abc"}
}


def ev(**kw: Any) -> tuple[str, str]:
    r = evaluate(AssertionSpec.model_validate({"id": "a", **kw}), OUT)
    return r.outcome, r.reason


@pytest.mark.parametrize(
    ("kw", "outcome"),
    [
        ({"ref": "s.text", "check": "equals", "expected": "abc"}, "pass"),
        ({"ref": "s.text", "check": "equals", "expected": "abd"}, "fail"),
        ({"ref": "s.n", "check": "equals", "expected": "5"}, "fail"),  # no type coercion
        ({"ref": "s.flag", "check": "equals", "expected": 1}, "fail"),  # bool is not int
        ({"ref": "s.n", "check": "equals", "expected": 5.0}, "pass"),  # numeric equality allowed
        ({"ref": "s.text", "check": "equals", "expected_ref": "s.same"}, "pass"),
        ({"ref": "s.text", "check": "equals", "expected_ref": "s.missing"}, "fail"),
        ({"ref": "s.text", "check": "not_equals", "expected": "x"}, "pass"),
        ({"ref": "s.text", "check": "not_equals", "expected": "abc"}, "fail"),
        ({"ref": "s.text", "check": "non_empty"}, "pass"),
        ({"ref": "s.empty", "check": "non_empty"}, "fail"),
        ({"ref": "s.none", "check": "non_empty"}, "fail"),
        ({"ref": "s.n", "check": "non_empty"}, "fail"),
        ({"ref": "s.lst", "check": "non_empty"}, "pass"),
        ({"ref": "s.none", "check": "present"}, "pass"),
        ({"ref": "s.text", "check": "type_is", "type": "str"}, "pass"),
        ({"ref": "s.flag", "check": "type_is", "type": "int"}, "fail"),
        ({"ref": "s.n", "check": "type_is", "type": "float"}, "pass"),
        ({"ref": "s.none", "check": "type_is", "type": "null"}, "pass"),
        ({"ref": "s.text", "check": "one_of", "expected": ["x", "abc"]}, "pass"),
        ({"ref": "s.n", "check": "one_of", "expected": ["5"]}, "fail"),
        ({"ref": "s.n", "check": "int_range", "min": 1, "max": 5}, "pass"),
        ({"ref": "s.n", "check": "int_range", "min": 6}, "fail"),
        ({"ref": "s.f", "check": "int_range", "max": 9}, "fail"),
        ({"ref": "s.flag", "check": "int_range", "max": 9}, "fail"),
    ],
)
def test_checks(kw: dict[str, Any], outcome: str) -> None:
    assert ev(**kw)[0] == outcome


@pytest.mark.parametrize("ref", ["s.missing", "absent.value"])
def test_missing_output_fails_for_every_check(ref: str) -> None:
    for kw in ({"check": "present"}, {"check": "non_empty"}, {"check": "not_equals", "expected": "zzz"}):
        outcome, reason = ev(ref=ref, **kw)
        assert outcome == "fail" and "missing" in reason


def test_result_records_expected_and_observed() -> None:
    r = evaluate(AssertionSpec(id="a", ref="s.n", check="int_range", min=1, max=3, mandatory=False), OUT)
    d = r.to_dict()
    assert d["observed"] == 5 and d["expected"] == {"min": 1, "max": 3} and d["mandatory"] is False
