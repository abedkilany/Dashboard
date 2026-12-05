// Authored only. NOT_RUN. Owner authorization is required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import {activityFromComments,parseRecords,summarizeRegistry} from "../../../docs/progress/telemetry.js";

const workerId="/root/p01_t03_flutter";
const sha="a".repeat(40);
const owner="abedkilany";
const now=Date.parse("2026-12-04T23:00:00Z");
const commentUrl=id=>`https://github.com/abedkilany/Dashboard/issues/10#issuecomment-${id}`;
const managerCommentUrl=id=>`https://github.com/abedkilany/Dashboard/issues/11#issuecomment-${id}`;

function workerEvent({id,worker=workerId,task,status,time}){
  const record={schema_version:"1.0",type:"worker",report_id:id,timestamp_utc:time,worker_id:worker,task_id:task,status,assigned_at_utc:time,delivered_at_utc:null,head_sha:sha,next_step:"Continue the assigned task."};
  return {id:Number(id.slice(-3)),user:{login:owner},html_url:commentUrl(id.slice(-3)),body:`~~~dashboard-report\n${JSON.stringify(record)}\n~~~`};
}

test("latest worker status wins per canonical ID while separate task records remain",()=>{
  const parsed=parseRecords([
    workerEvent({id:"event-101",task:"P01-T03-L01",status:"assigned",time:"2026-12-04T21:00:00Z"}),
    workerEvent({id:"event-102",worker:"/root/p01_t04_fastapi",task:"P01-T04-L01",status:"in_progress",time:"2026-12-04T21:05:00Z"}),
    workerEvent({id:"event-103",task:"P01-T07-L01",status:"assigned",time:"2026-12-04T21:10:00Z"}),
    workerEvent({id:"event-104",task:"P01-T07-L01",status:"delivered",time:"2026-12-04T21:15:00Z"})
  ]);
  const registry=summarizeRegistry(parsed);

  assert.equal(registry.workers.length,2);
  assert.deepEqual(registry.workers.find(r=>r.worker_id===workerId),parsed[3]);
  assert.equal(registry.workers.find(r=>r.worker_id==="/root/p01_t04_fastapi").status,"in_progress");
  assert.equal(registry.taskWorkers.length,3);
  assert.equal(registry.taskWorkers.find(r=>r.task_id==="P01-T03-L01").status,"assigned");
  assert.equal(registry.taskWorkers.find(r=>r.task_id==="P01-T04-L01").status,"in_progress");
  assert.equal(registry.taskWorkers.find(r=>r.task_id==="P01-T07-L01").status,"delivered");
});

test("latest explicit Manager active leaf is extracted from W01 checkpoint comments",()=>{
  const comments=[
    {id:8,user:{login:owner},html_url:managerCommentUrl(8),created_at:new Date(now-60_000).toISOString(),body:"## W01 manager checkpoint — refreshed\n\n**Manager active:** `P01-T09-L01` (10 pts), pending dependency closure."},
    {id:3,user:{login:owner},html_url:managerCommentUrl(3),created_at:new Date(now-120_000).toISOString(),body:"## W01 manager checkpoint — kickoff dispatched\n\n**Manager active:** P01-T08-L01 (11 pts), taking over the preview review."},
    {id:5,user:{login:owner},html_url:managerCommentUrl(5),created_at:new Date(now-30_000).toISOString(),body:"## Worker checkpoint — P01-T07-L01\n\nNext step: manager may start P01-T09-L01 after dependencies clear."}
  ];

  const activity=activityFromComments(comments,now);
  assert.equal(activity.currentTaskId,"P01-T09-L01");
  assert.deepEqual(activity.managerCheckpoint,{task_id:"P01-T09-L01",status:"active",at:now-60_000,url:managerCommentUrl(8)});
});

test("manager task is not inferred from a worker next-step mention",()=>{
  const comments=[
    {id:1,user:{login:owner},html_url:managerCommentUrl(1),created_at:new Date(now).toISOString(),body:"## Worker checkpoint — P01-T07-L01\n\nNext step: manager may start P01-T09-L01 after dependencies clear."}
  ];

  assert.equal(activityFromComments(comments,now).currentTaskId,null);
});

test("explicit none clears the active task and stale checkpoints expire",()=>{
  const cleared=activityFromComments([
    {id:1,user:{login:owner},html_url:managerCommentUrl(1),created_at:new Date(now-60_000).toISOString(),body:"## W01 manager checkpoint\n\nManager active: P01-T08-L01"},
    {id:2,user:{login:owner},html_url:managerCommentUrl(2),created_at:new Date(now).toISOString(),body:"## W01 manager checkpoint\n\nManager active: none"},
  ],now);
  assert.equal(cleared.currentTaskId,null);
  assert.deepEqual(cleared.managerCheckpoint,{task_id:null,status:"cleared",at:now,url:managerCommentUrl(2)});

  const expired=activityFromComments([
    {id:3,user:{login:owner},html_url:managerCommentUrl(3),created_at:new Date(now-120*60_000-1).toISOString(),body:"## W01 manager checkpoint\n\nManager active: P01-T08-L01"},
  ],now);
  assert.equal(expired.currentTaskId,null);
  assert.deepEqual(expired.managerCheckpoint,{task_id:null,status:"expired",at:now-120*60_000-1,url:managerCommentUrl(3)});
});

test("parses owner-authored manager_review structured records as independent events",()=>{
  const record={schema_version:"1.0",type:"manager_review",report_id:"review-101",timestamp_utc:"2026-12-04T22:59:00Z",scope_id:"DASHBOARD-DEV-v1",leaf_id:"P01-T03-L01",status:"reviewed",integration_sha:sha,integration_ref:"integration/w01-foundation",manager_review_evidence:managerCommentUrl(101)};
  const comment={id:101,user:{login:owner},html_url:commentUrl(101),body:`~~~dashboard-report\n${JSON.stringify(record)}\n~~~`};
  const parsed=parseRecords([comment]);
  assert.equal(parsed.length,1);
  assert.deepEqual(parsed[0],{...record,evidence:commentUrl(101)});
  assert.deepEqual(parseRecords([{...comment,user:{login:"contributor"}}]),[]);
});
