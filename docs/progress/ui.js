import {formatBytes,freshness,UNAVAILABLE} from "./core.js";
import {getProjectReport} from "./project-state.js?v=4.5.0";
import {renderOwner,renderOwnerInbox} from "./owner-view.js?v=4.5.0";
import {collectOwnerInbox} from "./owner-inbox.js?v=4.1";
const byId=id=>document.getElementById(id);
let last=JSON.parse(byId("initial-data").textContent),busy=false;
const cacheKey="dashboard-progress-v433-routing";
let liveCentral=false;
let inboxState=null,inboxBusy=false;
const inboxKey="dashboard-owner-inbox-v1";
try{inboxState=JSON.parse(localStorage.getItem(inboxKey)||"null");}catch{}
function renderOwnerPage(){renderOwner({...last,ownerInbox:inboxState,liveCentral});}
async function refreshInbox(){if(inboxBusy)return;inboxBusy=true;try{inboxState=await collectOwnerInbox(inboxState);try{localStorage.setItem(inboxKey,JSON.stringify(inboxState));}catch{}renderOwnerInbox(inboxState);}finally{inboxBusy=false;}}
try{const cached=JSON.parse(localStorage.getItem(cacheKey)||"null");if(cached&&cached.fetchedAt>last.fetchedAt)last=cached;}catch{}
function element(tag,text,cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e;}
function link(text,url){if(!url||!url.startsWith("https://github.com/abedkilany/Dashboard/"))return element("span",text);const a=element("a",text);a.href=url;return a;}
function row(label,value,url,cls){const r=element("div",null,"row"),d=element("div");d.append(link(label,url));r.append(d,element("span",value,cls));return r;}
function metric(label,value){const d=element("div",null,"metric");d.append(element("small",label),element("strong",String(value??"Not available")));return d;}
function when(t){return t?new Date(t).toLocaleString():"Unknown";}
function displayTime(t){return t?when(t):"Not fetched";}
const workerStaleAfter=120*60*1000;
function reportAge(t,now=Date.now()){
 const parsed=Date.parse(t);
 return Number.isFinite(parsed)?now-parsed:null;
}
function reportIsStale(t,now=Date.now()){
 const age=reportAge(t,now);
 return age!=null&&age>workerStaleAfter;
}
function reportIsFresh(t,now=Date.now()){
 const age=reportAge(t,now);
 return age!=null&&age>=0&&age<=workerStaleAfter;
}
function withReportAge(status,time,stale=reportIsStale(time)){
 return stale?"STALE (>120m) · "+status+" · "+when(time):status+" · "+when(time);
}
const QUEUE_STATUS={completed:"مكتملة",pending_lead_review:"بانتظار مراجعة المسؤول",owner_decision:"تحتاج قرار المالك",registered:"مسجلة",active:"قيد التنفيذ",blocked:"متوقفة بسبب عقبة",ready:"جاهزة للتنفيذ",planned:"بانتظار التبعيات",stale:"تقرير قديم"};
const queueStatus=x=>QUEUE_STATUS[x.stage||x.status]||"حالة بحاجة إلى تحديث";
function validTaskId(value){return typeof value==="string"&&/^P\d{2}-T\d{2}-L\d{2}$/.test(value);}
function render(s){
 const {summary,inventory,reports}=s;byId("phase-count").textContent=summary.completed+"/"+summary.total;byId("phase-bar").style.width=(summary.completed/summary.total*100)+"%";const delivered=summary.rows.filter(x=>["Closed completed","completed","pending_lead_review","implemented"].includes(x.status)).length;byId("delivery-count").textContent=delivered+"/"+summary.total;byId("delivery-bar").style.width=(delivered/summary.total*100)+"%";byId("phase-note").textContent=summary.completed+" completed issue(s); "+(delivered-summary.completed)+" delivered and awaiting lead review. These are phase parent counts, not weighted project progress.";byId("worker-count").textContent=reports.slots.filter(w=>w&&/Delivered|Manager reviewed/i.test(w.status)).length+"/3";
 byId("decision-list").replaceChildren(...summary.decisions.map(i=>row(i.title,"Open",i.html_url,"warn")));byId("decisions").hidden=!summary.decisions.length;
 byId("current-task").replaceChildren(element("span","No current manager task reported","muted"));
 const m=reports.manager;byId("manager").replaceChildren(element("strong","Manager"),m?link(m.text+" · "+when(m.time),m.url):element("span","No current checkpoint","warn"));
 byId("workers").replaceChildren(...reports.slots.map((w,i)=>row("Worker "+String(i+1).padStart(2,"0"),w?w.status+" · "+when(w.time):"No report",w?.url,w?.status==="Blocked"?"warn":w?"good":"muted")));
 const noSource=inventory?.sourceFiles===0;const values=[["Tracked files",inventory?.files],["Source files*",inventory?.sourceFiles],["Tracked text lines*",inventory?.textLines],["Tracked bytes",inventory?formatBytes(inventory.bytes):null],["Source lines",noSource?0:null],["Functions / classes",noSource?"0 / 0":null],["Test files",inventory?.testFiles],["Open issues",summary.openIssues],["Open PRs",summary.openPRs],["Tests in preview",s.telemetry?.preview?.tests!=null?String(s.telemetry.preview.tests)+" static declarations":null],["Coverage",null]];
 byId("metrics").replaceChildren(...values.map(([a,b])=>metric(a,b)));
 byId("tasks").replaceChildren(...summary.rows.map(r=>row(r.id+" · "+r.name,r.status==="Open"&&reports.delivered&&summary.active?.html_url===r.url?"Delivered · review pending":r.status,r.url,r.status==="Closed completed"?"good":r.status==="Open"?"warn":"muted")));
 byId("sha").textContent=s.sha.slice(0,12);byId("sha").href="https://github.com/abedkilany/Dashboard/commit/"+encodeURIComponent(s.sha);
 byId("group-times").textContent="Issues: "+displayTime(s.times?.issues)+" · Inventory: "+displayTime(s.times?.inventory)+" · Reports: "+displayTime(s.times?.reports);byId("types").textContent=inventory?Object.entries(inventory.byType).sort().map(([a,b])=>a+": "+b).join(" · "):UNAVAILABLE;
}


function fmtPercent(n,d){return Number.isFinite(n)&&Number.isFinite(d)&&d>0?(100*n/d).toFixed(1)+"%":"Not available";}
function duration(ms){if(!Number.isFinite(ms)||ms<0)return "Not available";const m=Math.floor(ms/60000);return m>=60?Math.floor(m/60)+"h "+m%60+"m":m+"m";}
function stat(label,value){return metric(label,value==null?null:value);}
function inventoryPanel(id,x){
 const root=byId(id);if(!x){root.replaceChildren(element("p","Inventory not collected","muted"));return;}
 const complete=x.complete===true, count=(n)=>n==null?"Not available":complete?String(n):String(n)+" observed";
 const values=[["Tracked files",x.trackedFiles],["Source files",x.classification?.source],["Test files",x.classification?.test],["Documentation",x.classification?.documentation],["Generated / vendor",(x.classification?.generated??0)+" / "+(x.classification?.vendor??0)],["Size",formatBytes(x.trackedBytes)],["Physical text lines",count(x.physical)],["Source code lines*",count(x.sourceLines)],["Function declarations*",count(x.functions)],["Class declarations*",count(x.classes)],["Python API route declarations*",count(x.endpoints)],["Test declarations*",count(x.tests)]];
 root.replaceChildren(...values.map(([a,b])=>stat(a,b)));
 const note=byId(id+"-note");note.replaceChildren(element("span",(complete?"Complete within supported text inventory":"Partial inventory")+" · SHA "),link(String(x.sha||"").slice(0,12),"https://github.com/abedkilany/Dashboard/commit/"+x.sha),element("span"," · "+when(x.observedAt)+(x.unsupportedSource?" · "+x.unsupportedSource+" unsupported source files":"")));
}
function renderTelemetry(t){
 if(!t)return;const p=t.progress;const now=Date.now(),staleLimit=120*60*1000;
 const sources=["scope","main","preview","records","activity","flutterRelease","progress"];
 const states=sources.map(k=>k+" "+freshness(t.timestamps?.[k],now,staleLimit).toLowerCase());
 const stale=sources.some(k=>freshness(t.timestamps?.[k],now,staleLimit)==="Stale");
 byId("telemetry-health").textContent=(t.errors?.length?"Partial · "+t.errors.join(" / "):"Telemetry snapshot")+" · "+states.join(" · ")+" · "+when(t.observedAt);
 byId("telemetry-health").className=t.errors?.length||stale?"warn":"muted";
 if(p){byId("weighted-dev").textContent=fmtPercent(p.implemented,p.total);byId("weighted-accept").textContent=fmtPercent(p.accepted,p.total);
 byId("weighted-dev-points").textContent=p.implemented+" / "+p.total+" reviewed points";byId("weighted-accept-points").textContent=p.accepted+" / "+p.total+" accepted points";
 byId("weighted-dev-fill").style.width=100*p.implemented/p.total+"%";byId("weighted-accept-fill").style.width=100*p.accepted/p.total+"%";
 byId("scope-label").textContent=p.scopeId+" · "+p.leafCount+" tasks · "+p.total+" points";
 byId("test-authoring").textContent=p.testApplicabilityUnknown?"Applicability pending on "+p.testApplicabilityUnknown+" tasks":fmtPercent(p.testReviewed,p.testApplicable);
 byId("roadmap-rows").replaceChildren(...p.phases.map(x=>row(x.id+" · "+x.name,x.implemented+"/"+x.total+" pts · "+fmtPercent(x.implemented,x.total),"https://github.com/abedkilany/Dashboard/blob/main/docs/roadmap/scope-v1.json",x.implemented===x.total?"good":"muted")));
 }
 inventoryPanel("main-telemetry",t.main);inventoryPanel("preview-telemetry",t.preview);if(byId("integration-telemetry"))inventoryPanel("integration-telemetry",t.integration);
 const reg=t.registry||{};const activeWorkers=(reg.workers||[]).filter(w=>["assigned","in_progress"].includes(w.status)&&reportIsFresh(w.timestamp_utc,now));
 byId("worker-count").textContent=activeWorkers.length+"/3 reported active";
 byId("workers").replaceChildren(...(reg.workers||[]).map(w=>{const stale=reportIsStale(w.timestamp_utc,now);return row(w.worker_id,w.task_id+" · "+withReportAge(w.status,w.timestamp_utc,stale),w.evidence,stale||w.status==="blocked"?"warn":activeWorkers.includes(w)?"good":"muted")}));
 if(!(reg.workers||[]).length)byId("workers").replaceChildren(element("p","No structured worker reports","muted"));
 const queue=t.queue;
 if(queue){
  const activity=t.activity||{},checkpoint=activity.managerCheckpoint;
  const activeTaskId=validTaskId(activity.currentTaskId)&&checkpoint?.status==="active"&&checkpoint.task_id===activity.currentTaskId&&queue.manager_task_id===activity.currentTaskId?activity.currentTaskId:null;
  const current=activeTaskId&&(queue.tasks||[]).find(x=>x.id===activeTaskId);
  if(activity.mission){const m=activity.mission,phases=(m.active_phase_ids||[]).join(", "),label=QUEUE_STATUS[m.status]||"حالة بحاجة إلى تحديث";byId("current-task").replaceChildren(link("Mission "+m.id+" · "+label+(phases?" · "+phases:""),"https://github.com/abedkilany/Dashboard/issues/"+m.parent_issue));}
  else if(current)byId("current-task").replaceChildren(link("Manager active · "+current.id+" — "+current.phase_name,"https://github.com/abedkilany/Dashboard/issues/11"));
  else if(checkpoint&&(checkpoint.status==="expired"||checkpoint.status==="cleared"))byId("current-task").replaceChildren(element("span","No current manager task · last checkpoint "+checkpoint.status+" · "+when(checkpoint.at),"muted"));
  else byId("current-task").replaceChildren(element("span","No current manager task reported","muted"));
  const c=queue.counts;byId("queue-summary").textContent=`${c.active} قيد التنفيذ · ${c.registered} مسجلة · ${c.pending_lead_review} بانتظار مراجعة المسؤول · ${c.blocked} متوقفة · ${c.owner_decision} قرار مالك · ${c.completed} مكتملة · ${queue.scope_id}`;
  const mission=activity.mission, leafIds=mission?.active_leaf_ids||[], phaseIds=mission?.active_phase_ids||[];
  const visible=queue.tasks.filter(x=>leafIds.length?leafIds.includes(x.id):phaseIds.includes(x.phase_id));
  byId("task-queue").replaceChildren(...visible.map(x=>{const stage=x.stage||x.status,stale=x.worker_stale===true||reportIsStale(x.report_time,now);return row(x.id+" · "+x.points+" pts",(stale?"STALE (>120m) · ":"")+queueStatus(x)+(x.unmet_dependencies.length?" · waits for "+x.unmet_dependencies.join(", "):"")+(x.worker_ids?.length?" · "+x.worker_ids.join(", "):"")+(stale&&x.report_time?" · "+when(x.report_time):""),x.report_url,stale||["blocked","owner_decision","pending_lead_review"].includes(stage)?"warn":stage==="completed"?"good":stage==="active"?"warn":"muted")}));
 }
 const manager=t.activity?.managerCheckpoint;
 const activity=t.activity||{};const managerIsCurrent=validTaskId(activity.currentTaskId)&&manager?.status==="active"&&manager.task_id===activity.currentTaskId&&t.queue?.manager_task_id===activity.currentTaskId;
 if(manager)byId("manager").replaceChildren(element("strong",managerIsCurrent?"Manager checkpoint":"Last manager checkpoint"),link((manager.task_id||"No task")+" · "+(manager.status||"status unavailable")+" · "+when(manager.at),manager.url));
 byId("execution-stats").replaceChildren(...[["Authored declarations (main)",t.main?.tests],["Authored declarations (preview)",t.preview?.tests],["Reported test runs",reg.runReports],["Verified executed",reg.verifiedExecuted],["Verified passed",reg.verifiedPassed],["Verified failed",reg.verifiedFailed]].map(([a,b])=>stat(a,b)));
 byId("sdk-list").replaceChildren(...(reg.sdk||[]).map(x=>row(x.tool,(x.installed||x.availability||"Unknown")+(x.latest_reported?" · latest reported "+x.latest_reported:"")+" · "+when(x.timestamp_utc),x.source||x.evidence,x.availability==="UNAVAILABLE"?"warn":"muted")));
 if(t.flutterRelease){const rel=t.flutterRelease;const node=row("Official stable release metadata",rel.flutter+(rel.dart?" · Dart "+rel.dart:"")+" · "+when(rel.observedAt));byId("sdk-list").prepend(node);const info=element("a","Official Flutter release metadata");info.href="https://storage.googleapis.com/flutter_infra_release/releases/releases_linux.json";byId("sdk-list").append(info);}
 byId("debt-list").replaceChildren(...(reg.debts||[]).map(x=>row(x.debt_id+" · "+x.summary,x.status,x.source||x.evidence,x.status==="open"?"warn":"good")));
 byId("incident-list").replaceChildren(...(reg.incidents||[]).map(x=>row(x.incident_id+" · "+x.summary,x.status,x.source||x.evidence)));
 if(!(reg.incidents||[]).length)byId("incident-list").append(element("p","No structured incident records reported","muted"));
 const a=t.activity;const managerDisplay=managerIsCurrent?a.currentTaskId:manager?.status==="expired"?"No current task · last manager task expired":manager?.status==="cleared"?"No current manager task · checkpoint cleared":"No current manager task reported";
 byId("activity-list").replaceChildren(row("Current manager task",managerDisplay,manager?.url),...(reg.workerEvents||[]).map(w=>{const stale=reportIsStale(w.timestamp_utc,now);return row(w.task_id+" · "+w.worker_id,withReportAge(String(w.status),w.timestamp_utc,stale)+(Number.isFinite(Date.parse(w.assigned_at_utc))&&Number.isFinite(Date.parse(w.delivered_at_utc))?" · "+duration(Date.parse(w.delivered_at_utc)-Date.parse(w.assigned_at_utc))+" elapsed":""),w.evidence,stale||w.status==="blocked"?"warn":"muted")}));
 byId("structured-workers").replaceChildren(...(reg.workers||[]).map(w=>{const stale=reportIsStale(w.timestamp_utc,now);return row(w.worker_id+" · "+w.task_id,withReportAge(String(w.status),w.timestamp_utc,stale)+(Number.isFinite(Date.parse(w.assigned_at_utc))&&Number.isFinite(Date.parse(w.delivered_at_utc))?" · "+duration(Date.parse(w.delivered_at_utc)-Date.parse(w.assigned_at_utc))+" elapsed":""),w.evidence,stale?"warn":"muted")}));
 if(!(reg.workers||[]).length)byId("structured-workers").append(element("p","No new structured worker assignments reported","muted"));
}
function showStatus(){const el=byId("status");const errors=last.errors||[];const ts=Object.values(last.times||{}).filter(Number.isFinite);const oldest=ts.length?Math.min(...ts):null;el.textContent=(last.source||"Published snapshot")+" · "+(oldest!=null?"oldest source "+when(oldest):"source time unknown")+(errors.length?" · "+errors.join(" / "):"")+(freshness(oldest)==="Stale"?" · STALE DATA":"");el.className=errors.length||last.source!=="Central GitHub report"||freshness(oldest)==="Stale"?"warn":"muted";}
async function refresh(){if(busy)return;busy=true;byId("refresh").disabled=true;try{const next=await getProjectReport();liveCentral=true;if(next.fetchedAt>=last.fetchedAt||last.source!=="Central GitHub report"){last=next;}renderOwnerPage();try{render(last);renderTelemetry(last.telemetry);showStatus();}catch(e){byId("telemetry-health").textContent="Advanced display incomplete: "+String(e.message||e);}try{localStorage.setItem(cacheKey,JSON.stringify(last));}catch{}}catch(e){liveCentral=false;last={...last,errors:["Central project report: "+String(e.message||e)],source:"Last known central report",telemetry:{...last.telemetry,progressReconciliationPending:true}};showStatus();renderOwnerPage();}finally{busy=false;byId("refresh").disabled=false;}}
renderOwnerInbox(inboxState);refreshInbox();setInterval(()=>{if(!document.hidden)refreshInbox();},60000);
byId("refresh").addEventListener("click",()=>{refreshInbox();refresh();});
try{render(last);renderTelemetry(last.telemetry);showStatus();renderOwnerPage();}catch(e){byId("telemetry-health").textContent="Initial telemetry render incomplete: "+String(e.message||e);}
refresh();setInterval(()=>{if(!document.hidden)refresh();},60000);document.addEventListener("visibilitychange",()=>{if(!document.hidden){refreshInbox();if(!last||Date.now()-last.fetchedAt>60000)refresh();}});
