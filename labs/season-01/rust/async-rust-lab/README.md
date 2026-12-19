# async-rust-lab — Rust foundations and the Tokio runtime

Standalone lab for **Season 01, Chapter 01-08** (Rust foundations + Tokio).
You are a senior infra engineer who already knows the *concepts* from the
Python and TypeScript labs (fan-out with timeout, JSON-RPC message
types, newline framing). This lab rebuilds the same machinery in Rust so
you can feel how ownership, `Result`, and a real multi-threaded async
runtime change the shape of identical ideas.

Everything is offline and deterministic: no network calls, no servers,
three well-known crates (`tokio`, `serde`, `serde_json`).

## What this lab teaches

- **Ownership and borrowing, in practice.** `&JsonRpcRequest` (a shared
  borrow) instead of a copy; `async move` blocks that own their data so
  Tokio can ship them across threads; `String` vs `&str` (owned vs
  borrowed text) and the `.to_string()` bridge between them.
- **`Result<T, E>` error handling.** No exceptions anywhere. Fallible
  functions return `Ok`/`Err` values, `?` propagates them, `match`
  inspects them — and the compiler refuses to let you touch a value
  without handling its failure case first.
- **serde.** `#[derive(Serialize, Deserialize)]` structs are Rust's
  pydantic models: declarative, with attributes (`untagged`, 
  `skip_serializing_if`) acting like pydantic field options.
- **The Tokio runtime.** Rust ships async *syntax* but no *runtime*;
  Tokio is the scheduler that actually runs futures, across real OS
  threads. `#[tokio::main]` and `#[tokio::test]` attach it.
- **Tasks and channels.** `tokio::spawn` + `JoinHandle` (a receipt you
  await later), and `tokio::sync::mpsc` — a multi-producer,
  single-consumer queue with backpressure, the sibling of
  `asyncio.Queue`.
- **Timeouts and cancellation.** `tokio::time::timeout` races a future
  against a timer; when the timer wins, the future is *dropped*, and
  dropping a future cancels it at its next `.await`.

## Project layout

```
async-rust-lab/
├── Cargo.toml          # manifest: edition 2024, tokio/serde/serde_json
├── src/
│   ├── lib.rs          # JSON-RPC types, parsing, framing, fan_out
│   └── main.rs          # demo runner (cargo run)
└── tests/
    └── protocol.rs      # integration tests (cargo test)
```

`src/lib.rs` is a library crate; `src/main.rs` and `tests/protocol.rs`
are separate crates that link against it — that is why they say
`use async_rust_lab::...` (the package name `async-rust-lab` becomes the
crate name `async_rust_lab`; dashes turn into underscores).

## Requirements

- A Rust toolchain: install with <https://rustup.rs> if you do not have
  one (`curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh`).
- **Rust 1.85 or newer** (the course machine has 1.100). The lab uses
  edition 2024, which requires 1.85+. Check with `rustc --version`.
- Internet access only for the first `cargo build` (downloads the three
  crates); everything after that is offline.

## Setup and run

```bash
cd labs/season-01/rust/async-rust-lab
cargo build    # compile (downloads crates on first run)
cargo test     # run the integration test suite
cargo run      # run the demo
```

`cargo test` output ends with:

```
running 22 tests
test error_code_constants_match_spec ... ok
test fan_out_collects_all_results ... ok
test fan_out_with_timeout_marks_slow_task_as_err ... ok
test mpsc_channel_all_tasks_deliver ... ok
test parse_failure_display ... ok
test serde_notification_omits_id_key ... ok
test timeout_returns_elapsed_for_slow_task ... ok
...

test result: ok. 22 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

(One test — `fan_out_reports_panicking_tasks` — prints a panic message
to stderr on purpose: the panic happens *inside a spawned task* and is
captured as data. The test still passes.)

### Expected demo output (`cargo run`)

```
=== Part 1: fan-out health checks (per-task timeout: 120ms) ===

6 services, one Tokio task each; results collected in task order:

  OK    [0] auth ok in 40ms
  OK    [1] billing ok in 60ms
  OK    [2] search ok in 70ms
  FAIL  [3] task 3 timed out after 120ms
  FAIL  [4] task 4 timed out after 120ms
  OK    [5] notifications ok in 30ms

4/6 passed (2 timeouts were expected)

=== Part 2: 8 tasks over an mpsc channel (printed on arrival) ===

  received: service-6: ok after 30ms
  received: service-1: ok after 40ms
  received: service-3: ok after 60ms
  received: service-5: ok after 75ms
  received: service-0: ok after 90ms
  received: service-7: ok after 100ms
  received: service-2: ok after 120ms
  received: service-4: TIMED OUT (>150ms)

(note the arrival order: fastest first, the slow one last, as a timeout)

=== Part 3: JSON-RPC 2.0 round trip ===

framed request: {"jsonrpc":"2.0","method":"tools/list","params":{"cursor":null},"id":1}
parsed back: method=tools/list id=Some(Num(1)) — matches the original
notification: {"jsonrpc":"2.0","method":"initialized"}
              (no "id" key — skip_serializing_if at work)
error response: {"jsonrpc":"2.0","error":{"code":-32601,"message":"no such method"},"id":7} — round trip ok
bad line -> line is not well-formed JSON (server would reply with code -32700)

demo complete.
```

Part 1 and Part 2 make the same choice differently on purpose: Part 1
collects into a `Vec` and prints in *task* order; Part 2 prints on
*arrival* order. Same tools, two policies — a decision you will make in
every real service.

## Python ↔ Rust concept map

| Python (Season 01 Python labs) | Rust / Tokio (this lab) |
| --- | --- |
| `asyncio.gather(*aws)` | `fan_out` (spawn + await handles in order); ecosystem: `futures::future::join_all` |
| `asyncio.gather(..., return_exceptions=True)` | `fan_out`'s `Vec<Result<R, String>>` — failures are values |
| `asyncio.TaskGroup` | `tokio::task::JoinSet` (abort-on-drop semantics) or the manual fan-out here |
| `asyncio.Semaphore(n)` | `tokio::sync::Semaphore` (this lab spawns per task — Tokio tasks are cheap) |
| `asyncio.wait_for(task, timeout)` | `tokio::time::timeout(dur, fut)` — drops the future on expiry |
| `asyncio.sleep(ms)` | `tokio::time::sleep(Duration::from_millis(ms))` |
| `asyncio.Queue` | `tokio::sync::mpsc::channel(cap)` — bounded, with backpressure |
| `asyncio.run(main())` | `#[tokio::main]` / `#[tokio::test]` |
| `CancelledError` | dropping the future (cancellation at the next `.await`); `JoinError` for cancelled/panicked tasks |
| pydantic models | `#[derive(Serialize, Deserialize)]` structs + serde attributes |
| exceptions / `raise ... from` | `Result` + `?` + `map_err` (the error type is part of the signature) |
| `Union[int, str]` | `enum Id { Num(i64), Str(String) }` with `#[serde(untagged)]` |
| `None` / Optional | `Option<T>` — `Some`/`None`, checked by the compiler |

## What to notice while you work through the code

1. **No GIL — and no data races either.** Tokio runs your tasks on
   several OS threads in parallel, unlike Node's single thread. Yet
   nothing here uses a mutex, and nothing can tear: the compiler only
   lets a future cross a thread if it is `Send`, and only lets two
   things share data if at most one of them mutates it. The freedom is
   real, and so is the enforcement.
2. **Panics vs `Result`.** A panic (see `fan_out_reports_panicking_
   tasks` in the tests) is a bug, not an error path: it unwinds one
   *task*, and the `JoinHandle` turns it into an `Err` for the awaiter.
   Expected failures — bad input, timeouts — are `Result` values. Keep
   that line crisp: `Result` for the expected, panic for the broken
   invariant.
3. **Cancellation is dropping.** `tokio::time::timeout` does not send a
   signal you might ignore (compare Node's `AbortSignal`, where a rude
   worker can keep running); it drops the future, which stops it at
   the next `.await` and runs destructors. Cleanup is automatic — but
   only code you put in `Drop` runs.
4. **Order is a choice, again.** `fan_out` awaits handles in spawn
   order, so results are index-ordered; the mpsc demo prints on
   arrival. Awaiting in order does not serialize execution — all tasks
   are already running.
5. **The `Option`/null conflation.** `Option<Value>` maps JSON `null`
   and a missing key to the same `None` — that is why `parse_response`
   rejects only the both-present case (see the struct docs in
   `src/lib.rs`). TypeScript checked key *presence* instead. Neither is
   wrong; know which one your protocol needs.

### Borrow-checker errors you will probably meet (and what they mean)

- **"closure may outlive the current function" / "borrowed value does
  not live long enough"** around `tokio::spawn`: your async block
  borrows a local; tasks may outlive it. Fix: `async move` and own the
  data (clone if needed), exactly like the `tx.clone()` in the demo.
- **"cannot move out of `x`, which is behind a shared reference"**: you
  tried to hand off data you only borrowed. Fix: `clone()`, or take
  ownership by passing the value in.
- **"expected `&str`, found `String`"** (or the reverse): owned vs
  borrowed text. `&s` borrows a `String` as `&str`; `s.to_string()`
  makes an owned copy.
- **"borrow of moved value"**: you used a value after giving it away.
  Rust values have exactly one owner; fix by cloning or restructuring.

## Troubleshooting

- **`error: unknown edition 2024`** or edition parse errors: your
  toolchain is older than 1.85. Run `rustup update stable` and check
  `rustc --version`.
- **Feature-flag confusion (`no method named spawn`, `cannot find macro
  tokio::test`, etc.)**: Tokio gates code behind Cargo features to keep
  binaries small. This lab enables `rt` (spawn/JoinHandle),
  `rt-multi-thread` (`#[tokio::main]`'s scheduler), `macros`
  (`#[tokio::main]`/`#[tokio::test]`), `time` (sleep/timeout), and
  `sync` (mpsc). If you copy code into another project, copy the
  feature list too — or just use `features = ["full"]`.
- **`error[E0432]: unresolved import async_rust_lab`**: run from the
  right directory — `cargo` commands must run inside `async-rust-lab/`
  (where `Cargo.toml` lives), not from the repo root.
- **A test hangs forever**: you forgot `drop(tx)` before the
  `while let Some(...) = rx.recv().await` drain loop — the channel
  never closes. This deadlock is a rite of passage; the demo's Part 2
  has the fix commented.
- **`cargo test` shows a panic in stderr but everything passes**: that
  is `fan_out_reports_panicking_tasks` doing its job — the panic is
  captured by the `JoinHandle` and reported as data.
- **First build is slow**: cargo is compiling tokio and serde from
  scratch (one-time; cached in `target/`). Subsequent builds are
  incremental and fast.
