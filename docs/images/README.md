# Screenshots

Captures of LinuxForge 1.0.0 pages, cropped where noted and not otherwise edited, made on 2026-12-16 from commit `b73992d` with a clean working tree.

| Image | Page | Size |
|---|---|---|
| `dashboard-overview.png` | Overview, first screen | 1440 × 900 |
| `recovery-report.png` | FLT-01 run report, Recovery section | 1280 px viewport |
| `coverage-overview.png` | Overview, Coverage section | 1280 px viewport |

## Data

- **Runs:** all 36 implemented experiments (`linuxforge run --all`) and the five fault scenarios, run once for these images with the rootless Docker lab up. All 41 passed. The FLT-01 run ID is `20261216T131922Z-d6d4f8d7`.
- **Benchmarks:** the seven tracked campaigns of 2026-12-08 from [docs/evidence/benchmarks](../evidence/benchmarks/INDEX.md), copied unchanged. They were not measured again.
- All 48 records passed `linuxforge verify-evidence` before the pages were rendered.

## How to make them again

1. Run the experiments and faults with `--evidence-dir` set to an empty directory, and copy the campaigns into its `benchmarks` directory.
2. Render with `linuxforge coverage --html` and `linuxforge report`.
3. Capture the HTML files in headless Chromium with Playwright at the widths above.

Timings and run IDs will differ. Check that no user name, host name or home path is visible before you commit an image.
