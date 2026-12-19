//! async-rust-lab — Season 01, Chapter 01-08 (Rust foundations + Tokio).
//!
//! This library mirrors the TypeScript lab (`async-ts-lab`): the same
//! JSON-RPC 2.0 message types, the same newline-framing idea, and the
//! same fan-out-with-timeout pattern — expressed with Rust's tools.
//!
//! If you are new to Rust, the four concepts doing all the work here:
//!
//! * **Ownership & borrowing.** Every value has exactly one owner; you
//!   can lend references (`&T`) instead of handing the value over. You
//!   will see `&JsonRpcRequest` (a shared borrow — read-only) and
//!   `&mut` nowhere, because nothing here mutates in place.
//! * **`Result<T, E>`.** Rust has no exceptions. Fallible functions
//!   return `Ok(value)` or `Err(reason)`, and the `?` operator
//!   propagates errors up the call chain. You MUST handle the error
//!   case to get at the value — the compiler enforces it.
//! * **`Option<T>`.** The type-level answer to "is it there?" —
//!   `Some(value)` or `None`. This is what a nullable field looks like
//!   in Rust; there is no `null` you can forget to check.
//! * **Enums are data.** A Rust enum is a tagged union: each variant
//!   can carry its own payload. Pattern matching (`match`) is how you
//!   take a value apart — and the compiler checks you handled every
//!   variant.
//!
//! PYTHON MAPPING: `Result`/`Option` play the roles that exceptions and
//! `None` play in Python, but as ordinary values you can see, store,
//! and pass around — closer to returning tuples than to raising.

use serde::{Deserialize, Serialize};
use std::future::Future;
use std::time::Duration;

// ---------------------------------------------------------------------------
// JSON-RPC 2.0 message types
// ---------------------------------------------------------------------------

/// The `id` of a JSON-RPC message: the spec allows a string or a number.
///
/// RUST NOTE: "one of several shapes" is an ENUM — each variant carries
/// its own payload. `#[serde(untagged)]` tells serde to serialize the
/// *inner* value directly (no `{"Num": 7}` wrapper) and, when
/// deserializing, to try each variant in order until one fits. JSON `7`
/// becomes `Id::Num(7)`; JSON `"abc"` becomes `Id::Str("abc")`.
///
/// PYTHON MAPPING: `Union[int, str]` in a pydantic model.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(untagged)]
pub enum Id {
    Num(i64),
    Str(String),
}

/// A JSON-RPC 2.0 request (or notification, when `id` is `None`).
///
/// RUST NOTES, field by field:
/// * `#[derive(...)]` generates the implementations listed: `Debug`
///   (printing), `Clone`, `PartialEq` (comparing with `==`), and serde's
///   `Serialize`/`Deserialize`. Deriving is how plain data types get
///   their behavior without hand-writing boilerplate.
/// * `jsonrpc: String` — the version. Unlike the TypeScript lab, where
///   the literal type `"2.0"` makes a wrong version a compile error,
///   here the field accepts any string; `parse_request` checks it at
///   runtime, because the check concerns data from OUTSIDE, which the
///   compiler never sees. (Same lesson as the TS lab, opposite layer.)
/// * `params: Option<serde_json::Value>` — `serde_json::Value` is
///   arbitrary JSON (like Python's `dict`/`list`/etc.); `Option` makes
///   the field optional.
/// * `#[serde(skip_serializing_if = "Option::is_none")]` — when the
///   field is `None`, leave the KEY out of the JSON entirely. That is
///   what makes a notification serialize without an `id` member, as the
///   JSON-RPC spec requires. (Without it, serde would emit
///   `"id": null`, which is a discouraged-but-different message.)
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct JsonRpcRequest {
    pub jsonrpc: String,
    pub method: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub params: Option<serde_json::Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub id: Option<Id>,
}

/// A JSON-RPC 2.0 response.
///
/// SPEC RULE: a response carries EITHER `result` (success) OR `error`
/// (failure). `parse_response` rejects responses carrying both.
///
/// RUST NUANCE worth internalizing: `result: Option<Value>` cannot
/// distinguish `"result": null` (a legal success!) from an absent key —
/// serde maps both to `None`. A production protocol crate handles this
/// with a custom deserializer; for this lab we note it and only reject
/// the genuinely-ambiguous both-present case. Compare with the TS lab,
/// which checks key presence with `in` — each language's type system
/// draws the line in a slightly different place.
///
/// `id` is `Option<Id>` WITHOUT a skip attribute: responses always
/// carry an id, and it serializes as `null` when the request could not
/// be identified (e.g. the input was unparseable). `None` -> `"id":null`
/// is exactly the behavior we want here.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct JsonRpcResponse {
    pub jsonrpc: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub result: Option<serde_json::Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub error: Option<JsonRpcError>,
    pub id: Option<Id>,
}

/// A JSON-RPC error object (spec section 5.1).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct JsonRpcError {
    pub code: i64,
    pub message: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub data: Option<serde_json::Value>,
}

/// Reserved JSON-RPC 2.0 error codes (spec section 5.1).
///
/// RUST NOTE: plain associated constants — the role an `IntEnum` plays
/// in the Python lab. `const` items are compiled in wherever used.
pub const PARSE_ERROR: i64 = -32700;
pub const INVALID_REQUEST: i64 = -32600;
pub const METHOD_NOT_FOUND: i64 = -32601;
pub const INVALID_PARAMS: i64 = -32602;
pub const INTERNAL_ERROR: i64 = -32603;

/// Build a JSON-RPC error object — the shape that goes into the `error`
/// member of a failure response.
pub fn make_error(code: i64, message: &str) -> JsonRpcError {
    JsonRpcError {
        code,
        // `&str` is a borrowed string slice; `.to_string()` allocates
        // an owned `String` from it. This borrow-to-own conversion is
        // one of the most common lines you will write in Rust.
        message: message.to_string(),
        data: None,
    }
}

// ---------------------------------------------------------------------------
// Parsing and encoding
// ---------------------------------------------------------------------------

/// Why a line from the wire failed to become a JSON-RPC message.
///
/// RUST NOTE: this is the classic "custom error" pattern — a small enum
/// implementing `Display` (human text) and `std::error::Error` (so it
/// composes with `?`, `Box<dyn Error>`, and the ecosystem). No
/// exceptions anywhere: the failure is a VALUE the caller must handle.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ParseFailure {
    /// The bytes are not well-formed JSON at all (spec: reply PARSE_ERROR).
    Syntax,
    /// Well-formed JSON, but not a JSON-RPC 2.0 message (spec: INVALID_REQUEST).
    InvalidShape,
}

impl std::fmt::Display for ParseFailure {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        // `match` on an enum is exhaustive: forget a variant and the
        // compiler refuses to build. This replaces the "forgot to
        // handle a case" class of bug entirely.
        match self {
            ParseFailure::Syntax => write!(f, "line is not well-formed JSON"),
            ParseFailure::InvalidShape => {
                write!(f, "line is valid JSON but not a JSON-RPC 2.0 message")
            }
        }
    }
}

// `impl ... for ParseFailure {}` — the trait has no required methods
// once Display exists; this line opts the type into the standard error
// ecosystem.
impl std::error::Error for ParseFailure {}

impl ParseFailure {
    /// The JSON-RPC error code a server should reply with for this
    /// failure — how a transport-level mistake becomes a protocol-level
    /// error message.
    pub fn json_rpc_code(self) -> i64 {
        match self {
            ParseFailure::Syntax => PARSE_ERROR,
            ParseFailure::InvalidShape => INVALID_REQUEST,
        }
    }
}

/// Map a serde_json error to our failure kind.
///
/// serde_json classifies errors for us: `Category::Data` means "the JSON
/// parsed fine but did not match the expected shape" (wrong types,
/// missing fields); everything else (Syntax, Eof, Io) means we never
/// had a well-formed value to inspect in the first place.
fn classify(err: serde_json::Error) -> ParseFailure {
    match err.classify() {
        serde_json::error::Category::Data => ParseFailure::InvalidShape,
        _ => ParseFailure::Syntax,
    }
}

/// Parse one line into a JSON-RPC request.
///
/// RUST NOTES:
/// * `line: &str` — a borrowed string slice. The function does not own
///   or copy the input; it only reads it. Borrowing is the default way
///   to pass data you just want to look at.
/// * `Result<JsonRpcRequest, ParseFailure>` — success or failure, as a
///   value. Callers cannot touch the request without going through the
///   `Result` first.
/// * `?` — the propagation operator: on `Err`, return the error from
///   THIS function immediately; on `Ok`, unwrap the value and continue.
///   It is `raise ... from` and `try/except: raise` compressed into one
///   character, but type-checked.
/// * `.map_err(classify)` — convert the error type (serde_json::Error)
///   into ours before `?` returns it, because `?` requires matching
///   error types.
pub fn parse_request(line: &str) -> Result<JsonRpcRequest, ParseFailure> {
    let request: JsonRpcRequest = serde_json::from_str(line).map_err(classify)?;
    // serde checked the SHAPE (fields present, right types); we check
    // the VERSION by hand, because `jsonrpc: String` accepts any text.
    if request.jsonrpc != "2.0" {
        return Err(ParseFailure::InvalidShape);
    }
    Ok(request)
}

/// Parse one line into a JSON-RPC response, with the same shape-vs-
/// syntax distinction as `parse_request`.
///
/// Additionally rejects responses carrying BOTH `result` and `error`
/// (the spec says exactly one). See the struct docs for why we do not
/// reject the neither-present case.
pub fn parse_response(line: &str) -> Result<JsonRpcResponse, ParseFailure> {
    let response: JsonRpcResponse = serde_json::from_str(line).map_err(classify)?;
    if response.jsonrpc != "2.0" {
        return Err(ParseFailure::InvalidShape);
    }
    if response.result.is_some() && response.error.is_some() {
        return Err(ParseFailure::InvalidShape);
    }
    Ok(response)
}

/// Serialize a request to a JSON string.
///
/// Returns `Result` because serde refuses to promise infallibility —
/// but for these structs (no map keys, no custom types) it cannot
/// actually fail. Callers use `?` or `.unwrap()`; see the demo.
pub fn encode_request(request: &JsonRpcRequest) -> Result<String, serde_json::Error> {
    serde_json::to_string(request)
}

/// Serialize a response to a JSON string.
pub fn encode_response(response: &JsonRpcResponse) -> Result<String, serde_json::Error> {
    serde_json::to_string(response)
}

// ---------------------------------------------------------------------------
// Newline framing (the same NDJSON idea as the TypeScript lab)
// ---------------------------------------------------------------------------

/// Serialize any JSON-serializable value into a single framed line:
/// compact JSON plus a trailing `\n`.
///
/// RUST NOTE: `<T: Serialize>` is a GENERIC function — the Rust spelling
/// of `fan_out`'s TypeVars and of `encodeFrame(value: unknown)` in the
/// TS lab. The bound ("trait bound") says: any type that can serialize.
pub fn encode_frame<T: Serialize>(value: &T) -> Result<String, serde_json::Error> {
    let mut json = serde_json::to_string(value)?;
    json.push('\n');
    Ok(json)
}

/// Split a newline-framed buffer into complete lines (the `\n` removed).
///
/// This is the simplified, in-memory cousin of the TS lab's
/// `FrameDecoder`: it shows the framing rule, but it receives the whole
/// buffer at once. A streaming version would buffer the partial tail —
/// that is what `tokio_util::codec::FramedRead` (or the TS lab's
/// stateful class) is for.
///
/// RUST NOTE: the return type `Vec<&str>` is a Vec of BORROWED string
/// slices pointing into `buffer` — no copies, no new allocations for
/// the lines themselves. The borrow checker guarantees the caller
/// cannot use the slices after `buffer` goes away. Empty lines are
/// filtered out.
pub fn split_frames(buffer: &str) -> Vec<&str> {
    buffer.split('\n').filter(|line| !line.is_empty()).collect()
}

// ---------------------------------------------------------------------------
// Async: fan-out with Tokio
// ---------------------------------------------------------------------------

/// Run `make_task(i)` as an independent Tokio task for each `i` in
/// `0..n`, and collect every outcome, in task order.
///
/// This mirrors the TypeScript lab's `fanOut` (and the Python lab's
/// `gather` + `Semaphore` example), minus the concurrency cap: Tokio
/// tasks are cheap (a few hundred bytes each), so spawning one per
/// item is idiomatic — the scheduler multiplexes them across worker
/// threads. If you need a cap, wrap the work in `tokio::sync::Semaphore`
/// — see the README mapping table.
///
/// SIGNATURE, READ ALOUD (the newcomer's guide):
/// * `F: Fn(usize) -> Fut` — a closure you can CALL repeatedly (that is
///   what `Fn` means; `FnMut`/`FnOnce` are progressively stricter), one
///   call per task, receiving the task index.
/// * `Fut: Future<Output = R>` — each call returns a future that
///   eventually produces an `R`. `async move { ... }` blocks are the
///   most common way to make one.
/// * `+ Send + 'static` — Tokio may move the task to ANOTHER thread at
///   any await point, so the future must be safely sendable across
///   threads and must not borrow short-lived local data. This is why
///   the demo builds futures that own their data (`async move`).
/// * `R: Send + 'static` — same rule for the produced value, which
///   travels back across threads.
///
/// WHY `Vec<Result<R, String>>`: awaiting a `JoinHandle` returns
/// `Result<R, JoinError>` — `Err` means the task panicked or was
/// cancelled. We flatten that into our settled-outcome type, so a
/// panicking task is DATA (an `Err` entry), not a crash of the batch —
/// the same robustness rule as the TS lab.
///
/// ORDER: we await handles in spawn order, so results come back in
/// task order even though tasks finish whenever they finish. Awaiting
/// in order does NOT serialize execution — every task is already
/// running concurrently on the runtime.
pub async fn fan_out<F, Fut, R>(n: usize, make_task: F) -> Vec<Result<R, String>>
where
    F: Fn(usize) -> Fut,
    Fut: Future<Output = R> + Send + 'static,
    R: Send + 'static,
{
    // Phase 1: spawn everything. `tokio::spawn` schedules the future on
    // the runtime and immediately returns a `JoinHandle<R>` — a
    // "receipt" you can await later. This is the moment concurrency
    // begins; nothing has run yet.
    let mut handles: Vec<tokio::task::JoinHandle<R>> = Vec::with_capacity(n);
    for i in 0..n {
        let task = make_task(i);
        handles.push(tokio::spawn(task));
    }

    // Phase 2: collect everything, in order.
    let mut results: Vec<Result<R, String>> = Vec::with_capacity(n);
    for handle in handles {
        match handle.await {
            Ok(value) => results.push(Ok(value)),
            Err(join_err) => results.push(Err(format!("task failed to join: {join_err}"))),
        }
    }
    results
}

/// Like `fan_out`, but each task gets `per_task_timeout` to finish.
///
/// This is the moral equivalent of the TS lab's `AbortSignal.timeout`
/// wrapper and of Python's `asyncio.wait_for`: `tokio::time::timeout`
/// races the future against a timer and returns `Err(Elapsed)` if the
/// timer wins. Unlike the TS version there is no cancellation SIGNAL
/// to thread through — `timeout` drops the future when it fires, and
/// dropping a future cancels it at the next await point (Rust's
/// cancellation story: async code stops at `.await`s, and cleanup runs
/// via `Drop`).
///
/// RUST NOTE: `async move` OWNS everything it uses. Each spawned block
/// takes its own copy of the index `i` and the timeout duration, so
/// the block is self-contained and can be sent to another thread.
/// Forgetting `move` here is the single most common newcomer error —
/// the compiler will tell you the closure borrows local data.
pub async fn fan_out_with_timeout<F, Fut, R>(
    n: usize,
    per_task_timeout: Duration,
    make_task: F,
) -> Vec<Result<R, String>>
where
    F: Fn(usize) -> Fut,
    Fut: Future<Output = R> + Send + 'static,
    R: Send + 'static,
{
    let mut handles: Vec<tokio::task::JoinHandle<Result<R, String>>> = Vec::with_capacity(n);
    for i in 0..n {
        let task = make_task(i);
        handles.push(tokio::spawn(async move {
            match tokio::time::timeout(per_task_timeout, task).await {
                Ok(value) => Ok(value),
                Err(_elapsed) => Err(format!("task {i} timed out after {per_task_timeout:?}")),
            }
        }));
    }

    // Two layers of Result here: the OUTER one is the join (did the
    // task run to completion?), the INNER one is the task's own
    // outcome (Ok value, timeout, ...). Pattern matching flattens
    // them into the single settled type we return.
    let mut results: Vec<Result<R, String>> = Vec::with_capacity(n);
    for handle in handles {
        match handle.await {
            Ok(Ok(value)) => results.push(Ok(value)),
            Ok(Err(reason)) => results.push(Err(reason)),
            Err(join_err) => results.push(Err(format!("task failed to join: {join_err}"))),
        }
    }
    results
}
