# Chapter 01-08 — Rust Foundations and Async with Tokio

> **Chapter code:** 01-08  
> **Chapter title:** Rust Foundations and Async with Tokio  
> **Estimated study time:** 4–6 hours  
> **Prerequisite chapters:** 01-01 through 01-07 (Python track: protocol engineering, JSON-RPC 2.0, HTTP, local LLM serving). Chapter 01-03 (JSON-RPC 2.0 foundations) is directly mirrored in this chapter's worked example.

## 1. Chapter Introduction

You have spent fifteen years writing Python, Ansible, and YAML, and you have watched memory-safety CVEs land in the C and C++ layers underneath your infrastructure. This chapter teaches Rust from first principles for an engineer who already understands processes, syscalls, sockets, and concurrency — but who has never fought a borrow checker.

Rust appears in this academy for three concrete reasons:

1. **The MCP ecosystem has an official Rust SDK** — the `rmcp` crate (`github.com/modelcontextprotocol/rust-sdk`, documented on `docs.rs/rmcp`). Season 03 uses `rmcp`; Season 01 deliberately uses no MCP SDK, but the language fluency built here is the entry ticket for Season 03.
2. **Agentic infrastructure is long-running, concurrent, and latency-sensitive.** An MCP server multiplexes client sessions over stdio or HTTP, executes tool calls, and must not stall. Rust's ownership model and the Tokio runtime are engineered for exactly this shape of problem.
3. **Memory safety without a garbage collector.** One static binary, no interpreter, no GC pauses, predictable tail latency — the same artifact runs on your laptop and on an edge node.

The worked example mirrors Chapter 01-03: a JSON-RPC 2.0 request parser and method dispatcher, in Rust with serde and Tokio. By the end you will recognize every line of a minimal stdio JSON-RPC server — which is, structurally, what an MCP stdio server is.

## 2. Learning Objectives

After completing this chapter, you can:

1. Explain Rust's ownership model: moves, borrows (`&T`, `&mut T`), and why the compiler rejects data races at compile time.
2. Choose between `String` and `&str`, `Copy` and `Clone`, and read lifetime annotations without fear.
3. Model a domain with structs, enums, traits, and `impl` blocks; implement a trait for two different types.
4. Handle errors idiomatically with `Result<T, E>`, `Option<T>`, the `?` operator, and `match` — and explain why Rust has no exceptions.
5. Round-trip JSON with serde: derive-based typed structs and untyped `serde_json::Value`.
6. Write Tokio code: `#[tokio::main]`, `async fn`, `.await`, `tokio::spawn`, `mpsc` channels, `tokio::select!`, and `tokio::time::timeout`.
7. Share mutable state across tasks correctly with `Arc` + `tokio::sync::Mutex`, and explain why `RefCell` and holding a `std::sync::Mutex` guard across `.await` fail.
8. Diagnose the three classic async-Rust mistakes: blocking inside `async fn`, cloning to appease the borrow checker, and mutex guards across await points.

## 3. Prerequisites

- **From this academy:** Chapters 01-01 to 01-07. Chapter 01-03 (JSON-RPC 2.0) matters most: you should know the request/response envelope (`jsonrpc`, `id`, `method`, `params`, `result`/`error`) and the standard error codes (`-32700` parse error, `-32601` method not found, `-32602` invalid params).
- **From your background:** you do not need to be taught what a thread, a file descriptor, or a syscall is. Rust's async model will be explained against that knowledge.
- **Tooling:** install Rust via the official `rustup` installer (see References). Verify with `cargo --version`. Any 1.7x-or-later stable toolchain works for this chapter; the code uses only stable features.
- **Crate policy for this chapter:** `tokio`, `serde`, `serde_json` only — matching the Season 01 constraint. No HTTP framework, no MCP SDKs.

## 4. Theory: Detailed Explanation

### 4.1 Ownership: the one idea the whole language hangs on

Every value in Rust has exactly one **owner**. When the owner goes out of scope, the value is dropped — deterministically, at a compile-time-known point. No GC, no reference-counting scan; destruction is code the compiler inserted.

1. **Moving.** Assignment transfers ownership. `let s2 = s1;` leaves `s1` unusable — enforced by the compiler, not a runtime check. A function that consumes a connection object literally takes it away from you; use-after-free becomes unrepresentable.
2. **Borrowing.** Instead of moving, you lend: `&T` (shared, read-only, many at once) or `&mut T` (exclusive, exactly one). The aliasing rule — any number of readers XOR one writer — is enforced at compile time, like a well-run incident timeline: everyone may read, one person writes.
3. **Lifetimes.** Every reference is valid for some region of the program; the compiler infers it, and when it cannot, you annotate: `fn longest<'a>(x: &'a str, y: &'a str) -> &'a str` says "the result lives no longer than either input." Lifetimes are compile-time metadata; in Season 01 you mostly need to *read* them.

**Copy vs Clone.** Trivially duplicable types (`i32`, `bool`, `f64`) implement `Copy`: assignment duplicates silently, like Python ints. Heap-owning types (`String`, `Vec<T>`) are `Clone` but not `Copy`: assignment moves, and duplication is an explicit `.clone()` — an allocation you can grep for in a hot path.

**String vs &str.** `String` is an owned, growable heap buffer; `&str` is a borrowed view into UTF-8 bytes someone else owns. Functions take `&str` (borrow, don't consume); store `String` when the value must outlive the caller's frame.

### 4.2 Types: structs, enums, traits

- A **struct** groups named fields; `struct ServiceCheck { host: String, healthy: bool }`.
- An **enum** is a sum type: exactly one of several variants, each possibly carrying data — `enum Health { Healthy, Degraded(u8), Down }`. It replaces "stringly typed" status fields and `Union[...]`-plus-`isinstance` chains.
- A **trait** is a shared interface any type can implement — like a Python protocol, but resolved statically. `impl Probe for TcpProbe { ... }` attaches behavior to a type; traits + enums give polymorphism without inheritance.

### 4.3 Error handling: `Result`, `Option`, `?`, no exceptions

Rust has no `try/except`. Fallible functions encode failure in their type: `Option<T>` (`None | Some(T)`) for absence, `Result<T, E>` (`Ok(T) | Err(E)`) for failure. The `?` operator is typed early-return: on `Ok` it yields the value; on `Err` it returns the error from the current function (converting via `From` if needed). Python-like brevity, with every failure path visible in a signature.

`unwrap()`/`expect()` panic on failure. Idiomatic rule: acceptable in tests and examples; in production a panic is a bug you chose. Panics unwind (or abort, per profile configuration) and kill the task/thread — not a control-flow mechanism.

### 4.4 Pattern matching

`match` deconstructs enums exhaustively — the compiler errors if you miss a variant. `if let Some(x) = opt` is the one-case idiom. Matching replaces both `switch` and most `isinstance` chains.

### 4.5 serde: JSON as typed data

`#[derive(Serialize, Deserialize)]` generates JSON mapping code for a struct. Two modes matter: **typed** — `serde_json::from_str::<RpcRequest>(line)?` makes wrong types `Err` at the boundary, never deeper in the program; and **untyped** — `serde_json::Value`, a dynamic JSON tree for open-shaped fields like JSON-RPC `params`, narrowed afterwards with `from_value::<T>(v)` or `Value::as_str()`. Field attributes you will use constantly: `#[serde(default)]`, `#[serde(rename_all = "camelCase")]`, `#[serde(skip_serializing_if = "Option::is_none")]`.

### 4.6 Tokio: async Rust

An `async fn` does not run when called — it returns a **future**, a pollable state machine. `.await` suspends the current *task* (not the OS thread) until ready. The Tokio runtime is the scheduler + I/O driver:

- `#[tokio::main]` builds a multi-threaded runtime and runs your `async fn main`.
- `tokio::spawn(fut)` starts a task concurrently, returning a `JoinHandle<T>` (`.await` gives the output, or a `JoinError` if the task panicked).
- `tokio::sync::mpsc::channel(cap)` is a bounded multi-producer/single-consumer channel: `tx.send(v).await` applies backpressure when full; `rx.recv().await` yields `Option<T>` (`None` once all senders drop).
- `tokio::select!` polls several futures and runs the branch of the **first** to complete — the tool for timeouts, cancellation, shutdown races.
- `tokio::time::timeout(dur, fut).await` wraps a future with a deadline.

The critical operational rule: **never block inside `async fn`.** A blocking syscall (`std::fs::read_to_string`, a long CPU loop) parks the OS thread; a handful of blocked tasks stalls the whole runtime. Use `tokio::fs` for filesystem I/O and `tokio::task::spawn_blocking` for CPU-bound work.

### 4.7 Shared state across tasks

Tasks may migrate between threads, so shared data must be `Send + Sync`. The standard pattern: `Arc<T>` (atomically reference-counted shared ownership) wrapping `tokio::sync::Mutex<T>` (an async lock; `.lock().await` suspends the task instead of parking the thread).

Why not the alternatives? `RefCell<T>` is `!Sync`: `Arc<RefCell<T>>` cannot be shared across tasks at all — rejected before you write a bug. A `std::sync::Mutex` guard held across `.await` makes the future `!Send`, so `tokio::spawn` rejects it (compile error on the multi-thread runtime); on a single-threaded runtime where it compiles, it can deadlock: task A holds the lock and sleeps, task B calls `lock()` and blocks the only thread, and A never wakes.

## 5. Fundamental Concepts

| Concept | What it is | Infrastructure analogue |
|---|---|---|
| Ownership | One owner per value; drop at scope end | File descriptor ownership in a wrapper |
| Borrow (`&`, `&mut`) | Temporary access, checked at compile time | Read-only vs exclusive lock on config |
| Lifetime | Compile-time region of reference validity | "Pointer valid for this request" |
| Enum | Sum type, one variant at a time | Status: `up \| degraded \| down` |
| Trait | Static interface | Python protocol / Go interface |
| `Result<T,E>` | Typed failure in the signature | Exit code + typed error struct |
| Future | Pollable state machine | A `select()`-able event source |
| Task | Runtime-scheduled concurrency unit | Goroutine, but compile-checked for `Send` |
| `Arc<Mutex<T>>` | Shared mutable state | Shared state behind a lock, no thread stalls |

## 6. Technical Architecture

A Rust + Tokio JSON-RPC service has four layers, each with a compile-time contract:

```
┌─────────────────────────────────────────────────────────────────┐
│ 4. TRANSPORT (tokio::io)                                        │
│    stdin/stdout or TCP; line-delimited JSON; async read/write   │
├─────────────────────────────────────────────────────────────────┤
│ 3. PROTOCOL (serde + serde_json)                                │
│    RpcRequest / RpcResponse structs; JSON ⇄ typed Rust at the   │
│    boundary; Value for open-shaped fields (params)              │
├─────────────────────────────────────────────────────────────────┤
│ 2. DISPATCH (match on method)                                   │
│    exhaustive routing; typed params via from_value;            │
│    JSON-RPC error codes (-32700/-32601/-32602)                  │
├─────────────────────────────────────────────────────────────────┤
│ 1. DOMAIN (structs/enums/traits, Result-based)                  │
│    ServiceCheck, Health, Probe trait; no JSON knowledge here    │
└─────────────────────────────────────────────────────────────────┘
        compiled together by cargo; single static binary
```

The same layering you apply to FastAPI (transport → serialization → routing → domain) maps one-to-one; the difference is that layers 2–4's contracts are enforced by the compiler rather than by tests.

## 7. Internal Execution Details

**What the compiler does with ownership.** There is no runtime ownership check. The borrow checker is a compile-time proof: it verifies that no reference outlives its referent and that no aliasing rule is violated, then erases the lifetimes from the generated machine code. `Release` binaries carry zero borrow-checking overhead.

**What the compiler does with `async fn`.** `async fn f() -> T` compiles to a function returning an anonymous type implementing `Future<Output = T>` — a state machine with one state per suspension point. Every local variable that lives across an `.await` becomes a field of that state machine. This is why a value held across `.await` must be `Send` for the task to be `Send`: it physically lives inside the future that may migrate threads. When you write `let mut g = state.lock().await; ... .await ...;` the guard becomes a field of the future; `MutexGuard` is `!Send`, so the future is `!Send`, so `tokio::spawn` refuses it. The error is loud and early — by design.

**What the runtime does with tasks.** Tokio's multi-threaded scheduler keeps a work queue per worker thread; `spawn` pushes the future onto a queue; workers poll tasks until a future returns `Pending`, then park that task and move on. The I/O driver (epoll/kqueue/IOCP) and a timer wheel wake parked tasks. `.await` is thus cheap: no thread context switch, just a state machine park. Blocking breaks this contract: a blocked worker cannot poll anyone else.

**Panics.** A panic in a task unwinds that task and marks its `JoinHandle` result as `JoinError`; by default the rest of the process continues. A panic on the main thread ends the process with a non-zero exit. Panic behavior is not an error-handling mechanism — model errors in `Result`.

## 8. Diagrams

**Request lifecycle of the worked example (stdio JSON-RPC server):**

```
 client process                our binary (one task)                runtime
 ─────────────                ──────────────────────                ────────
 write JSON line ──stdin──▶ BufReader::lines()
                             next_line().await ──── Pending ──▶ parked
                                                ◀── woken by I/O driver
                             from_str::<RpcRequest>
                                 │ Ok                │ Err
                                 ▼                   ▼
                             match method      RpcResponse::err(-32700)
                                 │
              ┌──────────────────┼───────────────────┐
              ▼                  ▼                   ▼
          "tools/list"       "tools/call"        other
              │                  │                   ▼
              │        from_value::<ToolCallParams>  err(-32601)
              │            Ok│        │Err
              │              ▼        ▼
              │       execute tool   err(-32602)
              └────────┬───────────┘
                       ▼
             serde_json::to_string(&resp)
                       │
             stdout.write_all(...).await ──▶ flush ──▶ client reads line
```

**Task lifecycle and shared state:**

```
   tokio::spawn(task A)      tokio::spawn(task B)
        │                        │
        ▼                        ▼
   probe_host(...)           probe_host(...)
        │ tx.send(result).await   │
        ▼                        ▼
   ┌── mpsc channel (cap 32) ──┐
   │                           │
   ▼                           ▼
 rx.recv() ◀── select! ── timeout(2s)
   │        (first ready wins)
   ▼
 state.lock().await  →  Arc<tokio::sync::Mutex<FleetState>>
   │  guard DROPPED before any .await → future stays Send
   ▼
 update counters, print
```

## 9. Code Examples

### 9.1 Example 1 — ownership, borrowing, `Result`, and `match` (no dependencies)

A common-log-format line parser. Note: errors are values, `?` propagates, and the enum is matched exhaustively.

```rust
use std::fmt;

/// One parsed line of an access log (subset of Common Log Format).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AccessLogLine {
    pub host: String,
    pub method: String,
    pub path: String,
    pub status: u16,
    pub bytes: u64,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum LogParseError {
    MissingField(&'static str),
    BadStatus(String),
}

impl fmt::Display for LogParseError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            LogParseError::MissingField(name) => write!(f, "missing field: {name}"),
            LogParseError::BadStatus(raw) => write!(f, "bad status code: {raw}"),
        }
    }
}

impl std::error::Error for LogParseError {}

/// Parse a line like:
/// `10.0.7.2 - - GET /healthz 200 15`
pub fn parse_access_line(line: &str) -> Result<AccessLogLine, LogParseError> {
    let mut parts = line.split_whitespace();
    let host = parts.next().ok_or(LogParseError::MissingField("host"))?.to_string();
    let _ident = parts.next().ok_or(LogParseError::MissingField("ident"))?;
    let _user = parts.next().ok_or(LogParseError::MissingField("user"))?;
    let method = parts.next().ok_or(LogParseError::MissingField("method"))?.to_string();
    let path = parts.next().ok_or(LogParseError::MissingField("path"))?.to_string();
    let status_raw = parts.next().ok_or(LogParseError::MissingField("status"))?;
    let bytes_raw = parts.next().ok_or(LogParseError::MissingField("bytes"))?;

    let status: u16 = status_raw
        .parse()
        .map_err(|_| LogParseError::BadStatus(status_raw.to_string()))?;
    let bytes: u64 = bytes_raw
        .parse()
        .map_err(|_| LogParseError::BadStatus(bytes_raw.to_string()))?;

    Ok(AccessLogLine { host, method, path, status, bytes })
}

fn main() {
    let line = "10.0.7.2 - - GET /healthz 200 15";

    // Exhaustive matching on a Result.
    match parse_access_line(line) {
        Ok(parsed) => println!("{} {} -> {} ({} bytes)", parsed.method, parsed.path, parsed.status, parsed.bytes),
        Err(e) => eprintln!("parse failed: {e}"),
    }

    // Ownership in action: `parsed` is moved into `report`.
    fn report(line: AccessLogLine) -> String {
        format!("host {} served {}", line.host, line.path)
    }
    let parsed = parse_access_line(line).expect("fixture line is valid");
    let summary = report(parsed); // moved: `parsed` is unusable after this
    println!("{summary}");

    // Borrowing: read access without taking ownership.
    let line2 = parse_access_line(line).expect("fixture line is valid");
    let is_error = line2.status >= 500; // borrows a field; line2 still owned
    println!("is_error={is_error}, host still owned: {}", line2.host);
}
```

### 9.2 Example 2 — serde round-trip and JSON-RPC dispatch (mirrors Chapter 01-03)

`Cargo.toml`:

```toml
[package]
name = "jsonrpc-stdio"
version = "0.1.0"
edition = "2021"

[dependencies]
serde = { version = "1", features = ["derive"] }
serde_json = "1"
tokio = { version = "1", features = ["full"] }
```

`main.rs` — the protocol layer plus dispatch:

```rust
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

/// JSON-RPC 2.0 request envelope (subset used by this server).
#[derive(Debug, Clone, Deserialize)]
pub struct RpcRequest {
    #[serde(default)]
    pub jsonrpc: String,
    pub method: String,
    #[serde(default)]
    pub params: Value,
    #[serde(default)]
    pub id: Option<Value>,
}

#[derive(Debug, Clone, Serialize)]
pub struct RpcError {
    pub code: i64,
    pub message: String,
}

#[derive(Debug, Serialize)]
pub struct RpcResponse {
    pub jsonrpc: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub id: Option<Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub result: Option<Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub error: Option<RpcError>,
}

impl RpcResponse {
    pub fn ok(id: Option<Value>, result: Value) -> Self {
        Self { jsonrpc: "2.0".into(), id, result: Some(result), error: None }
    }
    pub fn err(id: Option<Value>, code: i64, message: impl Into<String>) -> Self {
        Self {
            jsonrpc: "2.0".into(),
            id,
            result: None,
            error: Some(RpcError { code, message: message.into() }),
        }
    }
}

/// Typed shape for `params` of a `tools/call` request.
#[derive(Debug, Deserialize)]
pub struct ToolCallParams {
    pub name: String,
    #[serde(default)]
    pub arguments: Value,
}

/// Dispatch one request. This mirrors the Python dispatcher from Chapter 01-03:
/// route on `method`, narrow `params` to a typed struct, answer or return a
/// JSON-RPC error code.
pub fn dispatch(req: RpcRequest) -> RpcResponse {
    match req.method.as_str() {
        "tools/list" => RpcResponse::ok(
            req.id,
            json!({
                "tools": [{
                    "name": "service_status",
                    "description": "Return the health of one systemd service.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"service": {"type": "string"}},
                        "required": ["service"]
                    }
                }]
            }),
        ),
        "tools/call" => {
            let params: ToolCallParams = match serde_json::from_value(req.params.clone()) {
                Ok(p) => p,
                Err(e) => return RpcResponse::err(req.id, -32602, format!("invalid params: {e}")),
            };
            if params.name != "service_status" {
                return RpcResponse::err(req.id, -32602, format!("unknown tool: {}", params.name));
            }
            let service = params
                .arguments
                .get("service")
                .and_then(Value::as_str)
                .unwrap_or("unknown");
            RpcResponse::ok(
                req.id,
                json!({"content": [{"type": "text", "text": format!("{service}: active (running)") }]}),
            )
        }
        other => RpcResponse::err(req.id, -32601, format!("method not found: {other}")),
    }
}

fn main() {
    let raw = r#"{"jsonrpc":"2.0","id":1,"method":"tools/call",
                 "params":{"name":"service_status","arguments":{"service":"nginx"}}}"#;
    let req: RpcRequest = serde_json::from_str(raw).expect("fixture is valid JSON");
    let resp = dispatch(req);
    println!("{}", serde_json::to_string_pretty(&resp).expect("response serializes"));
}
```

### 9.3 Example 3 — the Tokio stdio server (transport + concurrency)

Replace `main` from Example 2 with this; the rest of the file stays.

```rust
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let reader = BufReader::new(tokio::io::stdin());
    let mut out = tokio::io::stdout();
    let mut lines = reader.lines();

    while let Some(line) = lines.next_line().await? {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let response = match serde_json::from_str::<RpcRequest>(trimmed) {
            Ok(req) => dispatch(req),
            Err(e) => RpcResponse::err(None, -32700, format!("parse error: {e}")),
        };
        let mut encoded = serde_json::to_string(&response)?;
        encoded.push('\n');
        out.write_all(encoded.as_bytes()).await?;
        out.flush().await?;
    }
    Ok(())
}
```

Test it without a client library:

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"service_status","arguments":{"service":"nginx"}}}' | cargo run --release
```

### 9.4 Example 4 — concurrent probes: `spawn`, `mpsc`, `select!`, `Arc<Mutex>`

```rust
use std::sync::Arc;
use std::time::Duration;

use tokio::sync::{mpsc, Mutex};

#[derive(Debug, Default)]
struct FleetState {
    checks_run: u32,
    degraded: u32,
}

#[derive(Debug)]
struct CheckResult {
    host: String,
    healthy: bool,
}

async fn probe_host(host: String, tx: mpsc::Sender<CheckResult>) {
    // Simulated probe latency (deterministic; no external crates needed).
    let latency = Duration::from_millis(30 + (host.len() as u64 % 5) * 25);
    tokio::time::sleep(latency).await;
    let healthy = !host.contains("host-7");
    let _ = tx.send(CheckResult { host, healthy }).await;
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let (tx, mut rx) = mpsc::channel::<CheckResult>(32);
    let state = Arc::new(Mutex::new(FleetState::default()));

    let mut handles = Vec::new();
    for host in ["host-1", "host-2", "host-3", "host-7", "host-9"] {
        let tx = tx.clone();
        handles.push(tokio::spawn(probe_host(host.to_string(), tx)));
    }
    drop(tx); // last sender dropped when loop copies go out of scope: closes channel

    loop {
        tokio::select! {
            check = rx.recv() => {
                let Some(check) = check else { break };
                let mut s = state.lock().await;
                s.checks_run += 1;
                if !check.healthy { s.degraded += 1 };
                println!("probe {}: healthy={}", check.host, check.healthy);
            }
            _ = tokio::time::sleep(Duration::from_secs(2)) => {
                println!("no probe results for 2s; giving up");
                break;
            }
        }
    }

    for h in handles {
        h.await?; // surfaces JoinError if a probe task panicked
    }

    let s = state.lock().await;
    println!("fleet summary: {} checks, {} degraded", s.checks_run, s.degraded);
    Ok(())
}
```

### 9.5 Example 5 — the blocking mistake, wrong and right

```rust
// WRONG: std::fs blocks the executor thread; other tasks stall.
async fn read_config_wrong(path: &str) -> std::io::Result<String> {
    std::fs::read_to_string(path)
}

// RIGHT: async filesystem I/O.
async fn read_config(path: &str) -> std::io::Result<String> {
    tokio::fs::read_to_string(path).await
}

// RIGHT for CPU-bound work: run on the dedicated blocking pool.
fn contains_subslice(haystack: &[u8], needle: &[u8]) -> bool {
    haystack.windows(needle.len()).any(|window| window == needle)
}

async fn count_error_lines(bytes: Vec<u8>) -> Result<u64, Box<dyn std::error::Error>> {
    let count = tokio::task::spawn_blocking(move || {
        bytes.split(|&b| b == b'\n')
            .filter(|line| contains_subslice(line, b"ERROR"))
            .count() as u64
    })
    .await?;
    Ok(count)
}
```

## 10. Practical Engineering Scenarios

**Scenario: a fleet health-check daemon.** Probe 200 hosts every 30 seconds, aggregate, expose the summary. In Python you would reach for `asyncio.gather` and worry about a blocking library call freezing the loop. In Rust: one task per probe, results over an `mpsc` channel, aggregation behind `Arc<tokio::sync::Mutex>`, a `select!` race between aggregation and shutdown. The compiler rejects the two classic bugs (guard across await, non-`Send` state) before the daemon ever runs.

**Scenario: a protocol server that must not stall.** The stdio JSON-RPC server in Example 3 is structurally what an MCP stdio server is: read a line, parse, dispatch, write a line, forever. When a tool call takes seconds, you spawn it and keep reading — the pattern Season 03 builds into a full MCP server.

**Scenario: parsing untrusted logs at line rate.** Example 1's parser returns `Result`; a malformed line is data, not an exception. In a log-ingestion service you count parse failures per source and keep going — the semantics you want for telemetry pipelines, enforced by the type system.

## 11. Common Mistakes

1. **Cloning everything to appease the borrow checker.** `.clone()` on every handoff "works" but hides the design question: who owns this value? Fix the ownership (pass `&str`, return owned `String`, restructure scopes) instead of paying allocations.
2. **Blocking calls inside `async fn`.** `std::fs`, `std::net`, `thread::sleep`, heavy regex loops — all park the worker thread. Use `tokio::fs`, async sockets, `tokio::time::sleep`, `spawn_blocking`. Symptom: the whole service freezes while one request runs.
3. **Holding a `std::sync::Mutex` guard across `.await`.** On the multi-thread runtime it is a compile error (future `!Send`); on a single-thread runtime it is a deadlock waiting to happen. Rule: acquire, mutate, drop — or use `tokio::sync::Mutex` when the critical section genuinely must await.
4. **Reaching for `RefCell` for task-shared state.** `RefCell` is for single-threaded interior mutability. Across tasks you need `Arc` + `Mutex` (async) or message passing.
5. **`unwrap()` in production paths.** One malformed frame from a client becomes a crashed daemon. Convert with `?`, `match`, or explicit error responses.
6. **Treating `async fn` like a thread.** Calling an `async fn` does nothing until `.await`ed or spawned; forgetting to await is the Rust version of Python's "coroutine was never awaited" warning — except the compiler warns on unused `#[must_use]` futures.
7. **Unbounded channels.** `tokio::sync::mpsc` is bounded by design; the unbounded variant removes backpressure and turns overload into memory growth. Size the bound; let senders await.

## 12. Security Implications

**Memory safety as a vulnerability-class eliminator.** Microsoft's Security Response Center has published that approximately 70% of the CVEs Microsoft fixes and assigns each year have memory-safety issues as their root cause — a proportion they report has stayed roughly constant for over a decade despite training, code review, and static analysis (MSRC blog, 2019; see References). The engineering claim is narrow and important: use-after-free, out-of-bounds access, and double-free are *classes* of bugs that Rust's safe subset makes unrepresentable at compile time. It does not eliminate logic bugs, injection, or misconfiguration — but it removes the class that produces the most CVEs in systems code.

**Panic behavior is a security decision.** A panic on malformed input is a remote DoS primitive: in a protocol server, every `unwrap()` on client-controlled data is a crash-on-demand. Model failures as `Result` and answer with protocol-level errors (`-32700`, `-32602`).

**Unsafe code is an explicit, auditable boundary.** `unsafe` blocks are where Rust's guarantees are manually upheld; they are greppable and reviewable. You will write none in Season 01 — knowing they are explicit is the point.

**Supply chain stays boring.** `serde`, `serde_json`, and `tokio` are among the most audited crates in the ecosystem, but the same discipline applies as for Python packages: pin versions, review dependency diffs, and do not add a crate for what the standard library does.

## 13. Performance Considerations

- **Zero-cost abstractions.** Generics monomorphize; statically-dispatched traits compile to direct calls; iterators compile to loops. The abstraction does not appear in the binary.
- **No GC pauses.** Destruction happens at deterministic points; tail latency is bounded by your code, not a collector — the property that makes Rust the default for latency-sensitive daemons.
- **Allocation visibility.** Every `.clone()`, `to_string()`, and `Vec` growth is an explicit allocation. In hot paths (per-line log processing), borrow (`&str`, `&[u8]`) instead of copying.
- **Async is cheap but not free.** A task is a heap-allocated state machine; millions of tasks cost memory. For 10k concurrent connections it is the right tool; for 200 hosts it is trivially fine.
- **Compilation is the slow iteration loop.** `cargo check` before `cargo build`; debug builds for iteration, `--release` for benchmarks. Accept this trade-off consciously (Section 14).

## 14. Engineering Trade-offs

**Choose Rust when:** the component is long-lived, concurrent, and failure-expensive (protocol servers, agents, proxies, single-binary CLI tools shipped to heterogeneous hosts); the team can absorb the learning curve; correctness at the type level pays for compile time.

**Do not choose Rust when:** iteration speed dominates (prototype analysis scripts, one-off migrations — Python wins); the team has no Rust experience and the deadline is this quarter; the project lives at a C-ABI boundary where you will fight `unsafe` anyway; the hot path is glue between services — the bottleneck is the network, not the runtime.

**Rust vs Python in this academy:** Season 01's Python chapters optimize for learning protocol semantics quickly; this chapter and Season 03 optimize for production daemons. The final architecture uses both — Python for tooling and analysis, Rust for the serving layer. Knowing which to reach for is itself a Season 01 objective.

## 15. Official References

All URLs accessed 2026-12-19.

1. The Rust Book — ownership, borrowing, lifetimes, enums, error handling: https://doc.rust-lang.org/book/ (stable content; tracks the current edition).
2. Rust standard library documentation: https://doc.rust-lang.org/std/ (version-dependent: matches your installed toolchain).
3. The Tokio tutorial (official) — async fundamentals, spawning, channels, `select!`: https://tokio.rs/tokio/tutorial (stable; follows the released tokio 1.x line).
4. Tokio API reference on docs.rs — `spawn`, `select!`, `mpsc`, `time::timeout`, `sync::Mutex`: https://docs.rs/tokio/latest/tokio/ (version-dependent: always read the docs for the version in your `Cargo.toml`).
5. serde framework documentation — derive attributes, data model: https://serde.rs/ (stable).
6. `serde_json` API reference — `Value`, `from_str`, `from_value`, `to_string`: https://docs.rs/serde_json/latest/serde_json/ (version-dependent).
7. Asynchronous Programming in Rust (official async book) — futures, executors, `Send`/`Sync`: https://rust-lang.github.io/async-book/ (stable).
8. MSRC blog, "We need a safer systems programming language" (July 2019) — the ~70% memory-safety CVE analysis: https://msrc-blog.microsoft.com/2019/07/16/we-need-a-safer-systems-programming-language/ (historical analysis; the figure is a class-level statistic, not a current-year audit).
9. Official Rust MCP SDK (`rmcp`) — ecosystem context only, used from Season 03: https://github.com/modelcontextprotocol/rust-sdk and https://docs.rs/rmcp (version-dependent; direct fetch verification of docs.rs was not possible from this environment on 2026-12-19 — treat the docs.rs path as the canonical crate documentation location).
10. JSON-RPC 2.0 specification — error codes and envelope used in the worked example: https://www.jsonrpc.org/specification (stable specification).

## 16. Practical Exercises

The matching exercise file is [`exercises/exercise-01-08.md`](../exercises/exercise-01-08.md) (repo-relative: `seasons/season-01/exercises/exercise-01-08.md`). Highlights:

- **Exercise 01-08-3 (debugging):** a Tokio service that compiles but deadlocks — find the `std::sync::Mutex` guard held across an `.await` and fix it two different ways.
- **Exercise 01-08-4 (design):** design the ownership and channel topology for a multi-host log-tailing daemon, then defend the design against three stated constraints.
- **Exercise 01-08-5 (advanced):** extend the JSON-RPC dispatcher with typed `initialize` handling and a graceful-shutdown race using `select!`.

## 17. Knowledge Review

1. **Q: Why does `let s2 = s1;` invalidate `s1` for a `String` but not for an `i32`?**
   A: `String` owns a heap buffer; assignment moves ownership so there is exactly one owner responsible for freeing it. `i32` is `Copy`: its bits are duplicated trivially, so both variables stay valid.
2. **Q: Your future fails to compile with "cannot be sent between threads safely" after you added a lock. What did you almost certainly do?**
   A: Held a `std::sync::MutexGuard` (or another `!Send` value) across an `.await` point. The guard becomes a field of the generated state machine, making the future `!Send`, which `tokio::spawn` rejects. Scope the guard tightly or switch to `tokio::sync::Mutex`.
3. **Q: What is the difference between `String` and `&str`, and which should a function parameter use?**
   A: `String` is an owned, growable heap buffer; `&str` is a borrowed view into UTF-8 bytes. Parameters should take `&str` (callers pass either form; no ownership transfer, no allocation).
4. **Q: Why is `std::fs::read_to_string` inside an `async fn` a bug, and what are the two correct fixes?**
   A: It performs a blocking syscall, parking the worker thread so other tasks on that thread cannot run. Use `tokio::fs::read_to_string(...).await` for I/O, or `tokio::task::spawn_blocking` for CPU-bound or blocking work.
5. **Q: What does `?` do on a `Result<T, E>`?**
   A: On `Ok`, it unwraps the value; on `Err`, it returns the error from the enclosing function early, applying `From` conversion into the function's declared error type. It is typed early-return, not an exception.

## 18. Chapter Examination

The chapter examination for 01-08 is maintained in `assessments/season-01/quizzes/quiz-01-08.md` (repo-root-relative path). It tests: ownership and borrowing rules, `Result`/`Option`/`?` semantics, serde field attributes, Tokio task and channel mechanics, and the three classic async mistakes — with code-reading questions in the same style as Section 9's examples.
