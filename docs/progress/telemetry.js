import {getJson,getPages,parentId,countTextLines,REPO} from "./core.js";
const API="https://api.github.com/repos/"+REPO, RAW="https://raw.githubusercontent.com/"+REPO+"/";
const safeId=/^P\d{2}-T\d{2}-L\d{2}$/;
const fullSha=/^[0-9a-f]{40}$/i;
const account=REPO.split("/")[0];
const safeEvidence=v=>typeof v==="string"&&v.startsWith("https://github.com/"+REPO+"/");
const workerStatusSet=new Set(["assigned","in_progress","delivered","reviewed","blocked"]);
const staleAfterMs=120*60*1000;
const hasToken=(text,token)=>{
 const escaped=String(token).replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
 return new RegExp("(^|[^A-Za-z0-9])"+escaped+"(?=$|[^A-Za-z0-9])").test(String(text||""));
};
function issueCommentRef(value){
 try{
  const url=new URL(value),path=url.pathname.match(new RegExp("^/"+REPO+"/issues/(\\d+)$"));
  const comment=url.hash.match(/^#issuecomment-(\d+)$/);
  if(url.href!==value||url.origin!=="https://github.com"||url.username||url.password||url.search||!path||!comment)return null;
  return {issue:Number(path[1]),id:comment[1]};
 }catch{return null;}
}
function commentMatches(note,url,issue,marker,leafId,integrationSha){
 return note?.user?.login===account&&note.html_url===url&&note.issue_url===API+"/issues/"+issue&&
  String(note.body||"").includes(marker)&&hasToken(note.body,leafId)&&hasToken(note.body,integrationSha);
}
export function computeProgress(scope,records=[]){
 if(!scope||scope.status!=="approved"||scope.approval?.state!=="approved"||!fullSha.test(scope.approval?.effective_cutover_sha||"")||!safeEvidence(scope.approval?.evidence_url))return null;
 const leaves=scope.phases.flatMap(p=>p.leaves),byId=new Map(leaves.map(l=>[l.id,l]));
 if(byId.size!==leaves.length||leaves.some(l=>!safeId.test(l.id)||!Number.isInteger(l.points)||l.points<=0)||leaves.reduce((a,l)=>a+l.points,0)!==scope.denominator_points||scope.phases.some(p=>p.points!==p.leaves.reduce((a,l)=>a+l.points,0)))return null;
 const evidence=new Map();
 // Approved legacy mappings are grandfathered from the already-recorded T01/T02 lead acceptance.
 for(const r of scope.legacy_mapping||[]){const l=byId.get(r.leaf_id);if(l&&l.points===r.points&&r.reviewed_implementation===true&&fullSha.test(r.integration_sha||"")&&safeEvidence(r.evidence))evidence.set(r.leaf_id,{...r,status:"implemented",test_authoring:r.tests_applicable===false?"not_applicable":"unknown"});}
 for(const r of records){if(r.verified!==true||r.manager_review_verified!==true||r.scope_id!==scope.scope_id||!byId.has(r.leaf_id)||!fullSha.test(r.integration_sha||"")||!safeEvidence(r.evidence))continue; if(r.status!=="implemented"||!["reviewed","not_applicable"].includes(r.test_authoring))continue;const prev=evidence.get(r.leaf_id);if(!prev||!prev.accepted||r.accepted)evidence.set(r.leaf_id,r);}
 const sum=(items,predicate)=>items.reduce((n,l)=>n+(predicate(evidence.get(l.id),l)?l.points:0),0);
 const implemented=sum(leaves,r=>!!r),accepted=sum(leaves,r=>r?.accepted===true);
 const applicable=leaves.filter(l=>l.tests_required===true||evidence.get(l.id)?.test_authoring==="reviewed");
 const reviewed=applicable.filter(l=>evidence.get(l.id)?.test_authoring==="reviewed").reduce((n,l)=>n+l.points,0);
 const unknown=leaves.filter(l=>l.tests_required==null&&!evidence.has(l.id)).length;
 return {scopeId:scope.scope_id,total:scope.denominator_points,leafCount:leaves.length,implemented,accepted,testReviewed:reviewed,testApplicable:applicable.reduce((n,l)=>n+l.points,0),testApplicabilityUnknown:unknown,evidence:[...evidence.values()],phases:scope.phases.map(p=>({id:p.id,name:p.name,total:p.points,leaves:p.leaves.length,implemented:sum(p.leaves,r=>!!r),accepted:sum(p.leaves,r=>r?.accepted===true)}))};
}
export function parseRecords(comments){
 const map=new Map();
 for(const c of comments){if(c.user?.login!==account||!safeEvidence(c.html_url||c.url))continue;
 for(const m of String(c.body||"").matchAll(/~~~dashboard-report\s*\n([\s\S]*?)\n~~~/g)){try{const r=JSON.parse(m[1]);if(r.schema_version!=="1.0"||typeof r.report_id!=="string"||r.report_id.length>180||!["delivery","manager_review","acceptance","worker","test_run","sdk","debt","incident","owner_request"].includes(r.type)||!Number.isFinite(Date.parse(r.timestamp_utc)))continue;const k=r.type+":"+r.report_id;const old=map.get(k);if(!old||Date.parse(r.timestamp_utc)>=Date.parse(old.timestamp_utc))map.set(k,{...r,evidence:c.html_url||c.url});}catch{}}
 }return [...map.values()];
}
export async function verifyManagerReviews(records,fetcher=fetch){
 // Review records use type=manager_review, status=reviewed, scope_id, leaf_id,
 // integration_sha, integration_ref, and manager_review_evidence (Issue #11 URL).
 // Delivery records need matching manager_review_status=reviewed and the same URL.
 const reviews=[],errors=[],warnings=[],comments=new Map(),branches=new Map();
 for(const r of records.filter(x=>x.type==="manager_review"&&x.status==="reviewed")){
  if(typeof r.scope_id!=="string"||!safeId.test(r.leaf_id||"")||!fullSha.test(r.integration_sha||"")||
   typeof r.integration_ref!=="string"||!/^integration\/[A-Za-z0-9][A-Za-z0-9._/-]*$/.test(r.integration_ref)||
   r.integration_ref.includes("..")||r.integration_ref.includes("//")){
   warnings.push("Manager review verification: invalid record for "+String(r.leaf_id||"unknown"));continue;
  }
  const reviewUrl=r.manager_review_evidence,ref=issueCommentRef(reviewUrl);
  if(!ref||ref.issue!==11){warnings.push("Manager review verification: evidence must link to an Issue #11 comment");continue;}
  try{
   if(!comments.has(ref.id))comments.set(ref.id,(await getJson(API+"/issues/comments/"+ref.id,fetcher)).data);
   const note=comments.get(ref.id);
   if(!commentMatches(note,reviewUrl,11,"MANAGER REVIEW: REVIEWED",r.leaf_id,r.integration_sha)){
    warnings.push("Manager review verification: owner comment tokens did not match "+r.leaf_id);continue;
   }
   if(!branches.has(r.integration_ref))branches.set(r.integration_ref,(await getJson(API+"/branches/"+encodeURIComponent(r.integration_ref),fetcher)).data);
   if(branches.get(r.integration_ref).commit?.sha!==r.integration_sha){
    warnings.push("Manager review verification: integration branch SHA mismatch for "+r.leaf_id);continue;
   }
   reviews.push({...r,verified:true});
  }catch(e){errors.push("Manager review verification: "+(e.message||e));}
 }
 return {reviews,errors,warnings};
}
export async function verifyDeliveries(records,fetcher=fetch){
 const cache=new Map(),acceptanceComments=new Map(),out=[];
 const reviewCheck=await verifyManagerReviews(records,fetcher),verifiedReviews=reviewCheck.reviews,errors=[...reviewCheck.errors],warnings=[...reviewCheck.warnings];
 for(const r of records.filter(r=>r.type==="delivery"&&r.status==="implemented")){
  if(!Number.isInteger(r.pr_number)||r.pr_number<1||!fullSha.test(r.integration_sha||"")||!fullSha.test(r.head_sha||""))continue;
  try{if(!cache.has(r.pr_number))cache.set(r.pr_number,(await getJson(API+"/pulls/"+r.pr_number,fetcher)).data);const pr=cache.get(r.pr_number);
  // Merged PRs are the preview's conservative integration proof. Reviewed unmerged branches require a separate trusted integration ledger.
  let verified=pr.merged===true&&pr.merge_commit_sha===r.integration_sha&&pr.head?.sha===r.head_sha&&pr.base?.ref==="main";
  if(!verified&&pr.state==="open"&&pr.head?.sha===r.head_sha&&r.integration_sha===r.head_sha&&typeof r.integration_ref==="string"&&/^integration\/[A-Za-z0-9._/-]+$/.test(r.integration_ref)&&pr.head?.ref===r.integration_ref&&pr.head?.repo?.full_name===REPO&&pr.base?.ref==="main"){
   const branch=(await getJson(API+"/branches/"+encodeURIComponent(r.integration_ref),fetcher)).data;verified=branch.commit?.sha===r.integration_sha;
  }
  if(verified){
   const review=verifiedReviews.find(x=>x.scope_id===r.scope_id&&x.leaf_id===r.leaf_id&&x.integration_sha===r.integration_sha&&x.integration_ref===r.integration_ref&&x.manager_review_evidence===r.manager_review_evidence);
   if(r.manager_review_status!=="reviewed"||!review)continue;
   let accepted=false;
   for(const a of records.filter(a=>a.type==="acceptance"&&a.leaf_id===r.leaf_id&&a.integration_sha===r.integration_sha&&a.scope_id===r.scope_id&&a.status==="accepted")){
    const ref=issueCommentRef(a.lead_evidence);
    if(!ref)continue;
    try{
     if(!acceptanceComments.has(ref.id))acceptanceComments.set(ref.id,(await getJson(API+"/issues/comments/"+ref.id,fetcher)).data);
     const note=acceptanceComments.get(ref.id);
     if(note?.user?.login===account&&note.html_url===a.lead_evidence&&note.issue_url===API+"/issues/"+ref.issue&&
      /LEAD ACCEPTANCE/i.test(String(note.body||""))&&hasToken(note.body,r.leaf_id)&&hasToken(note.body,r.integration_sha))accepted=true;
    }catch(e){errors.push("Acceptance verification: "+(e.message||e));}
   }
   out.push({...r,verified:true,manager_review_verified:true,accepted});
  }
  }catch(e){errors.push("Delivery verification: "+(e.message||e));}
 }out.errors=errors;out.warnings=warnings;out.verifiedReviews=verifiedReviews;return out;
}
export function classifyPath(path){
 if(/(^|\/)(node_modules|vendor|third_party|\.venv)(\/|$)/i.test(path))return "vendor";
 if(/(^|\/)(generated|build|\.dart_tool|dist)(\/|$)|\.(g|freezed|generated)\.[^.]+$/i.test(path))return "generated";
 if(/(^|\/)(test|tests|__tests__)(\/|$)|(?:_test|\.test|\.spec)\.[^.]+$/i.test(path))return /\.(dart|py|js|mjs|ts|tsx|java|kt|rs|go|cpp)$/i.test(path)?"test":"other";
 if(/\.(dart|py|js|mjs|ts|tsx|sql|java|kt|swift|rs|go|cpp|c|h)$/i.test(path))return "source";
 if(/\.(md|txt|rst)$/i.test(path))return "documentation";
 return "other";
}
function language(path){return path.split(".").pop().toLowerCase();}
export function analyzeText(path,text){
 const kind=classifyPath(path),lang=language(path),physical=countTextLines(text);
 if(!["source","test"].includes(kind))return {kind,lang,physical,codeLines:null,functions:null,classes:null,endpoints:null,tests:[],parserSupported:false};
 // Conservative language-specific declaration scanner, not a compiler or AST. Skip simple comment-only lines and multiline block comments.
 const lines=text.split(/\r?\n/);let block=false;const clean=[];
 for(let line of lines){if(block){const end=line.indexOf("*/");if(end<0)continue;line=line.slice(end+2);block=false;}
 if(/^\s*\/\*/.test(line)){const end=line.indexOf("*/",line.indexOf("/*")+2);if(end<0){block=true;continue;}line=line.slice(end+2);}
 if(/^\s*(?:\/\/|#)/.test(line)||!line.trim())continue;clean.push(line);}
 const supported=["py","dart","js","mjs","ts","tsx"].includes(lang);const functions=[],classes=[],endpoints=[],tests=[];
 for(const [index,line] of lines.entries()){
 if(/^\s*(?:#|\/\/|\*|\/\*)/.test(line))continue;
 let m;
 if(lang==="py"){m=line.match(/^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(/);if(m){functions.push(m[1]);if(kind==="test"&&/^test_/.test(m[1]))tests.push({name:m[1],line:index+1});}
 m=line.match(/^\s*class\s+([A-Za-z_]\w*)/);if(m)classes.push(m[1]);m=line.match(/^\s*@[\w.]+\.(get|post|put|patch|delete|head|options|websocket)\s*\(\s*(['"])(.*?)\2/i);if(m)endpoints.push(m[1].toUpperCase()+" "+m[3]);}
 else if(lang==="dart"){m=line.match(/^\s*(?:(?:abstract|base|final|sealed|interface)\s+)*class\s+(\w+)/);if(m)classes.push(m[1]);m=line.match(/^\s*(?:(?:static|external|covariant)\s+)*(?:[A-Za-z_][\w<>,.? \[\]]*\s+)([A-Za-z_]\w*)\s*\([^;]*\)\s*(?:async\s*)?(?:\{|=>)/);if(m&&!/^(if|while|switch|for|catch|return)$/.test(m[1]))functions.push(m[1]);if(kind==="test"){m=line.match(/^\s*(?:test|testWidgets|testGoldens)\s*\(\s*(['"])(.*?)\1/);if(m)tests.push({name:m[2],line:index+1});}}
 else if(supported){m=line.match(/^\s*(?:(?:export|default|async)\s+)*function\s*\*?\s*(\w+)\s*\(/)||line.match(/^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>/);if(m)functions.push(m[1]);m=line.match(/^\s*(?:(?:export|default|abstract)\s+)*class\s+(\w+)/);if(m)classes.push(m[1]);if(kind==="test"){m=line.match(/^\s*(?:test|it)(?:\.(?:skip|todo|only))?\s*\(\s*(['"])(.*?)\1/);if(m)tests.push({name:m[2],line:index+1});}}
 }
 return {kind,lang,physical,codeLines:clean.length,functions:supported?functions.length:null,classes:supported?classes.length:null,endpoints:lang==="py"?endpoints.length:null,tests,parserSupported:supported};
}
export function summarizeAnalyzed(files,complete){
 const totals={physical:0,sourceLines:0,functions:0,classes:0,endpoints:0,tests:0,unsupportedSource:0,classified:{source:0,test:0,documentation:0,generated:0,vendor:0,other:0},byLanguage:{},testIds:[]};
 for(const f of files){const a=f.analysis;totals.classified[a.kind]++;totals.physical+=a.physical;
 if(a.kind==="source"){totals.sourceLines+=a.codeLines||0;totals.functions+=a.functions||0;totals.classes+=a.classes||0;totals.endpoints+=a.endpoints||0;if(!a.parserSupported)totals.unsupportedSource++;totals.byLanguage[a.lang]=(totals.byLanguage[a.lang]||0)+1;}
 for(const t of a.tests){const id=f.path+":"+t.name+":"+t.line;if(!totals.testIds.includes(id))totals.testIds.push(id);}}
 totals.tests=totals.testIds.length;return {...totals,complete};
}
export async function inventoryAt(sha,fetcher=fetch,rawFetcher=fetch){
 const commit=(await getJson(API+"/git/commits/"+sha,fetcher)).data;
 const tree=(await getJson(API+"/git/trees/"+commit.tree.sha+"?recursive=1",fetcher)).data;
 if(tree.truncated||!Array.isArray(tree.tree))throw Error("Incomplete tree");
 const blobs=tree.tree.filter(f=>f.type==="blob"),wanted=blobs.filter(f=>!["vendor","generated"].includes(classifyPath(f.path))&&(/\.(md|txt|rst|json|yaml|yml|toml|dart|py|js|mjs|ts|tsx|sql|html|css|java|kt|swift|rs|go|cpp|c|h)$/i.test(f.path)||/(^|\/)\.gitignore$/.test(f.path)));
 const eligible=wanted.filter(f=>f.size<=200000).slice(0,40);const files=[];
 for(let start=0;start<eligible.length;start+=6){
 const results=await Promise.allSettled(eligible.slice(start,start+6).map(async f=>{const res=await rawFetcher(RAW+sha+"/"+f.path.split("/").map(encodeURIComponent).join("/"));if(!res.ok)throw Error("Raw HTTP "+res.status);return {path:f.path,analysis:analyzeText(f.path,await res.text())};}));
 for(const r of results)if(r.status==="fulfilled")files.push(r.value);}
 return {sha,trackedFiles:blobs.length,trackedBytes:blobs.reduce((n,f)=>n+(f.size||0),0),classification:Object.fromEntries(["source","test","documentation","generated","vendor","other"].map(k=>[k,blobs.filter(f=>classifyPath(f.path)===k).length])),...summarizeAnalyzed(files,files.length===wanted.length),observedAt:Date.now()};
}
export function activityFromComments(comments,now=Date.now()){
 const list=[...comments].sort((a,b)=>Date.parse(a.created_at||"")-Date.parse(b.created_at||"")||Number(a.id)-Number(b.id));let assignment=null,delivery=null,currentTaskId=null,managerCheckpoint=null;const workers=new Map();
 for(const c of list){const body=String(c.body||""),head=body.split("\n").find(x=>/^#{1,4}\s/.test(x))||"";
 const time=(body.match(/(?:Timestamp|Report time):?\*{0,2}\s*(\d{4}-\d\d-\d\d[ T]\d\d:\d\d(?::\d\d)?)\s*(?:UTC|Z)/i)?.[1]||"").replace(" ","T");
 const reportAt=Date.parse(time+"Z"),createdAt=Date.parse(c.created_at||""),at=Number.isFinite(reportAt)?reportAt:createdAt;
 const url=c.html_url||c.url;
 if(/manager assignment checkpoint/i.test(head))assignment={at,url};
 if(/consolidated manager checkpoint/i.test(head)&&/DELIVERED/i.test(head))delivery={at,url};
 const ownerCheckpoint=c.user?.login===account&&issueCommentRef(url)?.issue===11&&/^#{1,4}\s+W01 manager checkpoint\b/i.test(head);
 const active=ownerCheckpoint?body.match(/^\s*[-*]?\s*\*{0,2}Manager active\*{0,2}:\*{0,2}\s*`?(none|clear|P\d{2}-T\d{2}-L\d{2})`?\s*$/im):null;
 if(active&&Number.isFinite(createdAt)){
  const value=active[1].toLowerCase();
  if(value==="none"||value==="clear"){currentTaskId=null;managerCheckpoint={task_id:null,status:"cleared",at:createdAt,url};}
  else{currentTaskId=active[1].toUpperCase();managerCheckpoint={task_id:currentTaskId,status:"active",at:createdAt,url};}
 }
 const id=(head.match(/P\d{2}-T\d{2}-(?:[ABC]|R[123]|W[123])\b/i)||[])[0];
 if(id&&/worker delivery|worker.*review report|review report|governance consistency review|manager delivery review/i.test(head)){
 const reviewed=/manager delivery review/i.test(head),old=workers.get(id);if(!old||reviewed||!old.reviewed)workers.set(id,{id,at:reviewed&&old?old.at:at,reviewed,url,deliveryUrl:reviewed&&old?old.deliveryUrl:url});}
 }
 if(managerCheckpoint?.status==="active"&&now-managerCheckpoint.at>staleAfterMs){currentTaskId=null;managerCheckpoint={task_id:null,status:"expired",at:managerCheckpoint.at,url:managerCheckpoint.url};}
 return {assignment,delivery,currentTaskId,managerCheckpoint,elapsed:assignment&&delivery&&delivery.at>=assignment.at?delivery.at-assignment.at:null,workers:[...workers.values()].map(w=>({...w,elapsed:assignment&&w.at>=assignment.at?w.at-assignment.at:null}))};
}
export function summarizeRegistry(records){
 const latest=(type,key)=>{const m=new Map();for(const r of records.filter(x=>x.type===type).sort((a,b)=>Date.parse(a.timestamp_utc)-Date.parse(b.timestamp_utc))){const id=typeof key==="function"?key(r):r[key];if(typeof id==="string")m.set(id,r);}return [...m.values()];};
 // Run records are observed claims only; separate verification of personal owner authorization and run artifact is required before any result becomes accepted evidence.
 const workerEvents=records.filter(r=>r.type==="worker").sort((a,b)=>Date.parse(a.timestamp_utc)-Date.parse(b.timestamp_utc));
 return {workers:latest("worker","worker_id"),taskWorkers:latest("worker","task_id"),workerEvents,sdk:latest("sdk","tool"),debts:latest("debt","debt_id"),incidents:latest("incident","incident_id"),runReports:records.filter(r=>r.type==="test_run").length,verifiedExecuted:null,verifiedPassed:null,verifiedFailed:null};
}
export function summarizeQueue(scope,records=[],progress=null,managerTaskId=null,verifiedReviews=[],now=Date.now()){
 if(!scope||!Array.isArray(scope.phases))return {tasks:[],counts:{planned:0,ready:0,in_progress:0,delivered:0,blocked:0,reviewed:0,stale:0,implemented:0,accepted:0}};
 const leaves=scope.phases.flatMap(p=>p.leaves.map(l=>({...l,phase_id:p.id,phase_name:p.name})));
 const byId=new Map(leaves.map(l=>[l.id,l]));
 const implemented=new Set((progress?.evidence||[]).map(r=>r.leaf_id));
 const accepted=new Set((progress?.evidence||[]).filter(r=>r.accepted===true).map(r=>r.leaf_id));
 const managerReviewed=new Set(verifiedReviews.filter(r=>r.verified===true&&r.status==="reviewed"&&r.scope_id===scope.scope_id&&byId.has(r.leaf_id)).map(r=>r.leaf_id));
 const latestByTask=new Map();
 for(const r of records.filter(x=>x.type==="worker"&&byId.has(x.task_id)).sort((a,b)=>Date.parse(a.timestamp_utc)-Date.parse(b.timestamp_utc))){
  const at=Date.parse(r.timestamp_utc);if(!Number.isFinite(at)||typeof r.worker_id!=="string")continue;
  const perWorker=latestByTask.get(r.task_id)||new Map(),previous=perWorker.get(r.worker_id);
  if(!previous||at>=previous.at)perWorker.set(r.worker_id,{record:r,at});
  latestByTask.set(r.task_id,perWorker);
 }
 const tasks=leaves.map(l=>{
  const workerReports=[...(latestByTask.get(l.id)?.values()||[])].sort((a,b)=>a.at-b.at);
  const staleReport=report=>workerStatusSet.has(report.record.status)&&now-report.at>staleAfterMs;
  const freshReports=workerReports.filter(report=>!staleReport(report));
  const selected=freshReports.at(-1)||workerReports.at(-1)||null,worker=selected?.record||null;
  const workerStale=!!selected&&staleReport(selected);
  const dependencies=l.depends_on||[];
  const unmet=dependencies.filter(id=>!managerReviewed.has(id)&&!implemented.has(id));
  const assignmentCannotProceed=unmet.length>0&&(managerTaskId===l.id||(!workerStale&&(worker?.status==="assigned"||worker?.status==="in_progress")));
  let status;
  if(accepted.has(l.id))status="accepted";
  else if(implemented.has(l.id))status="implemented";
  else if(unmet.length)status=(!workerStale&&worker?.status==="blocked")||assignmentCannotProceed?"blocked":"planned";
  else if(managerTaskId===l.id||(!workerStale&&(worker?.status==="assigned"||worker?.status==="in_progress")))status="in_progress";
  else if(!workerStale&&(worker?.status==="delivered"||worker?.status==="reviewed"))status="delivered";
  else if(!workerStale&&worker?.status==="blocked")status="blocked";
  else if(managerReviewed.has(l.id))status="reviewed";
  else if(workerStale)status="stale";
  else status="ready";
  return {id:l.id,phase_id:l.phase_id,phase_name:l.phase_name,points:l.points,status,worker_id:worker?.worker_id||null,worker_ids:workerReports.map(report=>report.record.worker_id),worker_status:worker?.status||null,worker_stale:workerStale,report_time:worker?.timestamp_utc||null,report_url:worker?.evidence||null,dependencies,unmet_dependencies:unmet};
 });
 const counts={planned:0,ready:0,in_progress:0,delivered:0,blocked:0,reviewed:0,stale:0,implemented:0,accepted:0};
 for(const t of tasks)counts[t.status]=(counts[t.status]||0)+1;
 return {tasks,counts,manager_task_id:managerTaskId,scope_id:scope.scope_id};
}
export async function collectTelemetry(sha,previous={},fetcher=fetch,rawFetcher=fetch){
 const result={...previous,errors:[]};
 const attempt=async(key,fn)=>{try{result[key]=await fn();result.timestamps={...result.timestamps,[key]:Date.now()};}catch(e){result.errors.push(key+": "+(e.message||e));}};
 await Promise.all([
 attempt("scope",async()=>{if(previous.scope&&previous.scopeObservedSha===sha)return previous.scope;const r=await rawFetcher(RAW+sha+"/docs/roadmap/scope-v1.json");if(!r.ok)throw Error("Scope HTTP "+r.status);const s=await r.json();if(!computeProgress(s))throw Error("Invalid approved scope");result.scopeObservedSha=sha;return s;}),
 attempt("main",async()=>previous.main?.sha===sha&&previous.main?.complete?previous.main:inventoryAt(sha,fetcher,rawFetcher)),
 attempt("preview",async()=>{const p=(await getJson(API+"/pulls/9",fetcher)).data;return previous.preview?.sha===p.head.sha&&previous.preview?.complete?previous.preview:inventoryAt(p.head.sha,fetcher,rawFetcher);}),
 attempt("records",async()=>parseRecords(await getPages(API+"/issues/10/comments?per_page=100",fetcher))),
 attempt("activity",async()=>activityFromComments(await getPages(API+"/issues/11/comments?per_page=100",fetcher))),
 attempt("flutterRelease",async()=>{const r=await rawFetcher("https://storage.googleapis.com/flutter_infra_release/releases/releases_linux.json");if(!r.ok)throw Error("Release metadata HTTP "+r.status);const j=await r.json();const stable=j.releases?.find(x=>x.hash===j.current_release?.stable&&x.channel==="stable");if(!stable?.version)throw Error("Stable release unavailable");return {flutter:stable.version,dart:stable.dart_sdk_version||null,releaseDate:stable.release_date||null,source:"https://storage.googleapis.com/flutter_infra_release/releases/releases_linux.json",observedAt:Date.now()};})
 ]);
 if(result.scope&&result.scopeObservedSha===sha){
 const recordsFailed=result.errors.some(e=>e.startsWith("records:"));
 if(!recordsFailed||!previous.progress){
  const verified=await verifyDeliveries(result.records||[],fetcher);
  if(verified.errors?.length){result.errors.push(...verified.errors);if(!previous.progress)result.progress=computeProgress(result.scope,verified);result.verifiedReviews=previous.verifiedReviews||verified.verifiedReviews||[];}
  else {if(verified.warnings?.length)result.errors.push(...verified.warnings);result.progress=computeProgress(result.scope,verified);result.verifiedReviews=verified.verifiedReviews||[];result.timestamps={...result.timestamps,progress:Date.now()};}
  result.verifiedDeliveries=verified;
 }
 }else if(result.progress){result.errors.push("Progress refers to previous verified scope snapshot");}
 if(Array.isArray(result.records)&&!result.errors.some(e=>e.startsWith("records:")))result.registry=summarizeRegistry(result.records);
 else if(!result.registry)result.registry=summarizeRegistry([]);
 if(result.scope)result.queue=summarizeQueue(result.scope,result.records||[],result.progress,result.activity?.currentTaskId||null,result.verifiedReviews||[],Date.now());
 result.observedAt=Date.now();return result;
}
