"""Previously verified experiments, derived only from local evidence (never from configuration).

An experiment counts as previously verified on this host when the evidence root contains a bundle
whose integrity verifies *now* and whose recorded status is PASS. Corrupt or non-PASS bundles are
reported, never counted.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from linuxforge.evidence.verify import verify_bundle
from linuxforge.evidence.writer import RUN_ID_RE

MAX_BUNDLES = 500


@dataclass(frozen=True)
class VerifiedRun:
    experiment_id: str
    run_id: str
    bundle: Path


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
        try:
            exp_id = json.loads((bundle / "manifest.json").read_text())["experiment_id"]
        except (OSError, ValueError, KeyError):
            problems.append(f"{bundle.name}: manifest has no experiment_id")
            continue
        latest[str(exp_id)] = VerifiedRun(str(exp_id), bundle.name, bundle)  # names sort chronologically
    return latest, problems
