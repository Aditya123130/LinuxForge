"""Templates every LinuxForge page shares: the page shell, the icons and the component macros.

Only constants live here. Icons are inline SVG path data drawn for this project, so a page needs no icon font,
no image and no request; they are decorative (``aria-hidden``) and always stand beside a word.
"""

from __future__ import annotations

ICONS: dict[str, str] = {
    "home": "M3 11 12 4l9 7M5.5 9.5V20h13V9.5M10 20v-6h4v6",
    "flask": "M9 3h6M10 3v6L4.8 18.2A2 2 0 0 0 6.5 21h11a2 2 0 0 0 1.7-2.8L14 9V3M7.5 15h9",
    "record": "M5 4h14v16H5zM8.5 8.5h7M8.5 12h7M8.5 15.5h4",
    "refresh": "M20 11a8 8 0 0 0-14.3-4L4 9M4 4v5h5M4 13a8 8 0 0 0 14.3 4L20 15M20 20v-5h-5",
    "bars": "M5 20v-6M12 20V9M19 20V4",
    "shield": "M12 3l7.5 3v5.5c0 4.5-3 7.8-7.5 9.5-4.5-1.7-7.5-5-7.5-9.5V6zM8.5 12l2.5 2.5 4.5-5",
    "book": "M12 6.5C10 5 7 4.5 3.5 5v13.5c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5zM12 6.5V20",
    "bolt": "M13 2 5 13.5h6L10 22l8.5-12H12z",
    "search": "M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.5 15.5 21 21",
    "check": "M4.5 12.5 10 18 20 6.5",
    "cross": "M6 6l12 12M18 6 6 18",
    "layers": "M12 3 3 8l9 5 9-5zM3 12.5l9 5 9-5M3 16.5l9 5 9-5",
    "clock": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",
    "list": "M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01",
    "grid": "M4 4h6.5v6.5H4zM13.5 4H20v6.5h-6.5zM4 13.5h6.5V20H4zM13.5 13.5H20V20h-6.5z",
}

BASE = """{% import "macros" as m with context %}<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{{ csp }}">
<meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }}</title>
<style>{{ stylesheet }}</style>
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<div class="shell">
<header class="side">
<div class="brand">
<svg class="logo" viewBox="0 0 48 48" aria-hidden="true"><path class="l1" d="M24 3 5 13.5v21L14.5 40V19L24 13.5z">\
</path><path class="l2" d="M24 45 43 34.5v-21L33.5 8v21L24 34.5z"></path>\
<path class="l3" d="M24 13.5 33.5 19v10L24 34.5 14.5 29V19z"></path></svg>
<div><strong>LinuxForge</strong><span>Linux experimentation and recovery verification</span></div>
</div>
<nav aria-label="Sections"><ul>
{% for id, icon_name, label in nav %}
<li><a href="#{{ id }}">{{ m.ic(icon_name) }}<span>{{ label }}</span></a></li>
{% endfor %}
</ul></nav>
<div class="about"><strong>LinuxForge {{ tool_version }}</strong><span>{{ kind }}, offline</span>\
<span>Static HTML, no live service</span></div>
</header>
<div class="page">
<main id="content">
{% block body %}{% endblock %}
</main>
<footer class="integrity">
{% block footer %}{% endblock %}
<p>This page is a view of the evidence records. Integrity is established only by <code>SHA256SUMS</code> and
<code>linuxforge verify-evidence</code>, which is a checksum list, not a signature: it shows that records are
unchanged, not who wrote them. Rendered by LinuxForge {{ tool_version }}.</p>
</footer>
</div>
</div>
</body>
</html>
"""

MACROS = """
{% macro ic(name) %}<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="{{ icons[name] }}"></path></svg>\
{% endmacro %}
{% macro badge(st, large=False) %}<span class="badge s-{{ st }}{{ ' lg' if large else '' }}">\
<span aria-hidden="true">{{ icon[st] }}</span>{{ st }}</span>{% endmacro %}
{% macro mark(st) %}<span aria-hidden="true">{{ icon[st] }}</span>{% endmacro %}
{% macro head(icon_name, text, sub="") %}<div class="ph">{{ ic(icon_name) }}<div><h2>{{ text }}</h2>\
{% if sub %}<p>{{ sub }}</p>{% endif %}</div></div>{% endmacro %}
{% macro meter(parts, label="") %}<dd class="meter" aria-hidden="true"><div>\
{% for p in parts if p.drawn %}<span class="{{ p.cls }}" style="flex:{{ p.grow }} 1 0"></span>{% endfor %}</div>\
{% if label %}<span>{{ label }}</span>{% endif %}</dd>{% endmacro %}
{% macro rail(segments, label, total_s, thin=False) %}
<div class="rail{{ ' thin' if thin else '' }}">
<ol class="rail-bar" aria-hidden="true">
{% for s in segments if s.drawn %}<li class="k-{{ s.kind }}" style="flex:{{ s.grow }} 1 0"></li>{% endfor %}
</ol>
<div class="rail-scale" aria-hidden="true"><span>0 s</span><span>{{ total_s }}</span></div>
<ol class="phases" aria-label="{{ label }}">
{% for s in segments %}
<li class="k-{{ s.kind }}"><span class="n">{{ s.name }}</span><span class="t">{{ s.duration }}</span>\
<span class="o">{{ s.note }}</span></li>
{% endfor %}
</ol>
</div>
{% endmacro %}
{% macro flow(rec, label) %}
<ol class="flow" aria-label="{{ label }}">
{% for s in rec.flow %}
<li><div class="box f-{{ s.kind }}">{{ ic(s.icon) }}<span>{{ s.name }}</span></div>\
<span class="t">{{ s.at }}</span><span class="o">{{ s.note }}</span></li>
{% endfor %}
</ol>
<p class="span"><span>{{ rec.span }}</span></p>
{% endmacro %}
{% macro files_table(rows, checked) %}
{% call table_region("Evidence files") %}
<table class="mid">
<caption class="sr">Records with their size and SHA-256</caption>
<thead><tr><th scope="col">Record</th><th scope="col" class="num">Size</th><th scope="col">SHA-256</th></tr></thead>
<tbody>
{% for f in rows %}
<tr><th scope="row"><code>{{ f.name }}</code></th><td class="num">{{ f.size }}</td>
<td><code class="hash">{{ f.sha256 }}</code></td></tr>
{% endfor %}
</tbody></table>
{% endcall %}
<p class="muted small">{{ "These records matched the bundle's SHA256SUMS before this page was rendered." if checked else
"Computed while this page was written. manifest.json and SHA256SUMS are written after it, because they also cover this
page; verify the finished bundle with linuxforge verify-evidence." }} Matching checksums show that nothing changed after
the bundle was written. They do not prove who wrote it.</p>
{% endmacro %}
{% macro kv_table(label, rows) %}
{% call table_region(label) %}
<table class="kv"><tbody>
{% for k, v in rows %}<tr><th scope="row" class="wrap">{{ k }}</th><td><code>{{ v }}</code></td></tr>{% endfor %}
</tbody></table>
{% endcall %}
{% endmacro %}
{% macro table_region(label) %}<div class="tw" role="region" aria-label="{{ label }}" tabindex="0">\
{{ caller() }}</div>{% endmacro %}
"""
