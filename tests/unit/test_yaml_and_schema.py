"""Strict YAML loading and experiment schema (CORE-001..CORE-005, NEG-01, NEG-02)."""

from __future__ import annotations

import pytest

from linuxforge.core.errors import DefinitionError
from linuxforge.core.schema import parse_experiment, resolve
from linuxforge.core.yamlsafe import MAX_BYTES, MAX_DEPTH, load_strict
from linuxforge.operations import default_registry

pytestmark = pytest.mark.unit

VALID = b"""
schema_version: 1
id: EXP-001
name: Valid experiment
description: A valid definition for schema tests.
backend: native
timeout_seconds: 30
syllabus: [U2-09]
requirements: [SYS-001]
operations:
  - id: osr
    op: read_os_release
assertions:
  - id: a1
    ref: osr.id
    check: non_empty
"""


def load(data: bytes) -> object:
    return load_strict(data, "t.yaml")


def test_valid_definition_parses_and_resolves() -> None:
    exp = parse_experiment(load(VALID), "t.yaml")
    ops, cleanup = resolve(exp, default_registry(), "t.yaml")
    assert exp.id == "EXP-001" and [r.spec.name for r in ops] == ["read_os_release"] and cleanup == []


@pytest.mark.parametrize(
    ("doc", "fragment"),
    [
        (b"a: 1\na: 2\n", "duplicate key"),
        (b"a: &x [1]\nb: *x\n", "alias"),
        (b"a: !!python/object/apply:os.system ['true']\n", "tag"),
        (b"a: !!binary aGVsbG8=\n", "tag"),
        (b"a: !!set {x}\n", "tag"),
        (b"a: 2024-01-01\n", "tag"),  # implicit timestamp is not a core JSON-like type
        (b"a: !custom 1\n", "tag"),
        (b"? [1, 2]\n: v\n", "key"),
        (b"1: v\n", "key"),
        (b"a: 1\n---\nb: 2\n", "document"),
        (b"\xff\xfe\x00bad", "UTF-8"),
        (b"a: [1, 2\n", "YAML"),
    ],
)
def test_unsafe_or_malformed_yaml_rejected(doc: bytes, fragment: str) -> None:
    with pytest.raises(DefinitionError) as exc:
        load(doc)
    assert fragment.lower() in str(exc.value).lower()


def test_size_limit() -> None:
    with pytest.raises(DefinitionError, match="bytes"):
        load(b"a: '" + b"x" * MAX_BYTES + b"'\n")


def test_depth_limit() -> None:
    doc = "a: " + "[" * (MAX_DEPTH + 2) + "]" * (MAX_DEPTH + 2) + "\n"
    with pytest.raises(DefinitionError, match="nesting"):
        load(doc.encode())


@pytest.mark.parametrize("doc", [b"[" * 30000 + b"]" * 30000, b"a: " + b"[" * 30000])
@pytest.mark.regression
def test_deep_nesting_within_size_limit_is_rejected_not_crashed(doc: bytes) -> None:
    """D1-DEF-006: PyYAML's recursive composer must never see an over-deep document."""
    assert len(doc) <= MAX_BYTES
    with pytest.raises(DefinitionError, match="nesting"):
        load(doc)


def test_node_limit() -> None:
    doc = "a: [" + ", ".join(["1"] * 5000) + "]\n"
    with pytest.raises(DefinitionError, match="nodes"):
        load(doc.encode())


def _with(replace: str, by: str) -> dict[str, object]:
    data = load(VALID.replace(replace.encode(), by.encode()))
    assert isinstance(data, dict)
    return data


@pytest.mark.parametrize(
    ("old", "new", "fragment"),
    [
        ("schema_version: 1", "schema_version: 2", "unsupported schema_version"),
        ("schema_version: 1", "schema_version: '1'", "schema_version"),
        ("id: EXP-001", "id: EXP-1", "id"),
        ("backend: native", "backend: host", "backend"),
        ("timeout_seconds: 30", "timeout_seconds: 601", "timeout_seconds"),
        ("timeout_seconds: 30", "timeout_seconds: '30'", "timeout_seconds"),
        ("syllabus: [U2-09]", "syllabus: [U9-01]", "syllabus"),
        ("syllabus: [U2-09]", "syllabus: [U2-09, U2-09]", "duplicate"),
        ("requirements: [SYS-001]", "requirements: []", "requirements"),
        ("name: Valid experiment", "name: Valid experiment\nshell: rm -rf /", "shell"),
        ("    op: read_os_release", "    op: read_os_release\n    command: id", "command"),
        ("    check: non_empty", "    check: non_empty\n    expression: 1+1", "expression"),
        ("    check: non_empty", "    check: regex", "check"),
        ("    ref: osr.id", "    ref: other.id", "unknown operation step"),
        ("    check: non_empty", "    check: equals", "exactly one of"),
        ("    check: non_empty", "    check: type_is", "needs 'type'"),
        ("    check: non_empty", "    check: int_range", "min"),
        ("    check: non_empty", "    check: non_empty\n    expected: 1", "takes no"),
        ("    op: read_os_release", "    op: read_os_release\n    timeout_seconds: 31", "exceeds the experiment"),
        ("backend: native", "backend: native\nevidence: {redact: false}", "redact"),
        ("    check: non_empty", "    check: equals\n    expected: [1]", "use 'one_of'"),
        ("    check: non_empty", "    check: contains", "needs a scalar 'expected'"),
        ("    check: non_empty", "    check: one_of\n    expected: []", "non-empty list"),
        ("    check: non_empty", "    check: int_range\n    min: 5\n    max: 1", "min > max"),
        ("    check: non_empty", "    check: present\n    type: str", "only valid for check 'type_is'"),
        ("    check: non_empty", "    check: present\n    min: 1", "only valid for check 'int_range'"),
        ("    check: non_empty", "    check: non_empty\n  - {id: a1, ref: osr.id, check: present}", "assertion IDs"),
    ],
)
def test_schema_rejections(old: str, new: str, fragment: str) -> None:
    with pytest.raises(DefinitionError) as exc:
        parse_experiment(_with(old, new), "t.yaml")
    assert fragment in str(exc.value)


def test_duplicate_step_ids_rejected() -> None:
    data = _with("    op: read_os_release", "    op: read_os_release\n  - id: osr\n    op: read_kernel_identity")
    with pytest.raises(DefinitionError, match="unique"):
        parse_experiment(data, "t.yaml")


def test_top_level_must_be_mapping() -> None:
    with pytest.raises(DefinitionError, match="mapping"):
        parse_experiment(load(b"- 1\n- 2\n"), "t.yaml")


@pytest.mark.parametrize(
    ("old", "new", "fragment"),
    [
        ("    op: read_os_release", "    op: shell", "unknown operation"),
        ("    op: read_os_release", "    op: run_command", "unknown operation"),
        ("    op: read_os_release", "    op: read_os_release\n    args: {path: /etc/shadow}", "invalid arguments"),
        ("backend: native", "backend: docker", "not available on backend"),
    ],
)
def test_resolve_fails_closed(old: str, new: str, fragment: str) -> None:
    exp = parse_experiment(_with(old, new), "t.yaml")
    with pytest.raises(DefinitionError, match=fragment):
        resolve(exp, default_registry(), "t.yaml")


def test_step_timeout_above_the_operation_maximum_is_refused() -> None:
    data = _with("timeout_seconds: 30", "timeout_seconds: 200").copy()
    data["operations"] = [{"id": "osr", "op": "read_os_release", "timeout_seconds": 100}]
    exp = parse_experiment(data, "t.yaml")
    with pytest.raises(DefinitionError, match="exceeds operation maximum"):
        resolve(exp, default_registry(), "t.yaml")


def test_read_only_operation_cannot_be_cleanup() -> None:
    data = load(VALID + b"cleanup:\n  - id: cl\n    op: read_kernel_identity\n")
    assert isinstance(data, dict)
    exp = parse_experiment(data, "t.yaml")
    with pytest.raises(DefinitionError, match="read-only"):
        resolve(exp, default_registry(), "t.yaml")


@pytest.mark.parametrize(
    ("check", "fragment"),
    [
        ({"id": "h", "ref": "other.up", "check": "present"}, "must reference 'probe.<key>'"),
        (
            {"id": "h", "ref": "probe.up", "check": "equals", "expected_ref": "fault.up"},
            "only with 'probe' or 'baseline'",
        ),
    ],
)
def test_probe_health_checks_reference_only_probe_and_baseline(check: dict[str, str], fragment: str) -> None:
    from pydantic import ValidationError

    from linuxforge.core.schema import ProbeSpec

    with pytest.raises(ValidationError, match=fragment):
        ProbeSpec(op="read_os_release", healthy=[check])  # type: ignore[list-item]


def test_state_changing_step_without_cleanup_is_refused() -> None:
    data = _with("backend: native", "backend: docker").copy()
    data["operations"] = [{"id": "g", "op": "ctr_group_add", "args": {"group": "lfgrp"}}]
    data["assertions"] = [{"id": "a1", "ref": "g.group", "check": "present"}]
    exp = parse_experiment(data, "t.yaml")
    with pytest.raises(DefinitionError, match="declares no cleanup"):
        resolve(exp, default_registry(), "t.yaml")
