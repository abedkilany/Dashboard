// Owner-facing Arabic presentation. Read-only. Does not alter evidence or execution state.
import {selectInbox} from "./owner-inbox.js?v=4.1";
const BASE="https://github.com/abedkilany/Dashboard/";
const TASKS={"P01-T01":"تأسيس المشروع وقواعد العمل","P01-T02":"تصميم النظام وخارطة التطوير","P01-T03":"تجهيز Flutter","P01-T04":"تأسيس الخادم FastAPI","P01-T05":"قاعدة البيانات PostgreSQL","P01-T06":"تجهيز Docker","P01-T07":"منظومة الاختبارات اليدوية","P01-T08":"لوحة المتابعة والإحصاءات","P01-T09":"تكامل المرحلة الأولى"};
const WORKER_LABELS={integration_foundation:"التكامل والأساس",progress_dashboard:"لوحة التقدم",acceptance_readiness:"جاهزية القبول"};
const PHASES=["تأسيس المشروع","الاتصال بقواعد البيانات","اكتشاف البيانات وربطها","المزامنة والتحليل","المؤشرات والتحليلات","بناء لوحات الأعمال","الأمان والجودة","التكامل والنشر","الجاهزية النهائية"];
const STATUS={accepted:"معتمدة نهائياً",implemented:"منجزة برمجياً",completed:"مكتملة",reviewed:"مراجعة برمجياً، غير مكتملة",in_progress:"قيد التنفيذ",assigned:"مكلّف بالعمل",delivered:"مسلّمة للمراجعة",blocked:"متوقفة بسبب عقبة",ready:"جاهزة للتنفيذ",planned:"بانتظار التبعيات",stale:"تقرير قديم",unreported:"لم يُسجّل تقرير",cleared:"أنهى التكليف الحالي",expired:"لا يوجد تقرير حديث",active:"قيد العمل",Open:"مفتوحة","Closed completed":"معتمدة نهائياً","Not scheduled":"غير مجدولة"};
const MISSION_STATUS={active:"قيد التنفيذ",in_progress:"قيد التنفيذ",blocked:"متوقفة بسبب عقبة",paused:"موقوفة مؤقتاً",completed:"مكتملة",cleared:"مكتملة",delivered:"مسلّمة للمراجعة",awaiting_lead_review:"بانتظار المراجعة النهائية",ready_for_lead_review:"جاهزة للمراجعة النهائية",final_delivery:"تسليم نهائي",final_delivered:"تسليم نهائي",integrated_pending_review:"متكاملة، بانتظار المراجعة",integrated_pending_final_review:"متكاملة، بانتظار المراجعة النهائية"};
const freshMs=120*60*1000;
const validTime=v=>typeof v==="number"?v:Date.parse(v||"");
const isFresh=(v,now)=>Number.isFinite(validTime(v))&&now>=validTime(v)&&now-validTime(v)<=freshMs;
const taskName=id=>TASKS[String(id||"").slice(0,7)]||String(id||"مهمة غير محددة");
const date=v=>Number.isFinite(validTime(v))?new Intl.DateTimeFormat("ar-LB",{dateStyle:"medium",timeStyle:"short",timeZone:"Asia/Beirut"}).format(new Date(validTime(v))):"غير متوفر";
const status=v=>STATUS[v]||"حالة غير مؤكدة";
const pct=(n,d)=>Number.isFinite(n)&&Number.isFinite(d)&&d>0?(100*n/d).toFixed(1)+"%":"—";
const safe=url=>typeof url==="string"&&url.startsWith(BASE);
function missionModel(m,now){
 if(!m||typeof m!=="object"||Array.isArray(m)||typeof m.id!=="string"||!m.id||typeof m.checkpoint_status!=="string"||
    !Number.isInteger(m.registered)||m.registered<0||!Number.isInteger(m.delivered)||m.delivered<0||m.delivered>m.registered)return null;
 const fresh=m.fresh===true&&isFresh(m.at,now);
 const tasks=(Array.isArray(m.tasks)?m.tasks:[]).filter(x=>["assigned","in_progress","blocked"].includes(x?.status)).map(x=>({id:String(x.id||""),status:isFresh(x.at,now)?x.status:"stale",worker:String(x.worker_id||""),at:x.at,url:safe(x.evidence)?x.evidence:null}));
 const blockers=(Array.isArray(m.blockers)?m.blockers:[]).filter(x=>typeof x==="string"&&x.trim()).map(x=>x.slice(0,500));
 const reportedDelivered=Number.isInteger(m.reported_delivered)&&m.reported_delivered>=0?m.reported_delivered:null;
 return {id:String(m.id||""),status:MISSION_STATUS[m.checkpoint_status]||"حالة غير مؤكدة",fresh,freshness:fresh?"تقرير حديث":"آخر تقرير قديم أو غير مؤكد",at:m.at,url:safe(m.evidence)?m.evidence:null,delivered:m.delivered,reportedDelivered,registered:m.registered,ratio:m.registered?String(m.delivered)+" / "+String(m.registered)+" ("+pct(m.delivered,m.registered)+")":"0 / 0 (لا توجد مهام مسجلة)",tasks,blockers};
}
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
 const managerCurrent=cp?.status==="active"&&isFresh(cp.at,now)&&cp.task_id===t.activity?.currentTaskId;
 const manager={name:managerCurrent?taskName(cp.task_id):cp?.status==="cleared"?"أنهى تكليفه الحالي":cp?"لا يوجد تقرير حديث عن نشاط المدير":"لم يصل تقرير عن المدير",state:managerCurrent?"active":cp?.status==="cleared"?"done":"unknown",at:cp?.at,url:cp?.url};
 const workers=(reg.workers||[]).map(w=>{const unreported=w.status==="unreported",legacyName=/p01_t03/.test(w.worker_id)?"العامل 1":/p01_t04/.test(w.worker_id)?"العامل 2":/p01_t07/.test(w.worker_id)?"العامل 3":null;return {id:w.worker_id,name:WORKER_LABELS[w.worker_id]||legacyName||"عامل غير محدد",task:unreported?"لا يوجد تقرير مسجل":taskName(w.task_id),state:unreported?"unreported":["delivered","reviewed","completed"].includes(w.status)||isFresh(w.timestamp_utc,now)?w.status:"stale",at:w.timestamp_utc,url:w.evidence}});
 const active=workers.filter(w=>["assigned","in_progress"].includes(w.state)).length;
 const tasks=(q?.tasks||[]).filter(x=>x.phase_id==="P01").map(x=>({id:x.id,name:taskName(x.id),state:x.status,points:x.points,url:x.report_url,unmet:x.unmet_dependencies||[]}));
 const phase=p?.phases?.find(x=>x.id==="P01");
 const blockers=tasks.filter(x=>x.state==="blocked");
 const pendingReview=tasks.filter(x=>x.state==="implemented"||x.state==="delivered");
 return {p,phase,requests,decisionCurrent,recordsCurrent,manager,workers,active,tasks,blockers,pendingReview,mission:missionModel(t.activity?.mission,now),progressAt:t.timestamps?.progress||t.observedAt,progressStale:t.progressReconciliationPending===true||!isFresh(t.timestamps?.progress||t.observedAt,now)||(t.errors||[]).some(e=>/progress|verification|scope|records/i.test(e)),reportedRuns:reg.runReports,verifiedExecuted:reg.verifiedExecuted,verifiedPassed:reg.verifiedPassed,verifiedFailed:reg.verifiedFailed,previewTests:t.integration?.tests,mainTests:t.main?.tests,scopeId:p?.scopeId,phases:p?.phases||[],dataAt:issueTime,errors:[...(s.errors||[]),...(t.errors||[])],flutter:t.flutterRelease};
}
function node(tag,text,cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e}
function anchor(label,url){const e=node(safe(url)?"a":"span",label);if(safe(url))e.href=url;return e}
function line(name,value,cls,url){const e=node("div",null,"owner-row");e.append(anchor(name,url),node("span",value,cls||""));return e}
function tone(v){return ["accepted","implemented","completed","done"].includes(v)?"good":["blocked","stale","unknown"].includes(v)?"warn":["active","assigned","in_progress","ready"].includes(v)?"blue":"muted"}
function setTone(element,value){if(element)element.dataset.tone=value}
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
 renderOwnerInbox(s.ownerInbox,now);
 const mission=o.mission;
 const fresh=s.liveCentral===true&&isFresh(s.fetchedAt,now)&&now-s.fetchedAt<=30*60*1000;
 const progressFresh=fresh&&!o.progressStale;
 const shade=(id,value)=>setTone(document.getElementById(id)?.closest(".owner-stat"),value);
 shade("owner-phase-pct",progressFresh?(phase?.implemented===phase?.total?"good":"teal"):"warn");
 shade("owner-project-pct",progressFresh?"blue":"warn");
 shade("owner-accept-pct",progressFresh?"violet":"warn");
 const missionPanel=document.getElementById("owner-mission-section");
 const doneMission=["مكتملة","مسلّمة للمراجعة","بانتظار المراجعة النهائية","جاهزة للمراجعة النهائية","تسليم نهائي","متكاملة، بانتظار المراجعة النهائية"].includes(mission?.status);
 const blockedMission=["متوقفة بسبب عقبة","موقوفة مؤقتاً"].includes(mission?.status);
 setTone(missionPanel,!fresh||!mission?.fresh||blockedMission?"warn":doneMission?"good":"blue");
 setTone(document.getElementById("owner-manager-tile"),fresh?tone(o.manager.state):"warn");
 const blockers=mission?.blockers||[];
 const blockedWorkers=o.workers.filter(w=>w.state==="blocked");
 setTone(document.getElementById("owner-blocker-section"),!fresh||!mission?.fresh||blockers.length||blockedWorkers.length||o.blockers.length?"warn":"good");
 put("owner-wave-label",mission?.id||"W01");
 put("owner-mission-title",mission?"المهمة "+mission.id:"بانتظار تحديث التكليف");
 put("owner-mission-status",mission?(!fresh||!mission.fresh?"آخر تقرير قديم — "+mission.status:mission.status):"لا يوجد تكليف مستقل مسجل");
 put("owner-mission-count",mission?mission.delivered+" / "+mission.registered:"—");
 bar("owner-mission-bar",mission?.delivered,mission?.registered);
 const note=mission&&mission.reportedDelivered!=null&&mission.reportedDelivered!==mission.delivered
  ?"التقارير المسلّمة أو المراجعة: "+mission.reportedDelivered+" من "+mission.registered+"؛ المحتسب بعد التحقق من روابط أدلة المدير: "+mission.delivered+" من "+mission.registered+". الفرق مرتبط بروابط أدلة المدير. آخر تقرير: "+date(mission.at)
  :mission?"عدد المهام المسجلة التي سلّمت أو روجعت؛ العدد قد يتغير مع التكليفات الجديدة. آخر تقرير: "+date(mission.at):"لا يتغير تقدم المشروع أثناء مراجعة عمل مكتمل.";
 put("owner-mission-note",note);
 replace("owner-mission-tasks",...(mission?.tasks.length?mission.tasks.map(x=>line(x.id+" · "+x.worker,status(x.status),tone(x.status),x.url)):[node("p",mission?(fresh&&mission.fresh?"لا توجد مهام نشطة مسجلة حالياً.":"لا يمكن تأكيد المهام النشطة؛ آخر تقرير قديم."):"لا توجد بيانات مهمة متاحة.","muted")]));
 put("owner-progress-note",(o.progressStale?"آخر نسبة متاحة — قد لا تشمل أحدث التسليمات":"نسبة الإنجاز وفق الأدلة المسجلة")+" · "+date(o.progressAt));
 put("owner-project-pct",pct(p?.implemented,p?.total));bar("owner-project-bar",p?.implemented,p?.total);
 put("owner-phase-pct",pct(phase?.implemented,phase?.total));bar("owner-phase-bar",phase?.implemented,phase?.total);
 put("owner-accept-pct",pct(p?.accepted,p?.total));put("owner-points",p?p.implemented+" من "+p.total+" نقطة":"البيانات غير متوفرة");
 put("owner-phase-points",phase?phase.implemented+" من "+phase.total+" نقطة":"البيانات غير متوفرة");
 put("owner-manager",o.manager.name);document.getElementById("owner-manager").className=tone(o.manager.state);
 put("owner-manager-time","آخر تقرير: "+date(o.manager.at));replace("owner-manager-link",anchor("تقرير المدير",o.manager.url||BASE+"issues"));
 put("owner-active-workers",o.workers.length?o.active+" نشط":"—");
 replace("owner-workers",...(o.workers.length?o.workers.map(w=>{const e=node("div",null,"worker-tile");e.dataset.tone=w.state==="unreported"?"muted":fresh?tone(w.state):"warn";e.append(node("strong",w.name),node("span",w.task),node("span",status(w.state),tone(w.state)),node("small",w.state==="unreported"?"لا يوجد تقرير مسجل":date(w.at)),anchor(w.state==="unreported"?"لا يوجد تقرير مسجل":"التقرير",w.url));return e}):[node("p","لا توجد تقارير حديثة عن العمال","muted")]));
 replace("owner-blockers",...(mission?.blockers.length?mission.blockers.map(x=>node("p",x,"warn")):blockedWorkers.length?blockedWorkers.map(w=>line(w.name,w.task,"warn",w.url)):o.blockers.length?o.blockers.map(x=>line(x.name,"متوقفة بسبب عقبة","warn",x.url)):[node("p",fresh&&mission?.fresh?"لا توجد عقبات مسجلة في التكليف الحالي.":"حالة العقبات غير مؤكدة حالياً.","muted")]));
 put("owner-review-note",o.pendingReview.length?o.pendingReview.length+" مهمة منجزة أو مسلّمة تنتظر المراجعة/القبول. هذا ليس طلب موافقة منك بالضرورة.":"القبول النهائي مستقل عن الإنجاز البرمجي.");
 replace("owner-tasks",...(o.tasks.length?o.tasks.map(x=>line(x.name,status(x.state),tone(x.state),x.url)):[node("p","قائمة المهام بانتظار المزامنة.","muted")]));
 replace("owner-phases",...o.phases.map((x,i)=>{const e=node("div",null,"phase-line"),head=line((i+1)+". "+(PHASES[i]||x.name),pct(x.implemented,x.total),tone(x.implemented===x.total?"implemented":"planned"));const b=node("div",null,"owner-bar"),f=node("div",null,"owner-fill");f.style.width=x.total>0?100*x.implemented/x.total+"%":"0%";b.append(f);e.append(head,b);return e}));
 put("owner-tests",o.previewTests==null?"—":String(o.previewTests));put("owner-test-runs",o.verifiedExecuted==null?"غير موثّق":String(o.verifiedExecuted));
 put("owner-flutter",o.flutter?.flutter||"—");
}
