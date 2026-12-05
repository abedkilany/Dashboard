// One centrally generated report. Do not recompute progress on the owner device.
import {getReportingSources,reportingFileUrl} from "./reporting-sources.js";
const AGE=30*60*1000;
export function validProjectReport(x,now=Date.now()){
 const s=x?.state,p=s?.telemetry?.progress,at=Date.parse(x?.generated_at||"");
 return x?.schema_version===1&&x.complete===true&&Number.isFinite(at)&&at<=now+120000&&now-at<=AGE&&
 typeof s?.sha==="string"&&Array.isArray(s?.summary?.rows)&&Array.isArray(p?.phases)&&Array.isArray(s?.telemetry?.queue?.tasks)&&
 Number.isFinite(p?.implemented)&&Number.isFinite(p?.accepted)&&p.accepted>=0&&p.implemented>=p.accepted&&p.total>=p.implemented&&
 s.telemetry.registry&&Array.isArray(s.telemetry.registry.workers);
}
export async function getProjectReport(fetcher=fetch,now=()=>Date.now()){
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),12000);
 try{const sources=await getReportingSources(fetcher,now);const response=await fetcher(reportingFileUrl(sources,"project-state.json",now()),{cache:"no-store",signal:controller.signal});
 if(!response.ok)throw Error("Report HTTP "+response.status);
 const report=await response.json();if(!validProjectReport(report,now()))throw Error("Report missing, stale or invalid");
 return report.state;}finally{clearTimeout(timer)}
}
