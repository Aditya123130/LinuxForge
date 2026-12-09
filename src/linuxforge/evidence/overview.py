"""`linuxforge coverage --html FILE`: a static, offline verification overview (docs/frontend/DESIGN_SYSTEM.md).

The page is a *snapshot of recorded evidence* in one evidence root, built from:

* the same data as ``linuxforge coverage --json`` (catalogue, verified-here, stale);
* each bundle's own records, read only after ``verify_bundle`` has checked them (status counts, the
  recovery phases of verified fault runs, assertion counts of lab-backed runs);
* verified benchmark campaigns under ``<root>/benchmarks``.

Nothing is executed and nothing is probed live: lab rows are the last *verified* results, and the page
says so (live state: ``linuxforge lab status``). Safety is that of the run report: Jinja2 autoescape,
a strict CSP and no external resource. The one difference is a single inline script (search and filters,
progressive enhancement) that the CSP allows by its SHA-256 hash only. Links point only at
``report.html`` files of bundles whose directory name matches the run-ID pattern, as relative,
percent-encoded paths (no scheme can appear).
"""

from __future__ import annotations

import base64
import collections
import hashlib
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from linuxforge.core.registry import OperationRegistry
from linuxforge.evidence import report as rep
from linuxforge.evidence.coverage import coverage
from linuxforge.evidence.index import MAX_BUNDLES, previously_verified
from linuxforge.evidence.verify import strict_json, verify_bundle
from linuxforge.evidence.writer import RUN_ID_RE
from linuxforge.safety.guards import Redactor

SCRIPT = """(()=>{const $=s=>document.querySelector(s),q=$('#q'),kind=$('#kind'),cls=$('#cls'),count=$('#count'),
none=$('#none'),rows=[...document.querySelectorAll('#cat tbody tr')],radios=[...document.querySelectorAll(
'input[name=state]')];function apply(){const t=q.value.trim().toLowerCase(),st=radios.find(r=>r.checked).value,
k=kind.value,c=cls.value;let n=0;for(const r of rows){const d=r.dataset,show=(!t||d.text.includes(t))&&(st==='all'
||d.group===st)&&(k==='all'||d.kind===k)&&(c==='all'||d.cls===c);r.hidden=!show;n+=show?1:0}
count.textContent='Showing '+n+' of '+rows.length;none.hidden=n>0}for(const el of [q,kind,cls,...radios])
el.addEventListener('input',apply);$('#filters').hidden=false;apply()})();"""
SCRIPT_HASH = "sha256-" + base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
CSP = (f"default-src 'none'; style-src 'unsafe-inline'; script-src '{SCRIPT_HASH}'; img-src 'none'; "
       "base-uri 'none'; form-action 'none'")  # fmt: skip

_STATE_LABEL = {"verified": "verified here", "stale": "stale", "implemented": "implemented, not verified here",
                "planned": "planned, not implemented", "invalid": "definition invalid"}  # fmt: skip
_GROUP = {"verified": "verified", "stale": "notverified", "implemented": "notverified", "planned": "planned",
          "invalid": "notverified"}  # fmt: skip

_OVERVIEW = """{% extends "base" %}{% import "macros" as m with context %}
{% block body %}
<h1 class="page">Verification overview</h1>
<p class="lead">A snapshot of the evidence recorded in <code>{{ root }}</code>, generated {{ generated }} UTC.
Only integrity-verified records are counted.</p>

<dl class="facts six">
<div><dt>Experiments verified here</dt><dd>{{ t.experiment.verified_here }} of {{ t.experiment.planned }}\
<span class="small">{{ t.experiment.implemented }} implemented</span></dd></div>
<div><dt>Fault scenarios verified here</dt><dd>{{ t.fault.verified_here }} of {{ t.fault.planned }}\
<span class="small">{{ t.fault.implemented }} implemented</span></dd></div>
<div><dt>Stale</dt><dd>{{ t.experiment.stale_here + t.fault.stale_here }}<span class="small">verified with an older
definition or tool version</span></dd></div>
<div><dt>Recorded runs</dt><dd>{{ runs.total }}<span class="small">{{ runs.by_status_text }}</span></dd></div>
<div><dt>Evidence integrity</dt><dd class="t-{{ 'PASS' if not runs.invalid else 'FAIL' }}">\
<span aria-hidden="true">{{ icon['PASS'] if not runs.invalid else icon['FAIL'] }}</span>
{{ runs.verified }} of {{ runs.total }} verify<span class="small">{{ runs.invalid }} failed the checksum check\
</span></dd></div>
<div><dt>Benchmark campaigns</dt><dd>{{ benchmarks | length }}<span class="small">verified, in this root</span></dd>
</div>
</dl>

{% if attention or problems %}
<section class="alert" aria-labelledby="attention">
<h2 id="attention">Needs attention</h2>
<ul>
{% for a in attention %}<li><strong>{{ a.id }}</strong>: latest run {{ a.status }}{% if a.reason %}: {{ a.reason }}\
{% endif %} {% if a.href %}(<a href="{{ a.href }}">open the run report</a>){% endif %}</li>{% endfor %}
{% for p in problems %}<li>{{ p }}</li>{% endfor %}
</ul>
</section>
{% endif %}

<h2 id="catalogue-h">Catalogue</h2>
<p>The fixed plan of 60 experiments and 10 fault scenarios. "Verified here" means an integrity-verified PASS run
recorded with the current definition and tool version.</p>
<div id="filters" class="filters" hidden>
<div><label for="q">Search by ID or title</label><input id="q" type="search" autocomplete="off"></div>
<fieldset><legend>State</legend><div class="seg">
<input type="radio" name="state" id="st-all" value="all" checked><label for="st-all">All</label>
<input type="radio" name="state" id="st-v" value="verified"><label for="st-v">Verified here</label>
<input type="radio" name="state" id="st-n" value="notverified"><label for="st-n">Not verified</label>
<input type="radio" name="state" id="st-p" value="planned"><label for="st-p">Planned</label>
</div></fieldset>
<div><label for="kind">Kind</label><select id="kind"><option value="all">Experiments and faults</option>
<option value="experiment">Experiments</option><option value="fault">Fault scenarios</option></select></div>
<div><label for="cls">Environment class</label><select id="cls"><option value="all">All classes</option>
<option value="A">A: native host</option><option value="B">B: rootless container</option>
<option value="C">C: disposable VM</option></select></div>
</div>
<p id="count" class="count" aria-live="polite"></p>
{% call m.table_region("Catalogue") %}
<table id="cat" class="wide">
<caption class="sr">Experiments and fault scenarios with their verification state on this host</caption>
<thead><tr><th scope="col">ID</th><th scope="col">Title</th><th scope="col">Class</th><th scope="col">Backend</th>
<th scope="col">State</th><th scope="col">Latest verified run</th><th scope="col">Syllabus</th></tr></thead>
<tbody>
{% for i in items %}
<tr data-text="{{ i.text }}" data-group="{{ i.group }}" data-kind="{{ i.kind }}" data-cls="{{ i.env_class }}">
<th scope="row"><code>{{ i.id }}</code></th><td>{{ i.title }}</td><td>{{ i.env_class }}</td><td>{{ i.backend }}</td>
<td class="{{ i.cls }}"><span aria-hidden="true">{{ i.icon }}</span> {{ i.state_label }}\
{% if i.stale %}<span class="small muted">{{ i.stale }}</span>{% endif %}</td>
<td>{% if i.href %}<a href="{{ i.href }}"><code>{{ i.verified_run }}</code></a>{% elif i.verified_run %}\
<code>{{ i.verified_run }}</code>{% else %}<span class="muted">none</span>{% endif %}</td>
<td class="wrap">{{ i.syllabus }}</td></tr>
{% endfor %}
</tbody>
</table>
{% endcall %}
<p id="none" class="empty" hidden>No item matches. Clear the search or choose "All".</p>

<h2>Fault recovery</h2>
{% if recoveries %}
<p>The latest integrity-verified PASS run of each fault scenario, drawn to scale from its own
<code>recovery.json</code>. A stale run was recorded with an older definition or tool version.</p>
{% for r in recoveries %}
<h3><code>{{ r.id }}</code> {{ r.title }}</h3>
<p class="muted">{% if r.stale %}<strong class="t-ERROR">Stale:</strong> {{ r.stale }}. {% endif %}{{ r.headline }}
Outage observed: {{ r.outage }}. {% if r.href %}<a href="{{ r.href }}">Open the
run report</a>.{% endif %}</p>
{{ m.rail(r.segments, "Recovery phases of " ~ r.id, r.total) }}
{% endfor %}
{% else %}<p class="empty">No verified fault run in this evidence root. Run <code>linuxforge fault FLT-02</code>
to record one.</p>{% endif %}

<h2>Benchmarks</h2>
{% if benchmarks %}
<p>Verified campaigns under <code>benchmarks/</code>: the headline metric of each, over its measured PASS trials.
These are historical measurements of this host, dated by campaign.</p>
{% call m.table_region("Benchmark campaigns") %}
<table class="wide">
<caption class="sr">Benchmark campaigns</caption>
<thead><tr><th scope="col">Benchmark</th><th scope="col">Status</th><th scope="col">Metric</th>
<th scope="col" class="num">n</th><th scope="col" class="num">Median</th><th scope="col" class="num">P95</th>
<th scope="col" class="num">Range</th><th scope="col" class="num">Recorded (UTC)</th></tr></thead>
<tbody>
{% for b in benchmarks %}
<tr><th scope="row">{% if b.href %}<a href="{{ b.href }}">{{ b.bench_id }}</a>{% else %}{{ b.bench_id }}{% endif %}
<span class="small muted">{{ b.title }}</span></th><td>{{ m.badge(b.status) }}</td><td>{{ b.metric }}</td>
<td class="num">{{ b.n }}</td><td class="num">{{ b.median }}</td><td class="num">{{ b.p95 }}</td>
<td class="num">{{ b.range }}</td><td class="num">{{ b.started }}</td></tr>
{% endfor %}
</tbody>
</table>
{% endcall %}
{% else %}<p class="empty">No verified benchmark campaign under <code>benchmarks/</code> in this evidence root. Run
<code>linuxforge benchmark BENCH-01</code> to record one.</p>{% endif %}

<h2>Laboratory</h2>
<p>Lab-backed items need the rootless Docker lab (<code>linuxforge lab up</code>). This section shows their last
<strong>verified results</strong>, not the lab's current state; for the live state run
<code>linuxforge lab status</code>.</p>
{% if lab %}
{% call m.table_region("Lab-backed items") %}
<table class="wide">
<caption class="sr">Last verified results of lab-backed items</caption>
<thead><tr><th scope="col">ID</th><th scope="col">Title</th><th scope="col">Last verified</th>
<th scope="col">Assertions</th><th scope="col">Cleanup</th></tr></thead>
<tbody>
{% for i in lab %}
<tr><th scope="row"><code>{{ i.id }}</code></th><td>{{ i.title }}</td>
<td>{% if i.href %}<a href="{{ i.href }}">{{ i.when }}</a>{% else %}<span class="muted">{{ i.when }}</span>{% endif %}
</td><td>{{ i.assertions }}</td><td>{{ i.cleanup }}</td></tr>
{% endfor %}
</tbody>
</table>
{% endcall %}
{% else %}<p class="empty">No lab-backed item is implemented.</p>{% endif %}
{% endblock %}
{% block footer %}<p>{{ note }}</p>{% endblock %}
"""

rep.register_template("overview", _OVERVIEW)


def _href(target: Path, out_dir: Path) -> str:
    """A relative, percent-encoded link to a report file (``:`` is encoded, so no scheme can appear)."""
    return quote(Path(os.path.relpath(target, out_dir)).as_posix(), safe="/")


def _display_root(root: Path, redactor: Redactor | None = None) -> str:
    home = str(Path.home())
    text = str(root.resolve())
    text = "~" + text[len(home) :] if text == home or text.startswith(home + os.sep) else text
    # FIN-DEF-003: a root outside the home directory can still name the user or the host
    return (redactor if redactor is not None else Redactor())(text)


def _scan_runs(root: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]], dict[str, dict[str, bytes]]]:
    """Every run bundle once: status counts, the latest record per item and the verified bytes of each bundle."""
    counts: collections.Counter[str] = collections.Counter()
    latest: dict[str, dict[str, Any]] = {}
    contents: dict[str, dict[str, bytes]] = {}
    total = invalid = 0
    if root.is_dir() and not root.is_symlink():
        names = sorted(p.name for p in root.iterdir() if RUN_ID_RE.match(p.name))[-MAX_BUNDLES:]
        for name in names:
            total += 1
            v = verify_bundle(root / name)
            if not v.ok:
                invalid += 1
                continue
            try:
                result = strict_json(v.contents["result.json"])
            except (KeyError, ValueError, UnicodeDecodeError):
                invalid += 1
                continue
            if not isinstance(result, dict):
                invalid += 1
                continue
            status = rep._status(result.get("status"))
            counts[status] += 1
            exp = str(result.get("experiment", ""))
            latest[exp] = {"run_id": name, "status": status, "reason": rep._compact(result.get("reason", ""))}
            contents[name] = v.contents
    order = [s for s in rep.STATUSES if counts[s]]
    text = ", ".join(f"{counts[s]} {s}" for s in order) or "none recorded"
    return ({"total": total, "invalid": invalid, "verified": total - invalid, "by_status_text": text},
            latest, contents)  # fmt: skip


def _benchmarks(root: Path, out_dir: Path) -> list[dict[str, Any]]:
    broot = root / "benchmarks"
    rows: list[dict[str, Any]] = []
    if not broot.is_dir() or broot.is_symlink():
        return rows
    for name in sorted(p.name for p in broot.iterdir() if RUN_ID_RE.match(p.name)):
        v = verify_bundle(broot / name)
        if not v.ok or "campaign.json" not in v.contents:
            continue
        try:
            c = strict_json(v.contents["campaign.json"])
        except (ValueError, UnicodeDecodeError):
            continue
        if not isinstance(c, dict):
            continue
        summary = {s.get("metric"): s for s in c.get("summary", []) if isinstance(s, dict)}
        metric = next((m for m in rep.HEADLINE_METRICS if m in summary), None)
        s = summary.get(metric, {}) if metric else {}
        unit = rep._compact(s.get("unit", ""))
        started = rep._ts(c.get("started_at"))
        rows.append({
            "bench_id": rep._compact(c.get("bench_id", "?")), "title": rep._compact(c.get("title", "")),
            "status": rep._status(c.get("status")), "metric": metric or "none recorded",
            "n": rep._compact(s.get("n", "")),
            "median": f"{rep.fmt_value(s.get('median'))} {unit}" if s else "",
            "p95": f"{rep.fmt_value(s.get('p95'))} {unit}" if s else "",
            "range": f"{rep.fmt_value(s.get('min'))} to {rep.fmt_value(s.get('max'))} {unit}" if s else "",
            "started": started.strftime("%Y-%m-%d %H:%M") if started else "",
            "href": _href(broot / name / "report.html", out_dir) if "report.html" in v.contents else "",
        })  # fmt: skip
    return sorted(rows, key=lambda r: (r["bench_id"], r["started"]))


def render_overview(registry: OperationRegistry, evidence_root: Path, tool_version: str, out_file: Path) -> bytes:
    out_dir = out_file.resolve().parent
    scan = previously_verified(evidence_root)
    data = coverage(registry, evidence_root, tool_version, scan=scan)
    runs, latest, contents = _scan_runs(evidence_root)

    items, lab, recoveries, attention = [], [], [], []
    for i in data["items"]:
        state = ("verified" if i["verified_here"] else "stale" if i["stale"] else i["state"]
                 if i["state"] in ("implemented", "planned", "invalid") else "implemented")  # fmt: skip
        vr = i["verified_run"]
        run_id = vr if isinstance(vr, str) and RUN_ID_RE.match(vr) else None  # only run-ID names become links
        href = _href(evidence_root / run_id / "report.html", out_dir) if run_id else ""
        cls = "t-PASS" if state == "verified" else "t-ERROR" if state in ("stale", "invalid") else "t-NONE"
        icon = rep.ICON["PASS"] if state == "verified" else rep.ICON["ERROR"] if cls == "t-ERROR" else rep.ICON["NONE"]
        items.append({
            "id": i["id"], "title": i["title"], "kind": i["kind"], "env_class": i["env_class"],
            "backend": i.get("backend") or "", "group": _GROUP.get(state, "notverified"),
            "state_label": _STATE_LABEL.get(state, state), "cls": cls, "icon": icon,
            "stale": "; ".join(i["stale"]), "verified_run": run_id or "", "href": href,
            "syllabus": ", ".join(i["syllabus"]), "text": f"{i['id']} {i['title']}".lower(),
        })  # fmt: skip
        last = latest.get(i["id"])
        if last and last["status"] != "PASS":
            attention.append({"id": i["id"], "status": last["status"], "reason": last["reason"],
                              "href": _href(evidence_root / last["run_id"] / "report.html", out_dir)})  # fmt: skip
        files = contents.get(run_id or "", {})
        if i["kind"] == "fault" and files:
            recovery = rep._json(files.get("recovery.json"))
            cleanup = rep._json(files.get("cleanup.json"))
            if isinstance(recovery, dict) and recovery.get("applicable") is True:
                view = rep._recovery(recovery, cleanup if isinstance(cleanup, dict) else {})
                recoveries.append({"id": i["id"], "title": i["title"], "href": href, "stale": "; ".join(i["stale"]),
                                   **view})  # fmt: skip
        if "lab_running" in i.get("requires", []):
            when, a_text, c_text = "not verified here", "", ""
            if files:
                result = rep._json(files.get("result.json"))
                t0 = rep._ts(result.get("started_at")) if isinstance(result, dict) else None
                when = t0.strftime("%Y-%m-%d %H:%M UTC") if t0 else run_id or ""
                raw = rep._json(files.get("assertions.json"))
                al = [a for a in raw.get("assertions", []) if isinstance(a, dict)] if isinstance(raw, dict) else []
                a_text = f"{sum(1 for a in al if a.get('outcome') == 'pass')} of {len(al)} passed"
                c_text = "verified" if isinstance(result, dict) and result.get("cleanup_verified") is True else "no"
            lab.append({"id": i["id"], "title": i["title"], "when": when, "href": href, "assertions": a_text,
                        "cleanup": c_text})  # fmt: skip
    common = rep._common(tool_version, "Verification overview")
    common["csp"] = CSP
    html = rep._ENV.get_template("overview").render(
        **common, title="LinuxForge verification overview", root=_display_root(evidence_root),
        generated=datetime.now(UTC).strftime("%Y-%m-%d %H:%M"), t=data["totals"], runs=runs, items=items,
        attention=attention, problems=data["scan_problems"], recoveries=recoveries,
        benchmarks=_benchmarks(evidence_root, out_dir), lab=lab, note=data["note"],
    )  # fmt: skip
    return html.replace("</body>", f"<script>{SCRIPT}</script>\n</body>", 1).encode("utf-8")
