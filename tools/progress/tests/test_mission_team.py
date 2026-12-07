"""Source-authored regression cases; execution requires owner authorization."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).parents[1]))
import publish_project_state as p

NOW=1796452800000
T1="2026-12-05T06:00:00Z"
T2="2026-12-05T06:10:00Z"
T3="2026-12-05T06:20:00Z"
ROLES=["integration_foundation","progress_dashboard","acceptance_readiness"]
CONFIG={"active_mission_id":"W02","mission_history":[{"id":"W01-FINAL","parent_issue":11,"active_phase_ids":["P01"],"report_scope_id":"W01-FINAL","authorized_worker_roles":ROLES},
                          {"id":"W02","parent_issue":50,"active_phase_ids":["P02","P07"],"report_scope_id":"W02","authorized_worker_roles":ROLES}]}
W01_CONFIG={**CONFIG,"active_mission_id":"W01-FINAL"}

def worker(scope,worker_id,task,status,stamp):
    return dict(type="worker",scope_id=scope,worker_id=worker_id,task_id=task,status=status,timestamp_utc=stamp)
def checkpoint(mission,stamp,status="active"):
    return dict(type="manager_checkpoint",mission=mission,timestamp_utc=stamp,status=status,evidence="https://github.com/abedkilany/Dashboard/issues/10#issuecomment-1")
class MissionTests(unittest.TestCase):
    def test_old_cloud_workers_do_not_appear_in_active_roster(self):
        rows=[worker("DASHBOARD-DEV-v1","/root/progress_dashboard","P01-T03-L01","delivered",T3),
              worker("DASHBOARD-DEV-v1","/root/unlisted_worker","P01-T04-L01","in_progress",T3),
              checkpoint("W01-FINAL",T1),worker("W01-FINAL","integration_foundation","W01F-W1","in_progress",T2)]
        workers,events,activity=p.team(rows,NOW,W01_CONFIG)
        self.assertEqual([w["worker_id"] for w in workers],["integration_foundation"])
        self.assertEqual(len(events),2)
        self.assertIn("progress_dashboard",[event["worker_id"] for event in events])
        self.assertEqual(activity["managerCheckpoint"]["status"],"active")
    def test_review_checkpoint_without_mission_inherits_active_mission(self):
        rows=[checkpoint("W01-FINAL",T1),dict(type="manager_checkpoint",timestamp_utc=T2,status="integrated_pending_final_review"),
              worker("W01-FINAL","/root/integration_foundation","W01F-W1","in_progress",T2)]
        m=p.mission_state(rows,NOW,W01_CONFIG)
        self.assertEqual(m["id"],"W01-FINAL")
        self.assertEqual(m["checkpoint_status"],"integrated_pending_final_review")
        self.assertEqual(m["tasks"][0]["worker_id"],"integration_foundation")
    def test_assignment_counts_deduplicate_revisions_and_exclude_old_scope(self):
        rows=[checkpoint("W01-FINAL",T1),worker("W01-FINAL","integration_foundation","W01F-W1","in_progress",T1),
              worker("W01-FINAL","integration_foundation","W01F-W1","reviewed",T2),
              worker("W01-FINAL","integration_foundation","W01F-W2","assigned",T3),
              worker("DASHBOARD-DEV-v1","progress_dashboard","P01-T03-L01","delivered",T3)]
        m=p.mission_state(rows,NOW,W01_CONFIG)
        self.assertEqual((m["delivered"],m["registered"]),(1,2))
    def test_explicit_new_mission_switches_roster(self):
        rows=[checkpoint("W01-FINAL",T1),worker("W01-FINAL","integration_foundation","W01F-W1","delivered",T2),
              checkpoint("W02",T3),worker("W02","progress_dashboard","W02-W1","in_progress",T3)]
        workers,_,activity=p.team(rows,NOW,CONFIG)
        self.assertEqual([w["worker_id"] for w in workers],["progress_dashboard"])
        self.assertEqual(activity["mission"]["id"],"W02")
    def test_terminal_checkpoint_does_not_claim_manager_active(self):
        rows=[checkpoint("W01-FINAL",T1),checkpoint("W01-FINAL",T2,"completed")]
        self.assertEqual(p.team(rows,NOW,W01_CONFIG)[2]["managerCheckpoint"]["status"],"cleared")
    def test_config_routes_w02_to_p02_and_security_prerequisite_p07(self):
        rows=[checkpoint("W01-FINAL",T1),checkpoint("W02",T2)]
        m=p.mission_state(rows,NOW,CONFIG)
        self.assertEqual((m["parent_issue"],m["active_phase_ids"]),(50,["P02","P07"]))
    def test_owner_decision_and_checkpoint_status_are_distinct(self):
        rows=[checkpoint("W02",T1,"owner_decision_required"),
              dict(type="owner_request",request_id="DEC-1",status="open",timestamp_utc=T1,evidence="https://github.com/abedkilany/Dashboard/issues/50#issuecomment-2")]
        m=p.mission_state(rows,NOW,CONFIG)
        self.assertEqual(m["status"],"owner_decision")
        self.assertEqual(m["owner_decisions"][0]["request_id"],"DEC-1")
    def test_pending_lead_review_is_not_completed(self):
        rows=[checkpoint("W02",T1,"awaiting_lead_review")]
        self.assertEqual(p.mission_state(rows,NOW,CONFIG)["status"],"pending_lead_review")
    def test_late_historical_checkpoint_does_not_displace_active_mission(self):
        rows=[checkpoint("W02",T1),checkpoint("W01-FINAL",T3,"integrated_pending_final_review")]
        self.assertEqual(p.mission_state(rows,NOW,CONFIG)["id"],"W02")
    def test_unregistered_worker_role_is_excluded(self):
        rows=[checkpoint("W02",T1),worker("W02","unlisted_worker","P02-T01-L01","in_progress",T2),
              worker("W02","integration_foundation","P02-T01-L01","assigned",T3)]
        workers,events,activity=p.team(rows,NOW,CONFIG)
        self.assertEqual([w["worker_id"] for w in workers],["integration_foundation"])
        self.assertEqual([r["worker_id"] for r in events],["integration_foundation"])
        self.assertEqual(activity["mission"]["registered"],1)
    def test_root_alias_normalizes_before_roster_task_and_event_deduplication(self):
        rows=[checkpoint("W02",T1),
              worker("W02","/root/progress_dashboard","P02-T01-L01","in_progress",T2),
              worker("W02","progress_dashboard","P02-T01-L01","in_progress",T2)]
        workers,events,activity=p.team(rows,NOW,CONFIG)
        self.assertEqual(p.canonical_worker_role("/root/progress_dashboard",ROLES),"progress_dashboard")
        self.assertIsNone(p.canonical_worker_role("root/progress_dashboard",ROLES))
        self.assertEqual([w["worker_id"] for w in workers],["progress_dashboard"])
        self.assertEqual([r["worker_id"] for r in events],["progress_dashboard"])
        self.assertEqual(len(activity["mission"]["tasks"]),1)
        self.assertEqual(activity["mission"]["tasks"][0]["worker_id"],"progress_dashboard")
    def test_root_alias_does_not_authorize_an_unlisted_role(self):
        rows=[checkpoint("W02",T1),worker("W02","/root/not_authorized","P02-T01-L01","in_progress",T2)]
        workers,events,activity=p.team(rows,NOW,CONFIG)
        self.assertEqual(workers,[])
        self.assertEqual(events,[])
        self.assertEqual(activity["mission"]["registered"],0)


class DynamicRouteTests(unittest.TestCase):
    def test_new_route_needs_no_static_config_edit_and_late_checkpoint_does_not_revert(self):
        cfg={**CONFIG,"schema_version":"1.0","repository":p.REPO,"report_registry_issue":10,
             "scope_path":"docs/roadmap/scope-v1.json","stacked_pr_bases":["integration/w01-foundation"],
             "mission_history":[{**CONFIG["mission_history"][0],"integration_pr_number":21,
                 "integration_ref":"integration/w01-foundation","integration_base_ref":"main"},
                 {**CONFIG["mission_history"][1],"integration_pr_number":52,
                 "integration_ref":"integration/w02-connectors","integration_base_ref":"integration/w01-foundation"}]}
        route={"id":"W03","parent_issue":53,"active_phase_ids":["P03"],"active_leaf_ids":["P03-T01-L01"],
               "report_scope_id":"W03","authorized_worker_roles":ROLES,"integration_ref":"integration/w03-discovery",
               "integration_base_ref":"integration/w02-connectors"}
        rows=[dict(type="mission_route",timestamp_utc=T1,route=route),
              checkpoint("W03",T2),checkpoint("W02",T3)]
        issues=[{"number":53,"title":"W03 — discovery","user":{"login":"abedkilany"}}]
        scope={"phases":[{"leaves":[{"id":"P03-T01-L01"}]}]}
        def get(path):
            if path.startswith("/branches/"): return {"commit":{"sha":"a"*40}}
            if path.startswith("/compare/"): return {"status":"identical","behind_by":0}
            if path.startswith("/pulls?"): return []
            raise AssertionError(path)
        effective,warnings=p.resolve_mission_routes(cfg,rows,issues,scope,get,NOW)
        self.assertEqual(warnings,[])
        self.assertEqual(effective["active_mission_id"],"W03")
        self.assertIsNone(effective["mission_history"][-1]["integration_pr_number"])
        self.assertEqual(p.mission_state(rows,NOW,effective)["id"],"W03")
        bad,_=p.resolve_mission_routes(cfg,rows,[{**issues[0],"user":{"login":"stranger"}}],scope,get,NOW)
        self.assertEqual(bad["active_mission_id"],"W02")

    def test_w08_final_readiness_routes_only_to_complete_approved_p09(self):
        previous={"id":"W07","parent_issue":82,"active_phase_ids":["P07","P08"],
                  "report_scope_id":"W07","authorized_worker_roles":ROLES,
                  "integration_ref":"integration/w07-integration-deployment",
                  "integration_base_ref":"integration/w06-dashboard-builder",
                  "integration_pr_number":83}
        cfg={"schema_version":"1.0","repository":p.REPO,"report_registry_issue":10,
             "scope_path":"docs/roadmap/scope-v1.json","active_mission_id":"W07",
             "mission_history":[previous],"stacked_pr_bases":["integration/w06-dashboard-builder"]}
        leaves=[f"P09-T{i:02d}-L01" for i in range(1,6)]
        route={"id":"W08","parent_issue":100,"active_phase_ids":["P09"],
               "active_leaf_ids":leaves,"report_scope_id":"W08","authorized_worker_roles":ROLES,
               "integration_ref":"integration/w08-final-readiness",
               "integration_base_ref":previous["integration_ref"]}
        scope={"phases":[{"leaves":[{"id":leaf} for leaf in leaves]}]}
        issues=[{"number":100,"title":"W08 — Final readiness","user":{"login":"abedkilany"}}]
        def get(path):
            if path.startswith("/branches/"): return {"commit":{"sha":"a"*40}}
            if path.startswith("/compare/"): return {"status":"identical","behind_by":0}
            if path.startswith("/pulls?"): return []
            raise AssertionError(path)
        effective,warnings=p.resolve_mission_routes(cfg,[dict(type="mission_route",timestamp_utc=T1,route=route)],issues,scope,get,NOW)
        self.assertEqual(warnings,[])
        self.assertEqual(effective["active_mission_id"],"W08")
        self.assertEqual(effective["mission_history"][-1]["active_phase_ids"],["P09"])
        bad={**route,"active_leaf_ids":leaves[:-1]}
        rejected,warnings=p.resolve_mission_routes(cfg,[dict(type="mission_route",timestamp_utc=T1,route=bad)],issues,scope,get,NOW)
        self.assertEqual(rejected["active_mission_id"],"W07")
        self.assertEqual(warnings,["Rejected mission route: W08"])


class CheckpointEvidenceTests(unittest.TestCase):
    def test_checkpoint_missing_route_does_not_grant_credit(self):
        self.assertEqual(p.reviewed_checkpoint({"id":"W04","active_leaf_ids":[]},{},lambda _:None),({},[],None))

    def test_checkpoint_credit_is_scope_bound_and_not_acceptance(self):
        import base64
        head="a"*40
        base="b"*40
        leaf="P04-T01-L01"
        mission={"id":"W04","active_leaf_ids":[leaf],"integration_pr_number":57,
                 "integration_ref":"integration/w04-sync","integration_base_ref":"integration/w03-discovery"}
        body=f"- Current integration head: `{head}`\n- Current reviewed W04 progress: 15/15 mission points\nCheckpoint timestamp: `{T1}`\n| {leaf} | 15 | manager-reviewed implemented at {head} | dependencies |"
        pr={"number":57,"state":"open","user":{"login":"abedkilany"},
            "head":{"ref":mission["integration_ref"],"sha":head,"repo":{"full_name":p.REPO}},
            "base":{"ref":mission["integration_base_ref"],"sha":base,"repo":{"full_name":p.REPO}}}
        def get(path):
            if path=="/pulls/57": return pr
            if path.startswith("/branches/"): return {"commit":{"sha":head if "w04" in path else base}}
            if path.startswith("/contents/"): return {"content":base64.b64encode(body.encode()).decode()}
            raise AssertionError(path)
        scope={"phases":[{"leaves":[{"id":leaf,"points":15}]}]}
        ev,warnings,_=p.reviewed_checkpoint(mission,scope,get)
        self.assertEqual(warnings,[])
        self.assertEqual(ev[leaf]["points"],15)
        self.assertFalse(ev[leaf]["accepted"])
        self.assertEqual(ev[leaf]["execution_status"],"NOT_RUN")
        bad,errors,_=p.reviewed_checkpoint(mission,{"phases":[{"leaves":[{"id":leaf,"points":20}]}]},get)
        self.assertEqual(bad,{})
        self.assertTrue(errors)

    def test_future_worker_and_checkpoint_reports_do_not_enter_mission_counts(self):
        future="2026-12-05T15:00:00Z"
        rows=[checkpoint("W01-FINAL",T1),
              worker("W01-FINAL",ROLES[0],"W01F-W1","reviewed",T2),
              worker("W01-FINAL",ROLES[1],"W01F-W2","in_progress",future),
              checkpoint("W01-FINAL",future,"completed")]
        mission=p.mission_state(rows,NOW,W01_CONFIG)
        workers,events,activity=p.team(rows,NOW,W01_CONFIG)
        self.assertEqual((mission["checkpoint_status"],mission["registered"],mission["delivered"]),("active",1,1))
        self.assertEqual([w["worker_id"] for w in workers],[ROLES[0]])
        self.assertEqual([e["task_id"] for e in events],["W01F-W1"])
        self.assertEqual(activity["managerCheckpoint"]["status"],"active")

    def test_future_dated_in_progress_worker_is_not_active(self):
        leaf="P01-T03-L01"
        scope={"scope_id":"scope","phases":[{"id":"P01","name":"Foundation","leaves":[
            {"id":leaf,"points":10,"depends_on":[]}]}]}
        future=worker("W01-FINAL",ROLES[0],leaf,"in_progress","2026-12-05T15:00:00Z")
        activity={"currentTaskId":None,"mission":{"active_phase_ids":["P01"]}}
        task=p.queue(scope,{"evidence":[]},[future],activity,NOW)["tasks"][0]
        self.assertEqual(task["status"],"stale")
        self.assertTrue(task["worker_stale"])
        observed=worker("W01-FINAL",ROLES[0],leaf,"reviewed",T2)
        task=p.queue(scope,{"evidence":[]},[observed,future],activity,NOW)["tasks"][0]
        self.assertEqual(task["status"],"pending_lead_review")
        self.assertEqual(task["report_time"],T2)
