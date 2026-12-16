# CLI reference

Every command has `--help`. Commands that print results accept `--json`, except `report`, which has `--format json`.

| Command | What it does |
|---|---|
| `linuxforge doctor` | Read-only capability check of this machine |
| `linuxforge list` | The 60-item experiment plan and what is implemented |
| `linuxforge inspect EXP-001` | Validate and describe one experiment without running it |
| `linuxforge run EXP-001` | Run one experiment and write evidence |
| `linuxforge run --suite filesystem` | Run a named suite |
| `linuxforge run --all` | Run every implemented experiment |
| `linuxforge fault FLT-07` | Inject a fault, detect it, recover and verify |
| `linuxforge fault --list` | The fault plan and what is implemented |
| `linuxforge benchmark BENCH-03` | Run a benchmark campaign (3 warm-ups, 30 measured trials) |
| `linuxforge benchmark --list` | The benchmark plan |
| `linuxforge verify-evidence PATH` | Check a bundle or campaign against its checksums |
| `linuxforge report PATH -o report.html` | Verify a bundle or campaign, then render its HTML report |
| `linuxforge coverage` | Planned, implemented and verified counts for this evidence directory |
| `linuxforge coverage --html overview.html` | The same as an offline dashboard |
| `linuxforge history` | Recent runs from the local history database |
| `linuxforge lab up`, `lab status`, `lab down` | Manage the rootless Docker lab |
| `linuxforge cleanup` | Remove leftovers that LinuxForge owns |

## Common options

| Option | Commands | Meaning |
|---|---|---|
| `--evidence-dir PATH` | `run`, `fault`, `benchmark`, `coverage`, `doctor` | Evidence root, default `./evidence` |
| `--dry-run` | `run`, `fault` | Validate and check capabilities; execute nothing |
| `--dry-run` | `cleanup` | Report what would be removed |
| `--no-docker` | `doctor`, `cleanup` | Leave Docker alone |
| `--repeat N`, `--warmups N` | `benchmark` | Trial counts. Only 30 measured trials and 3 warm-ups qualify |
| `--experiment`, `--status`, `--suite-run`, `--limit` | `history` | Filter the rows |
| `--syllabus` | `coverage` | Show the table per syllabus topic |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success; a run ended `PASS`, or a dry run completed |
| 1 | `FAIL`: an assertion, recovery or cleanup check did not pass, or evidence is invalid |
| 2 | Wrong arguments, unknown or unimplemented ID, or an invalid definition |
| 3 | `ERROR`: the run could not complete |
| 4 | `TIMEOUT` |
| 5 | `BLOCKED`: a required capability is missing, or a safety rule refused the run |
| 6 | `SKIP` |
| 130 | Interrupted |

`BLOCKED`, `SKIP` and `TIMEOUT` are never counted as a pass.
