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
