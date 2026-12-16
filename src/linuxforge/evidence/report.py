"""Static, offline HTML reports (EVD-011, EVD-015; ADR-01 Jinja2 autoescape; MDP p.10 ``report.html``).

Everything shown comes from evidence records, which hold untrusted text (experiment YAML, command
output, observed values). The renderer therefore:

* uses Jinja2 with ``autoescape=True`` for every value, and never marks data as safe;
* emits no script, no external resource and no link built from data; a Content-Security-Policy
  meta tag (``default-src 'none'``) blocks anything that would slip through;
* puts only numbers it computed itself into ``style`` attributes and SVG geometry (never record text);
* truncates large logs for display (the full, checksummed files stay in the bundle).

The report is a *view*; integrity comes from ``SHA256SUMS`` and ``linuxforge verify-evidence``.
Design: ``docs/design-system.md`` (tokens in ``linuxforge.evidence.theme``). Historical bundles keep
the report they were written with (it is checksummed); ``linuxforge report BUNDLE -o FILE`` renders this view.
"""

from __future__ import annotations

import csv
import hashlib
import io
import itertools
import json
import math
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

import jinja2
from markupsafe import Markup

from linuxforge.core.errors import LinuxForgeError
from linuxforge.core.yamlsafe import load_strict
from linuxforge.evidence import layout
from linuxforge.evidence.theme import STYLESHEET
from linuxforge.evidence.verify import strict_json

MAX_LOG_DISPLAY = 64 * 1024
MAX_TRIALS_DRAWN = 500
CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; base-uri 'none'; form-action 'none'"
STATUSES = ("PASS", "FAIL", "ERROR", "TIMEOUT", "BLOCKED", "SKIP")
ICON = {
    "PASS": "\u2713",
    "FAIL": "\u2715",
    "ERROR": "!",
    "TIMEOUT": "!",
    "BLOCKED": "\u2013",
    "SKIP": "\u2013",
    "NONE": "\u2013",
}  # check, cross, en dash: shape and word, never colour alone

_ENV = jinja2.Environment(autoescape=True, undefined=jinja2.StrictUndefined, trim_blocks=True, lstrip_blocks=True)

_RUN = """{% extends "base" %}{% import "macros" as m with context %}
{% block body %}
<div class="top">
<div><p class="rid">{{ r.experiment }}</p><h1>{{ r.name }}</h1>
{% if description %}<p class="sub">{{ description }}</p>{% endif %}</div>
<div class="tags">{{ m.badge(status, True) }}</div>
</div>

<dl class="cards" id="overview">
<div><dt>{{ m.ic("record") }}Result</dt>
<dd class="v txt t-{{ status }}">{{ m.mark(status) }} {{ status }}</dd><dd class="n">{{ r.reason }}</dd></div>
<div><dt>{{ m.ic("list") }}Assertions</dt><dd class="v">{{ a_passed }} of {{ assertions | length }}</dd>
{% if assertions %}{{ m.meter(a_meter) }}{% endif %}
<dd class="n">passed{% if a_optional %}; {{ a_optional }} optional{% endif %}</dd></div>
<div><dt>{{ m.ic("refresh") }}Recovery</dt>
{% if rec %}
<dd class="v txt t-{{ 'PASS' if rec.complete else 'FAIL' }}">{{ m.mark('PASS' if rec.complete else 'FAIL') }}
{{ 'Complete' if rec.complete else 'Not complete' }}</dd>
<dd class="n">Outage observed: {{ rec.outage }}</dd>
{% else %}<dd class="v txt t-NONE">Not applicable</dd><dd class="n">No fault was injected in this run.</dd>
{% endif %}</div>
<div><dt>{{ m.ic("shield") }}Evidence</dt>
{% if checked %}<dd class="v txt t-PASS">{{ m.mark('PASS') }} Checksums match</dd>
<dd class="n">Checked before this page was rendered; integrity, not authorship.</dd>
{% else %}<dd class="v txt t-NONE">Not checked here</dd>
<dd class="n">Run <code>linuxforge verify-evidence</code> on the bundle.</dd>{% endif %}</div>
</dl>

{% if problems %}
<section class="alert" aria-labelledby="what-failed">
<h2 id="what-failed">What did not pass</h2>
<ul>{% for p in problems %}<li>{{ p }}</li>{% endfor %}</ul>
</section>
{% endif %}

<section class="panel">
{{ m.head("record", "Run details") }}
<dl class="facts">
<div><dt>Run ID</dt><dd><code>{{ r.run_id }}</code></dd></div>
<div><dt>Started (UTC)</dt><dd>{{ started }}</dd></div>
<div><dt>Duration</dt><dd>{{ duration }}</dd></div>
<div><dt>Backend</dt><dd>{{ r.backend or "not recorded" }}</dd></div>
<div><dt>Cleanup</dt><dd class="t-{{ 'PASS' if cleanup.verified is true else 'FAIL' }}">\
{{ m.mark('PASS' if cleanup.verified is true else 'FAIL') }} \
{{ 'verified' if cleanup.verified is true else 'not verified' }}</dd></div>
<div><dt>Recorded by</dt><dd>{{ recorded_by }}</dd></div>
<div><dt>Source revision</dt><dd>{% if source.commit %}<code>{{ source.commit }}</code>\
<span class="small">{{ source.note }}</span>{% else %}not recorded{% endif %}</dd></div>
{% if r.interrupted %}<div><dt>Interrupted</dt><dd class="t-ERROR">{{ m.mark('ERROR') }} yes</dd></div>{% endif %}
</dl>
{% if historical %}<p class="note">This is a historical record: LinuxForge {{ source.tool }} recorded it, and this page
is a newer view of it, rendered by LinuxForge {{ tool_version }}. The recorded bundle is unchanged.</p>{% endif %}
</section>

{% if rec %}
<section class="panel" id="recovery">
{{ m.head("refresh", "Recovery", rec.headline) }}
{% if rec.segments %}
{{ m.flow(rec, "Fault and recovery steps, with the time since the fault injection began") }}
<h3>Measured phases, to scale</h3>
{{ m.rail(rec.segments, "Recovery phases in recorded order", rec.total) }}
{% if rec.min_width_note %}<p class="muted small">Phases shorter than about 1% of the total are drawn at a minimum
width; the durations in the list are exact.</p>{% endif %}
{% else %}<p class="empty">No phase timeline was recorded for this recovery.</p>{% endif %}
<h3>Outcome</h3>
<dl class="facts">
<div><dt>Detected</dt><dd>{{ rec.detected }}</dd></div>
<div><dt>Recovered</dt><dd>{{ rec.recovered }}</dd></div>
<div><dt>Attempts</dt><dd>{{ rec.attempts }}</dd></div>
<div><dt>Outage observed</dt><dd>{{ rec.outage }}<span class="small">detection + restoration</span></dd></div>
{% if rec.probe %}<div><dt>Health probe</dt><dd><code>{{ rec.probe }}</code></dd></div>{% endif %}
</dl>
{% if recovery.reason %}<p class="muted">Recorded reason: {{ recovery.reason }}</p>{% endif %}
{% if rec.detect_note %}<p class="muted small">In a fault run the detection probe is expected to fail: its error
is the fault being observed.</p>{% endif %}
</section>
{% endif %}

<section class="panel" id="timeline">
{{ m.head("clock", "Run timeline", "The execution lifecycle, in the order it was recorded. A transition with no \
measured duration is not listed.") }}
{% if lifecycle %}{{ m.rail(lifecycle, "Run phases in recorded order", lifecycle_total, True) }}
{% else %}<p class="empty">No lifecycle phases were recorded.</p>{% endif %}
</section>

<section class="panel" id="assertions">
{{ m.head("check", "Assertions", "Every declared check, failures first.") }}
{% if assertions %}
{% call m.table_region("Assertions") %}
<table class="wide">
<caption class="sr">Assertions, failures first</caption>
<thead><tr><th scope="col">Outcome</th><th scope="col">Assertion</th><th scope="col">Reference</th>
<th scope="col">Check</th><th scope="col">Expected</th><th scope="col">Observed</th><th scope="col">Reason</th></tr>
</thead>
<tbody>
{% for a in assertions %}
<tr{% if a.bad %} class="bad"{% endif %}><td class="t-{{ a.st }}">{{ m.mark(a.st) }}
{{ a.outcome or "not recorded" }}{% if not a.mandatory %} <span class="muted">(optional)</span>{% endif %}</td>
<th scope="row" class="wrap">{{ a.id }}</th><td><code>{{ a.ref }}</code></td><td>{{ a.check }}</td>
<td><code>{{ a.expected_text }}</code></td><td><code>{{ a.observed_text }}</code></td><td>{{ a.reason }}</td></tr>
{% endfor %}
</tbody>
</table>
{% endcall %}
{% else %}<p class="empty">No assertions were evaluated, so nothing was checked.</p>{% endif %}
</section>

<section class="panel" id="steps">
{{ m.head("list", "Steps", "The registered operations that ran, in order.") }}
{% if steps %}
{% call m.table_region("Steps") %}
<table class="mid">
<caption class="sr">Operations executed, in order</caption>
<thead><tr><th scope="col">Step</th><th scope="col">Operation</th><th scope="col">Outcome</th>
<th scope="col" class="num">Duration (ms)</th><th scope="col" class="num">Subprocesses</th><th scope="col">Error</th>
</tr></thead>
<tbody>
{% for s in steps %}
<tr><th scope="row" class="wrap">{{ s.id }}</th><td><code>{{ s.op }}</code></td><td>{{ s.outcome }}</td>
<td class="num">{{ s.duration_ms }}</td><td class="num">{{ s.subprocesses }}</td>
<td class="wrap">{{ s.error or "" }}</td>
</tr>
{% endfor %}
</tbody>
</table>
{% endcall %}
{% else %}<p class="empty">No operations were executed.</p>{% endif %}
</section>

<section class="panel" id="cleanup">
{{ m.head("layers", "Cleanup") }}
<p class="t-{{ 'PASS' if cleanup.verified is true else 'FAIL' }}">\
{{ m.mark('PASS' if cleanup.verified is true else 'FAIL') }}
{{ 'Cleanup verified: nothing this run created is left behind.' if cleanup.verified is true
   else 'Cleanup not verified.' }}</p>
{% if cleanup.problems %}<ul>{% for p in cleanup.problems %}<li>{{ p }}</li>{% endfor %}</ul>{% endif %}
</section>

<section class="panel" id="evidence">
{{ m.head("shield", "Evidence", "The records this page was rendered from.") }}
{{ m.files_table(evidence_files, checked) }}
{% if r.status_semantics %}<p class="muted small">{{ r.status_semantics }}</p>{% endif %}
<h3>Records</h3>
<details><summary>Metrics <span class="muted">({{ metrics | length }})</span></summary><div class="body">
{% call m.table_region("Metrics") %}
<table><thead><tr><th scope="col">Metric</th><th scope="col" class="num">Value</th><th scope="col">Unit</th></tr>
</thead><tbody>
{% for x in metrics %}<tr><th scope="row" class="wrap">{{ x[0] }}</th><td class="num">{{ x[1] }}</td>\
<td>{{ x[2] }}</td></tr>{% endfor %}
</tbody></table>
{% endcall %}</div></details>
<details><summary>Environment <span class="muted">({{ environment | length }})</span></summary><div class="body">
{{ m.kv_table("Environment", environment) }}</div></details>
<details><summary>Traceability</summary><div class="body">
<dl class="facts">
<div><dt>Requirements</dt><dd>{{ r.requirements | join(", ") or "none" }}</dd></div>
<div><dt>Syllabus</dt><dd>{{ r.syllabus | join(", ") or "none" }}</dd></div>
{% if source.definition %}<div><dt>Definition SHA-256</dt><dd><code>{{ source.definition }}</code></dd></div>{% endif %}
</dl></div></details>
{% for name, text in logs %}
<details><summary>{{ name }} <span class="muted">({{ text.size }})</span></summary><div class="body">
<pre tabindex="0"><code>{{ text.body }}</code></pre></div></details>
{% endfor %}
</section>
{% endblock %}
"""

_CAMPAIGN = """{% extends "base" %}{% import "macros" as m with context %}
{% block body %}
<div class="top">
<div><p class="rid">{{ c.bench_id }}</p><h1>{{ c.title }}</h1>
{% if c.measures %}<p class="sub">Measures: {{ c.measures }}</p>{% endif %}</div>
<div class="tags">{{ m.badge(status, True) }}</div>
</div>

<dl class="cards" id="overview">
{% if head %}
<div><dt>{{ m.ic("bars") }}{{ head.label }}, median</dt><dd class="v">{{ head.median }}</dd>
<dd class="n">over {{ head.n }} measured PASS trials</dd></div>
<div><dt>{{ m.ic("clock") }}{{ head.label }}, P95</dt><dd class="v">{{ head.p95 }}</dd>
<dd class="n">range {{ head.range }}</dd></div>
{% endif %}
<div><dt>{{ m.ic("list") }}Trials</dt><dd class="v">{{ c.measured_trials_run }}</dd>
<dd class="n">measured; {{ c.warmups }} warm-ups excluded; {{ c.failed_trials }} not PASS</dd></div>
<div><dt>{{ m.ic("shield") }}Evidence</dt>
{% if checked %}<dd class="v txt t-PASS">{{ m.mark('PASS') }} Checksums match</dd>
<dd class="n">Checked before this page was rendered; integrity, not authorship.</dd>
{% else %}<dd class="v txt t-NONE">Not checked here</dd>
<dd class="n">Run <code>linuxforge verify-evidence</code> on the campaign.</dd>{% endif %}</div>
</dl>

<section class="panel">
{{ m.head("record", "Campaign details", c.qualifying_text) }}
<dl class="facts">
<div><dt>Campaign ID</dt><dd><code>{{ c.campaign_id }}</code></dd></div>
<div><dt>Target</dt><dd>{{ c.target or "not recorded" }}</dd></div>
<div><dt>Started (UTC)</dt><dd>{{ c.started_at or "not recorded" }}</dd></div>
<div><dt>Finished (UTC)</dt><dd>{{ c.finished_at or "not recorded" }}</dd></div>
<div><dt>Recorded by</dt><dd>{{ recorded_by }}</dd></div>
<div><dt>Source revision</dt><dd>{% if source.commit %}<code>{{ source.commit }}</code>\
<span class="small">{{ source.note }}</span>{% else %}not recorded{% endif %}</dd></div>
</dl>
{% if historical %}<p class="note">These are historical measurements: LinuxForge {{ source.tool }} recorded them, and
this page is a newer view of them, rendered by LinuxForge {{ tool_version }}. They are not fresh timings.</p>{% endif %}
</section>

<section class="panel" id="trials">
{{ m.head("bars", "Trials", "Each recorded trial, in run order.") }}
{% if chart %}
<figure class="chart" aria-labelledby="chart-title">
<div class="scroll" role="region" aria-label="Trial chart" tabindex="0">
<svg viewBox="0 0 {{ chart.w }} {{ chart.h }}" role="img" aria-labelledby="chart-title chart-desc">
<title id="chart-title">{{ chart.title }}</title>
<desc id="chart-desc">{{ chart.desc }}</desc>
{% for t in chart.yticks %}
<line class="grid" x1="{{ chart.x0 }}" x2="{{ chart.x1 }}" y1="{{ t.y }}" y2="{{ t.y }}"></line>
<text class="ax" x="{{ chart.x0 - 8 }}" y="{{ t.ty }}" text-anchor="end">{{ t.label }}</text>
{% endfor %}
{% for t in chart.xticks %}
<text class="ax" x="{{ t.x }}" y="{{ chart.y1 + 20 }}" text-anchor="middle">{{ t.label }}</text>
{% endfor %}
<text class="ax" x="{{ chart.x0 }}" y="{{ chart.h - 4 }}">Measured trial, in run order</text>
<text class="ax" x="{{ chart.x0 - 8 }}" y="14" text-anchor="end">{{ chart.unit }}</text>
{% if chart.divider %}
<line class="grid" x1="{{ chart.divider.x }}" x2="{{ chart.divider.x }}" y1="{{ chart.y0 }}" y2="{{ chart.y1 }}"></line>
<text class="ax" x="{{ chart.divider.wx }}" y="{{ chart.y1 + 20 }}" text-anchor="middle">warm-up</text>
{% endif %}
{% for ref in chart.refs %}
<line class="{{ ref.cls }}" x1="{{ chart.x0 }}" x2="{{ chart.x1 }}" y1="{{ ref.y }}" y2="{{ ref.y }}"></line>
<text class="lbl" x="{{ chart.x1 + 8 }}" y="{{ ref.ty }}">{{ ref.label }}</text>
{% endfor %}
{% for p in chart.points %}
<circle class="{{ p.cls }}" cx="{{ p.x }}" cy="{{ p.y }}" r="4.5"><title>{{ p.tip }}</title></circle>
{% endfor %}
</svg></div>
<ul class="key">
<li><svg width="10" height="10" aria-hidden="true"><circle class="m" cx="5" cy="5" r="4.5"></circle></svg>measured
trial, PASS</li>
<li><svg width="10" height="10" aria-hidden="true"><circle class="w" cx="5" cy="5" r="3.75"></circle></svg>warm-up
(excluded from the summary)</li>
{% if chart.failed %}<li><svg width="10" height="10" aria-hidden="true"><circle class="f" cx="5" cy="5" r="4.5">
</circle></svg>trial not PASS</li>{% endif %}
<li>Solid line: median; dashed line: P95 (measured PASS trials)</li>
</ul>
<p class="muted small">{{ chart.axis_note }}</p>
</figure>
{% else %}<p class="empty">{{ chart_empty }}</p>{% endif %}
</section>

<section class="panel" id="statistics">
{{ m.head("grid", "Summary", "Statistics of the measured PASS trials.") }}
{% if summary %}
{% call m.table_region("Summary of measured trials") %}
<table class="mid">
<caption class="sr">Summary statistics of measured PASS trials</caption>
<thead><tr><th scope="col">Metric</th><th scope="col">Unit</th><th scope="col" class="num">n</th>
<th scope="col" class="num">Median</th><th scope="col" class="num">P95</th><th scope="col" class="num">Min</th>
<th scope="col" class="num">Max</th></tr></thead>
<tbody>
{% for s in summary %}
<tr><th scope="row">{{ s.metric }}</th><td>{{ s.unit }}</td><td class="num">{{ s.n }}</td>
<td class="num">{{ s.median }}</td><td class="num">{{ s.p95 }}</td><td class="num">{{ s.min }}</td>
<td class="num">{{ s.max }}</td></tr>
{% endfor %}
</tbody>
</table>
{% endcall %}
<p class="muted small">Values are rounded for display. The exact values are in <code>campaign.json</code>; every
trial, including warm-ups and failures, is in <code>trials.csv</code>.</p>
{% else %}<p class="empty">No summary was recorded: no measured trial passed.</p>{% endif %}
</section>

<section class="panel" id="method">
{{ m.head("book", "Method and limitations") }}
<details open><summary>Limitations</summary><div class="body"><ul>{% for line in c.limitations %}<li>{{ line }}</li>
{% endfor %}</ul></div></details>
<details><summary>Method</summary><div class="body"><ul>{% for line in c.method %}<li>{{ line }}</li>{% endfor %}
</ul></div></details>
<details><summary>Environment <span class="muted">({{ environment | length }})</span></summary><div class="body">
{{ m.kv_table("Environment", environment) }}</div></details>
</section>

{% if evidence_files %}
<section class="panel" id="evidence">
{{ m.head("shield", "Evidence", "The dataset this page was rendered from.") }}
{{ m.files_table(evidence_files, checked) }}
</section>
{% endif %}
{% endblock %}
{% block footer %}<p>Results describe the recorded host only.</p>{% endblock %}
"""

_TEMPLATES: dict[str, str] = {"base": layout.BASE, "macros": layout.MACROS, "run": _RUN, "campaign": _CAMPAIGN}
_ENV.loader = jinja2.DictLoader(_TEMPLATES)


def register_template(name: str, source: str) -> None:
    """Another page (the overview) shares this environment, base page and macros."""
    _TEMPLATES[name] = source


# ------------------------------------------------------------------------------------------- helpers
def _text(data: bytes | None, limit: int = MAX_LOG_DISPLAY) -> str:
    if not data:
        return ""
    text = data[:limit].decode("utf-8", errors="replace")
    if len(data) > limit:
        text += f"\n[... display truncated at {limit} bytes; the full file is in the bundle ...]"
    return text


def _json(data: bytes | None) -> Any:
    if not data:
        return {}
    try:
        return strict_json(data)
    except (ValueError, UnicodeDecodeError):  # corrupt, duplicate keys or nested too deeply: shown as absent
        return {}


def _compact(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _flatten(d: Mapping[str, Any], prefix: str = "") -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for k in sorted(d, key=str):
        v = d[k]
        if isinstance(v, Mapping) and v:
            rows += _flatten(v, f"{prefix}{k}.")
        elif isinstance(v, list) and v and all(isinstance(x, Mapping) for x in v):
            rows.append((f"{prefix}{k}", "\n".join(_compact(x) for x in v)))  # one record per line
        else:
            rows.append((f"{prefix}{k}", _compact(v)))
    return rows


def _csv_rows(data: bytes | None) -> list[list[str]]:
    if not data:
        return []
    rows = list(csv.reader(io.StringIO(data.decode("utf-8", errors="replace"))))
    rows = rows[1:] if rows and rows[0][:1] == ["metric"] else rows
    return [[*r, "", "", ""][:3] for r in rows]  # malformed rows still render as three cells


MAX_DRAWN = 1e15  # no real duration or measurement comes near this; larger values are shown as text, never drawn


def _number(v: Any) -> float | None:
    """A finite real number of plausible size from a record, or None (bools, strings, NaN, inf and absurdly large
    values are never numbers here: they are displayed as recorded but not computed with or drawn)."""
    if isinstance(v, bool) or not isinstance(v, int | float):
        return None
    try:
        f = float(v)
    except OverflowError:
        return None
    return f if math.isfinite(f) and abs(f) < MAX_DRAWN else None


def fmt_value(v: Any) -> str:
    """Display rounding: the more digits a value has before the point, the fewer after it."""
    f = _number(v)
    if f is None:
        return "" if v is None else str(v)
    a = abs(f)
    return f"{f:,.1f}" if a >= 100 else f"{f:,.2f}" if a >= 10 else f"{f:,.3f}"


def fmt_seconds(s: float) -> str:
    if s >= 1:
        return f"{s:,.2f} s"
    return f"{s * 1000:,.1f} ms" if s >= 0.001 else f"{s * 1000:.2f} ms"


def _status(value: Any) -> str:
    return value if value in STATUSES else "ERROR"


def _ts(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _segments(raw: list[tuple[str, float | None, str, str]]) -> tuple[list[dict[str, Any]], str, bool]:
    """(name, seconds or None, kind, note) -> rail segments; widths come only from these numbers."""
    total = sum(s for _, s, _, _ in raw if s is not None and s > 0)
    segs: list[dict[str, Any]] = []
    min_note = False
    for name, secs, kind, note in raw:
        drawn = secs is not None and secs > 0 and total > 0
        share = (secs / total) if drawn and secs is not None else 0.0
        if drawn and share < 0.01:
            min_note = True
        segs.append({
            "name": name, "kind": kind, "note": note, "drawn": drawn,
            "grow": f"{share * 1000:.3f}",  # a number formatted here; never record text
            "duration": fmt_seconds(secs) if secs is not None else "not recorded",
        })  # fmt: skip
    return segs, fmt_seconds(total) if total else "0 s", min_note


_LIFECYCLE_NAMES = {"CREATED": "Validate", "VALIDATED": "Plan", "PREFLIGHT": "Preflight checks",
                    "EXECUTING": "Execute", "RECOVERY": "Fault and recovery", "ASSERTING": "Assert",
                    "CLEANUP": "Clean up"}  # fmt: skip


def _map(v: Any) -> dict[str, Any]:
    return v if isinstance(v, dict) else {}


def _list(v: Any) -> list[Any]:
    return v if isinstance(v, list) else []


def _lifecycle(phases: Any) -> tuple[list[dict[str, Any]], str]:
    pts: list[tuple[str, datetime]] = []
    for p in _list(phases):
        t = _ts(p.get("at")) if isinstance(p, dict) else None
        if t is not None:
            pts.append((str(p.get("phase")), t))
    raw: list[tuple[str, float | None, str, str]] = []
    for (name, t0), (_, t1) in itertools.pairwise(pts):
        if (t0.tzinfo is None) != (t1.tzinfo is None):
            continue  # one time has a zone and the other does not: no duration can be computed
        secs = (t1 - t0).total_seconds()
        if secs <= 0:
            continue  # an instantaneous transition has no duration to draw or list
        raw.append((_LIFECYCLE_NAMES.get(name, name.lower()), secs, "neutral" if name == "CLEANUP" else "ok",
                    f"from {t0.strftime('%H:%M:%S.%f')[:-3]} UTC"))  # fmt: skip
    if not raw:
        return [], ""
    segs, total, _ = _segments(raw)
    return segs, total


_REC_PHASES = {"baseline": ("Healthy baseline", "ok", ("healthy",)),
               "inject_confirm": ("Fault injected and confirmed", "outage", ("confirmed",)),
               "detect": ("Fault detected", "outage", ("detected",)),
               "verify": ("Function verified", "ok", ("ok",))}  # fmt: skip


def _recovery(recovery: Mapping[str, Any], cleanup: Mapping[str, Any]) -> dict[str, Any]:
    raw: list[tuple[str, float | None, str, str]] = []
    names: set[str] = set()
    for p in _list(recovery.get("phases")):
        if not isinstance(p, dict):
            continue
        key, outcome, secs = str(p.get("phase", "")), str(p.get("outcome", "")), _number(p.get("duration_s"))
        names.add(key)
        if key in _REC_PHASES:
            name, kind, good = _REC_PHASES[key]
        elif key.startswith("recover_attempt_"):
            name, kind, good = f"Restoration, attempt {key.rsplit('_', 1)[-1]}", "outage", ("restored",)
        else:
            name, kind, good = key, "neutral", (outcome,)
        start = _number(p.get("start_offset_s"))
        note = outcome + (f", at +{fmt_seconds(start)}" if start is not None and start > 0 else "")
        raw.append((name, secs, kind if outcome in good else "bad", note))
    timings = _map(recovery.get("timings_seconds"))
    complete = recovery.get("recovered") is True and "verify" in names and all(seg[2] != "bad" for seg in raw)
    if raw and "verify" not in names:
        raw.append(("Function verified", None, "bad", "not reached: service not restored"))
    if raw:
        cl = _number(timings.get("cleanup"))
        ok = cleanup.get("verified") is True
        raw.append(("Cleanup", cl, "cleanup" if ok else "bad", "verified" if ok else "NOT verified"))
    segs, total, min_note = _segments(raw)
    det, rest = _number(timings.get("detection")), _number(timings.get("restoration"))
    attempts = recovery.get("attempts_used")
    limits, probe = _map(recovery.get("limits")), _map(recovery.get("probe"))
    if complete and cleanup.get("verified") is True:
        headline = "The fault was detected, the service was restored and its function verified; cleanup verified."
    elif complete:
        headline = "The service was restored and verified, but cleanup was not verified, so the run cannot pass."
    else:
        headline = "Recovery is not complete: the service was not restored and verified."
    used = (f"{attempts} of {limits['max_attempts']}" if isinstance(limits.get("max_attempts"), int)
            and not isinstance(attempts, bool) and isinstance(attempts, int) else _compact(attempts))  # fmt: skip
    cleaned = cleanup.get("verified") is True
    flow, span = _flow(recovery.get("phases"), complete=complete, cleaned=cleaned, attempts=used,
                       cleanup_s=_number(timings.get("cleanup")))  # fmt: skip
    return {
        "segments": segs, "total": total, "min_width_note": min_note, "headline": headline,
        "flow": flow, "span": span, "complete": complete,
        "detected": _yesno(recovery.get("detected")), "recovered": _yesno(recovery.get("recovered")),
        "attempts": used,
        "outage": fmt_seconds(det + rest) if det is not None and rest is not None else "not recorded",
        "probe": _compact(probe.get("op")) if probe.get("op") else "",
    }  # fmt: skip


def _flow(
    phases: Any, *, complete: bool, cleaned: bool, attempts: str, cleanup_s: float | None
) -> tuple[list[dict[str, Any]], str]:
    """The five steps a reader looks for, from the recorded phases: (steps, the line under them).

    Times count from the recorded start of the fault injection. A step is drawn as reached only when its own phase
    recorded the good outcome; the cleanup has a recorded duration but no offset, so only its duration is shown."""
    by_key: dict[str, Mapping[str, Any]] = {}
    for p in _list(phases):
        if isinstance(p, dict):
            key = str(p.get("phase", ""))
            by_key["recover" if key.startswith("recover_attempt_") else key] = p  # the last attempt decides
    t0 = _number(_map(by_key.get("inject_confirm")).get("start_offset_s"))

    def end(key: str) -> float | None:
        p = _map(by_key.get(key))
        start, dur = _number(p.get("start_offset_s")), _number(p.get("duration_s"))
        return start + dur - t0 if t0 is not None and start is not None and dur is not None else None

    steps: list[dict[str, Any]] = []
    for key, good, kind, icon, name, bad_name in (
        ("inject_confirm", "confirmed", "inject", "bolt", "Fault injected", "Fault not confirmed"),
        ("detect", "detected", "detect", "search", "Detected", "Not detected"),
        ("recover", "restored", "restore", "refresh", "Restored", "Not restored"),
        ("verify", "ok", "verify", "check", "Verified", "Not verified"),
    ):
        p = _map(by_key.get(key))
        ok = p.get("outcome") == good and (key != "verify" or complete)
        at, took = end(key), _number(p.get("duration_s"))
        if key == "inject_confirm":
            when, note = ("t = 0" if t0 is not None else "time not recorded"), "confirmed after "
        else:
            when, note = (f"t = {fmt_seconds(at)}" if at is not None and at >= 0 else "time not recorded"), "took "
        note = f"{note}{fmt_seconds(took)}" if took is not None and took >= 0 else "duration not recorded"
        if key == "recover" and attempts:
            note += f", attempt {attempts}"
        if not p:
            when, note = "not reached", ""
        steps.append({"kind": kind if ok else "bad", "icon": icon if ok else "cross", "name": name if ok else bad_name,
                      "at": when, "note": note})  # fmt: skip
    steps.append({"kind": "clean" if cleaned else "bad", "icon": "layers" if cleaned else "cross",
                  "name": "Cleanup" if cleaned else "Cleanup not verified",
                  "at": f"took {fmt_seconds(cleanup_s)}" if cleanup_s is not None and cleanup_s >= 0 else
                  "duration not recorded", "note": "verified" if cleaned else "NOT verified"})  # fmt: skip
    total = end("verify")
    if not complete:
        line = "No complete recovery was recorded"
    elif total is None or total < 0:
        line = "Recovery time not recorded"
    else:
        line = f"Fault injection to verified function: {fmt_seconds(total)}"
    return steps, line


def _yesno(v: Any) -> str:
    return "yes" if v is True else "no" if v is False else "not recorded"


def _source(r: Mapping[str, Any]) -> dict[str, str]:
    prov = _map(r.get("provenance"))
    commit, d = prov.get("git_commit"), prov.get("definition_sha256")
    commit = commit if isinstance(commit, str) else ""
    d = d if isinstance(d, str) else ""
    dirty = prov.get("git_dirty")
    note = "with uncommitted changes" if dirty is True else "clean working tree" if dirty is False else ""
    tool = prov.get("tool_version")
    return {"commit": commit[:12], "note": note, "definition": d, "tool": tool if isinstance(tool, str) else ""}


def _recorded_by(source: Mapping[str, str], tool_version: str) -> dict[str, Any]:
    """Which tool version wrote the record, and whether this page is a newer view of an older record."""
    tool = source["tool"]
    return {"recorded_by": f"linuxforge {tool}" if tool else "not recorded",
            "historical": bool(tool) and tool != tool_version}  # fmt: skip


def _meter(parts: Sequence[tuple[str, int]], total: int) -> list[dict[str, Any]]:
    """(css class, count) -> meter parts; what is left of the total is the empty track."""
    rest = max(0, total - sum(n for _, n in parts))
    return [{"cls": cls, "grow": f"{n}", "drawn": n > 0} for cls, n in (*parts, ("rest", rest))]


def _evidence_files(files: Mapping[str, bytes]) -> list[dict[str, str]]:
    """Name, size and SHA-256 of each record, computed from the bytes this page was rendered from."""
    return [{"name": n, "size": _size(files[n]), "sha256": hashlib.sha256(files[n]).hexdigest()} for n in sorted(files)]


def _description(definition: bytes | None) -> str:
    """The description in the bundle's own experiment.yaml (strict, size-bounded parser), or nothing."""
    try:
        d = load_strict(definition or b"", "experiment.yaml")
    except LinuxForgeError:
        return ""
    text = d.get("description") if isinstance(d, dict) else None
    return " ".join(text.split()) if isinstance(text, str) else ""


def _duration(r: Mapping[str, Any]) -> str:
    t0, t1 = _ts(r.get("started_at")), _ts(r.get("finished_at"))
    try:
        return fmt_seconds((t1 - t0).total_seconds()) if t0 and t1 and t1 >= t0 else "not recorded"
    except TypeError:  # one time has a zone and the other does not: they cannot be compared
        return "not recorded"


def _common(
    tool_version: str, kind: str, nav: Sequence[tuple[str, str, str]], *, checked: bool = False
) -> dict[str, Any]:
    # The stylesheet is a code constant (no evidence value can reach it), so it is the one thing marked safe:
    # escaping would turn its child selectors and quoted font names into entities.
    sheet = Markup(STYLESHEET)  # noqa: S704 - a code constant, never data
    return {"csp": CSP, "tool_version": tool_version, "stylesheet": sheet, "icon": ICON, "icons": layout.ICONS,
            "kind": kind, "nav": nav, "checked": checked}  # fmt: skip


def _size(data: bytes | None) -> str:
    n = len(data or b"")
    return f"{n:,} bytes" if n < 10_240 else f"{n / 1024:,.1f} KiB"


# ---------------------------------------------------------------------------------------- run report
_RUN_NAV = (("overview", "home", "Overview"), ("recovery", "refresh", "Recovery"), ("timeline", "clock", "Timeline"),
            ("assertions", "check", "Assertions"), ("steps", "list", "Steps"), ("cleanup", "layers", "Cleanup"),
            ("evidence", "shield", "Evidence"))  # fmt: skip


def render_run_report(files: Mapping[str, bytes], tool_version: str, *, checked: bool = False) -> bytes:
    """report.html for one run bundle, from its own records (no other input).

    ``checked`` states that the caller verified the bundle's checksums first. A page written into a new bundle
    cannot claim that: the checksum list is written after it, and covers it."""
    r = _json(files.get("result.json"))
    defaults: dict[str, Any] = {"experiment": "?", "name": "", "status": "ERROR", "reason": "", "run_id": "",
                "backend": "", "started_at": "", "finished_at": "", "cleanup_verified": None, "interrupted": False,
                "requirements": [], "syllabus": [], "status_semantics": "", "steps": [], "phases": []}  # fmt: skip
    r = {**defaults, **(r if isinstance(r, dict) else {})}
    status = _status(r["status"])
    for k in ("requirements", "syllabus"):
        r[k] = [_compact(x) for x in r[k]] if isinstance(r[k], list) else [_compact(r[k])]
    assertions = []
    raw_assertions = _json(files.get("assertions.json"))
    for a in raw_assertions.get("assertions", []) if isinstance(raw_assertions, dict) else []:
        if isinstance(a, dict):
            expected = a.get("expected", a.get("expected_ref", ""))
            outcome = _compact(a.get("outcome", ""))
            mandatory = a.get("mandatory", True) is not False
            st = "PASS" if outcome == "pass" else "FAIL" if outcome == "fail" else "ERROR" if outcome else "NONE"
            assertions.append({
                "id": _compact(a.get("id", "")), "ref": _compact(a.get("ref", "")),
                "check": _compact(a.get("check", "")),
                "expected_text": _compact(expected), "observed_text": _compact(a.get("observed", "")),
                "outcome": outcome, "mandatory": mandatory, "reason": _compact(a.get("reason", "")),
                "st": st, "bad": st != "PASS" and mandatory,
            })  # fmt: skip
    assertions.sort(key=lambda a: (not a["bad"], a["st"] == "PASS"))  # failures first; stable otherwise
    steps = [
        {k: _compact(s.get(k, "")) if k != "error" else s.get("error") for k in
         ("id", "op", "outcome", "duration_ms", "subprocesses", "error")}
        for s in (r["steps"] if isinstance(r["steps"], list) else []) if isinstance(s, dict)
    ]  # fmt: skip
    for s in steps:
        s["error"] = _compact(s["error"]) if s["error"] not in (None, "") else ""
    recovery = _json(files.get("recovery.json"))
    recovery = {"applicable": False, "detected": None, "recovered": None, "attempts_used": 0, "reason": "",
                **(recovery if isinstance(recovery, dict) else {})}  # fmt: skip
    cleanup = _json(files.get("cleanup.json"))
    cleanup = {"verified": None, "problems": [], **(cleanup if isinstance(cleanup, dict) else {})}
    if not isinstance(cleanup["problems"], list):
        cleanup["problems"] = [_compact(cleanup["problems"])]
    cleanup["problems"] = [_compact(p) for p in cleanup["problems"]]
    rec = _recovery(recovery, cleanup) if recovery.get("applicable") is True else {}
    if rec:
        rec["detect_note"] = any(str(s["id"]).startswith("recovery.detect") and s["error"] for s in steps)
    env = _json(files.get("environment.json"))
    lifecycle, lifecycle_total = _lifecycle(r["phases"])
    t0 = _ts(r["started_at"])
    source = _source(r)

    problems: list[str] = []
    if status != "PASS":
        problems += [f"Assertion {a['id']}: expected {a['expected_text']}, observed {a['observed_text']}"
                     + (f" ({a['reason']})" if a["reason"] else "") for a in assertions if a["bad"]]  # fmt: skip
        problems += [f"Step {s['id']} ({s['op']}): {s['error']}" for s in steps if s["error"]
                     and not str(s["id"]).startswith("recovery.detect")]  # fmt: skip
        if cleanup["verified"] is not True:
            problems.append("Cleanup was not verified" + (": " + "; ".join(cleanup["problems"]) if
                                                          cleanup["problems"] else "."))  # fmt: skip
        if rec and recovery.get("recovered") is not True:
            problems.append("The service was not restored and verified.")
        if not problems and not _compact(r["reason"]):  # otherwise the reason beside the verdict says it all
            problems.append(f"The run ended with status {status} and recorded no reason.")
    logs = [(name, {"body": _text(files.get(name)), "size": _size(files.get(name))})
            for name in ("experiment.yaml", "stdout.log", "stderr.log")]  # fmt: skip
    a_passed = sum(1 for a in assertions if a["st"] == "PASS")
    a_failed = sum(1 for a in assertions if a["bad"])
    nav = [n for n in _RUN_NAV if n[0] != "recovery" or rec]
    html = _ENV.get_template("run").render(
        **_common(tool_version, "Run report", nav, checked=checked), **_recorded_by(source, tool_version),
        title=f"{r['experiment']} {status}: {r['name']} (LinuxForge run {r['run_id']})",
        r=r, status=status, assertions=assertions, steps=steps, recovery=recovery, rec=rec, cleanup=cleanup,
        a_passed=a_passed, a_meter=_meter([("b-ok", a_passed), ("b-bad", a_failed)], len(assertions)),
        a_optional=sum(1 for a in assertions if not a["mandatory"]),
        lifecycle=lifecycle, lifecycle_total=lifecycle_total, duration=_duration(r), source=source,
        description=_description(files.get("experiment.yaml")), evidence_files=_evidence_files(files),
        started=t0.strftime("%Y-%m-%d %H:%M:%S") if t0 else _compact(r["started_at"]) or "not recorded",
        problems=problems, metrics=_csv_rows(files.get("metrics.csv")),
        environment=_flatten(env) if isinstance(env, dict) else [], logs=logs,
    )  # fmt: skip
    return html.encode("utf-8")


# ----------------------------------------------------------------------------------- campaign report
_CAMPAIGN_NAV = (("overview", "home", "Overview"), ("trials", "bars", "Trials"), ("statistics", "grid", "Summary"),
                 ("method", "book", "Method"), ("evidence", "shield", "Evidence"))  # fmt: skip
HEADLINE_METRICS = ("downtime_ms", "overhead_ms", "total_ms")
_METRIC_LABEL = {"downtime_ms": "Downtime", "overhead_ms": "Overhead", "total_ms": "Total time"}


def _trials(trials_csv: bytes | None, metric: str) -> list[dict[str, Any]]:
    if not trials_csv:
        return []
    out: list[dict[str, Any]] = []
    reader = csv.DictReader(io.StringIO(trials_csv.decode("utf-8", errors="replace")))
    for row in reader:
        try:
            trial, value = int(row.get("trial") or ""), float(row.get(metric) or "")
        except ValueError:
            continue
        if _number(value) is not None and trial > 0:
            out.append({"trial": trial, "phase": row.get("phase") or "", "status": row.get("status") or "",
                        "value": value})  # fmt: skip
        if len(out) >= MAX_TRIALS_DRAWN:
            break
    return out


def _nice_step(span: float, ticks: int = 4) -> float:
    raw = span / ticks
    mag = 10.0 ** math.floor(math.log10(raw))
    return float(next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw))


def _chart(trials: list[dict[str, Any]], head: Mapping[str, Any], unit: str, label: str) -> dict[str, Any] | None:
    """Per-trial dot chart. x is the order trials ran in (warm-ups first; trials.csv numbers each phase from 1)."""
    if not trials:
        return None
    w, h, x0, x1, y0, y1 = 760, 300, 72, 640, 30, 246
    vals: list[float] = [float(t["value"]) for t in trials]
    refs_v = [float(v) for v in (head.get("median_v"), head.get("p95_v")) if v is not None]
    lo, hi = min(vals + refs_v), max(vals + refs_v)
    pad = (hi - lo) * 0.08 or max(abs(hi) * 0.05, 1e-3)
    lo, hi = lo - pad, hi + pad
    step = _nice_step(hi - lo)
    lo = math.floor(lo / step) * step
    hi = math.ceil(hi / step) * step
    n = len(trials)

    def sx(pos: int) -> float:
        return x0 + (pos - 0.5) * (x1 - x0) / n

    def sy(v: float) -> float:
        return y1 - (v - lo) * (y1 - y0) / (hi - lo)

    decimals = max(0, -math.floor(math.log10(step)))
    yticks, v = [], lo
    while v <= hi + step / 2:
        yticks.append({"y": f"{sy(v):.1f}", "ty": f"{sy(v) + 4:.1f}", "label": f"{v:,.{decimals}f}"})
        v += step
    warm = sum(1 for t in trials if t["phase"] == "warmup")
    measured_n = n - warm
    every = 1 if measured_n <= 12 else 5 if measured_n <= 60 else 10
    xticks, points, failed = [], [], 0
    for pos, t in enumerate(trials, start=1):
        is_warm = t["phase"] == "warmup"
        ok = t["status"] == "PASS"
        failed += not ok
        if not is_warm and (t["trial"] == 1 or t["trial"] % every == 0):
            xticks.append({"x": f"{sx(pos):.1f}", "label": str(t["trial"])})
        what = "warm-up" if is_warm else "measured trial"
        tip = f"{what} {t['trial']} ({t['status'] or 'no status'}): {fmt_value(t['value'])} {unit}"
        cls = "f" if not ok else "w" if is_warm else "m"
        points.append({"x": f"{sx(pos):.1f}", "y": f"{sy(t['value']):.1f}", "cls": cls, "tip": tip})
    divider = None
    if warm and measured_n:
        dx = x0 + warm * (x1 - x0) / n
        divider = {"x": f"{dx:.1f}", "wx": f"{(x0 + dx) / 2:.1f}"}
    refs: list[dict[str, Any]] = []
    for key, cls, name in (("median_v", "med", "median"), ("p95_v", "p95", "P95")):
        if head.get(key) is not None:
            refs.append({"y": f"{sy(head[key]):.1f}", "cls": cls, "label": f"{name} {fmt_value(head[key])}",
                         "raw_y": sy(head[key])})  # fmt: skip
    if len(refs) == 2 and abs(refs[0]["raw_y"] - refs[1]["raw_y"]) < 14:  # keep the two labels apart
        upper, lower = sorted(refs, key=lambda r: r["raw_y"])
        upper["ty"], lower["ty"] = f"{upper['raw_y'] - 3:.1f}", f"{upper['raw_y'] + 13:.1f}"
    for r in refs:
        r.setdefault("ty", f"{r['raw_y'] + 4:.1f}")
    desc = (
        f"{measured_n} measured and {warm} warm-up trials of {label.lower()} in {unit}, "
        f"from {fmt_value(min(vals))} to {fmt_value(max(vals))}"
        + (f"; median {head['median']}, P95 {head['p95']}" if head.get("median_v") is not None else "")
        + "."
    )
    note = (
        (
            f"The vertical axis starts at {lo:,g} {unit}, not zero: the chart compares trials with each other. "
            "Hover a point for its exact value."
        )
        if lo > 0
        else "Hover a point for its exact value."
    )
    return {"w": w, "h": h, "x0": x0, "x1": x1, "y0": y0, "y1": y1, "yticks": yticks, "xticks": xticks,
            "points": points, "refs": refs, "failed": failed, "unit": unit, "axis_note": note, "divider": divider,
            "title": f"{label} per trial ({unit})", "desc": desc}  # fmt: skip


def render_campaign_report(
    campaign: Mapping[str, Any],
    summary: Sequence[Mapping[str, Any]],
    tool_version: str,
    trials_csv: bytes | None = None,
    *,
    files: Mapping[str, bytes] | None = None,
    checked: bool = False,
) -> bytes:
    """report.html of one campaign. ``files`` lists the dataset when the caller has it (``linuxforge report``)."""
    c = {"bench_id": "?", "title": "", "status": "ERROR", "qualifying_text": "", "campaign_id": "", "target": "",
         "warmups": "0", "failed_trials": "0",
         "measured_trials_run": "not recorded", "started_at": "", "finished_at": "", "method": [], "limitations": [],
         "measures": "", **dict(campaign)}  # fmt: skip
    for k in ("method", "limitations"):
        c[k] = [_compact(x) for x in c[k]] if isinstance(c[k], list) else [_compact(c[k])]
    env = c.get("environment", {})
    rows = [s for s in summary if isinstance(s, Mapping)]
    table = [{"metric": _compact(s.get("metric", "")), "unit": _compact(s.get("unit", "")),
              "n": _compact(s.get("n", "")), **{k: fmt_value(s.get(k)) for k in ("median", "p95", "min", "max")}}
             for s in rows]  # fmt: skip
    by_metric = {_compact(s.get("metric", "")): s for s in rows}
    metric = next((m for m in HEADLINE_METRICS if m in by_metric), None)
    head: dict[str, Any] = {}
    chart, chart_empty = None, "No trials were recorded in trials.csv, so there is nothing to draw."
    if metric:
        s = by_metric[metric]
        unit = _compact(s.get("unit", ""))
        med, p95 = _number(s.get("median")), _number(s.get("p95"))
        head = {"label": _METRIC_LABEL[metric], "unit": unit, "n": _compact(s.get("n", "")),
                "median": f"{fmt_value(med)} {unit}", "p95": f"{fmt_value(p95)} {unit}", "median_v": med, "p95_v": p95,
                "range": f"{fmt_value(s.get('min'))} to {fmt_value(s.get('max'))} {unit}"}  # fmt: skip
        chart = _chart(_trials(trials_csv, metric), head, unit, head["label"])
    elif rows:
        chart_empty = "No headline metric (downtime, overhead or total time) was recorded for this campaign."
    source = _source({"provenance": _map(env).get("linuxforge")})
    nav = [n for n in _CAMPAIGN_NAV if n[0] != "evidence" or files]
    html = _ENV.get_template("campaign").render(
        **_common(tool_version, "Benchmark campaign", nav, checked=checked), **_recorded_by(source, tool_version),
        title=f"{c['bench_id']} {_status(c['status'])}: {c['title']} (LinuxForge benchmark {c['campaign_id']})",
        c=c, status=_status(c["status"]), summary=table, head=head, chart=chart, chart_empty=chart_empty,
        environment=_flatten(env) if isinstance(env, Mapping) else [], source=source,
        evidence_files=_evidence_files(files) if files else [],
    )  # fmt: skip
    return html.encode("utf-8")


# ------------------------------------------------------------------------------- `linuxforge report`
def run_report_from_files(files: Mapping[str, bytes], fmt: str, tool_version: str) -> bytes:
    """`linuxforge report` for a verified run bundle: the HTML view, or a JSON summary."""
    if fmt == "html":
        return render_run_report(files, tool_version, checked=True)  # the command verified the bundle first
    r = _json(files.get("result.json"))
    a = _json(files.get("assertions.json")).get("assertions", [])
    rec = _json(files.get("recovery.json"))
    passed = sum(1 for x in a if isinstance(x, dict) and x.get("outcome") == "pass")
    summary = {
        "kind": "run",
        "run_id": r.get("run_id"), "experiment": r.get("experiment"), "status": r.get("status"),
        "reason": r.get("reason"), "cleanup_verified": r.get("cleanup_verified"),
        "assertions": {"total": len(a), "passed": passed},
        "recovery": {k: rec.get(k) for k in ("detected", "recovered", "attempts_used", "timings_seconds")}
        if rec.get("applicable") else None,
        "integrity": "verified against SHA256SUMS before rendering (not a signature)",
    }  # fmt: skip
    return (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8")


def campaign_report_from_files(files: Mapping[str, bytes], fmt: str, tool_version: str) -> bytes:
    """`linuxforge report` for a verified benchmark campaign directory."""
    campaign = _json(files.get("campaign.json"))
    summary = campaign.get("summary", []) if isinstance(campaign, dict) else []
    if fmt == "html":
        return render_campaign_report(campaign if isinstance(campaign, dict) else {},
                                      summary if isinstance(summary, list) else [], tool_version,
                                      files.get("trials.csv"), files=files, checked=True)  # fmt: skip
    return (json.dumps({"kind": "campaign", **campaign}, indent=2, sort_keys=True) + "\n").encode("utf-8")
