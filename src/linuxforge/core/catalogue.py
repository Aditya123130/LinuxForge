"""Experiment catalogue: discovery, loading and implementation state (EXP-*, CLI-03/04).

Discovery order (first existing directory wins, never merged):
  1. ``$LINUXFORGE_CATALOG`` (explicit override, used by tests);
  2. the catalogue packaged into the wheel (``linuxforge/_catalog``);
  3. the source tree's ``experiments/`` directory (editable installs).

Layout: ``<catalogue>/<category>/<EXP-NNN>.yaml``. The file name must equal the experiment ID,
IDs must be unique, and symlinks are rejected (a definition is always a regular file inside the
catalogue).
"""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from linuxforge.core.errors import DefinitionError, SafetyViolation, UnknownExperimentError
from linuxforge.core.registry import OperationRegistry
from linuxforge.core.schema import (
    CleanupStep,
    Experiment,
    OperationStep,
    ResolvedRecovery,
    ResolvedStep,
    parse_experiment,
    resolve,
    resolve_recovery,
)
from linuxforge.core.yamlsafe import MAX_BYTES, load_strict
from linuxforge.safety.storage import reject_host_storage_args

CATEGORY_RE_CHARS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789_-")

# The fixed 60-experiment plan (MDP p.11-12; docs/traceability/REQUIREMENTS_MATRIX.csv EXP-001..060).
PLANNED: tuple[tuple[str, str, str], ...] = tuple(
    (f"EXP-{i:03d}", title, cls)
    for i, (title, cls) in enumerate(
        [
            ("Linux distribution detection", "A"),
            ("Kernel and architecture inspection", "A"),
            ("Open-source package inventory", "A"),
            ("Environment variables", "A"),
            ("Directory structure", "A"),
            ("File lifecycle operations", "A"),
            ("Hard and symbolic links", "A"),
            ("File search and filtering", "A"),
            ("File permissions", "A"),
            ("File ownership", "A"),
            ("User and group lifecycle", "B"),
            ("Account locking", "B"),
            ("File ACLs", "B"),
            ("Default permissions / umask", "B"),
            ("Process creation and termination", "A"),
            ("Process priority", "A"),
            ("Foreground and background jobs", "A"),
            ("CPU and memory inspection", "A"),
            ("Device discovery", "A"),
            ("Disk usage", "A"),
            ("Virtual disk partitioning", "C"),
            ("Filesystem creation and mounting", "C"),
            ("Swap management", "C"),
            ("LVM verification", "C"),
            ("RAID verification", "C"),
            ("LUKS encryption", "C"),
            ("Network interfaces and IP configuration", "C"),
            ("TCP/IP connectivity", "B"),
            ("DNS resolution", "B"),
            ("DHCP assignment", "C"),
            ("Linux bridge", "C"),
            ("Linux packet forwarding", "C"),
            ("SSH connectivity", "B"),
            ("Apache HTTP", "B"),
            ("LAMP over HTTPS", "B"),
            ("NFS sharing", "C"),
            ("Samba sharing", "B"),
            ("FTP transfer", "B"),
            ("TFTP transfer", "B"),
            ("Squid proxy", "B"),
            ("Local SMTP", "B"),
            ("TELNET comparison", "B"),
            ("Bash control structures", "A"),
            ("Bash arguments and variables", "A"),
            ("AWK processing", "A"),
            ("Scientific calculator", "A"),
            ("Cron scheduling", "B"),
            ("Backup and restore", "B"),
            ("SELinux contexts and Booleans", "C"),
            ("SELinux port policy", "C"),
            ("Firewalld zones and services", "C"),
            ("Firewalld rich rules", "C"),
            ("Docker deployment", "B"),
            ("Docker resource limits", "B"),
            ("Network namespace isolation", "C"),
            ("VM isolation", "C"),
            ("Kubernetes deployment", "C"),
            ("File integrity verification", "A"),
            ("System health reporting", "A"),
            ("Evidence generation and verification", "A"),
        ],
        1,
    )
)

# The fixed fault-scenario plan (MDP p.8; docs/traceability/REQUIREMENTS_MATRIX.csv FLT-01..10): ID, title, class.
PLANNED_FAULTS: tuple[tuple[str, str, str], ...] = (
    ("FLT-01", "Stop test web service -> HTTP health restored", "B"),
    ("FLT-02", "Terminate owned process -> replacement process responds", "A"),
    ("FLT-03", "Bounded CPU load -> load ends; health restored", "B"),
    ("FLT-04", "Bounded memory load -> memory released; health restored", "B"),
    ("FLT-05", "Fill tiny disposable filesystem -> space reclaimed; write succeeds", "B"),
    ("FLT-06", "Alter test permissions -> expected access restored", "A"),
    ("FLT-07", "Modify test file -> original checksum restored", "A"),
    ("FLT-08", "Delay isolated network -> latency returns to baseline range", "B"),
    ("FLT-09", "Interrupt test resolver -> expected DNS response restored", "B"),
    ("FLT-10", "Stop owned container -> container service functional", "B"),
)

State = Literal["implemented", "invalid", "planned"]


@dataclass(frozen=True)
class CatalogueEntry:
    id: str
    title: str
    env_class: str
    state: State
    path: Path | None = None
    error: str | None = None


@dataclass(frozen=True)
class LoadedExperiment:
    experiment: Experiment
    operations: list[ResolvedStep]
    cleanup: list[ResolvedStep]
    path: Path
    raw: bytes
    recovery: ResolvedRecovery | None = None


def catalogue_root() -> Path:
    override = os.environ.get("LINUXFORGE_CATALOG")
    if override:
        return Path(override)
    pkg = Path(__file__).resolve().parent.parent / "_catalog"
    if pkg.is_dir():
        return pkg
    src = Path(__file__).resolve().parents[3] / "experiments"
    return src


def _read_definition(path: Path) -> bytes:
    """Read a definition file: no symlinks, regular file only, bounded size."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    except OSError as exc:
        raise DefinitionError(f"cannot open definition ({exc.strerror})", path.name) from None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise DefinitionError("definition is not a regular file", path.name)
        data = os.read(fd, MAX_BYTES + 1)
    finally:
        os.close(fd)
    if len(data) > MAX_BYTES:
        raise DefinitionError(f"definition exceeds {MAX_BYTES} bytes", path.name)
    return data


def discover(root: Path | None = None) -> dict[str, Path]:
    """Map experiment ID -> definition path. Raises DefinitionError on duplicates or symlinks."""
    base = root or catalogue_root()
    found: dict[str, Path] = {}
    if not base.is_dir():
        return found
    for category in sorted(base.iterdir()):
        if category.is_symlink():
            raise DefinitionError("symlinked category directory rejected", category.name)
        if not category.is_dir() or category.name.startswith((".", "_")):
            continue
        if not set(category.name) <= CATEGORY_RE_CHARS:
            raise DefinitionError("invalid category directory name", category.name)
        for f in sorted(category.iterdir()):
            if f.suffix not in (".yaml", ".yml"):
                continue
            if f.is_symlink():
                raise DefinitionError("symlinked definition rejected", f"{category.name}/{f.name}")
            exp_id = f.stem
            if exp_id in found:
                raise DefinitionError(f"duplicate experiment ID {exp_id!r}", f"{category.name}/{f.name}")
            found[exp_id] = f
    return found


def load(exp_id: str, registry: OperationRegistry, root: Path | None = None) -> LoadedExperiment:
    paths = discover(root)
    path = paths.get(exp_id)
    if path is None:
        raise UnknownExperimentError(f"unknown or unimplemented experiment {exp_id!r}")
    source = f"{path.parent.name}/{path.name}"
    raw = _read_definition(path)
    exp = parse_experiment(load_strict(raw, source), source)
    if exp.id != path.stem:
        raise DefinitionError(f"file name does not match experiment id {exp.id!r}", source)
    steps: list[OperationStep | CleanupStep] = [*exp.operations, *exp.cleanup]
    if exp.recovery is not None:
        steps += exp.recovery.verify
        for what, action in (
            ("probe", exp.recovery.probe),
            ("fault", exp.recovery.fault),
            ("recover", exp.recovery.recover),
        ):
            try:
                reject_host_storage_args(action.args, what)
            except SafetyViolation as exc:
                raise DefinitionError(str(exc), source) from None
    for step in steps:
        try:
            reject_host_storage_args(step.args, f"step {step.id!r}")
        except SafetyViolation as exc:
            raise DefinitionError(str(exc), source) from None
    ops, cleanup = resolve(exp, registry, source)
    return LoadedExperiment(exp, ops, cleanup, path, raw, resolve_recovery(exp, registry, source))


def entries(
    registry: OperationRegistry, root: Path | None = None, *, kind: Literal["experiments", "faults"] = "experiments"
) -> list[CatalogueEntry]:
    """Every planned experiment (or fault scenario) with its honest implementation state."""
    try:
        paths = discover(root)
        discovery_error = None
    except DefinitionError as exc:
        paths, discovery_error = {}, str(exc)
    out: list[CatalogueEntry] = []
    plan = PLANNED if kind == "experiments" else PLANNED_FAULTS
    prefix = "EXP-" if kind == "experiments" else "FLT-"
    planned_ids = {p[0] for p in plan}
    for exp_id, title, cls in plan:
        if exp_id not in paths:
            out.append(CatalogueEntry(exp_id, title, cls, "planned", error=discovery_error))
            continue
        try:
            loaded = load(exp_id, registry, root)
            out.append(CatalogueEntry(exp_id, loaded.experiment.name, cls, "implemented", paths[exp_id]))
        except (DefinitionError, UnknownExperimentError) as exc:
            out.append(CatalogueEntry(exp_id, title, cls, "invalid", paths[exp_id], str(exc)))
    other_kind = {i for i in paths if not i.startswith(prefix) and i.startswith(("EXP-", "FLT-"))}
    for exp_id in sorted(set(paths) - planned_ids - other_kind):
        out.append(
            CatalogueEntry(
                exp_id,
                "(not in the fixed plan)",
                "-",
                "invalid",
                paths[exp_id],
                f"ID is outside the fixed {'60-experiment' if kind == 'experiments' else '10-fault'} plan",
            )
        )
    return out
