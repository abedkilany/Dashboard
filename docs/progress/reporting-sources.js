// Shared, read-only source registry for the browser reporting clients.
const REPO="abedkilany/Dashboard";
const CONFIG_URL=new URL("./reporting-sources.json",import.meta.url).href;
const MAX_AGE=5*60*1000;
let cached=null,loadedAt=0;

export function validReportingSources(s){return !!s&&Object.keys(s).sort().join(",")==="integration_pr,manager_issue,mission_id,mission_leaf_ids,preview_pr,registry_issue,report_branch,schema_version"&&s.schema_version===1&&typeof s.mission_id==="string"&&/^W\d{2}$/.test(s.mission_id)&&
 Array.isArray(s.mission_leaf_ids)&&s.mission_leaf_ids.length>0&&s.mission_leaf_ids.every(x=>typeof x==="string"&&/^P\d{2}-T\d{2}-L\d{2}$/.test(x))&&new Set(s.mission_leaf_ids).size===s.mission_leaf_ids.length&&
 Number.isInteger(s.registry_issue)&&s.registry_issue>0&&Number.isInteger(s.manager_issue)&&s.manager_issue>0&&s.registry_issue!==s.manager_issue&&
 Number.isInteger(s.preview_pr)&&s.preview_pr>0&&Number.isInteger(s.integration_pr)&&s.integration_pr>0&&s.preview_pr!==s.integration_pr&&
 typeof s.report_branch==="string"&&/^reports\/[A-Za-z0-9][A-Za-z0-9._/-]*$/.test(s.report_branch)&&!s.report_branch.includes("..")&&!s.report_branch.includes("//");}

export async function getReportingSources(fetcher=fetch,now=()=>Date.now()){
 const time=now();if(cached&&time-loadedAt<=MAX_AGE)return cached;
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),12000);
 try{
  const response=await fetcher(CONFIG_URL+"?v="+Math.floor(time/60000),{cache:"no-store",signal:controller.signal});
  if(!response.ok)throw Error("Source configuration HTTP "+response.status);
  const sources=await response.json();if(!validReportingSources(sources))throw Error("Invalid reporting-source configuration");
  cached=sources;loadedAt=now();return cached;
 }finally{clearTimeout(timer);}
}

export function reportingFileUrl(sources,name,now=Date.now()){
 if(!validReportingSources(sources)||!/^[-a-z0-9]+\.json$/.test(name))throw Error("Invalid reporting source URL");
 const branch=sources.report_branch.split("/").map(encodeURIComponent).join("/");
 return `https://raw.githubusercontent.com/${REPO}/refs/heads/${branch}/${name}?v=${Math.floor(now/60000)}`;
}
