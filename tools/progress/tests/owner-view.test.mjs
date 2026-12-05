// Authored only. NOT_RUN.
import test from "node:test";
import assert from "node:assert/strict";
import {ownerModel} from "../../../docs/progress/owner-view.js";
const now=Date.parse("2026-12-05T05:00:00Z");
const base="https://github.com/abedkilany/Dashboard/";
const state={summary:{decisions:[]},times:{issues:now},telemetry:{timestamps:{records:now,progress:now},registry:{workers:[]},records:[],queue:{tasks:[]},progress:{implemented:88,accepted:25,total:1000,phases:[{id:"P01",implemented:88,total:100}]}}};
test("owner summary separates reviewed development from acceptance",()=>{const x=ownerModel(state,now);assert.equal(x.p.implemented,88);assert.equal(x.p.accepted,25);assert.equal(x.phase.implemented,88);});
test("absence of current data never asserts no requests",()=>{const x=ownerModel({...state,times:{issues:now-3*3600000}},now);assert.equal(x.decisionCurrent,false);assert.equal(x.requests.length,0);});
test("explicit open decision is surfaced even when manager completed a task",()=>{const x=ownerModel({...state,summary:{decisions:[{number:42,title:"DEC-01 owner decision required",state:"open",html_url:base+"issues/42"}]},telemetry:{...state.telemetry,activity:{managerCheckpoint:{status:"cleared",at:now}}}},now);assert.equal(x.requests.length,1);assert.equal(x.manager.state,"done");});
test("structured request deduplicates against issue and newer resolution clears record",()=>{const r={type:"owner_request",request_id:"DEC-01",status:"open",timestamp_utc:new Date(now-1000).toISOString(),issue_number:42,evidence:base+"issues/10#issuecomment-1",summary_ar:"قرار"};const s={...state,summary:{decisions:[{number:42,title:"DEC-01",state:"open",html_url:base+"issues/42"}]},telemetry:{...state.telemetry,records:[r]}};assert.equal(ownerModel(s,now).requests.length,1);assert.equal(ownerModel({...state,telemetry:{...state.telemetry,records:[r,{...r,status:"resolved",timestamp_utc:new Date(now).toISOString()}]}},now).requests.length,0);});
test("old active worker reports are not treated as live activity",()=>{const w={worker_id:"w",status:"in_progress",task_id:"P01-T03-L01",timestamp_utc:new Date(now-3*3600000).toISOString()};const x=ownerModel({...state,telemetry:{...state.telemetry,registry:{workers:[w]}}},now);assert.equal(x.active,0);assert.equal(x.workers[0].state,"stale");});
