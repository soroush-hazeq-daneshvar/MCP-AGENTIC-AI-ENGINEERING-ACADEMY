//! Demo runner — NOT a test. Execute with: cargo run
//!
//! Three parts, mirroring the TypeScript lab's demo:
//!   1. fan_out_with_timeout — 6 simulated health checks, one timeout
//!      each, results collected in task order.
//!   2. 8 spawned tasks over an mpsc channel — results printed in
//!      COMPLETION order (the opposite choice from part 1), with one
//!      slow task cut short by tokio::time::timeout.
//!   3. A JSON-RPC 2.0 round trip through newline framing.
//!
//! WHAT TO WATCH FOR: `#[tokio::main]` is a macro that rewrites this
//! function into `fn main() { build a multi-thread runtime; block_on(
//! your async body) }`. Rust has async SYNTAX in the language but no
//! async RUNTIME in the standard library — the runtime is a library
//! (tokio), and the macro is where it gets attached.
//!
//! The `?` operator propagates any failure out of main: `main` returns
//! `Result`, and a `Result` return from main prints the error and
//! exits non-zero. No exceptions, no unwinding through your code.

use std::error::Error;
use std::time::Duration;

use async_rust_lab::{
    encode_frame, fan_out_with_timeout, make_error, parse_request, parse_response, split_frames,
    Id, JsonRpcRequest, JsonRpcResponse, METHOD_NOT_FOUND,
};

/// The services part 1 pretends to check. `const` items are compiled in
/// at every use — they need no ownership at all, which is why the async
/// blocks below can use them without capturing anything.
const SERVICES: [&str; 6] = ["auth", "billing", "search", "edge-cache", "legacy-db", "notifications"];

/// Simulated latencies. Two of them exceed the 120ms per-task timeout,
/// so parts of the fan-out are expected to fail — on purpose.
const LATENCIES_MS: [u64; 6] = [40, 60, 70, 130, 200, 30];

/// Part 2's eight tasks. Index 4 is the slow one that gets timed out.
const CHANNEL_DURATIONS_MS: [u64; 8] = [90, 40, 120, 60, 500, 75, 30, 100];

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    // -----------------------------------------------------------------
    // Part 1: fan-out health checks with a per-task timeout
    // -----------------------------------------------------------------
    println!("=== Part 1: fan-out health checks (per-task timeout: 120ms) ===\n");
    println!("6 services, one Tokio task each; results collected in task order:\n");

    let results = fan_out_with_timeout(SERVICES.len(), Duration::from_millis(120), |i| async move {
        // This async block owns `i` (a copy of the index) and reads the
        // const arrays — nothing else is captured, so the future is
        // `Send + 'static` and tokio may run it on any worker thread.
        let latency_ms = LATENCIES_MS[i];
        tokio::time::sleep(Duration::from_millis(latency_ms)).await;
        format!("{} ok in {latency_ms}ms", SERVICES[i])
    })
    .await;

    for (i, result) in results.iter().enumerate() {
        // Pattern matching on a `&Result`: `Ok(value)` binds a
        // reference to the String inside. No unwrap, no panic path.
        match result {
            Ok(report) => println!("  OK    [{i}] {report}"),
            Err(reason) => println!("  FAIL  [{i}] {reason}"),
        }
    }
    let ok_count = results.iter().filter(|r| r.is_ok()).count();
    println!("\n{ok_count}/{} passed (2 timeouts were expected)", results.len());

    // -----------------------------------------------------------------
    // Part 2: 8 tasks over an mpsc channel, printed on arrival
    // -----------------------------------------------------------------
    println!("\n=== Part 2: 8 tasks over an mpsc channel (printed on arrival) ===\n");

    // mpsc = multi-producer, single-consumer. `tx` is a cheap handle
    // you can clone and send to other threads; `rx` is the single
    // receiver. The `8` is the channel's buffer: sends await when it
    // is full (backpressure — like an asyncio.Queue with maxsize).
    let (tx, mut rx) = tokio::sync::mpsc::channel::<String>(8);

    for i in 0..CHANNEL_DURATIONS_MS.len() {
        // Each task needs its own sender. `tx.clone()` plus `async
        // move` moves the clone into the task — the borrow checker
        // would not let 8 tasks share one non-Copy handle by
        // reference, because the main task's `tx` must stay valid.
        let tx = tx.clone();
        tokio::spawn(async move {
            let work = tokio::time::sleep(Duration::from_millis(CHANNEL_DURATIONS_MS[i]));
            // Race the slow one against a 150ms timeout — same tool
            // fan_out_with_timeout uses internally.
            match tokio::time::timeout(Duration::from_millis(150), work).await {
                Ok(_) => {
                    // `send` returns a Result: it fails if the receiver
                    // is gone. `let _ =` says "I know, and I choose to
                    // ignore it" — the demo's receiver lives to the end.
                    let _ = tx
                        .send(format!("service-{i}: ok after {}ms", CHANNEL_DURATIONS_MS[i]))
                        .await;
                }
                Err(_) => {
                    let _ = tx.send(format!("service-{i}: TIMED OUT (>150ms)")).await;
                }
            }
        });
    }
    // CRITICAL: drop our original sender. The channel only reports
    // "closed" (recv() -> None) when ALL senders are gone; the 8 task
    // clones are dropped as each task finishes. Forgetting this drop
    // hangs the loop below forever — the classic channel deadlock.
    drop(tx);

    // `while let Some(msg) = rx.recv().await` — the idiomatic drain
    // loop: keep receiving until the channel closes.
    while let Some(msg) = rx.recv().await {
        println!("  received: {msg}");
    }
    println!("\n(note the arrival order: fastest first, the slow one last, as a timeout)");

    // -----------------------------------------------------------------
    // Part 3: JSON-RPC 2.0 round trip through newline framing
    // -----------------------------------------------------------------
    println!("\n=== Part 3: JSON-RPC 2.0 round trip ===\n");

    // A request. Struct literals name every field; `to_string()` turns
    // string slices into owned Strings (the struct owns its text).
    let request = JsonRpcRequest {
        jsonrpc: "2.0".to_string(),
        method: "tools/list".to_string(),
        params: Some(serde_json::json!({ "cursor": null })),
        id: Some(Id::Num(1)),
    };
    let frame = encode_frame(&request)?; // `?` propagates a serde failure, if any
    println!("framed request: {}", frame.trim_end());
    let lines = split_frames(&frame);
    let parsed = parse_request(lines[0])?;
    // PartialEq (derived) lets us assert the round trip is lossless.
    assert_eq!(parsed, request, "request round trip must be lossless");
    println!("parsed back: method={} id={:?} — matches the original", parsed.method, parsed.id);

    // A notification: id None -> the key is skipped entirely.
    let notification = JsonRpcRequest {
        jsonrpc: "2.0".to_string(),
        method: "initialized".to_string(),
        params: None,
        id: None,
    };
    println!("notification: {}", encode_frame(&notification)?.trim_end());
    println!("              (no \"id\" key — skip_serializing_if at work)");

    // A failure response, built with make_error, round-tripped.
    let error_response = JsonRpcResponse {
        jsonrpc: "2.0".to_string(),
        result: None,
        error: Some(make_error(METHOD_NOT_FOUND, "no such method")),
        id: Some(Id::Num(7)),
    };
    let resp_frame = encode_frame(&error_response)?;
    let parsed_resp = parse_response(split_frames(&resp_frame)[0])?;
    assert_eq!(parsed_resp, error_response, "response round trip must be lossless");
    println!("error response: {} — round trip ok", resp_frame.trim_end());

    // Garbage on the wire is a VALUE, not a crash: match on the
    // ParseFailure and turn it into the JSON-RPC error code a real
    // server would reply with.
    match parse_request("this is not json") {
        Ok(_) => println!("unexpected: garbage parsed"),
        Err(failure) => println!(
            "bad line -> {failure} (server would reply with code {})",
            failure.json_rpc_code()
        ),
    }

    println!("\ndemo complete.");
    Ok(())
}
