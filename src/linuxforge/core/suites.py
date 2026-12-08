"""Suite selection and execution (CORE-016, CLI-08, CLI-09).

Suites are named, ordered lists of experiment IDs in ``<catalogue>/suites.yaml`` (strict YAML,
validated like definitions). ``--all`` means every *implemented* definition in the catalogue.

Execution rules:
* every member is validated before anything runs; an invalid or unknown member aborts the suite
  with a usage error instead of being silently skipped;
* members run one after another through the normal lifecycle (each does its own capability
  check, cleanup and evidence); a failure never stops the suite, an interrupt does;
* the summary lists every member with its status, including members that were not run;
* after the suite, residue is checked: no marked workspace and no labelled container of any
  member run may remain.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from linuxforge.core import catalogue
from linuxforge.core.errors import DefinitionError, UnknownExperimentError
from linuxforge.core.registry import OperationRegistry
from linuxforge.core.status import Status, worst
from linuxforge.core.workspace import find_stale_workspaces
from linuxforge.core.yamlsafe import load_strict
from linuxforge.evidence.writer import new_run_id

if TYPE_CHECKING:
    from linuxforge.core.lifecycle import Runner, RunRecord

SUITES_FILE = "suites.yaml"
SUITE_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,31}$")
SuiteName = Annotated[str, StringConstraints(pattern=SUITE_NAME_RE.pattern)]
ExpId = Annotated[str, StringConstraints(pattern=r"^(EXP-[0-9]{3}|FLT-[0-9]{2})$")]  # FLT: Day 4 fault scenarios


class SuiteDef(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    description: Annotated[str, StringConstraints(min_length=5, max_length=300)]
    experiments: list[ExpId] = Field(min_length=1, max_length=64)


class SuitesFile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    schema_version: int
    suites: dict[SuiteName, SuiteDef] = Field(min_length=1, max_length=32)


def load_suites(root: Path | None = None) -> dict[str, SuiteDef]:
    path = (root or catalogue.catalogue_root()) / SUITES_FILE
    if not path.is_file() or path.is_symlink():
        return {}
    try:
        doc = SuitesFile.model_validate(load_strict(path.read_bytes(), SUITES_FILE))
    except ValidationError as exc:
        raise DefinitionError(f"invalid suites file: {exc.errors()[0]['msg']}", SUITES_FILE) from None
    if doc.schema_version != 1:
        raise DefinitionError("unsupported suites schema_version", SUITES_FILE)
    for name, suite in doc.suites.items():
        if len(set(suite.experiments)) != len(suite.experiments):
            raise DefinitionError(f"suite {name!r} lists an experiment twice", SUITES_FILE)
    return dict(doc.suites)


def resolve(
    registry: OperationRegistry, *, suite: str | None, all_: bool, root: Path | None = None
) -> tuple[str, list[str]]:
    """Return (suite label, ordered experiment IDs); every member is loaded and validated."""
    if all_:
        ids = sorted(e.id for e in catalogue.entries(registry, root) if e.state in ("implemented", "invalid"))
        label = "all"
    else:
        suites = load_suites(root)
        if suite not in suites:
            known = ", ".join(sorted(suites)) or "none defined"
            raise UnknownExperimentError(f"unknown suite {suite!r} (known: {known})")
        ids, label = list(suites[suite].experiments), str(suite)
    problems = []
    for exp_id in ids:
        try:
            catalogue.load(exp_id, registry, root)
        except (DefinitionError, UnknownExperimentError) as exc:
            problems.append(f"{exp_id}: {exc}")
    if problems:
        raise DefinitionError("suite members are not runnable: " + "; ".join(problems), label)
    if not ids:
        raise DefinitionError("suite has no implemented experiments", label)
    return label, ids


@dataclass
class SuiteResult:
    suite: str
    suite_run_id: str
    members: list[dict[str, Any]] = field(default_factory=list)
    residue: list[str] = field(default_factory=list)
    interrupted: bool = False

    @property
    def status(self) -> Status:
        statuses = [Status(m["status"]) for m in self.members if m["status"] != "NOT_RUN"]
        if self.residue:
            statuses.append(Status.FAIL)
        if any(m["status"] == "NOT_RUN" for m in self.members):
            statuses.append(Status.ERROR)
        return worst(*statuses) if statuses else Status.ERROR

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for m in self.members:
            out[m["status"]] = out.get(m["status"], 0) + 1
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "suite": self.suite,
            "suite_run_id": self.suite_run_id,
            "status": self.status.value,
            "interrupted": self.interrupted,
            "counts": self.counts(),
            "residue": self.residue,
            "members": self.members,
        }


def run_suite(
    runner: Runner,
    label: str,
    ids: list[str],
    *,
    on_record: Callable[[RunRecord, str, str], str | None] | None = None,
    docker_residue: Callable[[list[str]], list[str]] | None = None,
) -> SuiteResult:
    """Run members sequentially. ``on_record`` persists history and returns an error text or None."""
    result = SuiteResult(label, new_run_id())
    run_ids: list[str] = []
    for i, exp_id in enumerate(ids):
        rec = runner.run(exp_id)
        run_ids.append(rec.run_id)
        entry = rec.summary()
        entry["status"] = rec.status.value
        if on_record is not None:
            entry["history_error"] = on_record(rec, label, result.suite_run_id)
        result.members.append(entry)
        if rec.interrupted:
            result.interrupted = True
            for rest in ids[i + 1 :]:
                result.members.append({"experiment": rest, "status": "NOT_RUN", "reason": "suite interrupted"})
            break
    stale = {p.name for p in find_stale_workspaces(runner.state_dir)}
    result.residue.extend(f"workspace {r} still present" for r in run_ids if r in stale)
    if docker_residue is not None:
        result.residue.extend(docker_residue(run_ids))
    return result
