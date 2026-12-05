// One centrally generated report. Do not recompute progress on the owner device.
import {getReportingSources,reportingFileUrl} from "./reporting-sources.js";
const AGE=30*60*1000;
const MISSION_ID=/^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$/;
const COMMENT_URL=/^https:\/\/github\.com\/abedkilany\/Dashboard\/issues\/\d+#issuecomment-\d+$/;
const SHA=/^[0-9a-f]{40}$/;
const safeTime=value=>typeof value==="string"&&Number.isFinite(Date.parse(value));
export function validMission(m){
 if(m==null)return true;
 if(typeof m!=="object"||Array.isArray(m)||!MISSION_ID.test(m.id||"")||typeof m.checkpoint_status!=="string"||!m.checkpoint_status||m.checkpoint_status.length>100||
    !safeTime(m.activated_at)||!safeTime(m.at)||typeof m.evidence!=="string"||!COMMENT_URL.test(m.evidence)||
    !Number.isInteger(m.registered)||m.registered<0||!Number.isInteger(m.delivered)||m.delivered<0||m.delivered>m.registered||
    typeof m.fresh!=="boolean"||!Array.isArray(m.tasks)||m.tasks.length!==m.registered||!Array.isArray(m.blockers)||m.blockers.some(x=>typeof x!=="string"))return false;
 const ids=new Set();
 for(const task of m.tasks){
  if(!task||typeof task!=="object"||Array.isArray(task)||typeof task.id!=="string"||!task.id||ids.has(task.id)||
     typeof task.status!=="string"||!task.status||typeof task.worker_id!=="string"||!task.worker_id||!safeTime(task.at)||
     (task.evidence!=null&&(typeof task.evidence!=="string"||!COMMENT_URL.test(task.evidence))))return false;
  ids.add(task.id);
 }
 if(m.integration_ref!=null&&(typeof m.integration_ref!=="string"||!/^integration\/[A-Za-z0-9][A-Za-z0-9._/-]*$/.test(m.integration_ref)||m.integration_ref.includes("..")||m.integration_ref.includes("//")))return false;
 if(m.integration_sha!=null&&(typeof m.integration_sha!=="string"||!SHA.test(m.integration_sha)))return false;
 return true;
}
export function validProjectReport(x,now=Date.now()){
 const s=x?.state,p=s?.telemetry?.progress,at=Date.parse(x?.generated_at||"");
 return x?.schema_version===1&&x.complete===true&&Number.isFinite(at)&&at<=now+120000&&now-at<=AGE&&
 typeof s?.sha==="string"&&Array.isArray(s?.summary?.rows)&&Array.isArray(p?.phases)&&Array.isArray(s?.telemetry?.queue?.tasks)&&
 Number.isFinite(p?.implemented)&&Number.isFinite(p?.accepted)&&p.accepted>=0&&p.implemented>=p.accepted&&p.total>=p.implemented&&
  s.telemetry.registry&&Array.isArray(s.telemetry.registry.workers)&&validMission(s.telemetry.activity?.mission);
}
export async function getProjectReport(fetcher=fetch,now=()=>Date.now()){
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),12000);
 try{const sources=await getReportingSources(fetcher,now);const response=await fetcher(reportingFileUrl(sources,"project-state.json",now()),{cache:"no-store",signal:controller.signal});
 if(!response.ok)throw Error("Report HTTP "+response.status);
 const report=await response.json();if(!validProjectReport(report,now()))throw Error("Report missing, stale or invalid");
 return report.state;}finally{clearTimeout(timer)}
}
