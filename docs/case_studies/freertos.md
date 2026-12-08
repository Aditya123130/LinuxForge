# Case study ADV-08 — FreeRTOS: scheduling, IPC and memory management

Status: **DOCUMENTED** (case study, not executed). Syllabus: real-time / IoT operating systems (SYL p.3).

## 1. Purpose
FreeRTOS is a small, MIT-licensed real-time kernel for microcontrollers. It is a kernel library linked into the application firmware, not a full OS with a file system, shell or users. Ecosystem libraries add TCP/IP (FreeRTOS+TCP), TLS, MQTT and over-the-air updates. It runs on many architectures, among them ARM Cortex-M/R/A, RISC-V, Xtensa (ESP32) and AVR.

## 2. Tasks and scheduling
- **Tasks.** Each task is a C function with its own stack and priority (`xTaskCreate`, or `xTaskCreateStatic` with caller-supplied memory).
- **Task states:** Running, Ready, Blocked (waiting for time or an event), Suspended.
- **Scheduler.** The default (`configUSE_PREEMPTION = 1`) is **fixed-priority pre-emptive**: the highest-priority Ready task runs. Equal-priority tasks share the CPU by **round-robin time slicing** on each tick (`configUSE_TIME_SLICING`). Cooperative scheduling is also available.
- **Tick.** A periodic tick interrupt (`configTICK_RATE_HZ`, commonly 1000 Hz) drives time slicing and timeouts. **Tickless idle** (`configUSE_TICKLESS_IDLE`) suppresses ticks while idle to save power.
- **Idle task and hooks.** An idle task runs when nothing else is Ready. It frees memory of deleted tasks and can call an idle hook (for example to enter sleep).
- **Real-time behaviour.** Scheduling is deterministic. Interrupt priorities above `configMAX_SYSCALL_INTERRUPT_PRIORITY` (on Cortex-M) are never masked by the kernel, so they keep minimal latency. They must not call FreeRTOS APIs, though.
- **SMP.** Recent FreeRTOS kernels support symmetric multiprocessing on multi-core MCUs, with core affinity.

## 3. Inter-task communication and synchronisation
| Primitive | Behaviour | Typical use |
|---|---|---|
| Queue | FIFO of fixed-size items, copied by value; tasks block on empty or full with a timeout | Producer/consumer between tasks and ISRs (`xQueueSendFromISR`) |
| Binary semaphore | Signal, no ownership | ISR → task notification |
| Counting semaphore | Counts events or resources | Resource pools |
| Mutex | Ownership + **priority inheritance** | Protect shared resources |
| Recursive mutex | Same owner may re-take | Re-entrant library code |
| Event groups | Bit sets; wait for any or all bits | Multi-condition synchronisation |
| Stream / message buffers | Byte streams or variable-size messages, single writer and single reader | ISR → task data |
| Direct-to-task notifications | 32-bit value per task; fastest and smallest | Replace a binary semaphore or a simple event |

API calls from ISRs must use the `...FromISR` variants. These never block; instead they report whether a context switch is needed (`portYIELD_FROM_ISR`).

## 4. Memory management
FreeRTOS lets the application choose a heap implementation, or avoid the heap entirely:

| Scheme | Allocation | Free | Notes |
|---|---|---|---|
| `heap_1` | Yes | No | Deterministic; for systems that never delete objects |
| `heap_2` | Yes | Yes (no coalescing) | Legacy; fragments |
| `heap_3` | Wraps `malloc`/`free` | Yes | Thread-safe through scheduler suspension; depends on the C library |
| `heap_4` | First fit | Yes, **coalesces** adjacent free blocks | Common general choice |
| `heap_5` | Like heap_4 | Yes | Spans several non-contiguous memory regions |

- **Static allocation.** With `configSUPPORT_STATIC_ALLOCATION`, every kernel object can be allocated at compile time. Many safety-critical designs do this to avoid run-time allocation failure.
- **Stack overflow detection.** `configCHECK_FOR_STACK_OVERFLOW` checks the stack pointer, a watermark pattern, or both.
- **Diagnostics.** `uxTaskGetStackHighWaterMark` reports the stack margin.
- **Memory protection.** There is no MMU. MPU ports (for example FreeRTOS-MPU on Cortex-M) can isolate tasks.

## 5. Comparison with Linux
| Concern | FreeRTOS | Linux |
|---|---|---|
| Latency guarantee | Deterministic, bounded by design | Best effort; PREEMPT_RT patches/config narrow the bounds |
| Isolation | None or MPU | Full virtual memory, users, namespaces |
| Priorities | Strict fixed priority | CFS/EEVDF fairness + SCHED_FIFO/RR real-time classes |
| Memory | Static or simple heaps | Demand paging, overcommit, OOM killer (seen in the LinuxForge memory-limit enforcement test, EXP-054) |
| IPC | Queues, notifications | Pipes, sockets, message queues, shared memory, signals |

A common architecture combines both: a Linux application processor (UI, networking, storage) with a FreeRTOS microcontroller for hard real-time control. They communicate over UART, SPI or RPMsg on heterogeneous SoCs.

## 6. Review questions
1. A high-priority task waits for a mutex held by a low-priority task, while a medium-priority task runs. What happens with a binary semaphore, and what happens with a mutex?
2. Why must an ISR call `xQueueSendFromISR` and not `xQueueSend`?
3. When would you choose `heap_1` or fully static allocation over `heap_4`?
4. What does tickless idle change, and what new timing considerations does it introduce?
