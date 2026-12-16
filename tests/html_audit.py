"""Structural audit of every HTML page LinuxForge renders (run report, campaign report, overview).

The allowlists are deliberate: a new tag or attribute in a template must be added here on purpose. Attribute
*values* that could carry behaviour are checked too: ``style`` may only hold numeric flex values, ``href`` only a
fragment that exists on the page (and, in the overview, a relative link to a bundle's ``report.html``; no scheme),
numeric SVG geometry must be numbers and icon paths must be path data.
"""

from __future__ import annotations

import base64
import hashlib
import re
from html.parser import HTMLParser

HOSTILE = [
    "<script>alert(1)</script>",
    "</pre><script src=//evil.example/x.js></script>",
    '"><img src=x onerror=alert(1)>',
    '<a href="javascript:alert(1)">click</a>',
    "<iframe srcdoc='<script>1</script>'></iframe>",
    "{{ 7*7 }}{% raw %}",
    "<style>@import url(https://evil.example/a.css)</style>",
    "<meta http-equiv=refresh content='0;url=https://evil.example'>",
    "' OR '1'='1'; DROP TABLE runs; --",
    "</svg><svg onload=alert(1)>",
    "javascript:alert(1)",
]
DOC_TAGS = {
    "html", "head", "meta", "title", "style", "body", "header", "nav", "main", "footer", "section", "div", "span",
    "strong", "a",
    "h1", "h2", "h3", "p", "ul", "ol", "li", "dl", "dt", "dd", "pre", "code", "details", "summary",
    "table", "caption", "thead", "tbody", "tr", "th", "td", "figure",
}  # fmt: skip
SVG_TAGS = {"svg", "title", "desc", "line", "text", "circle", "g", "path"}
OVERVIEW_TAGS = {"label", "input", "select", "option", "fieldset", "legend", "script"}
ALLOWED_ATTRS = {
    "lang", "charset", "http-equiv", "content", "name", "class", "colspan", "id", "role", "tabindex", "scope", "open",
    "aria-label", "aria-labelledby", "aria-hidden", "aria-describedby", "style",
    "viewbox", "x", "y", "x1", "x2", "y1", "y2", "cx", "cy", "r", "width", "height", "text-anchor",
    "d", "href",
}  # fmt: skip
OVERVIEW_ATTRS = {"type", "value", "checked", "for", "autocomplete", "hidden", "aria-live",
                  "data-text", "data-group", "data-cat", "data-cls"}  # fmt: skip
NUMERIC = {"x", "y", "x1", "x2", "y1", "y2", "cx", "cy", "r", "width", "height"}
NUM_RE = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
STYLE_RE = re.compile(r"^flex:[0-9]+(\.[0-9]+)? 1 0$")
HREF_RE = re.compile(r"^(\.\./)*([A-Za-z0-9._%-]+/)*[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}/report\.html$")
FRAGMENT_RE = re.compile(r"^#[a-z]+$")
PATH_RE = re.compile(r"^[MmLlHhVvCcSsQqTtAaZz0-9 ,.-]+$")
CLASS_RE = re.compile(r"^[A-Za-z0-9 _-]*$")


class Audit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[str] = []
        self.attrs: list[tuple[str, str | None]] = []
        self.style_blocks = 0
        self.scripts: list[str] = []
        self.script_attrs: list[list[tuple[str, str | None]]] = []
        self._in: str | None = None
        self.style_text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append(tag)
        self.attrs += attrs
        if tag in ("style", "script"):
            self._in = tag
            if tag == "style":
                self.style_blocks += 1
            else:
                self.scripts.append("")
                self.script_attrs.append(attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag == self._in:
            self._in = None

    def handle_data(self, data: str) -> None:
        if self._in == "style":
            self.style_text += data
        elif self._in == "script":
            self.scripts[-1] += data


def audit(html: bytes, csp: str, *, overview: bool = False) -> Audit:
    text = html.decode("utf-8")
    a = Audit()
    a.feed(text)
    tags = DOC_TAGS | SVG_TAGS | (OVERVIEW_TAGS if overview else set())
    attrs = ALLOWED_ATTRS | (OVERVIEW_ATTRS if overview else set())
    assert set(a.tags) <= tags, set(a.tags) - tags
    assert {k for k, _ in a.attrs} <= attrs, {k for k, _ in a.attrs} - attrs
    for k, v in a.attrs:
        assert not k.startswith("on"), k
        v = v or ""
        if k == "content" and "http" in v:
            raise AssertionError(f"URL in meta content: {v}")
        if k == "style":
            assert STYLE_RE.match(v), f"style attribute carries more than a number: {v!r}"
        if k == "href":
            fragment = FRAGMENT_RE.match(v) is not None and ("id", v[1:]) in a.attrs
            assert fragment or (overview and HREF_RE.match(v) and ":" not in v), f"unexpected link target: {v!r}"
        if k == "d":
            assert PATH_RE.match(v), f"not path data: {v!r}"
        if k in NUMERIC:
            assert NUM_RE.match(v), f"{k}={v!r} is not a number"
        if k == "class":
            assert CLASS_RE.match(v), f"class={v!r}"
    assert a.style_blocks == 1 and "@import" not in a.style_text and "url(" not in a.style_text.replace(" ", "")
    assert ("content", csp) in a.attrs and "default-src 'none'" in csp and "img-src 'none'" in csp
    lowered = text.lower()
    assert "<iframe" not in lowered and "<img" not in lowered and "<object" not in lowered and "<embed" not in lowered
    if overview:
        assert len(a.scripts) == 1 and a.script_attrs == [[]], "exactly one inline script, no src"
        digest = "sha256-" + base64.b64encode(hashlib.sha256(a.scripts[0].encode()).digest()).decode()
        assert f"script-src '{digest}'" in csp and "unsafe-inline' ;" not in csp
        assert "'unsafe-eval'" not in csp and "script-src 'unsafe-inline'" not in csp
    else:
        assert "<script" not in lowered and "script-src" not in csp
    return a
