"""Authored only: no execution until owner authorizes."""
import json
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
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

    def _valid_evidence(self):
        leaf = "P01-T03-L01"
        ref = "integration/w01-final"
        review_url = p.WEB + "issues/11#issuecomment-900"
        delivery = {
            "type": "delivery", "scope_id": "scope", "leaf_id": leaf,
            "status": "implemented", "test_authoring": "reviewed",
            "timestamp_utc": "2026-12-05T05:00:00Z", "points": 10,
            "integration_sha": OLD, "integration_ref": ref, "head_sha": OLD,
            "pr_number": 21, "manager_review_status": "reviewed",
            "manager_review_evidence": review_url,
            "evidence": p.WEB + "issues/10#issuecomment-902",
        }
        review = {
            "type": "manager_review", "scope_id": "scope", "leaf_id": leaf,
            "status": "reviewed", "integration_sha": OLD,
            "integration_ref": ref, "manager_review_evidence": review_url,
        }
        scope = {
            "scope_id": "scope", "status": "approved",
            "approval": {"state": "approved"}, "denominator_points": 10,
            "phases": [{"id": "P01", "name": "Foundation", "points": 10,
                        "leaves": [{"id": leaf, "points": 10}]}],
        }
        notes = {
            "/issues/comments/900": {
                "user": {"login": "abedkilany"}, "html_url": review_url,
                "issue_url": p.API + "/issues/11",
                "body": f"MANAGER REVIEW: REVIEWED\n{leaf}\n{OLD}",
            },
        }
        pull = {
            "state": "open", "base": {"ref": "main"},
            "head": {"repo": {"full_name": p.REPO}, "ref": ref, "sha": OLD},
        }

        def get(path):
            if path in notes:
                return notes[path]
            if path == "/pulls/21":
                return pull
            if path == "/branches/integration%2Fw01-final":
                return {"commit": {"sha": OLD}}
            if path == "/compare/" + OLD + "..." + HEAD:
                return {"status": "ahead", "behind_by": 0,
                        "files": [{"filename": "tools/progress/publish_owner_inbox.py"}]}
            self.fail(f"unexpected evidence lookup: {path}")

        return scope, [delivery, review], notes, pull, get

    def test_owner_authored_registry_records_keep_latest_and_ignore_untrusted_authors(self):
        def comment(number, author, status, stamp):
            body = "~~~dashboard-report\n" + json.dumps({
                "schema_version": "1.0", "type": "worker", "report_id": "w1",
                "timestamp_utc": stamp, "worker_id": "w1", "status": status,
            }) + "\n~~~"
            return {"html_url": p.WEB + f"issues/10#issuecomment-{number}",
                    "user": {"login": author}, "body": body}

        rows = p.records([
            comment(1, "abedkilany", "assigned", "2026-12-05T04:00:00Z"),
            comment(2, "untrusted", "reviewed", "2026-12-05T06:00:00Z"),
            comment(3, "abedkilany", "delivered", "2026-12-05T05:00:00Z"),
        ])

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "delivered")
        self.assertEqual(rows[0]["evidence"], p.WEB + "issues/10#issuecomment-3")

    def test_verified_reviewed_open_pr_counts_implementation_but_not_acceptance(self):
        scope, rows, _, _, get = self._valid_evidence()

        progress, warnings = p.reconcile(scope, rows, get)

        self.assertEqual(progress["implemented"], 10)
        self.assertEqual(progress["accepted"], 0)
        self.assertEqual(warnings, [])

    def test_missing_delivery_evidence_fails_closed(self):
        scope, rows, _, _, get = self._valid_evidence()
        del rows[0]["evidence"]

        progress, warnings = p.reconcile(scope, rows, get)

        self.assertEqual(progress["implemented"], 0)
        self.assertEqual(progress["accepted"], 0)
        self.assertEqual(warnings, ["Delivery evidence not verified: P01-T03-L01"])

    def test_manager_review_requires_owner_authored_note(self):
        scope, rows, notes, _, get = self._valid_evidence()
        notes["/issues/comments/900"]["user"]["login"] = "different-user"

        progress, warnings = p.reconcile(scope, rows, get)

        self.assertEqual(progress["implemented"], 0)
        self.assertEqual(progress["accepted"], 0)
        self.assertIn("Review evidence not verified: P01-T03-L01", warnings)

    def test_manager_review_note_must_match_issue_leaf_and_sha(self):
        changes = (
            ("issue", lambda note: note.update({"issue_url": p.API + "/issues/12"})),
            ("leaf", lambda note: note.update({"body": f"MANAGER REVIEW: REVIEWED\nP01-T04-L01\n{OLD}"})),
            ("sha", lambda note: note.update({"body": "MANAGER REVIEW: REVIEWED\nP01-T03-L01\n" + HEAD})),
        )
        for target, change_note in changes:
            with self.subTest(target=target):
                scope, rows, notes, _, get = self._valid_evidence()
                change_note(notes["/issues/comments/900"])
                progress, warnings = p.reconcile(scope, rows, get)
                self.assertEqual(progress["implemented"], 0)
                self.assertIn("Review evidence not verified: P01-T03-L01", warnings)

    def test_open_pr_must_match_main_base_repository_and_integration_ref(self):
        for change in (
            {"base": {"ref": "develop"}},
            {"head": {"repo": {"full_name": "fork/Dashboard"},
                      "ref": "integration/w01-final", "sha": OLD}},
            {"head": {"repo": {"full_name": p.REPO},
                      "ref": "integration/other", "sha": OLD}},
            {"head": {"repo": {"full_name": p.REPO},
                      "ref": "integration/w01-final", "sha": HEAD}},
        ):
            with self.subTest(change=change):
                scope, rows, _, pull, get = self._valid_evidence()
                pull.update(change)
                progress, warnings = p.reconcile(scope, rows, get)
                self.assertEqual(progress["implemented"], 0)
                self.assertTrue(any("PR" in warning or "integration" in warning for warning in warnings))

    def test_acceptance_requires_separate_owner_record_for_exact_integration_sha(self):
        scope, rows, notes, _, get = self._valid_evidence()
        acceptance_url = p.WEB + "issues/11#issuecomment-901"
        notes["/issues/comments/901"] = {
            "user": {"login": "abedkilany"}, "html_url": acceptance_url,
            "issue_url": p.API + "/issues/11",
            "body": f"LEAD ACCEPTANCE\nP01-T03-L01\n{OLD}",
        }
        rows.append({"type": "acceptance", "scope_id": "scope",
                     "leaf_id": "P01-T03-L01", "status": "accepted",
                     "integration_sha": OLD, "lead_evidence": acceptance_url})

        progress, warnings = p.reconcile(scope, rows, get)

        self.assertEqual(progress["implemented"], 10)
        self.assertEqual(progress["accepted"], 10)
        self.assertEqual(warnings, [])

    def test_queue_reports_unmet_dependency_in_progress_and_stale_worker(self):
        scope = {"scope_id": "scope", "phases": [{"id": "P01", "name": "Foundation", "leaves": [
            {"id": "P01-T01-L01", "points": 10, "depends_on": []},
            {"id": "P01-T02-L01", "points": 10, "depends_on": ["P01-T01-L01"]},
            {"id": "P01-T03-L01", "points": 10, "depends_on": ["P01-T02-L01"]},
            {"id": "P01-T04-L01", "points": 10, "depends_on": []},
            {"id": "P01-T05-L01", "points": 10, "depends_on": []},
        ]}]}
        progress = {"evidence": [{"leaf_id": "P01-T01-L01", "accepted": True}]}
        workers = [
            {"worker_id": "fresh", "task_id": "P01-T02-L01", "status": "in_progress",
             "timestamp_utc": "2026-12-05T05:30:00Z"},
            {"worker_id": "blocked-by-dependency", "task_id": "P01-T03-L01", "status": "in_progress",
             "timestamp_utc": "2026-12-05T05:30:00Z"},
            {"worker_id": "stale", "task_id": "P01-T04-L01", "status": "assigned",
             "timestamp_utc": "2026-12-05T02:00:00Z"},
        ]
        activity = {"currentTaskId": None}
        now = p.timestamp("2026-12-05T06:00:00Z") * 1000

        result = p.queue(scope, progress, workers, activity, now)
        tasks = {task["id"]: task for task in result["tasks"]}

        self.assertEqual(tasks["P01-T02-L01"]["status"], "in_progress")
        self.assertEqual(tasks["P01-T03-L01"]["status"], "blocked")
        self.assertEqual(tasks["P01-T03-L01"]["unmet_dependencies"], ["P01-T02-L01"])
        self.assertEqual(tasks["P01-T04-L01"]["status"], "stale")
        self.assertTrue(tasks["P01-T04-L01"]["worker_stale"])
        self.assertEqual(tasks["P01-T05-L01"]["status"], "ready")

    def test_pagination_uses_fixed_endpoint_and_fails_closed_on_short_intermediate_page(self):
        source = "/issues/10/comments?per_page=100"
        with patch.object(p, "api", side_effect=[
            ([{"id": index} for index in range(3)], '<https://evil.example/page-2>; rel="next"'),
        ]) as api:
            with self.assertRaisesRegex(ValueError, "Incomplete page"):
                p.paged(source, "synthetic-token")
        api.assert_called_once_with(p.API + source + "&page=1", "synthetic-token")

    def test_pagination_cap_fails_closed_without_following_advertised_url(self):
        source = "/issues?state=all&per_page=100"
        pages = [([{"id": index} for index in range(100)],
                  '<https://evil.example/page-2>; rel="next"') for _ in range(20)]
        with patch.object(p, "api", side_effect=pages) as api:
            with self.assertRaisesRegex(ValueError, "Pagination cap"):
                p.paged(source, "synthetic-token")
        self.assertEqual(api.call_count, 20)
        self.assertEqual(api.call_args_list[-1].args[0], p.API + source + "&page=20")
