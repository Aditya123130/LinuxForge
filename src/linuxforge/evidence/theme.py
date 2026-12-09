"""Design tokens and the shared stylesheet of LinuxForge's offline HTML pages.

One source for the run report, the benchmark campaign report and the verification overview
(``docs/frontend/DESIGN_SYSTEM.md``). The stylesheet is a constant: no value in it ever comes from evidence,
and it contains no ``url(`` and no ``@import``, so a page that embeds it loads nothing.
``scripts/frontend_contrast.py`` measures the colour pairs listed in ``CONTRAST_PAIRS``.
"""

from __future__ import annotations

COLOURS: dict[str, str] = {
    "basalt": "#15191e",  # page ground
    "shale": "#1c2128",  # raised surfaces
    "seam": "#2e353e",  # rules
    "chalk": "#e8e4da",  # primary text
    "ash": "#a3abb5",  # secondary text
    "iris": "#9db0ff",  # the single accent: rail, chart marks, links, focus
    "pass": "#6fd39a",
    "pass_tint": "#16301f",
    "fail": "#ff8b80",
    "fail_tint": "#3a1a1a",
    "error": "#f2ae66",
    "error_tint": "#36260f",
    "muted": "#c0c5cd",
    "muted_tint": "#272c33",
}

_C = COLOURS
CONTRAST_PAIRS: list[tuple[str, str, str, str]] = [
    ("primary text on page", _C["chalk"], _C["basalt"], "text"),
    ("primary text on surface", _C["chalk"], _C["shale"], "text"),
    ("primary text on failed row", _C["chalk"], _C["fail_tint"], "text"),
    ("secondary text on page", _C["ash"], _C["basalt"], "text"),
    ("secondary text on surface", _C["ash"], _C["shale"], "text"),
    ("link on page", _C["iris"], _C["basalt"], "text"),
    ("selected segment label", _C["basalt"], _C["iris"], "text"),
    ("focus ring on selected segment", _C["basalt"], _C["iris"], "non-text"),
    ("link on surface", _C["iris"], _C["shale"], "text"),
    ("PASS on page", _C["pass"], _C["basalt"], "text"),
    ("PASS badge", _C["pass"], _C["pass_tint"], "text"),
    ("FAIL on page", _C["fail"], _C["basalt"], "text"),
    ("FAIL badge", _C["fail"], _C["fail_tint"], "text"),
    ("ERROR/TIMEOUT on page", _C["error"], _C["basalt"], "text"),
    ("ERROR/TIMEOUT badge", _C["error"], _C["error_tint"], "text"),
    ("BLOCKED/SKIP on page", _C["muted"], _C["basalt"], "text"),
    ("BLOCKED/SKIP badge", _C["muted"], _C["muted_tint"], "text"),
    ("focus ring on page", _C["iris"], _C["basalt"], "non-text"),
    ("focus ring on surface", _C["iris"], _C["shale"], "non-text"),
    ("rail and chart marks on page", _C["iris"], _C["basalt"], "non-text"),
    ("failed mark on page", _C["fail"], _C["basalt"], "non-text"),
    ("warm-up mark outline on page", _C["ash"], _C["basalt"], "non-text"),
]

FONT_SANS = '"Ubuntu Sans", Ubuntu, "Segoe UI", "Noto Sans", system-ui, sans-serif'
FONT_MONO = '"Ubuntu Sans Mono", "Cascadia Mono", "DejaVu Sans Mono", ui-monospace, monospace'

# %-formatting on purpose: CSS is full of braces that str.format and f-strings would need doubled.
STYLESHEET = (
    """
:root{color-scheme:dark;--basalt:%(basalt)s;--shale:%(shale)s;--seam:%(seam)s;--chalk:%(chalk)s;--ash:%(ash)s;
--iris:%(iris)s;--pass:%(pass)s;--pass-t:%(pass_tint)s;--fail:%(fail)s;--fail-t:%(fail_tint)s;--err:%(error)s;
--err-t:%(error_tint)s;--mute:%(muted)s;--mute-t:%(muted_tint)s;--sans:%(sans)s;--mono:%(mono)s}
*,*::before,*::after{box-sizing:border-box}
html{background:var(--basalt);color:var(--chalk);font:14px/1.55 var(--sans);-webkit-text-size-adjust:100%%;
text-size-adjust:100%%}
body{margin:0}
a{color:var(--iris);text-underline-offset:2px}
a:hover{text-decoration-thickness:2px}
:focus-visible{outline:2px solid var(--iris);outline-offset:2px}
code,pre,kbd,.mono{font-family:var(--mono);font-size:13px}
.band{background:var(--shale);border-bottom:1px solid var(--seam)}
.band>div{max-width:75rem;margin:0 auto;padding:10px 24px;display:flex;flex-wrap:wrap;justify-content:space-between;
gap:4px 24px;font-size:12px;color:var(--ash)}
.band strong{color:var(--chalk);font-size:13px;font-weight:600}
main{display:block;max-width:75rem;margin:0 auto;padding:32px 24px 56px}
.rid{margin:0;font:600 40px/1.1 var(--mono);letter-spacing:-.02em;font-variant-numeric:tabular-nums;
overflow-wrap:anywhere}
h1{margin:4px 0 16px;font-size:28px;line-height:1.2;font-weight:500;max-width:40ch;overflow-wrap:anywhere}
h1.page{font-size:32px;font-weight:600;max-width:none}
h2{margin:48px 0 12px;padding-top:16px;border-top:1px solid var(--seam);font-size:21px;line-height:1.3;
font-weight:600}
h3{margin:24px 0 8px;font-size:16px;line-height:1.4;font-weight:600}
p{max-width:72ch;margin:8px 0}
.lead{font-size:16px}
.muted{color:var(--ash)}
.small{font-size:12px}
[hidden]{display:none!important}
.sr{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);
white-space:nowrap;border:0}
.verdict{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;max-width:none;margin:0;font-size:16px}
.badge{display:inline-flex;align-items:center;gap:6px;padding:1px 8px;border:1px solid currentColor;
border-radius:4px;font-size:13px;font-weight:700;line-height:1.5;white-space:nowrap}
.badge.lg{padding:3px 10px;font-size:15px}
.s-PASS{color:var(--pass);background:var(--pass-t)}
.s-FAIL{color:var(--fail);background:var(--fail-t)}
.s-ERROR,.s-TIMEOUT{color:var(--err);background:var(--err-t)}
.s-BLOCKED,.s-SKIP,.s-NONE{color:var(--mute);background:var(--mute-t)}
.t-PASS{color:var(--pass)}.t-FAIL{color:var(--fail)}.t-ERROR,.t-TIMEOUT{color:var(--err)}
.t-BLOCKED,.t-SKIP,.t-NONE{color:var(--mute)}
.facts{display:grid;grid-template-columns:repeat(auto-fill,minmax(12rem,1fr));gap:16px 32px;margin:24px 0 0;
padding:16px 0 0;border-top:1px solid var(--seam)}
.facts>div{min-width:0}
.facts dt{font-size:12px;color:var(--ash)}
.facts dd{margin:2px 0 0;font-size:16px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.facts dd .small{display:block;color:var(--ash)}
.alert{margin:24px 0 0;padding:12px 16px;border:1px solid var(--fail);border-left-width:4px;border-radius:4px;
background:var(--fail-t)}
.alert h2{margin:0 0 8px;padding:0;border:0;font-size:16px}
.alert ul{margin:0;padding-left:20px}
.rail{margin:16px 0 0}
.rail-bar{display:flex;gap:2px;height:28px;margin:0;padding:0;list-style:none}
.rail-bar>li{min-width:4px;background:var(--iris)}
.rail.thin .rail-bar{height:12px}
.rail-bar>li.k-outage{background:repeating-linear-gradient(135deg,var(--iris) 0 3px,transparent 3px 7px);
box-shadow:inset 0 0 0 1px var(--iris)}
.rail-bar>li.k-cleanup,.rail-bar>li.k-neutral{background:transparent;box-shadow:inset 0 0 0 1px var(--ash)}
.rail-bar>li.k-bad{background:var(--fail)}
.rail-scale{display:flex;justify-content:space-between;margin-top:4px;font-size:12px;color:var(--ash);
font-variant-numeric:tabular-nums}
.phases{display:grid;grid-template-columns:repeat(auto-fill,minmax(10.5rem,1fr));gap:12px 24px;margin:16px 0 0;
padding:0;list-style:none}
.phases>li{min-width:0;padding-left:10px;border-left:3px solid var(--iris)}
.phases>li.k-outage{border-left-style:dashed}
.phases>li.k-cleanup,.phases>li.k-neutral{border-left-color:var(--ash)}
.phases>li.k-bad{border-left-color:var(--fail)}
.phases .n{display:block;font-weight:600}
.phases .t{display:block;font-size:16px;font-variant-numeric:tabular-nums}
.phases .o{display:block;font-size:12px;color:var(--ash)}
.phases>li.k-bad .o{color:var(--fail)}
.tw{margin:8px 0;overflow-x:auto;border:1px solid var(--seam);border-radius:4px}
table{width:100%%;border-collapse:collapse;font-variant-numeric:tabular-nums}
.tw>table.wide{min-width:52rem}
.tw>table.mid{min-width:34rem}
th,td{padding:8px 12px;text-align:left;vertical-align:top;border-bottom:1px solid var(--seam)}
thead th{position:sticky;top:0;background:var(--shale);color:var(--ash);font-size:12px;font-weight:600;
white-space:nowrap}
tbody tr:last-child>*{border-bottom:0}
th.num,td.num{text-align:right;white-space:nowrap}
td .small,th .small{display:block;color:var(--ash);font-weight:400}
tbody th code,td a code{white-space:nowrap}
@media (min-width:40rem){.facts.six{grid-template-columns:repeat(3,1fr)}}
td code,td.wrap,th.wrap{overflow-wrap:break-word;word-break:normal}
tr.bad>*{background:var(--fail-t)}
tr.bad>:first-child{box-shadow:inset 3px 0 var(--fail)}
.kv th{width:15rem;color:var(--ash);font-weight:600}
details{margin:8px 0;border:1px solid var(--seam);border-radius:4px;background:var(--shale)}
summary{padding:10px 12px;font-weight:600;cursor:pointer}
summary .muted{font-weight:400}
details[open]>summary{border-bottom:1px solid var(--seam)}
details>.body{padding:12px}
details .tw{margin:0;background:var(--basalt)}
pre{margin:0;padding:12px;max-height:32rem;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;
background:var(--basalt);border:1px solid var(--seam);border-radius:4px}
.chart{margin:16px 0 0}
.chart>svg{display:block;width:100%%;max-width:60rem;height:auto;overflow:visible}
.chart .grid{stroke:var(--seam);stroke-width:1}
.chart .ax{fill:var(--ash);font:12px var(--sans)}
.chart .lbl{fill:var(--chalk);font:12px var(--sans)}
.chart .m{fill:var(--iris)}
.chart .w{fill:none;stroke:var(--ash);stroke-width:1.5}
.chart .f{fill:var(--fail)}
.chart .med{stroke:var(--chalk);stroke-width:1.5}
.chart .p95{stroke:var(--chalk);stroke-width:1;stroke-dasharray:4 4}
.key{display:flex;flex-wrap:wrap;gap:4px 20px;margin:8px 0 0;padding:0;list-style:none;font-size:12px;
color:var(--ash)}
.key svg{display:inline-block;width:10px;height:10px;vertical-align:-1px;margin-right:6px}
.filters{display:flex;flex-wrap:wrap;align-items:end;gap:12px 20px;margin:12px 0}
.filters label,.filters legend{display:block;margin-bottom:4px;font-size:12px;color:var(--ash)}
.filters fieldset{margin:0;padding:0;border:0}
.filters input[type=search],.filters select{min-height:36px;padding:6px 10px;border:1px solid var(--seam);
border-radius:4px;background:var(--shale);color:var(--chalk);font:inherit}
.filters input[type=search]{width:min(22rem,80vw)}
.seg{display:inline-flex;border:1px solid var(--seam);border-radius:4px;overflow:hidden}
.seg label{margin:0;padding:7px 12px;color:var(--chalk);font-size:13px;cursor:pointer;border-left:1px solid var(--seam)}
.seg label:first-of-type{border-left:0}
.seg input{position:absolute;opacity:0;width:1px;height:1px}
.seg input:checked+label{background:var(--iris);color:var(--basalt);font-weight:600}
.seg input:focus-visible+label{box-shadow:inset 0 0 0 2px var(--iris)}
.seg input:checked:focus-visible+label{box-shadow:inset 0 0 0 3px var(--basalt)}
.count{min-height:1.5em;margin:4px 0;font-size:12px;color:var(--ash)}
.empty{padding:16px;border:1px dashed var(--seam);border-radius:4px;color:var(--ash)}
footer.integrity{max-width:75rem;margin:0 auto;padding:16px 24px 40px;border-top:1px solid var(--seam);
font-size:12px;color:var(--ash)}
footer.integrity p{max-width:90ch}
@media (max-width:40rem){
.band>div,main,footer.integrity{padding-left:16px;padding-right:16px}
main{padding-top:24px}
.rid{font-size:30px}
h1{font-size:22px}
h1.page{font-size:26px}
.facts{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 16px}
.kv th{width:auto}
th,td{padding:6px 8px}
}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
@media print{
:root{color-scheme:light;--basalt:#fff;--shale:#f2f2f2;--seam:#b8b8b8;--chalk:#141414;--ash:#454545;--iris:#2848c8;
--pass:#14632f;--pass-t:#e6f4ea;--fail:#a1160c;--fail-t:#fbe9e7;--err:#8a4b00;--err-t:#fdf0e1;--mute:#454545;
--mute-t:#eee}
.tw{overflow:visible}pre{max-height:none}details{break-inside:avoid}
}
"""
    % {**COLOURS, "sans": FONT_SANS, "mono": FONT_MONO}
).strip()
