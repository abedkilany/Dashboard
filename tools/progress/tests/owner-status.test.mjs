// Authored only. NOT_RUN; manual owner authorization is required for execution.
import test from "node:test";
import assert from "node:assert/strict";
import {missionStatusLabel, statusLabel} from "../../../docs/progress/owner-view.js";

test("queue workflow stages have distinct Arabic labels", () => {
  assert.equal(statusLabel("registered"), "مسجلة");
  assert.equal(statusLabel("active"), "قيد التنفيذ");
  assert.equal(statusLabel("completed"), "مكتملة");
  assert.equal(statusLabel("blocked"), "متوقفة بسبب عقبة");
  assert.equal(statusLabel("pending_lead_review"), "بانتظار مراجعة المسؤول");
  assert.equal(statusLabel("owner_decision"), "تتطلب قرار المالك");
});

test("mission checkpoints distinguish lead review and owner decisions", () => {
  assert.equal(missionStatusLabel("pending_lead_review"), "بانتظار مراجعة المسؤول");
  assert.equal(missionStatusLabel("owner_decision_required"), "تحتاج قرار المالك");
});
