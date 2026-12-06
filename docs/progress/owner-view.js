// Owner-facing Arabic presentation. Read-only. Does not alter evidence or execution state.
import {selectInbox} from "./owner-inbox.js?v=4.1";
const BASE="https://github.com/abedkilany/Dashboard/";
const TASKS={"P02-T01":"عقد الموصلات","P02-T02":"إدارة الاتصال والأسرار","P02-T03":"موصل PostgreSQL","P02-T04":"موصل SQL Server","P02-T05":"البيانات التجريبية والاختبارات","P02-T06":"توثيق الموصلات","P07-T01":"عزل العملاء والصلاحيات","P01-T01":"تأسيس المشروع وقواعد العمل","P01-T02":"تصميم النظام وخارطة التطوير","P01-T03":"تجهيز Flutter","P01-T04":"تأسيس الخادم FastAPI","P01-T05":"قاعدة البيانات PostgreSQL","P01-T06":"تجهيز Docker","P01-T07":"منظومة الاختبارات اليدوية","P01-T08":"لوحة المتابعة والإحصاءات","P01-T09":"تكامل المرحلة الأولى"};
const PHASES=["تأسيس المشروع","الاتصال بقواعد البيانات","اكتشاف البيانات وربطها","المزامنة والتحليل","المؤشرات والتحليلات","بناء لوحات الأعمال","الأمان والجودة","التكامل والنشر","الجاهزية النهائية"];
const STATUS={accepted:"معتمدة نهائياً",implemented:"منجزة برمجياً",reviewed:"أنهى المراجعة",completed:"مكتملة",pending_lead_review:"بانتظار مراجعة المسؤول",owner_decision:"تتطلب قرار المالك",registered:"مسجلة",in_progress:"قيد التنفيذ",assigned:"مكلّف بالعمل",delivered:"مسلّمة للمراجعة",blocked:"متوقفة بسبب عقبة",ready:"جاهزة للتنفيذ",planned:"بانتظار التبعيات",stale:"تقرير قديم",cleared:"أنهى التكليف الحالي",expired:"لا يوجد تقرير حديث",active:"قيد العمل",Open:"مفتوحة","Closed completed":"معتمدة نهائياً","Not scheduled":"غير مجدولة"};
const FINAL_TASKS={"W01F-W1":"دمج التأسيس مع الفرع الرئيسي","W01F-W2":"توحيد لوحة المتابعة","W01F-W3":"تجهيز القبول النهائي","W01F-W5":"مراجعة التأسيس","W01F-W6":"تدقيق الاختبارات والقبول","W01F-W7":"كتابة اختبار الحاويات اليدوي","W01F-W9":"مراجعة دمج اللوحة","W01F-W10":"تنظيف نظام التقارير","W01F-W11":"مراجعة سلامة اختبار الحاويات","W01F-W12":"تحديث وثائق القبول","W01F-W13":"مراجعة التكامل النهائي","W01F-W14":"كتابة اختبارات التقارير","W01F-W15":"مراجعة التقارير المركزية","W01F-W17":"مراجعة وثائق القبول"};
const roleOrder={"integration_foundation":1,"progress_dashboard":2,"acceptance_readiness":3,"p01_t03_flutter":1,"p01_t04_fastapi":2,"p01_t07_manual_ci":3};
const roleSlot=id=>roleOrder[String(id||"").replace(/^\/root\//,"")];
const missionName=id=>id==="W01-FINAL"?"تجهيز إغلاق المرحلة الأولى":/^W\d{2}$/.test(id||"")?PHASES[Number(id.slice(1))-1]||id:id;
export const missionStatusLabel=v=>({active:"قيد التنفيذ",registered:"مسجلة",pending_lead_review:"بانتظار مراجعة المسؤول",owner_decision:"تحتاج قرار المالك",owner_decision_required:"تحتاج قرار المالك",decision_required:"تحتاج قرار المالك",integrated_pending_review:"تم الدمج — المراجعة جارية",integrated_pending_final_review:"تم الدمج — المراجعة النهائية جارية",ready_for_lead_review:"جاهزة لمراجعة المسؤول",awaiting_lead_review:"بانتظار مراجعة المسؤول",completed:"مكتملة",delivered:"سلّم التكليف",cleared:"أنهى التكليف",blocked:"متوقفة",paused:"متوقفة مؤقتاً"})[v]||"حالة بحاجة إلى تحديث";
const missionStatus=missionStatusLabel;
const freshMs=120*60*1000;
const activityFresh=(v,now)=>Number.isFinite(validTime(v))&&now>=validTime(v)&&now-validTime(v)<=10*60*1000;
const validTime=v=>typeof v==="number"?v:Date.parse(v||"");
const isFresh=(v,now)=>Number.isFinite(validTime(v))&&now>=validTime(v)&&now-validTime(v)<=freshMs;
const taskName=id=>FINAL_TASKS[id]||TASKS[String(id||"").slice(0,7)]||String(id||"مهمة غير محددة");
const date=v=>Number.isFinite(validTime(v))?new Intl.DateTimeFormat("ar-LB",{dateStyle:"medium",timeStyle:"short",timeZone:"Asia/Beirut"}).format(new Date(validTime(v))):"غير متوفر";
export const statusLabel=v=>STATUS[v]||"حالة غير مؤكدة";
const status=statusLabel;
const pct=(n,d)=>Number.isFinite(n)&&Number.isFinite(d)&&d>0?(100*n/d).toFixed(1)+"%":"—";
const safe=url=>typeof url==="string"&&url.startsWith(BASE);
export function ownerModel(s,now=Date.now()){
 const t=s.telemetry||{},p=t.progress,q=t.queue,reg=t.registry||{},cp=t.activity?.managerCheckpoint;
 const issueTime=s.times?.issues,issueError=(s.errors||[]).some(e=>/issue/i.test(e));
 const decisionCurrent=isFresh(issueTime,now)&&!issueError;
 const requests=(s.summary?.decisions||[]).filter(i=>i.state==="open"||i.state==null).map(i=>({title:String(i.title||"طلب قرار"),url:i.html_url,number:i.number,at:i.created_at,kind:"decision"}));
 // Explicitly registered decisions are never silently cleared by an unrelated manager checkpoint.
 const latest=new Map();
 for(const r of (t.records||[]).filter(r=>r.type==="owner_request"&&typeof r.request_id==="string").sort((a,b)=>validTime(a.timestamp_utc)-validTime(b.timestamp_utc)))latest.set(r.request_id,r);
 for(const r of latest.values())if(r.status==="open"&&safe(r.evidence)&&!requests.some(i=>Number.isInteger(r.issue_number)&&i.number===r.issue_number))requests.push({title:r.summary_ar||r.summary||"طلب قرار من المدير",url:r.evidence,at:r.timestamp_utc,kind:"decision"});
 const recordsCurrent=isFresh(t.timestamps?.records,now)&&!(t.errors||[]).some(e=>/^records:/i.test(e));
 const managerCurrent=cp?.status==="active"&&activityFresh(cp.at,now)&&cp.task_id===t.activity?.currentTaskId;
 const currentMission=t.activity?.mission;
 const manager={name:currentMission?(managerCurrent?missionStatus(currentMission.checkpoint_status):cp?.status==="cleared"?"أنهى التكليف البرمجي":cp?.status==="pending_lead_review"?"أنهى التكليف — بانتظار المراجعة":cp?.status==="blocked"||cp?.status==="paused"?missionStatus(cp.status):"لا يوجد تقرير حديث عن نشاط المدير"):managerCurrent?taskName(cp.task_id):cp?.status==="cleared"?"أنهى تكليفه الحالي":cp?"لا يوجد تقرير حديث عن نشاط المدير":"لم يصل تقرير عن المدير",state:currentMission?.status==="owner_decision"?"owner_decision":managerCurrent?"active":["cleared","pending_lead_review"].includes(cp?.status)?"done":"unknown",at:cp?.at,url:cp?.url};
 const slots=new Map();
 for(const w of reg.workers||[]){if(currentMission&&w.scope_id!==currentMission.id)continue;const slot=roleSlot(w.worker_id);if(!slot)continue;const previous=slots.get(slot);if(!previous||validTime(w.timestamp_utc)>=validTime(previous.timestamp_utc))slots.set(slot,w);}
 const workers=[1,2,3].map(slot=>{const w=slots.get(slot);return {id:w?.worker_id,name:"العامل "+slot,task:w?taskName(w.task_id):"لا يوجد تقرير مطابق",state:w?(["delivered","reviewed","completed"].includes(w.status)||activityFresh(w.timestamp_utc,now)?w.status:"stale"):"unknown",at:w?.timestamp_utc,url:w?.evidence};});
 const active=workers.filter(w=>w.state==="in_progress").length;
 const phaseIds=Array.isArray(currentMission?.active_phase_ids)?currentMission.active_phase_ids:[];
 const leafIds=currentMission?.active_leaf_ids||[];
 const tasks=(q?.tasks||[]).filter(x=>leafIds.length?leafIds.includes(x.id):phaseIds.includes(x.phase_id)).map(x=>({id:x.id,name:taskName(x.id),state:x.stage||x.status,points:x.points,url:x.report_url,unmet:x.unmet_dependencies||[]}));
 const phase=p?.phases?.find(x=>x.id===phaseIds[0]);
 const blockers=tasks.filter(x=>x.state==="blocked");
 const pendingReview=tasks.filter(x=>["implemented","delivered","pending_lead_review"].includes(x.state));
 return {p,phase,mission:currentMission,requests,decisionCurrent,recordsCurrent,manager,workers,active,tasks,blockers,pendingReview,progressAt:t.timestamps?.progress||t.observedAt,progressStale:t.progressReconciliationPending===true||!isFresh(t.timestamps?.progress||t.observedAt,now)||(t.errors||[]).some(e=>/progress|verification|scope|records/i.test(e)),reportedRuns:reg.runReports,verifiedExecuted:reg.verifiedExecuted,verifiedPassed:reg.verifiedPassed,verifiedFailed:reg.verifiedFailed,previewTests:t.integration?.tests,mainTests:t.main?.tests,scopeId:p?.scopeId,phases:p?.phases||[],dataAt:issueTime,errors:[...(s.errors||[]),...(t.errors||[])],flutter:t.flutterRelease};
}
function node(tag,text,cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e}
function anchor(label,url){const e=node(safe(url)?"a":"span",label);if(safe(url))e.href=url;return e}
function line(name,value,cls,url){const e=node("div",null,"owner-row");e.append(anchor(name,url),node("span",value,cls||""));return e}
function tone(v){return ["accepted","implemented","done","reviewed","delivered","completed"].includes(v)?"good":["blocked","stale","unknown","assigned","paused","owner_decision","pending_lead_review"].includes(v)?"warn":["active","in_progress","ready","registered"].includes(v)?"blue":"muted"}
function setTone(id,value){const e=document.getElementById(id);if(e)e.dataset.tone=value;}
function put(id,text){const e=document.getElementById(id);if(e)e.textContent=text}
function replace(id,...children){document.getElementById(id)?.replaceChildren(...children)}
function bar(id,n,d){const e=document.getElementById(id);if(e)e.style.width=Number.isFinite(n)&&Number.isFinite(d)&&d>0?Math.min(100,Math.max(0,100*n/d))+"%":"0%"}
export function renderOwnerInbox(state,now=Date.now()){
 const o=selectInbox(state,now),title=document.getElementById("owner-attention"),box=document.getElementById("owner-requests");
 if(o.requests.length){title.textContent=o.current?"تحتاج إلى قرارك: "+o.requests.length:"آخر طلبات معروفة: "+o.requests.length;box.className="attention urgent";replace("owner-request-list",...o.requests.map(r=>{const e=node("div",null,"request-card");e.append(node("strong","طلب قرار من المدير"),anchor(r.title,r.url),node("small","التقرير: "+date(r.at)));return e}));put("owner-request-note",o.current?"طلبات مفتوحة مسجلة على GitHub.":"الطلبات محفوظة من آخر قراءة؛ لم نتحقق من التغييرات اللاحقة.");}
 else if(o.current){title.textContent="لا يوجد طلب قرار منك";box.className="attention clear";replace("owner-request-list");put("owner-request-note","تم التحقق من سجل القرارات بشكل مستقل عن الإحصاءات.")}
 else{title.textContent=state?"تعذر تحديث طلبات المدير":"جارٍ التحقق من طلبات المدير";box.className="attention waiting";replace("owner-request-list");put("owner-request-note","لا يمكن تأكيد عدم وجود طلب حتى تصل قراءة حديثة من سجل القرارات.")}
 put("owner-freshness",o.at?"آخر بيانات للقرارات: "+date(o.at)+(o.current?"":" · غير مؤكدة حالياً"):"لم تصل قراءة مكتملة لسجل القرارات");
}
export function renderOwner(s,now=Date.now()){
 const o=ownerModel(s,now),p=o.p,phase=o.phase;
 const fresh=s.liveCentral===true&&Number.isFinite(validTime(s.fetchedAt));
 const progressFresh=fresh&&!o.progressStale;
 const shade=(id,v)=>{const e=document.getElementById(id)?.closest(".owner-stat");if(e)e.dataset.tone=v;};
 shade("owner-phase-pct",progressFresh?(phase?.implemented===phase?.total?"good":"teal"):"warn");shade("owner-project-pct",progressFresh?"blue":"warn");shade("owner-accept-pct",progressFresh?"violet":"warn");
 renderOwnerInbox(s.ownerInbox,now);
 put("owner-progress-note",(!progressFresh?"آخر نسبة متاحة — قد لا تشمل أحدث التسليمات":"نسبة الإنجاز وفق الأدلة المسجلة")+" · "+date(o.progressAt));
 put("owner-project-pct",pct(p?.implemented,p?.total));bar("owner-project-bar",p?.implemented,p?.total);
 const phaseLabel=phase?PHASES[Number(phase.id.slice(1))-1]||phase.name:"المرحلة الحالية غير محددة";
 put("owner-phase-label",phaseLabel);put("owner-tasks-title",phaseLabel);put("owner-phase-pct",pct(phase?.implemented,phase?.total));bar("owner-phase-bar",phase?.implemented,phase?.total);
 put("owner-accept-pct",pct(p?.accepted,p?.total));put("owner-points",p?p.implemented+" من "+p.total+" نقطة":"البيانات غير متوفرة");
 put("owner-phase-points",phase?phase.implemented+" من "+phase.total+" نقطة":"البيانات غير متوفرة");
 const m=o.mission;
 const current=fresh&&m&&(m.status==="completed"||activityFresh(m.at,now));
 const blockers=Array.isArray(m?.blockers)?m.blockers:[];
 const blocked=o.workers.filter(w=>w.state==="blocked");
 const done=["completed","delivered","cleared","ready_for_lead_review","awaiting_lead_review","final_delivery","final_delivered"].includes(m?.checkpoint_status);
 setTone("owner-mission-section",!current||["blocked","paused","owner_decision_required","decision_required"].includes(m?.checkpoint_status)?"warn":done?"good":"blue");
 setTone("owner-manager-tile",fresh?tone(o.manager.state):"warn");
 setTone("owner-blocker-section",!current||blockers.length||blocked.length||o.blockers.length?"warn":"good");
 put("owner-wave-label",m?m.id:"—");
 put("owner-mission-title",m?missionName(m.id):"بانتظار مهمة جديدة");
 put("owner-mission-status",m?(m.status!=="completed"&&!activityFresh(m.at,now)?"آخر تقرير قديم — "+missionStatus(m.checkpoint_status):missionStatus(m.checkpoint_status)):"لا يوجد تكليف مستقل مسجل");
 put("owner-mission-count",m?.registered>0?m.delivered+" / "+m.registered:"—");
 bar("owner-mission-bar",m?.delivered,m?.registered);
 put("owner-mission-note",m?"عدد المهام المسجلة التي سلّمت أو روجعت؛ العدد قد يتغير مع التكليفات الجديدة. آخر تقرير: "+date(m.at):"لا يتغير تقدم المشروع أثناء مراجعة عمل مكتمل.");
 const activePhases=(m?.active_phase_ids||[]).map(id=>id+" · "+(PHASES[Number(String(id).slice(1))-1]||id)).join("، ");
 const missionNote=document.getElementById("owner-mission-note");
 if(m&&activePhases&&missionNote)missionNote.textContent+=" المسارات النشطة: "+activePhases+".";
 replace("owner-mission-tasks",...(m?.tasks||[]).map(x=>{const state=x.stage||x.status;return line(taskName(x.id)+" · "+x.id,status(state),tone(state),x.evidence)}));
 put("owner-manager",o.manager.name);document.getElementById("owner-manager").className=tone(o.manager.state);
 put("owner-manager-time","آخر تقرير: "+date(o.manager.at));replace("owner-manager-link",anchor("تقرير المدير",o.manager.url||BASE+"issues/11"));
 put("owner-active-workers",fresh?o.active+" / 3":"— / 3");
 replace("owner-workers",...(o.workers.length?o.workers.map(w=>{const e=node("div",null,"worker-tile");e.dataset.tone=fresh?tone(w.state):"warn";e.append(node("strong",w.name),node("span",w.task),node("span",status(w.state),tone(w.state)),node("small",date(w.at)),anchor("التقرير",w.url));return e}):[node("p","لا توجد تقارير حديثة عن العمال","muted")]));
 replace("owner-blockers",...(blockers.length?blockers.map(x=>node("p",typeof x==="string"?x:String(x?.summary||"عقبة مسجلة"),"warn")):blocked.length?blocked.map(w=>line(w.name,w.task,"warn",w.url)):o.blockers.length?o.blockers.map(x=>line(x.name,"متوقفة بسبب عقبة","warn",x.url)):[node("p",current?"لا توجد عقبات مسجلة في التكليف الحالي.":"حالة العقبات غير مؤكدة حالياً.","muted")]));
 put("owner-review-note",o.pendingReview.length?o.pendingReview.length+" مهمة منجزة أو مسلّمة تنتظر المراجعة/القبول. هذا ليس طلب موافقة منك بالضرورة.":"القبول النهائي مستقل عن الإنجاز البرمجي.");
 replace("owner-tasks",...(o.tasks.length?o.tasks.map(x=>line(x.name,status(x.state),tone(x.state),x.url)):[node("p","قائمة المهام بانتظار المزامنة.","muted")]));
 replace("owner-phases",...o.phases.map((x,i)=>{const e=node("div",null,"phase-line"),head=line((i+1)+". "+(PHASES[i]||x.name),pct(x.implemented,x.total),tone(x.implemented===x.total?"implemented":"planned"));const b=node("div",null,"owner-bar"),f=node("div",null,"owner-fill");f.style.width=x.total>0?100*x.implemented/x.total+"%":"0%";b.append(f);e.append(head,b);return e}));
 put("owner-tests",o.previewTests==null?"—":String(o.previewTests));put("owner-test-runs",o.verifiedExecuted==null?"غير موثّق":String(o.verifiedExecuted));
 put("owner-flutter",o.flutter?.flutter||"—");
}
