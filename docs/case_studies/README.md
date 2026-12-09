# LinuxForge 1.0 — Case studies and guided demonstrations

Status vocabulary (`CLAUDE.md`): these documents are **DOCUMENTED** (case studies) or **DEMONSTRATED** (guided demonstrations). They are never counted as VERIFIED. LinuxForge does not execute these technologies, and no result here comes from an experiment run.

| ID | Document | Kind | Syllabus scope (SYL p.3; MDP p.9) |
|---|---|---|---|
| U1 | [`open_source_software.md`](open_source_software.md) | Case study, using real licence data from the SBOM (Day 7) | Open-source need, advantages, FSF, development model, comparison, licences |
| ADV-02 | [`kvm_qemu_guide.md`](kvm_qemu_guide.md) | Guided demonstration with recorded host evidence | KVM/QEMU, hardware-assisted virtualization, emulation |
| ADV-03 | [`hypervisors_virtualbox_xen.md`](hypervisors_virtualbox_xen.md) | Case study | VirtualBox, Xen (XE), Type 1 vs Type 2 |
| ADV-05 | [`kubernetes_guide.md`](kubernetes_guide.md) | Guide (no local cluster) | Deployment and Service manifests, orchestration |
| ADV-06 | [`contiki.md`](contiki.md) | Case study | Contiki: architecture, RPL, Cooja simulation |
| ADV-07 | [`riot.md`](riot.md) | Case study | RIOT: architecture, multithreading, energy efficiency |
| ADV-08 | [`freertos.md`](freertos.md) | Case study | FreeRTOS: scheduling, IPC, memory management |
| ADV-09 | [`tinyos.md`](tinyos.md) | Case study | TinyOS: nesC, event-driven architecture |
| ADV-10 | [`public_cloud.md`](public_cloud.md) | Case study | AWS, Azure, Google Cloud architectures (separately) |
| ADV-11 | [`openstack.md`](openstack.md) | Case study | OpenStack components, private-cloud use cases |
| ADV-12 | [`serverless_multitenancy.md`](serverless_multitenancy.md) | Case study | Serverless execution model, multi-tenancy, OS implications |

## How these documents were written

- They are written from public, well-established project documentation and from general operating-systems knowledge. Version-specific numbers are avoided unless they matter; where they appear, they are labelled as typical rather than guaranteed.
- Each document links its concepts back to Linux mechanisms that the verified LinuxForge experiments exercise (processes, scheduling, cgroups, namespaces, networking, services). The connection is conceptual and is not presented as a measurement.
- They were reviewed once by the engineering agent in a separate internal pass. That is not an independent or expert review.
