// Authored only. NOT_RUN. Owner authorization is required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import { summarizeQueue } from "../../../docs/progress/telemetry.js";

const scope = {
  scope_id: "DASHBOARD-DEV-v1",
  phases: [
    {
      id: "P01",
      name: "Foundation",
      leaves: [
        { id: "P01-T01-L01", points: 10, depends_on: [] },
        { id: "P01-T02-L01", points: 15, depends_on: ["P01-T01-L01"] },
        { id: "P01-T03-L01", points: 12, depends_on: ["P01-T02-L01"] },
        { id: "P01-T04-L01", points: 13, depends_on: [] },
      ],
    },
  ],
};

const task = (queue, id) => queue.tasks.find((item) => item.id === id);
const worker = (task_id, status, timestamp_utc) => ({
  type: "worker",
  task_id,
  worker_id: "worker-1",
  status,
  timestamp_utc,
});

test("distinguishes dependency-planned tasks from dependency-ready tasks", () => {
  const initial = summarizeQueue(scope);

  assert.equal(task(initial, "P01-T01-L01").status, "ready");
  assert.equal(task(initial, "P01-T02-L01").status, "planned");
  assert.deepEqual(task(initial, "P01-T02-L01").unmet_dependencies, [
    "P01-T01-L01",
  ]);
  assert.equal(initial.counts.ready, 2);
  assert.equal(initial.counts.planned, 2);

  const afterIntegration = summarizeQueue(scope, [], {
    evidence: [{ leaf_id: "P01-T01-L01", accepted: false }],
  });

  assert.equal(task(afterIntegration, "P01-T01-L01").status, "implemented");
  assert.equal(task(afterIntegration, "P01-T02-L01").status, "ready");
  assert.deepEqual(task(afterIntegration, "P01-T02-L01").unmet_dependencies, []);
  assert.equal(task(afterIntegration, "P01-T03-L01").status, "planned");
});

test("maps latest assigned, delivered, and blocked worker reports to queue states", () => {
  const queue = summarizeQueue(scope, [
    worker("P01-T01-L01", "assigned", "2026-12-04T22:10:00Z"),
    worker("P01-T01-L01", "in_progress", "2026-12-04T22:11:00Z"),
    worker("P01-T02-L01", "delivered", "2026-12-04T22:12:00Z"),
    worker("P01-T03-L01", "blocked", "2026-12-04T22:13:00Z"),
    worker("P01-T04-L01", "assigned", "2026-12-04T22:14:00Z"),
  ]);

  assert.equal(task(queue, "P01-T01-L01").status, "in_progress");
  assert.equal(task(queue, "P01-T01-L01").worker_status, "in_progress");
  assert.equal(task(queue, "P01-T02-L01").status, "delivered");
  assert.equal(task(queue, "P01-T03-L01").status, "blocked");
  assert.equal(task(queue, "P01-T04-L01").status, "in_progress");
  assert.equal(task(queue, "P01-T04-L01").worker_status, "assigned");
  assert.deepEqual(queue.counts, {
    planned: 0,
    ready: 0,
    in_progress: 2,
    delivered: 1,
    blocked: 1,
    implemented: 0,
    accepted: 0,
  });
});

test("keeps integrated implementation distinct from accepted evidence", () => {
  const queue = summarizeQueue(
    scope,
    [worker("P01-T03-L01", "delivered", "2026-12-04T22:13:00Z")],
    {
      evidence: [
        { leaf_id: "P01-T01-L01", accepted: false },
        { leaf_id: "P01-T02-L01", accepted: true },
      ],
    },
  );

  assert.equal(task(queue, "P01-T01-L01").status, "implemented");
  assert.equal(task(queue, "P01-T02-L01").status, "accepted");
  assert.equal(task(queue, "P01-T03-L01").status, "delivered");
  assert.equal(queue.counts.implemented, 1);
  assert.equal(queue.counts.accepted, 1);
  assert.equal(queue.counts.delivered, 1);
});

test("surfaces the manager active task as in progress without worker assignment", () => {
  const activeId = "P01-T01-L01";
  const queue = summarizeQueue(scope, [], null, activeId);
  const unreported = summarizeQueue(scope);

  assert.equal(queue.manager_task_id, activeId);
  assert.equal(task(queue, activeId).status, "in_progress");
  assert.equal(task(queue, activeId).worker_id, null);
  assert.equal(task(unreported, activeId).status, "ready");
});
