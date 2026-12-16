# LinuxForge 1.0: live demo runbook (5-8 minutes, MDP p.21)

**Before the session**, do these once; no network is needed afterwards:
- `make install`;
- `make lab-images`;
- confirm that `docker context show` prints `rootless`.

**Rehearsal record.** The command sequence is `scripts/demo.sh`. Its scripted rehearsal is `docs/history/day7/demo_rehearsal_2026-12-09.txt`: every step exited 0 and took 36 s of command time. That run proves the sequence works offline on this host. **It is not a timed, narrated rehearsal by a presenter.** That rehearsal is the presenter's to do and record (A20).

| # | Minute | Command | What to say (and what not to claim) |
|---|---|---|---|
| 1 | 0:00-0:45 | `linuxforge doctor` | Read-only discovery: OS, kernel, cgroup v2, rootless Docker, the 17 native programs, package manager. It never installs anything or escalates privileges. |
| 2 | 0:45-1:45 | `linuxforge run --suite filesystem`, then `--suite bash` | YAML experiments bound to registered Python operations, not shell. Everything happens in an owned 0700 workspace that is removed and verified afterwards. Point at `cleanup verified: True`. |
| 3 | 1:45-3:00 | `linuxforge lab up`, then `run EXP-034`, `run EXP-035` | A rootless Compose lab with ports on 127.0.0.1 only. HTTPS against a local CA with hostname verification. The database answers through the web tier. |
| 4 | 3:00-4:30 | `linuxforge fault FLT-01`, then `fault FLT-02` | Inject a fault into a resource LinuxForge owns, confirm it, detect it, restore, verify HTTPS again. Confirmation, detection, restoration and cleanup are timed separately. A recovery that is not verified is FAIL, never PASS. |
| 5 | 4:30-5:30 | `linuxforge report <bundle> -o report.html`, then `verify-evidence <bundle>` | Show the offline report (no scripts, strict CSP). SHA256SUMS proves the bundle was not modified, not who wrote it. |
| 6 | 5:30-6:30 | `linuxforge benchmark BENCH-02 --warmups 3 --repeat 5`, then the tracked campaigns (`docs/evidence/benchmarks/INDEX.md`, `docs/history/day7/benchmark_downtime.svg`) | The live run has 5 trials and is **not qualifying by design**. The qualifying campaigns are 3 warm-ups + 30 trials with raw CSV, on this host only. |
| 7 | 6:30-7:15 | `linuxforge coverage` | 36 of 60 experiments and 5 of 10 faults are verified here. Case studies and guided demonstrations are never counted as verified. |
| 8 | 7:15-7:45 | `linuxforge lab down` | No LinuxForge container left. Close with the limitations (`docs/limitations.md`). |

**Fallback if the lab cannot start:**
1. Skip steps 3-4.
2. Run `linuxforge fault FLT-02` (a native process fault) instead.
3. Say so plainly. Do not present a recording as live.
