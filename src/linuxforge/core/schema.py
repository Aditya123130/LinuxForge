"""Experiment definition schema, version 1 (ARCHITECTURE.md section 5, MDP p.13).

Every model forbids unknown fields and is immutable. Cross-field rules (unique step IDs,
resolvable assertion references, per-check required parameters) are enforced here;
operation existence and argument validity are enforced by :func:`resolve` against the
registry, so a definition that names an unknown operation never reaches execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

from linuxforge import EXPERIMENT_SCHEMA_VERSIONS
from linuxforge.core.errors import DefinitionError
from linuxforge.core.registry import OperationRegistry, OperationSpec

ExperimentId = Annotated[str, StringConstraints(pattern=r"^EXP-\d{3}$")]
StepId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,31}$")]
OpName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{2,47}$")]
CapabilityName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{1,31}$")]
# Trace IDs from SYLLABUS_TRACEABILITY_MATRIX.csv and requirement IDs from REQUIREMENTS_MATRIX.csv
TraceId = Annotated[str, StringConstraints(pattern=r"^(U[1-6]|LAB(0[1-9]|1[0-3])|CP|TW|LO)-\d{2}$")]
RequirementId = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2,5}-([A-Z]?\d{2,3}|[A-Z]{2,4})$")]  # also SCR-COV
# step.output or step.output.key (one level into a mapping output such as a script's key=value results)
OutputRef = Annotated[
    str,
    StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,31}\.[A-Za-z_][A-Za-z0-9_]{0,63}(\.[A-Za-z_][A-Za-z0-9_]{0,63})?$"),
]
Scalar = str | int | float | bool | None

MAX_STEPS = 32
MAX_ASSERTIONS = 64
MAX_EXPERIMENT_TIMEOUT = 600.0

CheckName = Literal[
    "equals", "not_equals", "non_empty", "present", "type_is", "one_of", "int_range", "contains", "not_contains"
]
TypeName = Literal["str", "int", "float", "bool", "list", "null"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class OperationStep(_Strict):
    id: StepId
    op: OpName
    args: dict[str, Scalar | list[Scalar]] = Field(default_factory=dict, max_length=16)
    timeout_seconds: float | None = Field(default=None, gt=0, le=300)


class CleanupStep(_Strict):
    id: StepId
    op: OpName
    args: dict[str, Scalar | list[Scalar]] = Field(default_factory=dict, max_length=16)


class AssertionSpec(_Strict):
    """A declarative check on an operation output. No expressions are ever evaluated."""

    id: StepId
    ref: OutputRef
    check: CheckName
    expected: Scalar | list[Scalar] = None
    expected_ref: OutputRef | None = None
    type: TypeName | None = None
    min: int | None = None
    max: int | None = None
    mandatory: bool = True

    @model_validator(mode="after")
    def _params_match_check(self) -> AssertionSpec:
        c = self.check
        has_expected = "expected" in self.model_fields_set
        if c in ("equals", "not_equals"):
            if has_expected == (self.expected_ref is not None):
                raise ValueError(f"check {c!r} needs exactly one of 'expected' or 'expected_ref'")
            if isinstance(self.expected, list):
                raise ValueError(f"check {c!r} compares scalars; use 'one_of' for lists")
        elif c in ("contains", "not_contains"):
            if not has_expected or isinstance(self.expected, list) or self.expected is None or self.expected_ref:
                raise ValueError(f"check {c!r} needs a scalar 'expected' (substring or list element)")
        elif c == "one_of":
            if not isinstance(self.expected, list) or not self.expected or self.expected_ref is not None:
                raise ValueError("check 'one_of' needs a non-empty list in 'expected'")
        elif c == "type_is":
            if self.type is None:
                raise ValueError("check 'type_is' needs 'type'")
        elif c == "int_range":
            if self.min is None and self.max is None:
                raise ValueError("check 'int_range' needs 'min' and/or 'max'")
            if self.min is not None and self.max is not None and self.min > self.max:
                raise ValueError("check 'int_range': min > max")
        if c not in ("type_is",) and self.type is not None:
            raise ValueError(f"'type' is only valid for check 'type_is', not {c!r}")
        if c != "int_range" and (self.min is not None or self.max is not None):
            raise ValueError(f"'min'/'max' are only valid for check 'int_range', not {c!r}")
        if c in ("non_empty", "present", "type_is", "int_range") and (has_expected or self.expected_ref):
            raise ValueError(f"check {c!r} takes no 'expected'/'expected_ref'")
        return self


class EvidenceConfig(_Strict):
    capture_output: bool = True
    # Redaction cannot be disabled from YAML (SAFE-09).
    redact: Literal[True] = True


class Experiment(_Strict):
    schema_version: int
    id: ExperimentId
    name: Annotated[str, StringConstraints(min_length=3, max_length=120)]
    description: Annotated[str, StringConstraints(min_length=10, max_length=2000)]
    backend: Literal["native", "docker", "vm"]
    requires: list[CapabilityName] = Field(default_factory=list, max_length=16)
    timeout_seconds: float = Field(gt=0, le=MAX_EXPERIMENT_TIMEOUT)
    syllabus: list[TraceId] = Field(min_length=1, max_length=32)
    requirements: list[RequirementId] = Field(min_length=1, max_length=32)
    operations: list[OperationStep] = Field(min_length=1, max_length=MAX_STEPS)
    assertions: list[AssertionSpec] = Field(min_length=1, max_length=MAX_ASSERTIONS)
    cleanup: list[CleanupStep] = Field(default_factory=list, max_length=MAX_STEPS)
    evidence: EvidenceConfig = Field(default_factory=EvidenceConfig)

    @model_validator(mode="after")
    def _cross_checks(self) -> Experiment:
        if self.schema_version not in EXPERIMENT_SCHEMA_VERSIONS:
            raise ValueError(
                f"unsupported schema_version {self.schema_version} (supported: {sorted(EXPERIMENT_SCHEMA_VERSIONS)})"
            )
        for name, items in (
            ("requires", self.requires),
            ("syllabus", self.syllabus),
            ("requirements", self.requirements),
        ):
            if len(set(items)) != len(items):
                raise ValueError(f"duplicate entries in {name!r}")
        step_ids = [s.id for s in self.operations] + [c.id for c in self.cleanup]
        if len(set(step_ids)) != len(step_ids):
            raise ValueError("operation and cleanup step IDs must be unique")
        assertion_ids = [a.id for a in self.assertions]
        if len(set(assertion_ids)) != len(assertion_ids):
            raise ValueError("assertion IDs must be unique")
        op_ids = {s.id for s in self.operations}
        for a in self.assertions:
            for ref in (a.ref, a.expected_ref):
                if ref is not None and ref.split(".", 1)[0] not in op_ids:
                    raise ValueError(f"assertion {a.id!r} references unknown operation step in {ref!r}")
        for s in self.operations:
            if s.timeout_seconds is not None and s.timeout_seconds > self.timeout_seconds:
                raise ValueError(f"step {s.id!r} timeout exceeds the experiment timeout")
        return self


@dataclass(frozen=True)
class ResolvedStep:
    step: OperationStep | CleanupStep
    spec: OperationSpec
    params: BaseModel
    timeout: float


def parse_experiment(data: Any, source: str) -> Experiment:
    if not isinstance(data, dict):
        raise DefinitionError("top level must be a mapping", source)
    try:
        return Experiment.model_validate(data)
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in err['loc']) or '<root>'}: {err['msg']}" for err in exc.errors()[:10]
        )
        raise DefinitionError(f"schema validation failed: {problems}", source) from None


def resolve(exp: Experiment, registry: OperationRegistry, source: str) -> tuple[list[ResolvedStep], list[ResolvedStep]]:
    """Bind every step to a registered operation with validated parameters (fail closed)."""

    def bind(step: OperationStep | CleanupStep, cleanup: bool) -> ResolvedStep:
        spec = registry.get(step.op, source)
        if exp.backend not in spec.backends:
            raise DefinitionError(f"operation {spec.name!r} is not available on backend {exp.backend!r}", source)
        if cleanup and spec.side_effect == "read_only":
            raise DefinitionError(f"cleanup step {step.id!r} uses read-only operation {spec.name!r}", source)
        params = spec.validate_params(step.args, source)
        requested = getattr(step, "timeout_seconds", None)
        timeout = float(requested) if requested is not None else min(spec.default_timeout, exp.timeout_seconds)
        if timeout > spec.max_timeout:
            raise DefinitionError(f"step {step.id!r} timeout exceeds operation maximum {spec.max_timeout}s", source)
        return ResolvedStep(step=step, spec=spec, params=params, timeout=timeout)

    ops = [bind(s, cleanup=False) for s in exp.operations]
    cleanups = [bind(c, cleanup=True) for c in exp.cleanup]
    for r in ops:
        if r.spec.side_effect != "read_only" and not exp.cleanup and r.spec.side_effect != "workspace":
            raise DefinitionError(f"step {r.step.id!r} has side effects but the experiment declares no cleanup", source)
    return ops, cleanups
