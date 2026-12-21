/**
 * cluster.ts — the simulated cluster state for the k8s-status lab.
 *
 * Chapter 03-06 (TypeScript SDK v2). Everything here is deterministic fixture
 * data: no clock reads, no network, no Kubernetes API. The module is the
 * "domain layer" that `tools.ts` wraps; the tools never touch these arrays
 * directly, they call the exported accessors.
 *
 * Season 02 bridge: in the raw-mcp project you validated `tools/call`
 * arguments by hand before dispatching. Here the fixtures themselves are
 * Zod-validated at module load (`Schema.parse`), which is the *same* library
 * operation the SDK performs on tool arguments before your handler runs
 * (ts/docs_get-started_first-server.md: "the SDK derives the JSON Schema the
 * model sees, validates arguments before your handler runs").
 *
 * Naming note: the accessors deliberately use the same snake_case names as the
 * MCP tools that wrap them (`list_deployments` ↔ tool `list_deployments`), so
 * the Python-lab mapping stays one-to-one. This is a lab convention, not a
 * TypeScript idiom.
 */

import * as z from 'zod/v4';

// ---------------------------------------------------------------------------
// Wire-shaped schemas
//
// Each schema below describes one fixture record. `z.infer` turns a schema
// into a TypeScript type, so the fixture data and its types can never drift —
// the same single-source-of-truth trick the SDK uses for tool arguments.
// ---------------------------------------------------------------------------

/** Pod lifecycle phase, exactly the vocabulary the Kubernetes API uses. */
export const PodPhaseSchema = z.enum(['Pending', 'Running', 'Succeeded', 'Failed']);
export type PodPhase = z.infer<typeof PodPhaseSchema>;

/** Kubernetes event types: `Warning` means "something is failing". */
export const ClusterEventTypeSchema = z.enum(['Normal', 'Warning']);
export type ClusterEventType = z.infer<typeof ClusterEventTypeSchema>;

export const DeploymentSchema = z.object({
    name: z.string().describe('Deployment name'),
    namespace: z.string().describe('Namespace the deployment lives in'),
    replicas: z.number().int().describe('Desired replica count'),
    ready: z.number().int().describe('Pods reporting ready'),
    updated: z.number().int().describe('Pods at the updated revision'),
    available: z.number().int().describe('Pods available to serve'),
    age: z.string().describe('Age of the deployment, e.g. "12d"'),
});
export type Deployment = z.infer<typeof DeploymentSchema>;

export const PodSchema = z.object({
    name: z.string().describe('Pod name'),
    deployment: z.string().describe('Owning deployment name'),
    phase: PodPhaseSchema.describe('Pod phase'),
    ready: z.boolean().describe('Readiness probe passing'),
    restarts: z.number().int().describe('Container restart count'),
    reason: z.string().optional().describe('Waiting reason, e.g. "CrashLoopBackOff"'),
    message: z.string().optional().describe('Human-readable waiting message'),
});
export type Pod = z.infer<typeof PodSchema>;

export const ClusterEventSchema = z.object({
    type: ClusterEventTypeSchema.describe('Normal or Warning'),
    reason: z.string().describe('Short machine-readable reason, e.g. "BackOff"'),
    object: z.string().describe('The object the event is about'),
    message: z.string().describe('Human-readable message'),
    count: z.number().int().describe('Occurrences since the last update'),
    lastSeen: z.string().describe('Last-seen timestamp, ISO 8601 UTC'),
});
export type ClusterEvent = z.infer<typeof ClusterEventSchema>;

export const NodePressureSchema = z.object({
    name: z.string().describe('Node name'),
    role: z.string().describe('Node role, e.g. "worker"'),
    ready: z.boolean().describe('Node reports Ready'),
    memoryPressure: z.boolean().describe('MemoryPressure condition active'),
    diskPressure: z.boolean().describe('DiskPressure condition active'),
    pidPressure: z.boolean().describe('PIDPressure condition active'),
    allocatableMemory: z.string().describe('Allocatable memory, e.g. "31Gi"'),
});
export type NodePressure = z.infer<typeof NodePressureSchema>;

// ---------------------------------------------------------------------------
// Fixtures
//
// Raw literals first, then a `parse` at module load: if a fixture ever stops
// matching its schema, importing this module throws — the test suite fails
// loudly instead of serving malformed data. Deterministic by construction.
// ---------------------------------------------------------------------------

const RAW_DEPLOYMENTS = [
    { name: 'api-gateway', namespace: 'prod', replicas: 3, ready: 3, updated: 3, available: 3, age: '45d' },
    { name: 'checkout', namespace: 'prod', replicas: 3, ready: 2, updated: 3, available: 2, age: '12d' },
    { name: 'metrics-agent', namespace: 'observability', replicas: 2, ready: 1, updated: 2, available: 1, age: '3d' },
];

const RAW_PODS = [
    { name: 'api-gateway-7d9c6b5f4-2vq8k', deployment: 'api-gateway', phase: 'Running', ready: true, restarts: 0 },
    { name: 'api-gateway-7d9c6b5f4-5tj3m', deployment: 'api-gateway', phase: 'Running', ready: true, restarts: 0 },
    { name: 'api-gateway-7d9c6b5f4-9wkfz', deployment: 'api-gateway', phase: 'Running', ready: true, restarts: 0 },
    { name: 'checkout-84d7f6c9d-4r7y2', deployment: 'checkout', phase: 'Running', ready: true, restarts: 0 },
    { name: 'checkout-84d7f6c9d-m2p8v', deployment: 'checkout', phase: 'Running', ready: true, restarts: 1 },
    {
        name: 'checkout-84d7f6c9d-x1n6q',
        deployment: 'checkout',
        phase: 'Running',
        ready: false,
        restarts: 7,
        reason: 'CrashLoopBackOff',
        message: 'Back-off restarting failed container',
    },
    { name: 'metrics-agent-5c8f9d7b6-w4k2j', deployment: 'metrics-agent', phase: 'Running', ready: true, restarts: 0 },
    {
        name: 'metrics-agent-5c8f9d7b6-t9h5l',
        deployment: 'metrics-agent',
        phase: 'Running',
        ready: false,
        restarts: 5,
        reason: 'CrashLoopBackOff',
        message: 'Back-off restarting failed container',
    },
];

const RAW_EVENTS = [
    {
        type: 'Warning',
        reason: 'BackOff',
        object: 'checkout-84d7f6c9d-x1n6q',
        message: 'Back-off restarting failed container',
        count: 7,
        lastSeen: '2026-12-21T09:58:00Z',
    },
    {
        type: 'Warning',
        reason: 'Unhealthy',
        object: 'checkout-84d7f6c9d-x1n6q',
        message: 'Readiness probe failed: HTTP probe returned status 500',
        count: 14,
        lastSeen: '2026-12-21T09:55:00Z',
    },
    {
        type: 'Warning',
        reason: 'BackOff',
        object: 'metrics-agent-5c8f9d7b6-t9h5l',
        message: 'Back-off restarting failed container',
        count: 5,
        lastSeen: '2026-12-21T09:40:00Z',
    },
    {
        type: 'Warning',
        reason: 'FailedScheduling',
        object: 'metrics-agent-5c8f9d7b6-t9h5l',
        message: '0/3 nodes are available: 2 Insufficient memory, 1 untolerated taint.',
        count: 2,
        lastSeen: '2026-12-21T08:12:00Z',
    },
    {
        type: 'Normal',
        reason: 'SuccessfulCreate',
        object: 'metrics-agent-5c8f9d7b6',
        message: 'Created pod: metrics-agent-5c8f9d7b6-t9h5l',
        count: 1,
        lastSeen: '2026-12-21T08:10:00Z',
    },
    {
        type: 'Normal',
        reason: 'ScalingReplicaSet',
        object: 'api-gateway-7d9c6b5f4',
        message: 'Scaled up replica set api-gateway-7d9c6b5f4 to 3',
        count: 1,
        lastSeen: '2026-12-20T22:03:00Z',
    },
    {
        type: 'Normal',
        reason: 'Started',
        object: 'api-gateway-7d9c6b5f4-9wkfz',
        message: 'Started container api-gateway',
        count: 1,
        lastSeen: '2026-12-20T22:02:00Z',
    },
];

const RAW_NODES = [
    { name: 'node-1', role: 'worker', ready: true, memoryPressure: false, diskPressure: false, pidPressure: false, allocatableMemory: '31Gi' },
    { name: 'node-2', role: 'worker', ready: true, memoryPressure: true, diskPressure: false, pidPressure: false, allocatableMemory: '31Gi' },
    { name: 'node-3', role: 'worker', ready: true, memoryPressure: false, diskPressure: true, pidPressure: true, allocatableMemory: '15Gi' },
];

// Module-load validation: a fixture that drifts from its schema fails the import.
const DEPLOYMENTS: readonly Deployment[] = z.array(DeploymentSchema).parse(RAW_DEPLOYMENTS);
const PODS: readonly Pod[] = z.array(PodSchema).parse(RAW_PODS);
const EVENTS: readonly ClusterEvent[] = z.array(ClusterEventSchema).parse(RAW_EVENTS);
const NODES: readonly NodePressure[] = z.array(NodePressureSchema).parse(RAW_NODES);

// ---------------------------------------------------------------------------
// Typed accessors — the only door the tools have into the fixture data.
// All of them return copies, so a caller can never mutate cluster state.
// ---------------------------------------------------------------------------

/**
 * All deployments, in fixture order. Backs the `list_deployments` tool.
 */
export function list_deployments(): Deployment[] {
    return DEPLOYMENTS.map((deployment) => ({ ...deployment }));
}

/**
 * Pods, optionally filtered by owning deployment. Backs `get_pod_status`.
 * An unknown deployment name yields an empty array — the *tool* decides
 * whether that is a caller error (it is: it returns `isError: true`).
 */
export function get_pods(deployment?: string): Pod[] {
    return PODS.filter((pod) => deployment === undefined || pod.deployment === deployment)
        .map((pod) => ({ ...pod }));
}

/**
 * Events, newest first, optionally filtered by type and capped by `limit`.
 * Backs `recent_events`. Sorting on ISO 8601 strings is lexicographic and
 * therefore deterministic; the fixture timestamps are pairwise distinct.
 */
export function get_events(
    filter: { type?: ClusterEventType; limit?: number } = {},
): ClusterEvent[] {
    const selected = EVENTS.filter((event) => filter.type === undefined || event.type === filter.type);
    const newestFirst = [...selected].sort((a, b) => (a.lastSeen < b.lastSeen ? 1 : a.lastSeen > b.lastSeen ? -1 : 0));
    const limit = filter.limit ?? newestFirst.length;
    return newestFirst.slice(0, limit).map((event) => ({ ...event }));
}

/**
 * Node pressure conditions, optionally filtered to one node. Backs
 * `node_pressure`. Unknown node names yield an empty array; the tool turns
 * that into an `isError: true` result naming the known nodes.
 */
export function get_node_pressure(node?: string): NodePressure[] {
    return NODES.filter((entry) => node === undefined || entry.name === node)
        .map((entry) => ({ ...entry }));
}
