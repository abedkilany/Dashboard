"""Authored only; execution requires explicit owner authorization."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
import json

spec = importlib.util.spec_from_file_location("publisher", Path(__file__).parents[1] / "publish_owner_inbox.py")
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)
BASE = "https://github.com/abedkilany/Dashboard/issues/"


def issue(number, title, state="open", labels=()):
    return {"number": number, "title": title, "state": state, "html_url": BASE + str(number),
            "labels": [{"name": x} for x in labels]}


def record(status, stamp, login="abedkilany"):
    data = {"schema_version": "1.0", "type": "owner_request", "request_id": "DEC-1",
            "status": status, "timestamp_utc": stamp, "issue_number": 1, "summary_ar": "قرار"}
    return {"user": {"login": login}, "html_url": BASE + "10#issuecomment-2",
            "body": "~~~dashboard-report\n" + json.dumps(data) + "\n~~~"}


class InboxTests(unittest.TestCase):
    def test_only_explicit_open_decisions(self):
        self.assertEqual([x["number"] for x in publisher.collect([
            issue(1, "DEC-1 decision"), issue(2, "Routine delivery"), issue(3, "DR-2", "closed"),
            issue(4, "Other", labels=["owner-decision"])], [])], [1, 4])

    def test_arabic_deduplication_and_unrelated_closed_record(self):
        r = record("open", "2026-12-05T05:00:00Z")
        result = publisher.collect([issue(1, "DEC-1")], [r])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "قرار")

    def test_resolved_record_does_not_hide_open_issue(self):
        r = record("open", "2026-12-05T05:00:00Z")
        resolved = record("resolved", "2026-12-05T05:01:00Z")
        self.assertEqual(publisher.collect([], [r, resolved]), [])
        self.assertEqual(len(publisher.collect([issue(1, "DEC-1")], [r, resolved])), 1)

    def test_untrusted_comment_is_ignored(self):
        self.assertEqual(publisher.collect([], [record("open", "2026-12-05T05:00:00Z", "stranger")]), [])

    def test_bad_timestamp_not_accepted(self):
        self.assertEqual(publisher.collect([], [record("open", "not a timestamp")]), [])


    def test_pagination_uses_fixed_repo_path_for_numeric_repository_link(self):
        path = "/issues/10/comments?per_page=100"
        first = [{"id": i} for i in range(100)]
        last = [{"id": 100}]
        link = '<https://api.github.com/repositories/1483961682/issues/10/comments?per_page=100&page=2>; rel="next"'
        with patch.object(publisher, "api", side_effect=[(first, link), (last, "")]) as api:
            result = publisher.pages(path, "synthetic-token")
        self.assertEqual(result, first + last)
        self.assertEqual([c.args[0] for c in api.call_args_list],
                         [publisher.API + path + "&page=1", publisher.API + path + "&page=2"])

    def test_external_link_is_never_followed_or_given_token(self):
        path = "/issues?state=open&per_page=100"
        first = [{"id": i} for i in range(100)]
        with patch.object(publisher, "api", side_effect=[
            (first, '<https://outside.example/steal>; rel="next"'), ([], "")
        ]) as api:
            self.assertEqual(publisher.pages(path, "synthetic-token"), first)
        self.assertTrue(all(c.args[0].startswith(publisher.API + "/issues?") for c in api.call_args_list))

    def test_pagination_limit_is_fail_closed(self):
        first = [{"id": i} for i in range(100)]
        with patch.object(publisher, "api", return_value=(
            first, '<https://api.github.com/repositories/1483961682/issues?page=2>; rel="next"'
        )) as api:
            with self.assertRaisesRegex(ValueError, "Pagination limit exceeded"):
                publisher.pages("/issues?state=open&per_page=100", "synthetic-token")
        self.assertEqual(api.call_count, 20)

    def test_incomplete_intermediate_page_fails_closed(self):
        with patch.object(publisher, "api", return_value=(
            [], '<https://api.github.com/repositories/1483961682/issues?page=2>; rel="next"'
        )):
            with self.assertRaisesRegex(ValueError, "Incomplete intermediate page"):
                publisher.pages("/issues?state=open&per_page=100", "synthetic-token")

    def test_unexpected_collection_path_is_rejected_before_network(self):
        with patch.object(publisher, "api") as api:
            with self.assertRaisesRegex(ValueError, "Unexpected collection endpoint"):
                publisher.pages("/contents/owner-inbox.json", "synthetic-token")
        api.assert_not_called()
