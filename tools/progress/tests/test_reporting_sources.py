"""Authored only: reporting-source tests are not executed without owner authorization."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).parents[1]))
import publish_owner_inbox as inbox
import publish_project_state as project


class ReportingSourceTests(unittest.TestCase):
    def test_active_w01_source_registry_is_explicit(self):
        sources = inbox.reporting_sources()
        self.assertEqual(sources["mission_id"], "W01")
        self.assertEqual(sources["registry_issue"], 10)
        self.assertEqual(sources["manager_issue"], 11)
        self.assertEqual((sources["preview_pr"], sources["integration_pr"]), (9, 21))
        self.assertEqual(sources["mission_leaf_ids"], ["P01-T03-L01", "P01-T04-L01", "P01-T05-L01", "P01-T06-L01", "P01-T07-L01", "P01-T08-L01", "P01-T09-L01"])

    def test_invalid_source_registry_fails_closed(self):
        source = inbox.reporting_sources()
        source["registry_issue"] = source["manager_issue"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sources.json"
            path.write_text(json.dumps(source), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "distinct"):
                inbox.reporting_sources(path)

    def test_reporters_use_configured_comment_issue_allowlist(self):
        active = {**inbox.reporting_sources(), "registry_issue": 14, "manager_issue": 15}
        with patch.object(inbox, "reporting_sources", return_value=active), patch.object(project, "reporting_sources", return_value=active):
            with patch.object(inbox, "api", return_value=([], "")) as api:
                self.assertEqual(inbox.pages("/issues/14/comments?per_page=100", "token"), [])
                api.assert_called_once()
            with patch.object(project, "api", return_value=([], "")) as api:
                self.assertEqual(project.paged("/issues/15/comments?per_page=100", "token"), [])
                api.assert_called_once()
            with patch.object(project, "api") as api:
                with self.assertRaisesRegex(ValueError, "Unapproved metadata endpoint"):
                    project.paged("/issues/16/comments?per_page=100", "token")
                api.assert_not_called()


if __name__ == "__main__":
    unittest.main()
