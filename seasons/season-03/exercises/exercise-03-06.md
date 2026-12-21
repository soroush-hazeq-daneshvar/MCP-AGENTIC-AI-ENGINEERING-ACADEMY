# Exercise 03-06 — The TypeScript SDK v2: Packages, Standard Schema, and the Python Comparison

- **Lesson:** [seasons/season-03/lessons/03-06-typescript-sdk-v2.md](../lessons/03-06-typescript-sdk-v2.md)
- **Estimated time:** 5–7 hours
- **Environment:** Node.js 20+ (or Bun/Deno), `@modelcontextprotocol/server` / `@modelcontextprotocol/client` **2.6.0**, `zod` v4, `tsx`, `npm`. Python 3.12 + `mcp` 2.4.0 for the cross-language exercises. No paid APIs.
- **Setup:** `mkdir fleet-ts && cd fleet-ts && npm init -y && npm pkg set type=module && npm install @modelcontextprotocol/server @modelcontextprotocol/client zod tsx`. Record package versions in `NOTES.md` (`npm ls @modelcontextprotocol/server zod`).

---

## Exercise 1 (basic) — Port the fleet server to TypeScript

**Statement.** Port the `deploy-check` tool and `fleet://environments` resource from your Python server (lesson 03-06 §9.3) to a TypeScript stdio server, then prove the wire surfaces match.

**Requirements.**

1. `src/index.ts` with `createServer(): McpServer`, `registerTool` (Zod `z.enum(['staging','prod','dr'])`, `dryRun: z.boolean().default(true)`, an `outputSchema` with `env`/`ok`/`failedChecks`), `registerResource`, and `void serveStdio(createServer)` — the module split exactly as in the lesson's §9.1.
2. Run under the Inspector: `npx @modelcontextprotocol/inspector npx tsx src/index.ts`; call the tool with a valid and an invalid `env`.
3. `WIRE-DIFF.md`: the `tools/list` entry your Python server produces vs this one (capture the Python side with `Client(mcp).list_tools()` from a tiny script, the TS side from the Inspector or a TS client). Diff `inputSchema`, `outputSchema`, defaults, enums.

**Starter code.**

```typescript
import { McpServer } from '@modelcontextprotocol/server';
import { serveStdio } from '@modelcontextprotocol/server/stdio';
import * as z from 'zod/v4';

function createServer(): McpServer {
    const server = new McpServer({ name: 'fleet', version: '1.0.0' });

    server.registerTool(
        'deploy-check',
        {
            description: 'Preflight a deployment to an environment',
            inputSchema: z.object({
                env: z.enum(['staging', 'prod', 'dr']).describe('Target environment'),
                dryRun: z.boolean().default(true),
            }),
        },
        async ({ env, dryRun }) => ({
            content: [{ type: 'text', text: `preflight ${env} dryRun=${dryRun}` }],
        })
    );

    return server;
}

void serveStdio(createServer);
console.error('fleet MCP server running on stdio');
```

**Acceptance criteria.**

- Valid call returns a result; invalid `env: 'production'` returns an **`isError: true` result** carrying Zod's own message (the handler never ran — assert with a sentinel log).
- `WIRE-DIFF.md` shows the two schemas are equivalent (enum values, optional boolean default, required list) and names any cosmetic differences with the doc rule behind them.
- The server logs to stderr only; a test or manual check confirms stdout stays pure protocol while serving.

**Hints.**

- Lesson §9.1 and `ts/docs_get-started_first-server.md`; the enum rejection behavior is the tutorial's own drill.
- For the Python capture, `json.dumps((await client.list_tools()).tools[0].input_schema, indent=2)`.

---

## Exercise 2 (basic) — The client round trip, era-aware

**Statement.** Build the client from lesson §9.2 against your Exercise 1 server over stdio (spawn it), then answer the era questions from observation.

**Requirements.**

1. `src/client.ts`: `new Client({name, version})`, `StdioClientTransport({ command: 'npx', args: ['tsx', 'src/index.ts'] })` — from `@modelcontextprotocol/client/stdio` — `connect()`, `listTools()`, `callTool()`, `close()` in a `finally`.
2. Print `getServerVersion()`, `getServerCapabilities()`, `getInstructions()`.
3. `ERA.md`: with the *default* client options, what did `connect()` run (which handshake)? What does `getDiscoverResult()` return, and why? Then re-run with `versionNegotiation: { mode: 'auto' }` and record what changes (including `getProtocolEra()`).

**Acceptance criteria.**

- The client lists and calls the tool; `close()` in `finally` is demonstrated (kill the script mid-run and show no orphaned `tsx` process).
- `ERA.md` states: default = the 2025 `initialize` handshake (byte-for-byte v1 behavior), `getDiscoverResult()` is `undefined` (legacy era), and with `'auto'` against `serveStdio` the era is selected by the opening exchange.
- The stdio transport's shutdown order is quoted: "close stdin, then `SIGTERM`, then `SIGKILL`" (connect doc).

**Hints.**

- Lesson §4.5 and `ts/docs_clients_connect.md` (the accessors table and the `getDiscoverResult()` note).
- Never start the server yourself — `connect()` spawns it; a `spawn npx ENOENT` means `npx` isn't on `PATH` (first-client doc).

---

## Exercise 3 (intermediate) — Structured outputs and validation parity

**Statement.** Add the `outputSchema` to `deploy-check` (Exercise 1 starter omitted it), drive both channels, and verify the outbound guard.

**Requirements.**

1. `outputSchema: z.object({ env: z.string(), ok: z.boolean(), failedChecks: z.array(z.string()) })`; the handler returns both `content` (JSON text) and `structuredContent` (the typed object).
2. A client script that narrows `structuredContent` from `unknown` (the docs' own pattern) and prints `ok`.
3. A failure drill: make the handler (temporarily) return a `structuredContent` that violates the schema (e.g. `ok: "yes"`); observe and record what happens — then compare with the Python behavior from Exercise 03-05/3 (missing-field validation failure).

**Acceptance criteria.**

- Happy path: the client narrows and reads `ok` with type-safe code.
- The violation drill documents the guard: the SDK "validates `structuredContent` against the [output schema] before the result leaves your server" (schema-libraries doc) — record the exact client-visible outcome and the server-side log.
- A one-paragraph comparison in `PARITY.md`: same outbound-validation concept, Python reaches it from the return annotation, TypeScript from the declared `outputSchema` + explicit `structuredContent` return.

**Hints.**

- Lesson §4.2 and §9.2; the schema-libraries doc's `measure` example is the exact pattern (input + output schemas, both channels).
- The unknown-narrowing pattern is in `ts/docs_clients_calling.md` §"Read structured output".

---

## Exercise 4 (intermediate — debugging) — The corrupted stream and the silent era

**Statement.** Two broken deployments, both realistic. Diagnose from symptoms.

**Broken server A:**

```typescript
// broken-a/src/index.ts
import { McpServer } from '@modelcontextprotocol/server';
import { StdioServerTransport } from '@modelcontextprotocol/server/stdio';
import * as z from 'zod/v4';

const server = new McpServer({ name: 'broken-a', version: '1.0.0' });

server.registerTool(
    'status',
    { description: 'Fleet status', inputSchema: z.object({}) },
    async () => {
        console.log('status handler reached');        // S1
        return { content: [{ type: 'text', text: '12/12 healthy' }] };
    }
);

// S2: v1-style serving, kept on the v2 SDK
const transport = new StdioServerTransport();
await server.connect(transport);
```

**Broken client B:**

```typescript
// broken-b/src/client.ts
import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client';

const client = new Client(
    { name: 'broken-b', version: '1.0.0' },
    { versionNegotiation: { mode: { pin: '2026-07-28' } } }   // S3
);

await client.connect(new StreamableHTTPClientTransport(new URL('http://localhost:3000/mcp')));
console.log(client.getDiscoverResult());                       // S4
```

**Symptoms:**

- **S1:** After a few `status` calls, the Inspector's raw traffic pane shows a JSON parse error and the connection dies.
- **S2:** The team expected 2026-07-28 behavior (no handshake) after upgrading to v2; Wireshark shows an `initialize` request on connect.
- **S3/S4:** Against a 2025-only server, `connect()` rejects with `SdkError(EraNegotiationFailed)` — and the team asks why it didn't "fall back."

**Requirements.**

1. For each symptom: mechanism, lesson/doc citation, minimal fix.
2. For S2, write both valid serving forms (the era-aware `serveStdio(factory)` and, separately, a `createMcpHandler` HTTP deployment) and state which you'd ship for (a) a CLI spawned by hosts, (b) a shared HTTP service.
3. For S3/S4: explain what `mode: { pin: ... }` promises ("modern only; no fallback"), what `mode: 'auto'` would have done, and why `getDiscoverResult()` behaves differently under each.

**Acceptance criteria.**

- S1's fix uses `console.error` and cites the stdout-is-the-wire rule.
- S2's diagnosis quotes the migration doc ("a hand-constructed `Client` / `Server` / `McpServer` keeps speaking the 2025-era protocol it was written for"), and both replacement forms run.
- S3/S4's answer distinguishes pin/auto/absent precisely (the three rows of the versionNegotiation table) and notes the probe's own behavior against a 2025-only server.

**Hints.**

- All of S1 is in the first-server tutorial's warning box; S2/S3/S4 are lesson §4.4/§4.5 and the migration doc's "Client side: `versionNegotiation`" section.

---

## Exercise 5 (advanced — design) — One service, two SDKs, one contract

**Statement.** The platform team runs the deploy toolchain in TypeScript; the data team runs incident tooling in Python. Design the shared MCP surface both teams expose, and implement the *same* integration client contract twice.

**Requirements.**

1. `DESIGN.md`: the shared tool contract (names, schemas, error semantics, era policy) both implementations must satisfy; which SDK each service uses and why (cite the lesson's §4.7 decision rows — ecosystem, adapters, runtimes); and how you'd verify interop (a polyglot test that runs both servers and asserts identical wire surfaces).
2. Implement `deploy-check` in TypeScript (Exercise 1, hardened) and `incident-summary` in Python (from Exercise 03-02/1 or a fresh minimal tool) — same contract discipline: explicit schemas, `isError` for model-fixable failures, structured outputs.
3. The interop client: one Python client (SDK `Client`, mode auto) calling **both** servers — the TS one over Streamable HTTP (serve it with `createMcpHandler` + `toNodeHandler` or an adapter), the Python one in-process — asserting each tool's schema and result shape.

**Acceptance criteria.**

- `DESIGN.md` makes the language assignment a defended decision, not a default.
- Both tools publish equivalent schemas (enum, defaults, required lists) and both failure paths land in the right channel.
- The polyglot client demonstrates a *modern-era connection to the TS server* (probe → `2026-07-28`, `getProtocolEra`-equivalent: `client.protocol_version`) and an in-process connection to the Python server, in one test run.

**Hints.**

- Lesson §9.3 is the bilingual reference implementation; §9.4 serves the TS side over HTTP.
- The Python client's `client.protocol_version` is the `getProtocolEra()` analogue — assert `2026-07-28` against the `createMcpHandler` deployment.

---

## Exercise 6 (advanced) — Caching the discovery verdict

**Statement.** Implement the gateway pattern from the migration doc: a client that makes many short-lived connections and skips the probe using a persisted `DiscoverResult`.

**Requirements.**

1. A TS server over HTTP (`createMcpHandler`).
2. A client that: connects with `mode: 'auto'`, extracts `getDiscoverResult()`, persists it with `JSON.stringify` to `discover.json`; then reconnects N=50 times two ways — (a) plain `'auto'` (probe every time), (b) `client.connect(transport, { prior: { kind: 'modern', discover } })` with the parsed cache — measuring total wall-clock time for the connect phase.
3. `BENCH.md`: the numbers, the explanation ("skip the probe entirely" — migration doc), the freshness caveat ("a stale one succeeds silently against an upgraded server"), and the invalidation strategy you'd ship (TTL? version-pin the discovery to the server version?).
4. A negative test: feed a *fabricated* prior for a server that doesn't match (different capabilities) and document what the client does and does not verify.

**Acceptance criteria.**

- The measurement shows a real difference (even on localhost; 50 probes vs 50 cache hits), with methodology noted.
- `BENCH.md` quotes the freshness warning and proposes a concrete invalidation rule.
- The negative test correctly concludes what a prior is and isn't: a promise *you* made, not one the client checks.

**Hints.**

- The `prior` connect option and the freshness caveat are in the migration doc's probe-policy section and the connect doc's `getDiscoverResult()` note (lesson §4.5 and §13).
- For timing, `performance.now()` around the connect loop; run each mode in a fresh process to avoid warm-connection effects.

---

## Season-closing checklist

Before moving on, confirm you can: (1) write the mapping-table row for any SDK call you make, in **either** language; (2) predict the wire transcript of a tool call without running it; (3) choose the Python or TypeScript SDK for a given deployment and defend the choice in one paragraph; (4) explain what the TS SDK does *not* put on the wire by default — and why that differs from the Python SDK. If any of those is shaky, the remedy is the same one this whole season used: go back to the wire.
