# Case study ADV-06 — Contiki (Contiki-NG): architecture, RPL and Cooja

Status: **DOCUMENTED** (case study, not executed). Syllabus: IoT operating systems (SYL p.3).

## 1. Purpose and target hardware
Contiki is an open-source operating system for networked, memory-constrained devices (wireless sensor nodes, IoT motes). These devices typically have:

- tens of kilobytes of RAM;
- around a hundred kilobytes of flash;
- low-power radios such as IEEE 802.15.4.

Contiki-NG is the actively maintained successor. It focuses on standards-based IPv6 networking.

## 2. Architecture
- **Event-driven kernel.** Processes are **protothreads**: stackless, cooperative threads implemented with C macros. Each protothread keeps its position in a small variable instead of its own stack. Many "threads" therefore fit into a few kilobytes, but local variables do not survive a blocking point.
- **Events and timers.** Processes wait for events (timer expiry, packet arrival, sensor input) with `PROCESS_WAIT_EVENT()`. The scheduler dispatches events to processes; there is no pre-emption between protothreads.
- **Optional pre-emption.** Interrupt handlers can poll processes. Classic Contiki also offered an optional multithreading library for code that needs real stacks.
- **Build model.** Applications and the OS are compiled into one firmware image per platform (for example nRF52840, CC2538, CC26xx, or the native target for testing on Linux).

## 3. Networking: uIP and the 6LoWPAN stack
- **uIP** is a minimal TCP/IP stack. Contiki-NG uses an IPv6 stack with **6LoWPAN** header compression, which fits IPv6 into 127-byte 802.15.4 frames.
- **MAC layers.**
  - **CSMA** (contention-based).
  - **TSCH** (Time-Slotted Channel Hopping, IEEE 802.15.4e): scheduled slots and channel hopping for reliability and low duty cycle.
- **Radio duty cycling.** The radio is off most of the time; energy is dominated by radio-on time.

## 4. RPL — IPv6 Routing Protocol for Low-Power and Lossy Networks (RFC 6550)
- **DODAG.** Nodes build a Destination-Oriented Directed Acyclic Graph rooted at a border router.
- **Control messages:**
  - **DIO** (DODAG Information Object): advertises the DODAG and the sender's **rank**, its logical distance from the root;
  - **DIS** (DODAG Information Solicitation): asks neighbours for DIOs;
  - **DAO** (Destination Advertisement Object): sends routes upward, so the root can reach nodes (downward routes).
- **Objective function.** It decides how rank is computed and which parent to choose. Examples: OF0 (hop-based) and MRHOF with the ETX metric (expected transmissions).
- **Modes:**
  - **storing mode:** routers keep downward routing tables;
  - **non-storing mode:** only the root keeps routes and uses source routing. This is the Contiki-NG default for small nodes.
- **Trickle timer.** DIO sending uses the Trickle algorithm: frequent messages after a change, exponentially fewer while the network is stable. This saves energy.

## 5. Cooja simulator
- **What it is.** Cooja is a Java-based network simulator shipped with Contiki/Contiki-NG. It runs many simulated nodes with a radio medium model, such as Unit Disk Graph Medium with configurable transmission and interference ranges and success ratios.
- **Node types:**
  - "Cooja motes": native code compiled for the host;
  - emulated hardware motes, for cycle-accurate behaviour of real firmware (for example MSP430-based Sky motes through MSPSim).
- **Plugins:** network topology view, radio message log, timeline (radio on/off, useful for estimating duty cycle), mote output and scripted tests (JavaScript test scripts that pass or fail a simulation).
- **Typical teaching exercise:**
  1. Create a border router plus N RPL nodes.
  2. Watch the DODAG form and the ranks converge.
  3. Disable a node and observe local repair.
  4. Compare the energy (radio-on time) of CSMA and TSCH.

## 6. Comparison with Linux
| Aspect | Contiki | Linux |
|---|---|---|
| Concurrency | Cooperative protothreads, events | Pre-emptive threads/processes (CFS/EEVDF scheduler) |
| Memory protection | None (single address space, no MMU) | Per-process virtual memory |
| Footprint | KB of RAM | Hundreds of MB typical |
| Networking | 6LoWPAN, RPL, CoAP | Full IPv4/IPv6 stacks; RPL possible through user-space daemons |
| Updates | Whole-image firmware updates | Package-level updates |

In a typical IoT deployment the border router is often a Linux system: it bridges the 6LoWPAN/RPL network to Ethernet or Wi-Fi. That is where the Linux networking covered by EXP-028/029 applies.

## 7. Review questions
1. Why can a protothread not keep a local variable's value across `PROCESS_WAIT_EVENT()`?
2. What does a node's RPL rank represent, and why must rank increase away from the root?
3. Why does the Trickle algorithm reduce control traffic in a stable network without slowing repair after a change?
4. Which Cooja plugin would you use to estimate radio duty cycle, and why is that an estimate of energy?
