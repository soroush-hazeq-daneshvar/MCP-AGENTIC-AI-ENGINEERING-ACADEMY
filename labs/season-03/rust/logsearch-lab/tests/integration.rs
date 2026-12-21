//! Integration tests for the logsearch-mcp lab (chapter 03-07).
//!
//! These tests call the `#[tool]` methods *directly* — no transport, no
//! running server, no ports. That is the same in-process shortcut the Season
//! 02 tests used on the raw dispatcher: the macro-generated `tools/call`
//! dispatch would call exactly these methods after deserializing
//! `arguments` into `Parameters<Args>`; here we construct the `Parameters`
//! ourselves and skip the JSON-RPC framing entirely.
//!
//! Deterministic by construction: the only input is `tests/data/sample.log`,
//! a committed fixture (12 lines; error: 3, warn: 1, info: 6, debug: 1,
//! other: 1).

use std::path::PathBuf;

use rmcp::handler::server::wrapper::Parameters;
use rmcp::model::CallToolResult;

use logsearch_mcp::{CountArgs, Level, LogSearch, SearchArgs, classify_level};

/// A fresh server rooted at the committed fixture directory. Cargo runs
/// integration tests with the package root as the working directory, so the
/// relative path is stable.
fn server() -> LogSearch {
    LogSearch::new(PathBuf::from("tests/data"))
}

/// Flatten a result's content to text — the part the model consumes. This is
/// the documented way to read a text block out of a `ContentBlock`
/// (rust/README.md §Sampling walks `content` with `as_text()` the same way).
fn text_of(result: &CallToolResult) -> String {
    result
        .content
        .first()
        .and_then(|block| block.as_text())
        .map(|text| text.text.clone())
        .unwrap_or_default()
}

/// Serialize a result and check its wire shape: a tool error is the
/// `isError: true` `CallToolResult` you built by hand in Season 02. The serde
/// model types serialize to the spec's camelCase wire format.
fn is_error_on_wire(result: &CallToolResult) -> bool {
    serde_json::to_value(result)
        .ok()
        .and_then(|wire| wire.get("isError").cloned())
        == Some(serde_json::json!(true))
}

async fn search(pattern: &str, path: &str, max_hits: Option<u64>) -> Result<CallToolResult, rmcp::ErrorData> {
    server()
        .search_logs(Parameters(SearchArgs {
            pattern: pattern.to_string(),
            path: path.to_string(),
            max_hits,
        }))
        .await
}

// ---------------------------------------------------------------------------
// search_logs — success paths
// ---------------------------------------------------------------------------

#[tokio::test]
async fn search_logs_finds_matches_in_the_fixture() {
    let result = search("connection refused", "sample.log", None)
        .await
        .expect("a valid search must succeed");
    let text = text_of(&result);
    assert!(text.contains("sample.log: 3 line(s) match /connection refused/"), "{text}");
    // Lines 5, 7, 9 of the fixture carry the phrase.
    assert!(text.contains("09:00:05Z ERROR"), "{text}");
    assert!(text.contains("09:00:07Z ERROR"), "{text}");
    assert!(text.contains("09:00:09Z ERROR"), "{text}");
    assert!(!is_error_on_wire(&result), "a successful search must not be an error result");
}

#[tokio::test]
async fn search_logs_caps_hits_at_max_hits() {
    let result = search("connection refused", "sample.log", Some(2))
        .await
        .expect("a valid search must succeed");
    let text = text_of(&result);
    assert!(text.contains("showing 2 of 3 matches"), "{text}");
}

#[tokio::test]
async fn search_logs_supports_real_regex_syntax() {
    // Anchored character class: lines 1-3 share the 09:00:0[1-3] prefix.
    let result = search("^2026-12-21T09:00:0[1-3]", "sample.log", None)
        .await
        .expect("a valid search must succeed");
    let text = text_of(&result);
    assert!(text.contains("3 line(s)"), "{text}");
    assert!(text.contains("api-server starting"), "{text}");
}

// ---------------------------------------------------------------------------
// search_logs — tool-level failures (Ok with an error result)
// ---------------------------------------------------------------------------

#[tokio::test]
async fn search_logs_with_a_bad_regex_is_a_tool_error_the_caller_sees() {
    // "[" does not compile. rmcp README §Tools: CallToolResult::error is the
    // tool-level failure the caller sees rendered in content.
    let result = search("[", "sample.log", None)
        .await
        .expect("a bad regex is a tool-level failure, not a protocol error");
    assert!(is_error_on_wire(&result), "the result must carry isError: true");
    let text = text_of(&result);
    assert!(text.contains("invalid regular expression"), "{text}");
}

#[tokio::test]
async fn search_logs_missing_file_is_a_tool_error() {
    let result = search("anything", "missing.log", None)
        .await
        .expect("a missing file is a tool-level failure, not a protocol error");
    assert!(is_error_on_wire(&result), "the result must carry isError: true");
    let text = text_of(&result);
    assert!(text.contains("cannot read missing.log"), "{text}");
}

#[tokio::test]
async fn search_logs_zero_matches_is_the_readme_tool_error_shape() {
    // The rmcp README's error-handling example treats "no rows matched" as a
    // tool error; this lab mirrors that documented choice deliberately.
    let result = search("definitely-not-present-anywhere", "sample.log", None)
        .await
        .expect("zero matches is a tool-level failure, not a protocol error");
    assert!(is_error_on_wire(&result), "the result must carry isError: true");
    let text = text_of(&result);
    assert!(text.contains("no lines in sample.log match"), "{text}");
}

// ---------------------------------------------------------------------------
// search_logs — protocol-level failures (Err(McpError), opaque to the caller)
// ---------------------------------------------------------------------------

#[tokio::test]
async fn search_logs_empty_pattern_is_a_protocol_error() {
    // An empty pattern is input the server refuses to process at all —
    // Err(McpError::invalid_params(..)), the JSON-RPC error path. Nothing
    // about it is a CallToolResult; the caller sees an opaque protocol error.
    let result = search("", "sample.log", None).await;
    assert!(result.is_err(), "an empty pattern must be Err(McpError), not a tool result");
}

#[tokio::test]
async fn search_logs_refuses_paths_that_escape_the_data_dir() {
    // Path containment (Season 01 discipline): traversal, absolute paths, and
    // symlink-style escapes are protocol-level refusals — the server will not
    // even attempt the read.
    for path in ["../Cargo.toml", "/etc/passwd", "logs/../../secrets.txt"] {
        let result = search("anything", path, None).await;
        assert!(result.is_err(), "path {path} must be rejected as a protocol error");
    }
}

// ---------------------------------------------------------------------------
// count_levels
// ---------------------------------------------------------------------------

#[tokio::test]
async fn count_levels_matches_the_fixture_counts() {
    let result = server()
        .count_levels(Parameters(CountArgs {
            path: "sample.log".to_string(),
        }))
        .await
        .expect("counting the fixture must succeed");
    assert_eq!(
        text_of(&result),
        "sample.log (12 lines): error: 3, warn: 1, info: 6, debug: 1, other: 1"
    );
    assert!(!is_error_on_wire(&result));
}

#[tokio::test]
async fn count_levels_missing_file_is_a_tool_error() {
    let result = server()
        .count_levels(Parameters(CountArgs {
            path: "missing.log".to_string(),
        }))
        .await
        .expect("a missing file is a tool-level failure");
    assert!(is_error_on_wire(&result));
    assert!(text_of(&result).contains("cannot read missing.log"));
}

#[tokio::test]
async fn count_levels_refuses_paths_that_escape_the_data_dir() {
    let result = server()
        .count_levels(Parameters(CountArgs {
            path: "../src/lib.rs".to_string(),
        }))
        .await;
    assert!(result.is_err(), "traversal must be rejected as a protocol error");
}

// ---------------------------------------------------------------------------
// list_files
// ---------------------------------------------------------------------------

#[tokio::test]
async fn list_files_lists_the_fixture() {
    let result = server()
        .list_files()
        .await
        .expect("listing the data directory must succeed");
    let text = text_of(&result);
    assert!(text.contains("sample.log"), "{text}");
    assert!(!is_error_on_wire(&result));
}

// ---------------------------------------------------------------------------
// classify_level — synchronous unit test (no async needed)
// ---------------------------------------------------------------------------

#[test]
fn classify_level_reads_the_second_token() {
    assert_eq!(
        classify_level("2026-12-21T09:00:05Z ERROR failed to connect to db"),
        Level::Error
    );
    assert_eq!(classify_level("2026-12-21T09:00:04Z WARN slow query took 1.9s"), Level::Warn);
    assert_eq!(classify_level("2026-12-21T09:00:01Z INFO api-server starting"), Level::Info);
    assert_eq!(classify_level("2026-12-21T09:00:02Z DEBUG cache warmed"), Level::Debug);
    // FATAL is not one of the four counted levels — it lands in `other`.
    assert_eq!(classify_level("2026-12-21T09:00:10Z FATAL giving up"), Level::Other);
    assert_eq!(classify_level("garbage line with no level"), Level::Other);
    assert_eq!(classify_level(""), Level::Other);
}
