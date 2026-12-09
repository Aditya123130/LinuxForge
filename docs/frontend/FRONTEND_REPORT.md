# LinuxForge 1.0: frontend redesign report (2026-12-09)

This campaign redesigned the pages LinuxForge renders:
- the run report;
- the benchmark campaign report;
- a new static verification overview, written by `linuxforge coverage --html FILE`.

It then requalified the release candidate on the changed source. The design system is in [`DESIGN_SYSTEM.md`](DESIGN_SYSTEM.md).

Every number below comes from a command that was run. Screenshots are real captures from headless Chromium.

## 1. The design skill: what was loaded and what it decided

**Skill provenance**

| Item | Record |
|---|---|
| Skill | Anthropic's official `frontend-design` skill, plugin `frontend-design@anthropic-plugin-directory`, version 1.1.1 |
| Install | Installed with *local* scope through the official plugin workflow (`plugin install … --scope local`). The only change is the git-ignored `.claude/settings.local.json` |
| Loaded | The installed `skills/frontend-design/SKILL.md` was read in full from the plugin cache (sha256 prefix `d91970639e9f5c37`) |
| Invoked? | **Not through the Skill tool.** This session's skill list was fixed before the install, so the tool answered "Unknown skill". The guidance was applied from the file that was read; it is not claimed to have been invoked |
| Browser verification | **Not done by the skill.** The browser, accessibility and keyboard results in §4 are separate engineering tests (Playwright and axe-core) |

**Decisions that came from the skill:**

| Skill guidance | What it decided here |
|---|---|
| Ground the design in the subject; open with "the most characteristic thing in the subject's world" | The subject is evidence of things happening over time. The one memorable element is the **phase rail**: lifecycle and recovery phases drawn to scale from recorded seconds. The record ID (40 px, mono) is the typographic hero, not a "big number with a small label" |
| Two passes: write a compact token plan, then review it against templated defaults before building | `DESIGN_SYSTEM.md` §3 (tokens) and §7 (review). Revisions made in the review: <ul><li>near-black with an acid accent became the blue-graphite Basalt ground with a periwinkle Iris accent;</li><li>a KPI card row became a `<dl>` facts row;</li><li>mono metadata labels became sans labels, with mono kept only for code values;</li><li>all-caps eyebrows and middle-dot meta strings were removed;</li><li>fade-in motion was removed;</li><li>the recovery table sorted by name became the rail in recorded order</li></ul> |
| The "tells" list (cream with terracotta; near-black with acid accent; broadsheet; SaaS card kit; eyebrows, middle dots, `→` links, tinted `#111`) | None of them is used. Sentence case throughout. No arrows on links. No rounded cards: sections are separated by space and one 1 px rule |
| Choose type deliberately; use a classical scale | Ubuntu Sans and Ubuntu Sans Mono, the verified host's own superfamily, in two distinct roles. Scale 12/14/16/21/28/40 |
| Spend boldness in one place, with restraint | Only the rail and the record ID are emphatic. The one accent (Iris) is used for rail, chart marks, links and focus. Status colours are reserved for status |
| Quality floor: responsive, visible focus, reduced motion, accessible colour | No overflow at 360 px. Focus ring on every control. No load motion, and `prefers-reduced-motion` respected. Contrast measured (§4) |
| Critique from screenshots; "remove one accessory" | Two screenshot review passes (§3). The design pass removed the repeated "What did not pass" box, which only restated the verdict line on BLOCKED/FAIL runs with no further detail |
| Writing: plain verbs, sentence case, one job per element | Labels such as "Open the run report", "Needs attention" and "Recorded reason:". Empty states say what is missing and which command produces it |

**Decisions that did not come from the skill** were engineering constraints from the brief:
- no CDN and no web fonts;
- no script in reports;
- a hash-pinned script in the overview;
- historical bundles never rewritten;
- no live lab state.

Chart conventions (one hue, ≥ 8 px markers, direct labels, no dual axis, a table as the accessible equivalent) came from the bundled `dataviz` skill.

## 2. What changed for the user

| Area of the brief | Outcome |
|---|---|
| A. Overview | **New:** `linuxforge coverage --html FILE`. Static, offline page:<ul><li>verified-here counts;</li><li>stale count;</li><li>recorded runs by status;</li><li>evidence integrity, including bundles that fail the checksum check;</li><li>"Needs attention" (latest run not PASS, scan problems)</li></ul> |
| B. Catalogue | All 70 items: class, backend, state with the stale reason, latest verified run (a link to that bundle's `report.html`), and syllabus. Search plus state, kind and class filters; without JavaScript the full table shows |
| C. Execution results | Run report:<ul><li>verdict badge (icon + word + tint) and the recorded reason;</li><li>a facts row;</li><li>"What did not pass" on non-PASS runs;</li><li>assertions with failures first;</li><li>steps;</li><li>cleanup;</li><li>raw records in closed `<details>`</li></ul> |
| D. Recovery timeline | Phase rail: healthy baseline → fault injected and confirmed → detected → restoration attempt(s) → function verified → cleanup. Widths come from `recovery.json` seconds. An unrestored attempt, a missing verification ("not reached") or unverified cleanup is drawn as failed, and the headline says recovery is **not** complete. The overview repeats the rail for each fault scenario's latest verified run, marked stale when it is |
| E. Benchmarks | The campaign report has a per-trial SVG chart from `trials.csv`:<ul><li>warm-ups hollow, behind a divider;</li><li>non-PASS trials in the FAIL colour;</li><li>median and P95 lines labelled directly;</li><li>the axis origin disclosed;</li><li>exact value in each point's tooltip</li></ul>A summary table with n, median, P95, min and max, and a units column. The overview lists every verified campaign with its date |
| F. Lab interface | The overview's laboratory section shows the **last verified results** of lab-backed items and says so. The live state stays `linuxforge lab status`. No endpoint, no Docker control from a page |
| G. Offline reports | No external resource. Strict CSP. `report.html` inside new bundles is still covered by `SHA256SUMS`. Historical bundles are untouched: `linuxforge report OLD_BUNDLE -o FILE` renders the new view beside them |
| Unchanged on purpose | The PHP Lab Experiment Registry (a JSON test fixture that EXP-034/035 and FLT-01 assert byte-for-byte) and the terminal (Rich) output |

**Before/after defects measured on the old pages:**

| Defect | Status |
|---|---|
| Horizontal overflow at 360 and 768 px | Fixed |
| No verdict summary | Fixed |
| Recovery timings sorted alphabetically | Fixed |
| Duplicated metrics | Fixed |
| Raw JSON shown inline | Fixed |
| Logs always expanded | Fixed |
| No benchmark chart | Fixed |
| Inconsistent decimals | Fixed |

## 3. Screenshots and review passes

**What was captured**
- Real captures, Chromium 1255 (Playwright 1.65.3), dark colour scheme, full page, at 360, 768, 1280 and 1920 px.
- `screenshots/before/`: the old renderer on the same three tracked bundles. `screenshots/after/`: the new one.

| Page | Source | Before | After |
|---|---|---|---|
| Run report, LAMP over HTTPS (EXP-035) | `docs/release/evidence/20261209T015709Z-598ef43b` | `before/run_EXP-035_*.png` | `after/run_EXP-035_*.png` |
| Run report, fault + recovery (FLT-01) | `docs/release/evidence/20261209T015711Z-88f7e9a2` | `before/run_FLT-01_*.png` | `after/run_FLT-01_*.png` |
| Campaign report (BENCH-04) | `docs/day5/benchmarks/20261208T122918Z-2cda4439` | `before/campaign_BENCH-04_*.png` | `after/campaign_BENCH-04_*.png` |
| Run report, BLOCKED (EXP-035 with the lab down) | A genuine run recorded during this campaign in a scratch evidence root | none | `after/run_EXP-035-blocked_*.png` |
| Overview | The local `./evidence` root (167 bundles, 16 campaigns; path shown as `~/…`) | none (did not exist) | `after/overview_*.png` |

All 20 "after" captures measured no horizontal overflow (`scrollWidth` equal to the viewport) and a clean console.

**Pass 1 (functional).** Defects found and fixed:
- Jinja macros could not see the icon map: `import … with context`.
- A type error in the chart's tick positions.
- The stylesheet was HTML-escaped (`&gt;` in selectors, so child rules and the font stack were dead). It is now marked safe as a code constant; evidence values are still escaped.
- The `RECOVERY` lifecycle phase was named wrongly ("RECOVERING").
- Started time showed raw ISO text.
- Run IDs wrapped mid-token. IDs and run IDs no longer wrap.
- The chart key rendered as a 150 px glyph block.
- Warm-up and measured trials shared x positions. Warm-ups are now first, with a divider.
- Stale notes ran into the state word.
- Bench IDs ran into their titles.
- Facts left an orphan on the overview (now 3 × 2).
- Absurd values (1e308, 10^400) crashed the chart and printed 300-digit numbers. Values outside ±1e15 are now shown as recorded and never drawn or computed with; durations show "not recorded".

**Pass 2 (design critique against the skill).** Issues found:
- The selected segment's focus ring was Iris on Iris, so invisible. It is now a Basalt inset ring, with contrast 8.48:1 recorded.
- The filter controls stayed visible without JavaScript, because `display:flex` beat the `hidden` attribute. A global `[hidden]{display:none!important}` fixes it.
- The redundant failure box on BLOCKED runs was removed.
- Lifecycle names "Validate/Plan" were corrected to match what `CREATED → VALIDATED` measures.
- The thinner lifecycle rail now ranks below the recovery rail.

Accepted as is: at 360 px the wide tables (catalogue, assertions) scroll inside their own labelled, focusable region rather than reflowing. The page itself never overflows.

## 4. Browser, accessibility and keyboard results

`make test-browser` runs `tests/browser/test_frontend_browser.py`: **26 tests, 26 passed**. The pages are the three tracked bundles plus an overview built from a disposable root with real EXP-001, FLT-07 and BENCH-06 runs.

| Check | Result |
|---|---|
| No horizontal overflow, all 4 pages × 360/768/1280/1920 | 16/16 pass |
| Console clean (includes CSP violation reports, page errors) | 16/16 pass |
| Offline: the only request is the `file://` page itself | 16/16 pass |
| axe-core 4.14.1 (via `axe-playwright-python` 0.1.10) | **0 violations** on each of the 4 pages; 41–49 rules passed per page. axe could not decide on one `color-contrast` node per page (incomplete, not a violation): the `aria-hidden` status icon (✓), whose colour is the status text colour measured below |
| Search and filters | Search "flt-07" → 1 of 70. State "Verified here" shows only verified rows. Kind "faults" → 10 of 70. Class C shows only C rows. No match shows the empty message. Arrow keys move the radio selection and refilter |
| Without JavaScript | Controls hidden; all 70 rows shown |
| Keyboard | Tab order: search → state → kind → class → catalogue region (focusable, scrollable) → links. Every stop shows focus. `<details>` opens with Enter |
| Print | The print media query switches to the light palette |

**Contrast** (`scripts/frontend_contrast.py`, WCAG 2.2 formulae): 22 colour pairs, **0 below AA**. Text pairs need 4.5:1, non-text pairs need 3:1. The lowest pair is 6.89:1.

**WCAG 2.2 AA, where practical.** Covered:
- 1.4.3 / 1.4.11 contrast;
- 1.4.10 reflow at 320 CSS px equivalent (360 px tested);
- 2.1.1 keyboard;
- 2.4.7 focus visible;
- 1.3.1 structure (headings, `th scope`, captions, `dl`, labelled regions);
- 1.1.1 chart text alternative (`role=img` + `title` + `desc`, and the summary table);
- 1.4.1 status never by colour alone (icon + word).

Not claimed:
- a manual screen-reader walkthrough;
- testing in other browsers;
- WCAG conformance as a formal audit.

## 5. Security preservation

| Control | State |
|---|---|
| HTML escaping | Jinja2 autoescape with StrictUndefined, unchanged. The only value marked safe is the stylesheet, a code constant (no evidence value reaches it) |
| CSP (reports) | Unchanged: `default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; base-uri 'none'; form-action 'none'`. No script |
| CSP (overview) | The same, plus `script-src 'sha256-…'` for exactly one inline script (search and filters only; it reads the DOM and toggles `hidden`). No `unsafe-inline` script, no eval, no network, no storage |
| Links | Only to `report.html` of bundles whose directory name matches the run-ID pattern. Relative and percent-encoded, so no scheme can appear. Bundles that fail verification are never linked |
| Evidence access | Every record shown is read from `verify_bundle(...).contents`, the verified bytes (no second read). Tampered bundles are counted and reported, not displayed |
| Writing | `coverage --html` refuses to overwrite, refuses a directory that holds a `SHA256SUMS` (a bundle), and fails cleanly on a missing directory |
| Redaction | The evidence root is shown with the home directory as `~` |
| Unchanged | PHP input validation, SQL parameterisation, TLS verification, rootless Docker restrictions and path-traversal protections: no code in these areas changed |

**Regression tests for the changed rendering paths:**
- `tests/html_audit.py`: one allowlist for tags and attributes. It also checks attribute values: `style` may only be `flex:<n> 1 0`; `href` only a run-ID report path; SVG geometry numbers only; class charset.
- `tests/security/test_report_escaping.py`: 10 tests (2 new; the rest extended). They cover hostile lifecycle phases, provenance, recovery phases, limits and probe; `trials.csv` with hostile rows; NaN, inf and 1e308; SQL-injection and `javascript:` strings; and `</svg><svg onload>`.
- `tests/security/test_overview_page.py`: 6 end-to-end tests on disposable evidence. A bundle rewritten with hostile text and recomputed checksums is escaped. A FAIL with a hostile reason is listed under "Needs attention" and escaped. A tampered bundle is counted as failing the checksum and never linked. Refusals and empty states are covered.
- `tests/unit/test_report_views.py`: 12 tests. They cover the real tracked bundles, failures first, and recovery never shown as successful unless restored, verified and cleaned up (three cases). The chart point count must equal the `trials.csv` rows, and the median and P95 labels must equal `campaign.json`.

## 6. Tests and quality gates

All gates were run on the working tree that became the frontend source commit (§9).

| Gate | Result |
|---|---|
| `make check`: ruff lint and format, mypy strict, ShellCheck, matrices `--check`, full pytest with branch coverage | **exit 0. 1148 collected, 1148 passed, 0 failed, 0 skipped** (JUnit). Includes the 37 rootless-Docker tests and the 26 browser tests. 1 warning, pre-existing: a deliberate TLS 1.1 rejection test |
| Coverage | Line **95.81%**, branch **90.31%**. Before: 95.90% / 90.07%. New modules: `report.py` 97%, `overview.py` 86%, `theme.py` 100%; `cli.py` 99% |
| Contrast (`scripts/frontend_contrast.py`) | 22 pairs, 0 below AA |
| New tests | 45 (1103 → 1148):<ul><li>browser 26;</li><li>report semantics 12;</li><li>overview end to end 6;</li><li>report escaping +2, with the existing 8 extended to the new markup and a stricter shared auditor</li></ul> |

The earlier G7 run (1103 tests, `docs/day7/g7_verification_2026-12-09_r2.txt`) qualified the source **before** this change. It is kept unchanged and does not qualify the new code; §9 does.

## 7. Changed files

| File | Change |
|---|---|
| `src/linuxforge/evidence/report.py` | Rewritten templates and view models: verdict, facts, rail, recovery, chart, failures first. Public API kept; `render_campaign_report` takes an optional `trials_csv` |
| `src/linuxforge/evidence/theme.py` | **New:** colour tokens, contrast pairs, the stylesheet (no `url(`, no `@import`) |
| `src/linuxforge/evidence/overview.py` | **New:** the `coverage --html` page and its hash-pinned script |
| `src/linuxforge/evidence/coverage.py` | Reuses a passed-in evidence scan; items carry `backend` and `requires` |
| `src/linuxforge/cli.py` | `coverage --html FILE`, with the overwrite, bundle-target and missing-directory refusals |
| `src/linuxforge/benchmarking/campaign.py` | Passes `trials.csv` to the campaign report |
| `tests/html_audit.py` | **New:** shared HTML structure and attribute-value audit |
| `tests/security/test_report_escaping.py` | Uses the shared audit; more hostile fields; two new tests |
| `tests/security/test_overview_page.py`, `tests/unit/test_report_views.py`, `tests/browser/test_frontend_browser.py` | **New** |
| `scripts/frontend_contrast.py` | **New:** WCAG contrast measurement of the palette |
| `pyproject.toml`, `requirements.lock`, `Makefile` | `browser` marker; `playwright` and `axe-playwright-python` (plus `greenlet`) in `[dev]`; `make test-browser`; ruff per-file ignore for the stylesheet's %-formatting |
| `README.md`, `CHANGELOG.md`, `LIMITATIONS.md`, `RELEASE_NOTES.md` | `coverage --html`; test totals; rendered-page limitations |
| `docs/frontend/` | **New:** `DESIGN_SYSTEM.md`, this report, `screenshots/before/` (12 PNG), `screenshots/after/` (20 PNG) |
| Not changed | Historical evidence bundles; the G7 records `g7_verification_2026-12-09.txt` and `_r2.txt`; the PHP registry; the terminal output |

## 8. Remaining limitations

- Links in the overview open each bundle's *own* `report.html`. For bundles recorded before this change that is the old design: historical bundles are never rewritten. `linuxforge report BUNDLE -o FILE` renders any of them in the new design.
- The overview is a snapshot: it is regenerated by running the command, and nothing updates live. Lab rows are previous verification results, not the lab's state.
- Browser checks ran in one engine (Chromium 1255, headless) on one host. Firefox, WebKit and real screen readers were not tested.
- The Chromium build used by Playwright was already in the user cache. A fresh machine needs `playwright install chromium`, a download; without it the browser tests skip with a reason. `make check` does not depend on it.
- At 360 px wide tables scroll horizontally inside their region instead of reflowing into cards.
- The fonts are the host's Ubuntu families. Other machines fall back to their system sans, so screenshots elsewhere will differ in letterforms.
- No independent external review was done. The two review passes here are internal self-review (project rule).

## 9. Requalification

The source commit for this campaign is **`0ea8631`** on `day7/release`. Version stays `1.0.0rc1`; the final `1.0.0` comes only on owner approval.

**G7 run** (`scripts/g7_verify.sh` on the clean tree at `0ea8631`; record `docs/day7/g7_verification_2026-12-09_r3.txt`, new). Results: **15 PASS, 5 CONDITION, 0 FAIL.**

| Item | Result on `0ea8631` |
|---|---|
| Quality gate | `make check` executed 1148, passed 1148, failed 0, skipped 0 |
| A01 clean install | Two builds byte-identical. Wheel installs on CPython 3.12.16 and 3.14.4; the sdist installs. `docs/release/SHA256SUMS` rewritten: wheel `b9c69ca5…`, sdist `98250682…`, SBOM unchanged `1c51579b…` |
| A04 Docker lab | `lab down` / `lab up` from a clean state twice. 5 containers, database healthy, ports on 127.0.0.1 only |
| A05 / A06 experiment and fault regression | Whole catalogue re-run on this commit into a fresh root. 36/36 experiments PASS, including the LAMP stack EXP-034/035 over HTTPS. FLT-01, 02, 06, 07 and 10 PASS, each detected and recovered with no empty REC field. 0 stale |
| A08 resource limits | EXP-054: 10/10 assertions |
| A12 offline reports and evidence integrity | 13 tracked bundles and campaigns verify; a tampered copy is rejected. The browser suite (§4) confirms reports and overview make no request beyond the file itself |
| A02, A03, A07, A09, A10, A13, A14, A15, A17 | PASS |
| A16 quick start | CONDITION in the G7 run only because README changed after the first recorded re-run. Re-run from a fresh clone of `0ea8631`: **12/12 README commands exit 0**, README sha256 `44e6e8a0…`, identical to the committed README (`docs/day7/quickstart_rerun_2026-12-09_r3.txt`) |
| A11, A18 | CONDITION, unchanged: no independent review. **Both must be reviewed against this source revision (`0ea8631`)**, not the earlier `97f8e59` |
| A19, A20 | CONDITION, unchanged. Completed separately by the student |

**Further checks**
- The installed wheel was smoke-tested in a fresh venv (not the checkout): `fault FLT-07`, `coverage --html` and `report -o` all exit 0. The overview carries its hashed script and the report carries no script.

**Kept unchanged**
- `docs/day7/g7_verification_2026-12-09.txt` and `_r2.txt`, and `quickstart_rerun_2026-12-09.txt` and `_r2.txt`.
- The earlier 1103-test G7 run qualified `97f8e59` only. It does not qualify the frontend code.

**Not done:** no push, no tag, no publication.
