"""Hostile-parameter corpus against every registered operation (hardening campaign 2026-12-08).

Security campaign A (malicious experiment definitions): every string-typed parameter of every operation in
the closed registry is fed a fixed corpus of hostile values (shell metacharacters, traversal, absolute and
device paths, NUL, newline suffixes, Unicode look-alike digits, option injection, oversize). A field may
accept such a value only if it is listed in FREE_TEXT with the reason it is harmless.
"""

from __future__ import annotations

import typing

import pytest
from pydantic import ValidationError

from linuxforge.core.errors import SafetyViolation
from linuxforge.operations import default_registry
from linuxforge.operations.bash_lab import check_native_args

pytestmark = pytest.mark.security

HOSTILE = [
    "a\n", "a\nrm -rf ~", "../../etc/passwd", "/etc/shadow", "/dev/sda", "a;id", "$(id)", "`id`", "a|id",
    "a&&id", "a\x00b", "x" * 5000, "\u0661\u0662\u0663", "EXP-\u0661\u0662\u0663", "lfroot\n", "007\n",
    "a/../b", "a//b", "C:\\Windows", "${HOME}", "%n%n", "\t", "a\u202eb",
]  # fmt: skip
OPTION_LIKE = ["-f", "-rf", "--help"]

# field -> why accepting arbitrary text there is safe
FREE_TEXT: dict[tuple[str, str], str] = {
    ("ws_write", "content"): "file data written into an owned workspace file, never executed",
    ("ws_write", "lines"): "file data written into an owned workspace file, never executed",
    ("ws_append", "content"): "file data appended to an owned workspace file, never executed",
    ("ws_append", "lines"): "file data appended to an owned workspace file, never executed",
    ("bash_lab_run", "stdin"): "data on the packaged script's stdin (<= 4 KiB), never a script",
    ("bash_lab_run", "args"): "separate argv entries of a packaged script (no shell); paths checked natively",
    ("ctr_bash_lab_run", "args"): "separate argv entries of a packaged script inside the disposable container",
    ("lab_registry_list", "category"): "deliberately hostile HTTP query value (URL-encoded): EXP-035 sends an "
    "injection attempt here to show the lab app rejects it with HTTP 400",
}
# fields that may take an option-like value because it is passed after a fixed option or as data
OPTION_OK = {
    ("ws_find", "name"): "value of find -name (pattern), never parsed as an option",
    ("ws_grep", "text"): "value of grep -e, never parsed as an option",
    ("fault_file_modify", "line"): "line appended to an owned file",
    ("ctr_user_add", "comment"): "useradd --comment value",
    ("ctr_user_mod", "comment"): "usermod --comment value",
    ("lab_registry_list", "category"): "HTTP query value, validated again by the lab app",
}


def _string_fields() -> list[tuple[str, str, typing.Any]]:
    out = []
    for spec in default_registry():
        for name, field in spec.params.model_fields.items():
            text = str(field.annotation)
            if "str" in text or "Annotated" in text:
                out.append((spec.name, name, spec.params))
    return out


def _value(model: typing.Any, field: str, payload: str) -> object:
    origin = typing.get_origin(model.model_fields[field].annotation)
    if origin is list:
        return [payload]
    if origin is dict:
        return {payload: payload}
    return payload


def _rejected(model: typing.Any, field: str, payload: str) -> bool:
    try:
        model.model_validate({field: _value(model, field, payload)}, strict=True)
    except ValidationError as exc:
        return any(e["loc"] and e["loc"][0] == field for e in exc.errors())
    return False


FIELDS = _string_fields()


def test_corpus_reaches_many_fields() -> None:
    assert len(FIELDS) >= 90  # the corpus really ran against the registry, not an empty list


@pytest.mark.parametrize(("op", "field", "model"), FIELDS, ids=[f"{o}.{f}" for o, f, _ in FIELDS])
def test_hostile_values_rejected_unless_field_is_free_text(op: str, field: str, model: typing.Any) -> None:
    if (op, field) in FREE_TEXT:
        return
    if op in ("lab_http_get", "lab_https_get") and field in ("path", "query"):
        # an HTTP path/query sent to the lab web app (the app's own handling is tested in the LAMP review);
        # it still may not carry newlines, NUL, metacharacters or traversal
        accepted = [h for h in HOSTILE if not _rejected(model, field, h)]
        assert set(accepted) <= {"/etc/shadow", "/dev/sda"}, accepted
        return
    accepted = [repr(h)[:20] for h in HOSTILE if not _rejected(model, field, h)]
    assert accepted == [], f"{op}.{field} accepted {accepted}"


@pytest.mark.parametrize(("op", "field", "model"), FIELDS, ids=[f"{o}.{f}" for o, f, _ in FIELDS])
def test_option_injection_rejected_where_value_lands_in_argv(op: str, field: str, model: typing.Any) -> None:
    if (op, field) in FREE_TEXT or (op, field) in OPTION_OK:
        return
    accepted = [h for h in OPTION_LIKE if not _rejected(model, field, h)]
    assert accepted == [], f"{op}.{field} accepted option-like {accepted}"


@pytest.mark.regression
def test_hrd_014_identifier_patterns_are_ascii_only() -> None:
    from linuxforge.core.schema import parse_experiment
    from linuxforge.evidence.writer import RUN_ID_RE

    assert RUN_ID_RE.match("20261208T000000Z-0000abcd")
    assert not RUN_ID_RE.match("2026120\u0668T000000Z-0000abcd")
    with pytest.raises(Exception, match="id"):
        parse_experiment({"schema_version": 1, "id": "EXP-\u0661\u0662\u0663"}, "t.yaml")


@pytest.mark.parametrize(
    "args",
    [["/etc/passwd"], ["../x"], ["a/../../b"], [".."], ["x/.."], ["~/.ssh/id_ed25519"], ["ok", "/home"]],
)
@pytest.mark.regression
def test_hrd_016_native_script_arguments_stay_in_the_workspace(args: list[str]) -> None:
    with pytest.raises(SafetyViolation):
        check_native_args("file_attributes.sh", args)


@pytest.mark.regression
def test_hrd_016_explicit_read_only_exception_and_ordinary_arguments_pass() -> None:
    check_native_args("disk_monitor.sh", ["/", "100"])
    check_native_args("even_odd.sh", ["0", "7", "-4", "13"])
    check_native_args("integrity_check.sh", ["create", "manifest.sha256", "app.conf", "data.csv"])
    with pytest.raises(SafetyViolation):
        check_native_args("disk_monitor.sh", ["/home"])
