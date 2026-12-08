# Case study ADV-09 — TinyOS: nesC and the event-driven architecture

Status: **DOCUMENTED** (case study, not executed). Syllabus: IoT operating systems (SYL p.3).

## 1. Context
TinyOS was developed at UC Berkeley for wireless sensor networks: motes such as Mica2, MicaZ and TelosB, with a few kilobytes of RAM. It shaped many later embedded designs. Active development has largely stopped; Contiki-NG, RIOT, Zephyr and FreeRTOS cover similar ground today. Its concepts (static composition, split-phase operations, the event-driven model) remain instructive.

## 2. nesC — "network embedded systems C"
TinyOS applications and the OS itself are written in **nesC**, a C dialect built around **components** and **interfaces**:

- **Interfaces.** An interface is bidirectional:
  - it declares **commands**, which the user calls and the provider implements;
  - it declares **events**, which the provider signals and the user implements.

  For example, `interface Timer<TMilli> { command void startPeriodic(uint32_t dt); event void fired(); }`.
- **Modules.** Modules implement components in C-like code. They `call` commands and `signal` events.
- **Configurations.** Configurations wire components together (`App.Timer -> TimerC.Timer`).
- **Whole-program compilation.** The application is a graph of components resolved **at compile time**. The nesC compiler inlines across components, removes unused code, and detects potential **data races**: code reachable from interrupts that touches shared state outside `atomic` sections. There is no dynamic allocation and no dynamic linking.

## 3. Execution model
- **Tasks.** Deferred procedure calls, posted with `post`. They run to completion in FIFO order on one stack. A task cannot be pre-empted by another task, so long computations should be split into several tasks.
- **Events and interrupt handlers.** These are asynchronous (`async`). They may pre-empt tasks and must be short. Typically they post a task for the rest of the work.
- **Split-phase operations.** A long operation starts with a command that returns immediately (for example `call Read.read()`). Completion arrives later as an event (`event void Read.readDone(error_t e, uint16_t val)`). This replaces blocking calls, so a single stack serves the whole system.
- **Concurrency safety.** Only async code can cause races. Updates to shared variables from async code belong in `atomic { }` blocks, and the compiler checks this.
- **TOSThreads.** Later TinyOS versions added an optional thread library for applications that prefer a blocking style.

## 4. Networking and radio
- **Active Messages.** A small packet abstraction with an AM type that dispatches to a handler.
- **Protocols:**
  - **Collection Tree Protocol (CTP):** many-to-one data gathering;
  - **Dissemination (Drip/DIP):** one-to-many configuration updates;
  - BLIP for 6LoWPAN/IPv6.
- **Low-power listening.** Radio duty cycling (LPL) saves energy, as in Contiki and RIOT.

## 5. Comparison
| Aspect | TinyOS | Contiki | RIOT | Linux |
|---|---|---|---|---|
| Model | Events + run-to-completion tasks | Events + protothreads | Pre-emptive threads | Pre-emptive processes/threads |
| Composition | Static wiring at compile time (nesC) | C modules + processes | C modules (build-time) | Dynamic (modules, shared libraries) |
| Blocking calls | No (split-phase) | Protothread waits | Yes | Yes |
| Race detection | Compile-time (nesC) | None | None | Tools (sanitizers, lockdep in the kernel) |

The split-phase pattern lives on in Linux too: `epoll` and `io_uring` let a single thread start operations and handle completion events. The trade-off is the same: no stack per waiter, but harder control flow.

## 6. Review questions
1. Why does TinyOS not need a separate stack for each task?
2. What problem do split-phase interfaces solve, and what do they cost the programmer?
3. Which code in a nesC program can cause a data race, and how does the compiler help?
4. Why is static wiring attractive for motes with a few kilobytes of RAM?
