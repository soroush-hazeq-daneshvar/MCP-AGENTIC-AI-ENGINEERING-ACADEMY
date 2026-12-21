/**
 * index.ts — wire the k8s-status server to stdio and run it.
 *
 * Chapter 03-06 (TypeScript SDK v2). Two imports carry the whole server:
 *
 *   McpServer            from '@modelcontextprotocol/server'        (root entry)
 *   StdioServerTransport from '@modelcontextprotocol/server/stdio' (subpath)
 *
 * The split is deliberate (ts/docs_get-started_packages.md): package root
 * entries are runtime-neutral; anything that touches Node built-ins — the
 * stdio transport reads stdin and writes stdout — lives behind the `./stdio`
 * subpath.
 *
 * Season 02 bridge: `server.connect(transport)` is the SDK version of the
 * read-loop you wrote in raw-mcp/transport.py — newline-delimited JSON-RPC
 * frames on stdin/stdout, one request in, one response out.
 *
 * Era note (ts/docs_migration_support-2026-07-28.md §"Server over stdio"):
 * a hand-constructed `McpServer` connected directly to a
 * `StdioServerTransport` serves the 2025-era protocol — this lab pins that
 * simple, fully documented wiring. The era-negotiating entry is
 * `serveStdio(factory)` from the same subpath, which serves both the 2025
 * handshake and 2026-07-28 discovery from one factory; see the lab README.
 */

import { McpServer } from '@modelcontextprotocol/server';
import { StdioServerTransport } from '@modelcontextprotocol/server/stdio';

import { register_cluster_tools } from './tools.js';

const server = new McpServer({ name: 'k8s-status', version: '0.1.0' });

register_cluster_tools(server);

async function main(): Promise<void> {
    // The transport owns stdin/stdout: it frames JSON-RPC both directions.
    const transport = new StdioServerTransport();
    await server.connect(transport);

    // stdout is the protocol channel (Season 02, lesson 02-11; the 01-01
    // rule): one console.log would corrupt the JSON-RPC stream. Log to
    // stderr only — console.error is safe anywhere in the process
    // (ts/docs_troubleshooting.md, "stdout is the wire").
    console.error('k8s-status MCP server running on stdio');
}

main().catch((error: unknown) => {
    console.error('k8s-status: fatal:', error);
    process.exitCode = 1;
});
