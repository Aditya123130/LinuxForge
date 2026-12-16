# Dashboard and reports

LinuxForge writes three kinds of HTML page. Each is a single file that opens from disk, with no server, network access or external assets.

| Page | Command |
|---|---|
| Overview of an evidence directory | `linuxforge coverage --html overview.html` |
| Report of one run or fault | `linuxforge report PATH -o report.html` |
| Report of one benchmark campaign | `linuxforge report PATH -o campaign.html` |

![Verification overview with summary cards, recovery phases and recent records](images/dashboard-overview.png)

## Overview

A snapshot of the evidence directory at the moment you ran the command, not a live view. Every record is verified first.

| Term | Meaning |
|---|---|
| Verified here | An intact `PASS` record from this LinuxForge version exists in this directory |
| Stale | The newest passing record comes from another version |
| Implemented | A valid definition exists. This is not evidence that it works on your machine |
| Planned | Part of the fixed 1.0 plan, not implemented |

Denominators are the fixed plan: 60 experiments and 10 fault scenarios. Records that fail verification are listed as problems and never counted. Search and filters use one small inline script; without JavaScript, the page shows the full catalogue.

![Coverage by category with planned, implemented and verified counts](images/coverage-overview.png)

## Run report

The report starts with the outcome and its reason, followed by the recovery phases, assertions (failures first), steps, cleanup and raw records.

![Recovery section of a fault scenario report, with each measured phase](images/recovery-report.png)

- A value that was not recorded is shown as "Not recorded" or "Not applicable", never as a success.
- `linuxforge report` verifies the bundle before rendering and says so on the page. The `report.html` inside a bundle cannot check itself, so it says "Not checked here".
- Checksums show that files are unchanged. They do not show who produced them.
- A record from another version is labelled as historical. Old bundles keep the report they were written with; `linuxforge report` renders the current design without changing them.

Reports contain no scripts, and every recorded value is escaped. The rules behind the design are in the [design system](design-system.md).

## About the screenshots

The images show real LinuxForge output, described in [images/README.md](images/README.md).
