# Report design system

The rules behind the HTML pages: the overview, the run report and the campaign report. The stylesheet and tokens are in `src/linuxforge/evidence/theme.py`, the shared page shell and components in `src/linuxforge/evidence/layout.py`. Users should read [Dashboard and reports](dashboard.md) instead.

## 1. Principles

1. **Outcome first, proof beside it.** Status, reason and cleanup are at the top. Raw records are one click away.
2. **Only recorded values.** Missing data reads "Not recorded" or "Not applicable". It never looks like a success.
3. **Colour is never the only signal.** Every status has an icon and a word.
4. **Failure is louder than success.** Failed assertions and steps come first.
5. **No false completeness.** A failed or unverified recovery never shows the completed flow. Unverified cleanup never shows as passed. A checksum result is never worded as proof of origin.
6. **Static and offline.** One file, no external resource, no web font, no animation.

## 2. Security constraints

- A strict Content Security Policy on every page; `default-src 'none'`.
- Reports contain no script. The overview has one inline script for search and filters, allowed by its SHA-256 hash.
- Every value from a record passes through Jinja2 autoescape. The stylesheet is a constant and never contains recorded text. The only inline styles are numeric proportions.
- `tests/html_audit.py` parses the pages against an allowlist of tags and attributes.

## 3. Tokens

| Token | Value | Use |
|---|---|---|
| `bg` | `#0b1118` | Page ground |
| `side` | `#0e161f` | Navigation column |
| `surface` | `#121b25` | Panels and cards |
| `raised` | `#1a2633` | Table heads, tracks, hover |
| `line` | `#2a3746` | Borders |
| `text`, `dim` | `#e8eef5`, `#a0aebd` | Primary and secondary text |
| `accent` | `#7cacff` | Links, focus, measured marks |
| `nav` | `#234a8f` | Current navigation item |
| `pass` | `#5fdc8b` | Passed or verified |
| `warn` | `#f7c04a` | Error, timeout or stale |
| `fail` | `#ff8a80` | Failed |
| `muted` | `#bac5d1` | Blocked, skipped or planned |

Status colours have a dark tint for badges and are not used for decoration. `scripts/frontend_contrast.py` measures 32 colour pairs against WCAG 2.2 AA: 4.5:1 for text and 3:1 for marks and focus rings.

Text uses Ubuntu Sans and code values use Ubuntu Sans Mono, with system fallbacks. Printing switches to a light theme.

## 4. Layout

| Width | Behaviour |
|---|---|
| Above 80 rem | Navigation column, four summary cards, two-column panels |
| 62 to 80 rem | Cards and panels reduce their columns |
| 48 to 62 rem | Navigation moves to the top; panels stack |
| Below 48 rem | One column; the recovery flow becomes vertical |

The page never scrolls sideways. Wide tables scroll inside their own focusable region, and long IDs wrap.

## 5. Components

| Component | Rule |
|---|---|
| Summary card | One number, its denominator, and a meter that separates verified, stale, implemented and planned |
| Recovery flow | An ordered list built from the recorded phases; skipped or failed phases keep their place and are named |
| Phase rail | Segments proportional to recorded seconds; very short ones get a minimum width and the page says so |
| Trial chart | Inline SVG with title and description; warm-ups hollow, median and P95 labelled, the same numbers in a table |
| Downtime bars | Qualifying campaigns in the same unit only, each labelled with its value |
| Raw records | Native `details` elements, closed by default |
| Focus | A visible 2 px ring on every control, and a skip link |

## 6. Checks

`make test-browser` opens the pages from disk in Chromium at 360, 390, 768, 1280, 1440 and 1920 px. It checks overflow, keyboard order, focus, console messages, axe-core rules and behaviour without JavaScript. Firefox, WebKit and screen readers have not been tested.

The first version of this design and its measurements are kept in the [2026-12-09 frontend record](history/frontend/FRONTEND_REPORT.md).
