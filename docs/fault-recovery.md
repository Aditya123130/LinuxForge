# Fault recovery

A fault scenario breaks something LinuxForge owns, proves that it is broken, repairs it and proves that it works again.

| Scenario | Fault | Verified by | Needs |
|---|---|---|---|
| FLT-01 | Stop the lab web service | HTTPS health check | `linuxforge lab up` |
| FLT-02 | Terminate an owned process | The replacement responds | Nothing extra |
| FLT-06 | Change a file's permissions | Expected access restored | Nothing extra |
| FLT-07 | Modify a file | Original SHA-256 restored | Nothing extra |
| FLT-10 | Stop an owned container | The service works again | `make lab-image` |

FLT-03, 04, 05, 08 and 09 are planned and not implemented in 1.0.

```bash
.venv/bin/linuxforge fault --list
.venv/bin/linuxforge fault FLT-07 --dry-run
.venv/bin/linuxforge fault FLT-07
```

## Phases

| Phase | Question it answers |
|---|---|
| Baseline | Was the target healthy before the fault? |
| Fault injected, then confirmed | Is it really broken? |
| Detection | Did the health probe notice? |
| Restoration | Was a repair applied, within the allowed attempts? |
| Verification | Is the target healthy again? |
| Cleanup | Was everything the run created removed? |

The report draws these phases from `recovery.json`. Outage is detection plus restoration; its precision is limited by the probe's polling interval, which the report states.

## What counts as recovered

- A fault that was not confirmed cannot lead to a pass.
- A recovery that was not verified is `FAIL`, even if the repair command succeeded.
- Cleanup that could not be verified is `FAIL`, even if the recovery worked.

Faults only target run-owned files and processes or labelled LinuxForge containers. See the [safety boundaries](safety-boundaries.md). The engine is described in the [architecture](architecture.md).
