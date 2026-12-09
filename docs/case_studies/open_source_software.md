# Case study U1: open-source software, illustrated with LinuxForge's own dependencies

- **Status:** **DOCUMENTED** (case study, not an experiment, not counted as verified).
- **Syllabus:** Unit 1, Open-Source Software (trace rows U1-01, 02, 04, 05, 06, 07).
- **Written:** Day 7 (2026-12-09), as documentation only; no code was added.
- **Real data used:** the licences of LinuxForge's own runtime dependencies, read from installed package metadata into `docs/release/sbom.cdx.json` by `scripts/sbom.py`.

## 1. Why open source is needed (U1-01)

Operating systems, compilers, web servers and databases are shared infrastructure that almost every program depends on. When their source code is open:
- anyone can study how they work, which is essential for teaching a course like this one;
- anyone can fix and adapt them;
- no single vendor controls whether they continue to exist.

A Linux laboratory course relies on this directly. Every tool that LinuxForge inspects or drives is open source, from the Linux kernel and the GNU core utilities to Apache, MariaDB, OpenSSH and Docker's container runtime. The course can therefore show students what the system is doing, not only what it outputs.

## 2. Advantages and applications (U1-02)

| Advantage | What it means in practice | Seen in this project |
|---|---|---|
| Transparency | The code can be read and audited | When `ws_tar_extract` failed (HRD-028), GNU tar's documented option rules explained why at once; no vendor was needed |
| No licence fees | Free to install on any number of machines | The whole tool chain costs nothing: Ubuntu, Python, Docker Engine, Alpine images |
| Adaptability | Modify it to fit a need | The lab images are built from Alpine with exact package versions pinned |
| Longevity | Not tied to one vendor | The pinned versions can be rebuilt from public sources |
| Community | Bugs are found and fixed by many people | Runtime libraries such as Pydantic and Jinja2 have large user bases |

**Applications:**
- servers, the large majority of public web servers and cloud instances;
- supercomputers, all of the TOP500 list since 2017;
- Android phones, whose kernel is Linux;
- embedded and IoT devices (see the RIOT, Contiki and FreeRTOS case studies);
- most programming-language tool chains.

## 3. The Free Software Movement (U1-04)

- **1983:** Richard Stallman announced the GNU project.
- **1985:** he founded the Free Software Foundation (FSF). Its definition of free software rests on **four freedoms**:
  - freedom 0, to run the program for any purpose;
  - freedom 1, to study and change it, which needs the source;
  - freedom 2, to redistribute copies;
  - freedom 3, to distribute modified versions.
- **Copyleft:** the GNU General Public License (GPL) uses copyright to keep these freedoms attached to every copy and derivative.
- **1991:** Linus Torvalds released the Linux kernel. It later adopted GPL version 2, and together with the GNU tools it formed a complete free operating system.
- **1998:** the Open Source Initiative (OSI) introduced the term "open source" and its Open Source Definition. It emphasised the practical benefits of open development rather than its ethics. Most software qualifies under both definitions.

## 4. The open-source development model (U1-05)

Eric Raymond's essay *The Cathedral and the Bazaar* (1997) contrasted two styles of development:
- **cathedral:** a small closed group publishes finished releases;
- **bazaar:** development happens in public, with early and frequent releases, and many contributors review and test.

Modern open-source development is a bazaar with tooling:
- a public version-control repository (Git, itself written for Linux kernel development in 2005);
- issue trackers and code review on every change;
- continuous integration that builds and tests each change;
- a licence that says what everyone may do.

LinuxForge follows the same mechanics locally:
- version control with reviewed commits;
- a CI workflow (`.github/workflows/ci.yml`, run locally as `make ci`; never on GitHub, because publication is not approved);
- an Apache-2.0 licence;
- a `CONTRIBUTING.md`.

## 5. Open-source versus proprietary software (U1-06)

| Aspect | Open source | Proprietary (closed source) |
|---|---|---|
| Source code | Available to read and modify | Usually secret |
| Cost | Usually free of licence fees; support may be paid | Licence fees per user or device |
| Control | Community or foundation; anyone can fork | A single vendor decides features and lifetime |
| Security | Anyone can audit; fixes can come from anyone | Only the vendor can audit and fix |
| Support | Community, or commercial (for example Red Hat) | From the vendor, under contract |
| Risk | Uneven documentation and support quality | Lock-in, and end-of-life decided by the vendor |

Neither is automatically more secure. Open code *can* be audited, but that helps only if someone actually audits it. This is why LinuxForge records its own review as internal and not independent.

## 6. Widely used open-source licences (U1-07)

| Licence | Type | Key condition |
|---|---|---|
| GPL-2.0 / GPL-3.0 | Strong copyleft | Distributed derivatives must be released under the same licence with source |
| LGPL | Weak copyleft (libraries) | Changes to the library are shared; programs that only link to it need not be |
| MPL-2.0 | File-level copyleft | Modified files stay MPL; other files may use any licence |
| MIT, BSD-2/3-Clause, ISC | Permissive | Keep the copyright notice; almost anything else is allowed |
| Apache-2.0 | Permissive, with an explicit patent grant | Keep notices, state changes; contributors grant patent rights |
| PSF-2.0 | Permissive (Python) | Keep the notice |

**Compatibility.** Code under a permissive licence can be combined into a project under another licence. Copyleft code constrains the licence of the combined work. Apache-2.0 code can be combined into GPL-3.0 projects, but not into GPL-2.0-only projects, because Apache-2.0's patent terms are "further restrictions" under GPL-2.0.

### LinuxForge's own licence picture (real data, `docs/release/sbom.cdx.json`)

LinuxForge is Apache-2.0. Its 15 runtime dependencies, as read from the installed package metadata, are all permissive:

| Licence (as recorded in the package metadata) | Packages |
|---|---|
| MIT | PyYAML, annotated-doc, annotated-types, markdown-it-py, mdurl, pydantic, pydantic_core, rich, typer, typing-inspection |
| BSD (BSD-2/3-Clause) | Jinja2, MarkupSafe, Pygments |
| ISC | shellingham |
| PSF-2.0 | typing_extensions |

None is copyleft, so none constrains distributing LinuxForge under Apache-2.0 (acceptance item A17). Two development-only tools have different licences and are not shipped in the wheel:
- ShellCheck, GPL-3.0, used as a separate program;
- pathspec, MPL-2.0.

LinuxForge also drives copyleft programs such as GNU tar and coreutils (GPL-3.0), but only as separate executables over argv. Running a program does not make the caller a derivative work.

## 7. What this case study does not show

It is a written study. No experiment verifies these statements, and the trace rows it covers are marked DOCUMENTED, not VERIFIED. The historical dates and licence terms are standard facts and should be checked against the cited sources before any examination:
- gnu.org/philosophy;
- opensource.org/osd;
- choosealicense.com;
- the licence texts themselves.
