"""`linuxforge coverage` (CLI-15): planned vs implemented vs verified on this host.

* **planned**: the fixed MDP plan (60 experiments, 10 fault scenarios);
* **implemented**: a valid definition exists in the catalogue (not a claim that it works);
* **verified here**: the local evidence root holds an integrity-verified PASS bundle for it, recorded
  with the *current* definition and tool version (``evidence.index.staleness``). Nothing else counts.

Syllabus coverage is derived from the ``syllabus:`` lists of implemented definitions. The
project-wide status (including guided demonstrations and case studies, which never count as
verified) lives in ``docs/traceability/SYLLABUS_TRACEABILITY_MATRIX.md``; this command reports only what this host can
prove from its own evidence.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from linuxforge.core import catalogue
from linuxforge.core.errors import LinuxForgeError
from linuxforge.core.registry import OperationRegistry
from linuxforge.evidence.index import VerifiedRun, previously_verified, staleness
from linuxforge.evidence.provenance import definition_sha256


def coverage(
    registry: OperationRegistry,
    evidence_root: Path,
    tool_version: str,
    scan: tuple[dict[str, VerifiedRun], list[str]] | None = None,
) -> dict[str, Any]:
    """``scan`` reuses a ``previously_verified(evidence_root)`` result (the overview page scans once)."""
    verified, scan_problems = scan if scan is not None else previously_verified(evidence_root)
    items: list[dict[str, Any]] = []
    syllabus: dict[str, dict[str, Any]] = {}
    for kind, label in (("experiments", "experiment"), ("faults", "fault")):
        for e in catalogue.entries(registry, kind=kind):  # type: ignore[arg-type]
            item: dict[str, Any] = {
                "id": e.id, "kind": label, "title": e.title, "env_class": e.env_class, "state": e.state,
                "syllabus": [], "verified_here": False, "verified_run": None, "stale": [],
                "backend": None, "requires": [],
            }  # fmt: skip
            if e.state == "implemented":
                try:
                    loaded = catalogue.load(e.id, registry)
                except LinuxForgeError:
                    loaded = None
                if loaded is not None:
                    item["syllabus"] = list(loaded.experiment.syllabus)
                    item["backend"] = loaded.experiment.backend
                    item["requires"] = list(loaded.experiment.requires)
                    run = verified.get(e.id)
                    if run is not None:
                        stale = staleness(run, definition_sha256(loaded.raw), tool_version)
                        item.update(verified_run=run.run_id, stale=stale, verified_here=not stale)
            for sid in item["syllabus"]:
                row = syllabus.setdefault(sid, {"id": sid, "items": [], "verified_by": []})
                row["items"].append(e.id)
                if item["verified_here"]:
                    row["verified_by"].append(e.id)
            items.append(item)

    def count(kind: str, pred: Any) -> int:
        return sum(1 for i in items if i["kind"] == kind and pred(i))

    totals: dict[str, dict[str, Any]] = {
        kind: {
            "planned": count(kind, lambda i: True),
            "implemented": count(kind, lambda i: i["state"] == "implemented"),
            "invalid": count(kind, lambda i: i["state"] == "invalid"),
            "verified_here": count(kind, lambda i: i["verified_here"]),
            "stale_here": count(kind, lambda i: bool(i["stale"])),
        }
        for kind in ("experiment", "fault")
    }
    srows = sorted(syllabus.values(), key=lambda r: r["id"])
    totals["syllabus"] = {
        "ids_referenced_by_implemented_definitions": len(srows),
        "ids_referenced_by_an_item_verified_here": sum(1 for r in srows if r["verified_by"]),
        "caveat": "a reference is not full coverage of that syllabus item (some are partial or guided); "
        "see docs/traceability/SYLLABUS_TRACEABILITY_MATRIX.md",
    }
    return {
        "evidence_root": str(evidence_root),
        "totals": totals,
        "items": items,
        "syllabus": srows,
        "scan_problems": scan_problems,
        "note": "verified_here = an integrity-verified PASS bundle in this evidence root, recorded with the "
        "current definition and tool version; implemented = a valid definition exists (not verified); "
        "project-wide status: docs/traceability/SYLLABUS_TRACEABILITY_MATRIX.md",
    }
