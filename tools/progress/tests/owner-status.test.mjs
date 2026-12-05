// Authored only. NOT_RUN; manual owner authorization is required for execution.
import test from "node:test";
import assert from "node:assert/strict";
import {missionStatusLabel, statusLabel, ownerModel} from "../../../docs/progress/owner-view.js";
import {parseOwnerRequests} from "../../../docs/progress/report-records.js";
import {mergeRequests} from "../../../docs/progress/owner-inbox.js";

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

const comment=(record,{login="abedkilany",issue=10,id=1}={})=>({
  user:{login},html_url:`https://github.com/abedkilany/Dashboard/issues/${issue}#issuecomment-${id}`,
  body:"~~~dashboard-report\n"+JSON.stringify(record)+"\n~~~"
});
const request=(status,stamp)=>({schema_version:"1.0",type:"owner_request",request_id:"DEC-1",
  status,timestamp_utc:stamp,summary_ar:"قرار مطلوب"});

test("minimal parser keeps the latest owner decision record and ignores other data", () => {
  const rows=parseOwnerRequests([
    comment(request("open","2026-12-05T10:00:00Z")),
    comment(request("resolved","2026-12-05T11:00:00Z"),{id:2}),
    comment({...request("open","2026-12-05T12:00:00Z"),type:"worker",request_id:"W2"},{id:3}),
    comment(request("open","2026-12-05T13:00:00Z"),{login:"untrusted",id:4})
  ]);
  assert.equal(rows.length,1);
  assert.equal(rows[0].status,"resolved");
});

test("decision inbox still surfaces an open request from the minimal parser", () => {
  const rows=parseOwnerRequests([comment(request("open","2026-12-05T10:00:00Z"))]);
  const alerts=mergeRequests([],rows);
  assert.equal(alerts.length,1);
  assert.equal(alerts[0].title,"قرار مطلوب");
});

test("decision parser rejects malformed and external comment evidence", () => {
  const external={...comment(request("open","2026-12-05T10:00:00Z"),{id:5}),
    html_url:"https://example.com/issues/10#issuecomment-5"};
  const malformed=comment(request("open","not-a-timestamp"),{id:6});
  assert.deepEqual(parseOwnerRequests([external,malformed]),[]);
});

 test("active phase comes from central mission route, not P01",()=>{
 const s={telemetry:{progress:{phases:[{id:"P01",total:100,implemented:100},{id:"P02",total:130,implemented:75}]},activity:{mission:{id:"W02",active_phase_ids:["P02","P07"]}},queue:{tasks:[{id:"P01-T01",phase_id:"P01"},{id:"P02-T01",phase_id:"P02"},{id:"P07-T01",phase_id:"P07"}]}}};
 const m=ownerModel(s);assert.equal(m.phase.id,"P02");assert.deepEqual(m.tasks.map(x=>x.id),["P02-T01","P07-T01"]);
 });
