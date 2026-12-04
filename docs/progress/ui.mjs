import {collect,formatBytes,freshness,UNAVAILABLE} from "./core.mjs";
const byId=id=>document.getElementById(id);
let last=null,busy=false;
function element(tag,text,cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e;}
function link(text,url){if(!url||!url.startsWith("https://github.com/abedkilany/Dashboard/"))return element("span",text);const a=element("a",text);a.href=url;return a;}
function row(label,value,url,cls){const r=element("div",null,"row"),d=element("div");d.append(link(label,url));r.append(d,element("span",value,cls));return r;}
function metric(label,value){const d=element("div",null,"metric");d.append(element("small",label),element("strong",String(value??"—")));return d;}
function when(t){return t?new Date(t).toLocaleString():"Unknown";}
function render(s){
 const {summary,inventory,reports}=s;byId("phase-count").textContent=summary.completed+"/"+summary.total;byId("phase-bar").style.width=(summary.completed/summary.total*100)+"%";byId("phase-note").textContent="Closed completed: "+summary.completed+" of "+summary.total+" planned Phase 01 parent tasks. Final acceptance follows lead evidence.";
 byId("decision-list").replaceChildren(...summary.decisions.map(i=>row(i.title,"Open",i.html_url,"warn")));byId("decisions").hidden=!summary.decisions.length;
 byId("current-task").replaceChildren(summary.active?link(summary.active.title,summary.active.html_url):element("span","No open parent task reported"));
 const m=reports.manager;byId("manager").replaceChildren(element("strong","Manager"),m?link(m.text+" · "+when(m.time),m.url):element("span","No current checkpoint","warn"));
 byId("workers").replaceChildren(...reports.slots.map((w,i)=>row("Worker "+String(i+1).padStart(2,"0"),w?w.status+" · "+when(w.time):"No report",w?.url,w?.status==="Blocked"?"warn":w?"good":"muted")));
 const values=[["Tracked files",inventory?.files],["Source files*",inventory?.sourceFiles],["Tracked bytes",inventory?formatBytes(inventory.bytes):"—"],["Open issues",summary.openIssues],["Open PRs",summary.openPRs],["Lines of code",null],["Functions / methods",null],["Classes",null],["Tests authored",null],["Tests executed",null],["Tests passed / failed",null],["Coverage",null]];
 byId("metrics").replaceChildren(...values.map(([a,b])=>metric(a,b)));
 byId("tasks").replaceChildren(...summary.rows.map(r=>row(r.id+" · "+r.name,r.status,r.url,r.status==="Closed completed"?"good":r.status==="Open"?"warn":"muted")));
 byId("sha").textContent=s.sha.slice(0,12);byId("sha").href="https://github.com/abedkilany/Dashboard/commit/"+encodeURIComponent(s.sha);
 byId("types").textContent=inventory?Object.entries(inventory.byType).sort().map(([a,b])=>a+": "+b).join(" · "):UNAVAILABLE;
}
function showStatus(error){const el=byId("status");el.textContent=error?"Refresh failed: "+error+(last?" · showing last successful snapshot "+when(last.fetchedAt):" · no data available"):last?"GitHub "+freshness(last.fetchedAt)+" · last fetched "+when(last.fetchedAt):"Connecting to GitHub…";el.className=error||last&&freshness(last.fetchedAt)==="Stale"?"warn":"muted";}
async function refresh(){if(busy)return;busy=true;byId("refresh").disabled=true;try{const result=await collect();render(result);last=result;showStatus();}catch(e){showStatus(String(e.message||e));}finally{busy=false;byId("refresh").disabled=false;}}
byId("refresh").addEventListener("click",refresh);refresh();setInterval(()=>{if(!document.hidden)refresh();},300000);document.addEventListener("visibilitychange",()=>{if(!document.hidden&&(!last||Date.now()-last.fetchedAt>300000))refresh();});
