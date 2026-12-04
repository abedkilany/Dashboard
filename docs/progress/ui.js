import {refreshPartial,formatBytes,freshness,UNAVAILABLE} from "./core.js";
const byId=id=>document.getElementById(id);
let last=JSON.parse(byId("initial-data").textContent),busy=false;
const cacheKey="dashboard-progress-v2";
try{const cached=JSON.parse(localStorage.getItem(cacheKey)||"null");if(cached&&cached.fetchedAt>last.fetchedAt)last=cached;}catch{}
function element(tag,text,cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e;}
function link(text,url){if(!url||!url.startsWith("https://github.com/abedkilany/Dashboard/"))return element("span",text);const a=element("a",text);a.href=url;return a;}
function row(label,value,url,cls){const r=element("div",null,"row"),d=element("div");d.append(link(label,url));r.append(d,element("span",value,cls));return r;}
function metric(label,value){const d=element("div",null,"metric");d.append(element("small",label),element("strong",String(value??"Not available")));return d;}
function when(t){return t?new Date(t).toLocaleString():"Unknown";}
function displayTime(t){return t?when(t):"Not fetched";}
function render(s){
 const {summary,inventory,reports}=s;byId("phase-count").textContent=summary.completed+"/"+summary.total;byId("phase-bar").style.width=(summary.completed/summary.total*100)+"%";const delivered=summary.completed+(reports.delivered&&summary.active&&String(summary.active.title).startsWith("P01-")?1:0);byId("delivery-count").textContent=delivered+"/"+summary.total;byId("delivery-bar").style.width=(delivered/summary.total*100)+"%";byId("phase-note").textContent=summary.completed+" completed issue(s); "+(delivered-summary.completed)+" delivered and awaiting lead review. These are phase parent counts, not weighted project progress.";byId("worker-count").textContent=reports.slots.filter(w=>w&&/Delivered|Manager reviewed/i.test(w.status)).length+"/3";
 byId("decision-list").replaceChildren(...summary.decisions.map(i=>row(i.title,"Open",i.html_url,"warn")));byId("decisions").hidden=!summary.decisions.length;
 byId("current-task").replaceChildren(summary.active?link(summary.active.title,summary.active.html_url):element("span","No open parent task reported"));
 const m=reports.manager;byId("manager").replaceChildren(element("strong","Manager"),m?link(m.text+" · "+when(m.time),m.url):element("span","No current checkpoint","warn"));
 byId("workers").replaceChildren(...reports.slots.map((w,i)=>row("Worker "+String(i+1).padStart(2,"0"),w?w.status+" · "+when(w.time):"No report",w?.url,w?.status==="Blocked"?"warn":w?"good":"muted")));
 const noSource=inventory?.sourceFiles===0;const values=[["Tracked files",inventory?.files],["Source files*",inventory?.sourceFiles],["Tracked text lines*",inventory?.textLines],["Tracked bytes",inventory?formatBytes(inventory.bytes):null],["Source lines",noSource?0:null],["Functions / classes",noSource?"0 / 0":null],["Test files",inventory?.testFiles],["Open issues",summary.openIssues],["Open PRs",summary.openPRs],["Tests in preview", "10 authored · not run"],["Coverage",null]];
 byId("metrics").replaceChildren(...values.map(([a,b])=>metric(a,b)));
 byId("tasks").replaceChildren(...summary.rows.map(r=>row(r.id+" · "+r.name,r.status==="Open"&&reports.delivered&&summary.active?.html_url===r.url?"Delivered · review pending":r.status,r.url,r.status==="Closed completed"?"good":r.status==="Open"?"warn":"muted")));
 byId("sha").textContent=s.sha.slice(0,12);byId("sha").href="https://github.com/abedkilany/Dashboard/commit/"+encodeURIComponent(s.sha);
 byId("group-times").textContent="Issues: "+displayTime(s.times?.issues)+" · Inventory: "+displayTime(s.times?.inventory)+" · Reports: "+displayTime(s.times?.reports);byId("types").textContent=inventory?Object.entries(inventory.byType).sort().map(([a,b])=>a+": "+b).join(" · "):UNAVAILABLE;
}

function showStatus(){const el=byId("status");const errors=last.errors||[];const ts=Object.values(last.times||{}).filter(Number.isFinite);const oldest=ts.length?Math.min(...ts):null;el.textContent=(last.source||"Published snapshot")+" · "+(oldest!=null?"oldest source "+when(oldest):"source time unknown")+(errors.length?" · "+errors.join(" / "):"")+(freshness(oldest)==="Stale"?" · STALE DATA":"");el.className=errors.length||last.source!=="Live GitHub"||freshness(oldest)==="Stale"?"warn":"muted";}
async function refresh(){if(busy)return;busy=true;byId("refresh").disabled=true;try{last=await refreshPartial(last);render(last);showStatus();try{localStorage.setItem(cacheKey,JSON.stringify(last));}catch{}}catch(e){last={...last,errors:[String(e.message||e)],source:"Last known data"};showStatus();}finally{busy=false;byId("refresh").disabled=false;}}
render(last);showStatus();byId("refresh").addEventListener("click",refresh);refresh();setInterval(()=>{if(!document.hidden)refresh();},300000);document.addEventListener("visibilitychange",()=>{if(!document.hidden&&(!last||Date.now()-last.fetchedAt>300000))refresh();});
