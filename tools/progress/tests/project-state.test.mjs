// Authored only; owner authorization required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import {validMission,validProjectReport,getProjectReport} from "../../../docs/progress/project-state.js";
const now=Date.parse("2026-12-05T05:25:53Z");
const state={sha:"a".repeat(40),summary:{rows:[]},telemetry:{progress:{total:1000,implemented:100,accepted:25,phases:[]},queue:{tasks:[]},registry:{workers:[]}}};
const report={schema_version:1,complete:true,generated_at:new Date(now).toISOString(),state};
test("fresh central report separates reviewed implementation and acceptance",()=>assert.equal(validProjectReport(report,now),true));
test("stale and incomplete snapshots are rejected",()=>{
 assert.equal(validProjectReport({...report,complete:false},now),false);
 assert.equal(validProjectReport({...report,generated_at:new Date(now-31*60000).toISOString()},now),false);
});
test("invalid weighted totals are rejected",()=>{
 assert.equal(validProjectReport({...report,state:{...state,telemetry:{...state.telemetry,progress:{...state.telemetry.progress,accepted:110}}}},now),false);
});
const mission={id:"W01-FINAL",activated_at:new Date(now-60000).toISOString(),checkpoint_status:"active",at:new Date(now-1000).toISOString(),evidence:"https://github.com/abedkilany/Dashboard/issues/10#issuecomment-42",registered:2,delivered:1,tasks:[{id:"W01F-W1",status:"reviewed",worker_id:"worker-one",at:new Date(now-1000).toISOString(),evidence:"https://github.com/abedkilany/Dashboard/issues/10#issuecomment-43"},{id:"W01F-W2",status:"in_progress",worker_id:"worker-two",at:new Date(now-1000).toISOString()}],blockers:["waiting for final integration"],integration_ref:"integration/w01-final",integration_sha:"b".repeat(40),fresh:true};
test("mission telemetry is optional for older central reports",()=>{
 assert.equal(validMission(undefined),true);
 assert.equal(validProjectReport(report,now),true);
});
test("valid mission state validates task counts, freshness, and safe evidence",()=>{
 assert.equal(validMission(mission),true);
 assert.equal(validProjectReport({...report,state:{...state,telemetry:{...state.telemetry,activity:{mission}}}},now),true);
 assert.equal(validMission({...mission,delivered:3}),false);
 assert.equal(validMission({...mission,tasks:[mission.tasks[0]]}),false);
 assert.equal(validMission({...mission,evidence:"https://example.com/issues/10#issuecomment-42"}),false);
 assert.equal(validMission({...mission,fresh:"yes"}),false);
});
test("browser reads only the centrally published state",async()=>{
 const calls=[],config={schema_version:1,mission_id:"W01",mission_leaf_ids:["P01-T03-L01"],registry_issue:10,manager_issue:11,preview_pr:9,integration_pr:21,report_branch:"reports/custom-metadata"};
 const result=await getProjectReport(async url=>{calls.push(url);return {ok:true,json:async()=>url.includes("reporting-sources.json")?config:report}},()=>now);
 assert.equal(result,state);assert.equal(calls.length,2);assert.match(calls[0],/reporting-sources\.json/);assert.match(calls[1],/refs\/heads\/reports\/custom-metadata\/project-state\.json/);
});
