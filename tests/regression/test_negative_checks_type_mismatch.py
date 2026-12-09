"""LF-REV-002 regression: a type mismatch must fail the negative checks, never pass them.

``not_equals`` computed ``equal = same_kind and observed == expected`` and returned ``not equal``, so any
incompatible pair ("OK" vs 5, True vs 1) passed. ``not_contains`` had the same shape ("abc" does not contain
5). The module contract is that a type mismatch is never treated as success; a mandatory negative check
that passed this way could turn a run PASS.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from tests.conftest import write_exp

from linuxforge.core.assertions import evaluate
from linuxforge.core.lifecycle import Runner
from linuxforge.core.schema import AssertionSpec

pytestmark = [pytest.mark.regression, pytest.mark.security]


@pytest.mark.parametrize(
    ("check", "observed", "expected"),
    [
        ("not_equals", "OK", 5),  # str vs int
        ("not_equals", True, 1),  # bool is not a number
        ("not_equals", 0, False),
        ("not_equals", None, "x"),
        ("not_equals", [1], 1),
        ("equals", True, 1),
        ("not_contains", "abc", 5),  # a str can only contain a str
        ("not_contains", ["a", "b"], 5),  # no item is comparable with an int
        ("not_contains", [True], 1),
        ("contains", "abc", 5),
    ],
)
def test_incompatible_types_fail(check: str, observed: Any, expected: Any) -> None:
    r = evaluate(AssertionSpec(id="a", ref="s.v", check=check, expected=expected), {"s": {"v": observed}})
    assert r.outcome == "fail"
    assert "type mismatch" in r.reason


@pytest.mark.parametrize(
    ("check", "observed", "expected", "outcome"),
    [
        ("not_equals", 5, 6, "pass"),
        ("not_equals", 1.5, 2, "pass"),  # int/float stay comparable
        ("not_equals", 5, 5.0, "fail"),
        ("equals", 5, 5.0, "pass"),
        ("not_equals", "a", "b", "pass"),
        ("not_contains", "abc", "z", "pass"),
        ("not_contains", ["a", "b"], "c", "pass"),
        ("not_contains", [], 5, "pass"),  # nothing is contained in an empty list
        ("not_contains", [1, 2], 3, "pass"),
        ("not_contains", [1.0], 1, "fail"),  # 1.0 == 1 under the int/float rule
    ],
)
def test_compatible_types_keep_their_meaning(check: str, observed: Any, expected: Any, outcome: str) -> None:
    r = evaluate(AssertionSpec(id="a", ref="s.v", check=check, expected=expected), {"s": {"v": observed}})
    assert r.outcome == outcome, r.reason


def test_mismatch_through_expected_ref_fails() -> None:
    spec = AssertionSpec(id="a", ref="s.v", check="not_equals", expected_ref="s.w")
    assert evaluate(spec, {"s": {"v": "OK", "w": 5}}).outcome == "fail"
    assert evaluate(spec, {"s": {"v": 4, "w": 5}}).outcome == "pass"


@pytest.mark.parametrize(
    "assertion",
    [
        '  - id: a1\n    ref: c.number\n    check: not_equals\n    expected: "42"',  # int vs str
        "  - id: a1\n    ref: c.flag\n    check: not_equals\n    expected: 1",  # bool vs int
        "  - id: a1\n    ref: c.text\n    check: not_equals\n    expected_ref: c.number",  # str vs int by reference
        "  - id: a1\n    ref: c.text\n    check: not_contains\n    expected: 5",
    ],
)
def test_a_mandatory_mismatched_negative_check_makes_the_run_fail(
    make_runner: Callable[..., Runner], catalogue_dir: Path, assertion: str
) -> None:
    write_exp(catalogue_dir, assertions=assertion)
    rec = make_runner().run("EXP-001")
    assert [a.outcome for a in rec.assertions] == ["fail"]
    assert rec.status.value == "FAIL"


def test_a_valid_negative_check_still_passes_the_run(make_runner: Callable[..., Runner], catalogue_dir: Path) -> None:
    write_exp(catalogue_dir, assertions="  - id: a1\n    ref: c.number\n    check: not_equals\n    expected: 41.5")
    rec = make_runner().run("EXP-001")
    assert rec.status.value == "PASS"
