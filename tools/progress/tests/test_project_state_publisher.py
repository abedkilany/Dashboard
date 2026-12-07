"""Authored only: no execution until owner authorizes."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).parents[1]))
import publish_project_state as p

OLD="a"*40
HEAD="b"*40
class ReconciliationTests(unittest.TestCase):
    def test_unchanged_exact_sha_needs_no_network(self):
        self.assertTrue(p.unchanged(OLD,OLD,lambda _:self.fail("unexpected lookup")))
    def test_reporting_only_ancestor_retains_review(self):
        self.assertTrue(p.unchanged(OLD,HEAD,lambda _:{"status":"ahead","behind_by":0,"files":[{"filename":"tools/progress/publish_owner_inbox.py"}]}))
    def test_product_change_requires_review(self):
        self.assertFalse(p.unchanged(OLD,HEAD,lambda _:{"status":"ahead","behind_by":0,"files":[{"filename":"apps/dashboard/lib/main.dart"}]}))
    def test_divergence_and_truncated_diff_fail_closed(self):
        self.assertFalse(p.unchanged(OLD,HEAD,lambda _:{"status":"diverged","behind_by":1,"files":[]}))
        self.assertFalse(p.unchanged(OLD,HEAD,lambda _:{"status":"ahead","behind_by":0,"files":[{"filename":"tools/progress/publish_owner_inbox.py"}]*300}))
    def test_rename_from_product_path_requires_review(self):
        self.assertFalse(p.unchanged(OLD,HEAD,lambda _:{"status":"ahead","behind_by":0,"files":[{"filename":"tools/progress/publish_owner_inbox.py","previous_filename":"src/dashboard_api/main.py"}]}))
    def test_main_and_current_stacked_pr_bases_are_accepted(self):
        cfg={"stacked_pr_bases":["integration/w01-foundation"]}
        base={"repo":{"full_name":"abedkilany/Dashboard"},"ref":"main","sha":OLD}
        self.assertTrue(p.valid_pr_base(base,"abedkilany/Dashboard",cfg))
        stacked={**base,"ref":"integration/w01-foundation","sha":HEAD}
        self.assertTrue(p.valid_pr_base(stacked,"abedkilany/Dashboard",cfg,HEAD))
        self.assertFalse(p.valid_pr_base(stacked,"abedkilany/Dashboard",cfg,OLD))
        self.assertFalse(p.valid_pr_base({**stacked,"ref":"integration/other"},"abedkilany/Dashboard",cfg,HEAD))
        self.assertFalse(p.valid_pr_base(stacked,"fork/Dashboard",cfg,HEAD))
    def test_reporting_configuration_is_schema_checked(self):
        cfg={"schema_version":"1.0","repository":"abedkilany/Dashboard","report_registry_issue":10,
             "scope_path":"docs/roadmap/scope-v1.json","active_mission_id":"W02","mission_history":[
                 {"id":"W01-FINAL","parent_issue":11,"active_phase_ids":["P01"],"report_scope_id":"W01-FINAL","authorized_worker_roles":["integration_foundation","progress_dashboard","acceptance_readiness"],"integration_pr_number":21,"integration_ref":"integration/w01-foundation","integration_base_ref":"main"},
                 {"id":"W02","parent_issue":50,"active_phase_ids":["P02","P07"],"report_scope_id":"W02","authorized_worker_roles":["integration_foundation","progress_dashboard","acceptance_readiness"],"integration_pr_number":52,"integration_ref":"integration/w02-connectors","integration_base_ref":"integration/w01-foundation"}],
             "stacked_pr_bases":["integration/w01-foundation"]}
        self.assertTrue(p.valid_reporting_config(cfg))
        self.assertFalse(p.valid_reporting_config({**cfg,"scope_path":"../../scope.json"}))
        self.assertFalse(p.valid_reporting_config({**cfg,"mission_history":[cfg["mission_history"][0],{**cfg["mission_history"][1],"integration_pr_number":21}]}))
    def test_mission_integration_prs_are_bound_to_their_configured_refs(self):
        cfg={"stacked_pr_bases":["integration/w01-foundation"]}
        w01={"id":"W01-FINAL","integration_pr_number":21,"integration_ref":"integration/w01-foundation","integration_base_ref":"main"}
        w02={"id":"W02","integration_pr_number":52,"integration_ref":"integration/w02-connectors","integration_base_ref":"integration/w01-foundation"}
        repo={"full_name":"abedkilany/Dashboard"}
        pr21={"number":21,"state":"open","head":{"ref":w01["integration_ref"],"sha":HEAD,"repo":repo},
              "base":{"ref":"main","sha":OLD,"repo":repo}}
        pr52={"number":52,"state":"open","head":{"ref":w02["integration_ref"],"sha":HEAD,"repo":repo},
              "base":{"ref":w02["integration_base_ref"],"sha":OLD,"repo":repo}}
        self.assertTrue(p.valid_mission_integration_pr(pr21,w01,cfg,HEAD))
        self.assertTrue(p.valid_mission_integration_pr(pr52,w02,cfg,HEAD,OLD))
        self.assertEqual(p.integration_key(w01),"integration_w01_final")
        self.assertEqual(p.integration_key(w02),"integration_w02")
        self.assertFalse(p.valid_mission_integration_pr(pr21,w02,cfg,HEAD,OLD))
        self.assertFalse(p.valid_mission_integration_pr({**pr52,"head":{**pr52["head"],"ref":w01["integration_ref"]}},w02,cfg,HEAD,OLD))
        self.assertFalse(p.valid_mission_integration_pr({**pr52,"base":{**pr52["base"],"sha":HEAD}},w02,cfg,HEAD,OLD))
        self.assertFalse(p.valid_mission_integration_pr(pr52,w02,cfg,OLD,OLD))
    def test_latest_worker_delivery_overrides_assignment(self):
        base={"type":"worker","worker_id":"w","task_id":"P01-T03-L01"}
        earlier={**base,"timestamp_utc":"2026-12-05T04:00:00Z","status":"in_progress"}
        newer={**base,"timestamp_utc":"2026-12-05T05:00:00Z","status":"delivered"}
        self.assertEqual(p.latest([newer,earlier],"worker","worker_id")["w"]["status"],"delivered")
    def test_legacy_acceptance_is_distinct_from_unreviewed_claim(self):
        scope={"status":"approved","approval":{"state":"approved"},"scope_id":"scope","denominator_points":10,
               "phases":[{"id":"P01","name":"Foundation","points":10,"leaves":[{"id":"P01-T01-L01","points":10}]}]}
        progress,errors=p.reconcile(scope,[{"type":"delivery","leaf_id":"P01-T01-L01","scope_id":"scope","status":"implemented","timestamp_utc":"2026-12-05T05:00:00Z"}],lambda _:self.fail("unexpected lookup"))
        self.assertEqual(progress["implemented"],0)
        self.assertEqual(progress["accepted"],0)
    def test_missing_or_malformed_delivery_evidence_fails_closed(self):
        leaf = "P01-T01-L01"
        scope = {"status":"approved","approval":{"state":"approved"},"scope_id":"scope","denominator_points":10,
                 "phases":[{"id":"P01","name":"Foundation","points":10,"leaves":[{"id":leaf,"points":10}]}]}
        row = {"type":"delivery","leaf_id":leaf,"scope_id":"scope","status":"implemented",
               "timestamp_utc":"2026-12-05T05:00:00Z","test_authoring":"reviewed","pr_number":21,
               "integration_sha":OLD,"head_sha":OLD,"integration_ref":"integration/w01-foundation"}
        for evidence in ({}, {"evidence":None}, {"evidence":"https://example.invalid/issue"}):
            with self.subTest(evidence=evidence):
                progress, warnings = p.reconcile(scope,[{**row,**evidence}],lambda _:self.fail("unexpected lookup"))
                self.assertEqual(progress["implemented"],0)
                self.assertEqual(progress["accepted"],0)
                self.assertIn("Missing or malformed delivery evidence: "+leaf,warnings)
    def test_queue_distinguishes_registered_active_blocked_and_review_states(self):
        scope={"phases":[{"id":"P02","name":"Connectors","points":1,"leaves":[
            {"id":"P02-T01-L01","points":1,"depends_on":[]}]}]}
        progress={"evidence":[]}
        statuses={"registered":"assigned","active":"in_progress","blocked":"blocked",
                  "pending_lead_review":"delivered","owner_decision":"owner_decision_required"}
        for expected,reported in statuses.items():
            worker={"task_id":"P02-T01-L01","worker_id":"w","status":reported,
                    "timestamp_utc":"2026-12-05T11:00:00Z","evidence":"https://github.com/abedkilany/Dashboard/issues/10#issuecomment-1"}
            result=p.queue(scope,progress,[worker],{"currentTaskId":None},1796452800000)
            self.assertEqual(result["tasks"][0]["status"],expected)
    def test_queue_uses_per_task_reports_when_one_worker_has_multiple_assignments(self):
        scope={"phases":[{"id":"P02","name":"Connectors","points":2,"leaves":[
            {"id":"P02-T01-L01","points":1,"depends_on":[]},
            {"id":"P02-T02-L01","points":1,"depends_on":[]}]}]}
        mission={"tasks":[
            {"id":"P02-T01-L01","worker_id":"w","status":"in_progress","timestamp_utc":"2026-12-05T11:00:00Z"},
            {"id":"P02-T02-L01","worker_id":"w","status":"assigned","timestamp_utc":"2026-12-05T11:05:00Z"}]}
        result=p.queue(scope,{"evidence":[]},[],{"mission":mission,"currentTaskId":None},1796452800000)
        self.assertEqual([x["status"] for x in result["tasks"]],["active","registered"])

    def _reviewed_delivery_fixture(self):
        leaf="P01-T03-L01"
        ref="integration/w01-final"
        review_url=p.WEB+"issues/11#issuecomment-900"
        delivery={"type":"delivery","scope_id":"scope","leaf_id":leaf,"status":"implemented",
                  "test_authoring":"reviewed","timestamp_utc":"2026-12-05T05:00:00Z",
                  "integration_sha":OLD,"integration_ref":ref,"head_sha":OLD,"pr_number":21,
                  "manager_review_status":"reviewed","manager_review_evidence":review_url,
                  "evidence":p.WEB+"issues/10#issuecomment-902"}
        review={"type":"manager_review","scope_id":"scope","leaf_id":leaf,"status":"reviewed",
                "timestamp_utc":"2026-12-05T05:00:00Z","integration_sha":OLD,"integration_ref":ref,
                "manager_review_evidence":review_url}
        scope={"scope_id":"scope","status":"approved","approval":{"state":"approved"},
               "denominator_points":10,"phases":[{"id":"P01","name":"Foundation","points":10,
                                                   "leaves":[{"id":leaf,"points":10}]}]}
        notes={"/issues/comments/900":{"user":{"login":"abedkilany"},"html_url":review_url,
                                      "issue_url":p.API+"/issues/11",
                                      "body":f"MANAGER REVIEW: REVIEWED\n{leaf}\n{OLD}"}}
        pull={"state":"open","base":{"ref":"main","repo":{"full_name":p.REPO}},
              "head":{"repo":{"full_name":p.REPO},"ref":ref,"sha":OLD}}
        def get(url):
            if url in notes:
                return notes[url]
            if url=="/pulls/21":
                return pull
            if url=="/branches/integration%2Fw01-final":
                return {"commit":{"sha":OLD}}
            self.fail("unexpected lookup: "+url)
        return scope,[delivery,review],notes,pull,get

    def test_verified_reviewed_open_pr_counts_implementation_but_not_acceptance(self):
        scope,rows,_,_,get=self._reviewed_delivery_fixture()
        progress,warnings=p.reconcile(scope,rows,get,{"stacked_pr_bases":[]})
        self.assertEqual((progress["implemented"],progress["accepted"]),(10,0))
        self.assertEqual(warnings,[])

    def test_open_pr_must_match_main_base_repository_and_integration_ref(self):
        for change in (
            {"base":{"ref":"develop","repo":{"full_name":p.REPO}}},
            {"base":{"ref":"main","repo":{"full_name":"fork/Dashboard"}}},
            {"head":{"repo":{"full_name":"fork/Dashboard"},"ref":"integration/w01-final","sha":OLD}},
            {"head":{"repo":{"full_name":p.REPO},"ref":"integration/other","sha":OLD}},
            {"head":{"repo":{"full_name":p.REPO},"ref":"integration/w01-final","sha":HEAD}},
        ):
            with self.subTest(change=change):
                scope,rows,_,pull,get=self._reviewed_delivery_fixture()
                pull.update(change)
                def lookup(url):
                    if url=="/branches/develop":
                        return {"commit":{"sha":OLD}}
                    return get(url)
                progress,warnings=p.reconcile(scope,rows,lookup,{"stacked_pr_bases":[]})
                self.assertEqual((progress["implemented"],progress["accepted"]),(0,0))
                self.assertTrue(any("Pull request" in w or "integration" in w for w in warnings))

    def test_acceptance_requires_separate_owner_record_for_exact_integration_sha(self):
        scope,rows,notes,_,get=self._reviewed_delivery_fixture()
        url=p.WEB+"issues/11#issuecomment-901"
        leaf="P01-T03-L01"
        notes["/issues/comments/901"]={"user":{"login":"abedkilany"},"html_url":url,
                                      "issue_url":p.API+"/issues/11",
                                      "body":f"LEAD ACCEPTANCE\n{leaf}\n{OLD}"}
        acceptance={"type":"acceptance","scope_id":"scope","leaf_id":leaf,"status":"accepted",
                    "timestamp_utc":"2026-12-05T05:01:00Z","integration_sha":OLD,"lead_evidence":url}
        cfg={"stacked_pr_bases":[]}
        for invalid in ({**acceptance,"integration_sha":HEAD},
                        {**acceptance,"scope_id":"other"}):
            progress,_=p.reconcile(scope,rows+[invalid],get,cfg)
            self.assertEqual((progress["implemented"],progress["accepted"]),(10,0))
        progress,warnings=p.reconcile(scope,rows+[acceptance],get,cfg)
        self.assertEqual((progress["implemented"],progress["accepted"]),(10,10))
        self.assertEqual(warnings,[])
