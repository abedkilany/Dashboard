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

    def test_future_dated_in_progress_worker_is_not_active(self):
        scope={"phases":[{"id":"P01","name":"Foundation","leaves":[
            {"id":"P01-T03-L01","points":10,"depends_on":[]}
        ]}]}
        progress={"evidence":[]}
        workers=[worker("W01-FINAL","new","P01-T03-L01","in_progress","2026-12-05T15:00:00Z")]

        result=p.queue(scope,progress,workers,{"currentTaskId":None},NOW)

        self.assertEqual(result["tasks"][0]["status"],"stale")
        self.assertTrue(result["tasks"][0]["worker_stale"])
