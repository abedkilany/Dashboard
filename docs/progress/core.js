// Read-only preview. No repository writes or test execution.
export const REPO = "abedkilany/Dashboard";
export const PHASE_ONE = ["Repository & governance","Architecture & roadmap","Flutter foundation","FastAPI foundation","PostgreSQL metadata","Docker foundation","Manual CI","Automatic progress","Phase gate"];
export const UNAVAILABLE = "Not available";

export function parentId(title) {
  return String(title || "").match(/^(P\d{2}-T\d{2})(?=\s|$)/)?.[1] || null;
}
export function summarizeIssues(issues) {
  const parents = issues.filter(i => !i.pull_request && parentId(i.title));
  const rows = PHASE_ONE.map((name,index) => {
    const id = "P01-T" + String(index+1).padStart(2,"0");
    const matching = parents.filter(i => parentId(i.title) === id);
    if (matching.length !== 1) return {id,name,status:matching.length ? "Ambiguous" : "Not scheduled",url:null};
    const i = matching[0];
    return {id,name,status:i.state === "closed" ? (i.state_reason === "completed" ? "Closed completed" : "Closed / not confirmed") : "Open",url:i.html_url};
  });
  const open = parents.filter(i=>i.state==="open").sort((a,b)=>String(b.updated_at).localeCompare(String(a.updated_at)));
  const decisions=issues.filter(i=>!i.pull_request && i.state==="open" && (/(?:\bDEC-\d+|\bDR-\d+|decision request|owner decision required|owner action required|owner approval required)/i.test(i.title)||(i.labels||[]).some(l=>/^(owner-decision|required-owner-action|owner-action-required|decision-request)$/i.test(typeof l==="string"?l:l.name||""))));
  return {rows,completed:rows.filter(r=>r.status==="Closed completed").length,total:rows.length,active:open[0]||null,decisions,openIssues:issues.filter(i=>!i.pull_request&&i.state==="open").length,openPRs:issues.filter(i=>i.pull_request&&i.state==="open").length};
}
export function summarizeTree(tree) {
  if (!tree || tree.truncated || !Array.isArray(tree.tree)) return null;
  const files=tree.tree.filter(x=>x.type==="blob");
  const byType={};
  for(const f of files){const ext=f.path.split("/").pop().match(/\.[^.]+$/)?.[0].toLowerCase()||"(no extension)"; byType[ext]=(byType[ext]||0)+1;}
  const source=files.filter(f=>/\.(dart|py|js|mjs|ts|tsx|sql|java|kt|swift|rs|go|cpp|c|h)$/i.test(f.path)&&!/(^|\/)(vendor|node_modules|build|generated|tests?|__tests__)(\/|$)/i.test(f.path)&&!/(?:_test|\.test|\.spec|\.g)\.[^.]+$/i.test(f.path));
  return {files:files.length,bytes:files.reduce((a,f)=>a+(Number.isFinite(f.size)?f.size:0),0),sourceFiles:source.length,byType};
}
export function summarizeReports(comments, task, now=Date.now()) {
  const entries=[...comments].sort((a,b)=>String(a.created_at||"").localeCompare(String(b.created_at||""))||Number(a.id||0)-Number(b.id||0));
  const workers=new Map(); let manager=null;
  for(const c of entries){
    const body=String(c.body||"");const heading=body.split("\n").find(l=>/^#{1,4}\s/.test(l))||"";
    const isManager=/manager (?:assignment|delivery review|source-review|consolidated|checkpoint)|consolidated manager|consolidated checkpoint/i.test(heading);
    if(isManager) manager={text:heading.replace(/^#+\s*/,""),url:c.html_url||c.url,time:c.created_at||null};
    const id=heading.match(/P\d{2}-T\d{2}-(?:[ABC]|R[123]|W[123])\b/i)?.[0]?.toUpperCase();
    if(!id||!id.startsWith(task+"-")||!/worker|manager delivery review|review report|worker delivery/i.test(heading))continue;
    const status=/\bBLOCKED\b/i.test((body.match(/\*\*Status:\*\*[^\n]*|\*\*Status\*\*:[^\n]*|\*\*Status:\*\*[^\n]*/i)||[])[0]||"")?"Blocked":isManager?"Manager reviewed":/delivery|review report|DELIVERED/i.test(heading+" "+body.slice(0,400))?"Delivered":"Reported";
    workers.set(id,{id,status,url:c.html_url||c.url,time:c.created_at||null});
  }
  const slots=Array.from({length:3},(_,n)=>[...workers.values()].find(w=>new RegExp("-(?:"+["A","B","C"][n]+"|R"+(n+1)+"|W"+(n+1)+")$").test(w.id))||null);
  const age=manager?.time?Math.max(0,now-Date.parse(manager.time)):null;
  return {slots,manager,age,delivered:!!manager&&/delivered|awaiting lead review/i.test(manager.text)};
}
export function freshness(last, now=Date.now(), threshold=15*60*1000){
  return Number.isFinite(last)?(now-last>threshold?"Stale":"Fetched"):"Unavailable";
}
export function formatBytes(bytes){if(!Number.isFinite(bytes))return UNAVAILABLE;return bytes<1024?bytes+" B":bytes<1048576?(bytes/1024).toFixed(1)+" KB":(bytes/1048576).toFixed(1)+" MB";}
export async function getJson(url, fetcher=fetch){
  const response=await fetcher(url,{headers:{Accept:"application/vnd.github+json"}});
  if(!response.ok)throw new Error("GitHub HTTP "+response.status);
  return {data:await response.json(),link:response.headers.get("Link")||""};
}
export async function getPages(url, fetcher=fetch){
  let next=url,all=[],pages=0;
  while(next){if(++pages>20)throw new Error("Pagination limit reached; data incomplete");const {data,link}=await getJson(next,fetcher);if(!Array.isArray(data))throw new Error("Expected a GitHub list");all.push(...data);next=link.match(/<([^>]+)>;\s*rel="next"/)?.[1]||null;if(next&&!next.startsWith("https://api.github.com/"))throw new Error("Invalid pagination URL");}
  return all;
}
export async function collect(fetcher=fetch){
  const api="https://api.github.com/repos/"+REPO;
  const [issues,branch]=await Promise.all([getPages(api+"/issues?state=all&per_page=100",fetcher),getJson(api+"/branches/main",fetcher)]);
  const summary=summarizeIssues(issues);const sha=branch.data.commit.sha;const treeSha=branch.data.commit.commit.tree.sha;
  const [tree,comments]=await Promise.all([getJson(api+"/git/trees/"+encodeURIComponent(treeSha)+"?recursive=1",fetcher),summary.active?getPages(api+"/issues/"+summary.active.number+"/comments?per_page=100",fetcher):Promise.resolve([])]);
  return {sha,summary,inventory:summarizeTree(tree.data),reports:summarizeReports(comments,summary.active?parentId(summary.active.title):""),fetchedAt:Date.now()};
}

export function countTextLines(text){return text===""?0:String(text).replace(/\r?\n$/,"").split(/\r?\n/).length;}
export function countTestFiles(tree){if(!tree||tree.truncated||!Array.isArray(tree.tree))return null;return tree.tree.filter(f=>f.type==="blob"&&(/(?:^|\/)(?:tests?|__tests__)(?:\/|$)/i.test(f.path)||/(?:_test|\.test|\.spec)\.[^.]+$/i.test(f.path))&&/\.(dart|py|js|mjs|ts|tsx|java|kt|rs|go|cpp)$/i.test(f.path)).length;}
export function applyGroup(previous,patch,group,now=Date.now()){return {...previous,...patch,times:{...previous.times,[group]:now}};}
export async function refreshPartial(previous, fetcher=fetch, rawFetcher=fetch){
 const api="https://api.github.com/repos/"+REPO;
 let next={...previous,errors:[]};const now=Date.now();
 const [i,b]=await Promise.allSettled([getPages(api+"/issues?state=all&per_page=100",fetcher),getJson(api+"/branches/main",fetcher)]);
 if(i.status==="fulfilled"){
   const summary=summarizeIssues(i.value);const priorTask=previous.summary?.active?.number;
   next=applyGroup(next,{summary},"issues",now);
   if(summary.active?.number!==priorTask)next={...next,reports:{slots:[null,null,null],manager:null,age:null,delivered:false},times:{...next.times,reports:null}};
   try{const comments=summary.active?await getPages(api+"/issues/"+summary.active.number+"/comments?per_page=100",fetcher):[];next=applyGroup(next,{reports:summarizeReports(comments,summary.active?parentId(summary.active.title):"")},"reports",now);}catch(e){next.errors.push("Reports: "+e.message);}
 }else next.errors.push("Issues: "+i.reason.message);
 if(b.status==="fulfilled"){
   const branch=b.value.data,sha=branch.commit.sha;
   try{
     if(sha===previous.sha&&previous.inventory){next=applyGroup(next,{sha,inventory:previous.inventory},"inventory",now);}
     else{
       const t=(await getJson(api+"/git/trees/"+encodeURIComponent(branch.commit.commit.tree.sha)+"?recursive=1",fetcher)).data;
       const inventory=summarizeTree(t);if(!inventory)throw Error("Tree unavailable or truncated");
       inventory.testFiles=countTestFiles(t);inventory.textLines=null;
       const fs=t.tree.filter(f=>f.type==="blob"&&/\.(md|txt|json|ya?ml|dart|py|js|mjs|ts|tsx|sql|html|css|toml)$/i.test(f.path)||f.type==="blob"&&/(^|\/)\.gitignore$/.test(f.path));
       if(fs.length<=25&&fs.every(f=>f.size<=200000)){
         const bodies=await Promise.allSettled(fs.map(async f=>{const res=await rawFetcher("https://raw.githubusercontent.com/"+REPO+"/"+sha+"/"+f.path.split("/").map(encodeURIComponent).join("/"));if(!res.ok)throw Error("Raw HTTP "+res.status);return countTextLines(await res.text());}));
         if(bodies.every(r=>r.status==="fulfilled"))inventory.textLines=bodies.reduce((n,r)=>n+r.value,0);
       }
       next=applyGroup(next,{sha,inventory},"inventory",now);
     }
   }catch(e){next.errors.push("Inventory: "+e.message);}
 }else next.errors.push("Main: "+b.reason.message);
 return {...next,source:next.errors.length?"Partial refresh":"Live GitHub",fetchedAt:now};
}
