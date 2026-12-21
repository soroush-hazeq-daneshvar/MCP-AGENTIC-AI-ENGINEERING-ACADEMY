/**
 * tests/tools.test.ts — call each tool's handler directly.
 *
 * Chapter 03-06 lab. In production the SDK calls these exact functions for
 * us, after validating `tools/call` arguments against the tool's inputSchema
 * (ts/docs_get-started_first-server.md). Here we do both halves ourselves:
 *
 *   1. call the exported handlers with already-valid arguments — the same
 *      values the SDK would hand them;
 *   2. run the schemas against invalid arguments to prove what the funnel
 *      rejects *before* any handler could run.
 *
 * No server, no transport, no I/O — fully deterministic.
 */

import { describe, test } from 'node:test';
import * as assert from 'node:assert/strict';

import {
    GetPodStatusInput,
    RecentEventsInput,
    get_pod_status_handler,
    list_deployments_handler,
    node_pressure_handler,
    recent_events_handler,
} from '../src/tools.js';

/**
 * Flatten a handler result to its text — the part the model consumes.
 * Structurally typed so it accepts the SDK's CallToolResult (whose content
 * is a discriminated union; only text blocks carry `text`).
 */
function textOf(result: { content: ReadonlyArray<{ type: string; text?: string }> }): string {
    return result.content.map((block) => block.text ?? '').join('\n');
}

// ---------------------------------------------------------------------------
// Valid calls — success results.
// ---------------------------------------------------------------------------

describe('tool handlers with valid arguments', () => {
    test('list_deployments_handler renders the deployment table', async () => {
        const result = await list_deployments_handler();
        assert.strictEqual(result.isError, undefined);
        assert.ok(result.content.length > 0);
        assert.strictEqual(result.content[0].type, 'text');
        const text = textOf(result);
        assert.ok(text.includes('api-gateway'), text);
        assert.ok(text.includes('checkout'), text);
        assert.ok(text.includes('metrics-agent'), text);
    });

    test('get_pod_status_handler surfaces the CrashLoopBackOff pod', async () => {
        const result = await get_pod_status_handler({ deployment: 'checkout' });
        assert.strictEqual(result.isError, undefined);
        const text = textOf(result);
        assert.ok(text.includes('deployment checkout: 3 pod(s)'), text);
        assert.ok(text.includes('checkout-84d7f6c9d-x1n6q'), text);
        assert.ok(text.includes('CrashLoopBackOff'), text);
        assert.ok(text.includes('restarts=7'), text);
    });

    test('get_pod_status_handler on a healthy deployment shows no waiting reasons', async () => {
        const result = await get_pod_status_handler({ deployment: 'api-gateway' });
        assert.strictEqual(result.isError, undefined);
        const text = textOf(result);
        assert.ok(text.includes('deployment api-gateway: 3 pod(s)'), text);
        assert.ok(!text.includes('CrashLoopBackOff'), text);
    });

    test('recent_events_handler defaults to newest-first, up to 10 events', async () => {
        const result = await recent_events_handler({});
        assert.strictEqual(result.isError, undefined);
        const text = textOf(result);
        // All 7 fixture events fit under the default limit of 10.
        assert.ok(text.includes('BackOff'), text);
        assert.ok(text.includes('ScalingReplicaSet'), text);
        // Newest first: the newest event (09:58) leads the text.
        assert.ok(text.indexOf('2026-12-21T09:58:00Z') < text.indexOf('2026-12-20T22:03:00Z'), text);
    });

    test('recent_events_handler honors type and limit filters', async () => {
        const warnings = await recent_events_handler({ type: 'Warning', limit: 2 });
        const warningText = textOf(warnings);
        assert.ok(warningText.includes('BackOff'), warningText);
        assert.ok(!warningText.includes('ScalingReplicaSet'), 'a Normal event must not appear in a Warning-only result');

        const newestNormal = await recent_events_handler({ type: 'Normal', limit: 1 });
        const normalText = textOf(newestNormal);
        assert.ok(normalText.includes('SuccessfulCreate'), normalText);
        assert.ok(!normalText.includes('ScalingReplicaSet'), 'limit 1 must keep only the newest Normal event');
    });

    test('node_pressure_handler lists all nodes when no name is given', async () => {
        const result = await node_pressure_handler({});
        assert.strictEqual(result.isError, undefined);
        const text = textOf(result);
        assert.ok(text.includes('node-1'), text);
        assert.ok(text.includes('node-2'), text);
        assert.ok(text.includes('node-3'), text);
    });

    test('node_pressure_handler filters to one node', async () => {
        const result = await node_pressure_handler({ node: 'node-2' });
        assert.strictEqual(result.isError, undefined);
        const text = textOf(result);
        assert.ok(text.includes('node-2'), text);
        assert.ok(!text.includes('node-1'), text);
    });
});

// ---------------------------------------------------------------------------
// Tool-level failures — isError: true results the model can read.
// ---------------------------------------------------------------------------

describe('tool handlers on bad object names', () => {
    test('get_pod_status_handler on an unknown deployment returns isError with the known names', async () => {
        const result = await get_pod_status_handler({ deployment: 'no-such-deployment' });
        assert.strictEqual(result.isError, true);
        const text = textOf(result);
        assert.ok(text.includes('Unknown deployment: no-such-deployment'), text);
        assert.ok(text.includes('api-gateway'), 'the error must name the valid choices');
    });

    test('node_pressure_handler on an unknown node returns isError with the known names', async () => {
        const result = await node_pressure_handler({ node: 'gpu-99' });
        assert.strictEqual(result.isError, true);
        const text = textOf(result);
        assert.ok(text.includes('Unknown node: gpu-99'), text);
        assert.ok(text.includes('node-1'), 'the error must name the valid choices');
    });

    test('recent_events never reports isError — a filter is a query, not a mistake', async () => {
        // Design point: a filter that selects a subset (or nothing) is a valid
        // query result; a bad *name* (above) is a caller error. Filtering can
        // never produce isError from this tool.
        const result = await recent_events_handler({ type: 'Normal', limit: 100 });
        assert.strictEqual(result.isError, undefined);
        assert.ok(textOf(result).includes('SuccessfulCreate'), textOf(result));
    });
});

// ---------------------------------------------------------------------------
// The validation funnel — what the SDK rejects before any handler runs.
// ---------------------------------------------------------------------------

describe('input validation rejects bad arguments', () => {
    test('safeParse: a missing required argument is rejected (the handler never runs)', () => {
        // In production the SDK runs this exact schema against
        // params.arguments and answers with an `isError: true` result like
        // "Input validation error: Invalid arguments for tool get_pod_status:
        // deployment: Required" (ts/docs_get-started_first-server.md).
        const rejected = GetPodStatusInput.safeParse({});
        assert.equal(rejected.success, false);
        if (!rejected.success) {
            assert.ok(rejected.error.issues.length > 0, 'the rejection must carry issue details');
        }
    });

    test('safeParse: wrong types and out-of-range limits are rejected', () => {
        assert.equal(GetPodStatusInput.safeParse({ deployment: 42 }).success, false);
        assert.equal(RecentEventsInput.safeParse({ type: 'Debug' }).success, false);
        assert.equal(RecentEventsInput.safeParse({ limit: 0 }).success, false);
        assert.equal(RecentEventsInput.safeParse({ limit: 2.5 }).success, false);
        assert.equal(RecentEventsInput.safeParse({ limit: 101 }).success, false);
    });

    test('safeParse: valid arguments parse and carry their types', () => {
        const accepted = RecentEventsInput.safeParse({ type: 'Warning', limit: 5 });
        assert.equal(accepted.success, true);
        if (accepted.success) {
            assert.equal(accepted.data.type, 'Warning');
            assert.equal(accepted.data.limit, 5);
        }
    });

    test('the Standard Schema interface (~standard) rejects the same input', async () => {
        // `inputSchema` accepts any Standard Schema (ts/docs_advanced_schema-libraries.md);
        // `~standard.validate` is the interface the SDK drives. Zod v4 exposes
        // it on every schema — this is the exact contract registerTool sees.
        const schema = GetPodStatusInput as unknown as {
            readonly '~standard': { validate: (value: unknown) => Promise<{ issues?: unknown }> };
        };
        const rejected = await schema['~standard'].validate({});
        assert.ok(rejected.issues !== undefined, '~standard.validate must report issues for a missing argument');

        const accepted = await schema['~standard'].validate({ deployment: 'checkout' });
        assert.equal(accepted.issues, undefined);
    });
});
