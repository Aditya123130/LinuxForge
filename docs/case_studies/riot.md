# Case study ADV-07 — RIOT OS: architecture, multithreading and energy efficiency

Status: **DOCUMENTED** (case study, not executed). Syllabus: IoT operating systems (SYL p.3).

## 1. Purpose
RIOT is an open-source operating system for constrained IoT devices. It aims to be "the friendly OS for the IoT":

- standard C and C++ programming;
- POSIX-like APIs where practical;
- real multithreading;
- a footprint small enough for microcontrollers with a few kilobytes of RAM.

It supports a large range of 8-, 16- and 32-bit boards, among them ARM Cortex-M, AVR, MSP430, RISC-V and ESP32. It also supports a `native` board that runs RIOT as a Linux process for development and testing.

## 2. Architecture
- **Microkernel design.** The core provides threads, scheduling, inter-process communication (IPC) and synchronisation. Drivers, network stacks and system libraries are modules built on top. Applications choose modules at build time (`USEMODULE` in the Makefile).
- **Hardware abstraction.** CPU and board support are separated (`cpu/`, `boards/`). Peripherals use a common periph API (GPIO, UART, SPI, I2C, timers).
- **Single address space.** RIOT uses no virtual memory. Some platforms can use an MPU for stack-overflow guards.
- **Networking:**
  - **GNRC**, RIOT's default modular IPv6 stack: 6LoWPAN, RPL, UDP, CoAP through `gcoap`. GNRC modules communicate by IPC messages;
  - external stacks such as lwIP;
  - LoRaWAN and BLE support through packages.

## 3. Multithreading and scheduling
- **Threads.** Each thread has its own stack, sized at creation (`thread_create`).
- **Scheduler.** Tickless, pre-emptive and priority based. The highest-priority runnable thread always runs. Threads of equal priority are **not** time-sliced by default; they run until they block or yield. Scheduling decisions are O(1) through a run-queue bitmap.
- **Interrupts.** Interrupt service routines are kept short. They typically wake a thread through messages or mutexes.
- **IPC:**
  - synchronous and asynchronous **message passing** (`msg_send`, `msg_receive`, `msg_send_receive`), with optional per-thread message queues;
  - **mutexes** with priority inheritance, semaphores, condition variables;
  - thread flags (lightweight event bits).
- **Timers.** `ztimer` (and the older `xtimer`) provide multiplexed high-resolution timers on top of one hardware timer.

## 4. Energy efficiency
- **Tickless.** There is no periodic timer interrupt. When no thread is runnable, the scheduler runs the idle thread, which enters the lowest allowed **power mode**.
- **Power management.** The `pm_layered` module lets drivers block deeper sleep modes while they need a peripheral (for example a running UART). The system then sleeps as deeply as the current set of blocks allows.
- **Radio duty cycling.** Networking can use duty-cycled MACs (for example through LoRaWAN class A, or 802.15.4 MAC options). The radio usually dominates the energy budget.
- **Design guidance:** batch work, sleep on events instead of polling, and keep stack sizes and message queues small to save RAM.

## 5. Comparison
| Aspect | RIOT | Contiki | FreeRTOS | Linux |
|---|---|---|---|---|
| Threads | Real threads, own stacks | Protothreads (stackless) | Tasks, own stacks | Processes/threads with MMU |
| Scheduling | Pre-emptive priority, tickless | Cooperative events | Pre-emptive priority, tick-based (tickless idle optional) | Fair-share (CFS/EEVDF) + real-time classes |
| Networking in-tree | IPv6/6LoWPAN/RPL/CoAP | IPv6/6LoWPAN/RPL/CoAP | Add-on (FreeRTOS+TCP, lwIP) | Full |
| API style | POSIX-like subset | Contiki-specific | FreeRTOS API | POSIX |

LinuxForge experiment EXP-016 (process priority: nice/renice of an owned process) shows how Linux schedules for fairness. RIOT is the opposite: strict priority, where a busy high-priority thread starves lower ones. That makes priority assignment a design-time responsibility.

## 6. Review questions
1. Why does RIOT not time-slice threads of equal priority by default, and what must application code do as a result?
2. How does priority inheritance on mutexes prevent unbounded priority inversion?
3. What does "tickless" save compared with a periodic 1 kHz tick on a battery-powered sensor?
4. How does the `native` board help with testing, and what can it not reveal (for example, real interrupt timing)?
