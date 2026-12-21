/**
 * tools.ts — the MCP tool surface of the k8s-status lab.
 *
 * Chapter 03-06 (TypeScript SDK v2, @modelcontextprotocol/server 2.6.0).
 * This module registers four tools on an `McpServer`:
 *
 *   list_deployments  — every deployment with replica readiness
 *   get_pod_status    — pods of one deployment (CrashLoopBackOff visible)
 *   recent_events     — newest-first cluster events, filterable
 *   node_pressure     — node pressure conditions, filterable to one node
 *
 * Season 02 bridge — what each SDK abstraction generates on the wire:
 *
 *   registerTool(name, {description, inputSchema, annotations}, handler)
 *     → one entry in the `tools/list` result: {name, description, inputSchema,
 *       annotations} where inputSchema is JSON Schema the SDK *derives* from
 *       the Zod object (ts/docs_get-started_first-server.md), and
 *     → one dispatch arm in `tools/call`: the SDK validates
 *       `params.arguments` against that schema *before* the handler runs, so
 *       a bad argument never reaches your code (it comes back as an
 *       `isError: true` result the model can read and retry).
 *
 *   handler returns {content: [{type: 'text', text}]}
 *     → the CallToolResult.content array; `isError: true` marks a failed
 *       result the model can read — a *tool* failure, not a protocol error
 *       (ts/docs_clients_calling.md: "A failed tool call is still a result:
 *       check isError on it before trusting content. Only protocol-level
 *       failures — unknown tool, timeout — throw.").
 *
 * On annotations: the local v2 markdown corpus does not document an
 * annotations field, but the shipped package's public types do
 * (`annotations?: ToolAnnotations` on the registerTool config — verified
 * against @modelcontextprotocol/server 2.6.0's .d.ts, shape:
 * title / readOnlyHint / destructiveHint / idempotentHint / openWorldHint).
 * That is the documented shape this lab uses — the same hints you put on
 * `tools/list` entries by hand in Season 02 (lab 02-04).
 */

import * as z from 'zod/v4';
import {
    McpServer,
    type CallToolResult,
    type TextContent,
    type ToolAnnotations,
} from '@modelcontextprotocol/server';

import {
    type ClusterEvent,
    type Deployment,
    type NodePressure,
    type Pod,
    get_events,
    get_node_pressure,
    get_pods,
    list_deployments,
} from './cluster.js';

/** The wire names of the tools this module registers (in registration order). */
export const TOOL_NAMES = [
    'list_deployments',
    'get_pod_status',
    'recent_events',
    'node_pressure',
] as const;
export type ToolName = (typeof TOOL_NAMES)[number];

/** The handler return type: the SDK's own `CallToolResult` — the wire result shape. */
export type ToolResult = CallToolResult;

/**
 * Tool annotations for a pure query over fixed fixture data: safe to read,
 * not destructive, repeatable, and closed-world (no external systems).
 * These ride on the `tools/list` entries exactly as the Season 02 raw server
 * wrote them by hand.
 */
const QUERY_ANNOTATIONS: ToolAnnotations = {
    readOnlyHint: true,
    destructiveHint: false,
    idempotentHint: true,
    openWorldHint: false,
};

// ---------------------------------------------------------------------------
// Input schemas — `inputSchema` accepts any Standard Schema library object
// (ts/docs_advanced_schema-libraries.md: "Zod and ArkType as-is"); Zod v4 is
// the one this lab uses. The SDK derives the JSON Schema for `tools/list`
// from each of these AND validates every `tools/call` against them.
// ---------------------------------------------------------------------------

/** No arguments: an empty object schema is the whole contract. */
export const ListDeploymentsInput = z.object({});
export type ListDeploymentsArgs = z.infer<typeof ListDeploymentsInput>;

export const GetPodStatusInput = z.object({
    deployment: z
        .string()
        .describe('Deployment name to inspect, e.g. "checkout" (known: api-gateway, checkout, metrics-agent)'),
});
export type GetPodStatusArgs = z.infer<typeof GetPodStatusInput>;

export const RecentEventsInput = z.object({
    type: z.enum(['Normal', 'Warning']).optional().describe('Filter by event type; omit for all events'),
    limit: z
        .number()
        .int()
        .min(1)
        .max(100)
        .optional()
        .describe('Maximum number of events to return (default 10)'),
});
export type RecentEventsArgs = z.infer<typeof RecentEventsInput>;

export const NodePressureInput = z.object({
    node: z
        .string()
        .optional()
        .describe('Node name to inspect; omit for all nodes (known: node-1, node-2, node-3)'),
});
export type NodePressureArgs = z.infer<typeof NodePressureInput>;

// ---------------------------------------------------------------------------
// Formatting helpers — turn typed cluster data into text blocks.
// ---------------------------------------------------------------------------

/** Build one text content block — the CallToolResult.content entry shape. */
function textBlock(text: string): TextContent {
    return { type: 'text', text };
}

function formatDeployments(deployments: Deployment[]): string {
    const header = 'NAME'.padEnd(17) + 'NAMESPACE'.padEnd(16) + 'REPLICAS  READY  AVAILABLE  AGE';
    const rows = deployments.map(
        (d) =>
            d.name.padEnd(17) +
            d.namespace.padEnd(16) +
            String(d.replicas).padEnd(10) +
            String(d.ready).padEnd(7) +
            String(d.available).padEnd(11) +
            d.age,
    );
    return [header, ...rows].join('\n');
}

function formatPods(deployment: string, pods: Pod[]): string {
    const rows = pods.map((pod) => {
        const status = pod.reason === undefined ? pod.phase : `${pod.phase} (${pod.reason})`;
        const message = pod.message === undefined ? '' : ` — ${pod.message}`;
        return (
            pod.name.padEnd(34) +
            ` ready=${String(pod.ready).padEnd(6)}` +
            ` restarts=${String(pod.restarts).padEnd(3)}` +
            ` ${status}${message}`
        );
    });
    return [`deployment ${deployment}: ${pods.length} pod(s)`, ...rows].join('\n');
}

function formatEvents(events: ClusterEvent[]): string {
    if (events.length === 0) {
        return 'no events matched the filter';
    }
    const rows = events.map(
        (event) =>
            event.lastSeen.padEnd(22) +
            event.type.padEnd(9) +
            event.reason.padEnd(19) +
            `count=${String(event.count).padEnd(3)} ` +
            `${event.object}: ${event.message}`,
    );
    return rows.join('\n');
}

function formatNodes(nodes: NodePressure[]): string {
    const header =
        'NAME'.padEnd(8) +
        'READY'.padEnd(7) +
        'MEMORY'.padEnd(8) +
        'DISK'.padEnd(7) +
        'PID'.padEnd(6) +
        'ALLOCATABLE';
    const rows = nodes.map(
        (n) =>
            n.name.padEnd(8) +
            String(n.ready).padEnd(7) +
            String(n.memoryPressure).padEnd(8) +
            String(n.diskPressure).padEnd(7) +
            String(n.pidPressure).padEnd(6) +
            n.allocatableMemory,
    );
    return [header, ...rows].join('\n');
}

/** Known deployment names, for error messages that help the model self-correct. */
function knownDeployments(): string {
    return list_deployments()
        .map((d) => d.name)
        .join(', ');
}

/** Known node names, for error messages that help the model self-correct. */
function knownNodes(): string {
    return get_node_pressure()
        .map((n) => n.name)
        .join(', ');
}

// ---------------------------------------------------------------------------
// Handlers — exported so tests can call them directly, no transport needed.
// registerTool would call exactly these functions (after validating args).
// The return type is the SDK's own CallToolResult: `content` is what the
// model sees, `isError: true` marks a tool-level failure.
// ---------------------------------------------------------------------------

/**
 * `list_deployments` — the whole deployment table. Always succeeds.
 */
export async function list_deployments_handler(): Promise<CallToolResult> {
    return { content: [textBlock(formatDeployments(list_deployments()))] };
}

/**
 * `get_pod_status` — pods of one deployment. An unknown name is a *tool*
 * failure (`isError: true`): the tool ran, the caller asked for something
 * that does not exist, and the model should read the message and retry with
 * a name the error hands back.
 */
export async function get_pod_status_handler(args: GetPodStatusArgs): Promise<CallToolResult> {
    const pods = get_pods(args.deployment);
    if (pods.length === 0) {
        return {
            content: [
                textBlock(
                    `Unknown deployment: ${args.deployment}. Known deployments: ${knownDeployments()}`,
                ),
            ],
            isError: true,
        };
    }
    return { content: [textBlock(formatPods(args.deployment, pods))] };
}

/**
 * `recent_events` — newest-first events, optionally filtered by type and
 * capped. An empty result is a *successful* answer ("nothing matched the
 * filter"), not an error: contrast with `get_pod_status`, where a bad name
 * is the caller's mistake.
 */
export async function recent_events_handler(args: RecentEventsArgs): Promise<CallToolResult> {
    const events = get_events({ type: args.type, limit: args.limit ?? 10 });
    return { content: [textBlock(formatEvents(events))] };
}

/**
 * `node_pressure` — node conditions for all nodes or one. An unknown node is
 * a tool failure for the same reason an unknown deployment is.
 */
export async function node_pressure_handler(args: NodePressureArgs): Promise<CallToolResult> {
    const nodes = get_node_pressure(args.node);
    if (args.node !== undefined && nodes.length === 0) {
        return {
            content: [
                textBlock(`Unknown node: ${args.node}. Known nodes: ${knownNodes()}`),
            ],
            isError: true,
        };
    }
    return { content: [textBlock(formatNodes(nodes))] };
}

// ---------------------------------------------------------------------------
// Registration
// ---------------------------------------------------------------------------

/**
 * Register all four tools on an `McpServer` instance. Each call is exactly
 * the documented signature
 * `registerTool(name, {description, inputSchema, annotations}, handler)`
 * (ts/README.md "Getting Started"): name and description become the
 * `tools/list` entry, the Zod schema becomes its derived JSON Schema, and the
 * handler becomes the validated dispatch for `tools/call`.
 */
export function register_cluster_tools(server: McpServer): void {
    server.registerTool(
        'list_deployments',
        {
            description:
                'List every deployment in the simulated cluster with desired/ready/available replica counts. Read-only.',
            inputSchema: ListDeploymentsInput,
            annotations: QUERY_ANNOTATIONS,
        },
        list_deployments_handler,
    );

    server.registerTool(
        'get_pod_status',
        {
            description:
                'Show the pods of one deployment, including phase, readiness, restart count, and waiting reasons such as CrashLoopBackOff. Read-only.',
            inputSchema: GetPodStatusInput,
            annotations: QUERY_ANNOTATIONS,
        },
        get_pod_status_handler,
    );

    server.registerTool(
        'recent_events',
        {
            description:
                'Show the most recent Kubernetes events, newest first, optionally filtered to Warning or Normal. Read-only.',
            inputSchema: RecentEventsInput,
            annotations: QUERY_ANNOTATIONS,
        },
        recent_events_handler,
    );

    server.registerTool(
        'node_pressure',
        {
            description:
                'Show node pressure conditions (memory, disk, PID) for all nodes or one named node. Read-only.',
            inputSchema: NodePressureInput,
            annotations: QUERY_ANNOTATIONS,
        },
        node_pressure_handler,
    );
}
