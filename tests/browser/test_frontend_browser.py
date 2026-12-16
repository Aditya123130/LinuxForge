"""Real-browser checks of the rendered pages (headless Chromium through Playwright; axe-core for accessibility).

Skipped with a reason when Playwright or its Chromium build is not installed. Pages are rendered from the
tracked release evidence (run and campaign reports) and from a disposable evidence root (overview); nothing
here touches the lab, Docker or the network. Every page is opened from ``file://`` and must make no other
request at all.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from tests.conftest import REPO
from typer.testing import CliRunner

from linuxforge.cli import app
from linuxforge.evidence import report as rep
from linuxforge.evidence.verify import verify_bundle

pytestmark = [pytest.mark.browser]
playwright_api = pytest.importorskip("playwright.sync_api", reason="Playwright is not installed (dev extra)")
axe_api = pytest.importorskip("axe_playwright_python.sync_playwright", reason="axe-playwright-python not installed")

WIDTHS = (360, 390, 768, 1280, 1440, 1920)
BUNDLES = {
    "run_lamp": REPO / "docs/release/evidence/20261209T015709Z-598ef43b",
    "run_fault": REPO / "docs/release/evidence/20261209T015711Z-88f7e9a2",
    "campaign": REPO / "docs/day5/benchmarks/20261208T122918Z-2cda4439",
}
runner = CliRunner()


@pytest.fixture(scope="module")
def browser() -> Iterator[Any]:
    with playwright_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as exc:
            pytest.skip(f"Chromium for Playwright is not available: {str(exc).splitlines()[0]}")
        yield b
        b.close()


@pytest.fixture(scope="module")
def pages(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    site = tmp_path_factory.mktemp("site")
    out: dict[str, Path] = {}
    for name, bundle in BUNDLES.items():
        if not bundle.is_dir():
            continue
        v = verify_bundle(bundle)
        assert v.ok, v.problems
        render = rep.campaign_report_from_files if "campaign.json" in v.contents else rep.run_report_from_files
        out[name] = site / f"{name}.html"
        out[name].write_bytes(render(v.contents, "html", "test"))
    ev = tmp_path_factory.mktemp("ev") / "evidence"
    for args in (["run", "EXP-001"], ["fault", "FLT-07"], ["benchmark", "BENCH-06", "--repeat", "3", "--warmups", "1"]):
        r = runner.invoke(app, [*args, "--evidence-dir", str(ev), "--json"])
        assert r.exit_code == 0, r.output
    out["overview"] = site / "overview.html"
    r = runner.invoke(app, ["coverage", "--evidence-dir", str(ev), "--html", str(out["overview"])])
    assert r.exit_code == 0, r.output
    return out


class _Session:
    def __init__(self, browser: Any, width: int, *, javascript: bool = True) -> None:
        self.ctx = browser.new_context(viewport={"width": width, "height": 900}, color_scheme="dark",
                                       java_script_enabled=javascript)  # fmt: skip
        self.page = self.ctx.new_page()
        self.console: list[str] = []
        self.requests: list[str] = []
        self.page.on("console", lambda m: self.console.append(f"{m.type}: {m.text}"))
        self.page.on("pageerror", lambda e: self.console.append(f"pageerror: {e}"))
        self.page.on("request", lambda r: self.requests.append(r.url))

    def open(self, path: Path) -> Any:
        self.page.goto(path.resolve().as_uri())
        return self.page

    def close(self) -> None:
        self.ctx.close()


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", ["run_lamp", "run_fault", "campaign", "overview"])
def test_no_overflow_no_console_errors_no_requests(browser: Any, pages: dict[str, Path], name: str, width: int) -> None:
    if name not in pages:
        pytest.skip(f"{name}: tracked bundle not present")
    s = _Session(browser, width)
    try:
        pg = s.open(pages[name])
        scroll = pg.evaluate("document.documentElement.scrollWidth")
        assert scroll <= width, f"{name} overflows horizontally at {width}px: {scroll}px"
        assert s.console == [], s.console  # includes any CSP violation report
        assert s.requests == [pages[name].resolve().as_uri()], s.requests  # offline: the page itself only
    finally:
        s.close()


@pytest.mark.parametrize("name", ["run_lamp", "run_fault", "campaign", "overview"])
def test_axe_core_reports_no_violations(browser: Any, pages: dict[str, Path], name: str) -> None:
    if name not in pages:
        pytest.skip(f"{name}: tracked bundle not present")
    s = _Session(browser, 1280)
    try:
        s.open(pages[name])
        res = axe_api.Axe().run(s.page).response
        assert res["passes"], "axe-core did not run"
        bad = [(v["id"], v["impact"], [n["target"] for n in v["nodes"]]) for v in res["violations"]]
        assert bad == [], bad
    finally:
        s.close()


def test_overview_search_and_filters(browser: Any, pages: dict[str, Path]) -> None:
    s = _Session(browser, 1280)
    try:
        pg = s.open(pages["overview"])
        count = pg.locator("#count")
        assert count.inner_text() == "Showing 70 of 70"
        pg.fill("#q", "flt-07")
        assert count.inner_text() == "Showing 1 of 70"
        assert pg.locator("#cat tbody tr:not([hidden]) th code").inner_text() == "FLT-07"
        pg.fill("#q", "")
        pg.click("label[for=st-v]")  # the radio is visually hidden; its label is the control people use
        visible = pg.locator("#cat tbody tr:not([hidden])")
        assert visible.count() >= 1
        assert all(g == "verified" for g in visible.evaluate_all("rs => rs.map(r => r.dataset.group)"))
        pg.click("label[for=st-all]")
        pg.select_option("#category", "faults")
        assert count.inner_text() == "Showing 10 of 70"
        pg.select_option("#cls", "C")
        assert all(c == "C" for c in visible.evaluate_all("rs => rs.map(r => r.dataset.cls)"))
        pg.fill("#q", "no such item <script>")
        assert count.inner_text() == "Showing 0 of 70" and pg.locator("#none").is_visible()
        assert s.console == []
    finally:
        s.close()


def test_overview_without_javascript_shows_everything(browser: Any, pages: dict[str, Path]) -> None:
    s = _Session(browser, 768, javascript=False)
    try:
        pg = s.open(pages["overview"])
        assert not pg.locator("#filters").is_visible()  # controls appear only when they can work
        assert pg.locator("#cat tbody tr:not([hidden])").count() == 70
    finally:
        s.close()


def test_keyboard_reaches_controls_regions_and_links_with_visible_focus(browser: Any, pages: dict[str, Path]) -> None:
    s = _Session(browser, 1280)
    try:
        pg = s.open(pages["overview"])
        seen: list[dict[str, str]] = []
        for _ in range(40):
            pg.keyboard.press("Tab")
            if pg.evaluate("document.activeElement === document.body"):
                break  # past the last stop
            seen.append(
                pg.evaluate("""() => { const e = document.activeElement, cs = getComputedStyle(e);
                const lab = e.id ? document.querySelector(`label[for="${e.id}"]`) : null;
                const ls = lab ? getComputedStyle(lab) : null;
                return {tag: e.tagName, id: e.id, role: e.getAttribute('role') || '',
                        outline: cs.outlineStyle, ring: ls ? ls.boxShadow : 'none'}; }""")
            )
        assert seen[0]["tag"] == "A"  # the skip link comes first, then the section navigation
        assert any(x["id"] == "q" for x in seen)
        assert any(x["tag"] == "INPUT" and x["id"].startswith("st-") for x in seen)
        assert any(x["role"] == "region" for x in seen)  # the scrollable table can be focused and scrolled
        for x in seen:  # every stop shows focus (an outline, or the segmented control's inset ring)
            assert x["outline"] != "none" or x["ring"] != "none", x
        pg.focus("#st-all")
        pg.keyboard.press("ArrowRight")  # arrow keys move the selection inside the radio group
        assert pg.is_checked("#st-v") and pg.locator("#count").inner_text() != "Showing 70 of 70"
    finally:
        s.close()


def test_run_report_details_open_with_the_keyboard(browser: Any, pages: dict[str, Path]) -> None:
    if "run_fault" not in pages:
        pytest.skip("tracked bundle not present")
    s = _Session(browser, 1280)
    try:
        pg = s.open(pages["run_fault"])
        summary = pg.locator("summary", has_text="stdout.log")
        summary.focus()
        pg.keyboard.press("Enter")
        assert pg.locator("details", has=summary).get_attribute("open") is not None
    finally:
        s.close()


def _long_files() -> dict[str, bytes]:
    """A failed fault run whose IDs, values and errors are far longer than any column."""
    word, text = "x" * 400, "a long error message that keeps going " * 60
    result = {"experiment": "FLT-99", "name": word, "status": "FAIL", "reason": text, "run_id": word, "backend": word,
              "started_at": "2099-01-01T00:00:00Z", "finished_at": "2099-01-01T00:00:02Z", "requirements": [word],
              "syllabus": [word], "steps": [{"id": word, "op": word, "outcome": "error", "error": text}],
              "provenance": {"git_commit": word, "tool_version": word}}  # fmt: skip
    assertion = {
        "id": word,
        "ref": word,
        "check": word,
        "expected": word,
        "observed": text,
        "outcome": "fail",
        "reason": text,
    }
    recovery = {"applicable": True, "reason": text, "probe": {"op": word}, "attempts_used": word,
                "phases": [{"phase": "detect", "outcome": word, "duration_s": 1}]}  # fmt: skip
    return {"result.json": json.dumps(result).encode(), "recovery.json": json.dumps(recovery).encode(),
            "assertions.json": json.dumps({"assertions": [assertion]}).encode(), "stdout.log": word.encode(),
            "cleanup.json": json.dumps({"verified": False, "problems": [word, text]}).encode(),
            "environment.json": json.dumps({word: word}).encode()}  # fmt: skip


@pytest.mark.parametrize("width", [390, 768, 1440])
def test_long_ids_and_errors_never_widen_the_page(browser: Any, tmp_path: Path, width: int) -> None:
    page = tmp_path / "long.html"
    page.write_bytes(rep.render_run_report(_long_files(), "test"))
    s = _Session(browser, width)
    try:
        pg = s.open(page)
        assert pg.evaluate("document.documentElement.scrollWidth") <= width
        assert pg.get_by_text("Not complete", exact=False).first.is_visible() and s.console == []
    finally:
        s.close()


def test_navigation_reaches_every_section_and_marks_it(browser: Any, pages: dict[str, Path]) -> None:
    s = _Session(browser, 1440, javascript=True)
    try:
        pg = s.open(pages["overview"])
        links = pg.locator("nav a")
        assert links.count() == 8
        for i in range(links.count()):
            target = links.nth(i).get_attribute("href")
            links.nth(i).click()
            assert pg.locator(target).is_visible()
            weights = links.evaluate_all("as => as.map(a => getComputedStyle(a).fontWeight)")
            assert [j for j, w in enumerate(weights) if w == "600"] == [i]  # only the section jumped to
        assert s.console == []
    finally:
        s.close()


@pytest.mark.parametrize(("width", "stacked"), [(390, True), (1280, False)])
def test_recovery_flow_stacks_on_a_narrow_screen(
    browser: Any, pages: dict[str, Path], width: int, stacked: bool
) -> None:
    s = _Session(browser, width)
    try:
        tops = s.open(pages["overview"]).eval_on_selector_all(
            "#recovery .flow .box", "bs => bs.slice(0, 5).map(b => Math.round(b.getBoundingClientRect().top))"
        )
        assert len(tops) == 5 and (len(set(tops)) == 5) is stacked
    finally:
        s.close()


def test_print_media_uses_the_light_palette(browser: Any, pages: dict[str, Path]) -> None:
    if "run_fault" not in pages:
        pytest.skip("tracked bundle not present")
    s = _Session(browser, 1280)
    try:
        pg = s.open(pages["run_fault"])
        pg.emulate_media(media="print")
        bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
        assert bg in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"), bg
    finally:
        s.close()


def test_rendering_never_modifies_the_tracked_bundles(pages: dict[str, Path]) -> None:
    assert pages
    for bundle in BUNDLES.values():
        if bundle.is_dir():
            assert verify_bundle(bundle).ok
