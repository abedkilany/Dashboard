// Authored only. NOT_RUN. Owner authorization is required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import {activityFromComments,parseRecords,summarizeRegistry} from "../../../docs/progress/telemetry.js";

const workerId="/root/p01_t03_flutter";
const sha="a".repeat(40);
const owner="abedkilany";
const commentUrl=id=>`https://github.com/abedkilany/Dashboard/issues/10#issuecomment-${id}`;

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
    {id:8,body:"## W01 manager checkpoint — refreshed\n\n**Manager active:** `P01-T09-L01` (10 pts), pending dependency closure."},
    {id:3,body:"## W01 manager checkpoint — kickoff dispatched\n\n**Manager active:** P01-T08-L01 (11 pts), taking over the preview review."},
    {id:5,body:"## Worker checkpoint — P01-T07-L01\n\nNext step: manager may start P01-T09-L01 after dependencies clear."}
  ];

  assert.equal(activityFromComments(comments).currentTaskId,"P01-T09-L01");
});

test("manager task is not inferred from a worker next-step mention",()=>{
  const comments=[
    {id:1,body:"## Worker checkpoint — P01-T07-L01\n\nNext step: manager may start P01-T09-L01 after dependencies clear."}
  ];

  assert.equal(activityFromComments(comments).currentTaskId,null);
});
