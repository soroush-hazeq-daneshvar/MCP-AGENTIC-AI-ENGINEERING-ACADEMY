/**
 * tests/cluster.test.ts — cluster module + tool registration shape.
 *
 * Chapter 03-06 lab. These tests never start a server and never open a
 * transport: they import the module, call the accessors, and check the
 * registration *data* the tools are built from. (The SDK also ships an
 * in-memory linked-pair transport for full client↔server tests —
 * ts/docs_clients_connect.md — but its v2 import path is not in the local
 * doc corpus, so this lab stays with the verifiable, transport-free path.)
 *
 * Built-in runners only: node:test + node:assert (no jest, no vitest —
 * the lab's only dependencies are the SDK, Zod, and TypeScript).
 */

import { describe, test } from 'node:test';
import * as assert from 'node:assert/strict';
import * as z from 'zod/v4';

import { McpServer } from '@modelcontextprotocol/server';

import {
    ClusterEventSchema,
    DeploymentSchema,
    NodePressureSchema,
    PodSchema,
    get_events,
    get_node_pressure,
    get_pods,
    list_deployments,
} from '../src/cluster.js';

import {
    GetPodStatusInput,
    ListDeploymentsInput,
    NodePressureInput,
    RecentEventsInput,
    TOOL_NAMES,
    register_cluster_tools,
} from '../src/tools.js';

// ---------------------------------------------------------------------------
// Fixtures — the deterministic cluster the tools serve.
// ---------------------------------------------------------------------------

describe('cluster fixtures', () => {
    test('fixtures still validate against their schemas (the module-load guarantee)', () => {
        // cluster.ts already parsed these at import time; re-running the same
        // parse here pins the contract explicitly.
        assert.doesNotThrow(() => {
            z.array(DeploymentSchema).parse(list_deployments());
            z.array(PodSchema).parse(get_pods());
            z.array(ClusterEventSchema).parse(get_events());
            z.array(NodePressureSchema).parse(get_node_pressure());
        });
    });

    test('list_deployments returns exactly the three fixture deployments', () => {
        const deployments = list_deployments();
        assert.equal(deployments.length, 3);
        assert.deepEqual(
            deployments.map((d) => d.name),
            ['api-gateway', 'checkout', 'metrics-agent'],
        );
    });

    test('the fixtures encode two degraded deployments (ready < replicas)', () => {
        const degraded = list_deployments().filter((d) => d.ready < d.replicas);
        assert.deepEqual(
            degraded.map((d) => d.name),
            ['checkout', 'metrics-agent'],
        );
    });

    test('get_pods returns 8 pods, two of them in CrashLoopBackOff', () => {
        const pods = get_pods();
        assert.equal(pods.length, 8);
        const crashLooping = pods.filter((pod) => pod.reason === 'CrashLoopBackOff');
        assert.equal(crashLooping.length, 2);
        // A CrashLoopBackOff pod is phase Running but not ready, with restarts > 0.
        for (const pod of crashLooping) {
            assert.equal(pod.phase, 'Running');
            assert.equal(pod.ready, false);
            assert.ok(pod.restarts > 0);
        }
    });

    test('get_pods filters by deployment and is empty for an unknown name', () => {
        assert.equal(get_pods('checkout').length, 3);
        assert.equal(get_pods('metrics-agent').length, 2);
        assert.deepEqual(get_pods('does-not-exist'), []);
    });

    test('get_events returns all 7 events newest-first by default', () => {
        const events = get_events();
        assert.equal(events.length, 7);
        for (let index = 1; index < events.length; index += 1) {
            assert.ok(
                events[index - 1].lastSeen >= events[index].lastSeen,
                `events must be sorted newest-first: ${events[index - 1].lastSeen} >= ${events[index].lastSeen}`,
            );
        }
    });

    test('get_events filters by type and honors the limit', () => {
        const warnings = get_events({ type: 'Warning' });
        assert.equal(warnings.length, 4);
        for (const event of warnings) {
            assert.equal(event.type, 'Warning');
        }
        assert.equal(get_events({ type: 'Normal' }).length, 3);
        assert.equal(get_events({ type: 'Warning', limit: 2 }).length, 2);
        // The newest-first order survives the limit: the two newest warnings.
        assert.deepEqual(
            get_events({ type: 'Warning', limit: 2 }).map((e) => e.reason),
            ['BackOff', 'Unhealthy'],
        );
    });

    test('get_node_pressure returns 3 nodes; node-2 is under memory pressure', () => {
        const nodes = get_node_pressure();
        assert.equal(nodes.length, 3);
        assert.deepEqual(
            nodes.map((n) => n.name),
            ['node-1', 'node-2', 'node-3'],
        );
        assert.equal(get_node_pressure('node-2')[0].memoryPressure, true);
        assert.equal(get_node_pressure('node-1')[0].memoryPressure, false);
        assert.deepEqual(get_node_pressure('gpu-99'), []);
    });
});

// ---------------------------------------------------------------------------
// Tool registration shape — the data registerTool is called with.
// ---------------------------------------------------------------------------

describe('tool registration shape', () => {
    test('exactly four tools, with the wire names the chapter documents', () => {
        assert.deepEqual([...TOOL_NAMES], [
            'list_deployments',
            'get_pod_status',
            'recent_events',
            'node_pressure',
        ]);
    });

    test('every input schema is a Standard Schema — the registerTool contract', () => {
        // `inputSchema` accepts any Standard Schema object (Zod v4, ArkType,
        // ...): ts/docs_advanced_schema-libraries.md. The `~standard`
        // property is the interface marker — the same hook the SDK's
        // validation funnel uses before a handler runs.
        const schemas = {
            list_deployments: ListDeploymentsInput,
            get_pod_status: GetPodStatusInput,
            recent_events: RecentEventsInput,
            node_pressure: NodePressureInput,
        };
        for (const [name, schema] of Object.entries(schemas)) {
            assert.ok('~standard' in schema, `input schema for ${name} must expose ~standard`);
        }
    });

    test('the schemas behave as the tools/list JSON Schema will advertise', () => {
        // Behavioral proof of the schema shape, without introspecting Zod
        // internals: what parses is what the model may send.
        assert.equal(GetPodStatusInput.safeParse({ deployment: 'checkout' }).success, true);
        assert.equal(GetPodStatusInput.safeParse({}).success, false);
        assert.equal(GetPodStatusInput.safeParse({ deployment: 42 }).success, false);

        assert.equal(RecentEventsInput.safeParse({}).success, true);
        assert.equal(RecentEventsInput.safeParse({ type: 'Warning' }).success, true);
        assert.equal(RecentEventsInput.safeParse({ type: 'Debug' }).success, false);
        assert.equal(RecentEventsInput.safeParse({ limit: 5 }).success, true);
        assert.equal(RecentEventsInput.safeParse({ limit: 0 }).success, false);
        assert.equal(RecentEventsInput.safeParse({ limit: 2.5 }).success, false);
        assert.equal(RecentEventsInput.safeParse({ limit: 101 }).success, false);

        assert.equal(NodePressureInput.safeParse({}).success, true);
        assert.equal(NodePressureInput.safeParse({ node: 'node-2' }).success, true);
        assert.equal(ListDeploymentsInput.safeParse({}).success, true);
    });

    test('register_cluster_tools runs the registerTool calls without throwing', () => {
        // Constructing an McpServer is pure object building — no transport,
        // no I/O. This exercises the four registerTool calls (config shape,
        // handler wiring) that index.ts performs at startup.
        const server = new McpServer({ name: 'k8s-status-test', version: '0.0.0' });
        assert.doesNotThrow(() => register_cluster_tools(server));
    });
});
