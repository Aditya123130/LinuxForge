"""FIN-DEF-003 regression: the overview page names its evidence root, and that path must not identify the host.

Before the fix only the home directory was shortened to ``~``. A root elsewhere whose path contained the user
or host name (``/tmp/alice-labhost/evidence``, ``/srv/<host>/...``) was printed verbatim into a page that is
meant to be shared.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from linuxforge.cli import app
from linuxforge.evidence import overview
from linuxforge.safety.guards import Redactor

pytestmark = [pytest.mark.regression, pytest.mark.security]


def _red() -> Redactor:
    return Redactor(hostname="labhost", username="alice", home="/home/alice", ipv4=(), ipv6=())


def test_root_outside_home_naming_user_and_host_is_redacted(tmp_path: Path) -> None:
    root = tmp_path / "alice-labhost" / "evidence"
    root.mkdir(parents=True)
    shown = overview._display_root(root, _red())
    assert "alice" not in shown and "labhost" not in shown.lower()
    assert shown.endswith("/<user>-<host>/evidence")


def test_root_under_home_is_still_shown_with_a_tilde(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "evidence").mkdir()
    assert overview._display_root(tmp_path / "evidence", _red()) == "~/evidence"


def test_written_page_does_not_name_the_user_or_host(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(overview, "Redactor", _red)
    root = tmp_path / "alice" / "labhost-runs"
    root.mkdir(parents=True)
    page = tmp_path / "overview.html"
    r = CliRunner().invoke(app, ["coverage", "--evidence-dir", str(root), "--html", str(page)])
    assert r.exit_code == 0, r.output
    html = page.read_text(encoding="utf-8")
    assert "/&lt;user&gt;/&lt;host&gt;-runs" in html  # the placeholders, autoescaped
    assert "alice" not in html and "labhost" not in html.lower()
