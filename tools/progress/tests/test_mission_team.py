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

def worker(scope,worker_id,task,status,stamp):
    return dict(type="worker",scope_id=scope,worker_id=worker_id,task_id=task,status=status,timestamp_utc=stamp)
def checkpoint(mission,stamp,status="active"):
    return dict(type="manager_checkpoint",mission=mission,timestamp_utc=stamp,status=status,evidence="https://github.com/abedkilany/Dashboard/issues/10#issuecomment-1")
class MissionTests(unittest.TestCase):
    def test_old_cloud_workers_do_not_appear_in_active_roster(self):
        rows=[worker("DASHBOARD-DEV-v1","old","P01-T03-L01","delivered",T3),
              checkpoint("W01-FINAL",T1),worker("W01-FINAL","new","W01F-W1","in_progress",T2)]
        workers,events,activity=p.team(rows,[],{},NOW)
        self.assertEqual([w["worker_id"] for w in workers],["new"])
        self.assertEqual(len(events),2)
        self.assertEqual(activity["managerCheckpoint"]["status"],"active")
    def test_review_checkpoint_without_mission_inherits_active_mission(self):
        rows=[checkpoint("W01-FINAL",T1),dict(type="manager_checkpoint",timestamp_utc=T2,status="integrated_pending_final_review"),
              worker("W01-FINAL","new","W01F-W1","in_progress",T2)]
        m=p.mission_state(rows,NOW)
        self.assertEqual(m["id"],"W01-FINAL")
        self.assertEqual(m["checkpoint_status"],"integrated_pending_final_review")
    def test_assignment_counts_deduplicate_revisions_and_exclude_old_scope(self):
        rows=[checkpoint("W01-FINAL",T1),worker("W01-FINAL","new","W01F-W1","in_progress",T1),
              worker("W01-FINAL","new","W01F-W1","reviewed",T2),
              worker("W01-FINAL","new","W01F-W2","assigned",T3),
              worker("DASHBOARD-DEV-v1","old","P01-T03-L01","delivered",T3)]
        m=p.mission_state(rows,NOW)
        self.assertEqual((m["delivered"],m["registered"]),(1,2))
    def test_explicit_new_mission_switches_roster(self):
        rows=[checkpoint("W01-FINAL",T1),worker("W01-FINAL","old","W01F-W1","delivered",T2),
              checkpoint("W02",T3),worker("W02","new","W02-W1","in_progress",T3)]
        workers,_,activity=p.team(rows,[],{},NOW)
        self.assertEqual([w["worker_id"] for w in workers],["new"])
        self.assertEqual(activity["mission"]["id"],"W02")
    def test_terminal_checkpoint_does_not_claim_manager_active(self):
        rows=[checkpoint("W01-FINAL",T1),checkpoint("W01-FINAL",T2,"completed")]
        self.assertEqual(p.team(rows,[],{},NOW)[2]["managerCheckpoint"]["status"],"cleared")

    def test_six_alias_rows_collapse_to_three_authorized_roles(self):
        roles=["integration_foundation","progress_dashboard","acceptance_readiness"]
        activation={**checkpoint("W01-FINAL",T1),"authorized_worker_roles":roles}
        rows=[activation]
        for i,role in enumerate(roles):
            rows.extend([worker("W01-FINAL",role,f"W01F-W{i+1}","in_progress",T2),
                         worker("W01-FINAL",f"/root/{role}",f"W01F-W{i+1}","reviewed",T3)])

        workers,_,_=p.team(rows,[],{},NOW)

        self.assertEqual({w["worker_id"] for w in workers},set(roles))
        self.assertEqual(len(workers),3)
        self.assertTrue(all(w["status"]=="reviewed" for w in workers))

    def test_missing_role_is_unreported_and_unapproved_rosters_are_rejected(self):
        roles=["integration_foundation","progress_dashboard","acceptance_readiness"]
        rows=[{**checkpoint("W01-FINAL",T1),"authorized_worker_roles":roles},
              worker("W01-FINAL",roles[0],"W01F-W1","in_progress",T2)]

        workers,_,_=p.team(rows,[],{},NOW)

        self.assertEqual([w["worker_id"] for w in workers],roles)
        self.assertEqual({w["status"] for w in workers},{"in_progress","unreported"})
        rejected=[{**checkpoint("W01-FINAL",T1),"authorized_worker_roles":["unexpected_role"]},
                  worker("W01-FINAL","unexpected_role","W01F-W1","in_progress",T2)]
        self.assertEqual(p.team(rejected,[],{},NOW)[0],[])

    def test_evidence_linked_task_resolution_preserves_reported_22_of_25(self):
        roles=["integration_foundation","progress_dashboard","acceptance_readiness"]
        rows=[{**checkpoint("W01-FINAL",T1),"authorized_worker_roles":roles}]
        for n in range(25):
            rows.append(worker("W01-FINAL",roles[n%3],f"W01F-W{n+1}",
                               "in_progress" if n>=22 else "reviewed",T2))
        rows.append({**checkpoint("W01-FINAL",T3,"integrated_pending_final_review"),
                     "task_resolutions":[
                         {"task_id":f"W01F-W{n}","status":"reviewed",
                          "evidence":f"https://github.com/abedkilany/Dashboard/issues/10#issuecomment-{100+n}"}
                         for n in (23,24,25)]})

        mission=p.mission_state(rows,NOW)
        activity=p.team(rows,[],{},NOW)[2]

        self.assertEqual((mission["reported_delivered"],mission["delivered"],mission["registered"]),(22,25,25))
        self.assertEqual(activity["managerCheckpoint"]["status"],"cleared")
        self.assertEqual({t["reported_status"] for t in mission["tasks"] if t["reported_status"]},
                         {"in_progress","reviewed"})

    def test_authorized_roster_excludes_unapproved_task_rows_and_preserves_legacy_mode(self):
        roles=["integration_foundation","progress_dashboard","acceptance_readiness"]
        rows=[{**checkpoint("W01-FINAL",T1),"authorized_worker_roles":roles},
              worker("W01-FINAL","integration_foundation","W01F-W1","reviewed",T2),
              worker("W01-FINAL","unapproved_worker","W01F-UNAPPROVED","delivered",T3)]

        mission=p.mission_state(rows,NOW)

        self.assertEqual((mission["registered"],mission["delivered"],mission["reported_delivered"]),(1,1,1))
        self.assertEqual([task["worker_id"] for task in mission["tasks"]],["integration_foundation"])
        legacy=p.mission_state([checkpoint("W01-FINAL",T1),
                                worker("W01-FINAL","legacy_worker","W01F-LEGACY","delivered",T2)],NOW)
        self.assertEqual((legacy["registered"],legacy["delivered"]),(1,1))

    def test_future_worker_and_checkpoint_reports_do_not_enter_mission_counts(self):
        roles=["integration_foundation","progress_dashboard","acceptance_readiness"]
        future="2026-12-05T15:00:00Z"
        rows=[{**checkpoint("W01-FINAL",T1),"authorized_worker_roles":roles},
              worker("W01-FINAL","integration_foundation","W01F-W1","reviewed",T2),
              worker("W01-FINAL","progress_dashboard","W01F-W2","in_progress",future),
              checkpoint("W01-FINAL",future,"completed")]

        mission=p.mission_state(rows,NOW)
        workers,events,activity=p.team(rows,[],{},NOW)

        self.assertEqual((mission["checkpoint_status"],mission["registered"],mission["delivered"]),("active",1,1))
        self.assertEqual([w["worker_id"] for w in workers if w["status"] != "unreported"],["integration_foundation"])
        self.assertTrue(all(w["status"] == "unreported" for w in workers if w["worker_id"] != "integration_foundation"))
        self.assertEqual([e["task_id"] for e in events],["W01F-W1"])
        self.assertEqual(activity["managerCheckpoint"]["status"],"active")

    def test_distinct_authorized_followup_task_grows_mission_denominator(self):
        roles=["integration_foundation","progress_dashboard","acceptance_readiness"]
        rows=[{**checkpoint("W01-FINAL",T1),"authorized_worker_roles":roles},
              worker("W01-FINAL","integration_foundation","W01F-W1","reviewed",T2),
              worker("W01-FINAL","progress_dashboard","W01F-CORR-NEW","in_progress",T3)]

        mission=p.mission_state(rows,NOW)

        self.assertEqual((mission["registered"],mission["delivered"]),(2,1))
        self.assertEqual({task["id"] for task in mission["tasks"]},{"W01F-W1","W01F-CORR-NEW"})

    def test_invalid_or_nonexistent_task_resolutions_do_not_change_counts(self):
        roles=["integration_foundation","progress_dashboard","acceptance_readiness"]
        rows=[{**checkpoint("W01-FINAL",T1),"authorized_worker_roles":roles},
              worker("W01-FINAL","integration_foundation","W01F-W1","in_progress",T2),
              worker("W01-FINAL","progress_dashboard","W01F-CORR-NEW","assigned",T3),
              {**checkpoint("W01-FINAL",T3,"active"),"task_resolutions":[
                  {"task_id":"W01F-W1","status":"blocked","evidence":"https://github.com/abedkilany/Dashboard/issues/10#issuecomment-1"},
                  {"task_id":"W01F-CORR-NOT-RECORDED","status":"reviewed","evidence":"https://github.com/abedkilany/Dashboard/issues/10#issuecomment-2"},
                  {"task_id":"../W01F-W1","status":"reviewed","evidence":"https://github.com/abedkilany/Dashboard/issues/10#issuecomment-3"},
                  {"task_id":"W01F-CORR-NEW","status":"reviewed","evidence":"https://example.invalid/issues/10#issuecomment-4"}] }]

        mission=p.mission_state(rows,NOW)

        self.assertEqual((mission["registered"],mission["delivered"],mission["reported_delivered"]),(2,0,0))
        self.assertEqual({task["status"] for task in mission["tasks"]},{"in_progress","assigned"})
        self.assertTrue(all(task["reported_status"]==task["status"] for task in mission["tasks"]))

    def test_future_dated_in_progress_worker_is_not_active(self):
        scope={"scope_id":"scope","phases":[{"id":"P01","name":"Foundation","leaves":[
            {"id":"P01-T03-L01","points":10,"depends_on":[]}
        ]}]}
        progress={"evidence":[]}
        workers=[worker("W01-FINAL","new","P01-T03-L01","in_progress","2026-12-05T15:00:00Z")]

        result=p.queue(scope,progress,workers,{"currentTaskId":None},NOW)

        self.assertEqual(result["tasks"][0]["status"],"stale")
        self.assertTrue(result["tasks"][0]["worker_stale"])
