"""Design tokens and the shared stylesheet of LinuxForge's offline HTML pages.

One source for the run report, the benchmark campaign report and the verification overview
(``docs/frontend/DESIGN_SYSTEM.md``). The stylesheet is a constant: no value in it ever comes from evidence,
and it contains no ``url(`` and no ``@import``, so a page that embeds it loads nothing.
``scripts/frontend_contrast.py`` measures the colour pairs listed in ``CONTRAST_PAIRS``.
"""

from __future__ import annotations

from string import Template

COLOURS: dict[str, str] = {
    "bg": "#0b1118",  # page ground
    "side": "#0e161f",  # navigation column
    "surface": "#121b25",  # panels and cards
    "raised": "#1a2633",  # table heads, tracks, hover
    "line": "#2a3746",  # borders and rules
    "text": "#e8eef5",  # primary text
    "dim": "#a0aebd",  # secondary text
    "accent": "#7cacff",  # links, focus, measured marks
    "accent_tint": "#16294a",
    "nav": "#234a8f",  # current navigation item
    "pass": "#5fdc8b",
    "pass_tint": "#10301f",
    "fail": "#ff8a80",
    "fail_tint": "#3b181b",
    "warn": "#f7c04a",
    "warn_tint": "#35290d",
    "muted": "#bac5d1",
    "muted_tint": "#222e3b",
}

_C = COLOURS
CONTRAST_PAIRS: list[tuple[str, str, str, str]] = [
    ("primary text on page", _C["text"], _C["bg"], "text"),
    ("primary text on navigation", _C["text"], _C["side"], "text"),
    ("primary text on panel", _C["text"], _C["surface"], "text"),
    ("primary text on table head", _C["text"], _C["raised"], "text"),
    ("primary text on failed row", _C["text"], _C["fail_tint"], "text"),
    ("current navigation item", _C["text"], _C["nav"], "text"),
    ("secondary text on page", _C["dim"], _C["bg"], "text"),
    ("secondary text on navigation", _C["dim"], _C["side"], "text"),
    ("secondary text on panel", _C["dim"], _C["surface"], "text"),
    ("secondary text on table head", _C["dim"], _C["raised"], "text"),
    ("secondary text on failed row", _C["dim"], _C["fail_tint"], "text"),
    ("link on page", _C["accent"], _C["bg"], "text"),
    ("link on panel", _C["accent"], _C["surface"], "text"),
    ("category badge and restored phase", _C["accent"], _C["accent_tint"], "text"),
    ("selected segment label", _C["bg"], _C["accent"], "text"),
    ("PASS on panel", _C["pass"], _C["surface"], "text"),
    ("PASS badge", _C["pass"], _C["pass_tint"], "text"),
    ("FAIL on panel", _C["fail"], _C["surface"], "text"),
    ("FAIL badge", _C["fail"], _C["fail_tint"], "text"),
    ("ERROR/TIMEOUT/stale on panel", _C["warn"], _C["surface"], "text"),
    ("ERROR/TIMEOUT/stale badge", _C["warn"], _C["warn_tint"], "text"),
    ("BLOCKED/SKIP/planned on panel", _C["muted"], _C["surface"], "text"),
    ("BLOCKED/SKIP/planned badge", _C["muted"], _C["muted_tint"], "text"),
    ("focus ring on page", _C["accent"], _C["bg"], "non-text"),
    ("focus ring on panel", _C["accent"], _C["surface"], "non-text"),
    ("focus ring on selected segment", _C["bg"], _C["accent"], "non-text"),
    ("measured marks on panel", _C["accent"], _C["surface"], "non-text"),
    ("measured marks on track", _C["accent"], _C["raised"], "non-text"),
    ("verified part of a meter on track", _C["pass"], _C["raised"], "non-text"),
    ("stale part of a meter on track", _C["warn"], _C["raised"], "non-text"),
    ("failed mark on panel", _C["fail"], _C["surface"], "non-text"),
    ("warm-up mark outline on panel", _C["dim"], _C["surface"], "non-text"),
]

FONT_SANS = '"Ubuntu Sans", Ubuntu, "Segoe UI", "Noto Sans", system-ui, sans-serif'
FONT_MONO = '"Ubuntu Sans Mono", "Cascadia Mono", "DejaVu Sans Mono", ui-monospace, monospace'

# Every section a page may link to from its navigation. Constants: a fragment never comes from a record.
SECTIONS = ("overview", "recovery", "records", "benchmarks", "experiments", "coverage", "evidence", "documentation",
            "timeline", "assertions", "steps", "cleanup", "trials", "statistics", "method")  # fmt: skip

_CSS = """
:root{color-scheme:dark;--bg:$bg;--side:$side;--surface:$surface;--raised:$raised;--line:$line;--text:$text;
--dim:$dim;--accent:$accent;--accent-t:$accent_tint;--nav:$nav;--ok:$pass;--ok-t:$pass_tint;--bad:$fail;
--bad-t:$fail_tint;--warn:$warn;--warn-t:$warn_tint;--mute:$muted;--mute-t:$muted_tint;
--sans:$sans;--mono:$mono;--s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:20px;--s6:32px;--r:8px;--r-s:5px}
*,*::before,*::after{box-sizing:border-box}
html{background:var(--bg);color:var(--text);font:14px/1.5 var(--sans);-webkit-text-size-adjust:100%;
text-size-adjust:100%}
body{margin:0}
a{color:var(--accent);text-underline-offset:3px;text-decoration-thickness:1px}
a:hover{text-decoration-thickness:2px}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
code,pre,.mono{font-family:var(--mono);font-size:13px}
p{max-width:110ch;margin:var(--s2) 0}
[hidden]{display:none!important}
.sr{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);
white-space:nowrap;border:0}
.skip{position:absolute;left:var(--s3);top:-4rem;z-index:2;padding:var(--s2) var(--s4);border-radius:var(--r-s);
background:var(--accent);color:var(--bg);font-weight:600}
.skip:focus{top:var(--s3)}
.muted{color:var(--dim)}
.small{font-size:12px}
.ic{width:1.25em;height:1.25em;flex:none;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;
stroke-linejoin:round;vertical-align:-.25em}

/* shell: navigation column and page */
.shell{display:grid;grid-template-columns:17rem minmax(0,1fr);min-height:100vh}
.side{position:sticky;top:0;align-self:start;display:flex;flex-direction:column;gap:var(--s5);height:100vh;
padding:24px 12px 20px;overflow-y:auto;background:var(--side);border-right:1px solid var(--line)}
.brand{display:flex;align-items:center;gap:14px;padding:0 var(--s3) var(--s5);border-bottom:1px solid var(--line)}
.brand strong{display:block;font-size:22px;line-height:1.2;font-weight:700;letter-spacing:-.01em}
.brand span{display:block;font-size:12px;line-height:1.4;color:var(--dim)}
.logo{width:46px;height:46px;flex:none}
.logo .l1{fill:var(--accent)}.logo .l2{fill:var(--nav)}.logo .l3{fill:var(--raised)}
.side ul{margin:0;padding:0;list-style:none}
.side li+li{margin-top:2px}
.side li a{display:flex;align-items:center;gap:14px;padding:9px 14px;border-radius:var(--r-s);color:var(--text);
font-size:15px;text-decoration:none}
.side li a:hover{background:var(--raised)}
.about{margin-top:auto;padding:var(--s4) var(--s3) 0;border-top:1px solid var(--line);font-size:12px;color:var(--dim)}
.about strong{display:block;margin-bottom:2px;font-size:14px;font-weight:600;color:var(--text)}
.about span{display:block}
.page{min-width:0}
main{display:flex;flex-direction:column;gap:var(--s5);max-width:100rem;padding:24px 28px 32px}
main>*{min-width:0}

/* page head */
.top{display:flex;flex-wrap:wrap;align-items:flex-start;justify-content:space-between;gap:var(--s3) var(--s5)}
.top>div{min-width:0;flex:1 1 20rem}
.top>.tags{flex:0 0 auto}
h1{margin:0;font-size:30px;line-height:1.2;font-weight:700;letter-spacing:-.01em;overflow-wrap:anywhere}
.rid{margin:0 0 2px;font:600 15px/1.4 var(--mono);color:var(--accent);overflow-wrap:anywhere}
.sub{margin:4px 0 0;max-width:90ch;font-size:15px;color:var(--dim);overflow-wrap:anywhere}
.pill{display:inline-flex;align-items:center;gap:var(--s2);padding:6px 14px;border:1px solid var(--line);
border-radius:var(--r-s);background:var(--surface);font-size:13px;font-weight:600;color:var(--text)}
.tags{display:flex;flex-wrap:wrap;gap:var(--s2);align-items:center}

/* panels and cards */
.panel,.cards>div{border:1px solid var(--line);border-radius:var(--r);background:var(--surface)}
.panel{padding:18px 20px 20px;scroll-margin-top:var(--s4)}
.ph{display:flex;align-items:flex-start;gap:14px;margin:0 0 var(--s4)}
.ph>.ic{width:24px;height:24px;margin-top:1px;color:var(--dim)}
.ph>div{min-width:0;flex:1}
h2{margin:0;font-size:19px;line-height:1.35;font-weight:600}
.ph p{margin:2px 0 0;color:var(--dim)}
h3{margin:var(--s5) 0 var(--s2);font-size:15px;line-height:1.4;font-weight:600}
h3:first-child{margin-top:0}
.two{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:var(--s5)}
.two>*,.three>*{min-width:0}
.three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s5) 28px}
.cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--s4);margin:0;scroll-margin-top:var(--s4)}
.cards>div{min-width:0;padding:15px 18px 16px}
.cards dt{display:flex;align-items:center;gap:10px;font-size:14px;font-weight:600}
.cards dt .ic{width:22px;height:22px;color:var(--dim)}
.cards dd{margin:0}
.cards .v{margin:6px 0 4px;font-size:28px;line-height:1.25;font-weight:700;letter-spacing:-.01em;
font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.cards .v.txt{font-size:23px;line-height:1.5}
.cards .n{font-size:12.5px;color:var(--dim);overflow-wrap:anywhere}
.meter{display:flex;align-items:center;gap:10px;margin:2px 0 6px;font-size:12.5px;font-variant-numeric:tabular-nums}
.meter>div{display:flex;flex:1;height:10px;overflow:hidden;border-radius:5px;background:var(--raised)}
.b-ok{background:var(--ok)}.b-stale{background:var(--warn)}.b-impl{background:var(--accent)}.b-bad{background:var(--bad)}

/* status: always an icon or a word, never colour alone */
.badge{display:inline-flex;align-items:center;gap:6px;padding:1px 9px;border:1px solid currentColor;
border-radius:var(--r-s);font-size:12.5px;font-weight:600;line-height:1.6;white-space:nowrap}
.badge.lg{padding:5px 14px;font-size:15px;font-weight:700}
.s-PASS{color:var(--ok);background:var(--ok-t)}
.s-FAIL{color:var(--bad);background:var(--bad-t)}
.s-ERROR,.s-TIMEOUT{color:var(--warn);background:var(--warn-t)}
.s-BLOCKED,.s-SKIP,.s-NONE{color:var(--mute);background:var(--mute-t)}
.s-INFO{color:var(--accent);background:var(--accent-t)}
.t-PASS{color:var(--ok)}.t-FAIL{color:var(--bad)}.t-ERROR,.t-TIMEOUT{color:var(--warn)}
.t-BLOCKED,.t-SKIP,.t-NONE{color:var(--mute)}
.alert{padding:14px 18px;border:1px solid var(--bad);border-left-width:4px;border-radius:var(--r);
background:var(--bad-t)}
.alert h2{font-size:16px}
.alert ul{margin:var(--s2) 0 0;padding-left:20px;overflow-wrap:anywhere}
.note{padding:10px 14px;border:1px solid var(--line);border-left:4px solid var(--warn);border-radius:var(--r-s);
max-width:none;margin:var(--s4) 0 0;overflow-wrap:anywhere}
.empty{max-width:none;margin:0;padding:var(--s4);border:1px dashed var(--line);border-radius:var(--r-s);
color:var(--dim)}

/* facts */
.facts{display:grid;grid-template-columns:repeat(auto-fill,minmax(12rem,1fr));gap:var(--s4) 28px;margin:0}
.facts>div{min-width:0}
.facts dt{font-size:12.5px;color:var(--dim)}
.facts dd{margin:2px 0 0;font-size:15px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.facts dd .small{display:block;color:var(--dim)}
.terms{display:grid;grid-template-columns:minmax(9rem,13rem) minmax(0,1fr);gap:var(--s2) var(--s5);margin:0}
.terms dt{font-weight:600}
.terms dd{margin:0;color:var(--dim);max-width:80ch}

/* recovery flow */
.flow{display:flex;margin:0;padding:0;list-style:none}
.flow>li{position:relative;flex:1 1 0;min-width:0;text-align:center}
.flow>li+li{flex-grow:1.22;padding-left:44px}
.flow>li+li::before{content:"";position:absolute;left:12px;top:21px;width:20px;height:0;
border-top:2px solid var(--dim)}
.flow>li+li::after{content:"";position:absolute;left:24px;top:18px;width:8px;height:8px;border:solid var(--dim);
border-width:2px 2px 0 0;transform:rotate(45deg)}
.flow .box{display:flex;align-items:center;justify-content:center;gap:10px;min-height:44px;padding:8px 10px;
border:1px solid currentColor;border-radius:var(--r-s);font-weight:600;line-height:1.3}
.flow .box .ic{width:20px;height:20px}
.flow .box>span{color:var(--text)}
.flow .t{display:block;margin-top:var(--s2);font-variant-numeric:tabular-nums}
.flow .o{display:block;font-size:12px;color:var(--dim);overflow-wrap:anywhere}
.f-inject{color:var(--bad);background:var(--bad-t)}
.f-detect{color:var(--warn);background:var(--warn-t)}
.f-restore{color:var(--accent);background:var(--accent-t)}
.f-verify{color:var(--ok);background:var(--ok-t)}
.f-clean{color:var(--mute);background:var(--mute-t)}
.f-bad{color:var(--bad);background:var(--bad-t);outline:2px solid var(--bad);outline-offset:-1px}
.span{display:flex;align-items:center;gap:var(--s4);max-width:none;margin:var(--s4) 0 0;text-align:center;
font-variant-numeric:tabular-nums}
.span::before,.span::after{content:"";flex:1;height:11px;
background:linear-gradient(var(--dim),var(--dim)) center/100% 1px no-repeat}
.span::before{border-left:1px solid var(--dim)}
.span::after{border-right:1px solid var(--dim)}

/* proportional time rail */
.rail-bar{display:flex;gap:2px;height:22px;margin:0;padding:0;list-style:none}
.rail-bar>li{min-width:4px;background:var(--accent)}
.rail.thin .rail-bar{height:12px}
.rail-bar>li.k-outage{background:repeating-linear-gradient(135deg,var(--accent) 0 3px,transparent 3px 7px);
box-shadow:inset 0 0 0 1px var(--accent)}
.rail-bar>li.k-cleanup,.rail-bar>li.k-neutral{background:transparent;box-shadow:inset 0 0 0 1px var(--dim)}
.rail-bar>li.k-bad{background:var(--bad)}
.rail-scale{display:flex;justify-content:space-between;margin-top:4px;font-size:12px;color:var(--dim);
font-variant-numeric:tabular-nums}
.phases{display:grid;grid-template-columns:repeat(auto-fill,minmax(10.5rem,1fr));gap:var(--s3) var(--s5);
margin:var(--s4) 0 0;padding:0;list-style:none}
.phases>li{min-width:0;padding-left:10px;border-left:3px solid var(--accent);overflow-wrap:anywhere}
.phases>li.k-outage{border-left-style:dashed}
.phases>li.k-cleanup,.phases>li.k-neutral{border-left-color:var(--dim)}
.phases>li.k-bad{border-left-color:var(--bad)}
.phases .n{display:block;font-weight:600}
.phases .t{display:block;font-size:15px;font-variant-numeric:tabular-nums}
.phases .o{display:block;font-size:12px;color:var(--dim)}
.phases>li.k-bad .o{color:var(--bad)}

/* tables scroll inside their own region, never the page */
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:var(--r-s)}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
.tw>table.wide{min-width:54rem}
.tw>table.mid{min-width:34rem}
th,td{padding:8px 12px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
tbody th{font-weight:600}
thead th{background:var(--raised);font-size:12.5px;font-weight:600;white-space:nowrap}
tbody tr:last-child>*{border-bottom:0}
th.num,td.num{text-align:right;white-space:nowrap}
td .small,th .small{display:block;color:var(--dim);font-weight:400}
tbody th code,td a code{white-space:nowrap}
td code,td.wrap,th.wrap{overflow-wrap:break-word;word-break:normal}
td code.hash{overflow-wrap:anywhere;font-size:12px}
td.sum{max-width:30rem;color:var(--dim)}
tr.bad>*{background:var(--bad-t)}
tr.bad>:first-child{box-shadow:inset 3px 0 var(--bad)}
.kv th{width:15rem;color:var(--dim);font-weight:600}
details{margin:var(--s2) 0 0;border:1px solid var(--line);border-radius:var(--r-s);background:var(--bg)}
summary{padding:10px 14px;font-weight:600;cursor:pointer;overflow-wrap:anywhere}
summary:hover{background:var(--raised)}
summary .muted{font-weight:400}
details[open]>summary{border-bottom:1px solid var(--line)}
details>.body{padding:14px}
details ul,.panel>ul{margin:0;padding-left:20px;overflow-wrap:anywhere}
pre{margin:0;padding:var(--s3);max-height:32rem;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;
background:var(--bg);border:1px solid var(--line);border-radius:var(--r-s)}

/* charts */
.hb{display:grid;grid-template-columns:8.5rem minmax(0,1fr) 5rem;gap:10px 14px;align-items:center;
margin:0;font-variant-numeric:tabular-nums}
.hb dt{text-align:right;line-height:1.3;overflow-wrap:anywhere}
.hb dd{margin:0}
.hb .track{display:flex;height:22px;border-left:1px solid var(--dim);
background:linear-gradient(270deg,var(--line) 1px,transparent 1px) 0 0/25% 100%}
.hb .track span{min-width:2px}
.hb .bar{background:var(--accent);border-radius:0 4px 4px 0}
.ticks{display:flex;position:relative;grid-column:2;font-size:12px;color:var(--dim);border-top:1px solid var(--dim);
padding-top:4px}
.ticks span{flex:1 1 0;text-align:center;transform:translateX(50%)}
.ticks .z{position:absolute;left:0;transform:translateX(-50%)}
.hb+.hb{margin-top:6px}
.axis{grid-column:2;margin:0;text-align:center;font-size:12px;color:var(--dim)}
.chart{margin:0}
.chart>.scroll{overflow-x:auto}
.chart>.scroll>svg{display:block;width:100%;min-width:38rem;max-width:66rem;height:auto}
.chart .grid{stroke:var(--line);stroke-width:1}
.chart .ax{fill:var(--dim);font:12px var(--sans)}
.chart .lbl{fill:var(--text);font:12px var(--sans)}
.chart .m{fill:var(--accent)}
.chart .w{fill:none;stroke:var(--dim);stroke-width:1.5}
.chart .f{fill:var(--bad)}
.chart .med{stroke:var(--text);stroke-width:1.5}
.chart .p95{stroke:var(--text);stroke-width:1;stroke-dasharray:4 4}
.key{display:flex;flex-wrap:wrap;gap:4px 20px;margin:var(--s3) 0 0;padding:0;list-style:none;font-size:12.5px;
color:var(--dim)}
.key svg,.key .sw{display:inline-block;width:10px;height:10px;vertical-align:-1px;margin-right:6px}
main>.key{margin-top:-8px}
.key .sw{border-radius:2px}.key .rest{background:var(--raised);box-shadow:inset 0 0 0 1px var(--dim)}

/* filters */
.filters{display:flex;flex-wrap:wrap;align-items:end;gap:var(--s3) var(--s4);margin:0 0 var(--s3)}
.filters label,.filters legend{display:block;margin-bottom:4px;font-size:12.5px;color:var(--dim)}
.filters fieldset{margin:0;padding:0;border:0;min-width:0}
.filters input[type=search],.filters select{min-height:38px;max-width:100%;padding:6px 12px;
border:1px solid var(--line);border-radius:var(--r-s);background:var(--bg);color:var(--text);font:inherit}
.filters input[type=search]{width:min(20rem,78vw)}
.seg{display:inline-flex;flex-wrap:wrap;border:1px solid var(--line);border-radius:var(--r-s);overflow:hidden}
.seg label{margin:0;padding:8px 12px;color:var(--text);font-size:13px;cursor:pointer;border-left:1px solid var(--line)}
.seg label:first-of-type{border-left:0}
.seg input{position:absolute;opacity:0;width:1px;height:1px}
.seg input:checked+label{background:var(--accent);color:var(--bg);font-weight:600}
.seg input:focus-visible+label{box-shadow:inset 0 0 0 2px var(--accent)}
.seg input:checked:focus-visible+label{box-shadow:inset 0 0 0 3px var(--bg)}
.count{min-height:1.5em;margin:0 0 var(--s1);font-size:12.5px;color:var(--dim)}
footer.integrity{max-width:100rem;padding:0 28px 32px;font-size:12.5px;color:var(--dim)}
footer.integrity p{max-width:100ch;margin:var(--s1) 0}

@media (max-width:80rem){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}.two{grid-template-columns:minmax(0,1fr)}
.three{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:62rem){
.shell{display:block}
.side{position:static;display:block;height:auto;padding:14px 16px 0;border-right:0;border-bottom:1px solid var(--line)}
.brand{padding:0 0 12px;border-bottom:0}
.logo{width:36px;height:36px}
.about{display:none}
.side nav{margin:0 -16px;padding:0 16px 10px;overflow-x:auto}
.side ul{display:flex;gap:4px;width:max-content}
.side li+li{margin:0}
.side li a{gap:8px;padding:7px 12px;font-size:14px}
}
@media (max-width:48rem){
main{padding:18px 14px 24px;gap:14px}
footer.integrity{padding:0 14px 24px}
h1{font-size:24px}
.panel{padding:14px}
.cards{gap:10px}
.cards>div{padding:12px 13px}
.cards .v{font-size:23px}.cards .v.txt{font-size:18px}
.cards dt{align-items:flex-start;gap:8px;line-height:1.3}.cards dt .ic{width:18px;height:18px}
.three{grid-template-columns:minmax(0,1fr)}
.facts{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 16px}
.terms{grid-template-columns:minmax(0,1fr);gap:2px}.terms dd{margin-bottom:10px}
.flow{flex-direction:column;gap:16px}
.flow>li,.flow>li+li{display:grid;grid-template-columns:minmax(0,11rem) minmax(0,1fr);gap:0 14px;padding:0;
text-align:left}
.flow .box{grid-row:1/3;justify-content:flex-start}
.flow .t{margin:0;align-self:end}
.flow>li+li::before{left:22px;top:-16px;width:0;height:16px;border-top:0;border-left:2px solid var(--dim)}
.flow>li+li::after{display:none}
.span{gap:10px}
.kv th{width:auto}
th,td{padding:7px 9px}
.hb{grid-template-columns:minmax(0,1fr) auto;grid-auto-flow:dense;gap:4px 10px}
.hb dt{grid-column:1;text-align:left}
.hb .val{grid-column:2}
.hb .track{grid-column:1/3;margin-bottom:8px}
.ticks,.axis{grid-column:1/3}.ticks span:last-child{text-align:right;transform:none}
.ticks .z{transform:none}
}
$current
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
@media print{
:root{color-scheme:light;--bg:#fff;--side:#fff;--surface:#fff;--raised:#eef1f5;--line:#b4bcc6;--text:#14181d;
--dim:#45505c;--accent:#1d4fb8;--accent-t:#e6eefc;--nav:#1d4fb8;--ok:#14632f;--ok-t:#e6f4ea;--bad:#a1160c;
--bad-t:#fbe9e7;--warn:#7a4a00;--warn-t:#fdf1da;--mute:#45505c;--mute-t:#eef1f5}
.shell{display:block}.side,.skip,.filters{display:none}main{padding:0}
.tw{overflow:visible}pre{max-height:none}.panel,details{break-inside:avoid}
}
"""


def _current_rules() -> str:
    """The navigation item of the section that was jumped to (``:target``); the first item before any jump."""
    style = "{background:var(--nav);font-weight:600}"
    rules = ["body:not(:has(section:target,dl:target)) .side li:first-child a" + style]
    rules += [f'body:has(#{s}:target) .side a[href="#{s}"]{style}' for s in SECTIONS]
    return "\n".join(rules)


STYLESHEET = (
    Template(_CSS).substitute({**COLOURS, "sans": FONT_SANS, "mono": FONT_MONO, "current": _current_rules()}).strip()
)
