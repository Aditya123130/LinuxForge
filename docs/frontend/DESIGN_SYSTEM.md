# LinuxForge 1.0: frontend design system ("evidence console")

This design system follows Anthropic's official `frontend-design` skill (plugin `frontend-design` v1.1.1). The skill was installed with local scope and its `SKILL.md` was read from the installed plugin. It could not be invoked through the session's Skill tool, because that session's skill list was fixed before the install.

The skill sets the method:
1. Ground the design in the subject.
2. Write a compact token plan.
3. Review the plan against templated defaults and revise it.
4. Build.
5. Critique the result from screenshots.

The browser checks are separate engineering work (§8), not something the skill did.

## 1. What exists, and what this covers

The user-facing surfaces were inventoried on 2026-12-09:

| Surface | Before | In this redesign |
|---|---|---|
| Run report (`report.html` in every evidence bundle; `linuxforge report BUNDLE`) | One flat, light/dark table page; overflows at 360 and 768 px | **Redesigned**: verdict, facts, phase rail, recovery timeline, failures first, collapsible raw records |
| Benchmark campaign report (`report.html` in a campaign; `linuxforge report CAMPAIGN`) | Tables only; no chart; overflows at 360 px | **Redesigned**: headline metric, per-trial chart from `trials.csv`, consistent number display |
| Overview and catalogue | None. Only the terminal output of `linuxforge coverage`, `list` and `doctor` | **New output format of an existing command**: `linuxforge coverage --html FILE`. A static, offline page built from the same data `coverage --json` returns, plus the verified bundles' own records |
| Lab Experiment Registry (PHP) | A JSON API used as a lab *test fixture*; EXP-034/035 and FLT-01 assert its exact responses | **Unchanged on purpose**: it has no UI, and changing it would change the system under test |
| Terminal output (Rich) | Tables | Unchanged (outside this pass) |

These guardrails come from the brief:
- No server and no new endpoint.
- No browser-side command execution, and no Docker control from a page.
- Historical bundles are never rewritten. Their `report.html` is covered by `SHA256SUMS`, and `linuxforge report BUNDLE -o FILE` renders the new view of any old bundle without touching it.

## 2. Subject, audience, primary job

- **Subject.** Evidence that a Linux operation, fault or recovery happened as claimed, on one host, at one time.
- **Audience.** A student presenting the work, an examiner checking it, and an engineer reading a failure.
- **Primary job of every page.** Answer three questions, in this order:
  1. Did it pass?
  2. What was checked, and what happened over time?
  3. Can I trust this record?

  The third question is answered by checksums, cleanup and source revision.

The most characteristic thing in this subject's world is **time on a rail**:
- the lifecycle phases of a run;
- the fault, detection, restoration and verification sequence of a recovery;
- thirty trials laid side by side.

That becomes the one memorable element, the **phase rail**. Everything around it stays quiet.

## 3. Tokens

### Colour (dark identity; a light override for print)

| Name | Hex | Role |
|---|---|---|
| Basalt | `#15191e` | Page ground. A blue-graphite, not a tinted near-black |
| Shale | `#1c2128` | Raised surfaces: header band, table heads, `details` bodies |
| Seam | `#2e353e` | Rules and borders, one weight only (1 px) |
| Chalk | `#e8e4da` | Primary text. Slightly warm, like a printout under console light |
| Ash | `#a3abb5` | Secondary text, axis labels |
| Iris | `#9db0ff` | The single accent: the phase rail's measured segments, chart marks, links, focus ring |

**Status palette.** Status is always shown with an icon and the word, never colour alone. Colours are reserved for status and never reused for decoration.

| Status | Text | Tint | Icon |
|---|---|---|---|
| PASS | `#6fd39a` | `#16301f` | ✓ |
| FAIL | `#ff8b80` | `#3a1a1a` | ✕ |
| ERROR, TIMEOUT | `#f2ae66` | `#36260f` | ! |
| BLOCKED, SKIP | `#c0c5cd` | `#272c33` | – |

Contrast was measured with `scripts/frontend_contrast.py`. Every text pair reaches **WCAG 2.2 AA (4.5:1)** on Basalt and on its own tint; the record is §8.

### Type

- **Ubuntu Sans** (fallbacks: Segoe UI, Noto Sans, system-ui) for all prose and labels.
- **Ubuntu Sans Mono** (fallbacks: Cascadia Mono, DejaVu Sans Mono, ui-monospace) only for values that *are* code: IDs, hashes, operation names, commands, logs.

This is one superfamily used in two clearly distinct roles. Ubuntu is the verified host's own typeface. Pages are offline and load no web fonts, so other machines fall back to their system sans.

**Scale** (a classic typographic scale, 1 rem = 16 px):

| Role | Size | Notes |
|---|---|---|
| Small and labels | 12 | |
| Body and table | 14 | |
| Lead | 16 | |
| Section | 21 | |
| Title | 28 | |
| Record ID | 40 | Mono, tabular, tight tracking: the record's name *is* its ID |

- Sentence case everywhere: no all-caps labels, no eyebrows.
- Numbers use `font-variant-numeric: tabular-nums` and are right-aligned.

### Space and shape

- **Spacing:** a 4 px base; steps are 4, 8, 12, 16, 24, 32, 48.
- **Radius:** 4 px on badges and inputs only. Panels are not rounded cards: sections are separated by space and a single Seam rule.
- **Measure:** prose capped at 72ch; the page at 75 rem; tables may use the full width.

## 4. Layouts (left-aligned, single column; tables scroll inside their own focusable region)

**Run report:**
```
 LinuxForge              Run report                    linuxforge 1.0.0   
 ─────────────────────────────────────────────────────────────────────────
 FLT-01                                     ← record ID, 40 px mono
 Stop test web service, HTTPS health restored
 ✓ PASS   all mandatory assertions passed and cleanup was verified
 ┌ facts (dl, wraps to 2 columns on mobile) ───────────────────────────┐
 │ Assertions 8 of 8 passed · Cleanup verified · Duration 4.09 s ...    │ (dl items, not a dotted string)
 └──────────────────────────────────────────────────────────────────────┘
 Recovery   one-sentence headline (complete / restored but cleanup unverified / not complete)
 |▌|████████████████|▏|██████████████████████████████████████|▌|·····|  ← proportional to recorded seconds
 ol: phase name · exact duration · recorded outcome and start offset (outage phases hatched, failed ones red)
 facts: detected · recovered · attempts x of max · outage (detection + restoration) · health probe
 Run timeline (every run: a thinner rail from result.json lifecycle timestamps, in recorded order)
 Assertions (failed rows first, marked ✕ and tinted)
 Steps
 ▸ Metrics   ▸ Environment   ▸ Definition   ▸ stdout.log   ▸ stderr.log   (details, closed)
 Integrity note: SHA256SUMS + verify-evidence; source commit, dirty flag
```

**Campaign report:**
```
 BENCH-04
 Apache recovery
 ✓ PASS  all 30 measured trials PASS; qualifying campaign
 Downtime  median 2,170.7 ms   P95 2,363.8 ms   range 1,953.0–2,364.0 ms   n = 30
 [trial chart: x = run order; warm-ups hollow, left of a divider; measured filled; trials not PASS in the FAIL
  colour; median (solid) and P95 (dashed) labelled directly; y axis in the unit, its origin disclosed if not 0]
 Summary table (measured PASS trials only)  ▸ Method  ▸ Environment  ▸ Limitations
```

**Overview (`coverage --html`):**
```
 Verification overview                    snapshot of recorded evidence in <root>, generated <UTC time>
 facts: experiments verified here n of 60 · faults n of 10 · stale · recorded runs by status ·
        evidence integrity (verified of total) · benchmark campaigns          (illustrative layout, not data)
 Needs attention (only if present): latest run of an item not PASS; evidence scan problems
 Catalogue  [Search ____________]  State: (All)(Verified)(Not verified)(Planned)   Kind ▾  Class ▾
 table: ID · title · class · backend · state (+ stale reason) · latest verified run (link) · syllabus
 Recovery   one mini phase rail per verified fault scenario, from its own recovery.json
 Benchmarks verified campaigns in this evidence root: headline metric, n, median, P95, range
 Lab        last verified results of lab-backed items, labelled as a snapshot; live state: linuxforge lab status
```

**Breakpoints:**
- below 40 rem, facts become two columns and filters wrap;
- tables never widen the page: each scrolls inside a focusable `role=region` with a label;
- at 120 rem and above, the page stays at its 75 rem measure.

## 5. Components

| Component | Spec |
|---|---|
| Header band | Product name, page kind, tool version; Shale band, 1 px Seam bottom |
| Status badge | Icon + word + tint; `role` is text (status is read as "PASS", not colour) |
| Facts | `<dl>` grid; label in Ash 12 px, value in Chalk 14–16 px; no dotted meta strings |
| Phase rail | `<ol>` of phases (a real sequence, so it is ordered); each segment's width is proportional to its recorded seconds, with a minimum visible width marked as "not to scale" when used; failed or missing phases use the status colour **and** the word. A run whose recovery or cleanup failed can never show the completed rail |
| Table | Real `<th scope>`; captions; sticky head inside the scroll region; failures sorted first |
| Details | Native `<details>` for raw records: no script needed; open state visible; keyboard operable |
| Chart | Inline SVG drawn from the records: `role="img"`, a `<title>` and `<desc>` summarising the numbers, plus the table as the accessible equivalent; one hue (Iris); reference lines labelled directly |
| Filters (overview only) | Labelled search input and radio/select controls in one row above the table; script is progressive enhancement (without it, the full table shows) |
| Empty and error states | Say what is missing and what produces it ("No benchmark campaigns in this evidence root. Run `linuxforge benchmark BENCH-01`."); corrupt records are shown as missing, never guessed |
| Focus | 2 px Iris outline, 2 px offset, on every interactive element. The segmented control's labels use an inset ring instead: Iris on an unselected segment, Basalt on the selected (Iris) one, so focus is never Iris-on-Iris |
| Motion | None by default. The only motion is `details` opening (native). `prefers-reduced-motion` is respected anyway |

## 6. Principles

1. **The verdict first, the proof next to it.** Status, what was checked and cleanup sit at the top; raw records are one click away, never deleted.
2. **Time is drawn to scale from recorded numbers.** No invented values. Where a phase is too short to see, it gets a minimum width and the page says so.
3. **Failure is louder than success.** A FAIL or ERROR page leads with the failing assertions and steps; colour is always doubled by a word and an icon.
4. **Quiet structure.** One rule weight, no shadows, no gradients, no rounded cards: space carries the grouping.
5. **Static and offline.** One file, no external resources, a strict CSP. Run and campaign reports carry **no script at all**. The overview carries one inline script, allowed by its SHA-256 hash in the CSP.

## 7. Plan review against the defaults (the skill's second pass)

| Draft choice | Reads as a default? | Revision |
|---|---|---|
| Near-black `#111` ground with one bright green accent | Yes (skill trait 2) | Blue-graphite Basalt ground; a soft periwinkle Iris accent; green is reserved for PASS only |
| KPI row of identical rounded cards with big numbers | Yes (trait 4, "big number with small label") | A `<dl>` facts row on the page ground; the record ID is the typographic hero, not a number |
| Small monospace labels for metadata | Yes (trait 5) | Labels in sans; mono only for values that are code |
| `ALL-CAPS` section eyebrows, "A · B · C" meta lines | Yes (trait 5) | Sentence-case headings; facts as definition list items |
| Fade-in of each section | Yes (generic motion) | No load motion |
| Recovery as a table of timings sorted by name | It hid the sequence | The phase rail in recorded order, with the table kept as the exact numbers |

## 8. Verification

See `docs/frontend/FRONTEND_REPORT.md` for:
- contrast measurements;
- browser screenshots at 360, 768, 1280 and 1920 px;
- axe-core results;
- keyboard tests;
- before-and-after comparisons.
