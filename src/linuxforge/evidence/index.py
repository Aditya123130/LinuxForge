"""Previously verified experiments, derived only from local evidence (never from configuration).

An experiment counts as previously verified on this host when the evidence root contains a bundle
whose integrity verifies *now* and whose recorded status is PASS. Corrupt or non-PASS bundles are
reported, never counted.

A verified bundle certifies only the definition and tool version it recorded. ``VerifiedRun`` carries
that provenance so callers can mark a result as stale when the current definition or tool differs
(historical evidence must not vouch for changed code).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from linuxforge.evidence.verify import strict_json, verify_bundle
from linuxforge.evidence.writer import RUN_ID_RE

MAX_BUNDLES = 500


@dataclass(frozen=True)
class VerifiedRun:
    experiment_id: str
    run_id: str
    bundle: Path
    definition_sha256: str | None = None
    tool_version: str | None = None
    git_commit: str | None = None


def previously_verified(root: Path) -> tuple[dict[str, VerifiedRun], list[str]]:
    """Latest integrity-verified PASS bundle per experiment, plus problems found while scanning."""
    latest: dict[str, VerifiedRun] = {}
    problems: list[str] = []
    if not root.is_dir() or root.is_symlink():
        return latest, problems
    candidates = sorted((p for p in root.iterdir() if RUN_ID_RE.match(p.name)), key=lambda p: p.name)
    for bundle in candidates[-MAX_BUNDLES:]:
        rep = verify_bundle(bundle)
        if not rep.ok:
            problems.append(f"{bundle.name}: integrity check failed ({len(rep.problems)} problem(s))")
            continue
        if rep.status != "PASS":
            continue
        try:  # the bytes that were just verified, never a second read of the file (TOCTOU)
            manifest = strict_json(rep.contents["manifest.json"])
            exp_id = manifest["experiment_id"]
        except (ValueError, UnicodeDecodeError, KeyError, TypeError):
            problems.append(f"{bundle.name}: manifest has no experiment_id")
            continue
        prov = manifest.get("provenance") if isinstance(manifest.get("provenance"), dict) else {}
        latest[str(exp_id)] = VerifiedRun(  # names sort chronologically
            str(exp_id),
            bundle.name,
            bundle,
            _opt_str(prov.get("definition_sha256")),
            _opt_str(prov.get("tool_version")),
            _opt_str(prov.get("git_commit")),
        )
    return latest, problems


def _opt_str(value: object) -> str | None:
    return value if isinstance(value, str) else None


def staleness(run: VerifiedRun, current_definition_sha256: str | None, current_tool_version: str) -> list[str]:
    """Reasons why ``run`` no longer certifies the current definition/tool; empty when it still does."""
    reasons: list[str] = []
    if current_definition_sha256 is None:
        reasons.append("experiment is no longer in the catalogue or is invalid")
    elif run.definition_sha256 is None:
        reasons.append("bundle records no definition checksum")
    elif run.definition_sha256 != current_definition_sha256:
        reasons.append("definition changed since this run")
    if run.tool_version != current_tool_version:
        reasons.append(f"recorded by linuxforge {run.tool_version or 'unknown'}, current {current_tool_version}")
    return reasons
