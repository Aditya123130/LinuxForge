# Personal acceptance instructions (A19 and A20)

**For:** the student and presenter (the owner).
**What this is:** what you must inspect, do and authorize yourself. Nothing here answers an acceptance question for you.
**Status:** A19 and A20 stay CONDITION until you have done it.

## The requirements (`FINAL_ACCEPTANCE_MATRIX.csv`; `ACCEPTANCE_CRITERIA.md` §4; MDP p.21)

| Gate | Criterion | Verification method | Related requirement |
|---|---|---|---|
| A19 | Academic report | ~25–30 pages, prescribed sections, real outputs (MDP p.21) | REL-12 |
| A20 | Live demo rehearsal | 5–8 min rehearsal record (MDP p.21) | REL-14: doctor, FS+Bash, HTTPS+DB, owned fault, restoration, HTML report, benchmark, coverage |

A19 and A20 are academic deliverables, not release blockers (`ACCEPTANCE_CRITERIA.md` §4). Completing them changes documents only, so no code requalification is needed (§3).

## A19: academic report (`docs/report/LinuxForge_Academic_Report.md`)

### 1. Check the prescribed sections yourself

Open MDP p.21, your local governing PDF, and compare its list of required sections with the report's contents (lines 65-82 of the report). The engineering agent could not render the PDF on this host for this check. Do not rely on its claim that the structure matches.

### 2. Complete what only you can write

| Report location | What to do |
|---|---|
| Title table, lines 11-15 | Name and roll number, programme/semester, institution/department, guide, academic year |
| Line 16 | It says `1.0.0rc1`. Decide whether to state `1.0.0` |
| Certificate (line 20) | Insert the institution's certificate page. It must be signed by the real people, never invented |
| Declaration of authorship and AI assistance (line 26) | Adapt it to your institution's academic-integrity policy. It must stay true: all code, tests and documents were produced by Claude Code under your direction, and no independent human review has taken place yet |
| Acknowledgements (line 34) | Write them |

### 3. Decide whether to update the figures to 1.0.0

The report carries release-candidate figures. If you update them, use only these recorded values:

| Report location | Now | 1.0.0 value | Source |
|---|---|---|---|
| Abstract (line 55), §1.2 O7, §7.1 (line 475), §10 | 1103 tests; 95.90% line / 90.07% branch | 1,196 tests; 95.80% line / 90.45% branch | `docs/release/final/g7_verification_1.0.0_2026-12-09_r3.txt`, `coverage_1.0.0_2026-12-09_r3.txt` |
| Defects (§7.2, §9.4) | Release-candidate counts | 60 defects, all CLOSED; 6 High | `DEFECT_CLOSURE_MATRIX.csv`, `FINAL_DEFECT_STATUS.md` |
| §9.4, review (line 605) | "No independent review … A18 (a separate review) is met under the student's decision A10 only in that sense" | "No independent review" is still true. **But A18 is now CONDITION**, awaiting an independent human review (Option B), so "is met" is outdated. A separate AI-assisted review also found LF-REV-001..004, all corrected | `FINAL_ACCEPTANCE_MATRIX.csv`, `FINAL_REVIEW_FINDINGS_CLOSURE.md` |
| §9.4, screenshots (line 608) | "No screenshots" | Outdated: 1.0.0 screenshots of the overview and a run report, at 360 and 1280 px, now exist | `docs/release/final/screenshots/` |

### 4. Spot-check "real outputs"

Pick at least three numbers in the report and confirm each against its record or by running it:

```bash
.venv/bin/linuxforge coverage
```
Expected: 36 of 60 experiments and 5 of 10 faults verified on this host.

```bash
.venv/bin/linuxforge run EXP-001
```
Expected: PASS and an `evidence:` path.

```bash
.venv/bin/linuxforge verify-evidence <that path>
```
Expected: `OK … files match SHA256SUMS`.

### 5. Render and count the pages

Render with your institution's template; this is your toolchain choice. `pandoc` is not installed on this host, and installing a system package is your decision.

**A quick local measurement** that installs nothing uses `markdown-it-py` and the Playwright Chromium that are already present:

```bash
cat > /tmp/render_report.py <<'EOF'
import sys
from pathlib import Path
from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright
html = MarkdownIt("commonmark").enable("table").render(Path(sys.argv[1]).read_text(encoding="utf-8"))
css = "body{font:11pt/1.5 serif}table{border-collapse:collapse}td,th{border:1px solid #999;padding:2px 4px;font-size:9pt}pre{font-size:8.5pt;white-space:pre-wrap}"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); pg.set_content(f"<!doctype html><meta charset=utf-8><style>{css}</style>{html}")
    pg.pdf(path=sys.argv[2], format="A4", margin={"top": "25mm", "bottom": "25mm", "left": "25mm", "right": "20mm"}); b.close()
EOF
```

```bash
.venv/bin/python /tmp/render_report.py docs/report/LinuxForge_Academic_Report.md /tmp/report.pdf
```

**Reference result.** On 2026-12-09 this rendered the current report to **22 A4 pages** at 11 pt. That is below the ~25–30 the criterion asks for. Two caveats apply to that render:
- the Mermaid diagram (line 240) appears as code;
- the SVG chart (line 530) is not embedded.

The page count must be measured on your final, completed rendering. The certificate, the institutional front matter and the diagrams will add pages.

### 6. Record it

Commit the completed report, and the PDF if you want it tracked. Tell the engineer (or record it yourself) the page count and that the sections were checked. Then mark A19 in `FINAL_ACCEPTANCE_MATRIX.csv` and `RELEASE_ACCEPTANCE.md`. Only you can declare A19 met.

## A20: narrated live demo rehearsal, 5–8 minutes

### 1. Prepare (once)

```bash
make install
```

```bash
make lab-images
```

```bash
docker context show
```
Expected: `rootless`.

### 2. Optional dry run

The same sequence without narration:

```bash
bash scripts/demo.sh > /tmp/demo_dry_run.txt; tail -3 /tmp/demo_dry_run.txt
```
Expected: `DEMO RESULT: every step exit 0`.

The earlier scripted run (`docs/day7/demo_rehearsal_2026-12-09.txt`) took 36 s of command time. **It is not the A20 record.**

### 3. Perform the rehearsal yourself

Follow `docs/day7/DEMO_RUNBOOK.md`, speaking to each step, with a timer running:

| # | Command | Expected outcome |
|---|---|---|
| 1 | `.venv/bin/linuxforge doctor` | Capability table; `docker_rootless available` |
| 2 | `.venv/bin/linuxforge run --suite filesystem`, then `--suite bash` | All PASS; `cleanup verified: True` |
| 3 | `.venv/bin/linuxforge lab up`, then `run EXP-034`, `run EXP-035` | Lab URLs on 127.0.0.1; both PASS |
| 4 | `.venv/bin/linuxforge fault FLT-01`, then `fault FLT-02` | Both PASS, with detection and restoration timings |
| 5 | `.venv/bin/linuxforge report <FLT-01 bundle> -o report.html`, then `verify-evidence <bundle>` | Report written; `OK … match SHA256SUMS` |
| 6 | `.venv/bin/linuxforge benchmark BENCH-02 --warmups 3 --repeat 5` | Completes. Say it is **not qualifying by design**; the qualifying campaigns are in `docs/day5/benchmarks/` |
| 7 | `.venv/bin/linuxforge coverage` | 36/60 experiments and 5/10 faults verified |
| 8 | `.venv/bin/linuxforge lab down` | `verified clean: True` |

If the lab cannot start, use the runbook's fallback and say so. Never present a recording as live.

### 4. Make the rehearsal record

The criterion asks for a "rehearsal record". Choose a form your examiner accepts:
- a screen or video recording;
- a terminal recording (`script -t`) with your written timing notes.

Whichever you choose, the record should state:
- the date;
- the total duration, which must be within 5–8 minutes;
- the steps completed;
- any deviation or failure.

Keep it as, for example, `docs/day7/demo_rehearsal_presenter_<date>.md`. Check any committed record for your user name, host name and IP addresses before committing it; the repository rules require redaction.

### 5. Record it

Commit the record, then mark A20 yourself.

## After either change

Confirm that only documents changed relative to the qualified implementation:

```bash
git diff --stat a4366b7 HEAD -- src tests scripts laboratories experiments pyproject.toml requirements.lock Makefile .github
```
Expected: no output. If anything is printed, code changed and G7 must be re-run before release.
