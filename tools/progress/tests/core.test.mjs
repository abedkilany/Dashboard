// Authored only. NOT_RUN. Owner authorization is required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import {summarizeDecisionIssues,freshness,formatBytes,getJson,getPages} from "../../../docs/progress/core.js";

test("decision fallback selects only open owner-decision issues",()=>{
 const requests=summarizeDecisionIssues([
  {number:1,title:"DEC-01 owner decision required",state:"open"},
  {number:2,title:"Routine delivery",state:"open",labels:[{name:"owner-decision"}]},
  {number:3,title:"DR-02",state:"closed"},
  {number:4,title:"Routine pull request",state:"open",pull_request:{},labels:[{name:"owner-decision"}]},
 ]);
 assert.deepEqual(requests.map(x=>x.number),[1,2]);
});

test("central report timestamps distinguish stale and unavailable values",()=>{
 assert.equal(freshness(null,1000),"Unavailable");
 assert.equal(freshness(0,1000000),"Stale");
 assert.equal(freshness(1000,1000),"Fetched");
 assert.equal(formatBytes(1024),"1.0 KB");
 assert.equal(formatBytes(null),"Not available");
});

const response=(data,link="",status=200)=>({ok:status===200,status,headers:{get:()=>link},json:async()=>data});
test("decision fallback pagination stays on the same repository collection",async()=>{
 const url="https://api.github.com/repos/abedkilany/Dashboard/issues?state=open&per_page=100";
 const pages=await getPages(url,async current=>current===url?response([1],'<https://api.github.com/repositories/1483961682/issues?state=open&per_page=100&page=2>; rel="next"'):response([2]));
 assert.deepEqual(pages,[1,2]);
 await assert.rejects(()=>getPages(url,async()=>response([1],'<https://api.github.com/repos/another/repo/issues?page=2>; rel="next"')),/Invalid pagination URL/);
 await assert.rejects(()=>getPages("https://api.github.com/repos/another/repo/issues",async()=>response([])),/Invalid decision source URL/);
});

test("GitHub API failures remain errors instead of becoming empty decision data",async()=>{
 await assert.rejects(()=>getJson("https://api.github.com/repos/abedkilany/Dashboard/issues",async()=>response({},"",403)),/403/);
});
