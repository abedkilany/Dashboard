// Authored only. NOT_RUN. Owner authorization is required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const ui = readFileSync(new URL("../../../docs/progress/ui.js", import.meta.url), "utf8");

test("renders untrusted labels as text and restricts repository links", () => {
  assert.match(ui, /function element\(tag,text,cls\)\{[^}]*if\(text!=null\)e\.textContent=text/);

  const linkBody = ui.match(/function link\(text,url\)\{([^}]+)\}/)?.[1];
  assert.ok(linkBody, "the shared link helper is present");
  assert.match(linkBody, /if\(!url\|\|!url\.startsWith\("https:\/\/github\.com\/abedkilany\/Dashboard\/"\)\)return element\("span",text\)/);
  assert.match(linkBody, /a\.href=url/);
});

test("counts only fresh assigned and in-progress reports as active", () => {
  assert.match(
    ui,
    /filter\(w=>\["assigned","in_progress"\]\.includes\(w\.status\)&&reportIsFresh\(w\.timestamp_utc,now\)\)/,
  );
  assert.match(ui, /byId\("worker-count"\)\.textContent=activeWorkers\.length\+"\/3 reported active"/);
});

test("marks worker and task reports older than 120 minutes visibly stale", () => {
  assert.match(ui, /const workerStaleAfter=120\*60\*1000/);
  assert.match(ui, /return age!=null&&age>workerStaleAfter/);
  assert.match(ui, /STALE \(>120m\)/);
  assert.match(ui, /x\.worker_stale===true\|\|reportIsStale\(x\.report_time,now\)/);
  assert.match(ui, /const stale=reportIsStale\(w\.timestamp_utc,now\)/);
});

test("shows a manager task only for an active matching checkpoint", () => {
  assert.match(
    ui,
    /validTaskId\(activity\.currentTaskId\)&&checkpoint\?\.status==="active"&&checkpoint\.task_id===activity\.currentTaskId&&queue\.manager_task_id===activity\.currentTaskId\?activity\.currentTaskId:null/,
  );
  assert.match(
    ui,
    /validTaskId\(activity\.currentTaskId\)&&manager\?\.status==="active"&&manager\.task_id===activity\.currentTaskId&&t\.queue\?\.manager_task_id===activity\.currentTaskId/,
  );
  assert.match(ui, /checkpoint\.status==="expired"\|\|checkpoint\.status==="cleared"/);
  assert.match(ui, /No current manager task/);
  assert.match(
    ui,
    /byId\("current-task"\)\.replaceChildren\(element\("span","No current manager task reported","muted"\)\)/,
  );
  assert.match(
    ui,
    /else byId\("current-task"\)\.replaceChildren\(element\("span","No current manager task reported","muted"\)\)/,
  );
});
