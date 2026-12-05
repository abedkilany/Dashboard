// Independent read-only owner inbox. Central publication is preferred over browser API calls.
import {getPages,summarizeDecisionIssues,REPO} from "./core.js";
import {parseDecisionRecords} from "./report-records.js";
import {getReportingSources,reportingFileUrl} from "./reporting-sources.js";
export {validReportingSources} from "./reporting-sources.js";
const BASE="https://github.com/"+REPO+"/";
const API="https://api.github.com/repos/"+REPO;
export const INBOX_MAX_AGE=30*60*1000;
const SKEW=2*60*1000;
const validUrl=url=>typeof url==="string"&&url.startsWith(BASE+"issues/");
export function validInbox(s,now=Date.now()){
 if(!s||s.schema_version!==1||s.complete!==true||!Array.isArray(s.requests))return false;
 const at=Date.parse(s.generated_at);
 return Number.isFinite(at)&&at<=now+SKEW&&now-at<=INBOX_MAX_AGE&&s.requests.every(r=>r&&typeof r.title==="string"&&validUrl(r.url));
}
export function selectInbox(state,now=Date.now()){
 const snapshot=state?.snapshot;
 const structurallyValid=snapshot?.schema_version===1&&snapshot?.complete===true&&Array.isArray(snapshot.requests);
 const requests=structurallyValid?snapshot.requests.filter(r=>r&&typeof r.title==="string"&&validUrl(r.url)):[];
 const current=state?.ok===true&&validInbox(snapshot,now);
 return {requests,current,at:structurallyValid?snapshot.generated_at:null,source:snapshot?.source,error:state?.error||null};
}
export function mergeRequests(issues,records){
 const requests=summarizeDecisionIssues(issues).map(i=>({number:i.number,title:String(i.title),url:i.html_url,at:i.created_at}));
 const latest=new Map();
 for(const r of records.filter(r=>r.type==="owner_request"&&typeof r.request_id==="string"&&["open","resolved"].includes(r.status)).sort((a,b)=>Date.parse(a.timestamp_utc)-Date.parse(b.timestamp_utc)))latest.set(r.request_id,r);
 for(const r of latest.values()){
  if(r.status!=="open"||!validUrl(r.evidence))continue;
  const existing=requests.find(d=>Number.isInteger(r.issue_number)&&d.number===r.issue_number);
  if(existing){if(r.summary_ar)existing.title=String(r.summary_ar);continue;}
  requests.push({number:r.issue_number||null,title:String(r.summary_ar||r.summary||"طلب قرار من المدير"),url:r.evidence,at:r.timestamp_utc});
 }
 return requests;
}
async function timedFetch(url,fetcher,ms,options={}){
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),ms);
 try{return await fetcher(url,{...options,signal:controller.signal});}finally{clearTimeout(timer);}
}
export async function collectOwnerInbox(previous=null,fetcher=fetch,now=()=>Date.now()){
 let error;
 try{
  const sources=await getReportingSources(fetcher,now);
  const response=await timedFetch(reportingFileUrl(sources,"owner-inbox.json",now()),fetcher,12000,{cache:"no-store"});
  if(!response.ok)throw Error("Report HTTP "+response.status);
  const snapshot=await response.json();
  if(!validInbox(snapshot,now()))throw Error("Report missing, stale or invalid");
  const prior=previous?.snapshot;
  if(previous?.ok===true&&validInbox(prior,now())&&Date.parse(prior.generated_at)>Date.parse(snapshot.generated_at))return {ok:true,snapshot:prior,checked_at:now()};
  return {ok:true,snapshot,checked_at:now()};
 }catch(e){error=String(e.message||e)}
 // Fallback fetches only the two decision sources, not trees, commits, SDK or metrics.
 try{
  const sources=await getReportingSources(fetcher,now);
  const bounded=(url,options)=>timedFetch(url,fetcher,12000,options);
  const [issues,comments]=await Promise.all([getPages(API+"/issues?state=open&per_page=100",bounded),getPages(API+"/issues/"+sources.registry_issue+"/comments?per_page=100",bounded)]);
  const snapshot={schema_version:1,complete:true,source:"direct-decision-fallback",generated_at:new Date(now()).toISOString(),requests:mergeRequests(issues,parseDecisionRecords(comments))};
  if(!validInbox(snapshot,now()))throw Error("Invalid decision snapshot");
  return {ok:true,snapshot,checked_at:now()};
 }catch(e){return {ok:false,snapshot:previous?.snapshot||null,checked_at:now(),error:error+" / "+String(e.message||e)}}
}
