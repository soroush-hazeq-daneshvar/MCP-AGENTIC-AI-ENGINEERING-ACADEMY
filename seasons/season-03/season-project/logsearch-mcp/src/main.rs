//! `logsearch-mcp` binary entry point: serve the `LogSearch` handler over
//! stdio. Chapter 03-07 (Rust SDK, rmcp 3.16).
//!
//! Season 02 bridge: this is the counterpart of
//! `raw-mcp/src/raw_mcp/__main__.py` — the thin launcher that connects the
//! server implementation to a transport. `serve(stdio())` is the SDK version
//! of your hand-written stdin read-loop and stdout writer.

use std::path::PathBuf;

use rmcp::transport::stdio;
// `ServiceExt` provides `.serve(transport)` for anything implementing
// `ServerHandler` — which `#[tool_router(server_handler)]` generated for
// `LogSearch` in lib.rs (rust/README.md §Build a Server).
use rmcp::ServiceExt;

use logsearch_mcp::LogSearch;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // The data directory is the sandbox every tool read stays inside. It can
    // be overridden for local experiments; the default makes `cargo run`
    // (run from the crate root) work against the committed fixture.
    let data_dir = std::env::var_os("LOGSEARCH_DATA_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("tests/data"));

    // stdout is the JSON-RPC wire (Season 02, lesson 02-11); stderr is the
    // only log channel — one `println!` would corrupt the protocol stream.
    eprintln!(
        "logsearch-mcp: serving on stdio; data dir: {}",
        data_dir.display()
    );

    // rmcp README §Build a Server: `serve()` waits for peer input that
    // establishes the protocol lifecycle (an `initialize` from a legacy
    // client, or discovery from a modern one), then returns a handle to the
    // running service. Running the binary alone in a terminal leaves this
    // await pending — that is correct behavior, not a hang.
    let service = LogSearch::new(data_dir).serve(stdio()).await?;

    // Block until the service shuts down (README §Waiting for service shutdown).
    service.waiting().await?;
    Ok(())
}
