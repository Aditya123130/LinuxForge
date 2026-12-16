#!/usr/bin/env python3
"""LinuxForge Phase 0 matrix builder (stdlib only).

Single source of truth for:
  docs/traceability/REQUIREMENTS_MATRIX.csv            (machine-readable, every requirement)
  docs/traceability/SYLLABUS_TRACEABILITY_MATRIX.csv   (machine-readable, every syllabus topic)
and the generated table sections inside docs/traceability/REQUIREMENTS_MATRIX.md and
docs/traceability/SYLLABUS_TRACEABILITY_MATRIX.md (between <!-- BEGIN GENERATED:x --> markers).

Usage (from repository root):
  python3 scripts/build_matrices.py           # validate + write
  python3 scripts/build_matrices.py --check   # validate + fail if files are stale

Validation enforces the master-plan counts (12 subsystems, 60 experiments,
18 VM-dependent experiments, 25 scripts, 10 faults, 8 benchmarks, 20 acceptance
gates, 7 daily gates, 6 units, 13 practicals), unique IDs, closed vocabularies
and that every cross-reference resolves.

Sources: MDP = LinuxForge_1.0_Master_Development_Plan-1.pdf (page = PDF page)
         SYL = Skill Lab - Linux.pdf (page = PDF page; printed page = PDF page + 139)
"""
from __future__ import annotations

import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PRIORITY = {"MIN", "TGT", "STR"}
ENV = {"A", "B", "C", "D", "E", "-"}
COVERAGE = {"IMPL", "DEMO", "CASE", "DOC", "PROC"}
STATUS = {"NOT_STARTED", "IN_PROGRESS", "IMPLEMENTED", "VERIFIED", "DEMONSTRATED",
          "DOCUMENTED", "BLOCKED", "NOT_COVERED", "DONE"}
TRACE_COV = {"IMPL", "DEMO", "CASE", "BLOCKED", "NOT COVERED", "REF"}

REQ_FIELDS = ["req_id", "category", "subsystem", "title", "source", "priority", "env_class",
              "coverage_planned", "planned_day", "verification", "status", "evidence", "notes"]

reqs: list[dict[str, str]] = []


def R(rid, cat, sub, title, src, pri, env, cov, day, ver, status="NOT_STARTED", evidence="", notes=""):
    reqs.append(dict(req_id=rid, category=cat, subsystem=sub, title=title, source=src, priority=pri,
                     env_class=env, coverage_planned=cov, planned_day=day, verification=ver,
                     status=status, evidence=evidence, notes=notes.strip()))


# ---------------------------------------------------------------- subsystems (12)
SUBS = [
    ("S01", "Core orchestration", "CORE-001..020", "MDP p.5", "D1"),
    ("S02", "System inspection", "SYS-001..015", "MDP p.5", "D2"),
    ("S03", "Filesystem and storage", "FS-001..021", "MDP p.5", "D2"),
    ("S04", "Networking", "NET-001..018", "MDP p.6", "D3"),
    ("S05", "Service catalogue", "SVC-01..11", "MDP p.6", "D3"),
    ("S06", "Bash script catalogue", "SCR-01..25", "MDP p.7", "D2"),
    ("S07", "Security validation", "SEC-001..020", "MDP p.7", "D4"),
    ("S08", "Fault injection", "FLT-01..10", "MDP p.8", "D4"),
    ("S09", "Recovery contract", "REC-001..012", "MDP p.8", "D4"),
    ("S10", "Virtualization, cloud and IoT", "ADV-01..12", "MDP p.9", "D5"),
    ("S11", "Benchmark methodology", "BENCH-01..08, BM-01..10", "MDP p.10", "D5"),
    ("S12", "Evidence contract", "EVD-001..015", "MDP p.10", "D1"),
]
for sid, name, scope, src, day in SUBS:
    note = "S10 label inferred: MDP section 08 carries no S-number; S08/S09 and S11/S12 are explicit." if sid == "S10" else ""
    R(f"SUB-{sid}", "Subsystem", sid, f"{name} ({scope})", src, "MIN", "-", "IMPL", day,
      "All child requirements traced; subsystem has tests", notes=note)

# ---------------------------------------------------------------- CORE (20)
CORE = [
    ("YAML loading with safe loader", "D1"), ("Schema validation rejecting unknown fields", "D1"),
    ("OS discovery", "D1"), ("Package discovery", "D2"), ("Backend detection", "D1"),
    ("Registered operation handlers only", "D1"), ("Monotonic timeouts", "D1"),
    ("Bounded stdout/stderr capture", "D1"), ("Assertion engine", "D1"), ("Unique run IDs", "D1"),
    ("Interrupt (SIGINT/SIGTERM) handling", "D1"), ("Cleanup runs after errors and interrupts", "D1"),
    ("Status classification PASS/FAIL/ERROR/TIMEOUT/BLOCKED/SKIP", "D1"), ("Dry run never mutates", "D1"),
    ("Run history (SQLite)", "D2"), ("Suite selection", "D2"), ("Unknown operation rejection", "D1"),
    ("Privilege detection", "D1"), ("Host protection guards", "D1"), ("Run summaries", "D1"),
]
for i, (t, d) in enumerate(CORE, 1):
    R(f"CORE-{i:03d}", "Core", "S01", t, "MDP p.4-5,13", "MIN", "-", "IMPL", d, "Unit + negative tests")

# ---------------------------------------------------------------- SYS (15)
SYS = [
    ("/etc/os-release inspection", "A"), ("uname kernel/architecture", "A"), ("lscpu CPU inspection", "A"),
    ("/proc/meminfo inspection", "A"), ("free memory summary", "A"), ("ps process listing", "A"),
    ("nice/renice on owned process", "A"), ("Owned process termination", "A"), ("jobs/fg/bg job control", "A"),
    ("uptime", "A"), ("lsusb/lspci/lsblk device discovery", "A"), ("env/printenv", "A"),
    ("dpkg/rpm package query", "A"), ("apt/dnf read-only query", "A"), ("who/w and journalctl", "A"),
]
SYS_NOTES = {7: "Unprivileged users may only lower priority (raise nice value).",
             11: "lsusb/lspci absent on WSL host; use /sys or Docker image; WSL exposes virtual devices only.",
             13: "rpm/dnf verified only in Rocky/Fedora container or VM (class C fallback).",
             14: "rpm/dnf verified only in Rocky/Fedora container or VM (class C fallback)."}
for i, (t, e) in enumerate(SYS, 1):
    R(f"SYS-{i:03d}", "System", "S02", t, "MDP p.5", "MIN", e, "IMPL", "D2", "Integration test + evidence",
      notes=SYS_NOTES.get(i, ""))

# ---------------------------------------------------------------- FS (21)
FS = [
    ("File lifecycle", "A", "MIN"), ("Directory lifecycle", "A", "MIN"), ("Hard links", "A", "MIN"),
    ("Symbolic links", "A", "MIN"), ("find/grep search", "A", "MIN"), ("chown/chgrp ownership", "B", "MIN"),
    ("chmod permissions", "A", "MIN"), ("umask defaults", "A", "MIN"), ("POSIX ACL", "B", "MIN"),
    ("File attributes lsattr/chattr", "A", "TGT"), ("df/du usage", "A", "MIN"), ("Partitioning (GPT, MBR primary/extended)", "C", "STR"),
    ("mkfs filesystem creation", "C", "STR"), ("mount/unmount", "C", "STR"), ("fstab automated mount", "C", "STR"),
    ("Swap management", "C", "STR"), ("LVM", "C", "STR"), ("RAID (md)", "C", "STR"), ("LUKS encryption", "C", "STR"),
    ("SHA-256 integrity", "A", "MIN"), ("Backup and restore", "A", "TGT"),
]
FS_NOTES = {6: "chown to another user needs root: run in Docker lab container.",
            9: "setfacl/getfacl not installed on host; run in Docker lab container.",
            10: "lsattr is class A; chattr +i needs CAP_LINUX_IMMUTABLE: VM only.",
            12: "Never physical disks: virtual disk images/loop devices inside disposable VM. GPT and MBR also in storage guide (D)."}
for i, (t, e, p) in enumerate(FS, 1):
    cov = "IMPL"
    R(f"FS-{i:03d}", "Filesystem", "S03", t, "MDP p.5", p, e, cov, "D2",
      "VM evidence or guided demo (class C)" if e == "C" else "Integration test + evidence", notes=FS_NOTES.get(i, ""))

# ---------------------------------------------------------------- NET (18)
NET = [
    ("Interface inspection", "A", "MIN"), ("IPv4/IPv6 addressing inspection", "A", "MIN"), ("Static addressing", "C", "STR"),
    ("Dynamic addressing", "C", "STR"), ("DHCP lease assignment", "C", "STR"), ("DNS resolution", "B", "MIN"),
    ("Hostnames", "A", "MIN"), ("TCP/UDP sockets", "B", "MIN"), ("Connectivity checks", "B", "MIN"),
    ("Routing", "C", "TGT"), ("IP forwarding", "C", "STR"), ("Linux bridging", "C", "STR"), ("SSH", "B", "MIN"),
    ("PuTTY / X11 GUI access", "D", "TGT"), ("Network namespaces", "C", "TGT"), ("Bandwidth/latency measurement", "B", "TGT"),
    ("Controlled latency (tc netem)", "B", "STR"), ("Controlled packet loss (tc netem)", "B", "STR"),
]
NET_NOTES = {10: "Route inspection is class A; route changes only inside VM or namespace.",
             15: "Proposal PCR-01: unprivileged user+net namespaces verified working on WSL; could run as class A.",
             17: "Lab container needs NET_ADMIN capability (not --privileged); host qdiscs never touched.",
             18: "Lab container needs NET_ADMIN capability (not --privileged); host qdiscs never touched.",
             14: "PuTTY is a Windows client: guided demonstration only."}
for i, (t, e, p) in enumerate(NET, 1):
    R(f"NET-{i:03d}", "Networking", "S04", t, "MDP p.6", p, e, "DEMO" if e == "D" else "IMPL", "D3",
      "Guided demo record" if e == "D" else "Integration test + evidence", notes=NET_NOTES.get(i, ""))

# ---------------------------------------------------------------- SVC (11)
SVC = [
    ("Apache/HTTPS: expected body + verified lab TLS certificate", "B", "MIN"),
    ("PHP/MariaDB: dynamic page + expected DB query", "B", "MIN"),
    ("OpenSSH: authenticated test command", "B", "MIN"),
    ("DNS/DHCP: correct lookup and assigned lease", "B", "TGT"),
    ("NFS/Samba: read/write test file, checksum verified", "B", "TGT"),
    ("FTP/TFTP: disposable file transfer, checksum matches", "B", "TGT"),
    ("Squid/SMTP: proxy response and local mail receipt", "B", "TGT"),
    ("TELNET: isolated legacy protocol comparison", "B", "TGT"),
    ("LAMP Experiment Registry app (registration, history, filtering)", "B", "MIN"),
    ("Local CA / explicit trust; never disable TLS verification", "B", "MIN"),
    ("Legacy services and DHCP never reach home/campus/public networks", "B", "MIN"),
]
SVC_NOTES = {4: "DNS is class B; DHCP is class C (VM) unless proven confined to an internal Docker network.",
             5: "Samba is class B; kernel NFS server needs privileges: class C (EXP-036)."}
for i, (t, e, p) in enumerate(SVC, 1):
    R(f"SVC-{i:02d}", "Service", "S05", t, "MDP p.6", p, e, "IMPL", "D3", "Docker integration test + evidence",
      notes=SVC_NOTES.get(i, ""))

# ---------------------------------------------------------------- SCR (25 + coverage + QA)
SCR = ["Logged-in users", "Create test user (with password)", "Modify test user", "Lock/unlock account",
       "Delete matching lines", "Even/odd checker", "File attributes", "Process attributes", "AWK count (chars/words/lines)",
       "AWK Fibonacci", "AWK patterns", "Scientific calculator", "CPU monitoring", "Memory monitoring", "Disk monitoring",
       "Connectivity check", "Service health", "Permission check", "Integrity check", "Backup", "Restore", "Health report",
       "Cron demo", "Package report", "Cleanup"]
SCR_MIN = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 18, 19, 23}
SCR_LAB = {1: "LAB10-a", 2: "LAB10-b", 5: "LAB10-c", 6: "LAB10-d", 7: "LAB10-e", 8: "LAB10-e,f", 9: "LAB10-g",
           10: "LAB10-h", 11: "LAB10-i", 12: "CP-01", 23: "LAB03-f"}
for i, t in enumerate(SCR, 1):
    e = "B" if i in (2, 3, 4) else "A"
    R(f"SCR-{i:02d}", "Bash script", "S06", t, "MDP p.7; SYL p.5", "MIN" if i in SCR_MIN else "TGT", e, "IMPL", "D2",
      "bats-style pytest + bash -n + ShellCheck", notes=(f"Syllabus {SCR_LAB[i]}. " if i in SCR_LAB else "")
      + ("Account scripts run only in disposable container." if e == "B" else ""))
R("SCR-COV", "Bash script", "S06",
  "Cover shell types, variables, keywords, positional args, functions, conditionals, for/while/until, case, pipes, redirection, sed, AWK, cron, su, system info",
  "MDP p.7", "MIN", "A", "IMPL", "D2", "Topic checklist in traceability")
R("SCR-QA", "Bash script", "S06", "All scripts pass bash -n and ShellCheck", "MDP p.7,17", "MIN", "A", "IMPL", "D2", "CI job")

# ---------------------------------------------------------------- SEC (20)
SEC = [
    ("User management", "B"), ("Group management", "B"), ("Account lock/unlock", "B"), ("su/sudo", "B"),
    ("Permissions/ACL", "B"), ("SELinux modes", "C"), ("SELinux contexts", "C"), ("restorecon", "C"),
    ("SELinux Booleans", "C"), ("SELinux port labeling", "C"), ("SELinux policy violation diagnosis", "C"),
    ("Firewalld zones", "C"), ("Firewalld default zone", "C"), ("Firewalld custom service", "C"),
    ("Firewalld service assignment to zone", "C"), ("Firewalld rich rules for network range", "C"),
    ("SSH keys", "B"), ("TLS", "B"), ("File integrity", "A"), ("Audit events", "C"),
]
for i, (t, e) in enumerate(SEC, 1):
    R(f"SEC-{i:03d}", "Security", "S07", t, "MDP p.7", "TGT" if e == "C" else "MIN", e, "IMPL", "D4",
      "Rocky/Fedora VM evidence (DEMO fallback)" if e == "C" else "Integration test + evidence",
      notes="SELinux inactive on WSL (verified Phase 0); never equate container checks with host enforcement." if 6 <= i <= 11 else "")

# ---------------------------------------------------------------- FLT (10) + REC (12)
FLT = [("Stop test web service", "HTTP health restored", "B", "MIN"),
       ("Terminate owned process", "Replacement process responds", "A", "MIN"),
       ("Bounded CPU load", "Load ends; health restored", "B", "TGT"),
       ("Bounded memory load", "Memory released; health restored", "B", "TGT"),
       ("Fill tiny disposable filesystem", "Space reclaimed; write succeeds", "B", "TGT"),
       ("Alter test permissions", "Expected access restored", "A", "MIN"),
       ("Modify test file", "Original checksum restored", "A", "MIN"),
       ("Delay isolated network", "Latency returns to baseline range", "B", "STR"),
       ("Interrupt test resolver", "Expected DNS response restored", "B", "STR"),
       ("Stop owned container", "Container service functional", "B", "MIN")]
for i, (f, rec, e, p) in enumerate(FLT, 1):
    R(f"FLT-{i:02d}", "Fault", "S08", f"{f} -> {rec}", "MDP p.8", p, e, "IMPL", "D4",
      "Recovery contract REC-001..012 evidence")
REC = ["Capture baseline", "Establish health", "Confirm fault", "Detect fault", "Time detection", "Invoke recovery",
       "Time recovery", "Bound retries", "Verify functional restoration", "Check integrity",
       "Restore original test configuration", "Confirm cleanup"]
for i, t in enumerate(REC, 1):
    R(f"REC-{i:03d}", "Recovery", "S09", t, "MDP p.8", "MIN", "-", "IMPL", "D4", "Recovery tests (restart alone is not proof)")

# ---------------------------------------------------------------- ADV (12)
ADV = [("Docker/Compose: disposable multi-service lab, limits, networking", "B", "IMPL", "MIN"),
       ("KVM/QEMU: capability probe + guided VM/emulation demo", "C", "DEMO", "TGT"),
       ("VirtualBox/Xen (XE): guide; Type 1/Type 2 comparison", "E", "CASE", "MIN"),
       ("Namespaces/cgroups: isolation + bounded resources", "B", "IMPL", "TGT"),
       ("Kubernetes: deployment/service manifests; local run if available", "C", "DEMO", "TGT"),
       ("Contiki: RPL, Cooja simulation guide, architecture", "E", "CASE", "MIN"),
       ("RIOT: architecture, multithreading, energy efficiency", "E", "CASE", "MIN"),
       ("FreeRTOS: scheduling, IPC, memory management", "E", "CASE", "MIN"),
       ("TinyOS: nesC, event-driven architecture", "E", "CASE", "MIN"),
       ("AWS/Azure/Google Cloud: separate architecture case studies", "E", "CASE", "MIN"),
       ("OpenStack: components and private-cloud use cases", "E", "CASE", "MIN"),
       ("Serverless/multi-tenancy: execution model, OS implications", "E", "CASE", "MIN")]
for i, (t, e, c, p) in enumerate(ADV, 1):
    R(f"ADV-{i:02d}", "Advanced OS", "S10", t, "MDP p.9; SYL p.3", p, e, c, "D5",
      "Case study document review" if c == "CASE" else ("Guided demo record" if c == "DEMO" else "Integration test + evidence"))

# ---------------------------------------------------------------- BENCH (8) + BM (10)
BENCH = [("Execution overhead", "A", "MIN"), ("Permission validation", "A", "STR"), ("Process recovery", "A", "MIN"),
         ("Apache recovery", "B", "TGT"), ("Container recovery", "B", "TGT"), ("File restoration", "A", "MIN"),
         ("Network detection", "B", "STR"), ("Report generation", "A", "STR")]
for i, (t, e, p) in enumerate(BENCH, 1):
    R(f"BENCH-{i:02d}", "Benchmark", "S11", t, "MDP p.10", p, e, "IMPL", "D5", "3 warm-ups + 30 trials; raw CSV preserved")
BM = ["Record OS, hardware, dependency versions, configuration and commit", "Three warm-ups before measurement",
      "30 measured trials per supported campaign", "Preserve all trials including failures", "Monotonic elapsed timing",
      "Report median, min/max and P95; never headline P99 from 30 observations",
      "Record fault confirmation, detection, verified restoration and cleanup times separately",
      "Downtime reported as observed interval limited by probe resolution",
      "CPU usage and resident memory measured with stated method", "No extrapolation to production systems"]
for i, t in enumerate(BM, 1):
    R(f"BM-{i:02d}", "Benchmark method", "S11", t, "MDP p.10", "MIN", "-", "IMPL", "D5", "Benchmark report review")

# ---------------------------------------------------------------- EVD (15)
EVD = ["Unique run IDs", "UTC timestamps", "Environment record", "Experiment revision", "Git commit",
       "Raw output (redacted for publication)", "Assertions", "Benchmarks", "Recovery record", "Cleanup record",
       "JSON/CSV/HTML formats", "SHA256SUMS checksums", "Evidence verification command",
       "Missing evidence recorded explicitly", "HTML viewer escapes all untrusted content (offline, no server)"]
for i, t in enumerate(EVD, 1):
    R(f"EVD-{i:03d}", "Evidence", "S12", t, "MDP p.10", "MIN", "-", "IMPL", "D1" if i <= 7 or i in (12, 13, 14) else "D5",
      "Unit tests + verify-evidence")

# ---------------------------------------------------------------- EXP (60)
# (title, plan_env, class, fallback, priority, category_dir)
EXP = [
    ("Linux distribution detection", "Native / Docker", "A", "B", "MIN", "system"),
    ("Kernel and architecture inspection", "Native / Docker", "A", "B", "MIN", "system"),
    ("Open-source package inventory", "Native / Docker", "A", "B", "MIN", "opensource"),
    ("Environment variables", "Native / Docker", "A", "B", "MIN", "system"),
    ("Directory structure", "Native / Docker", "A", "B", "MIN", "filesystem"),
    ("File lifecycle operations", "Native / Docker", "A", "B", "MIN", "filesystem"),
    ("Hard and symbolic links", "Native / Docker", "A", "B", "MIN", "filesystem"),
    ("File search and filtering", "Native / Docker", "A", "B", "MIN", "filesystem"),
    ("File permissions", "Native / Docker", "A", "B", "MIN", "filesystem"),
    ("File ownership", "Native / Docker", "A", "B", "MIN", "filesystem"),
    ("User and group lifecycle", "Docker", "B", "C", "MIN", "system"),
    ("Account locking", "Docker", "B", "C", "MIN", "system"),
    ("File ACLs", "Docker", "B", "C", "MIN", "filesystem"),
    ("Default permissions / umask", "Docker", "B", "A", "MIN", "filesystem"),
    ("Process creation and termination", "Native / Docker", "A", "B", "MIN", "system"),
    ("Process priority", "Native / Docker", "A", "B", "MIN", "system"),
    ("Foreground and background jobs", "Native / Docker", "A", "B", "MIN", "system"),
    ("CPU and memory inspection", "Native / Docker", "A", "B", "MIN", "system"),
    ("Device discovery", "Native / Docker", "A", "B", "MIN", "system"),
    ("Disk usage", "Native / Docker", "A", "B", "MIN", "system"),
    ("Virtual disk partitioning", "Disposable VM / guided", "C", "D", "STR", "filesystem"),
    ("Filesystem creation and mounting", "Disposable VM / guided", "C", "D", "TGT", "filesystem"),
    ("Swap management", "Disposable VM / guided", "C", "D", "STR", "filesystem"),
    ("LVM verification", "Disposable VM / guided", "C", "D", "TGT", "filesystem"),
    ("RAID verification", "Disposable VM / guided", "C", "D", "STR", "filesystem"),
    ("LUKS encryption", "Disposable VM / guided", "C", "D", "STR", "filesystem"),
    ("Network interfaces and IP configuration", "Disposable VM / guided", "C", "D", "STR", "network"),
    ("TCP/IP connectivity", "Docker", "B", "-", "MIN", "network"),
    ("DNS resolution", "Docker", "B", "-", "MIN", "network"),
    ("DHCP assignment", "Disposable VM / guided", "C", "D", "STR", "network"),
    ("Linux bridge", "Disposable VM / guided", "C", "D", "STR", "network"),
    ("Linux packet forwarding", "Disposable VM / guided", "C", "D", "STR", "network"),
    ("SSH connectivity", "Docker", "B", "-", "MIN", "network"),
    ("Apache HTTP", "Docker", "B", "-", "MIN", "services"),
    ("LAMP over HTTPS", "Docker", "B", "-", "MIN", "services"),
    ("NFS sharing", "Disposable VM / guided", "C", "D", "STR", "services"),
    ("Samba sharing", "Docker", "B", "-", "TGT", "services"),
    ("FTP transfer", "Docker", "B", "-", "TGT", "services"),
    ("TFTP transfer", "Docker", "B", "-", "TGT", "services"),
    ("Squid proxy", "Docker", "B", "-", "TGT", "services"),
    ("Local SMTP", "Docker", "B", "-", "TGT", "services"),
    ("TELNET comparison", "Docker", "B", "-", "TGT", "services"),
    ("Bash control structures", "Native / Docker", "A", "B", "MIN", "bash"),
    ("Bash arguments and variables", "Native / Docker", "A", "B", "MIN", "bash"),
    ("AWK processing", "Native / Docker", "A", "B", "MIN", "bash"),
    ("Scientific calculator", "Native / Docker", "A", "B", "MIN", "bash"),
    ("Cron scheduling", "Docker", "B", "-", "TGT", "bash"),
    ("Backup and restore", "Docker", "B", "A", "TGT", "bash"),
    ("SELinux contexts and Booleans", "Disposable VM / guided", "C", "D", "TGT", "security"),
    ("SELinux port policy", "Disposable VM / guided", "C", "D", "TGT", "security"),
    ("Firewalld zones and services", "Disposable VM / guided", "C", "D", "TGT", "security"),
    ("Firewalld rich rules", "Disposable VM / guided", "C", "D", "STR", "security"),
    ("Docker deployment", "Docker", "B", "-", "TGT", "virtualization"),
    ("Docker resource limits", "Docker", "B", "-", "TGT", "virtualization"),
    ("Network namespace isolation", "Disposable VM / guided", "C", "D", "STR", "virtualization"),
    ("VM isolation", "Disposable VM / guided", "C", "D", "STR", "virtualization"),
    ("Kubernetes deployment", "Disposable VM / guided", "C", "D", "STR", "virtualization"),
    ("File integrity verification", "Native / Docker", "A", "B", "MIN", "security"),
    ("System health reporting", "Native / Docker", "A", "B", "MIN", "system"),
    ("Evidence generation and verification", "Native / Docker", "A", "B", "MIN", "system"),
]
EXP_NOTES = {10: "chgrp to own groups is class A; chown to another user runs in Docker (B).",
             14: "umask is per-process; class A in owned workspace is also safe (PCR-03).",
             27: "PCR-01 candidate: unprivileged user+net namespace (class A).",
             30: "PCR-02 candidate: dnsmasq on internal Docker network with no external route.",
             31: "PCR-01 candidate: bridge inside unprivileged user+net namespace.",
             32: "PCR-01 candidate: forwarding inside unprivileged user+net namespace.",
             55: "PCR-01 candidate: unprivileged user+net namespace verified working in Phase 0.",
             57: "kind/minikube not installed; manifests + guided run unless approved."}
EXP_DAY = lambda n: ("D1" if n in (1, 2) else "D2" if n <= 26 or 43 <= n <= 48 or n >= 58
                     else "D3" if n <= 42 else "D4" if n <= 52 else "D5")
for n, (t, plan_env, cls, fb, p, cat) in enumerate(EXP, 1):
    R(f"EXP-{n:03d}", "Experiment", "-", t, "MDP p.11-12", p, cls, "IMPL", EXP_DAY(n),
      "Executed run with PASS + evidence bundle" if cls in "AB" else "VM run evidence, else guided DEMO (not counted as verified)",
      notes=f"plan_env={plan_env}; fallback={fb}; dir=experiments/{cat}/" + (f"; {EXP_NOTES[n]}" if n in EXP_NOTES else ""))

# ---------------------------------------------------------------- CLI (20)
CLI = [("linuxforge --help", "D1"), ("linuxforge --version", "D1"), ("linuxforge doctor", "D1"), ("linuxforge list", "D1"),
       ("linuxforge inspect EXP-ID", "D1"), ("linuxforge lab up", "D3"), ("linuxforge run EXP-ID", "D1"),
       ("linuxforge run --suite NAME", "D2"), ("linuxforge run --all", "D2"), ("linuxforge run EXP-ID --dry-run", "D1"),
       ("linuxforge fault FLT-ID", "D4"), ("linuxforge benchmark BENCH-ID --repeat N", "D5"), ("linuxforge history", "D2"),
       ("linuxforge report --format html", "D5"), ("linuxforge coverage", "D5"), ("linuxforge verify-evidence PATH", "D1"),
       ("linuxforge cleanup", "D1"), ("linuxforge lab down", "D3"), ("Stable documented exit codes", "D1"),
       ("Machine-readable output (--json)", "D1")]
for i, (t, d) in enumerate(CLI, 1):
    R(f"CLI-{i:02d}", "CLI", "S01", t, "MDP p.13", "MIN", "-", "IMPL", d, "CLI test (CliRunner) + manual run")

# ---------------------------------------------------------------- PKG (11)
PKG = ["Repository layout per master plan section 11", "Build wheel and source distribution",
       "Package default experiment definitions and report assets", "Pin tested dependencies (requirements.lock)",
       "Document prerequisites and supported platforms", "Verify clean installation in fresh venv",
       "No claim that all Linux distributions are supported", "Run artifacts, credentials, disk images kept out of Git",
       "Apache-2.0 license", "README, ARCHITECTURE, SECURITY, CONTRIBUTING, LIMITATIONS, CHANGELOG, RELEASE_NOTES",
       "pyproject.toml, requirements.lock, compose.yaml, Makefile"]
for i, t in enumerate(PKG, 1):
    st, ev = ("DONE", ".gitignore; LICENSE (sha256 cfc7749b...)") if i in (8, 9) else ("NOT_STARTED", "")
    R(f"PKG-{i:02d}", "Packaging", "-", t, "MDP p.3,14", "MIN", "-", "IMPL", "D1" if i in (1, 9, 11) else "D6",
      "Clean-install test" if i == 6 else "Review", status=st, evidence=ev)

# ---------------------------------------------------------------- TST (14) + NEG (11)
TST = [("Unit tests (stretch 50)", "D1"), ("Integration tests (stretch 30)", "D2"), ("Security tests (stretch 25)", "D6"),
       ("Recovery tests (stretch 20)", "D4"), ("Regression tests (stretch 15)", "D6"), ("Packaging/CLI tests (stretch 10)", "D6"),
       ("Total meaningful tests: min 70 / target 120 / stretch 150+", "D6"),
       ("Report real collected/executed/pass/fail/skip counts", "D6"),
       ("Failed recovery and failed cleanup can never PASS", "D4"), ("Interrupted runs and repeatability tested", "D4"),
       ("GitHub Actions CI workflow (unit, supported integration, ShellCheck, lint, deps, Docker smoke, docs/traceability, package)", "D6"),
       ("Privileged VM tests reported separately", "D6"), ("Preserve CI logs and coverage reports", "D6"),
       ("Unsupported CI jobs never marked passed", "D6")]
for i, (t, d) in enumerate(TST, 1):
    R(f"TST-{i:02d}", "Testing", "-", t, "MDP p.17", "MIN", "-", "IMPL", d, "pytest report / CI log",
      notes="CI results require a push; needs separate approval (see PHASE_0_FINAL_REPORT)." if i == 11 else "")
NEG = ["Unknown operations rejected", "Malformed YAML rejected", "Path traversal rejected", "Symlink escapes rejected",
       "Arbitrary host process termination rejected", "Physical disk targets rejected", "Unbounded workloads rejected",
       "Unapproved privileges rejected", "Command interpolation impossible", "Secret leakage prevented", "Missing cleanup detected"]
for i, t in enumerate(NEG, 1):
    R(f"NEG-{i:02d}", "Negative test", "-", t, "MDP p.17", "MIN", "-", "IMPL", "D1" if i in (1, 2, 3, 9) else "D6",
      "Negative test must fail closed")

# ---------------------------------------------------------------- SAFE (16)
SAFE = ["CLI runs unprivileged; native backend inspection-only except owned temporary workspace",
        "No arbitrary shell from YAML; registered handlers; validated args; bounded subprocesses and output",
        "Docker: only project-owned labeled resources; no host PID/net namespace, privileged containers, socket or broad host mounts",
        "Never change host bootloader, accounts, firewall, routing, disks or system services",
        "Resource caps, bounded timeouts and scoped network isolation",
        "Legacy protocols use disposable accounts/data; never exposed to public, home or campus networks",
        "Clean only owned resources; never global Docker prune or kill arbitrary processes",
        "Preserve failure and cleanup evidence",
        "Redact secrets; escape HTML; verify checksum manifests; publish no private host details",
        "Educational software; not production-ready or a hardened sandbox",
        "Never target physical drives, Windows partitions or unspecified devices",
        "Stop if ownership/isolation unproven, external impact possible, or cleanup failed unsafely",
        "Human approval before privileged VM setup, system installation, publication or destructive lab operation",
        "Local CA or explicit trust; never silently disable TLS verification",
        "No push, publish, release or account change without explicit authorization",
        "Container checks never equated with host SELinux enforcement"]
for i, t in enumerate(SAFE, 1):
    R(f"SAFE-{i:02d}", "Safety", "-", t, "MDP p.5-7,18,22", "MIN", "-", "IMPL", "D1", "Safety/negative tests + review")

# ---------------------------------------------------------------- PROC (15)
PROC = [("Read both PDFs completely", "DONE", "docs/history/phase0/pdf_checksums.sha256; docs/history/development/PHASE_0_FINAL_REPORT.md"),
        ("Inventory environment without changing host configuration", "DONE", "docs/history/phase0/environment_probe_corrected.txt; readiness_probe.txt"),
        ("Identify conflicts and environment blockers", "DONE", "docs/history/development/PHASE_0_FINAL_REPORT.md; docs/history/development/RISK_REGISTER.md"),
        ("Minimum targets are release requirements; higher targets optional", "DONE", "docs/release/qualification/ACCEPTANCE_CRITERIA.md"),
        ("Never silently change the plan (change proposals PCR-nn need approval)", "NOT_STARTED", ""),
        ("Build minimal default path before expanding catalogue", "NOT_STARTED", ""),
        ("Daily gate status report", "NOT_STARTED", ""), ("Feature freeze after Day 5", "NOT_STARTED", ""),
        ("Never invent benchmarks, screenshots, CI runs, coverage or test counts", "NOT_STARTED", ""),
        ("Guided demos and case studies never counted as verified experiments", "NOT_STARTED", ""),
        ("Record all failed trials", "NOT_STARTED", ""), ("Re-run clean installation and default workflow", "NOT_STARTED", ""),
        ("Evaluate A01-A20 independently of implementation claims", "NOT_STARTED", ""),
        ("If blocked, deliver a labeled safe partial snapshot", "NOT_STARTED", ""),
        ("Reduce optional scope before safety or verification", "NOT_STARTED", "")]
for i, (t, st, ev) in enumerate(PROC, 1):
    R(f"PROC-{i:02d}", "Process", "-", t, "MDP p.19,22-23", "MIN", "-", "PROC", "D0" if st == "DONE" else "D1-D7",
      "Gate report review", status=st, evidence=ev)

# ---------------------------------------------------------------- GATE (7) + ACC (20)
GATES = [("G1", "install, list, execute one real experiment and inspect evidence"),
         ("G2", "system and Bash tests pass; unsafe storage rejected"),
         ("G3", "default lab deploys; core services verified"),
         ("G4", "five verified fault/recovery scenarios"),
         ("G5", "feature freeze; scope and exclusions recorded"),
         ("G6", "no known critical or high-severity safety defects"),
         ("G7", "GO only if mandatory acceptance gates satisfied")]
for i, (g, t) in enumerate(GATES, 1):
    R(f"GATE-{g}", "Daily gate", "-", t, "MDP p.19", "MIN", "-", "PROC", f"D{i}", "docs/release/qualification/ACCEPTANCE_CRITERIA.md gate checks")
ACC = ["Clean package installation", "CLI functionality", "Schema enforcement", "Reproducible default Docker lab",
       "At least 30 verified experiments and 15 scripts", "At least five verified fault/recovery scenarios",
       "Safe command execution", "Resource limit enforcement", "Cleanup verification", "No unresolved critical defects",
       "No known high-severity safety defects", "Evidence integrity", "At least three real benchmark campaigns",
       "Complete syllabus mapping and honest coverage statuses", "CI results and limitations", "README quick-start verified",
       "License and dependency compliance", "Separate review pass", "Academic report", "Live demo rehearsal"]
for i, t in enumerate(ACC, 1):
    R(f"ACC-A{i:02d}", "Acceptance gate", "-", t, "MDP p.20", "MIN", "-", "PROC", "D7",
      "Release blocker" if i <= 18 else "Academic deliverable")

# ---------------------------------------------------------------- REL (16) + MET (8)
REL = [("README: quick start, real demo recording, architecture diagram, catalogue, verified benchmark chart, CI status, environments, limitations, academic context", "MIN"),
       ("License file", "MIN"), ("Dependency lock", "MIN"), ("SBOM if feasible", "STR"), ("Security boundaries document", "MIN"),
       ("Contribution information", "MIN"), ("Final changelog", "MIN"), ("Source distribution and wheel", "MIN"),
       ("Representative redacted evidence", "MIN"), ("Release checksums", "MIN"), ("No future roadmap", "MIN"),
       ("Academic report ~25-30 pages with prescribed sections, real outputs", "MIN"), ("Presentation: 14 prescribed slides", "MIN"),
       ("Live demo 5-8 min: doctor, FS+Bash, HTTPS+DB, owned fault, restoration, HTML report, benchmark, coverage", "MIN"),
       ("Maintenance statement: completed, time-bounded project", "MIN"), ("Offline demo rehearsal", "TGT")]
for i, (t, p) in enumerate(REL, 1):
    R(f"REL-{i:02d}", "Release", "-", t, "MDP p.21", p, "-", "DOC", "D7", "Release checklist review",
      status="DONE" if i == 2 else "NOT_STARTED", evidence="LICENSE" if i == 2 else "")
MET = [("Verified experiments", "30", "45", "60"), ("Bash scripts", "15", "25", "25"), ("Verified fault scenarios", "5", "8", "10"),
       ("Meaningful automated tests", "70", "120", "150+"), ("Benchmark campaigns", "3", "5", "8"), ("Tested backends", "2", "2", "3"),
       ("Syllabus units mapped", "6", "6", "6"), ("Practical categories mapped", "13", "13", "13")]
for i, (t, mn, tg, st) in enumerate(MET, 1):
    R(f"MET-{i:02d}", "Release metric", "-", f"{t}: min {mn} / target {tg} / stretch {st}", "MDP p.3", "MIN", "-", "PROC", "D7",
      "Counted from evidence only")

# =============================================================== SYLLABUS TRACE
TR_FIELDS = ["trace_id", "source_pdf_page", "printed_page", "area", "topic", "outcome", "requirement_ids", "experiment_ids",
             "planned_artifact", "test_evidence_planned", "coverage_planned", "env_class", "actual_status", "limitation"]
trace: list[dict[str, str]] = []


def T(tid, pdfp, area, topic, lo, rq, ex, cov, env, art="", lim=""):
    trace.append(dict(trace_id=tid, source_pdf_page=str(pdfp), printed_page=str(pdfp + 139), area=area, topic=topic,
                      outcome=lo, requirement_ids=rq, experiment_ids=ex, planned_artifact=art,
                      test_evidence_planned="", coverage_planned=cov, env_class=env, actual_status="NOT_STARTED",
                      limitation=lim))


CS = "docs/case_studies"
# Unit 1 (SYL p.2, LO1)
for i, t in enumerate(["Need of open sources", "Advantages and applications of open source", "Free open-source software usage",
                       "Free Software Movement", "Open-source software development model",
                       "Comparison with closed-source/proprietary software", "Widely used open-source licenses"], 1):
    T(f"U1-{i:02d}", 2, "U1 Open-Source Software", t, "LO1", "EXP-003" if i == 3 else "",
      "EXP-003" if i in (1, 3) else "", "IMPL" if i == 3 else "CASE", "A" if i == 3 else "E",
      "docs/syllabus/u1_open_source.md" + ("; experiments/opensource/EXP-003.yaml" if i == 3 else ""),
      "" if i == 3 else "Documentation only; no executable verification possible")
# Unit 2
U2 = [("2.1", "Installing software on Debian", "SYS-014", "EXP-003", "IMPL", "A", ""),
      ("2.1", "Installing software on Ubuntu", "SYS-014", "EXP-003", "IMPL", "A", "Read-only package query; installs only in containers/VM"),
      ("2.1", "Installing software on Kali Linux", "", "", "DEMO", "D", "Guided installation document; no Kali VM planned"),
      ("2.1", "Installing software on Red Hat Linux (RPM/DNF)", "SYS-013;SYS-014", "", "DEMO", "C", "Rocky/Fedora VM or container; distinct package ecosystem"),
      ("2.2", "Overview of Unix and Linux architectures", "", "EXP-002", "CASE", "E", "Architecture document + kernel inspection"),
      ("2.2", "Linux file system", "FS-011", "EXP-005;EXP-020", "IMPL", "A", ""),
      ("2.2", "Linux standard directories", "", "EXP-005", "IMPL", "A", ""),
      ("2.2", "Linux directory structure (FHS)", "", "EXP-005", "IMPL", "A", ""),
      ("2.3", "Basic Linux commands", "SYS-001;SYS-002;SYS-012", "EXP-001;EXP-002;EXP-004", "IMPL", "A", ""),
      ("2.3", "Linux networking commands", "NET-001;NET-002;NET-007", "EXP-028", "IMPL", "B", ""),
      ("2.3", "Viewing files and the Nano editor", "", "", "DEMO", "D", "Interactive editor: guided demonstration"),
      ("2.3", "Editing files in Vi", "", "", "DEMO", "D", "Interactive editor: guided demonstration"),
      ("2.3", "Graphical editors", "", "", "DEMO", "D", "GUI (WSLg) guided demonstration only"),
      ("2.3", "Deleting, copying, moving and renaming files", "FS-001;FS-002", "EXP-006", "IMPL", "A", ""),
      ("2.3", "Process management", "SYS-006;SYS-007;SYS-008;SYS-009", "EXP-015;EXP-016;EXP-017", "IMPL", "A", ""),
      ("2.3", "Memory management", "SYS-004;SYS-005", "EXP-018", "IMPL", "A", ""),
      ("2.3", "User and group management", "SEC-001;SEC-002", "EXP-011", "IMPL", "B", "Container only; host accounts never modified"),
      ("2.3", "Device management", "SYS-011", "EXP-019", "IMPL", "A", "WSL exposes virtual devices only")]
for i, (s, t, rq, ex, cov, env, lim) in enumerate(U2, 1):
    T(f"U2-{i:02d}", 2, f"U2 Installation/Architecture ({s})", t, "LO2", rq, ex, cov, env, "", lim)
# Unit 3
U3 = [("3.1", "Basics of network management", "NET-001;NET-002", "EXP-027;EXP-028", "IMPL", "A", ""),
      ("3.1", "Setting up dynamic and static addressing", "NET-003;NET-004", "EXP-027", "IMPL", "C", "VM only; host network never changed"),
      ("3.1", "Monitoring network services", "NET-008;SCR-16;SCR-17", "EXP-028", "IMPL", "B", ""),
      ("3.1", "Talking with DNS servers", "NET-006", "EXP-029", "IMPL", "B", ""),
      ("3.1", "Remote administration with OpenSSH server", "NET-013;SVC-03", "EXP-033", "IMPL", "B", ""),
      ("3.1", "Remote administration with PuTTY", "NET-014", "", "DEMO", "D", "Windows client; guided demonstration"),
      ("3.2", "TCP/IP networking for administrators", "NET-008;NET-009", "EXP-028", "IMPL", "B", ""),
      ("3.2", "DNS and hostnames", "NET-006;NET-007", "EXP-029", "IMPL", "B", ""),
      ("3.2", "DHCP", "NET-005;SVC-04", "EXP-030", "IMPL", "C", "VM unless PCR-02 approved"),
      ("3.2", "Network troubleshooting", "NET-009;NET-016", "EXP-028", "IMPL", "B", ""),
      ("3.2", "LAMP stack", "SVC-02;SVC-09", "EXP-035", "IMPL", "B", ""),
      ("3.2", "NFS", "SVC-05", "EXP-036", "IMPL", "C", "Kernel NFS server needs VM"),
      ("3.2", "FTP", "SVC-06", "EXP-038", "IMPL", "B", ""),
      ("3.2", "TFTP", "SVC-06", "EXP-039", "IMPL", "B", ""),
      ("3.2", "Squid", "SVC-07", "EXP-040", "IMPL", "B", ""),
      ("3.2", "Apache", "SVC-01", "EXP-034", "IMPL", "B", ""),
      ("3.2", "Mail", "SVC-07", "EXP-041", "IMPL", "B", "Local SMTP only; no external relay"),
      ("3.2", "Samba", "SVC-05", "EXP-037", "IMPL", "B", ""),
      ("3.2", "TELNET", "SVC-08", "EXP-042", "IMPL", "B", "Isolated network only")]
for i, (s, t, rq, ex, cov, env, lim) in enumerate(U3, 1):
    T(f"U3-{i:02d}", 2, f"U3 Network and Servers ({s})", t, "LO3", rq, ex, cov, env, "", lim)
# Unit 4
U4 = [("4.1", "Basics of shell programming", "SCR-COV", "EXP-043", "IMPL", "A", ""),
      ("4.1", "Various types of shell available in Linux", "SCR-COV", "EXP-043", "IMPL", "A", ""),
      ("4.1", "Shell programming in bash", "SCR-COV", "EXP-043", "IMPL", "A", ""),
      ("4.1", "Conditional statements", "SCR-COV;SCR-06", "EXP-043", "IMPL", "A", ""),
      ("4.1", "Looping statements", "SCR-COV", "EXP-043", "IMPL", "A", ""),
      ("4.1", "Case statements", "SCR-COV;SCR-12", "EXP-043;EXP-046", "IMPL", "A", ""),
      ("4.1", "Parameter passing and arguments", "SCR-COV", "EXP-044", "IMPL", "A", ""),
      ("4.2", "Temporary disabling of user accounts", "SEC-003;SCR-04", "EXP-012", "IMPL", "B", "Container only"),
      ("4.2", "Creating and mounting file system", "FS-013;FS-014", "EXP-022", "IMPL", "C", "VM only"),
      ("4.2", "Becoming super user using su", "SEC-004", "EXP-011", "IMPL", "B", "Container only; host sudo never automated"),
      ("4.2", "System information: username, host name", "SYS-001;SYS-015", "EXP-001;EXP-059", "IMPL", "A", ""),
      ("4.2", "Disk partitions and sizes", "FS-011;FS-012", "EXP-020;EXP-021", "IMPL", "A", "Inspection A; partitioning C"),
      ("4.2", "Users (information)", "SYS-015;SCR-01", "EXP-059", "IMPL", "A", ""),
      ("4.2", "Kernel (information)", "SYS-002", "EXP-002", "IMPL", "A", ""),
      ("4.2", "Installing and removing packages", "SYS-014;SCR-24", "EXP-003", "IMPL", "B", "Install/remove only in containers"),
      ("4.2", "rpm command", "SYS-013", "", "DEMO", "C", "Rocky/Fedora container or VM"),
      ("4.3", "System shell variables", "SCR-COV", "EXP-004;EXP-044", "IMPL", "A", ""),
      ("4.3", "Shell variables", "SCR-COV", "EXP-044", "IMPL", "A", ""),
      ("4.3", "Shell keywords", "SCR-COV", "EXP-043", "IMPL", "A", ""),
      ("4.3", "Shell programs automating system tasks", "SCR-13;SCR-22;SCR-25", "EXP-059", "IMPL", "A", ""),
      ("4.3", "Scheduling repetitive jobs using cron", "SCR-23", "EXP-047", "IMPL", "B", "Cron in container; host crontab untouched")]
for i, (s, t, rq, ex, cov, env, lim) in enumerate(U4, 1):
    T(f"U4-{i:02d}", 2, f"U4 Bash Shell Scripting ({s})", t, "LO4", rq, ex, cov, env, "", lim)
# Unit 5
U5 = [("5.1", "SELinux overview", "SEC-006", "EXP-049", "IMPL", "C"), ("5.1", "SELinux tools", "SEC-006;SEC-008", "EXP-049", "IMPL", "C"),
      ("5.1", "SELinux contexts", "SEC-007", "EXP-049", "IMPL", "C"), ("5.1", "SELinux Booleans", "SEC-009", "EXP-049", "IMPL", "C"),
      ("5.1", "SELinux port labeling for non-standard ports", "SEC-010", "EXP-050", "IMPL", "C"),
      ("5.1", "Diagnose and address SELinux policy violations", "SEC-011", "EXP-050", "IMPL", "C"),
      ("5.1", "Configure Firewalld", "SEC-012", "EXP-051", "IMPL", "C"), ("5.1", "Understand Firewalld components", "SEC-012", "EXP-051", "IMPL", "C"),
      ("5.1", "Setting default Firewalld zone", "SEC-013", "EXP-051", "IMPL", "C"),
      ("5.1", "Creating own services in Firewalld", "SEC-014", "EXP-051", "IMPL", "C"),
      ("5.1", "Assigning services to Firewalld zones", "SEC-015", "EXP-051", "IMPL", "C"),
      ("5.1", "Adding rich rules for network range", "SEC-016", "EXP-052", "IMPL", "C"),
      ("5.2", "Introduction to virtualization and its types", "ADV-03", "", "CASE", "E"),
      ("5.2", "Need of virtualization", "ADV-03", "", "CASE", "E"), ("5.2", "Benefits of virtualization", "ADV-03", "", "CASE", "E"),
      ("5.2", "Virtualization implementation", "ADV-01;ADV-04", "EXP-053;EXP-054", "IMPL", "B"),
      ("5.2", "Kernel-based Virtual Machines (KVM)", "ADV-02", "EXP-056", "DEMO", "C"),
      ("5.2", "Xen ('XE' in source)", "ADV-03", "", "CASE", "E")]
for i, (s, t, rq, ex, cov, env) in enumerate(U5, 1):
    lim = ("Requires Rocky/Fedora VM; SELinux inactive on WSL. DEMO/BLOCKED if VM unavailable" if s == "5.1"
           else "Source text reads 'KVM and XE'; interpreted as Xen per master plan" if "Xen" in t
           else "Requires KVM access approval" if "KVM" in t else "")
    T(f"U5-{i:02d}", 2, f"U5 Security and Virtualization ({s})", t, "LO5", rq, ex, cov, env, "", lim)
# Unit 6 (SYL p.3, LO6)
U6 = [("IoT", "IoT OS requirements: resource constraints", "ADV-06", f"{CS}/iot/requirements.md"),
      ("IoT", "IoT OS requirements: real-time capabilities", "ADV-08", f"{CS}/iot/requirements.md"),
      ("IoT", "IoT OS requirements: low power consumption", "ADV-07", f"{CS}/iot/requirements.md"),
      ("IoT", "Contiki OS: features", "ADV-06", f"{CS}/iot/contiki.md"), ("IoT", "Contiki OS: RPL protocol", "ADV-06", f"{CS}/iot/contiki.md"),
      ("IoT", "Contiki OS: simulation with Cooja", "ADV-06", f"{CS}/iot/contiki.md"),
      ("IoT", "RIOT OS: architecture", "ADV-07", f"{CS}/iot/riot.md"), ("IoT", "RIOT OS: multi-threading", "ADV-07", f"{CS}/iot/riot.md"),
      ("IoT", "RIOT OS: energy efficiency", "ADV-07", f"{CS}/iot/riot.md"),
      ("IoT", "FreeRTOS: task scheduling", "ADV-08", f"{CS}/iot/freertos.md"), ("IoT", "FreeRTOS: inter-process communication", "ADV-08", f"{CS}/iot/freertos.md"),
      ("IoT", "FreeRTOS: memory management", "ADV-08", f"{CS}/iot/freertos.md"),
      ("IoT", "TinyOS: nesC language", "ADV-09", f"{CS}/iot/tinyos.md"), ("IoT", "TinyOS: event-driven programming", "ADV-09", f"{CS}/iot/tinyos.md"),
      ("Cloud", "Cloud OS characteristics: scalability", "ADV-12", f"{CS}/cloud/cloud_os.md"),
      ("Cloud", "Cloud OS characteristics: virtualization", "ADV-03", f"{CS}/cloud/cloud_os.md"),
      ("Cloud", "Cloud OS characteristics: multi-tenancy", "ADV-12", f"{CS}/cloud/cloud_os.md"),
      ("Cloud", "Hypervisors Type 1 and Type 2", "ADV-03", f"{CS}/cloud/hypervisors.md"),
      ("Cloud", "Docker", "ADV-01", "laboratories/docker/"), ("Cloud", "Kubernetes", "ADV-05", "laboratories/kubernetes/"),
      ("Cloud", "AWS OS architecture", "ADV-10", f"{CS}/cloud/aws.md"), ("Cloud", "Azure OS architecture", "ADV-10", f"{CS}/cloud/azure.md"),
      ("Cloud", "Google Cloud OS architecture", "ADV-10", f"{CS}/cloud/gcp.md"),
      ("Cloud", "OpenStack: components and use cases", "ADV-11", f"{CS}/cloud/openstack.md"),
      ("Cloud", "Serverless computing and OS implications", "ADV-12", f"{CS}/cloud/serverless.md")]
for i, (k, t, rq, art) in enumerate(U6, 1):
    ex = "EXP-053;EXP-054" if t == "Docker" else "EXP-057" if t == "Kubernetes" else ""
    cov = "IMPL" if t == "Docker" else "DEMO" if t == "Kubernetes" else "CASE"
    env = "B" if t == "Docker" else "C" if t == "Kubernetes" else "E"
    lim = "Syllabus defines this as a case study; no physical IoT hardware or paid cloud account" if cov == "CASE" else (
        "No local cluster tool installed; manifests + guided run" if t == "Kubernetes" else "")
    T(f"U6-{i:02d}", 3, f"U6 Advanced OS ({k} case study)", t, "LO6", rq, ex, cov, env, art, lim)

# Laboratory practicals 1-13 (SYL p.4-5)
LABS = [
    ("LAB01", 4, "Installation of Red Hat/CentOS/Fedora", [
        ("CD-ROM installation", "", "", "DEMO", "D", "Guided VM installation document"),
        ("Network installation", "", "", "DEMO", "D", "Guided document"),
        ("Kickstart installation", "", "", "DEMO", "D", "Sample kickstart file + guide"),
        ("a. Partitioning drives", "FS-012", "EXP-021", "DEMO", "C", "Virtual disks only"),
        ("b. Configuring boot loader (GRUB/LILO)", "", "", "DEMO", "D", "Concept guide; host bootloader never touched"),
        ("c. Updating and upgrading the system", "SYS-014", "", "DEMO", "C", "In VM/container only"),
        ("d. Shutting down and reboot", "", "", "DEMO", "D", "Guided; never automated on host")]),
    ("LAB02", 4, "Linux commands", [
        ("a. BASH shell and built-in shell variables", "SYS-012;SCR-COV", "EXP-004;EXP-044", "IMPL", "A", ""),
        ("b. Navigation", "FS-002", "EXP-005", "IMPL", "A", ""), ("c. File and directory management", "FS-001;FS-002", "EXP-006", "IMPL", "A", ""),
        ("d. Working with links", "FS-003;FS-004", "EXP-007", "IMPL", "A", ""), ("e. Searching files", "FS-005", "EXP-008", "IMPL", "A", ""),
        ("f. Users, groups, permissions, software selection/installation, GRUB changes; create/modify/delete users and groups",
         "SEC-001;SEC-002;SYS-014", "EXP-011", "IMPL", "B", "GRUB part is guided (D); accounts container-only"),
        ("g. File permissions, attributes and ownership", "FS-006;FS-007;FS-010", "EXP-009;EXP-010", "IMPL", "A", ""),
        ("h. Default permissions with umask", "FS-008", "EXP-014", "IMPL", "B", ""),
        ("i. Access control lists", "FS-009", "EXP-013", "IMPL", "B", "")]),
    ("LAB03", 4, "Process management", [
        ("a. Executing a process", "SYS-008", "EXP-015", "IMPL", "A", ""), ("b. Getting process info", "SYS-006", "EXP-015", "IMPL", "A", ""),
        ("c. Killing a process", "SYS-008", "EXP-015", "IMPL", "A", "Owned processes only"),
        ("d. Changing process attributes", "SYS-007", "EXP-016", "IMPL", "A", ""),
        ("e. Foreground and background processes", "SYS-009", "EXP-017", "IMPL", "A", ""),
        ("f. Scheduling automated jobs using cron", "SCR-23", "EXP-047", "IMPL", "B", "")]),
    ("LAB04", 5, "Storage drives", [
        ("a. Create partitions", "FS-012", "EXP-021", "IMPL", "C", ""), ("b. Install file system", "FS-013", "EXP-022", "IMPL", "C", ""),
        ("c. Mount and unmount manually", "FS-014", "EXP-022", "IMPL", "C", ""), ("d. Automated mounting using fstab", "FS-015", "EXP-022", "IMPL", "C", ""),
        ("e. Encrypt volumes", "FS-019", "EXP-026", "IMPL", "C", ""), ("f. Swap", "FS-016", "EXP-023", "IMPL", "C", ""),
        ("f. LVM", "FS-017", "EXP-024", "IMPL", "C", ""), ("f. RAID", "FS-018", "EXP-025", "IMPL", "C", ""),
        ("f. Primary and extended partitions", "FS-012", "EXP-021", "IMPL", "C", "MBR covered in storage guide"),
        ("f. Linux file systems", "FS-011;FS-013", "EXP-020;EXP-022", "IMPL", "A", "Inspection A; creation C")]),
    ("LAB05", 5, "Networking", [
        ("a. Enable networking services from command line", "NET-013", "EXP-033", "IMPL", "B", ""),
        ("b. Configure IP/network settings from command line", "NET-003", "EXP-027", "IMPL", "C", ""),
        ("c. Configure IP/network settings from configuration files", "NET-003", "EXP-027", "IMPL", "C", ""),
        ("d. SSH services for CLI and GUI access on remote machines", "NET-013;NET-014", "EXP-033", "IMPL", "B", "GUI/X11 part guided (D)")]),
    ("LAB06", 5, "File sharing", [("NFS server and mounting shares", "SVC-05", "EXP-036", "IMPL", "C", ""),
                                  ("FTP server", "SVC-06", "EXP-038", "IMPL", "B", ""), ("Samba file server", "SVC-05", "EXP-037", "IMPL", "B", "")]),
    ("LAB07", 5, "DHCP and DNS", [("DHCP server", "SVC-04", "EXP-030", "IMPL", "C", ""), ("DNS server", "SVC-04", "EXP-029", "IMPL", "B", "")]),
    ("LAB08", 5, "TELNET and SSH", [("TELNET server", "SVC-08", "EXP-042", "IMPL", "B", "Isolated only"), ("SSH server", "SVC-03", "EXP-033", "IMPL", "B", "")]),
    ("LAB09", 5, "LAMP", [("LAMP stack installation", "SVC-01;SVC-02", "EXP-034;EXP-035", "IMPL", "B", ""),
                          ("Full-stack web application deployed", "SVC-09", "EXP-035", "IMPL", "B", ""),
                          ("SSL/TLS security", "SVC-10;SEC-018", "EXP-035", "IMPL", "B", "")]),
    ("LAB10", 5, "Shell scripting", [
        ("a. List users currently logged in", "SCR-01", "", "IMPL", "A", ""), ("b. Add user and password", "SCR-02", "", "IMPL", "B", ""),
        ("c. Delete lines containing a word", "SCR-05", "", "IMPL", "A", ""), ("d. Even or odd", "SCR-06", "", "IMPL", "A", ""),
        ("e. Variable attributes of files and processes", "SCR-07;SCR-08", "", "IMPL", "A", ""),
        ("f. List attributes of processes", "SCR-08", "", "IMPL", "A", ""), ("g. AWK: characters, words, lines", "SCR-09", "EXP-045", "IMPL", "A", ""),
        ("h. AWK: Fibonacci series", "SCR-10", "EXP-045", "IMPL", "A", ""), ("i. AWK: pattern of string or number", "SCR-11", "EXP-045", "IMPL", "A", "")]),
    ("LAB11", 5, "Security", [("SELinux configuration", "SEC-006;SEC-007;SEC-009;SEC-010", "EXP-049;EXP-050", "IMPL", "C", "VM required"),
                              ("Firewalld configuration", "SEC-012;SEC-013;SEC-014;SEC-015;SEC-016", "EXP-051;EXP-052", "IMPL", "C", "VM required")]),
    ("LAB12", 5, "Docker/Kubernetes case study", [("Docker case study", "ADV-01", "EXP-053;EXP-054", "IMPL", "B", ""),
                                                  ("Kubernetes case study", "ADV-05", "EXP-057", "CASE", "E", "")]),
    ("LAB13", 5, "Cloud OS case study", [("AWS architecture", "ADV-10", "", "CASE", "E", ""), ("Azure architecture", "ADV-10", "", "CASE", "E", ""),
                                         ("Google Cloud architecture", "ADV-10", "", "CASE", "E", "")]),
]
for lab, pg, area, items in LABS:
    for i, (t, rq, ex, cov, env, lim) in enumerate(items, 1):
        T(f"{lab}-{i:02d}", pg, f"{lab} {area}", t, "", rq, ex, cov, env, "", lim)
# Course projects (SYL p.6) - optional, one may become the mini-project
CPS = [("Scientific calculator in shell", "SCR-12", "EXP-046", "IMPL", "A"), ("Installation of Contiki/RIOT", "ADV-06;ADV-07", "", "CASE", "E"),
       ("KVM isolated OS instances", "ADV-02", "EXP-056", "DEMO", "C"), ("Network bridge", "NET-012", "EXP-031", "IMPL", "C"),
       ("Linux box as router/packet forwarder", "NET-011", "EXP-032", "IMPL", "C"), ("Docker, Kubernetes case study", "ADV-01;ADV-05", "EXP-053", "CASE", "E"),
       ("AWS, Azure, Google Cloud case study", "ADV-10", "", "CASE", "E"), ("Network Attached Storage", "SVC-05", "EXP-037", "IMPL", "B"),
       ("Network monitoring service", "SCR-16;SCR-17", "", "IMPL", "A"), ("Automation using Bash", "SCR-COV", "", "IMPL", "A")]
for i, (t, rq, ex, cov, env) in enumerate(CPS, 1):
    T(f"CP-{i:02d}", 6, "Suggested course project", t, "", rq, ex, cov, env, "", "Optional list ('changes can be done')")
# Term work, examination, outcomes (reference rows, not implementation)
for i, t in enumerate(["Term work: 10 experiments and journal with at least 2 assignments",
                       "Mini project, group of 2-3 students",
                       "Term work 25 marks: experiments 15, attendance 5, course project 5",
                       "ESEP oral and practical on entire syllabus"], 1):
    T(f"TW-{i:02d}", 6, "Term work / examination", t, "", "", "", "REF", "-", "",
      "Academic process; repository does not automatically satisfy journal/term-work requirements")
for i, t in enumerate(["LO1 Describe open-source operating systems", "LO2 File, process, memory, user/group, device management",
                       "LO3 Configure, troubleshoot and manage network and servers", "LO4 Shell scripting, services and utilities",
                       "LO5 Hypervisors, VMs and Linux security", "LO6 OS for IoT and Cloud"], 1):
    T(f"LO-{i:02d}", 1, "Lab outcome", t, f"LO{i}", "", "", "REF", "-", "",
      "PDF p.1 lists 5 outcomes; outcome 2 merges LO2+LO3 text. Units reference LO1-LO6; 6 used here" if i in (2, 3) else "")


# =============================================================== status updates
# Actual statuses are recorded here, never by editing the generated CSVs. Each entry:
#   id: (status, evidence)        status from STATUS; evidence must point at something that exists.
# VERIFIED = executed with evidence (tests passing and/or evidence bundles); IMPLEMENTED = code exists but
# the required verification (review, later-day scope, hosted CI) has not happened yet.
_T = "tests/"
D1 = "Day 1 2026-12-08: "
STATUS_UPDATES: dict[str, tuple[str, str]] = {
    "SUB-S01": ("IN_PROGRESS", D1 + "17 of 20 CORE requirements verified; CORE-004/015/016 later days"),
    "SUB-S12": ("IN_PROGRESS", D1 + "10 of 15 EVD requirements verified; HTML report, history, publication later"),
    "CORE-001": ("VERIFIED", _T + "unit/test_yaml_and_schema.py"),
    "CORE-002": ("VERIFIED", _T + "unit/test_yaml_and_schema.py"),
    "CORE-003": ("VERIFIED", _T + "unit/test_capabilities_catalogue.py; linuxforge doctor"),
    "CORE-005": ("VERIFIED", _T + "unit/test_capabilities_catalogue.py; docker/test_docker_smoke.py"),
    "CORE-006": ("VERIFIED", _T + "unit/test_registry_status.py; security/test_allowlist.py"),
    "CORE-007": ("VERIFIED", _T + "unit/test_executor.py; integration/test_lifecycle.py (timeouts)"),
    "CORE-008": ("VERIFIED", _T + "unit/test_executor.py::test_output_cap_stops_runaway_writer"),
    "CORE-009": ("VERIFIED", _T + "unit/test_assertions.py"),
    "CORE-010": ("VERIFIED", _T + "integration/test_lifecycle.py::test_run_ids_are_unique"),
    "CORE-011": ("VERIFIED", _T + "integration/test_lifecycle.py::test_interrupt_is_error_and_cleanup_still_runs"),
    "CORE-012": ("VERIFIED", _T + "integration/test_lifecycle.py (interrupt, error and cleanup-failure cases)"),
    "CORE-013": ("VERIFIED", _T + "integration/test_lifecycle.py; unit/test_registry_status.py"),
    "CORE-014": ("VERIFIED", _T + "integration/test_lifecycle.py::test_dry_run_executes_nothing"),
    "CORE-017": ("VERIFIED", _T + "unit/test_yaml_and_schema.py::test_resolve_fails_closed"),
    "CORE-018": ("VERIFIED", _T + "integration/test_lifecycle.py::test_root_is_blocked; cli/test_cli.py::test_root_refused"),
    "CORE-019": ("VERIFIED", _T + "unit/test_workspace_guards.py"),
    "CORE-020": ("VERIFIED", _T + "cli/test_cli.py; result.json in every bundle"),
    "EVD-001": ("VERIFIED", _T + "integration/test_lifecycle.py::test_run_ids_are_unique"),
    "EVD-002": ("VERIFIED", "result.json/manifest.json UTC timestamps; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "EVD-003": ("VERIFIED", "environment.json (redacted) in every bundle; " + _T + "integration/test_lifecycle.py"),
    "EVD-004": ("VERIFIED", _T + "integration/test_day1_experiments.py (definition_sha256)"),
    "EVD-005": ("VERIFIED", _T + "integration/test_day1_experiments.py (git_commit; null + reason for wheel installs)"),
    "EVD-006": ("VERIFIED", _T + "integration/test_lifecycle.py::test_evidence_is_redacted"),
    "EVD-007": ("VERIFIED", "assertions.json; " + _T + "integration/test_day1_experiments.py"),
    "EVD-012": ("VERIFIED", _T + "security/test_evidence_tamper.py"),
    "EVD-013": ("VERIFIED", _T + "security/test_evidence_tamper.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "EVD-014": ("VERIFIED", "manifest.json 'missing' (report.html with reason); " + _T + "integration/test_lifecycle.py"),
    "EXP-001": ("VERIFIED", "native PASS, bundle 20261208T122618Z-65158834 verified (local, git-ignored); "
                "docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "EXP-002": ("VERIFIED", "native PASS, bundle 20261208T122618Z-5545ce39 verified (local, git-ignored); "
                "docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "EXP-009": ("VERIFIED", "native PASS in owned workspace, bundle 20261208T122619Z-9376010e verified (local, "
                "git-ignored); docs/history/day1/clean_install_demo_2026-12-08_r3.txt; delivered on Day 1 per DAY_01 plan step 13"),
    "FS-007": ("VERIFIED", "EXP-009; " + _T + "unit/test_workspace_guards.py, unit/test_workspace_operations.py"),
    "GATE-G1": ("DONE", "G1 PASS after final qualification 2026-12-08 (internal self-review, not external): "
                "docs/history/day1/g1_verification_2026-12-08.txt; docs/history/development/DAY_01_FINAL_REPORT.md sections 11 and 14"),
    "SYS-001": ("VERIFIED", "EXP-001; " + _T + "unit/test_system_operations.py"),
    "SYS-002": ("VERIFIED", "EXP-002; " + _T + "unit/test_system_operations.py"),
    "CLI-01": ("VERIFIED", _T + "cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "CLI-02": ("VERIFIED", _T + "cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "CLI-03": ("VERIFIED", _T + "cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "CLI-04": ("VERIFIED", _T + "cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "CLI-05": ("VERIFIED", _T + "cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "CLI-07": ("VERIFIED", _T + "cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "CLI-10": ("VERIFIED", _T + "cli/test_cli.py::test_dry_run_exit_0_and_writes_nothing"),
    "CLI-16": ("VERIFIED", _T + "cli/test_cli.py; security/test_evidence_tamper.py"),
    "CLI-17": ("VERIFIED", _T + "cli/test_cli.py::test_cleanup_only_owned_workspaces; docker cleanup tests"),
    "CLI-19": ("VERIFIED", _T + "cli/test_cli.py; src/linuxforge/core/status.py (ADR-10)"),
    "CLI-20": ("VERIFIED", _T + "cli/test_cli.py (--json on list, inspect, run, verify-evidence, doctor, cleanup)"),
    "PKG-01": ("IN_PROGRESS", "MDP p.14 layout grows as real files arrive (no empty scaffolding); handlers in "
               "src/linuxforge/operations/<domain>.py, evidence in evidence/ (docs/architecture.md section 7 note); "
               "final layout review Day 6"),
    "PKG-02": ("VERIFIED", "python -m build: wheel + sdist; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "PKG-04": ("VERIFIED", "requirements.lock + wheel installed and tested on CPython 3.12.16, 3.13.18, 3.14.4: "
               "scripts/python_compat.sh; docs/history/day1/python_compat_2026-12-08.txt"),
    "PKG-06": ("VERIFIED", "scripts/day1_demo.sh; docs/history/day1/clean_install_demo_2026-12-08_r3.txt"),
    "PKG-11": ("IN_PROGRESS", "pyproject.toml, requirements.lock, Makefile done; compose.yaml is Day 3 lab work"),
    "TST-01": ("VERIFIED", D1 + "174 unit-marked cases passing (299 total, 149 test functions)"),
    "TST-02": ("IN_PROGRESS", D1 + "43 integration-marked cases passing (stretch 30 is a D2 item)"),
    "TST-11": ("IMPLEMENTED", ".github/workflows/ci.yml - NOT RUN on hosted runners (push not approved)"),
    "NEG-01": ("VERIFIED", _T + "unit/test_yaml_and_schema.py; security/test_allowlist.py"),
    "NEG-02": ("VERIFIED", _T + "unit/test_yaml_and_schema.py"),
    "NEG-03": ("VERIFIED", _T + "unit/test_workspace_guards.py; security/test_evidence_tamper.py"),
    "NEG-04": ("VERIFIED", _T + "unit/test_workspace_guards.py; security/test_evidence_tamper.py; catalogue tests"),
    "NEG-05": ("VERIFIED", _T + "security/test_allowlist.py; unit/test_executor.py (ledger-only signalling)"),
    "NEG-06": ("VERIFIED", _T + "unit/test_workspace_guards.py::test_dangerous_targets"),
    "NEG-07": ("VERIFIED", _T + "unit/test_executor.py; docker/test_docker_enforcement.py"),
    "NEG-08": ("VERIFIED", _T + "cli/test_cli.py::test_root_refused; integration/test_lifecycle.py::test_root_is_blocked"),
    "NEG-09": ("VERIFIED", _T + "unit/test_system_operations.py; security/test_allowlist.py (no shell=, eval, os.system)"),
    "NEG-10": ("VERIFIED", _T + "unit/test_workspace_guards.py::test_redactor; integration/test_lifecycle.py"),
    "NEG-11": ("VERIFIED", _T + "integration/test_lifecycle.py::test_cleanup_leftovers_force_fail"),
    "SAFE-01": ("VERIFIED", _T + "cli/test_cli.py::test_root_refused; security/test_allowlist.py"),
    "SAFE-02": ("VERIFIED", _T + "security/test_allowlist.py; unit/test_executor.py"),
    "SAFE-03": ("IMPLEMENTED", "backends/docker.py; " + _T + "security/test_allowlist.py, docker/*; Day 1 backend "
                "tested, re-verified with the Day 3 lab"),
    "SAFE-04": ("IMPLEMENTED", "no registered operation touches host bootloader/accounts/firewall/routing/disks; "
                + _T + "security/test_allowlist.py; campaign-wide rule, re-reviewed at G6"),
    "SAFE-10": ("IMPLEMENTED", "stated in docs/safety-boundaries.md and safety/guards.py; README limitations on Day 6"),
    "SAFE-12": ("IMPLEMENTED", "unverified cleanup forces FAIL; missing capability -> BLOCKED before execution (tests)"),
    "SAFE-05": ("VERIFIED", _T + "unit/test_executor.py; docker/test_docker_enforcement.py"),
    "SAFE-07": ("VERIFIED", _T + "unit/test_workspace_guards.py; docker/test_docker_smoke.py (label-scoped, no prune)"),
    "SAFE-08": ("VERIFIED", _T + "integration/test_lifecycle.py (FAIL/ERROR/BLOCKED runs keep bundles; cleanup.json)"),
    "SAFE-09": ("IN_PROGRESS", "redaction + checksum verification verified; HTML escaping is Day 5"),
    "SAFE-11": ("VERIFIED", _T + "unit/test_workspace_guards.py::test_dangerous_targets; evidence writer test"),
    "SAFE-13": ("IMPLEMENTED", "owner approvals A3-A5 recorded in docs/history/development/PROGRESS_TRACKER.md before VM/Docker work"),
    "SAFE-15": ("IMPLEMENTED", "nothing pushed, tagged or published (A9)"),
    "SAFE-06": ("NOT_STARTED", "applies from Day 3 (legacy protocol services); no Day 1 code path exposes any service"),
    "SAFE-14": ("NOT_STARTED", "applies from Day 3 (HTTPS lab with local CA); no Day 1 TLS code path"),
    "SAFE-16": ("NOT_STARTED", "applies from Day 4 (SELinux in the Rocky VM); doctor already reports SELinux "
                "support and enforcement separately (tests/regression/test_selinux_semantics.py)"),
    "ADV-02": ("IN_PROGRESS", "doctor KVM probe; Rocky 9 guest boot verified: docs/history/day1/rocky_vm_qualification_2026-12-08.txt"),
}
# ---- Day 2 (2026-12-08) ------------------------------------------------------------------
D2 = "Day 2 2026-12-08: "
D2_SUITE = "suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt)"
D2_BUNDLES = {
    "EXP-003": "20261208T093951Z-8289aaa0", "EXP-004": "20261208T093951Z-0d1f7ac0",
    "EXP-005": "20261208T093951Z-e26aaa88", "EXP-006": "20261208T093951Z-953bfd6c",
    "EXP-007": "20261208T093951Z-55c0ca6e", "EXP-008": "20261208T093951Z-5bc567d8",
    "EXP-010": "20261208T093951Z-253a82dc", "EXP-011": "20261208T093951Z-54bc7ce1",
    "EXP-012": "20261208T093958Z-f5bb8382", "EXP-013": "20261208T094003Z-a3e5677b",
    "EXP-014": "20261208T094010Z-f6945a24", "EXP-015": "20261208T094013Z-cba4de13",
    "EXP-016": "20261208T094013Z-a019c453", "EXP-017": "20261208T094013Z-0d5f6ad4",
    "EXP-018": "20261208T094014Z-07dc351e", "EXP-019": "20261208T094015Z-a8467831",
    "EXP-020": "20261208T094016Z-45cdad59", "EXP-043": "20261208T094016Z-52e0dd78",
    "EXP-044": "20261208T094016Z-70933dce", "EXP-045": "20261208T094016Z-77185c14",
    "EXP-046": "20261208T094016Z-97c7545e", "EXP-047": "20261208T094016Z-f8f896f0",
    "EXP-048": "20261208T094104Z-7eb41973", "EXP-058": "20261208T094104Z-acaabd48",
    "EXP-059": "20261208T094104Z-6cf85ea6", "EXP-060": "20261208T094104Z-da724004",
}  # fmt: skip
_CLASS_B = {"EXP-011", "EXP-012", "EXP-013", "EXP-014", "EXP-047"}
for _exp, _run in D2_BUNDLES.items():
    _where = "rootless lab container" if _exp in _CLASS_B else "native"
    STATUS_UPDATES[_exp] = ("VERIFIED", f"{_where} PASS, bundle {_run} verified; {D2_SUITE}; "
                            + _T + ("docker/test_day2_lab_experiments.py" if _exp in _CLASS_B
                                    else "integration/test_day2_experiments.py"))
for _exp in ("EXP-021", "EXP-022", "EXP-023", "EXP-024", "EXP-025", "EXP-026"):
    STATUS_UPDATES[_exp] = ("BLOCKED", "class C destructive storage in the Rocky VM: needs owner authorization and the "
                            "VM storage backend; safety gate implemented (safety/storage.py); procedure draft "
                            "docs/vm-storage-guide.md")
_SCRIPT_TESTS = _T + "integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative)"
for _n in range(1, 26):
    _sid = f"SCR-{_n:02d}"
    _extra = "; positive path in the lab container: tests/docker/test_lab_session.py" if _n in (2, 3, 4, 23) else ""
    STATUS_UPDATES[_sid] = ("VERIFIED", f"scripts/bash_lab/*.sh; {_SCRIPT_TESTS}{_extra}")
STATUS_UPDATES.update({
    "SCR-QA": ("VERIFIED", "27 scripts: make shellcheck (ShellCheck + bash -n); " + _SCRIPT_TESTS),
    "SCR-COV": ("VERIFIED", "EXP-043, EXP-044 (scripts/bash_lab/bash_constructs.sh)"),
    "SUB-S02": ("VERIFIED", D2 + "SYS-001..015 verified (EXP-001..004, 015..019, 059)"),
    "SUB-S03": ("IN_PROGRESS", D2 + "FS-001..011, FS-020, FS-021 verified; FS-012..019 are class C storage (BLOCKED, "
                "owner authorization)"),
    "SUB-S06": ("VERIFIED", D2 + "SCR-01..25 implemented and tested; SCR-QA, SCR-COV verified"),
    "SUB-S07": ("IN_PROGRESS", D2 + "SEC-001/002/003/005/019 verified; SEC-004 partial; SELinux/firewalld are Day 4 (VM)"),
    "SUB-S01": ("IN_PROGRESS", D2 + "19 of 20 CORE requirements verified (CORE-015/016 on Day 2); CORE-004 not "
                "re-evaluated"),
    "CORE-015": ("VERIFIED", _T + "unit/test_history_suites.py; cli/test_cli.py (history); " + D2_SUITE),
    "CORE-016": ("VERIFIED", _T + "unit/test_history_suites.py; experiments/suites.yaml; " + D2_SUITE),
    "CLI-08": ("VERIFIED", _T + "cli/test_cli.py; unit/test_history_suites.py; " + D2_SUITE),
    "CLI-09": ("VERIFIED", _T + "cli/test_cli.py; unit/test_history_suites.py (run --all)"),
    "SYS-003": ("VERIFIED", "EXP-018"), "SYS-004": ("VERIFIED", "EXP-018"), "SYS-005": ("VERIFIED", "EXP-018"),
    "SYS-006": ("VERIFIED", "EXP-015; " + _T + "unit/test_day2_operations.py"),
    "SYS-007": ("VERIFIED", "EXP-016; " + _T + "unit/test_day2_operations.py"),
    "SYS-008": ("VERIFIED", "EXP-015 (owned processes only; PID-reuse guard tested in unit/test_day2_operations.py)"),
    "SYS-009": ("VERIFIED", "EXP-017"), "SYS-010": ("VERIFIED", "EXP-018"), "SYS-011": ("VERIFIED", "EXP-019"),
    "SYS-012": ("VERIFIED", "EXP-004"), "SYS-013": ("VERIFIED", "EXP-003"),
    "SYS-014": ("VERIFIED", "EXP-003 (read-only apt-cache policy query; nothing installed)"),
    "SYS-015": ("VERIFIED", "EXP-059 (who; journalctl --user)"),
    "FS-001": ("VERIFIED", "EXP-006"), "FS-002": ("VERIFIED", "EXP-005, EXP-006"),
    "FS-003": ("VERIFIED", "EXP-007"), "FS-004": ("VERIFIED", "EXP-007"), "FS-005": ("VERIFIED", "EXP-008"),
    "FS-006": ("VERIFIED", "EXP-013 (chown in the lab container); EXP-010 (chgrp to own group, chown EPERM)"),
    "FS-008": ("VERIFIED", "EXP-014"), "FS-009": ("VERIFIED", "EXP-013"), "FS-010": ("VERIFIED", "EXP-010 (lsattr)"),
    "FS-011": ("VERIFIED", "EXP-020"), "FS-020": ("VERIFIED", "EXP-058"), "FS-021": ("VERIFIED", "EXP-048"),
    "SEC-001": ("VERIFIED", "EXP-011 (lab container)"), "SEC-002": ("VERIFIED", "EXP-011 (lab container)"),
    "SEC-003": ("VERIFIED", "EXP-012 (lab container)"), "SEC-005": ("VERIFIED", "EXP-013 (lab container)"),
    "SEC-019": ("VERIFIED", "EXP-058"),
    "SEC-004": ("IN_PROGRESS", "EXP-011: su between lab accounts verified (root -> user; user without password "
                "refused); becoming root via su needs a TTY password prompt and sudo is not configured: guided later"),
    "NEG-06": ("VERIFIED", _T + "security/test_storage_guard.py (definitions naming /dev/sd*, /dev/nvme*, /mnt/c "
               "rejected at load; disks resolved by serial and size only); unit/test_workspace_guards.py"),
    "SAFE-11": ("VERIFIED", _T + "security/test_storage_guard.py; unit/test_workspace_guards.py::test_dangerous_targets"),
    "TST-01": ("VERIFIED", D2 + "276 unit-marked cases (590 collected in total)"),
    "TST-02": ("VERIFIED", D2 + "197 integration-marked cases (stretch 30)"),
    "TST-03": ("VERIFIED", D2 + "152 security-marked cases (stretch 25)"),
    "TST-05": ("IN_PROGRESS", D2 + "9 regression-marked cases (stretch 15); review-finding regressions added"),
    "TST-06": ("VERIFIED", D2 + "34 cli-marked cases (stretch 10)"),
    "TST-07": ("IN_PROGRESS", D2 + "590 collected / 590 passed (make check); counted again at G7"),
    "GATE-G2": ("DONE", "G2 PASS 2026-12-08 (internal self-review, not external): docs/history/development/DAY_02_FINAL_REPORT.md; "
                "docs/history/day2/g2_verification_2026-12-08.txt"),
})

# ---- Day 3 (2026-12-08) ------------------------------------------------------------------
D3 = "Day 3 2026-12-08: "
D3_RECORD = "docs/history/day3/g3_verification_2026-12-08.txt"
D3_SUITE = "suite run 20261208T114013Z-24a8159a (linuxforge run --suite day3 in the default Compose lab: PASS=5, 5/5 bundles verified; local, git-ignored; " + D3_RECORD + ")"
D3_BUNDLES = {
    "EXP-028": "20261208T114013Z-79046ec6", "EXP-029": "20261208T114015Z-314eb4bf",
    "EXP-033": "20261208T114017Z-510a5cb1", "EXP-034": "20261208T114019Z-f7ed57f1",
    "EXP-035": "20261208T114020Z-d8884cff",
}  # fmt: skip
_D3_TEST = _T + "docker/test_default_lab.py (up -> experiments -> down, twice from clean state)"
for _exp, _run in D3_BUNDLES.items():
    STATUS_UPDATES[_exp] = ("VERIFIED", f"default Compose lab PASS, bundle {_run} verified; {D3_SUITE}; {_D3_TEST}")
STATUS_UPDATES.update({
    "CLI-06": ("VERIFIED", _T + "docker/test_default_lab.py; " + D3_RECORD + " (lab up twice from clean state; CLI --json)"),
    "CLI-18": ("VERIFIED", _T + "docker/test_default_lab.py; " + D3_RECORD + " (lab down verified by label, no residue)"),
    "CLI-13": ("VERIFIED", _T + "cli/test_cli.py; unit/test_history_suites.py; history --suite-run queries in "
               "docs/history/day2/g2_verification_2026-12-08.txt and " + D3_RECORD + " (implemented Day 2, status corrected Day 3)"),
    "PKG-11": ("VERIFIED", "pyproject.toml, requirements.lock, Makefile (lab-images), laboratories/compose.yaml "
               "(packaged in the wheel; wheel lab up/run/down in " + D3_RECORD + "); " + _T + "security/test_lab_compose.py"),
    "NET-006": ("VERIFIED", "EXP-029 (A, CNAME, PTR, NXDOMAIN, REFUSED for outside names)"),
    "NET-008": ("VERIFIED", "EXP-028 (TCP connect checks, closed port refused); EXP-029 (UDP DNS queries)"),
    "NET-009": ("VERIFIED", "EXP-028 (service reachability; no egress from the internal backend)"),
    "NET-013": ("VERIFIED", "EXP-033 (key-only login, password refused, pinned host key enforced)"),
    "NET-001": ("IN_PROGRESS", D3 + "lab client interfaces/addresses verified (EXP-028); host read-only interface "
                "inspection (class A) not yet implemented"),
    "NET-002": ("IN_PROGRESS", D3 + "IPv4 addressing in the lab verified (EXP-028); IPv6 not covered yet"),
    "NET-007": ("IN_PROGRESS", D3 + "lab host names resolve forward and reverse (EXP-029); host hostname "
                "management (class A) not yet implemented"),
    "NET-010": ("IN_PROGRESS", D3 + "route table inspection in the lab client verified (EXP-028: no default route); "
                "routing configuration is class C (VM, EXP-032)"),
    "SVC-01": ("VERIFIED", "EXP-034 (HTTP/HTTPS body, certificate verified against the lab CA), EXP-035"),
    "SVC-02": ("VERIFIED", "EXP-035 (PHP + MariaDB: seeded rows, filtered query, injection-shaped input rejected)"),
    "SVC-03": ("VERIFIED", "EXP-033 (authenticated constant commands over SSH)"),
    "SVC-04": ("IN_PROGRESS", D3 + "DNS verified (EXP-029); DHCP is class C (EXP-030, VM)"),
    "SVC-09": ("VERIFIED", "EXP-035 (Experiment Registry: list, filter, register, query, delete in cleanup)"),
    "SVC-10": ("VERIFIED", "EXP-034/035: lab CA is the only trust anchor, host name checked; the system store "
               "rejects the lab certificate; " + _T + "unit/test_lab_package.py (wrong CA, untrusted cert)"),
    "SVC-11": ("IN_PROGRESS", D3 + "backend network internal and DNS non-forwarding verified (EXP-028/029); no "
               "legacy service or DHCP exists yet (EXP-037..042 not implemented)"),
    "SEC-018": ("VERIFIED", "EXP-034, EXP-035 (TLS 1.2+ with verified lab certificate)"),
    "SAFE-03": ("VERIFIED", _T + "security/test_lab_compose.py (cap_drop ALL, no privileged/host namespaces/mounts/"
                "socket, labels, limits); docker/test_default_lab.py; docker/* (run containers); D3-DEF-001 fixed"),
    "SAFE-14": ("VERIFIED", "clients.lab_tls_context (no default store, CERT_REQUIRED, check_hostname); EXP-034/035; "
                + _T + "unit/test_lab_package.py"),
    "SAFE-06": ("NOT_STARTED", "applies when legacy-protocol services exist (EXP-037..042, not implemented on Day 3)"),
    "ADV-01": ("IN_PROGRESS", D3 + "default multi-service Compose lab with limits and internal network verified "
               "(G3); limits enforcement measurement is Day 5"),
    "SUB-S04": ("IN_PROGRESS", D3 + "NET-006/008/009/013 verified; NET-001/002/007/010 partial; class C items in the VM"),
    "SUB-S05": ("IN_PROGRESS", D3 + "SVC-01/02/03/09/10 verified; SVC-04/11 partial; SVC-05..08 not implemented"),
    "TST-01": ("VERIFIED", D3 + "311 unit-marked cases (655 collected in total)"),
    "TST-02": ("VERIFIED", D3 + "199 integration-marked cases (stretch 30)"),
    "TST-03": ("VERIFIED", D3 + "178 security-marked cases (stretch 25)"),
    "TST-06": ("VERIFIED", D3 + "34 cli-marked cases (stretch 10)"),
    "TST-07": ("IN_PROGRESS", D3 + "655 collected / 655 passed (make check); counted again at G7"),
    "GATE-G3": ("DONE", "G3 PASS 2026-12-08 (internal self-review, not external): docs/history/development/DAY_03_FINAL_REPORT.md; " + D3_RECORD),
})

# ---- Day 4 (2026-12-08) ------------------------------------------------------------------
D4 = "Day 4 2026-12-08: "
D4_RECORD = "docs/history/day4/g4_verification_2026-12-08.txt"
D4_SUITE = ("suite run 20261208T121527Z-76e43568 (linuxforge run --suite day4 with the default lab up: PASS=5, "
            "5/5 bundles verified with separated timings; local, git-ignored; " + D4_RECORD + ")")
D4_BUNDLES = {
    "FLT-07": ("20261208T121527Z-71410e2b", "owned workspace file"),
    "FLT-06": ("20261208T121527Z-976aa380", "owned workspace file"),
    "FLT-02": ("20261208T121527Z-8c3aaa49", "owned loopback responder"),
    "FLT-10": ("20261208T121527Z-49dcad3c", "the run's rootless lab container"),
    "FLT-01": ("20261208T121530Z-5fb30527", "default Compose lab web service"),
}  # fmt: skip
_D4_TESTS = (_T + "integration/test_recovery_engine.py (17), unit/test_fault_operations.py (22), "
             "docker/test_fault_scenarios.py (FLT-10), docker/test_default_lab.py (FLT-01)")
for _flt, (_run, _where) in D4_BUNDLES.items():
    STATUS_UPDATES[_flt] = ("VERIFIED", f"{_where}: fault confirmed, detected, recovered, verified; bundle {_run} "
                            f"verified; {D4_SUITE}; {_D4_TESTS}")
_REC = {
    "REC-001": "baseline outputs captured before injection (reserved output `baseline`)",
    "REC-002": "health checks on the baseline probe; unhealthy baseline -> ERROR, nothing injected",
    "REC-003": "every fault_* operation returns `confirmed`; unconfirmed -> FAIL",
    "REC-004": "probe polled until a health check fails or a probe error; undetected -> FAIL",
    "REC-005": "detection timing in recovery.json and metrics.csv",
    "REC-006": "recovery action invoked per attempt",
    "REC-007": "restoration timing in recovery.json and metrics.csv",
    "REC-008": "max_attempts <= 5, poll interval and detect/restore timeouts bounded by the schema",
    "REC-009": "health checks pass again after recovery (functional, not restart-only)",
    "REC-010": "verify steps (checksum, mode, PID differs, file SHA-256 in the container) asserted",
    "REC-011": "cleanup restores the original test configuration (lab service start, container removal)",
    "REC-012": "cleanup verified and timed; failed cleanup -> FAIL",
}
for _rid, _what in _REC.items():
    STATUS_UPDATES[_rid] = ("VERIFIED", f"core/recovery.py + lifecycle: {_what}; FLT-01/02/06/07/10 PASS ({D4_RECORD}); "
                            + _T + "integration/test_recovery_engine.py")
STATUS_UPDATES.update({
    "EVD-009": ("VERIFIED", "recovery.json (phases, timings, attempts, cleanup) in every FLT bundle; "
                "recovery.<timing> rows in metrics.csv; " + D4_RECORD + "; " + _T + "cli/test_cli.py"),
    "CLI-11": ("VERIFIED", _T + "cli/test_cli.py (fault --list/--json/--dry-run/run, usage errors); " + D4_RECORD),
    "TST-04": ("VERIFIED", D4 + "40 recovery cases: 17 engine (integration/test_recovery_engine.py), 22 fault "
               "operations (unit/test_fault_operations.py), 1 docker FLT-10 (stretch 20)"),
    "TST-09": ("VERIFIED", _T + "integration/test_recovery_engine.py::test_recovery_failure_is_fail_and_cleanup_"
               "still_restores and ::test_cleanup_failure_is_fail_even_after_recovery; " + D4_RECORD),
    "TST-10": ("VERIFIED", _T + "integration/test_recovery_engine.py::test_interrupt_during_detection_is_error_and_"
               "cleanup_restores; repeatability: suite faults run 3x in " + D4_RECORD),
    "SUB-S08": ("IN_PROGRESS", D4 + "FLT-01/02/06/07/10 verified (minimum 5 met); FLT-03/04/05/08/09 not implemented"),
    "SUB-S09": ("VERIFIED", D4 + "REC-001...REC-012 verified (core/recovery.py; " + D4_RECORD + ")"),
    "TST-01": ("VERIFIED", D4 + "333 unit-marked cases (705 collected in total)"),
    "TST-02": ("VERIFIED", D4 + "216 integration-marked cases (stretch 30)"),
    "TST-06": ("VERIFIED", D4 + "44 cli-marked cases (stretch 10)"),
    "TST-07": ("IN_PROGRESS", D4 + "705 collected / 705 passed (make check in " + D4_RECORD + "); counted again at G7"),
    "GATE-G4": ("DONE", "G4 PASS 2026-12-08 (internal self-review, not external): docs/history/development/DAY_04_FINAL_REPORT.md; " + D4_RECORD),
})

# ---- Day 5 (2026-12-08) ------------------------------------------------------------------
D5 = "Day 5 2026-12-08: "
D5_RECORD = "docs/history/day5/g5_verification_2026-12-08.txt"
D5_CAMPAIGNS = {  # tracked copies: docs/evidence/benchmarks/<campaign-id>/ (3 warm-ups + 30 trials, all PASS)
    "BENCH-01": "20261208T122721Z-92b1bd71", "BENCH-02": "20261208T122734Z-741653a6",
    "BENCH-03": "20261208T122724Z-af9545b3", "BENCH-04": "20261208T122918Z-2cda4439",
    "BENCH-05": "20261208T122739Z-8dadae67", "BENCH-06": "20261208T122730Z-17df5f37",
    "BENCH-08": "20261208T122738Z-0b5b7319",
}  # fmt: skip
for _b, _c in D5_CAMPAIGNS.items():
    STATUS_UPDATES[_b] = ("VERIFIED", f"qualifying campaign {_c} (3 warm-ups + 30 measured trials, PASS, raw trials.csv): "
                          f"docs/evidence/benchmarks/{_c}/; {D5_RECORD}")
_RERUN = {"BENCH-01": "20261208T125625Z-d46ccb0d", "BENCH-03": "20261208T125628Z-4dee6613",
          "BENCH-06": "20261208T125635Z-b71a57d9"}
for _b in _RERUN:
    STATUS_UPDATES[_b] = (STATUS_UPDATES[_b][0], STATUS_UPDATES[_b][1] + " (re-run on the gate commit 948811c, also qualifying: " + _RERUN[_b] + ")")
_BM = _T + "unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/"
STATUS_UPDATES.update({
    "BENCH-07": ("NOT_STARTED", "needs FLT-08/09 (not implemented); listed as planned by `linuxforge benchmark --list`"),
    "BM-01": ("VERIFIED", "campaign.json 'environment': OS, kernel, CPU model, logical CPUs, RAM, WSL, Python, dependency "
              "versions, LinuxForge version + git commit/dirty, Docker mode, target definition SHA-256; " + _BM),
    "BM-02": ("VERIFIED", "3 warm-ups recorded in trials.csv, excluded from summary; " + _BM),
    "BM-03": ("VERIFIED", "30 measured trials per campaign; fewer is reported as not qualifying; " + _BM),
    "BM-04": ("VERIFIED", "every trial kept incl. failures and reasons (test_failed_trials_are_kept...); " + _BM),
    "BM-05": ("VERIFIED", "time.monotonic_ns() for all elapsed times; " + _BM),
    "BM-06": ("VERIFIED", "median/min/max/P95 nearest rank; P99 refused below 100 observations (test); " + _BM),
    "BM-07": ("VERIFIED", "confirmation/detection/restoration/cleanup separate columns (BENCH-02..06); " + _BM),
    "BM-08": ("VERIFIED", "downtime = detection + restoration with the probe poll interval stated "
              "(downtime_resolution_seconds); " + _BM),
    "BM-09": ("VERIFIED", "getrusage CPU (self, children) and ru_maxrss with the method and its caveats stated; " + _BM),
    "BM-10": ("VERIFIED", "'limitations' in every campaign.json and report.html: this host only, no extrapolation; " + _BM),
    "SUB-S11": ("IN_PROGRESS", D5 + "7 of 8 BENCH campaigns verified (BENCH-07, STR, not implemented); BM-01..10 verified"),
    "EVD-008": ("VERIFIED", "benchmark campaign directories written and verified like bundles (kind 'campaign'); "
                + _T + "unit/test_benchmark.py; " + D5_RECORD),
    "EVD-010": ("VERIFIED", "cleanup.json in every bundle (steps, problems, workspace, Docker resources, verified) since "
                "Day 1; rendered in report.html; " + _T + "integration/test_lifecycle.py (status corrected Day 5)"),
    "EVD-011": ("VERIFIED", "JSON (result/assertions/recovery/cleanup/environment), CSV (metrics, trials, summary) and "
                "HTML (report.html in every new bundle and campaign); " + _T + "security/test_report_escaping.py"),
    "EVD-015": ("VERIFIED", "evidence/report.py: Jinja2 autoescape, CSP default-src 'none', no script/external "
                "resource; hostile-content audit tests in " + _T + "security/test_report_escaping.py; " + D5_RECORD),
    "SUB-S12": ("VERIFIED", D5 + "EVD-001...015 verified"),
    "CLI-12": ("VERIFIED", _T + "unit/test_benchmark.py::test_benchmark_cli; campaigns in " + D5_RECORD),
    "CLI-14": ("VERIFIED", _T + "security/test_report_escaping.py (report command html/json, refusals, tampered "
               "bundle); " + D5_RECORD),
    "CLI-15": ("VERIFIED", _T + "cli/test_cli.py (coverage counts only intact, current PASS evidence); " + D5_RECORD),
    "EXP-053": ("VERIFIED", "run container deployment: 7 namespaces isolated, loopback only, init PID 1, capabilities "
                "below the host bounding set; bundle 20261208T125641Z-3305ba8d verified (suite run "
                "20261208T125641Z-a88e9953, " + D5_RECORD + "); " + _T + "docker/test_virtualization.py"),
    "EXP-054": ("VERIFIED", "cgroup v2 limits read back and enforced: forks refused below pids.max 128, 256 MiB "
                "allocation OOM-killed (exit 137) under memory.max 128 MiB, container survives; bundle "
                "20261208T125644Z-ba365f8f verified (" + D5_RECORD + "); " + _T + "docker/test_virtualization.py"),
    "ADV-01": ("VERIFIED", "default multi-service Compose lab (G3) + limits enforced (EXP-054) + networking "
               "(EXP-028/029); " + D5_RECORD),
    "ADV-04": ("VERIFIED", "namespaces (EXP-053) and bounded cgroup resources (EXP-054) verified; io.max unsupported "
               "in rootless mode (R-24)"),
    "ADV-02": ("DEMONSTRATED", "guided: docs/case_studies/kvm_qemu_guide.md with recorded host evidence (KVM probe, "
               "Rocky 9 boot docs/history/day1/rocky_vm_qualification_2026-12-08.txt); not counted as verified"),
    "ADV-05": ("DOCUMENTED", "docs/case_studies/kubernetes_guide.md (manifests, walkthrough); no cluster, nothing run"),
    **{a: ("DOCUMENTED", f"case study docs/case_studies/{f} (internal review only)") for a, f in (
        ("ADV-03", "hypervisors_virtualbox_xen.md"), ("ADV-06", "contiki.md"), ("ADV-07", "riot.md"),
        ("ADV-08", "freertos.md"), ("ADV-09", "tinyos.md"), ("ADV-10", "public_cloud.md"),
        ("ADV-11", "openstack.md"), ("ADV-12", "serverless_multitenancy.md"))},
    "SUB-S10": ("IN_PROGRESS", D5 + "ADV-01/04 verified; ADV-02 demonstrated; ADV-03/05..12 documented; EXP-055/056/057 "
                "(class C) not implemented"),
    "TST-01": ("VERIFIED", D5 + "348 unit-marked cases (733 collected in total)"),
    "TST-02": ("VERIFIED", D5 + "218 integration-marked cases (stretch 30)"),
    "TST-03": ("VERIFIED", D5 + "187 security-marked cases (stretch 25)"),
    "TST-06": ("VERIFIED", D5 + "47 cli-marked cases (stretch 10)"),
    "TST-07": ("IN_PROGRESS", D5 + "733 collected / 733 passed (make check on 948811c in " + D5_RECORD + "); counted again at G7"),
    "GATE-G5": ("IN_PROGRESS", "G5 gate checks PASS on 948811c (internal self-review, not external): "
                "docs/history/development/DAY_05_FINAL_REPORT.md; " + D5_RECORD + "; final decision after the Days 1-5 retrospective audit"),
})

# ---- Days 1-5 retrospective hardening (2026-12-08/09) ---------------------------------------
# Gaps closed in code during the audit and verified by the G1-G5 requalification on db79a8d (dated records in
# docs/history/hardening/; the original gate records are unchanged). Defects: docs/traceability/DEFECT_CLOSURE_MATRIX.csv.
H = "Hardening 2026-12-09: "
HQ = {g: f"docs/history/hardening/g{g}_requalification_2026-12-09.txt" for g in range(1, 6)}
STATUS_UPDATES.update({
    "CORE-004": ("VERIFIED", H + "doctor reports the package manager, native programs and allowlisted programs without "
                 "running them (core/capabilities.py, 2cfc551); " + _T + "unit/test_capabilities_catalogue.py::"
                 "test_core_004_package_discovery_finds_manager_and_programs_without_running_them; doctor in " + HQ[1]),
    "SUB-S01": ("VERIFIED", H + "CORE-001..020 verified (CORE-004 closed by the audit)"),
    "SEC-017": ("VERIFIED", H + "EXP-033 key-only login plus negative control: an ephemeral unauthorized ed25519 key is "
                "refused with no command output (2cfc551); EXP-033 PASS run 20261209T005826Z-6eddc09b in " + HQ[3]),
    "NET-001": ("VERIFIED", H + "lab interfaces (EXP-028) + host interfaces read-only, addresses counted never recorded "
                "(inspect_network_interfaces in EXP-019, 2cfc551); EXP-019 PASS run 20261209T005205Z-1cad8885 in " + HQ[2]),
    "NET-002": ("VERIFIED", H + "lab IPv4 (EXP-028) + host IPv4/IPv6 addresses by scope, counted (EXP-019); "
                "EXP-019 PASS run 20261209T005205Z-1cad8885 in " + HQ[2]),
    "NET-007": ("VERIFIED", H + "lab names forward/reverse (EXP-029) + host name properties (set, RFC 1123 valid, "
                "consistent with /etc/hostname and /etc/hosts; the name never recorded; inspect_hostname, 91aca5f) "
                "in EXP-019 PASS 20261209T005205Z-1cad8885 (" + HQ[2] + "); changing the host name is out of scope"),
    "SUB-S04": ("IN_PROGRESS", H + "NET-001/002/006/007/008/009/013 verified; NET-010 partial; class C items in the VM"),
    "SUB-S07": ("IN_PROGRESS", H + "SEC-001/002/003/005/017/019 verified; SEC-004 partial; SELinux/firewalld class C "
                "(not attempted)"),
    "SAFE-09": ("VERIFIED", H + "redaction incl. host IPv6/MAC (HRD-012), strict manifest JSON and record agreement "
                "(HRD-008..011), HTML autoescape + CSP, inert terminal output (HRD-025); " + _T + "security/"
                "test_report_escaping.py, test_evidence_tamper.py, test_evidence_verify_paths.py; G3 leak scan 0 in "
                + HQ[3]),
    "SAFE-12": ("VERIFIED", H + "refusals tested: missing capability -> BLOCKED before execution, unverified cleanup "
                "-> FAIL, unproven stale-workspace ownership left in place (HRD-004), unlabelled containers never "
                "removed; " + _T + "integration/test_lifecycle.py, unit/test_workspace_guards.py, "
                "unit/test_docker_backend_paths.py"),
    "TST-01": ("VERIFIED", H + "414 unit-marked cases (1102 collected in total)"),
    "TST-02": ("VERIFIED", H + "255 integration-marked cases (stretch 30)"),
    "TST-03": ("VERIFIED", H + "438 security-marked cases (stretch 25)"),
    "TST-05": ("VERIFIED", H + "112 regression-marked cases (stretch 15): every HRD/DEF regression test named in "
               "docs/traceability/DEFECT_CLOSURE_MATRIX.csv carries the marker"),
    "TST-06": ("VERIFIED", H + "49 cli-marked cases (stretch 10)"),
    "TST-07": ("IN_PROGRESS", H + "1102 collected / 1102 passed (G1..G5 requalification on db79a8d, " + HQ[1]
               + "); counted again at G7"),
    "GATE-G5": ("DONE", "G5 PASS: checks PASS on 948811c pre-audit (" + D5_RECORD + "), Days 1-5 retrospective "
                "audit closed 28 defects, G1-G5 requalified PASS on db79a8d (" + HQ[5] + "); internal self-review, not "
                "external; docs/history/development/POST_AUDIT_GATES.md"),
})

# ---- Day 6 (2026-12-09) ------------------------------------------------------------------
D6 = "Day 6 2026-12-09: "
D6_RECORD = "docs/history/day6/g6_verification_2026-12-09_r2.txt"  # run 1 (FAIL, D6-DEF-002) kept as ..._2026-12-09.txt
STATUS_UPDATES.update({
    "TST-07": ("IN_PROGRESS", D6 + "1102 collected / 1102 passed (make check on 6fcbc94, " + D6_RECORD
               + "); counted again at G7"),
    "TST-08": ("VERIFIED", D6 + "JUnit totals executed 1102 / passed 1102 / failed 0 / errors 0 / skipped 0, plus "
               "per-marker collected counts (scripts/g6_verify.sh; " + D6_RECORD + ")"),
    "TST-12": ("VERIFIED", D6 + "vm marker reported on its own line (0 tests in 1.0; the Rocky VM is boot-qualified "
               "separately: docs/history/day1/rocky_vm_qualification_2026-12-08.txt); " + D6_RECORD),
    "TST-13": ("VERIFIED", D6 + "local CI logs kept (docs/history/day6/ci_local_2026-12-09.txt, ..._r2.txt) and coverage "
               "summaries (docs/history/hardening/coverage_2026-12-09.json); hosted CI logs do not exist (not run)"),
    "TST-14": ("VERIFIED", D6 + "make ci deselects Docker/VM tests and the record reports them as '37 deselected (not "
               "passed)'; hosted CI recorded as NOT RUN; " + D6_RECORD),
    "TST-11": ("IMPLEMENTED", ".github/workflows/ci.yml - NOT RUN on hosted runners (push not approved); its steps "
               "run locally by `make ci` (PASS in " + D6_RECORD + ")"),
    "PKG-03": ("VERIFIED", D6 + "wheel carries every experiments/*.yaml (catalogue + suites), the 27 Bash lab "
               "scripts and compose.yaml (none missing); reports are rendered from package code; " + D6_RECORD),
    "PKG-05": ("DONE", D6 + "README 'Supported platforms and prerequisites' (one verified host; requirements table)"),
    "PKG-07": ("DONE", D6 + "README and docs/limitations.md: no claim that other distributions are supported"),
    "PKG-10": ("IN_PROGRESS", D6 + "README, ARCHITECTURE, SECURITY, CONTRIBUTING, LIMITATIONS, CHANGELOG present; "
               "RELEASE_NOTES is Day 7"),
    "PKG-06": ("VERIFIED", D6 + "wheel installed with the pinned set on CPython 3.12.16/3.13.18/3.14.4, 1065 "
               "non-Docker tests pass against the installed package, EXP-001/002/009 run + verified outside the "
               "checkout; sdist install runs EXP-002 + verify (" + D6_RECORD + ")"),
    "SAFE-10": ("DONE", D6 + "stated in README, SECURITY.md and docs/limitations.md"),
    "GATE-G6": ("DONE", "G6 PASS 2026-12-09 (internal self-review, not external): 0 open Critical/High defects, "
                "1102 tests passed, clean install on 3.12-3.14, make ci PASS; docs/history/development/DAY_06_FINAL_REPORT.md; " + D6_RECORD),
})

D7 = "Day 7 2026-12-09: "
D7_RECORD = "docs/history/day7/g7_verification_2026-12-09_r2.txt"  # run 1 (D7-DEF-002) kept as ..._2026-12-09.txt
_ACC = "docs/release/qualification/RELEASE_ACCEPTANCE.md; " + D7_RECORD
STATUS_UPDATES.update({
    # Release acceptance A01-A20 (scripts/g7_verify.sh). CONDITION items need the owner's disposition and are
    # never shown as VERIFIED here.
    "ACC-A01": ("VERIFIED", D7 + "wheel + sdist built twice byte-identical; wheel installed with the lock on CPython "
                "3.12.16 and 3.14.4, sdist installed; linuxforge --version 1.0.0rc1; " + _ACC),
    "ACC-A02": ("VERIFIED", D7 + "cli-marked tests pass (CLI-01..18 forms of the 12 commands; exit codes); " + _ACC),
    "ACC-A03": ("VERIFIED", D7 + "schema/allowlist negative tests pass; " + _ACC),
    "ACC-A04": ("VERIFIED", D7 + "lab down/up from clean twice: 5 containers, DB healthy, ports on 127.0.0.1; " + _ACC),
    "ACC-A05": ("VERIFIED", D7 + "full catalogue re-run on 1.0.0rc1: 36/36 PASS, coverage verified_here 36, 0 "
                "stale; 25 SCR scripts + 2 helpers, 139 script tests; " + _ACC),
    "ACC-A06": ("VERIFIED", D7 + "FLT-01/02/06/07/10 PASS on 1.0.0rc1 with detected/recovered/phase timings in "
                "recovery.json; " + _ACC),
    "ACC-A07": ("VERIFIED", D7 + "executor, allowlist and hostile-parameter tests pass; " + _ACC),
    "ACC-A08": ("VERIFIED", D7 + "EXP-054 PASS 10/10 (pids.max fork refusal, OOM kill under memory.max); " + _ACC),
    "ACC-A09": ("VERIFIED", D7 + "after the run: 0 labelled containers/networks/volumes, 0 workspace dirs; " + _ACC),
    "ACC-A10": ("VERIFIED", D7 + "docs/traceability/DEFECT_CLOSURE_MATRIX.csv: 0 Critical, every defect CLOSED; " + _ACC),
    "ACC-A11": ("IN_PROGRESS", D7 + "no known open High defect (4 High, all CLOSED), but the criterion's method is an "
                "independent security review and only internal self-review exists (A10): owner disposition; " + _ACC),
    "ACC-A12": ("VERIFIED", D7 + "release evidence and tracked campaigns verify; a tampered copy is rejected; " + _ACC),
    "ACC-A13": ("VERIFIED", D7 + "7 qualifying campaigns (3 warm-ups + 30 trials, environment, summary.csv); " + _ACC),
    "ACC-A14": ("VERIFIED", D7 + "build_matrices.py --check; every row has a status; DEMO/CASE never VERIFIED; " + _ACC),
    "ACC-A15": ("VERIFIED", D7 + "alternative path of the criterion: hosted CI NOT RUN (push not approved, A9) is "
                "stated in README/LIMITATIONS/ci.yml; the same steps PASS locally (make ci); " + _ACC),
    "ACC-A16": ("VERIFIED", D7 + "fresh clone, every README command exit 0, no residue "
                "(docs/history/day7/quickstart_rerun_2026-12-09.txt; README unchanged since); " + _ACC),
    "ACC-A17": ("VERIFIED", D7 + "Apache-2.0 LICENSE; 15 runtime components MIT/BSD/ISC/PSF-2.0, none copyleft or "
                "unknown (docs/release/sbom.cdx.json); " + _ACC),
    "ACC-A18": ("IN_PROGRESS", D7 + "separate internal review passes only (A10); no independent review: OUTSTANDING "
                "for owner disposition (docs/history/development/POST_AUDIT_GATES.md section 5); " + _ACC),
    "ACC-A19": ("IN_PROGRESS", D7 + "private academic report, removed from the public software tree by owner decision; historical "
                "outputs; student details/certificate and rendering to ~25-30 pages remain; " + _ACC),
    "ACC-A20": ("IN_PROGRESS", D7 + "scripted rehearsal PASS (docs/history/day7/demo_rehearsal_2026-12-09.txt); the narrated "
                "5-8 min presenter rehearsal is not yet done; " + _ACC),
    "GATE-G7": ("IN_PROGRESS", D7 + "A01-A20 evaluated, none FAIL; recommendation CONDITIONAL GO; awaiting owner "
                "release decision and A11/A18/A19/A20 dispositions; " + _ACC),
    # Release deliverables (MDP p.20-21)
    "REL-01": ("DONE", D7 + "README: quick start, architecture diagram, catalogue, benchmark chart from real data, "
               "CI status, demo transcript (scripted; no screen recording made)"),
    "REL-03": ("DONE", D7 + "requirements.lock (exact versions, no hashes: docs/limitations.md)"),
    "REL-04": ("DONE", D7 + "docs/release/sbom.cdx.json (CycloneDX 1.5, runtime components; scripts/sbom.py)"),
    "REL-05": ("DONE", D7 + "SECURITY.md and docs/safety-boundaries.md"),
    "REL-06": ("DONE", D7 + "CONTRIBUTING.md"),
    "REL-07": ("DONE", D7 + "CHANGELOG.md (Days 1-7)"),
    "REL-08": ("VERIFIED", D7 + "dist/ wheel + sdist built reproducibly and installed (A01); local only, not "
               "published; " + D7_RECORD),
    "REL-09": ("DONE", D7 + "docs/evidence/runs: 6 bundles scanned for user/host/home/host IP/MAC/keys (none) "
               "and verified"),
    "REL-10": ("DONE", D7 + "docs/release/SHA256SUMS (wheel, sdist, SBOM) written by scripts/g7_verify.sh"),
    "REL-11": ("DONE", D7 + "no roadmap: README/RELEASE_NOTES maintenance statement"),
    "REL-12": ("IN_PROGRESS", D7 + "report written; student completion and rendering remain (ACC-A19)"),
    "REL-13": ("DONE", D7 + "private academic presentation (not distributed): the 14 prescribed slides, offline"),
    "REL-14": ("IN_PROGRESS", D7 + "scripts/demo.sh + docs/demo-runbook.md cover doctor, FS+Bash, HTTPS+DB, "
               "owned fault, restoration; live narrated demo not yet given"),
    "REL-15": ("DONE", D7 + "maintenance statement in README, RELEASE_NOTES and the academic report"),
    "REL-16": ("VERIFIED", D7 + "offline scripted rehearsal: every step exit 0 (docs/history/day7/demo_rehearsal_2026-12-09.txt)"),
    "PKG-10": ("DONE", D7 + "README, ARCHITECTURE, SECURITY, CONTRIBUTING, LIMITATIONS, CHANGELOG, RELEASE_NOTES"),
    # Metrics (verified values only; minimum / target / stretch from the MDP)
    "MET-01": ("VERIFIED", D7 + "36 verified on 1.0.0rc1 (min 30 met; target 45 not met); " + D7_RECORD),
    "MET-02": ("VERIFIED", D7 + "25 SCR scripts (target 25 met); " + D7_RECORD),
    "MET-03": ("VERIFIED", D7 + "5 verified fault scenarios (min 5 met; target 8 not met); " + D7_RECORD),
    "MET-04": ("VERIFIED", D7 + "make check 1103 collected / 1103 passed (stretch 150+ met); " + D7_RECORD),
    "MET-05": ("VERIFIED", D7 + "7 qualifying campaigns (target 5 met; stretch 8 not met); " + D7_RECORD),
    "MET-06": ("VERIFIED", D7 + "2 tested backends: native and rootless Docker (target 2 met; VM guided only)"),
    "MET-07": ("DONE", D7 + "all 6 units mapped in SYLLABUS_TRACEABILITY_MATRIX (mapped is not verified)"),
    "MET-08": ("DONE", D7 + "all 13 practical categories mapped (mapped is not verified; LAB04 storage blocked)"),
    "TST-07": ("VERIFIED", D7 + "make check on 97f8e59 (1.0.0rc1): 1103 collected / 1103 passed / 0 failed / 0 skipped; "
               + D7_RECORD),
})


TRACE_STATUS_UPDATES: dict[str, tuple[str, str]] = {
    "U4-14": ("VERIFIED", "EXP-002 PASS with verified evidence (Day 1)"),
    "U2-09": ("VERIFIED", "EXP-001, EXP-002 (Day 1), EXP-004 (Day 2) verified"),
    "U4-11": ("VERIFIED", "EXP-001 (Day 1), EXP-059 (Day 2) verified; host/user names redacted in evidence"),
    "LAB02-07": ("VERIFIED", "EXP-009 (Day 1), EXP-010 (Day 2) verified"),
    # Day 2: experiment coverage verified with evidence (G2 suite run 20261208T093951Z-d62a1240)
    **{tid: ("VERIFIED", "Day 2 experiment(s) PASS with verified evidence") for tid in (
        "U1-03", "U2-06", "U2-07", "U2-08", "U2-14", "U2-15", "U2-16", "U2-17", "U2-18", "U4-01", "U4-02",
        "U4-03", "U4-04", "U4-05", "U4-06", "U4-07", "U4-08", "U4-13", "U4-17", "U4-18", "U4-19", "U4-20",
        "U4-21", "LAB02-01", "LAB02-02", "LAB02-03", "LAB02-04", "LAB02-05", "LAB02-08", "LAB02-09",
        "LAB03-01", "LAB03-02", "LAB03-03", "LAB03-04", "LAB03-05", "LAB03-06", "LAB10-07", "LAB10-08",
        "LAB10-09", "CP-01")},
    "U2-01": ("IN_PROGRESS", "EXP-003 read-only package query verified; installation shown only in disposable env (pending)"),
    "U2-02": ("IN_PROGRESS", "EXP-003 read-only package query verified; installation shown only in disposable env (pending)"),
    "U4-15": ("IN_PROGRESS", "EXP-003 query verified; install/remove needs a networked disposable container (Day 3)"),
    "U4-10": ("IN_PROGRESS", "EXP-011: su between lab accounts verified; su to root needs a TTY prompt (guided later)"),
    "LAB02-06": ("IN_PROGRESS", "EXP-011 users/groups verified; software installation and GRUB part pending/guided"),
    "U4-12": ("IN_PROGRESS", "EXP-020 inspection verified; partitioning EXP-021 BLOCKED (owner authorization)"),
    "LAB04-10": ("IN_PROGRESS", "EXP-020 inspection verified; mkfs EXP-022 BLOCKED (owner authorization)"),
    # Day 3: default Compose lab experiments verified with evidence (G3 suite run, see D3_SUITE)
    **{tid: ("VERIFIED", "Day 3 lab experiment(s) PASS with verified evidence") for tid in (
        "U2-10", "U3-03", "U3-04", "U3-05", "U3-07", "U3-08", "U3-10", "U3-11", "U3-16", "LAB05-01",
        "LAB07-02", "LAB08-02", "LAB09-01", "LAB09-02", "LAB09-03")},
    "U3-01": ("IN_PROGRESS", "EXP-028 verified; EXP-027 (IP configuration) is class C (VM)"),
    "LAB05-04": ("IN_PROGRESS", "SSH CLI access verified (EXP-033); GUI/X11 part is a guided demonstration"),
    # Day 5: Docker deployment/limits verified; case studies documented; KVM guided (never counted as verified)
    **{tid: ("VERIFIED", "EXP-053/054 PASS with verified evidence (Day 5)") for tid in ("U5-16", "U6-19", "LAB12-01")},
    **{tid: ("DOCUMENTED", "case study in docs/case_studies/ (Day 5)") for tid in (
        "U5-13", "U5-14", "U5-15", "U5-18", "U6-01", "U6-02", "U6-03", "U6-04", "U6-05", "U6-06", "U6-07", "U6-08",
        "U6-09", "U6-10", "U6-11", "U6-12", "U6-13", "U6-14", "U6-15", "U6-16", "U6-17", "U6-18", "U6-21", "U6-22",
        "U6-23", "U6-24", "U6-25", "LAB13-01", "LAB13-02", "LAB13-03", "CP-07")},
    **{tid: ("DOCUMENTED", "docs/case_studies/kubernetes_guide.md; EXP-057 not run (no cluster)") for tid in (
        "U6-20", "LAB12-02")},
    **{tid: ("DEMONSTRATED", "docs/case_studies/kvm_qemu_guide.md + recorded Rocky 9 KVM boot; EXP-056 not "
             "implemented") for tid in ("U5-17", "CP-03")},
    "CP-06": ("IN_PROGRESS", "Docker part verified (EXP-053/054); Kubernetes part documented only"),
    # Day 7: Unit 1 concepts as a case study (documentation only; never counted as verified)
    **{tid: ("DOCUMENTED", "case study docs/case_studies/open_source_software.md (Day 7)") for tid in (
        "U1-01", "U1-02", "U1-04", "U1-05", "U1-06", "U1-07")},
}


def apply_status_updates() -> list[str]:
    errs = []
    by_id = {r["req_id"]: r for r in reqs}
    for rid, (status, evidence) in STATUS_UPDATES.items():
        if rid not in by_id:
            errs.append(f"status update for unknown requirement {rid}")
            continue
        by_id[rid]["status"], by_id[rid]["evidence"] = status, evidence
    tby = {t["trace_id"]: t for t in trace}
    for tid, (status, note) in TRACE_STATUS_UPDATES.items():
        if tid not in tby or status not in STATUS:
            errs.append(f"bad trace status update {tid}")
            continue
        tby[tid]["actual_status"] = status
        tby[tid]["limitation"] = (tby[tid]["limitation"] + "; " if tby[tid]["limitation"] else "") + note
    return errs


# =============================================================== validation
def validate() -> list[str]:
    errs = []
    ids = [r["req_id"] for r in reqs]
    if len(ids) != len(set(ids)):
        errs.append("duplicate requirement IDs")
    count = lambda p: sum(1 for i in ids if re.fullmatch(p, i))
    expected = {r"SUB-S\d\d": 12, r"CORE-\d{3}": 20, r"SYS-\d{3}": 15, r"FS-\d{3}": 21, r"NET-\d{3}": 18,
                r"SCR-\d\d": 25, r"SEC-\d{3}": 20, r"FLT-\d\d": 10, r"REC-\d{3}": 12, r"ADV-\d\d": 12,
                r"BENCH-\d\d": 8, r"EVD-\d{3}": 15, r"EXP-\d{3}": 60, r"GATE-G\d": 7, r"ACC-A\d\d": 20, r"MET-\d\d": 8}
    for p, n in expected.items():
        if count(p) != n:
            errs.append(f"{p}: expected {n}, found {count(p)}")
    vm = [r["req_id"] for r in reqs if r["category"] == "Experiment" and r["env_class"] == "C"]
    if len(vm) != 18:
        errs.append(f"VM-dependent experiments: expected 18, found {len(vm)}")
    if sum(1 for r in reqs if r["category"] == "Experiment" and "Disposable VM" in r["notes"]) != 18:
        errs.append("plan_env 'Disposable VM / guided' count != 18")
    mins = lambda cat: sum(1 for r in reqs if r["category"] == cat and r["priority"] == "MIN")
    if mins("Experiment") < 30: errs.append("fewer than 30 MIN experiments")
    if mins("Bash script") - 2 < 15: errs.append("fewer than 15 MIN scripts")
    if mins("Fault") != 5: errs.append("MIN faults != 5")
    if mins("Benchmark") < 3: errs.append("fewer than 3 MIN benchmarks")
    for r in reqs:
        for f, voc in (("priority", PRIORITY), ("env_class", ENV), ("coverage_planned", COVERAGE), ("status", STATUS)):
            if r[f] not in voc:
                errs.append(f"{r['req_id']}: bad {f} {r[f]!r}")
    idset = set(ids)
    units = {t["area"][:2] for t in trace if t["area"].startswith("U")}
    labs = {t["trace_id"][:5] for t in trace if t["trace_id"].startswith("LAB")}
    if units != {"U1", "U2", "U3", "U4", "U5", "U6"}: errs.append(f"units mapped: {sorted(units)}")
    if len(labs) != 13: errs.append(f"practical categories mapped: {len(labs)}")
    tids = [t["trace_id"] for t in trace]
    if len(tids) != len(set(tids)): errs.append("duplicate trace IDs")
    for t in trace:
        if t["coverage_planned"] not in TRACE_COV: errs.append(f"{t['trace_id']}: bad coverage")
        for ref in filter(None, (t["requirement_ids"] + ";" + t["experiment_ids"]).split(";")):
            if ref not in idset: errs.append(f"{t['trace_id']}: unresolved reference {ref}")
        if t["coverage_planned"] not in ("REF",) and not (t["requirement_ids"] or t["experiment_ids"] or t["coverage_planned"] in ("CASE", "DEMO")):
            errs.append(f"{t['trace_id']}: IMPL row without requirement or experiment")
    return errs


def fill_trace_paths():
    expdir = {r["req_id"]: re.search(r"dir=(\S+?)/?;?(\s|$)", r["notes"]).group(1) for r in reqs if r["category"] == "Experiment"}
    for t in trace:
        if not t["planned_artifact"]:
            parts = [f"{expdir[e]}/{e}.yaml" for e in filter(None, t["experiment_ids"].split(";"))]
            parts += [f"scripts/bash_lab/{s.lower()}.sh" for s in filter(None, t["requirement_ids"].split(";")) if re.fullmatch(r"SCR-\d\d", s)]
            if t["coverage_planned"] == "DEMO": parts.append("docs/installation/ or docs/experiments/ guided record")
            if t["coverage_planned"] == "CASE" and not parts: parts.append("docs/case_studies/ or docs/syllabus/")
            t["planned_artifact"] = "; ".join(parts) if parts else "-"
        if t["coverage_planned"] in ("IMPL",):
            t["test_evidence_planned"] = "tests/integration + evidence/<run-id>/"
        elif t["coverage_planned"] == "DEMO":
            t["test_evidence_planned"] = "guided record (commands + output), not counted as verified"
        elif t["coverage_planned"] == "CASE":
            t["test_evidence_planned"] = "document review"
        else:
            t["test_evidence_planned"] = "-"


# =============================================================== rendering
def to_csv(rows, fields) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader(); w.writerows(rows)
    return buf.getvalue()


def md_escape(s: str) -> str:
    return s.replace("|", "\\|")


def md_table(rows, cols) -> str:
    out = ["| " + " | ".join(h for h, _ in cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(md_escape(r[k]) for _, k in cols) + " |")
    return "\n".join(out)


def render_requirements_md() -> dict[str, str]:
    sections = {}
    cats = []
    for r in reqs:
        if r["category"] not in cats: cats.append(r["category"])
    states = ("VERIFIED", "IMPLEMENTED", "IN_PROGRESS", "DONE")
    summary = ["| Category | Count | MIN | TGT | STR | Verified | Implemented | In progress | Done (process) |",
               "|---|---|---|---|---|---|---|---|---|"]
    for c in cats:
        rs = [r for r in reqs if r["category"] == c]
        summary.append(f"| {c} | {len(rs)} | " + " | ".join(str(sum(r['priority'] == p for r in rs)) for p in ("MIN", "TGT", "STR"))
                       + " | " + " | ".join(str(sum(r["status"] == st for r in rs)) for st in states) + " |")
    summary.append(f"| **Total** | **{len(reqs)}** | " + " | ".join(f"**{sum(r['priority'] == p for r in reqs)}**" for p in ("MIN", "TGT", "STR"))
                   + " | " + " | ".join(f"**{sum(r['status'] == st for r in reqs)}**" for st in states) + " |")
    sections["req-summary"] = "\n".join(summary)
    cols = [("ID", "req_id"), ("Requirement", "title"), ("Source", "source"), ("Pri", "priority"), ("Env", "env_class"),
            ("Cov", "coverage_planned"), ("Day", "planned_day"), ("Verification", "verification"), ("Status", "status"), ("Evidence", "evidence"), ("Notes", "notes")]
    body = []
    for c in cats:
        body.append(f"### {c}\n\n" + md_table([r for r in reqs if r["category"] == c], cols))
    sections["req-tables"] = "\n\n".join(body)
    return sections


def render_trace_md() -> dict[str, str]:
    sections = {}
    groups = []
    for t in trace:
        g = t["trace_id"].split("-")[0]
        if g not in groups: groups.append(g)
    summary = ["| Group | Topics | IMPL | DEMO | CASE | REF | Env A | Env B | Env C | Env D | Env E |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for g in groups:
        ts = [t for t in trace if t["trace_id"].split("-")[0] == g]
        summary.append(f"| {g} | {len(ts)} | " + " | ".join(str(sum(t['coverage_planned'] == c for t in ts)) for c in ("IMPL", "DEMO", "CASE", "REF"))
                       + " | " + " | ".join(str(sum(t['env_class'] == e for t in ts)) for e in "ABCDE") + " |")
    summary.append(f"| **Total** | **{len(trace)}** | " + " | ".join(f"**{sum(t['coverage_planned'] == c for t in trace)}**" for c in ("IMPL", "DEMO", "CASE", "REF"))
                   + " | " + " | ".join(f"**{sum(t['env_class'] == e for t in trace)}**" for e in "ABCDE") + " |")
    sections["trace-summary"] = "\n".join(summary)
    cols = [("Trace", "trace_id"), ("PDF p.", "source_pdf_page"), ("Topic", "topic"), ("Req IDs", "requirement_ids"),
            ("Experiments", "experiment_ids"), ("Cov", "coverage_planned"), ("Env", "env_class"), ("Planned artifact", "planned_artifact"),
            ("Status", "actual_status"), ("Limitation", "limitation")]
    body = []
    for g in groups:
        ts = [t for t in trace if t["trace_id"].split("-")[0] == g]
        title = ts[0]["area"].split(" (")[0] if g.startswith(("U", "LAB")) else ts[0]["area"]
        if g.startswith("U"): title = ts[0]["area"].split(" (")[0]
        body.append(f"### {g} - {title}\n\n" + md_table(ts, cols))
    sections["trace-tables"] = "\n\n".join(body)
    vm = [r for r in reqs if r["category"] == "Experiment" and r["env_class"] == "C"]
    sections["vm-list"] = md_table(vm, [("ID", "req_id"), ("Experiment", "title"), ("Pri", "priority"), ("Notes", "notes")])
    return sections


def splice(path: Path, sections: dict[str, str]) -> str:
    text = path.read_text()
    for name, content in sections.items():
        pat = re.compile(rf"(<!-- BEGIN GENERATED:{name} -->\n)(?:.*?\n)?(<!-- END GENERATED:{name} -->)", re.S)
        if not pat.search(text):
            raise SystemExit(f"{path.name}: missing marker {name}")
        text = pat.sub(lambda m: m.group(1) + content + "\n" + m.group(2), text)
    return text


def main() -> int:
    fill_trace_paths()
    errs = apply_status_updates() + validate()
    if errs:
        print("VALIDATION FAILED:\n  " + "\n  ".join(errs)); return 1
    outputs = {
        ROOT / "docs/traceability/REQUIREMENTS_MATRIX.csv": to_csv(reqs, REQ_FIELDS),
        ROOT / "docs/traceability/SYLLABUS_TRACEABILITY_MATRIX.csv": to_csv(trace, TR_FIELDS),
    }
    req_md, tr_md = ROOT / "docs/traceability/REQUIREMENTS_MATRIX.md", ROOT / "docs/traceability/SYLLABUS_TRACEABILITY_MATRIX.md"
    if req_md.exists(): outputs[req_md] = splice(req_md, render_requirements_md())
    if tr_md.exists(): outputs[tr_md] = splice(tr_md, render_trace_md())
    check = "--check" in sys.argv
    stale = []
    for p, content in outputs.items():
        if check:
            if not p.exists() or p.read_text() != content: stale.append(p.name)
        else:
            p.write_text(content)
    exp = [r for r in reqs if r["category"] == "Experiment"]
    print(f"requirements={len(reqs)} trace_rows={len(trace)} experiments={len(exp)} "
          f"class A={sum(r['env_class'] == 'A' for r in exp)} B={sum(r['env_class'] == 'B' for r in exp)} "
          f"C={sum(r['env_class'] == 'C' for r in exp)} | MIN exp={sum(r['priority'] == 'MIN' for r in exp)} "
          f"TGT={sum(r['priority'] == 'TGT' for r in exp)} STR={sum(r['priority'] == 'STR' for r in exp)}")
    if stale:
        print("STALE:", ", ".join(stale)); return 1
    print("validation OK" + (" (check mode, files current)" if check else f"; wrote {len(outputs)} files"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
