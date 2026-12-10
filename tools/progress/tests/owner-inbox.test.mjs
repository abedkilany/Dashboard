// Authored only; do not execute without owner's explicit authorization.
import test from "node:test";
import assert from "node:assert/strict";
import {validInbox,validReportingSources,selectInbox,mergeRequests,collectOwnerInbox} from "../../../docs/progress/owner-inbox.js";
const now=Date.parse("2026-12-05T05:05:00Z");
const base="https://github.com/abedkilany/Dashboard/issues/";
const fresh={schema_version:1,complete:true,generated_at:new Date(now).toISOString(),source:"github-reporting-workflow",requests:[]};
test("independent fresh empty snapshot supports clear state regardless of metrics",()=>{
 assert.equal(selectInbox({ok:true,snapshot:fresh},now).current,true);
 assert.equal(selectInbox({ok:true,snapshot:fresh},now).requests.length,0);
});
test("stale empty or failed snapshot is unknown, not clear",()=>{
 assert.equal(selectInbox({ok:true,snapshot:{...fresh,generated_at:new Date(now-31*60000).toISOString()}},now).current,false);
 assert.equal(selectInbox({ok:false,snapshot:fresh},now).current,false);
});
test("stale open request remains visible without claiming freshness",()=>{
 const s={...fresh,requests:[{title:"DEC-1",url:base+"44"}]};
 const result=selectInbox({ok:false,snapshot:s},now);
 assert.equal(result.current,false);assert.equal(result.requests.length,1);
});
test("reject external links and future timestamp beyond clock tolerance",()=>{
 assert.equal(validInbox({...fresh,requests:[{title:"malicious",url:"https://example.com"}]},now),false);
 assert.equal(validInbox({...fresh,generated_at:new Date(now+3*60000).toISOString()},now),false);
});
test("source registry accepts distinct positive W01 sources and rejects unsafe identifiers",()=>{
 const config={schema_version:1,mission_id:"W01",mission_leaf_ids:["P01-T03-L01"],registry_issue:10,manager_issue:11,preview_pr:9,integration_pr:21,report_branch:"reports/owner-inbox"};
 assert.equal(validReportingSources(config),true);
 assert.equal(validReportingSources({...config,registry_issue:0}),false);
 assert.equal(validReportingSources({...config,report_branch:"https://example.com"}),false);
});
test("fresh publisher snapshot needs exactly one fetch and no GitHub API calls",async()=>{
 const urls=[],config={schema_version:1,mission_id:"W01",mission_leaf_ids:["P01-T03-L01"],registry_issue:10,manager_issue:11,preview_pr:9,integration_pr:21,report_branch:"reports/owner-inbox"};
 const state=await collectOwnerInbox(null,async url=>{urls.push(url);return {ok:true,json:async()=>url.includes("reporting-sources.json")?config:fresh}},()=>now);
 assert.equal(state.ok,true);assert.equal(urls.length,2);assert.match(urls[0],/reporting-sources\.json/);assert.match(urls[1],/owner-inbox\.json/);
});
test("failed publisher and fallback preserve previously known requests",async()=>{
 const snapshot={...fresh,requests:[{title:"DEC-1",url:base+"44"}]};
 const state=await collectOwnerInbox({ok:true,snapshot},async()=>({ok:false,status:403}),()=>now);
 assert.equal(state.ok,false);assert.equal(selectInbox(state,now).requests.length,1);
});
test("open issue remains open despite separately resolved registry record",()=>{
 const issue={number:44,state:"open",title:"DEC-1",html_url:base+"44",labels:[]};
 const record={type:"owner_request",status:"resolved",request_id:"DEC-1",issue_number:44,timestamp_utc:fresh.generated_at,evidence:base+"10#issuecomment-1"};
 assert.equal(mergeRequests([issue],[record]).length,1);
});
