// Authored only; owner authorization required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import {validReportingSources,reportingFileUrl} from "../../../docs/progress/reporting-sources.js";
const config={schema_version:1,mission_id:"W01",mission_leaf_ids:["P01-T03-L01"],registry_issue:10,manager_issue:11,preview_pr:9,integration_pr:21,report_branch:"reports/owner-inbox"};
test("source registry selects a safe configured reporting branch",()=>{
 assert.equal(validReportingSources(config),true);
 assert.equal(reportingFileUrl({...config,report_branch:"reports/next-mission"},"project-state.json",60000),"https://raw.githubusercontent.com/abedkilany/Dashboard/refs/heads/reports/next-mission/project-state.json?v=1");
 assert.throws(()=>reportingFileUrl({...config,report_branch:"reports/../main"},"owner-inbox.json"));
});
