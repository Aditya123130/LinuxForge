# Case study ADV-12 — Serverless computing and multi-tenancy: execution model and OS implications

Status: **DOCUMENTED** (case study, not executed). Syllabus: cloud computing (SYL p.3).

## 1. Serverless execution model
- **Function as a Service (FaaS).** Developers deploy functions, and the platform runs them on events: HTTP requests, queue messages, object uploads, timers. Examples: AWS Lambda, Azure Functions, Google Cloud Functions/Cloud Run, OpenFaaS and Knative (self-hosted).
- **Properties:**
  - no server management by the user;
  - automatic scaling, including to zero;
  - billing by invocation and execution time × memory;
  - stateless functions, with state kept in external services (databases, object stores);
  - bounded execution time.
- **Lifecycle:**
  1. A **cold start** creates an execution environment (microVM or container), loads the runtime and the code, and runs the initialisation code.
  2. The environment then serves invocations.
  3. Idle environments are kept **warm** for a while and later reclaimed.
  4. Concurrency comes from more environments, not more threads per environment (on most platforms).
- **Cold start cost.** Startup time depends on runtime (interpreted versus compiled), package size, and VPC attachment. Mitigations: smaller packages, provisioned concurrency or minimum instances, snapshotting (for example Lambda SnapStart).

## 2. Multi-tenancy
Many customers (tenants) share the same physical hosts. The OS and virtualization layers must ensure:

- **Isolation of confidentiality and integrity:** no tenant reads or alters another's memory, files or network traffic.
- **Performance isolation:** no "noisy neighbour" can starve others of CPU, memory, disk or network I/O.
- **Fair accounting:** resource use is attributed to the right tenant.

## 3. Isolation mechanisms, from strongest to lightest
| Mechanism | Boundary | Start time (typical order) | Density | Example |
|---|---|---|---|---|
| Full VM | Hardware virtualization, own kernel | Seconds | Low | IaaS instances |
| **MicroVM** | Minimal KVM VMM, few devices, own kernel | ~100 ms class | High | Firecracker (Lambda, Fargate), Cloud Hypervisor |
| Sandboxed container | User-space kernel or syscall interposition | Sub-second | High | gVisor (used by some Google services) |
| Container | Shared host kernel; namespaces + cgroups + seccomp + LSM | Sub-second | Highest | Kubernetes pods, Docker |
| Language runtime isolate | Same process, VM-level (V8 isolates, Wasm) | Milliseconds | Very high | Edge functions |

The start times are qualitative orders of magnitude from public descriptions, not measurements made by LinuxForge.

**Why public FaaS platforms put a VM boundary between tenants.** Containers share the host kernel. A single kernel vulnerability (container escape) can break tenant isolation, so hostile multi-tenancy usually adds a hardware-virtualization boundary per tenant, or per function, as microVMs do. Containers are then used *inside* that boundary.

## 4. Linux mechanisms underneath (and what LinuxForge exercises)
- **Namespaces** (pid, net, mnt, uts, ipc, user, cgroup) give each environment its own view. LinuxForge's Docker-backend experiment containers run with no network (`--network none`) and dropped capabilities, and by default with a read-only root file system (the account and ACL experiments need a writable one). The Compose lab services also drop all capabilities, but they need their two internal networks and a writable root file system.
- **cgroups v2** limit and account CPU (`cpu.max`), memory (`memory.max`, OOM kill), pids (`pids.max`) and I/O (`io.max`). `tests/docker/test_docker_enforcement.py` verifies that memory OOM-kill, pids refusal and CPU throttling are enforced on this host. `io.max` is not available under this rootless setup (recorded as R-24).
- **seccomp** filters system calls; **capabilities** split root's power (LinuxForge containers use `cap_drop: ALL`). **LSMs** (SELinux, AppArmor) provide mandatory access control.
- **Side channels.** Shared CPU caches and branch predictors can leak data across tenants (Spectre-class attacks). Mitigations include core scheduling, SMT restrictions, and kernel and microcode mitigations. These are an OS and hypervisor responsibility that application code cannot fix.

## 5. OS implications and trade-offs
- **Start-up latency** pushes toward minimal kernels and init (microVM guests boot a trimmed Linux kernel), snapshot and restore of initialised memory, and pre-warmed pools.
- **Density versus isolation:** more tenants per host lowers cost but widens the shared attack surface.
- **Observability.** Short-lived environments need logs and metrics shipped out immediately. There is no host to SSH into later, which is the same reason LinuxForge writes self-contained evidence bundles.
- **Statelessness.** Local disk is ephemeral; durable state lives in external services, which shifts consistency concerns to the application.
- **Time limits and resource caps** are enforced by the platform through the same cgroup and VMM controls listed above.

## 6. Review questions
1. Why do many FaaS providers run each tenant's functions inside a microVM rather than in a plain container?
2. Which cgroup v2 controls would you use to stop one tenant from exhausting memory or forking without bound, and what does the tenant observe when each limit is hit?
3. Explain a cold start and two techniques that reduce its latency.
4. Why can a side-channel attack break isolation even when namespaces, cgroups and seccomp are correctly configured?
