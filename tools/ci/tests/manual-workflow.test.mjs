// Authored only. NOT_RUN. Owner authorization is required before execution.
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const workflowPath = resolve(
  repoRoot,
  ".github/workflows/manual-tests.yml",
);
const smokeRunnerPath = resolve(repoRoot, "tests/containers/run-smoke.sh");
const flutterTestPath = resolve(repoRoot, "apps/dashboard/test");
const workflow = readFileSync(workflowPath, "utf8");
const smokeRunner = readFileSync(smokeRunnerPath, "utf8");

function sectionAfterTopLevelHeading(source, heading) {
  const escapedHeading = heading.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = source.match(
    new RegExp(
      `^${escapedHeading}:\\s*\\r?\\n([\\s\\S]*?)(?=^[A-Za-z][A-Za-z0-9_-]*:\\s*$)`,
      "m",
    ),
  );
  return match?.[1] ?? "";
}

test("manual test workflow exposes only workflow_dispatch", () => {
  const triggerBlock = sectionAfterTopLevelHeading(workflow, "on");
  const triggers = [...triggerBlock.matchAll(/^  ([A-Za-z_][\w-]*):/gm)].map(
    ([, trigger]) => trigger,
  );

  assert.deepEqual(triggers, ["workflow_dispatch"]);
  assert.doesNotMatch(triggerBlock, /^\s+(?:push|pull_request|schedule):/m);
});

test("manual inputs constrain suite choices and require one full revision", () => {
  const dispatch = sectionAfterTopLevelHeading(workflow, "on");
  const inputNames = [...dispatch.matchAll(/^      ([a-z_]+):/gm)].map(
    ([, name]) => name,
  );
  const suiteStart = dispatch.indexOf("      suite:");
  const revisionStart = dispatch.indexOf("      revision:", suiteStart + 1);
  const suiteBlock =
    suiteStart < 0 || revisionStart < 0
      ? ""
      : dispatch.slice(suiteStart, revisionStart);
  const suiteOptions = [...suiteBlock.matchAll(/^          - ([a-z]+)$/gm)].map(
    ([, option]) => option,
  );

  assert.deepEqual(inputNames, ["suite", "revision", "authorization_comment_id"]);
  assert.match(suiteBlock, /^        type: choice$/m);
  assert.match(suiteBlock, /^        required: true$/m);
  assert.deepEqual(suiteOptions, ["backend", "flutter", "all"]);
  assert.match(dispatch, /^      revision:\s*\r?\n(?: {8}.*\r?\n)*        type: string\r?\n        required: true/m);
  assert.match(dispatch, /^      authorization_comment_id:\s*\r?\n(?: {8}.*\r?\n)*        required: true/m);
  assert.doesNotMatch(dispatch, /^      (?:command|script|shell):/m);
});

test("test execution requires matching owner grant and environment approval", () => {
  assert.match(workflow, /^  authorize:\s*$/m);
  assert.match(workflow, /^  test:\s*$/m);
  assert.match(workflow, /^    needs: authorize$/m);
  assert.match(
    workflow,
    /^    if: needs\.authorize\.outputs\.authorized == 'true'$/m,
  );
  assert.match(workflow, /^      name: owner-test-authorization$/m);
  assert.match(workflow, /^          \[\[ "\$EVENT_NAME" == "workflow_dispatch" \]\]$/m);
  assert.match(workflow, /^          \[\[ "\$INPUT_REVISION" =~ \^\[0-9a-f\]\{40\}\$ \]\]$/m);
  assert.match(workflow, /^          \[\[ "\$INPUT_REVISION" == "\$EVENT_SHA" \]\]$/m);
  assert.match(workflow, /^          \[\[ "\$author" == "abedkilany" \]\]$/m);
  assert.match(workflow, /^          grep -Fqx 'AUTHORIZE TEST EXECUTION' <<<"\$body"$/m);
  assert.match(workflow, /^          grep -Fqx "scope: \$INPUT_SUITE" <<<"\$body"$/m);
  assert.match(workflow, /^          grep -Fqx "revision: \$INPUT_REVISION" <<<"\$body"$/m);
});

test("execution uses least privilege, bounded jobs, safe checkout, and the app test tree", () => {
  assert.match(workflow, /^permissions:\s*\r?\n  contents: read\r?\n  issues: read$/m);
  assert.match(workflow, /^    permissions:\s*\r?\n      contents: read$/m);
  assert.doesNotMatch(workflow, /^\s+[A-Za-z_-]+:\s*write\s*$/m);

  const timeouts = [...workflow.matchAll(/^    timeout-minutes: (\d+)$/gm)].map(
    ([, minutes]) => Number(minutes),
  );
  assert.deepEqual(timeouts, [5, 30]);
  assert.match(workflow, /^        uses: actions\/checkout@v4$/m);
  assert.match(workflow, /^          ref: \$\{\{ inputs\.revision \}\}$/m);
  assert.match(workflow, /^          persist-credentials: false$/m);
  assert.match(workflow, /^        run: python -m pytest tests$/m);
  assert.match(
    workflow,
    /^      - name: Run Flutter tests\r?\n        if: inputs\.suite == 'flutter' \|\| inputs\.suite == 'all'\r?\n        working-directory: apps\/dashboard\r?\n        shell: bash\r?\n        run: flutter test test$/m,
  );
  assert.doesNotMatch(workflow, /^\s+run: flutter test apps\/dashboard\/test$/m);
  assert.equal(existsSync(flutterTestPath), true);
});

test("T06 smoke runner rejects existing project resources before cleanup ownership", () => {
  assert.match(smokeRunner, /docker ps --all --quiet --filter "\$label"/);
  assert.match(smokeRunner, /docker volume ls --quiet --filter "\$label"/);
  assert.match(smokeRunner, /docker network ls --quiet --filter "\$label"/);
  assert.match(smokeRunner, /label=com\.docker\.compose\.project=\$project/);

  const healthyPreflight = smokeRunner.indexOf('assert_project_absent "$healthy_project"');
  const unhealthyPreflight = smokeRunner.indexOf('assert_project_absent "$unhealthy_project"');
  const healthyCleanupOwnership = smokeRunner.indexOf("healthy_attempted=1");
  const unhealthyCleanupOwnership = smokeRunner.indexOf("unhealthy_attempted=1");
  assert.ok(healthyPreflight >= 0 && healthyPreflight < healthyCleanupOwnership);
  assert.ok(unhealthyPreflight > healthyPreflight && unhealthyPreflight < unhealthyCleanupOwnership);
});
