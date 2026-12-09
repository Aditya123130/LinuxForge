# 1.0.0 screenshots (2026-12-09)

These are rendered by LinuxForge 1.0.0 from evidence recorded by 1.0.0. Source: commit `2145a83`, clean tree.

## How they were made

1. In a fresh `mktemp -d` evidence root, run:
   - `linuxforge fault FLT-07`
   - `linuxforge run EXP-009`
2. Render the pages:
   - `linuxforge report <FLT-07 bundle> -o run_FLT-07.html`
   - `linuxforge coverage --html overview.html`
3. Shoot them full page with Playwright Chromium at 360 and 1280 px wide (viewport height 900).

## Checks

- At both widths, `scrollWidth` equalled the viewport width, so there was no horizontal overflow.
- The HTML contains no user or host name.

## Scope

- This is one small set, to show the release version. The frontend code is the redesign of `0ea8631`; only the version string and the FIN-DEF-003 root redaction changed since.
- The full before/after set at four widths (360, 768, 1280, 1920) is in `docs/frontend/screenshots/`. It was taken on the release candidate and is left unchanged.
- The browser tests at all four widths run in `make check`.
