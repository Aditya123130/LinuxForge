"""Experiment definition schema, version 1 (docs/architecture.md section 5, MDP p.13).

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

ExperimentId = Annotated[str, StringConstraints(pattern=r"^(EXP-[0-9]{3}|FLT-[0-9]{2})$")]  # FLT-NN: fault scenarios
StepId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,31}$")]
OpName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{2,47}$")]
CapabilityName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{1,31}$")]
# Trace and requirement IDs: SYLLABUS_TRACEABILITY_MATRIX.csv and REQUIREMENTS_MATRIX.csv in docs/traceability/
TraceId = Annotated[str, StringConstraints(pattern=r"^(U[1-6]|LAB(0[1-9]|1[0-3])|CP|TW|LO)-[0-9]{2}$")]
RequirementId = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2,5}-([A-Z]?[0-9]{2,3}|[A-Z]{2,4})$")]  # also SCR-COV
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


# Outputs the recovery engine adds for assertions (never usable as step IDs).
RESERVED_STEP_IDS = frozenset({"baseline", "fault", "detected", "restored", "recovery"})


class ProbeSpec(_Strict):
    """A read-only functional health probe; ``healthy`` checks reference ``probe.<key>`` and may compare
    with ``baseline.<key>`` (the probe output captured before the fault)."""

    op: OpName
    args: dict[str, Scalar | list[Scalar]] = Field(default_factory=dict, max_length=16)
    healthy: list[AssertionSpec] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def _refs(self) -> ProbeSpec:
        for a in self.healthy:
            if a.ref.split(".", 1)[0] != "probe":
                raise ValueError(f"health check {a.id!r} must reference 'probe.<key>'")
            if a.expected_ref is not None and a.expected_ref.split(".", 1)[0] not in ("probe", "baseline"):
                raise ValueError(f"health check {a.id!r} may compare only with 'probe' or 'baseline' outputs")
        return self


class ActionSpec(_Strict):
    op: OpName
    args: dict[str, Scalar | list[Scalar]] = Field(default_factory=dict, max_length=16)
    timeout_seconds: float | None = Field(default=None, gt=0, le=120)


class RecoverySpec(_Strict):
    """REC-001...012: baseline, health, injected + self-confirmed fault, detection, bounded recovery."""

    probe: ProbeSpec
    fault: ActionSpec
    recover: ActionSpec
    verify: list[OperationStep] = Field(default_factory=list, max_length=8)
    max_attempts: int = Field(default=3, ge=1, le=5)
    poll_interval_seconds: float = Field(default=0.5, ge=0.1, le=5.0)
    detect_timeout_seconds: float = Field(default=15.0, ge=1.0, le=120.0)
    restore_timeout_seconds: float = Field(default=30.0, ge=1.0, le=120.0)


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
    recovery: RecoverySpec | None = None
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
        if self.id.startswith("FLT-") != (self.recovery is not None):
            raise ValueError("FLT-NN definitions need a 'recovery' block, and only they may have one")
        verify_ids = [v.id for v in self.recovery.verify] if self.recovery else []
        step_ids = [s.id for s in self.operations] + [c.id for c in self.cleanup] + verify_ids
        if len(set(step_ids)) != len(step_ids):
            raise ValueError("operation, verify and cleanup step IDs must be unique")
        if RESERVED_STEP_IDS & set(step_ids):
            raise ValueError(f"step IDs {sorted(RESERVED_STEP_IDS & set(step_ids))} are reserved")
        assertion_ids = [a.id for a in self.assertions]
        if len(set(assertion_ids)) != len(assertion_ids):
            raise ValueError("assertion IDs must be unique")
        if not any(a.mandatory for a in self.assertions):  # FIN-DEF-002: PASS must mean something was checked
            raise ValueError("an experiment needs at least one mandatory assertion")
        op_ids = {s.id for s in self.operations} | set(verify_ids)
        if self.recovery is not None:
            op_ids |= RESERVED_STEP_IDS
        for a in self.assertions:
            for ref in (a.ref, a.expected_ref):
                if ref is not None and ref.split(".", 1)[0] not in op_ids:
                    raise ValueError(f"assertion {a.id!r} references unknown operation step in {ref!r}")
        for s in [*self.operations, *(self.recovery.verify if self.recovery else [])]:
            if s.timeout_seconds is not None and s.timeout_seconds > self.timeout_seconds:
                raise ValueError(f"step {s.id!r} timeout exceeds the experiment timeout")
        return self


@dataclass(frozen=True)
class ResolvedStep:
    step: OperationStep | CleanupStep
    spec: OperationSpec
    params: BaseModel
    timeout: float


@dataclass(frozen=True)
class ResolvedAction:
    spec: OperationSpec
    params: BaseModel
    timeout: float


@dataclass(frozen=True)
class ResolvedRecovery:
    spec: RecoverySpec
    probe: ResolvedAction
    fault: ResolvedAction
    recover: ResolvedAction
    verify: list[ResolvedStep]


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


def resolve_recovery(exp: Experiment, registry: OperationRegistry, source: str) -> ResolvedRecovery | None:
    """Bind the recovery block: a read-only probe, a self-confirming fault, a side-effecting recovery."""
    rs = exp.recovery
    if rs is None:
        return None

    def bind(op: str, args: dict[str, Any], timeout: float | None, what: str) -> ResolvedAction:
        spec = registry.get(op, source)
        if exp.backend not in spec.backends:
            raise DefinitionError(f"{what} operation {op!r} is not available on backend {exp.backend!r}", source)
        params = spec.validate_params(args, source)
        t = float(timeout) if timeout is not None else min(spec.default_timeout, exp.timeout_seconds)
        if t > spec.max_timeout:
            raise DefinitionError(f"{what} timeout exceeds operation maximum {spec.max_timeout}s", source)
        return ResolvedAction(spec, params, t)

    probe = bind(rs.probe.op, rs.probe.args, None, "probe")
    if not (probe.spec.side_effect == "read_only" or probe.spec.probe):
        raise DefinitionError(f"probe {probe.spec.name!r} must be a read-only (probe) operation", source)
    fault = bind(rs.fault.op, rs.fault.args, rs.fault.timeout_seconds, "fault")
    if fault.spec.side_effect == "read_only" or fault.spec.probe or fault.spec.outputs.get("confirmed") is not bool:
        raise DefinitionError(f"fault {fault.spec.name!r} must change state and report 'confirmed' (bool)", source)
    recover = bind(rs.recover.op, rs.recover.args, rs.recover.timeout_seconds, "recovery")
    if recover.spec.side_effect == "read_only" or recover.spec.probe:
        raise DefinitionError(f"recovery {recover.spec.name!r} must be a state-changing operation", source)
    if "lab" in (fault.spec.side_effect, recover.spec.side_effect) and not exp.cleanup:
        raise DefinitionError("a lab-class fault needs cleanup steps that restore the original configuration", source)
    for a in rs.probe.healthy:
        key = a.ref.split(".", 1)[1].split(".", 1)[0]
        if key not in probe.spec.outputs:
            raise DefinitionError(f"health check {a.id!r}: probe {probe.spec.name!r} has no output {key!r}", source)
    verify = []
    for v in rs.verify:
        vspec = registry.get(v.op, source)
        if not (vspec.side_effect == "read_only" or vspec.probe) or exp.backend not in vspec.backends:
            raise DefinitionError(f"verify step {v.id!r} must be a read-only {exp.backend} operation", source)
        vt = (
            float(v.timeout_seconds)
            if v.timeout_seconds is not None
            else min(vspec.default_timeout, exp.timeout_seconds)
        )
        verify.append(ResolvedStep(v, vspec, vspec.validate_params(v.args, source), vt))
    return ResolvedRecovery(rs, probe, fault, recover, verify)
