// Shared decision-fallback and display helpers. Project telemetry comes from the central report.
export const REPO="abedkilany/Dashboard";
export const UNAVAILABLE="Not available";

const DECISION_TITLE=/(?:\bDEC-\d+|\bDR-\d+|decision request|owner decision required|owner action required|owner approval required)/i;
const DECISION_LABEL=/^(owner-decision|required-owner-action|owner-action-required|decision-request)$/i;

export function summarizeDecisionIssues(issues){
 return issues.filter(i=>!i.pull_request&&i.state==="open"&&(DECISION_TITLE.test(i.title||"")||(i.labels||[]).some(label=>DECISION_LABEL.test(typeof label==="string"?label:label.name||""))));
}

export function freshness(last,now=Date.now(),threshold=15*60*1000){
 return Number.isFinite(last)?(now-last>threshold?"Stale":"Fetched"):"Unavailable";
}

export function formatBytes(bytes){if(!Number.isFinite(bytes))return UNAVAILABLE;return bytes<1024?bytes+" B":bytes<1048576?(bytes/1024).toFixed(1)+" KB":(bytes/1048576).toFixed(1)+" MB";}

export async function getJson(url,fetcher=fetch){
 const response=await fetcher(url,{headers:{Accept:"application/vnd.github+json"}});
 if(!response.ok)throw new Error("GitHub HTTP "+response.status);
 return {data:await response.json(),link:response.headers.get("Link")||""};
}

export async function getPages(url,fetcher=fetch){
 const initial=new URL(url),repoPrefix="/repos/"+REPO;
 if(initial.origin!=="https://api.github.com"||!initial.pathname.startsWith(repoPrefix+"/issues"))throw new Error("Invalid decision source URL");
 const collectionTail=initial.pathname.slice(repoPrefix.length);
 let next=url,all=[],pages=0;
 while(next){
  if(++pages>20)throw new Error("Pagination limit reached; data incomplete");
  const {data,link}=await getJson(next,fetcher);
  if(!Array.isArray(data))throw new Error("Expected a GitHub list");
  all.push(...data);
  next=link.match(/<([^>]+)>;\s*rel="next"/)?.[1]||null;
  if(next){
   const pageUrl=new URL(next),numericRepoTail=pageUrl.pathname.match(/^\/repositories\/\d+(\/issues(?:\/\d+\/comments)?)$/)?.[1];
   if(pageUrl.origin!==initial.origin||(pageUrl.pathname!==initial.pathname&&numericRepoTail!==collectionTail))throw new Error("Invalid pagination URL");
  }
 }
 return all;
}
