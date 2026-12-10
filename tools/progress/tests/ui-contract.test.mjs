// Authored only. NOT_RUN. Owner authorization is required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const ui = readFileSync(new URL("../../../docs/progress/ui.js", import.meta.url), "utf8");
const inbox = readFileSync(new URL("../../../docs/progress/owner-inbox.js", import.meta.url), "utf8");
const core = readFileSync(new URL("../../../docs/progress/core.js", import.meta.url), "utf8");
const index = readFileSync(new URL("../../../docs/progress/index.html", import.meta.url), "utf8");
const ownerView = readFileSync(new URL("../../../docs/progress/owner-view.js", import.meta.url), "utf8");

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
  assert.match(ui, /byId\("worker-count"\)\.textContent=activeWorkers\.length\+" reported active"/);
  assert.match(ui, /reports\.slots\.filter\(w=>w&&\/Delivered\|Manager reviewed\/i\.test\(w\.status\)\)\.length\+" reported"/);
  assert.doesNotMatch(ui, /\/3/);
  assert.match(ownerView, /o\.active\+" نشط"/);
  assert.doesNotMatch(ownerView, /\/ 3/);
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

test("browser reads central project state and keeps decision fallback separate", () => {
  assert.match(ui, /getProjectReport\(\)/);
  assert.match(ui, /collectOwnerInbox\(inboxState\)/);
  assert.doesNotMatch(ui, /collectTelemetry|inventoryAt|verifyDeliveries|refreshPartial/);
  assert.doesNotMatch(core, /export\s+async\s+function\s+(?:collect|refreshPartial)/);
  assert.match(inbox, /getPages\(API\+"\/issues\?state=open/);
  assert.match(inbox, /getPages\(API\+"\/issues\/"\+sources\.registry_issue\+"\/comments/);
  assert.doesNotMatch(inbox, /\/git\/trees|\/pulls\/|\/commits\//);
});

test("inline snapshot is labeled stale until the central report refreshes", () => {
  assert.match(index, /id="snapshot-warning"[^>]*role="status"/);
  assert.match(index, /Previous cached snapshot · not current · waiting for central refresh/);
  assert.match(ui, /hasFreshCentralReport=false/);
  assert.match(ui, /const next=await getProjectReport\(\);hasFreshCentralReport=true/);
  assert.match(ui, /catch\(e\)\{hasFreshCentralReport=false/);
  assert.match(ui, /hasFreshCentralReport&&last\.source==="Central GitHub report"/);
  assert.match(ui, /banner\.hidden=freshCentral/);
  assert.match(ui, /تعذر تحديث التقرير المركزي؛ المعروض آخر لقطة محفوظة/);
});

test("Arabic owner view exposes mission status and recorded-task ratio separately", () => {
  assert.match(ui, /project-state\.js\?v=4\.3/);
  assert.match(ui, /owner-view\.js\?v=4\.5/);
  assert.match(index, /ui\.js\?v=4\.4/);
  const sectionOrder = [
    index.indexOf('id="owner-requests"'),
    index.indexOf('id="owner-wave-label"'),
    index.indexOf('id="owner-mission-section"'),
    index.indexOf('id="owner-manager-tile"'),
    index.indexOf('id="owner-blocker-section"'),
    index.indexOf('id="owner-tasks"'),
  ];
  assert.ok(sectionOrder.every((position, i) => position >= 0 && (i === 0 || position > sectionOrder[i - 1])));
  assert.match(index, /لوحة إدارة المشروع · V4\.3\.1/);
  assert.match(index, /id="owner-mission-title"/);
  assert.match(index, /id="owner-mission-count"/);
  assert.match(index, /id="owner-mission-bar"/);
  assert.match(index, /id="owner-mission-note"/);
  assert.match(index, /id="owner-mission-tasks"/);
  assert.doesNotMatch(index, /class="mission-status-panel"/);
  assert.match(index, /html\[dir=rtl\] body\{font-family:system-ui,-apple-system,"Segoe UI",Tahoma,Arial,sans-serif;line-height:1\.65\}/);
  assert.match(index, /main\{max-width:1040px;padding:18px 16px 48px\}/);
  assert.match(index, /h1\{font-size:clamp\(27px,5vw,40px\);letter-spacing:0\}/);
  assert.match(index, /h2\{font-size:20px;margin:0 0 9px\}/);
  assert.match(index, /\.owner-section\{padding:17px;margin:14px 0;border:1px solid var\(--border\);border-radius:16px;background:var\(--panel\)\}/);
  assert.match(index, /\.owner-progress-grid,\.worker-grid\{display:grid;grid-template-columns:repeat\(3,minmax\(0,1fr\)\);gap:10px;margin:9px 0\}/);
  assert.match(index, /@media\(max-width:680px\)\{\.owner-progress-grid\{grid-template-columns:repeat\(2,minmax\(0,1fr\)\)\}\.owner-progress-grid \.acceptance\{grid-column:1\/-1\}\.worker-grid\{grid-template-columns:1fr\}/);
  assert.match(ownerView, /missionModel\(t\.activity\?\.mission,now\)/);
  assert.match(ownerView, /integrated_pending_review:"متكاملة، بانتظار المراجعة"/);
  assert.match(ownerView, /integrated_pending_final_review:"متكاملة، بانتظار المراجعة النهائية"/);
  assert.match(ownerView, /integration_foundation:"التكامل والأساس"/);
  assert.match(ownerView, /progress_dashboard:"لوحة التقدم"/);
  assert.match(ownerView, /acceptance_readiness:"جاهزية القبول"/);
  assert.match(ownerView, /\["delivered","reviewed","completed"\]/);
  assert.match(ownerView, /completed:"مكتملة"/);
  assert.match(ownerView, /\["accepted","implemented","completed","done"\]/);
  assert.match(ownerView, /put\("owner-mission-count",mission\?mission\.delivered\+" \/ "\+mission\.registered/);
  assert.match(ownerView, /mission\.reportedDelivered!==mission\.delivered/);
  assert.match(ownerView, /روابط أدلة المدير/);
});
