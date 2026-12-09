"""FIN-DEF-002: a definition whose assertions are all optional could PASS with every assertion failing.

PASS means "all mandatory assertions passed and cleanup was verified". With no mandatory assertion that
sentence is vacuously true, so a run that checked nothing (or whose every check failed) was reported PASS.
Definitions must now carry at least one mandatory assertion; the loader rejects them otherwise.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from tests.conftest import write_exp

from linuxforge.core.catalogue import DefinitionError
from linuxforge.core.lifecycle import Runner

pytestmark = pytest.mark.regression

OPTIONAL_ONLY = "  - id: a1\n    ref: c.number\n    check: equals\n    expected: 7\n    mandatory: false"


def test_all_optional_assertions_are_rejected(make_runner: Callable[..., Runner], catalogue_dir: Path) -> None:
    write_exp(catalogue_dir, assertions=OPTIONAL_ONLY)
    with pytest.raises(DefinitionError, match="at least one mandatory assertion"):
        make_runner().run("EXP-001")


def test_one_mandatory_assertion_is_enough(make_runner: Callable[..., Runner], catalogue_dir: Path) -> None:
    write_exp(catalogue_dir, assertions=OPTIONAL_ONLY + "\n  - id: a2\n    ref: c.number\n    check: equals\n"
              "    expected: 42")  # fmt: skip
    rec = make_runner().run("EXP-001")
    assert rec.status.value == "PASS"
    assert [a.outcome for a in rec.assertions] == ["fail", "pass"]  # the optional failure is still recorded
