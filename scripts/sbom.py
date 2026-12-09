#!/usr/bin/env python3
"""Write a minimal CycloneDX 1.5 SBOM for the LinuxForge runtime (REL-04) from requirements.lock.

Usage: .venv/bin/python scripts/sbom.py OUT.json

Components are the pinned *runtime* section of requirements.lock (what `pip install linuxforge` needs),
with licences read from the metadata of the packages installed in the running interpreter. A licence that
cannot be read is recorded as such, never guessed. Development tools (pytest, ruff, mypy, ShellCheck, ...)
are not part of the runtime and are listed separately under "properties" for completeness.
"""

from __future__ import annotations

import contextlib
import json
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = re.compile(r"^([A-Za-z0-9_.-]+)==([^\s;#]+)")


def sections() -> dict[str, list[tuple[str, str]]]:
    out: dict[str, list[tuple[str, str]]] = {"runtime": [], "dev": []}
    current = None
    for line in (ROOT / "requirements.lock").read_text(encoding="utf-8").splitlines():
        if line.startswith("# ----"):
            current = "runtime" if "runtime" in line else "dev"
        m = PIN.match(line)
        if m and current:
            out[current].append((m.group(1), m.group(2)))
    return out


def licence(name: str) -> str:
    try:
        md = metadata.metadata(name)
    except metadata.PackageNotFoundError:
        return "UNKNOWN (not installed in this interpreter)"
    expr = md.get("License-Expression")
    if expr:
        return str(expr)
    classifiers = [c.split("::")[-1].strip() for c in md.get_all("Classifier") or [] if c.startswith("License ::")]
    if classifiers:
        return " AND ".join(classifiers)
    text = (md.get("License") or "").strip()
    return text.splitlines()[0][:80] if text else "UNKNOWN (no licence metadata)"


def component(name: str, version: str) -> dict[str, object]:
    installed = None
    with contextlib.suppress(metadata.PackageNotFoundError):
        installed = metadata.version(name)
    comp: dict[str, object] = {
        "type": "library",
        "name": name,
        "version": version,
        "purl": f"pkg:pypi/{name.lower().replace('_', '-')}@{version}",
        "licenses": [{"license": {"name": licence(name)}}],
    }
    if installed != version:
        comp["properties"] = [{"name": "linuxforge:installed_version", "value": str(installed)}]
    return comp


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    sec = sections()
    version = re.search(r'__version__\s*=\s*"([^"]+)"', (ROOT / "src/linuxforge/__init__.py").read_text())
    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application",
                "name": "linuxforge",
                "version": version.group(1) if version else "unknown",
                "licenses": [{"license": {"id": "Apache-2.0"}}],
                "purl": f"pkg:pypi/linuxforge@{version.group(1) if version else 'unknown'}",
            },
            "properties": [
                {"name": "linuxforge:source", "value": "requirements.lock (runtime section), installed metadata"},
                {"name": "linuxforge:dev_tools_not_shipped", "value": ", ".join(f"{n}=={v}" for n, v in sec["dev"])},
            ],
        },
    }
    components = [component(n, v) for n, v in sec["runtime"]]
    bom["components"] = components
    Path(argv[0]).write_text(json.dumps(bom, indent=1) + "\n", encoding="utf-8")
    for c in components:
        print(f"{c['name']}=={c['version']}: {c['licenses']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
