// Authored only. NOT_RUN. Owner authorization is required before execution.
import assert from "node:assert/strict";
import test from "node:test";
import {
  activityFromComments,
  computeProgress,
  inventoryAt,
  summarizeQueue,
  verifyDeliveries,
  verifyManagerReviews,
} from "../../../docs/progress/telemetry.js";

const now = Date.parse("2026-12-04T23:00:00Z");
const owner = "abedkilany";
const repository = "abedkilany/Dashboard";
const sha = "a".repeat(40);
const leafId = "P01-T02-L01";
const reportUrl = `https://github.com/${repository}/issues/10#issuecomment-1`;

function comment({
  id,
  author = owner,
  heading = "W01 manager checkpoint — current state",
  active = "P01-T08-L01",
  createdAt = new Date(now).toISOString(),
}) {
  return {
    id,
    user: { login: author },
    html_url: `https://github.com/${repository}/issues/11#issuecomment-${id}`,
    created_at: createdAt,
    body: `## ${heading}\n\nManager active: ${active}`,
  };
}

function scopeFixture() {
  return {
    status: "approved",
    scope_id: "DASHBOARD-DEV-v1",
    approval: {
      state: "approved",
      effective_cutover_sha: sha,
      evidence_url: `https://github.com/${repository}/issues/6#issuecomment-2`,
    },
    denominator_points: 40,
    phases: [
      {
        id: "P01",
        name: "Foundation",
        points: 40,
        leaves: [
          { id: "P01-T01-L01", points: 10, depends_on: [], tests_required: false },
          { id: leafId, points: 20, depends_on: ["P01-T01-L01"], tests_required: true },
          { id: "P01-T03-L01", points: 10, depends_on: [], tests_required: true },
        ],
      },
    ],
    legacy_mapping: [],
  };
}

const getTask = (queue, id) => queue.tasks.find((task) => task.id === id);
const workerReport = (task_id, worker_id, status, timestamp_utc) => ({
  type: "worker",
  task_id,
  worker_id,
  status,
  timestamp_utc,
  evidence: `https://github.com/${repository}/issues/10#issuecomment-${worker_id.length}`,
});

test("manager task parsing accepts only repository-owner W01 checkpoints", () => {
  const spoofed = comment({ id: 4, author: "contributor", active: "P01-T04-L01" });
  const wrongHeading = comment({
    id: 5,
    heading: "Worker checkpoint — P01-T07-L01",
    active: "P01-T07-L01",
  });
  const rejected = activityFromComments([spoofed, wrongHeading], now);
  assert.equal(rejected.currentTaskId, null);
  assert.equal(rejected.managerCheckpoint, null);

  const accepted = activityFromComments(
    [comment({ id: 6, active: "P01-T08-L01" })],
    now,
  );
  assert.equal(accepted.currentTaskId, "P01-T08-L01");
  assert.deepEqual(accepted.managerCheckpoint, {
    task_id: "P01-T08-L01",
    status: "active",
    at: now,
    url: `https://github.com/${repository}/issues/11#issuecomment-6`,
  });
});

test("explicit Manager active none clears prior state and 120-minute expiry is bounded", () => {
  const cleared = activityFromComments(
    [
      comment({ id: 10, active: "P01-T08-L01" }),
      comment({ id: 11, active: "none" }),
    ],
    now,
  );
  assert.equal(cleared.currentTaskId, null);
  assert.deepEqual(cleared.managerCheckpoint, {
    task_id: null,
    status: "cleared",
    at: now,
    url: `https://github.com/${repository}/issues/11#issuecomment-11`,
  });

  const exactBoundary = activityFromComments(
    [comment({ id: 12, createdAt: new Date(now - 120 * 60_000).toISOString() })],
    now,
  );
  assert.equal(exactBoundary.currentTaskId, "P01-T08-L01");
  assert.equal(exactBoundary.managerCheckpoint.status, "active");

  const expired = activityFromComments(
    [comment({ id: 13, createdAt: new Date(now - 120 * 60_000 - 1).toISOString() })],
    now,
  );
  assert.equal(expired.currentTaskId, null);
  assert.equal(expired.managerCheckpoint.status, "expired");
});

test("task row identifies the newest worker report across workers for one task", () => {
  const taskId = "P01-T03-L01";
  const workerA = "/root/worker_a";
  const workerB = "/root/worker_b";
  const newestTime = new Date(now - 60_000).toISOString();
  const queue = summarizeQueue(
    scopeFixture(),
    [
      workerReport(taskId, workerA, "in_progress", new Date(now - 10 * 60_000).toISOString()),
      workerReport(taskId, workerB, "blocked", new Date(now - 5 * 60_000).toISOString()),
      workerReport(taskId, workerA, "delivered", newestTime),
    ],
    null,
    null,
    [],
    now,
  );
  const row = getTask(queue, taskId);

  assert.equal(row.status, "delivered");
  assert.equal(row.worker_id, workerA);
  assert.equal(row.worker_status, "delivered");
  assert.equal(row.report_time, newestTime);
  assert.deepEqual(row.worker_ids, [workerA, workerB]);
  assert.equal(row.worker_stale, false);
});

test("worker assignments, blocked reports, and deliveries expire after 120 minutes", () => {
  const queue = summarizeQueue(
    scopeFixture(),
    [
      workerReport(
        "P01-T01-L01",
        "/root/assigned_worker",
        "assigned",
        new Date(now - 120 * 60_000 - 1).toISOString(),
      ),
      workerReport(
        leafId,
        "/root/blocked_worker",
        "blocked",
        new Date(now - 180 * 60_000).toISOString(),
      ),
      workerReport(
        "P01-T03-L01",
        "/root/delivered_worker",
        "delivered",
        new Date(now - 121 * 60_000).toISOString(),
      ),
      workerReport(
        "P01-T01-L01",
        "/root/current_worker",
        "assigned",
        new Date(now - 60_000).toISOString(),
      ),
    ],
    null,
    null,
    [],
    now,
  );

  assert.equal(getTask(queue, "P01-T01-L01").status, "in_progress");
  const staleAssignment = getTask(queue, "P01-T01-L01");
  assert.equal(staleAssignment.worker_stale, false);
  assert.equal(getTask(queue, leafId).status, "planned");
  assert.equal(getTask(queue, leafId).worker_stale, true);
  assert.equal(getTask(queue, "P01-T03-L01").status, "stale");
  assert.equal(getTask(queue, "P01-T03-L01").worker_stale, true);

  const withoutCurrentAssignment = summarizeQueue(
    scopeFixture(),
    [
      workerReport(
        "P01-T01-L01",
        "/root/assigned_worker",
        "assigned",
        new Date(now - 120 * 60_000 - 1).toISOString(),
      ),
    ],
    null,
    null,
    [],
    now,
  );
  assert.equal(getTask(withoutCurrentAssignment, "P01-T01-L01").status, "stale");
  assert.equal(getTask(withoutCurrentAssignment, "P01-T01-L01").worker_stale, true);
});

test("approved grandfathered legacy evidence unlocks dependencies and grants only mapped credit", () => {
  const scope = scopeFixture();
  scope.legacy_mapping = [
    {
      leaf_id: "P01-T01-L01",
      points: 10,
      reviewed_implementation: true,
      accepted: true,
      tests_applicable: false,
      integration_sha: sha,
      evidence: `https://github.com/${repository}/issues/6#issuecomment-legacy`,
    },
  ];
  const progress = computeProgress(scope, []);

  assert.equal(progress.implemented, 10);
  assert.equal(progress.accepted, 10);
  assert.deepEqual(progress.evidence.map((item) => item.leaf_id), ["P01-T01-L01"]);

  const queue = summarizeQueue(scope, [], progress, null, [], now);
  assert.equal(getTask(queue, leafId).status, "ready");
  assert.equal(progress.implemented, 10);
  assert.equal(progress.accepted, 10);
});

function response(data) {
  return {
    ok: true,
    status: 200,
    headers: { get: () => "" },
    json: async () => data,
    text: async () => "line one\nline two",
  };
}

function deliveryRecord({ managerReviewUrl, accepted = false }) {
  return {
    type: "delivery",
    status: "implemented",
    scope_id: "DASHBOARD-DEV-v1",
    leaf_id: leafId,
    test_authoring: "reviewed",
    pr_number: 22,
    head_sha: sha,
    integration_sha: sha,
    evidence: reportUrl,
    manager_review_status: "reviewed",
    manager_review_evidence: managerReviewUrl,
    integration_ref: "integration/w01-foundation",
    accepted,
  };
}

function verificationFetcher({
  reviewAuthor = owner,
  reviewBody,
  leadBody = null,
  branchSha = sha,
  reviewHtmlUrl = `https://github.com/${repository}/issues/11#issuecomment-31`,
  reviewIssueUrl = `https://api.github.com/repos/${repository}/issues/11`,
}) {
  return async (url) => {
    if (url.includes("/branches/")) {
      return response({ commit: { sha: branchSha } });
    }
    if (url.endsWith("/pulls/22")) {
      return response({
        merged: true,
        merge_commit_sha: sha,
        head: { sha },
        base: { ref: "main" },
      });
    }
    if (url.endsWith("/issues/comments/31")) {
      return response({
        user: { login: reviewAuthor },
        html_url: reviewHtmlUrl,
        issue_url: reviewIssueUrl,
        body: reviewBody,
      });
    }
    if (url.endsWith("/issues/comments/32")) {
      return response({
        user: { login: owner },
        html_url: `https://github.com/${repository}/issues/11#issuecomment-32`,
        issue_url: `https://api.github.com/repos/${repository}/issues/11`,
        body: leadBody,
      });
    }
    throw new Error(`Unexpected verification URL: ${url}`);
  };
}

test("manager review is required for implementation and remains separate from lead acceptance", async () => {
  const reviewUrl = `https://github.com/${repository}/issues/11#issuecomment-31`;
  const reviewBody = `MANAGER REVIEW: REVIEWED\n${leafId}\n${sha}`;
  const record = deliveryRecord({ managerReviewUrl: reviewUrl });
  const review = managerReviewRecord({
    leaf_id: leafId,
    manager_review_evidence: reviewUrl,
  });
  const verified = await verifyDeliveries(
    [record, review],
    verificationFetcher({ reviewBody }),
  );

  assert.equal(verified[0].verified, true);
  assert.equal(verified[0].manager_review_verified, true);
  assert.equal(verified[0].accepted, false);
  const progress = computeProgress(scopeFixture(), verified);
  assert.equal(progress.implemented, 20);
  assert.equal(progress.accepted, 0);

  const leadAcceptanceUrl = `https://github.com/${repository}/issues/11#issuecomment-32`;
  const leadBody = `LEAD ACCEPTANCE\n${leafId}\n${sha}`;
  const accepted = await verifyDeliveries(
    [
      record,
      review,
      {
        type: "acceptance",
        status: "accepted",
        scope_id: "DASHBOARD-DEV-v1",
        leaf_id: leafId,
        integration_sha: sha,
        lead_evidence: leadAcceptanceUrl,
      },
    ],
    verificationFetcher({ reviewBody, leadBody }),
  );
  const acceptedProgress = computeProgress(scopeFixture(), accepted);
  assert.equal(acceptedProgress.implemented, 20);
  assert.equal(acceptedProgress.accepted, 20);
});

test("untrusted or incomplete manager comments cannot make a delivery implemented", async () => {
  const reviewUrl = `https://github.com/${repository}/issues/11#issuecomment-31`;
  const record = deliveryRecord({ managerReviewUrl: reviewUrl });
  const review = managerReviewRecord({
    leaf_id: leafId,
    manager_review_evidence: reviewUrl,
  });
  const cases = [
    { reviewAuthor: "contributor", reviewBody: `MANAGER REVIEW: REVIEWED\n${leafId}\n${sha}` },
    { reviewAuthor: owner, reviewBody: `MANAGER REVIEW: REVIEWED\n${leafId}\n${"b".repeat(40)}` },
    { reviewAuthor: owner, reviewBody: `${leafId}\n${sha}` },
  ];

  for (const invalidReview of cases) {
    const verified = await verifyDeliveries(
      [record, review],
      verificationFetcher(invalidReview),
    );
    assert.notEqual(verified[0]?.manager_review_verified, true);
    assert.equal(computeProgress(scopeFixture(), verified).implemented, 0);
  }
});

test("a delivery without a matching standalone manager_review record earns no implementation credit", async () => {
  const reviewUrl = `https://github.com/${repository}/issues/11#issuecomment-31`;
  const record = deliveryRecord({ managerReviewUrl: reviewUrl });
  const reviewBody = `MANAGER REVIEW: REVIEWED\n${leafId}\n${sha}`;
  const verified = await verifyDeliveries(
    [record],
    verificationFetcher({ reviewBody }),
  );

  assert.equal(verified.length, 0);
  assert.equal(computeProgress(scopeFixture(), verified).implemented, 0);
});

test("delivery implementation requires exact matching review scope, leaf, ref, SHA, and evidence URL", async () => {
  const reviewUrl = `https://github.com/${repository}/issues/11#issuecomment-31`;
  const deliveryUrl = `https://github.com/${repository}/issues/11#issuecomment-32`;
  const record = deliveryRecord({ managerReviewUrl: reviewUrl });
  const otherSha = "b".repeat(40);
  const cases = [
    { review: { scope_id: "DASHBOARD-DEV-other" }, reviewLeaf: leafId, reviewSha: sha, branchSha: sha, bodyLeaf: leafId, bodySha: sha },
    { review: { leaf_id: "P01-T01-L01" }, reviewLeaf: "P01-T01-L01", reviewSha: sha, branchSha: sha, bodyLeaf: "P01-T01-L01", bodySha: sha },
    { review: { integration_ref: "integration/other" }, reviewLeaf: leafId, reviewSha: sha, branchSha: sha, bodyLeaf: leafId, bodySha: sha },
    { review: { integration_sha: otherSha }, reviewLeaf: leafId, reviewSha: otherSha, branchSha: otherSha, bodyLeaf: leafId, bodySha: otherSha },
    { record: { manager_review_evidence: deliveryUrl }, reviewLeaf: leafId, reviewSha: sha, branchSha: sha, bodyLeaf: leafId, bodySha: sha },
  ];

  for (const item of cases) {
    const review = managerReviewRecord({
      leaf_id: item.reviewLeaf,
      integration_sha: item.reviewSha,
      manager_review_evidence: reviewUrl,
      ...item.review,
    });
    const delivery = { ...record, ...item.record };
    const verified = await verifyDeliveries(
      [delivery, review],
      verificationFetcher({
        reviewBody: `MANAGER REVIEW: REVIEWED\n${item.bodyLeaf}\n${item.bodySha}`,
        branchSha: item.branchSha,
      }),
    );

    assert.equal(verified.length, 0);
    assert.equal(computeProgress(scopeFixture(), verified).implemented, 0);
  }
});

test("fetched review comment must match its exact Issue #11 comment URL and issue_url", async () => {
  const reviewUrl = `https://github.com/${repository}/issues/11#issuecomment-31`;
  const record = deliveryRecord({ managerReviewUrl: reviewUrl });
  const review = managerReviewRecord({
    leaf_id: leafId,
    manager_review_evidence: reviewUrl,
  });
  const reviewBody = `MANAGER REVIEW: REVIEWED\n${leafId}\n${sha}`;
  const cases = [
    { reviewHtmlUrl: `https://github.com/${repository}/issues/10#issuecomment-31` },
    { reviewIssueUrl: `https://api.github.com/repos/${repository}/issues/10` },
  ];

  for (const mismatch of cases) {
    const verified = await verifyDeliveries(
      [record, review],
      verificationFetcher({ reviewBody, ...mismatch }),
    );
    assert.equal(verified.length, 0);
    assert.equal(verified.warnings.length, 1);
    assert.equal(computeProgress(scopeFixture(), verified).implemented, 0);
  }
});

test("near-match review markers and leaf or SHA tokens are rejected", async () => {
  const reviewUrl = `https://github.com/${repository}/issues/11#issuecomment-31`;
  const record = deliveryRecord({ managerReviewUrl: reviewUrl });
  const review = managerReviewRecord({
    leaf_id: leafId,
    manager_review_evidence: reviewUrl,
  });
  const cases = [
    `MANAGER REVIEW\n${leafId}\n${sha}`,
    `MANAGER REVIEW: REVIEWED\n${leafId}X\n${sha}`,
    `MANAGER REVIEW: REVIEWED\n${leafId}\n${sha}b`,
  ];

  for (const reviewBody of cases) {
    const verified = await verifyDeliveries(
      [record, review],
      verificationFetcher({ reviewBody }),
    );
    assert.equal(verified.length, 0);
    assert.equal(computeProgress(scopeFixture(), verified).implemented, 0);
  }
});

function managerReviewRecord(overrides = {}) {
  return {
    type: "manager_review",
    report_id: "w01-review-33",
    timestamp_utc: new Date(now - 30_000).toISOString(),
    scope_id: "DASHBOARD-DEV-v1",
    leaf_id: "P01-T01-L01",
    status: "reviewed",
    integration_sha: sha,
    integration_ref: "integration/w01-foundation",
    manager_review_evidence: `https://github.com/${repository}/issues/11#issuecomment-33`,
    ...overrides,
  };
}

function managerReviewFetcher({ author = owner, body, branchSha = sha }) {
  return async (url) => {
    if (url.includes("/branches/")) {
      return response({ commit: { sha: branchSha } });
    }
    if (url.endsWith("/issues/comments/33")) {
      return response({
        user: { login: author },
        html_url: `https://github.com/${repository}/issues/11#issuecomment-33`,
        issue_url: `https://api.github.com/repos/${repository}/issues/11`,
        body,
      });
    }
    throw new Error(`Unexpected manager review URL: ${url}`);
  };
}

test("verified manager review clears dependencies without implementation or acceptance credit", async () => {
  const review = managerReviewRecord();
  const reviewBody = `MANAGER REVIEW: REVIEWED\n${review.leaf_id}\n${sha}`;
  const reviewCheck = await verifyManagerReviews(
    [review],
    managerReviewFetcher({ body: reviewBody }),
  );
  const verifiedReviews = reviewCheck.reviews;

  assert.equal(verifiedReviews[0].verified, true);
  assert.deepEqual(reviewCheck.errors, []);
  assert.deepEqual(reviewCheck.warnings, []);
  const queue = summarizeQueue(
    scopeFixture(),
    [review],
    null,
    null,
    verifiedReviews,
    now,
  );
  assert.equal(getTask(queue, "P01-T01-L01").status, "reviewed");
  assert.equal(getTask(queue, leafId).status, "ready");
  assert.equal(queue.counts.reviewed, 1);
  assert.equal(queue.counts.implemented, 0);
  assert.equal(queue.counts.accepted, 0);

  const progress = computeProgress(scopeFixture(), verifiedReviews);
  assert.equal(progress.implemented, 0);
  assert.equal(progress.accepted, 0);
});

test("manager review requires owner evidence, exact leaf and SHA, and current integration head", async () => {
  const review = managerReviewRecord();
  const validBody = `MANAGER REVIEW: REVIEWED\n${review.leaf_id}\n${sha}`;
  const cases = [
    { author: "contributor", body: validBody },
    { author: owner, body: `MANAGER REVIEW: REVIEWED\nP01-T09-L01\n${sha}` },
    { author: owner, body: `MANAGER REVIEW: REVIEWED\n${review.leaf_id}\n${"b".repeat(40)}` },
    { author: owner, body: validBody, branchSha: "c".repeat(40) },
  ];

  for (const invalid of cases) {
    const reviewCheck = await verifyManagerReviews(
      [review],
      managerReviewFetcher(invalid),
    );
    const verifiedReviews = reviewCheck.reviews;
    assert.notEqual(verifiedReviews[0]?.verified, true);
    const queue = summarizeQueue(
      scopeFixture(),
      [review],
      null,
      null,
      verifiedReviews,
      now,
    );
    assert.equal(getTask(queue, "P01-T01-L01").status, "planned");
    assert.equal(getTask(queue, leafId).status, "planned");
    assert.equal(queue.counts.reviewed, 0);
  }
});

function inventoryFetchers(tree, rawCalls) {
  const fetcher = async (url) => {
    if (url.includes("/git/commits/")) return response({ tree: { sha: "tree-sha" } });
    if (url.includes("/git/trees/tree-sha?recursive=1")) {
      return response({ truncated: false, tree });
    }
    throw new Error(`Unexpected GitHub URL: ${url}`);
  };
  const rawFetcher = async (url) => {
    rawCalls.push(url);
    return response(null);
  };
  return { fetcher, rawFetcher };
}

test("inventory caps tracked text fetches at 40 and marks an omitted file partial", async () => {
  const tree = Array.from({ length: 41 }, (_, index) => ({
    type: "blob",
    path: `docs/file-${String(index).padStart(2, "0")}.md`,
    size: 32,
  }));
  const rawCalls = [];
  const { fetcher, rawFetcher } = inventoryFetchers(tree, rawCalls);
  const result = await inventoryAt(sha, fetcher, rawFetcher);

  assert.equal(result.trackedFiles, 41);
  assert.equal(rawCalls.length, 40);
  assert.equal(result.complete, false);
});

test("inventory includes files at 200 KB and excludes larger files as partial", async () => {
  const tree = [
    { type: "blob", path: "docs/allowed.md", size: 200_000 },
    { type: "blob", path: "docs/too-large.md", size: 200_001 },
  ];
  const rawCalls = [];
  const { fetcher, rawFetcher } = inventoryFetchers(tree, rawCalls);
  const result = await inventoryAt(sha, fetcher, rawFetcher);

  assert.equal(rawCalls.length, 1);
  assert.match(rawCalls[0], /docs\/allowed\.md$/);
  assert.equal(result.trackedFiles, 2);
  assert.equal(result.complete, false);
});
