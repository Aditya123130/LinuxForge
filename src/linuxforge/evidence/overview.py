"""`linuxforge coverage --html FILE`: a static, offline verification overview (docs/design-system.md).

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
import math
import os
import re
import textwrap
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from linuxforge.core import catalogue
from linuxforge.core.errors import LinuxForgeError
from linuxforge.core.registry import OperationRegistry
from linuxforge.evidence import report as rep
from linuxforge.evidence.coverage import coverage
from linuxforge.evidence.index import MAX_BUNDLES, previously_verified
from linuxforge.evidence.verify import strict_json, verify_bundle
from linuxforge.evidence.writer import RUN_ID_RE
from linuxforge.safety.guards import Redactor

SCRIPT = """(()=>{const $=s=>document.querySelector(s),q=$('#q'),cat=$('#category'),cls=$('#cls'),count=$('#count'),
none=$('#none'),rows=[...document.querySelectorAll('#cat tbody tr')],radios=[...document.querySelectorAll(
'input[name=state]')];function apply(){const t=q.value.trim().toLowerCase(),st=radios.find(r=>r.checked).value,
k=cat.value,c=cls.value;let n=0;for(const r of rows){const d=r.dataset,show=(!t||d.text.includes(t))&&(st==='all'
||d.group===st)&&(k==='all'||d.cat===k)&&(c==='all'||d.cls===c);r.hidden=!show;n+=show?1:0}
count.textContent='Showing '+n+' of '+rows.length;none.hidden=n>0}for(const el of [q,cat,cls,...radios])
el.addEventListener('input',apply);$('#filters').hidden=false;apply()})();"""
SCRIPT_HASH = "sha256-" + base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
CSP = (f"default-src 'none'; style-src 'unsafe-inline'; script-src '{SCRIPT_HASH}'; img-src 'none'; "
       "base-uri 'none'; form-action 'none'")  # fmt: skip

_NAV = (("overview", "home", "Overview"), ("recovery", "refresh", "Fault recovery"),
        ("records", "record", "Run reports"), ("experiments", "flask", "Experiments"),
        ("benchmarks", "bars", "Benchmarks"), ("coverage", "grid", "Coverage"),
        ("evidence", "shield", "Evidence"), ("documentation", "book", "Documentation"))  # fmt: skip
# state -> (label, badge class, icon key, filter group)
_STATES = {"verified": ("Verified here", "PASS", "PASS", "verified"),
           "stale": ("Stale", "ERROR", "ERROR", "notverified"),
           "implemented": ("Implemented", "INFO", "NONE", "notverified"),
           "planned": ("Planned", "NONE", "NONE", "planned"),
           "invalid": ("Invalid definition", "ERROR", "ERROR", "notverified")}  # fmt: skip
_NO_CATEGORY = "unassigned"  # a planned experiment has no definition yet, so no catalogue directory
_CATEGORY = {"bash": "Bash", "faults": "Fault scenarios", "filesystem": "Filesystem", "network": "Network",
             "opensource": "Open source", "security": "Security", "services": "Services", "system": "System",
             "virtualization": "Virtualization", _NO_CATEGORY: "Not assigned"}  # fmt: skip
_CLASSES = {"A": "native host", "B": "rootless container", "C": "disposable VM"}
MAX_RECENT = 8
MAX_SUMMARY = 110

_OVERVIEW = """{% extends "base" %}{% import "macros" as m with context %}
{% macro scenario_note(r) %}<p class="muted">{% if r.stale %}<strong class="t-ERROR">Stale:</strong> {{ r.stale }}. \
{% endif %}{{ r.headline }} Outage observed (detection + restoration): {{ r.outage }}. {% if r.href %}\
<a href="{{ r.href }}">Open the run report</a>.{% endif %}</p>{% endmacro %}
{% block body %}
<div class="top">
<div><h1>Verification overview</h1>
<p class="sub">Offline evidence snapshot of <code>{{ root }}</code>, LinuxForge {{ tool_version }}</p></div>
<div class="tags"><span class="pill">{{ m.ic("clock") }}Generated {{ generated }} UTC</span></div>
</div>

<dl class="cards" id="overview">
{% for c in cards %}
<div><dt>{{ m.ic(c.icon) }}{{ c.label }}</dt><dd class="v">{{ c.implemented }} / {{ c.planned }}</dd>
{{ m.meter(c.meter, c.percent) }}<dd class="n">{{ c.note }}</dd></div>
{% endfor %}
<div><dt>{{ m.ic("bars") }}Qualified benchmarks</dt><dd class="v">{{ qualified }}</dd>
<dd class="n">{{ benchmarks | length }} verified campaign{{ "" if benchmarks | length == 1 else "s" }} in this evidence
root</dd></div>
<div><dt>{{ m.ic("shield") }}Evidence integrity</dt>
{% if not runs.total %}<dd class="v txt t-NONE">No records</dd>
{% elif runs.invalid %}<dd class="v txt t-FAIL">{{ m.mark("FAIL") }} {{ runs.invalid }} failed</dd>
{% else %}<dd class="v txt t-PASS">{{ m.mark("PASS") }} Verified</dd>{% endif %}
<dd class="n">{{ runs.verified }} of {{ runs.total }} verify against their checksums</dd></div>
</dl>
<ul class="key">
<li><span class="sw b-ok"></span>verified here</li><li><span class="sw b-stale"></span>stale</li>
<li><span class="sw b-impl"></span>implemented, no PASS record here</li><li><span class="sw rest"></span>planned</li>
</ul>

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

<section class="panel" id="recovery">
{% if recoveries %}
{% set r = recoveries[0] %}
{{ m.head("refresh", "Recovery phases", "The most recent verified fault run: " ~ r.id ~ ", " ~ r.title) }}
{{ m.flow(r, "Fault and recovery steps of " ~ r.id) }}
{{ scenario_note(r) }}
<details><summary>All verified fault scenarios <span class="muted">({{ recoveries | length }}), with every measured
phase to scale</span></summary><div class="body">
{% for r in recoveries %}
<h3><code>{{ r.id }}</code> {{ r.title }}</h3>
{% if not loop.first %}{{ scenario_note(r) }}{% endif %}
{{ m.rail(r.segments, "Recovery phases of " ~ r.id, r.total) }}
{% endfor %}
</div></details>
<p class="muted small">Each scenario shows its latest integrity-verified PASS run, from its own
<code>recovery.json</code>. Times count from the start of the fault injection.</p>
{% else %}
{{ m.head("refresh", "Recovery phases") }}
<p class="empty">No verified fault run in this evidence root. Run <code>linuxforge fault FLT-07</code>
to record one.</p>{% endif %}
</section>

<div class="two">
<section class="panel" id="records">
{{ m.head("record", "Recent verification records", "The latest runs whose checksums verify, newest first.") }}
{% if recent %}
{% call m.table_region("Recent verification records") %}
<table class="mid">
<caption class="sr">Recent verification records</caption>
<thead><tr><th scope="col">Record</th><th scope="col">Type</th><th scope="col">Description</th>
<th scope="col">Status</th><th scope="col" class="num">Duration</th></tr></thead>
<tbody>
{% for x in recent %}
<tr><th scope="row">{% if x.href %}<a href="{{ x.href }}"><code>{{ x.id }}</code></a>{% else %}\
<code>{{ x.id }}</code>{% endif %}</th><td>{{ x.type }}</td>
<td>{{ x.name }}<span class="small mono">{{ x.run_id }}</span></td><td>{{ m.badge(x.status) }}</td>
<td class="num">{{ x.duration }}</td></tr>
{% endfor %}
</tbody>
</table>
{% endcall %}
<p class="muted small">{{ runs.total }} recorded runs: {{ runs.by_status_text }}; {{ runs.invalid }} failed the checksum
check.</p>
{% else %}<p class="empty">No run in this evidence root verifies. Run <code>linuxforge run EXP-001</code> to record
one.</p>{% endif %}
</section>

<section class="panel">
{{ m.head("bars", "Benchmark downtime", "Median service downtime per scenario; lower is better.") }}
{% if bars %}
<dl class="hb">
{% for b in bars.rows %}
<dt>{{ b.title }}</dt>
<dd class="track" aria-hidden="true"><span class="bar" style="flex:{{ b.grow }} 1 0"></span>\
<span style="flex:{{ b.rest }} 1 0"></span></dd><dd class="val">{{ b.value }}</dd>
{% endfor %}
</dl>
<div class="hb" aria-hidden="true"><div class="ticks"><span class="z">0</span>\
{% for t in bars.ticks %}<span>{{ t }}</span>{% endfor %}</div><p class="axis">Downtime ({{ bars.unit }})</p></div>
<p class="muted small">The latest qualifying campaign of each benchmark, measured PASS trials only. The scenarios break
different services, so the bars compare recovery costs, not tools.{% if bars.mixed %} These campaigns were recorded on
different source revisions or environments; compare them with care.{% endif %}</p>
{% else %}<p class="empty">No qualifying downtime campaign in this evidence root.</p>{% endif %}
</section>
</div>

<section class="panel" id="experiments">
{{ m.head("flask", "Experiment catalogue", "The fixed plan of 60 experiments and 10 fault scenarios. \
Implemented means a valid definition exists; verified here means this evidence root proves a PASS with the current \
version.") }}
<div id="filters" class="filters" hidden>
<div><label for="q">Search by ID, title or summary</label><input id="q" type="search" autocomplete="off"></div>
<div><label for="category">Category</label><select id="category"><option value="all">All categories</option>
{% for value, label in categories %}<option value="{{ value }}">{{ label }}</option>{% endfor %}</select></div>
<div><label for="cls">Environment class</label><select id="cls"><option value="all">All classes</option>
<option value="A">A: native host</option><option value="B">B: rootless container</option>
<option value="C">C: disposable VM</option></select></div>
<fieldset><legend>State</legend><div class="seg">
<input type="radio" name="state" id="st-all" value="all" checked><label for="st-all">All</label>
<input type="radio" name="state" id="st-v" value="verified"><label for="st-v">Verified here</label>
<input type="radio" name="state" id="st-n" value="notverified"><label for="st-n">Not verified</label>
<input type="radio" name="state" id="st-p" value="planned"><label for="st-p">Planned</label>
</div></fieldset>
</div>
<p id="count" class="count" aria-live="polite"></p>
{% call m.table_region("Catalogue") %}
<table id="cat" class="wide">
<caption class="sr">Experiments and fault scenarios with their verification state on this host</caption>
<thead><tr><th scope="col">ID</th><th scope="col">Experiment</th><th scope="col">Category</th>
<th scope="col">Status</th><th scope="col">Runs on</th><th scope="col">Summary</th>
<th scope="col">Latest verified run</th></tr></thead>
<tbody>
{% for i in items %}
<tr data-text="{{ i.text }}" data-group="{{ i.group }}" data-cat="{{ i.category }}" data-cls="{{ i.env_class }}">
<th scope="row"><code>{{ i.id }}</code></th><td>{{ i.title }}</td>
<td>{% if i.category == "unassigned" %}<span class="muted">{{ i.category_label }}</span>{% else %}\
<span class="badge s-INFO">{{ i.category_label }}</span>{% endif %}</td>
<td><span class="badge s-{{ i.badge }}">{{ m.mark(i.icon) }}{{ i.state_label }}</span>\
{% if i.stale %}<span class="small">{{ i.stale }}</span>{% endif %}</td>
<td>{% if i.backend %}{{ i.backend }}<span class="small">class {{ i.env_class }}</span>{% else %}\
<span class="muted">class {{ i.env_class }}</span>{% endif %}</td>
<td class="sum">{{ i.summary }}</td>
<td>{% if i.href %}<a href="{{ i.href }}"><code>{{ i.verified_run }}</code></a>{% elif i.verified_run %}\
<code>{{ i.verified_run }}</code>{% else %}<span class="muted">none</span>{% endif %}</td></tr>
{% endfor %}
</tbody>
</table>
{% endcall %}
<p id="none" class="empty" hidden>No item matches. Clear the search or choose "All".</p>
</section>

<section class="panel" id="benchmarks">
{{ m.head("bars", "Benchmark campaigns", "Historical measurements of one host, dated by campaign: the headline metric \
over the measured PASS trials.") }}
{% if benchmarks %}
{% call m.table_region("Benchmark campaigns") %}
<table class="wide">
<caption class="sr">Benchmark campaigns</caption>
<thead><tr><th scope="col">Benchmark</th><th scope="col">Status</th><th scope="col">Qualifying</th>
<th scope="col">Metric</th><th scope="col" class="num">n</th><th scope="col" class="num">Median</th>
<th scope="col" class="num">P95</th><th scope="col" class="num">Range</th><th scope="col">Campaign</th></tr></thead>
<tbody>
{% for b in benchmarks %}
<tr><th scope="row">{{ b.bench_id }}<span class="small">{{ b.title }}</span></th><td>{{ m.badge(b.status) }}</td>
<td>{{ "yes" if b.qualifying else "no" }}</td><td>{{ b.metric }}</td>
<td class="num">{{ b.n }}</td><td class="num">{{ b.median }}</td><td class="num">{{ b.p95 }}</td>
<td class="num">{{ b.range }}</td><td>{% if b.href %}<a href="{{ b.href }}"><code>{{ b.run_id }}</code></a>{% else %}\
<code>{{ b.run_id }}</code>{% endif %}<span class="small">{{ b.started }} UTC</span></td></tr>
{% endfor %}
</tbody>
</table>
{% endcall %}
{% else %}<p class="empty">No verified benchmark campaign under <code>benchmarks/</code> in this evidence root. Run
<code>linuxforge benchmark BENCH-06</code> to record one.</p>{% endif %}
</section>

<section class="panel" id="coverage">
{{ m.head("grid", "Coverage", "Counts of catalogue items. Implemented is a count of valid definitions, not of \
successful runs.") }}
<div class="three">
<div><h3>By category</h3>
{% call m.table_region("Coverage by category") %}
<table><thead><tr><th scope="col">Category</th><th scope="col" class="num">Implemented</th>
<th scope="col" class="num">Verified here</th></tr></thead><tbody>
{% for x in by_category %}<tr><th scope="row">{{ x.label }}</th><td class="num">{{ x.implemented }}</td>\
<td class="num">{{ x.verified }}</td></tr>{% endfor %}
</tbody></table>{% endcall %}</div>
<div><h3>By environment class</h3>
{% call m.table_region("Coverage by environment class") %}
<table><thead><tr><th scope="col">Class</th><th scope="col" class="num">Planned</th>
<th scope="col" class="num">Implemented</th><th scope="col" class="num">Verified here</th></tr></thead><tbody>
{% for x in by_class %}<tr><th scope="row">{{ x.id }}<span class="small">{{ x.label }}</span></th>\
<td class="num">{{ x.planned }}</td><td class="num">{{ x.implemented }}</td><td class="num">{{ x.verified }}</td></tr>\
{% endfor %}
</tbody></table>{% endcall %}
<p class="muted small">Class C topics need a disposable VM. They are guided procedures or not implemented, and never
count as verified.</p></div>
<div><h3>Capabilities that implemented items need</h3>
{% call m.table_region("Capability requirements") %}
<table><thead><tr><th scope="col">Capability</th><th scope="col" class="num">Items</th></tr></thead><tbody>
{% for name, n in capabilities %}<tr><th scope="row"><code>{{ name }}</code></th><td class="num">{{ n }}</td></tr>\
{% endfor %}
</tbody></table>{% endcall %}</div>
</div>
</section>

<section class="panel" id="evidence">
{{ m.head("shield", "Evidence", "What the numbers on this page rest on.") }}
<dl class="facts">
<div><dt>Recorded runs</dt><dd>{{ runs.total }}<span class="small">{{ runs.by_status_text }}</span></dd></div>
<div><dt>Checksum check</dt><dd class="t-{{ 'FAIL' if runs.invalid else 'PASS' if runs.total else 'NONE' }}">\
{{ m.mark('FAIL' if runs.invalid else 'PASS' if runs.total else 'NONE') }}
{{ runs.verified }} of {{ runs.total }} verify<span class="small">{{ runs.invalid }} failed the checksum check</span>\
</dd></div>
<div><dt>Experiments verified here</dt><dd>{{ t.experiment.verified_here }} of {{ t.experiment.planned }}\
<span class="small">{{ t.experiment.stale_here }} stale</span></dd></div>
<div><dt>Fault scenarios verified here</dt><dd>{{ t.fault.verified_here }} of {{ t.fault.planned }}\
<span class="small">{{ t.fault.stale_here }} stale</span></dd></div>
</dl>
<h3>Laboratory</h3>
<p class="muted">Lab-backed items need the rootless Docker lab (<code>linuxforge lab up</code>). This table shows their
last <strong>verified results</strong>, not the lab's current state; for the live state run
<code>linuxforge lab status</code>.</p>
{% if lab %}
{% call m.table_region("Lab-backed items") %}
<table class="mid">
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
</section>

<section class="panel" id="documentation">
{{ m.head("book", "Documentation", "How to read this page.") }}
<dl class="terms">
<dt>Planned</dt><dd>An item of the fixed plan: 60 experiments and 10 fault scenarios. This is the denominator of the
implemented counts.</dd>
<dt>Implemented</dt><dd>A valid definition exists in the catalogue. It is not a claim that it passed here.</dd>
<dt>Verified here</dt><dd>This evidence root holds a PASS run whose checksums verify, recorded with the current
definition and tool version.</dd>
<dt>Stale</dt><dd>A verified PASS run exists, but the definition or the tool version has changed since. Run the item
again to refresh it.</dd>
<dt>Qualified benchmark</dt><dd>A verified campaign with at least 3 warm-ups and 30 measured trials, all of them
PASS.</dd>
<dt>Integrity</dt><dd>The files match the checksums written with them. It does not prove who wrote them.</dd>
</dl>
<p class="muted">The guides are in the <code>docs/</code> directory of the source repository. To inspect one record, run
<code>linuxforge verify-evidence</code> and <code>linuxforge report</code> on its directory.</p>
</section>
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


def _scan_runs(root: Path, out_dir: Path) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, dict[str, bytes]]]:
    """Every run bundle once: status counts, one record per verified bundle (oldest first) and its verified bytes."""
    counts: collections.Counter[str] = collections.Counter()
    records: list[dict[str, Any]] = []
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
            exp = rep._compact(result.get("experiment", ""))
            records.append({
                "run_id": name, "id": exp, "type": "Fault" if exp.startswith("FLT-") else "Experiment",
                "name": rep._compact(result.get("name", "")), "status": status,
                "reason": rep._compact(result.get("reason", "")), "duration": rep._duration(result),
                "href": _href(root / name / "report.html", out_dir) if "report.html" in v.contents else "",
            })  # fmt: skip
            contents[name] = v.contents
    order = [s for s in rep.STATUSES if counts[s]]
    text = ", ".join(f"{counts[s]} {s}" for s in order) or "none recorded"
    return ({"total": total, "invalid": invalid, "verified": total - invalid, "by_status_text": text},
            records, contents)  # fmt: skip


def _benchmarks(root: Path, out_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Verified campaigns under ``<root>/benchmarks``, and the ones that could not be read or verified."""
    broot = root / "benchmarks"
    rows: list[dict[str, Any]] = []
    problems: list[str] = []
    if not broot.is_dir() or broot.is_symlink():
        return rows, problems
    for name in sorted(p.name for p in broot.iterdir() if RUN_ID_RE.match(p.name)):
        v = verify_bundle(broot / name)
        try:
            c = strict_json(v.contents["campaign.json"]) if v.ok else None
        except (KeyError, ValueError, UnicodeDecodeError):
            c = None
        if not isinstance(c, dict):
            problems.append(f"benchmarks/{name}: integrity check failed or not a campaign; not counted")
            continue
        summary = {rep._compact(s.get("metric", "")): s for s in rep._list(c.get("summary")) if isinstance(s, dict)}
        metric = next((m for m in rep.HEADLINE_METRICS if m in summary), None)
        s = summary.get(metric, {}) if metric else {}
        unit = rep._compact(s.get("unit", ""))
        started = rep._ts(c.get("started_at"))
        env = rep._map(c.get("environment"))
        rows.append({
            "run_id": name, "bench_id": rep._compact(c.get("bench_id", "?")), "title": rep._compact(c.get("title", "")),
            "status": rep._status(c.get("status")), "metric": metric or "none recorded",
            "qualifying": c.get("qualifying") is True and c.get("status") == "PASS",
            "n": rep._compact(s.get("n", "")), "unit": unit, "median_v": rep._number(s.get("median")),
            "median": f"{rep.fmt_value(s.get('median'))} {unit}" if s else "",
            "p95": f"{rep.fmt_value(s.get('p95'))} {unit}" if s else "",
            "range": f"{rep.fmt_value(s.get('min'))} to {rep.fmt_value(s.get('max'))} {unit}" if s else "",
            "started": started.strftime("%Y-%m-%d %H:%M") if started else "",
            "context": rep._compact([env.get(k) for k in ("linuxforge", "kernel_release", "cpu_model", "python")]),
            "href": _href(broot / name / "report.html", out_dir) if "report.html" in v.contents else "",
        })  # fmt: skip
    return sorted(rows, key=lambda r: (r["bench_id"], r["run_id"])), problems


def _downtime_bars(benchmarks: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The latest qualifying downtime campaign of each benchmark, on one linear axis that starts at zero."""
    latest = {b["bench_id"]: b for b in benchmarks  # sorted by run ID, so the last one wins
              if b["qualifying"] and b["metric"] == "downtime_ms" and b["unit"] == "ms"
              and b["median_v"] is not None and b["median_v"] >= 0}  # fmt: skip
    rows = sorted(latest.values(), key=lambda b: -b["median_v"])
    if not rows or rows[0]["median_v"] <= 0:
        return None
    raw = rows[0]["median_v"] / 4  # four equal intervals, the last tick at or above the longest bar
    mag = 10.0 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10) if m * mag >= raw)
    top = 4 * step
    return {
        "unit": "ms", "ticks": [f"{step * k:,g}" for k in (1, 2, 3, 4)],
        "mixed": len({b["context"] for b in rows}) > 1,
        "rows": [{"title": b["title"], "value": b["median"], "grow": f"{b['median_v'] / top * 1000:.3f}",
                  "rest": f"{(1 - b['median_v'] / top) * 1000:.3f}"} for b in rows],
    }  # fmt: skip


def _summary(description: str) -> str:
    """The first sentence of a definition's description, cut at a word when it is long."""
    first = re.split(r"(?<=[.!?]) (?=[A-Z])", " ".join(description.split()), maxsplit=1)[0]
    return textwrap.shorten(first, MAX_SUMMARY, placeholder=" \u2026")


def _definitions(registry: OperationRegistry) -> dict[str, tuple[str, str]]:
    """ID -> (category directory, first sentence of the description) of every loadable definition."""
    out: dict[str, tuple[str, str]] = {}
    try:
        paths = catalogue.discover()
    except LinuxForgeError:
        return out
    for item_id, path in paths.items():
        try:
            text = catalogue.load(item_id, registry).experiment.description
        except LinuxForgeError:
            text = ""
        out[item_id] = (path.parent.name, _summary(text))
    return out


def _tally(items: list[dict[str, Any]], key: str, value: str) -> dict[str, int]:
    group = [i for i in items if i[key] == value]
    return {"planned": len(group), "implemented": sum(1 for i in group if i["implemented"]),
            "verified": sum(1 for i in group if i["group"] == "verified")}  # fmt: skip


def _card(label: str, icon: str, t: dict[str, int]) -> dict[str, Any]:
    rest = t["implemented"] - t["verified_here"] - t["stale_here"]
    parts = [("b-ok", t["verified_here"]), ("b-stale", t["stale_here"]), ("b-impl", rest)]
    return {"label": label, "icon": icon, "implemented": t["implemented"], "planned": t["planned"],
            "percent": f"{100 * t['implemented'] / t['planned']:.0f}%" if t["planned"] else "",
            "meter": rep._meter(parts, t["planned"]),
            "note": f"{t['verified_here']} verified here, {t['stale_here']} stale"}  # fmt: skip


def render_overview(registry: OperationRegistry, evidence_root: Path, tool_version: str, out_file: Path) -> bytes:
    out_dir = out_file.resolve().parent
    scan = previously_verified(evidence_root)
    data = coverage(registry, evidence_root, tool_version, scan=scan)
    runs, records, contents = _scan_runs(evidence_root, out_dir)
    latest = {r["id"]: r for r in records}  # oldest first, so the last one wins
    definitions = _definitions(registry)

    items, lab, recoveries, attention = [], [], [], []
    capabilities: collections.Counter[str] = collections.Counter()
    for i in data["items"]:
        state = ("verified" if i["verified_here"] else "stale" if i["stale"] else i["state"]
                 if i["state"] in ("implemented", "planned", "invalid") else "implemented")  # fmt: skip
        vr = i["verified_run"]
        run_id = vr if isinstance(vr, str) and RUN_ID_RE.match(vr) else None  # only run-ID names become links
        href = _href(evidence_root / run_id / "report.html", out_dir) if run_id else ""
        label, badge, icon, group = _STATES[state]
        category, summary = definitions.get(i["id"], ("faults" if i["kind"] == "fault" else _NO_CATEGORY, ""))
        capabilities.update(i.get("requires", []))
        items.append({
            "id": i["id"], "title": i["title"], "kind": i["kind"], "env_class": i["env_class"],
            "backend": i.get("backend") or "", "group": group, "implemented": i["state"] == "implemented",
            "category": category, "category_label": _CATEGORY.get(category, category.capitalize()),
            "summary": summary, "state_label": label, "badge": badge, "icon": icon,
            "stale": "; ".join(i["stale"]), "verified_run": run_id or "", "href": href,
            "text": f"{i['id']} {i['title']} {summary}".lower(),
        })  # fmt: skip
        last = latest.get(i["id"])
        if last and last["status"] != "PASS":
            attention.append({k: last[k] for k in ("id", "status", "reason", "href")})
        files = contents.get(run_id or "", {})
        if i["kind"] == "fault" and files:
            recovery = rep._json(files.get("recovery.json"))
            cleanup = rep._json(files.get("cleanup.json"))
            if isinstance(recovery, dict) and recovery.get("applicable") is True:
                view = rep._recovery(recovery, cleanup if isinstance(cleanup, dict) else {})
                recoveries.append({"id": i["id"], "title": i["title"], "href": href, "stale": "; ".join(i["stale"]),
                                   "run_id": run_id, **view})  # fmt: skip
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
    recoveries.sort(key=lambda r: str(r["run_id"]), reverse=True)  # run IDs start with the time: newest first
    benchmarks, bench_problems = _benchmarks(evidence_root, out_dir)
    used = sorted({i["category"] for i in items}, key=lambda c: (c == _NO_CATEGORY, _CATEGORY.get(c, c)))
    labels = [(c, _CATEGORY.get(c, c.capitalize())) for c in used]
    common = rep._common(tool_version, "Verification overview", _NAV)
    common["csp"] = CSP
    html = rep._ENV.get_template("overview").render(
        **common, title="LinuxForge verification overview", root=_display_root(evidence_root),
        generated=datetime.now(UTC).strftime("%Y-%m-%d %H:%M"), t=data["totals"], runs=runs, items=items,
        cards=[_card("Implemented experiments", "flask", data["totals"]["experiment"]),
               _card("Implemented fault scenarios", "bolt", data["totals"]["fault"])],
        attention=attention, problems=[*data["scan_problems"], *bench_problems], recoveries=recoveries,
        recent=records[::-1][:MAX_RECENT], benchmarks=benchmarks, bars=_downtime_bars(benchmarks),
        qualified=len({b["bench_id"] for b in benchmarks if b["qualifying"]}), categories=labels,
        by_category=[{"label": label, **_tally(items, "category", c)} for c, label in labels if c != _NO_CATEGORY],
        by_class=[{"id": c, "label": label, **_tally(items, "env_class", c)} for c, label in _CLASSES.items()],
        capabilities=sorted(capabilities.items(), key=lambda kv: (-kv[1], kv[0])), lab=lab, note=data["note"],
    )  # fmt: skip
    return html.replace("</body>", f"<script>{SCRIPT}</script>\n</body>", 1).encode("utf-8")
