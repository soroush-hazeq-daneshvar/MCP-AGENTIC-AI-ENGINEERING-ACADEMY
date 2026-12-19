//! Integration tests for `async-rust-lab`.
//!
//! These go in the `tests/` directory — every `.rs` file here is a
//! separate CRATE, compiled and linked against the library. That means
//! you must `use async_rust_lab::...` (or depend on the library in
//! Cargo.toml — which happens automatically for every workspace member).
//!
//! `#[tokio::test]` turns an `async fn` into a test Tokio runs,
//! equivalent to `asyncio.run(test_func())` in Python. Under the hood
//! it wraps `#[test]` + `tokio::runtime::Builder::new().build().unwrap
//! ().block_on(...)` — two lines you would otherwise paste into every
//! test.

use async_rust_lab::*;
use std::time::Duration;

// -------------------------------------------------------------------
// serde round trips — the data shapes survive JSON unaltered
// -------------------------------------------------------------------

#[tokio::test]
async fn serde_request_round_trip() {
    let request = JsonRpcRequest {
        jsonrpc: "2.0".to_string(),
        method: "tools/list".to_string(),
        params: None,
        id: Some(Id::Num(1)),
    };

    let frame = encode_frame(&request).unwrap();
    let lines = split_frames(&frame);
    let parsed = parse_request(lines[0]).unwrap();

    // derived PartialEq compares every field. If the round trip
    // is lossless, the two structs are value-equal.
    assert_eq!(parsed, request);
}

#[tokio::test]
async fn serde_request_with_params_and_str_id() {
    // id as a string, params as arbitrary JSON, round trip.
    let request = JsonRpcRequest {
        jsonrpc: "2.0".to_string(),
        method: "tools/call".to_string(),
        params: Some(serde_json::json!({"name": "add", "args": [1, 2]})),
        id: Some(Id::Str("req-1".to_string())),
    };

    let frame = encode_frame(&request).unwrap();
    let parsed = parse_request(split_frames(&frame)[0]).unwrap();
    assert_eq!(parsed, request);
}

#[tokio::test]
async fn serde_notification_omits_id_key() {
    let notification = JsonRpcRequest {
        jsonrpc: "2.0".to_string(),
        method: "initialized".to_string(),
        params: None,
        id: None,
    };

    let frame = encode_frame(&notification).unwrap();
    // The serialized frame must NOT contain an "id" key at all.
    // A non-skip-serializing serialization would produce
    //   {..., "id": null}
    // which is a valid but different message.
    assert!(!frame.contains("\"id\""));
    assert!(frame.contains("\"initialized\""));
}

#[tokio::test]
async fn serde_response_round_trip() {
    // A success response.
    let response = JsonRpcResponse {
        jsonrpc: "2.0".to_string(),
        result: Some(serde_json::json!({"tools": []})),
        error: None,
        id: Some(Id::Num(1)),
    };

    let frame = encode_frame(&response).unwrap();
    let parsed = parse_response(split_frames(&frame)[0]).unwrap();
    assert_eq!(parsed, response);
}

#[tokio::test]
async fn serde_response_with_error() {
    let response = JsonRpcResponse {
        jsonrpc: "2.0".to_string(),
        result: None,
        error: Some(make_error(INTERNAL_ERROR, "something went wrong")),
        id: Some(Id::Num(42)),
    };

    let frame = encode_frame(&response).unwrap();
    let parsed = parse_response(split_frames(&frame)[0]).unwrap();
    assert_eq!(parsed, response);
}

// -------------------------------------------------------------------
// parse_request / parse_response rejection paths
// -------------------------------------------------------------------

#[tokio::test]
async fn parse_request_rejects_not_json() {
    let result = parse_request("this is not json");
    assert!(result.is_err());
    assert_eq!(result.unwrap_err(), ParseFailure::Syntax);
}

#[tokio::test]
async fn parse_request_rejects_valid_json_but_wrong_shape() {
    // Valid JSON, wrong type (array instead of object).
    let result = parse_request("[1, 2, 3]");
    assert!(result.is_err());
    assert_eq!(result.unwrap_err(), ParseFailure::InvalidShape);
}

#[tokio::test]
async fn parse_request_rejects_missing_required_fields() {
    // Well-formed JSON, but `method` is missing from the struct:
    // serde classifies this as Data (shape mismatch).
    let result = parse_request(r#"{"jsonrpc": "2.0", "id": 1}"#);
    assert!(result.is_err());
    assert_eq!(result.unwrap_err(), ParseFailure::InvalidShape);
}

#[tokio::test]
async fn parse_request_rejects_wrong_jsonrpc_version() {
    // serde parses it fine (shape matches), but our manual check catches it.
    let result = parse_request(r#"{"jsonrpc": "1.0", "method": "ping", "id": 1}"#);
    assert!(result.is_err());
    assert_eq!(result.unwrap_err(), ParseFailure::InvalidShape);
}

#[tokio::test]
async fn parse_response_accepts_result_null() {
    // "result": null is a legal success response. serde maps JSON null
    // to Option::None, so it parses fine — the documented limit is that
    // we then cannot tell it apart from an absent key (see the struct
    // docs in lib.rs).
    let result = parse_response(r#"{"jsonrpc": "2.0", "result": null, "id": 1}"#);
    assert!(result.is_ok());
    assert_eq!(result.unwrap().result, None);
}

#[tokio::test]
async fn parse_response_rejects_both_result_and_error() {
    let result = parse_response(
        r#"{"jsonrpc": "2.0", "result": 1, "error": {"code": -1, "message": "x"}, "id": 1}"#,
    );
    assert!(result.is_err());
    assert_eq!(result.unwrap_err(), ParseFailure::InvalidShape);
}

#[tokio::test]
async fn parse_response_tolerates_absent_result_and_error() {
    // Neither key present: accepted, because Option cannot distinguish
    // "absent" from "null" (see lib.rs). A production crate would model
    // key presence explicitly; this test documents the lab's behavior.
    let result = parse_response(r#"{"jsonrpc": "2.0", "id": 1}"#);
    assert!(result.is_ok());
    let response = result.unwrap();
    assert_eq!(response.result, None);
    assert_eq!(response.error, None);
}

// -------------------------------------------------------------------
// encode_frame / split_frames
// -------------------------------------------------------------------

#[tokio::test]
async fn split_frames_drops_empty_lines() {
    let buf = "first\n\nsecond\n";
    let lines = split_frames(buf);
    assert_eq!(lines.len(), 2);
    assert_eq!(lines[0], "first");
    assert_eq!(lines[1], "second");
}

#[tokio::test]
async fn split_frames_preserves_order() {
    let buf = "alpha\nbeta\ngamma\n";
    let lines = split_frames(buf);
    assert_eq!(lines, vec!["alpha", "beta", "gamma"]);
}

// -------------------------------------------------------------------
// async: fan_out correctness
// -------------------------------------------------------------------

#[tokio::test]
async fn fan_out_collects_all_results() {
    // Spawn 4 tasks; each returns its index * 10. No panics, no timeouts.
    let results = fan_out(4, |i| async move {
        tokio::time::sleep(Duration::from_millis(2)).await;
        i * 10
    })
    .await;

    assert_eq!(results.len(), 4);
    let values: Vec<usize> = results.into_iter().map(|r| r.unwrap()).collect();
    assert_eq!(values, vec![0, 10, 20, 30]);
}

#[tokio::test]
async fn fan_out_reports_panicking_tasks() {
    // PANICS vs RESULT (the distinction to internalize):
    // a panic is a BUG — a broken invariant — while a Result::Err is an
    // EXPECTED failure. A panic inside a spawned task unwinds that one
    // task only; the JoinHandle converts it into an Err the awaiter can
    // inspect. The batch survives — failure is data, not a crash.
    // (stderr will show the panic message; that is expected.)
    let results = fan_out(3, |i| async move {
        if i == 1 {
            panic!("simulated bug in task {i}");
        }
        i * 100
    })
    .await;

    assert_eq!(results.len(), 3);
    assert!(results[0].is_ok(), "task 0 completed normally");
    assert!(results[1].is_err(), "task 1 panicked; that must become data");
    assert!(results[2].is_ok(), "task 2 completed normally");

    // The JoinError's Display includes the panic message, so the reason
    // string we flattened carries it forward.
    let reason = results[1].as_ref().unwrap_err();
    assert!(reason.contains("simulated bug"));
}

#[tokio::test]
async fn fan_out_with_timeout_marks_slow_task_as_err() {
    let results = fan_out_with_timeout(3, Duration::from_millis(10), |i| async move {
        if i == 1 {
            // Task 1 sleeps longer than the 10ms timeout.
            tokio::time::sleep(Duration::from_millis(5000)).await;
        } else {
            tokio::time::sleep(Duration::from_millis(1)).await;
        }
        i * 100
    })
    .await;

    assert_eq!(results.len(), 3);
    assert!(results[0].is_ok(), "task 0 should finish inside timeout");

    // Task 1 expired: the timeout fired, the future was dropped,
    // and the JoinHandle resolved to Ok(Err(reason)).
    assert!(results[1].is_err(), "task 1 should have timed out");
    let reason = results[1].as_ref().unwrap_err();
    assert!(reason.contains("timed out"));
    assert!(reason.contains("1"), "reason must mention the task index");

    assert!(results[2].is_ok(), "task 2 should finish inside timeout");
}

// -------------------------------------------------------------------
// mpsc channel — 4 spawned tasks, collect all, verify order
// -------------------------------------------------------------------

#[tokio::test]
async fn mpsc_channel_all_tasks_deliver() {
    let (tx, mut rx) = tokio::sync::mpsc::channel::<usize>(4);

    for i in 0..4 {
        let tx = tx.clone();
        tokio::spawn(async move {
            // Simulate async work (tiny sleep for cooperative yield).
            tokio::time::sleep(Duration::from_millis(1)).await;
            let _ = tx.send(i).await;
        });
    }
    drop(tx); // close the channel once all senders are released.

    let mut collected = Vec::new();
    while let Some(value) = rx.recv().await {
        collected.push(value);
    }

    // All 4 values arrived. We cannot assert ORDER (they arrive by
    // completion, and the scheduler is non-deterministic), but we can
    // assert completeness after sorting.
    assert_eq!(collected.len(), 4);
    collected.sort();
    assert_eq!(collected, vec![0, 1, 2, 3]);
}

// -------------------------------------------------------------------
// A single task inside tokio::time::timeout — the basic pattern
// -------------------------------------------------------------------

#[tokio::test]
async fn timeout_returns_elapsed_for_slow_task() {
    let work = async {
        tokio::time::sleep(Duration::from_millis(1000)).await;
        42
    };
    let result = tokio::time::timeout(Duration::from_millis(10), work).await;
    assert!(result.is_err(), "timeout must fire before the 1s sleep finishes");
}

// -------------------------------------------------------------------
// Error code constants
// -------------------------------------------------------------------

#[test]
fn error_code_constants_match_spec() {
    assert_eq!(PARSE_ERROR, -32700);
    assert_eq!(INVALID_REQUEST, -32600);
    assert_eq!(METHOD_NOT_FOUND, -32601);
    assert_eq!(INVALID_PARAMS, -32602);
    assert_eq!(INTERNAL_ERROR, -32603);
}

// -------------------------------------------------------------------
// ParseFailure::json_rpc_code mapping
// -------------------------------------------------------------------

#[test]
fn parse_failure_json_rpc_code_mapping() {
    assert_eq!(ParseFailure::Syntax.json_rpc_code(), PARSE_ERROR);
    assert_eq!(ParseFailure::InvalidShape.json_rpc_code(), INVALID_REQUEST);
}

#[test]
fn parse_failure_display() {
    assert_eq!(
        ParseFailure::Syntax.to_string(),
        "line is not well-formed JSON"
    );
    assert_eq!(
        ParseFailure::InvalidShape.to_string(),
        "line is valid JSON but not a JSON-RPC 2.0 message"
    );
}
