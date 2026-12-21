//! `logsearch-mcp` — Season 03, chapter 03-07: a read-only log-search MCP
//! server built on the Rust SDK `rmcp` 3.16.
//!
//! Every macro in this file is a compile-time generator over the wire messages
//! you wrote by hand in Season 02:
//!
//!   * `#[tool_router(server_handler)]` generates the `ServerHandler`
//!     implementation that answers `tools/list` and `tools/call`.
//!   * `#[tool(description = "...")]` on a method adds one entry to
//!     `tools/list`: name from the method, description from the attribute,
//!     `inputSchema` derived from the args struct via `schemars`.
//!   * The method body becomes the `tools/call` dispatch arm, with its arguments
//!     deserialized from the request's `arguments` object into a
//!     `Parameters<Args>` wrapper.
//!
//! The result of all that macro expansion is the same JSON-RPC protocol you
//! implemented in `seasons/season-02/season-project/raw-mcp/src/raw_mcp/server.py`.
//! This lab makes the mapping explicit in the comments.

use std::path::{Component, Path, PathBuf};

use rmcp::{
    handler::server::wrapper::Parameters,
    schemars,
    tool,
    tool_router,
    ErrorData as McpError,
    model::{CallToolResult, ContentBlock},
};
use serde::Deserialize;

/// Default cap on how many matching lines a search returns. Keeping the default
/// small keeps tool outputs bounded and deterministic.
const DEFAULT_MAX_HITS: u64 = 20;

// ---------------------------------------------------------------------------
// Tool argument schemas. Deriving `JsonSchema` lets the SDK generate the
// `inputSchema` field the model sees in `tools/list`. Deriving `Deserialize`
// lets the SDK deserialize the `arguments` object into the struct during
// `tools/call`. Doc comments on fields are ignored; `#[schemars(description=...)]`
// is the explicit schema-description form (rust/README.md, JSON Schema 2020-12).
// ---------------------------------------------------------------------------

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct SearchArgs {
    #[schemars(description = "Regular expression to search for (Rust regex crate syntax)")]
    pub pattern: String,
    #[schemars(description = "File to search, relative to the data directory (e.g. \"sample.log\")")]
    pub path: String,
    #[serde(default)]
    #[schemars(description = "Maximum number of matching lines to return (default 20)")]
    pub max_hits: Option<u64>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct CountArgs {
    #[schemars(description = "File to count levels in, relative to the data directory (e.g. \"sample.log\")")]
    pub path: String,
}

/// Log-level classification for `count_levels`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Level {
    Error,
    Warn,
    Info,
    Debug,
    Other,
}

/// Classify one log line by its level token (the second whitespace-separated
/// field). Exported for a synchronous unit test.
///
/// Example line: `2026-12-21T09:00:05Z ERROR failed to connect ...`
pub fn classify_level(line: &str) -> Level {
    match line.split_whitespace().nth(1).unwrap_or_default().to_ascii_uppercase().as_str() {
        "ERROR" | "ERR" => Level::Error,
        "WARN" | "WARNING" => Level::Warn,
        "INFO" => Level::Info,
        "DEBUG" | "TRACE" => Level::Debug,
        _ => Level::Other,
    }
}

// ---------------------------------------------------------------------------
// Server state. `data_dir` is the sandbox every file access must stay inside.
// ---------------------------------------------------------------------------

#[derive(Clone)]
pub struct LogSearch {
    data_dir: PathBuf,
}

impl LogSearch {
    pub fn new(data_dir: impl Into<PathBuf>) -> Self {
        Self { data_dir: data_dir.into() }
    }

    /// Resolve a user-supplied path against the data directory, refusing any
    /// path that could escape it. This is the Season 01/02 path-containment
    /// discipline: a tool that reads files must be able to name the set of
    /// files it is allowed to read.
    ///
    /// Failures are protocol-level (`Err(McpError::invalid_params(...))`): the
    /// server refuses to process the request at all. File-not-found, by
    /// contrast, is a tool-level failure because the tool attempted the work.
    fn resolve_contained(&self, requested: &str) -> Result<PathBuf, McpError> {
        let relative = Path::new(requested);

        // Absolute paths are never allowed.
        if relative.is_absolute() {
            return Err(McpError::invalid_params(
                format!("path must be relative to the data directory, got absolute path: {requested}"),
                None,
            ));
        }

        // Reject any path containing ".." — the simplest, fastest traversal guard.
        if relative.components().any(|component| matches!(component, Component::ParentDir)) {
            return Err(McpError::invalid_params(
                format!("path must stay inside the data directory (no \"..\"): {requested}"),
                None,
            ));
        }

        let candidate = self.data_dir.join(relative);

        // Defense in depth: if the path exists, resolve symlinks via canonicalize
        // and re-verify the real path is still under the data directory. The
        // data_dir itself is canonicalized here (production code may cache this).
        if let Ok(canonical) = candidate.canonicalize() {
            if let Ok(root) = self.data_dir.canonicalize() {
                if !canonical.starts_with(&root) {
                    return Err(McpError::invalid_params(
                        format!("resolved path escapes the data directory: {requested}"),
                        None,
                    ));
                }
            }
        }

        Ok(candidate)
    }
}

// ---------------------------------------------------------------------------
// Tool impl.
//
// `#[tool_router(server_handler)]` on this impl does two things simultaneously
// (rust/README.md §Tools):
//   1. It generates a tool router that walks the methods marked `#[tool(...)]`
//      and assembles `tools/list` entries from their metadata + schemas.
//   2. It implements `ServerHandler` for `LogSearch` so `.serve(...)` can start.
//
// The `server_handler` flag is the tools-only shortcut; when you need custom
// server metadata (name/version/instructions) or mixed capabilities, split into
// `#[tool_router]` + `#[tool_handler(name = ..., version = ..., instructions = ... )]`.
// ---------------------------------------------------------------------------

#[tool_router(server_handler)]
impl LogSearch {
    /// Search one log file for a regular expression. Read-only.
    #[tool(
        description = "Search a log file under the data directory with a regular expression. Read-only. Pattern uses Rust regex syntax. Returns matching lines with line numbers, capped at max_hits (default 20)."
    )]
    pub async fn search_logs(
        &self,
        Parameters(args): Parameters<SearchArgs>,
    ) -> Result<CallToolResult, McpError> {
        // Protocol-level failure: the server cannot route or process a request
        // with an empty pattern. The caller renders protocol errors opaquely,
        // so this message is for logs, not the user — exactly the distinction in
        // rust/README.md §Tools: "Err(McpError) ... clients render these opaquely".
        if args.pattern.is_empty() {
            return Err(McpError::invalid_params(
                "pattern must be a non-empty regular expression",
                None,
            ));
        }

        let path = self.resolve_contained(&args.path)?;

        // Tool-level failure: the request is well-formed but the regex is not.
        // rmcp README §Tools: "CallToolResult::error is the tool-level failure
        // the caller sees". The client renders this content for the user.
        let regex = match regex::Regex::new(&args.pattern) {
            Ok(regex) => regex,
            Err(error) => {
                return Ok(CallToolResult::error(vec![ContentBlock::text(format!(
                    "invalid regular expression /{}/: {error}",
                    args.pattern
                ))]));
            }
        };

        // Tool-level failure: file cannot be read. This is also a tool-level
        // failure because the tool attempted the work; the model should see why.
        // (std::fs inside an async fn is the README's own pattern — its
        // read_resource example does exactly this; for a one-client stdio lab
        // the blocking read is irrelevant, and tokio::fs is the drop-in upgrade.)
        let contents = match std::fs::read_to_string(&path) {
            Ok(text) => text,
            Err(error) => {
                return Ok(CallToolResult::error(vec![ContentBlock::text(format!(
                    "cannot read {}: {error}",
                    args.path
                ))]));
            }
        };

        let max_hits = args.max_hits.unwrap_or(DEFAULT_MAX_HITS);
        let mut hits = Vec::new();
        let mut total: u64 = 0;
        for (index, line) in contents.lines().enumerate() {
            if regex.is_match(line) {
                total += 1;
                if (hits.len() as u64) < max_hits {
                    hits.push(format!("{:>4}: {line}", index + 1));
                }
            }
        }

        if total == 0 {
            // Matching the rmcp README's "no rows matched" example, which uses
            // `CallToolResult::error` for a query that ran but found nothing. The
            // caller sees the content and can adjust the query.
            return Ok(CallToolResult::error(vec![ContentBlock::text(format!(
                "no lines in {} match /{}/",
                args.path, args.pattern
            ))]));
        }

        let mut text = format!(
            "{}: {} line(s) match /{}/:\n{}",
            args.path,
            total,
            args.pattern,
            hits.join("\n")
        );
        if (hits.len() as u64) < total {
            text.push_str(&format!(
                "\n(showing {} of {} matches; increase max_hits to see more)",
                hits.len(),
                total
            ));
        }

        Ok(CallToolResult::success(vec![ContentBlock::text(text)]))
    }

    /// Count log lines by level (ERROR/WARN/INFO/DEBUG/other). Read-only.
    #[tool(
        description = "Count lines by log level (ERROR, WARN, INFO, DEBUG, other) in one file under the data directory. Read-only."
    )]
    pub async fn count_levels(
        &self,
        Parameters(args): Parameters<CountArgs>,
    ) -> Result<CallToolResult, McpError> {
        let path = self.resolve_contained(&args.path)?;

        let contents = match std::fs::read_to_string(&path) {
            Ok(text) => text,
            Err(error) => {
                return Ok(CallToolResult::error(vec![ContentBlock::text(format!(
                    "cannot read {}: {error}",
                    args.path
                ))]));
            }
        };

        let mut counts = [0u64; 5];
        let mut total: u64 = 0;
        for line in contents.lines() {
            total += 1;
            match classify_level(line) {
                Level::Error => counts[0] += 1,
                Level::Warn => counts[1] += 1,
                Level::Info => counts[2] += 1,
                Level::Debug => counts[3] += 1,
                Level::Other => counts[4] += 1,
            }
        }

        Ok(CallToolResult::success(vec![ContentBlock::text(format!(
            "{} ({} lines): error: {}, warn: {}, info: {}, debug: {}, other: {}",
            args.path, total, counts[0], counts[1], counts[2], counts[3], counts[4]
        ))]))
    }

    /// List the files that can be searched under the data directory.
    /// No arguments.
    #[tool(
        description = "List the files that can be searched under the data directory. Read-only. Takes no arguments."
    )]
    pub async fn list_files(&self) -> Result<CallToolResult, McpError> {
        let dir = match std::fs::read_dir(&self.data_dir) {
            Ok(iter) => iter,
            Err(error) => {
                return Ok(CallToolResult::error(vec![ContentBlock::text(format!(
                    "cannot list data directory {}: {error}",
                    self.data_dir.display()
                ))]));
            }
        };

        let mut entries: Vec<String> = Vec::new();
        for entry in dir.flatten() {
            let path = entry.path();
            if path.is_file() {
                let size = entry.metadata().map(|m| m.len()).unwrap_or(0);
                entries.push(format!(
                    "{} ({} bytes)",
                    entry.file_name().to_string_lossy(),
                    size
                ));
            }
        }
        entries.sort();

        if entries.is_empty() {
            return Ok(CallToolResult::error(vec![ContentBlock::text(format!(
                "data directory {} is empty",
                self.data_dir.display()
            ))]));
        }

        let text = format!(
            "searchable files under {}:\n{}",
            self.data_dir.display(),
            entries.join("\n")
        );
        Ok(CallToolResult::success(vec![ContentBlock::text(text)]))
    }
}
