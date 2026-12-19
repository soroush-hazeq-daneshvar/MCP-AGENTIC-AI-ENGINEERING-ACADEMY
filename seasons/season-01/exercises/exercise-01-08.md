# Exercise 01-08 — Rust Foundations and Async with Tokio

**Linked lesson:** [01-08-rust-foundations-and-async-tokio.md](../lessons/01-08-rust-foundations-and-async-tokio.md)  
**Estimated total time:** 3–4 hours  
**Prerequisites:** Lesson 01-08 (study before attempting); a Rust toolchain installed via `rustup`; `cargo` available in `$PATH`.

---

## Exercise 01-08-1 — Access-log parser (ownership warm-up)

**Statement:** Implement a function `parse_access_line(line: &str) -> Result<AccessLogLine, LogParseError>` as shown in the lesson's Example 1. Extend the parser to handle the optional `referer` and `user_agent` fields at the end of the Common Log Format line. Use `Option<String>` for those fields. If the line has fewer than 7 fields, return `LogParseError::MissingField`. If fewer than 9, default the referer and user-agent to `None`. Write five unit tests covering: one valid full line, one valid minimal line, one empty line, one line with a non-numeric status code, and one line with a non-numeric byte count.

**Expected deliverable:** A `cargo` project with `lib.rs` containing the types and parser, plus `#[cfg(test)] mod tests` embedded directly in the same file.

**Acceptance criteria:**
- Compiles with `cargo build`; tests pass with `cargo test`.
- All five test cases specified above are present and pass.
- No `unwrap()` in library code; all errors via `Result`.

**Hints:**
- `line.split_whitespace()` yields an iterator; `.next()` returns `Option<&str>`.
- `ok_or(...)` converts `Option` to `Result` with a custom error value.
- The `#[derive(Debug, Clone, PartialEq, Eq)]` derives from the lesson apply to the extended struct.

**Estimated time:** 30 minutes.

---

## Exercise 01-08-2 — JSON-RPC dispatcher with serde

**Statement:** Implement the JSON-RPC 2.0 dispatcher from Example 2 of the lesson, then add three new methods:

1. `"initialize"` — params: `{"protocolVersion": "2026-07-28", "clientInfo": {"name": str, "version": str}}`. Validate that `protocolVersion` equals `"2026-07-28"` or return error `-32602`. On success, return `{"protocolVersion": "2026-07-28", "serverInfo": {"name": "academy-server", "version": "0.1.0"}, "capabilities": {"tools": {}}}`.
2. `"ping"` — no params needed; return `{"pong": true}`.
3. `"echo"` — params: an arbitrary JSON value under key `"message"`; return `{"message": <the value>}`.

If `params` is not structured as expected for each method, return protocol error `-32602` with a message describing which field was wrong.

**Expected deliverable:** A `main.rs` that accepts a JSON-RPC request as a hardcoded `&str`, dispatches it, and prints the response. Use the same `RpcRequest` / `RpcResponse` types from the lesson.

**Acceptance criteria:**
- `tools/list`, `tools/call` (with `service_status`), `initialize`, `ping`, and `echo` all dispatch correctly.
- A missing `protocolVersion` field in `initialize` returns `-32602`.
- A request to a non-existent method returns `-32601`.

**Estimated time:** 45 minutes.

---

## Exercise 01-08-3 — Debug a deadlocked Tokio service

**Statement:** The starter code below compiles but hangs forever. Copy-paste it into a new `cargo` binary project; diagnose the deadlock; fix it two different ways.

**Starter code:**

```rust
use std::sync::{Arc, Mutex};
use tokio::time::{sleep, Duration};

async fn increment(counter: Arc<Mutex<u32>>) {
    let mut guard = counter.lock().unwrap();
    *guard += 1;
    sleep(Duration::from_millis(10)).await; // simulate some async work
    *guard += 1;
}

#[tokio::main]
async fn main() {
    let counter = Arc::new(Mutex::new(0_u32));
    let mut handles = Vec::new();
    for _ in 0..5 {
        let c = counter.clone();
        handles.push(tokio::spawn(increment(c)));
    }
    for h in handles {
        h.await.unwrap();
    }
    println!("counter: {}", *counter.lock().unwrap());
}
```

**Tasks:**
1. Explain in one paragraph why the code deadlocks (or fails to compile on the current thread runtime).
2. **Fix A:** restructure the function so the `MutexGuard` does not cross the `.await` point.
3. **Fix B:** swap `std::sync::Mutex` for `tokio::sync::Mutex` and adjust the call sites.

**Acceptance criteria:** Both fixes run to completion and print `counter: 10`. Each fix is in a separate pair of files or a separate branch in the same project.

**Estimated time:** 40 minutes.

---

## Exercise 01-08-4 — Design: ownership topology for a log-tailing daemon

**Statement:** Design the ownership, channel, and task topology for a daemon that tails journald on N hosts in parallel and writes matched lines to a single SQLite database. You do not implement it (that is Exercise 01-08-5); you produce a diagram and a one-page design document.

**Constraints:**
- Each host has a separate task receiving lines over a TCP connection (simulated; do not implement real journald).
- All tasks push matched lines into a single consumer that inserts into SQLite.
- The consumer must not become a bottleneck: write a design note about how you bound the channel and why that size.
- The code must compile under the Season 01 crate limit (`tokio`, `serde`, `serde_json` only).

**Expected deliverable:** An ASCII-art diagram (like Section 8 of the lesson) showing tasks, channels, and `Arc`/`Mutex` placements; plus a paragraph explaining why the design satisfies the `Send + Sync` requirements.

**Acceptance criteria:** The diagram shows at least three host tasks, one channel, one consumer task, and at least one `Arc` wrapping something. The paragraph correctly identifies why each cross-task boundary type is `Send`.

**Estimated time:** 35 minutes.

---

## Exercise 01-08-5 — Concurrent probes with `select!` and graceful shutdown

**Statement:** Implement the concurrent probe runner from Example 4 of the lesson, then extend it:

1. Add a `tokio::signal::ctrl_c()` handler (use `tokio::signal` — part of the `full` feature) that, when SIGINT arrives, drains any remaining probe results from the channel and prints a final summary before exiting.
2. Add a second `select!` arm on a `tokio::time::interval` that prints `"heartbeat"` every 500 ms while the main loop waits. The heartbeat must not interfere with probe result processing.
3. Add one probe that intentionally panics after 100 ms; catch the `JoinError` without crashing the whole process.

**Deliverable:** A `main.rs` that runs, responds to Ctrl+C, prints heartbeats, and survives a panicked probe.

**Acceptance criteria:**
- Ctrl+C within 3 seconds prints a summary of whatever results were collected before shutdown.
- Heartbeats appear on stdout roughly every 500 ms (no strict precision, ±100 ms acceptable).
- The panicked probe's failure is logged but does not prevent other probes' results from being recorded.

**Estimated time:** 50 minutes.

---

## Exercise 01-08-6 — Design: choose Rust or Python for a new service

**Statement:** Your team proposes a new internal service: a "log classifier" that reads lines from Kafka, classifies each line as `INFO | WARN | ERROR | UNKNOWN` using a small local LLM (Ollama), and writes an enriched stream back to Kafka. The team has equal Python and Rust experience; the LLM inference is the bottleneck (200 ms per classify call). Write a one-page decision document recommending Rust or Python, with at least three engineering arguments (not preferences) supporting your recommendation. Address the counter-argument for the other language.

**Deliverable:** A markdown document with sections "Context", "Recommendation", "Arguments", and "Counter-argument".

**Acceptance criteria:** Each argument cites a property of the language or runtime discussed in Lesson 01-08 (e.g., tail latency, compilation time, batching under async, ecosystem maturity). The counter-argument engages with the other language's strongest point, not a strawman.

**Estimated time:** 30 minutes.
