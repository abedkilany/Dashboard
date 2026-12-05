// Authored only; owner authorization required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import {validProjectReport,getProjectReport} from "../../../docs/progress/project-state.js";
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
test("browser reads only the centrally published state",async()=>{
 const calls=[];const result=await getProjectReport(async url=>{calls.push(url);return {ok:true,json:async()=>report}},()=>now);
 assert.equal(result,state);assert.equal(calls.length,1);assert.match(calls[0],/project-state\.json/);
});
