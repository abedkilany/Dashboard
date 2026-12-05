// Parse owner-authored decision records for the independent decision inbox only.
import {REPO} from "./core.js";

const ACCOUNT=REPO.split("/")[0];
const BASE="https://github.com/"+REPO+"/";
const FENCE=/~~~dashboard-report\s*\n([\s\S]*?)\n~~~/g;
const validCommentUrl=value=>{
 if(typeof value!=="string"||!value.startsWith(BASE+"issues/"))return false;
 try{
  const url=new URL(value);
  return url.origin==="https://github.com"&&!url.username&&!url.password&&!url.search&&
   new RegExp("^/"+REPO+"/issues/\\d+$").test(url.pathname)&&
   /^#issuecomment-\d+$/.test(url.hash)&&url.href===value;
 }catch{return false;}
};

export function parseOwnerRequests(comments){
 const latest=new Map();
 for(const comment of comments){
  const url=comment.html_url||comment.url;
  if(comment.user?.login!==ACCOUNT||!validCommentUrl(url))continue;
  for(const match of String(comment.body||"").matchAll(FENCE)){
   try{
    const record=JSON.parse(match[1]),stamp=Date.parse(record.timestamp_utc);
    if(record.schema_version!=="1.0"||record.type!=="owner_request"||
       typeof record.request_id!=="string"||!record.request_id||record.request_id.length>180||
       !["open","resolved"].includes(record.status)||!Number.isFinite(stamp))continue;
    const previous=latest.get(record.request_id);
    if(!previous||stamp>=Date.parse(previous.timestamp_utc))latest.set(record.request_id,{...record,evidence:url});
   }catch{}
  }
 }
 return [...latest.values()];
}
