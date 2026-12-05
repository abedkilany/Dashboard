// Parse only decision-request records for the independent owner-inbox fallback.
const REPO="abedkilany/Dashboard";
const OWNER="abedkilany";
const SAFE_COMMENT=new RegExp("^https://github\\.com/"+REPO.replace("/","\\/")+"/issues/\\d+#issuecomment-\\d+$");

export function parseDecisionRecords(comments){
 const latest=new Map();
 for(const comment of comments){
  const evidence=comment.html_url||comment.url;
  if(comment.user?.login!==OWNER||typeof evidence!=="string"||!SAFE_COMMENT.test(evidence))continue;
  for(const match of String(comment.body||"").matchAll(/~~~dashboard-report\s*\n([\s\S]*?)\n~~~/g)){
   try{
    const record=JSON.parse(match[1]);
    const time=Date.parse(record.timestamp_utc);
    if(record.schema_version!=="1.0"||record.type!=="owner_request"||typeof record.report_id!=="string"||record.report_id.length>180||
       typeof record.request_id!=="string"||!record.request_id||record.request_id.length>180||!Number.isFinite(time)||!(["open","resolved"].includes(record.status)))continue;
    const old=latest.get(record.report_id);
    if(!old||time>=old.time)latest.set(record.report_id,{record,evidence,time});
   }catch{}
  }
 }
 return [...latest.values()].map(({record,evidence})=>({...record,evidence}));
}
