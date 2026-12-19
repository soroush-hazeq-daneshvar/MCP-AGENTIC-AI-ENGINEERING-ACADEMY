# Architecture 01 — Async Execution Models

> **Part of:** Season 01 reference architecture · **Companion lessons:** 01-05, 01-06, 01-07, 01-08
> **Reused by:** Seasons 02, 03, 05, 08, 09, 10

---

## Why this document exists

MCP servers and agent runtimes are overwhelmingly **I/O-bound**. A protocol server spends its life waiting: on a client's next message, on a subprocess that parses a log file, on a model generating its next token. The engineering question is always the same: *what is the program doing while it waits?* There are exactly three classical answers — more processes, more threads, or one event loop — and every framework you will meet in this academy (Python `asyncio`, Node.js, Tokio, and the official MCP SDKs built on them) is a particular arrangement of those three.

This document defines the three models precisely, shows how MCP servers actually use each one, explains the CPython GIL without folklore, and catalogs the fan-out patterns that the Season 01 labs and the Ops Assistant project drill.

---

## The three models at a glance

```
PROCESS-BASED                     THREAD-BASED                    EVENT LOOP (async)
(one process per unit of work)    (one thread per unit of work)   (one thread, many tasks)

┌───────────┐ ┌───────────┐       ┌─────────────────────────┐     ┌─────────────────────────────┐
│ Process 1 │ │ Process 2 │       │ Process                 │     │ Process                     │
│           │ │           │       │ ┌─────────────────────┐ │     │ ┌─────────────────────────┐ │
│ own       │ │ own       │       │ │ Thread 1   Thread 2  │ │     │ │ Event loop (one thread) │ │
│ Python    │ │ Python    │       │ │            Thread 3  │ │     │ │                         │ │
│ interpreter│ │ interpreter│      │ └─────────────────────┘ │     │ │  ready queue:           │ │
│ own       │ │ own       │       │ shared heap            │     │  [task][task][task]...    │ │
│ memory    │ │ memory    │       │ shared GIL (CPython)   │     │ │  run task until `await` │ │
│ own stack │ │ own stack │       │ preemptive scheduling  │     │ │  park it, run the next  │ │
└───────────┘ └───────────┘       └─────────────────────────┘     └─────────────────────────────┘

isolation:  highest                middle                          lowest (single thread)
startup:    heaviest               middle                          lightest (a Task is ~KB)
scaling:    #processes             #threads (thousands hurt)        #sockets/requests (tens of
                                                                    thousands fine on one loop)
talk via:   pipes / sockets / IPC  shared memory + locks            awaited coroutines + queues
```

```mermaid
flowchart TD
    subgraph P["Process-based"]
        P1["Process 1<br/>own interpreter + memory"]
        P2["Process 2<br/>own interpreter + memory"]
        P1 <-.->|"pipes / sockets"| P2
    end
    subgraph T["Thread-based"]
        TP["Process"]
        T1["Thread 1"]
        T2["Thread 2"]
        T3["Thread 3"]
        TP --- T1
        TP --- T2
        TP --- T3
    end
    subgraph E["Event loop"]
        EP["Process"]
        EL["Event loop — one thread"]
        TA["Task A"]
        TB["Task B"]
        TC["Task C"]
        EP --- EL
        EL --- TA
        EL --- TB
        EL --- TC
    end
```

---

## Model 1 — Processes

A process is an isolated instance of a program: its own interpreter, heap, and stack. Two processes share nothing; they communicate through the operating system — pipes, sockets, or files. A crash in one process does not corrupt another. That isolation is exactly why process-per-connection survives: it is the cheapest form of fault isolation the OS gives you for free.

**Costs:** process startup is heavy (a fresh interpreter, its own memory), and every message crossing a process boundary must be serialized. You never share objects; you share bytes.

**Where you will meet it:** the MCP STDIO transport. A client that wants an MCP server over STDIO *spawns the server as a child process* and speaks newline-delimited JSON-RPC over the child's stdin/stdout. One server process per client connection — process isolation doing protocol-isolation duty. (Season 02 covers the lifecycle in detail.)

---

## Model 2 — Threads (and the GIL)

Threads share one process: one heap, one address space, many stacks. The OS preempts them — it can pause a thread mid-function and run another — which means any shared data structure can be observed half-mutated unless you synchronize with locks. Threads are cheaper than processes but not free: each carries a stack (typically MBs reserved), and scheduler overhead grows with count.

**The CPython GIL, precisely.** CPython (the Python implementation used throughout this academy) has a Global Interpreter Lock: at any instant, **only one thread executes Python bytecode**. The consequences, stated without folklore:

- **CPU-bound Python threads do not run in parallel.** Four threads doing pure-Python math use one core's worth of throughput, plus lock overhead.
- **I/O-bound threads are fine.** Blocking I/O (socket reads, file reads, subprocess waits) *releases* the GIL while the thread waits, so dozens of I/O-bound threads genuinely overlap.
- **The GIL protects the interpreter, not your data.** Races on your own shared state are still possible during the bytecode-level interleaving of preemption. Locks are still required.
- **Version note (mark as version-dependent):** CPython 3.13 introduced an optional, experimental *free-threaded* build without a GIL, and 3.14 made the free-threaded build an officially supported alternative. It is not what Season 01 targets; the default CPython build you will install still has the GIL.

**Where you will meet it:** Season 01 uses threads mainly as an *offload target* — `asyncio.to_thread(...)` runs one blocking function on a worker thread so the event loop keeps turning.

---

## Model 3 — The event loop

The event loop is a single thread running a scheduler. It keeps a queue of tasks (coroutines wrapped in `Task` objects), and it runs each task **until the task yields control at an `await`**. While one task awaits I/O, the loop runs another. There is no preemption: a task keeps the thread until it awaits or returns. This is *cooperative multitasking*.

```
        ┌──────────────────────────── event loop thread ────────────────────────────┐
        │                                                                            │
 take  │  ┌── run Task A ──────────────┐        ┌── run Task B ───────────┐         │
 next  │  │ execute until `await`      │        │ execute until `await`  │         │
 task  │  │ e.g. await response.json() │        │ e.g. await proc.wait() │         │
 from  │  └─────────────┬──────────────┘        └────────────┬───────────┘         │
 queue │                │ suspend A: register socket callback            │ suspend B │
   ▲   │                ▼                                            ▌         │
   │   │        poll the OS (selector/epoll/kqueue): which awaited I/O is ready?     │
   │   │                │ resume A when its socket is readable          ▌           │
   └───┴────────────────┴───────────────────────────────────────────────┘           │
        └────────────────────────────────────────────────────────────────────────────┘
```

```mermaid
flowchart TD
    Q["Ready queue of tasks"] --> P["Pick next runnable task"]
    P --> R["Run task until it awaits or returns"]
    R -->|"awaits I/O"| S["Suspend task; register OS-level interest in that I/O"]
    R -->|"returns / finishes"| Q
    S --> O["Poll the OS: which awaited operations are ready?"]
    O -->|"socket readable, timer fired, process exited"| W["Wake the corresponding task"]
    W --> Q
```

Two properties follow, and both are exam material:

1. **Concurrency without parallelism.** One loop thread serves thousands of connections — but only one task executes at any instant. The overlap comes from I/O wait time, not extra cores.
2. **A blocking call freezes everything.** One `time.sleep(5)`, one synchronous `requests.get(...)`, one tight CPU loop — and every other task on that loop stalls. This is the classic async bug, and the reason `asyncio.to_thread` exists.

---

## How MCP servers use each model

MCP defines two transports in its current stable specification (2026-07-28): **STDIO** and **Streamable HTTP**. They map onto the execution models differently:

| Transport | Concurrency substrate | What happens while a request waits |
|---|---|---|
| **STDIO** | **Process model.** Client spawns one server child process per connection. | The server process's event loop handles that one client; isolation is the process boundary. |
| **Streamable HTTP** | **Event-loop model.** One server process serves many concurrent clients. | The loop multiplexes hundreds of in-flight requests on one (or a few) threads. |

The official SDKs each pick a runtime and inherit its model: the Python SDK (`mcp` v2) is built on `asyncio`; the TypeScript SDK runs on the Node.js event loop; the Rust SDK (`rmcp`) runs on Tokio. **These SDKs are Seasons 02–03 subjects** — Season 01 teaches the models so that the SDKs' behavior is predictable rather than magical. The key prediction you can already make: an MCP server written on any of the three stacks must never block its loop thread, because a blocked loop stalls *all* connected clients.

---

## Fan-out patterns

Agent and protocol work constantly fans out: call three tools at once, query five hosts in parallel, merge results. The canonical patterns, in the Python `asyncio` form used in the labs:

```
SEQUENTIAL                 CONCURRENT (gather)              BOUNDED (semaphore)
                           
await a()                  results = await asyncio.gather(  sem = asyncio.Semaphore(4)
await b()                  │   a(), b(), c())               async def one(x):
await c()                  # all run to completion;          async with sem:
# total = a+b+c             # one exception fails all          return await call(x)
                           # unless return_exceptions=True   results = await asyncio.gather(
                                                              │   *(one(x) for x in xs))
```

- **Sequential** — correct, slow; use when calls depend on each other.
- **`asyncio.gather`** — the workhorse fan-out. Fails fast on the first exception; `return_exceptions=True` collects outcomes instead.
- **Structured concurrency (`asyncio.TaskGroup`, Python 3.11+)** — the modern default: child tasks are guaranteed cancelled and awaited when the block exits; exceptions propagate as an `ExceptionGroup`.
- **Bounded fan-out (`asyncio.Semaphore`)** — *the* production pattern: concurrency capped so you do not open 500 sockets because 500 items arrived. The Ops Assistant project uses this for `host_metrics` across many hosts.
- **Timeout wrapping (`asyncio.timeout`, 3.11+)** — every fan-out needs a wall-clock bound; a hung tool must not hang the loop's caller.
- **Queue-based pipelines** — producer/consumer with `asyncio.Queue` when producer and consumer rates differ (Season 09 territory).

```mermaid
sequenceDiagram
    participant L as Caller task
    participant E as Event loop
    participant T1 as Tool task 1
    participant T2 as Tool task 2
    participant T3 as Tool task 3
    L->>E: gather(tool1, tool2, tool3)
    E->>T1: start
    E->>T2: start
    E->>T3: start
    T1-->>E: result 1
    T2-->>E: result 2
    T3-->>E: result 3
    E-->>L: [result 1, result 2, result 3]
```

---

## Failure modes and anti-patterns

| Anti-pattern | Symptom | Fix |
|---|---|---|
| Blocking call on the loop (`time.sleep`, `requests`, heavy CPU) | Every concurrent task stalls | `asyncio.sleep`, `httpx.AsyncClient`, `asyncio.to_thread` for blocking/CPU work |
| Unbounded fan-out | Socket exhaustion, memory spikes, upstream collapse | `asyncio.Semaphore` |
| Fire-and-forget tasks (never awaited, no reference kept) | Silent failures, tasks garbage-collected mid-flight | Keep references; use `TaskGroup` |
| CPU-bound work on the loop thread | "Async" server with single-core latency | Offload to processes (`ProcessPoolExecutor`) or threads |
| Mixing thread-unsafe state across callbacks | Rare, impossible-to-reproduce corruption | One loop owns its state; use `loop.call_soon_threadsafe` from other threads |

---

## Where this is reused later

| Season | Reuse |
|---|---|
| **02 — MCP Architecture** | STDIO process lifecycle; why Streamable HTTP is event-loop-shaped; concurrency requirements in the spec. |
| **03 — Server Engineering** | Handling many concurrent JSON-RPC requests; cancellation and timeouts in real dispatchers. |
| **05 — Agentic AI Fundamentals** | The agent loop awaits tool execution; concurrent tool calls; the loop *is* an event loop pattern. |
| **08 — MCP + Agents** | One agent driving several MCP servers concurrently — bounded fan-out over tool calls. |
| **09 — Multi-Agent Systems** | Fan-out across agents and hosts; queue-based pipelines; backpressure. |
| **10 — Production** | Worker pools, `to_thread` offload, timeout budgets, load-shedding under CPU pressure. |

---

*Companion lessons: `lessons/01-05-concurrency-and-async-models.md`, `lessons/01-06-python-asyncio-engineering.md`, `lessons/01-07-typescript-nodejs-async.md`, `lessons/01-08-rust-foundations-and-async-tokio.md`. Sources: `references/official-sources.md`.*
