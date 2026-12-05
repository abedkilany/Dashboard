// Authored only. NOT_RUN. Owner authorization is required before execution.
import test from "node:test";
import assert from "node:assert/strict";
import {parseDecisionRecords} from "../../../docs/progress/report-records.js";

const evidence=id=>`https://github.com/abedkilany/Dashboard/issues/10#issuecomment-${id}`;
function comment({id,record,login="abedkilany"}){
 return {user:{login},html_url:evidence(id),body:`~~~dashboard-report\n${JSON.stringify(record)}\n~~~`};
}
function record(id,time,status="open",type="owner_request"){
 return {schema_version:"1.0",type,report_id:id,request_id:"DEC-01",timestamp_utc:time,status,issue_number:42,summary_ar:"قرار"};
}

test("decision parser accepts only owner-authored owner_request records",()=>{
 const rows=parseDecisionRecords([
  comment({id:1,record:record("one","2026-12-05T05:00:00Z")}),
  comment({id:2,record:record("sdk","2026-12-05T05:01:00Z","open","sdk")}),
  comment({id:3,record:record("third-party","2026-12-05T05:02:00Z"),login:"contributor"}),
 ]);
 assert.equal(rows.length,1);
 assert.equal(rows[0].type,"owner_request");
 assert.equal(rows[0].evidence,evidence(1));
});

test("latest duplicate decision record by report ID wins and malformed records are ignored",()=>{
 const rows=parseDecisionRecords([
  comment({id:1,record:record("same","2026-12-05T05:00:00Z")}),
  comment({id:2,record:record("same","2026-12-05T05:01:00Z","resolved")}),
  comment({id:3,record:record("bad","not-a-time")}),
 ]);
 assert.equal(rows.length,1);
 assert.equal(rows[0].status,"resolved");
 assert.equal(rows[0].evidence,evidence(2));
});
