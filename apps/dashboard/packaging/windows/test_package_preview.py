"""Authored R18 packaging tests; NOT_RUN until explicit owner authorization."""
import gzip
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec = importlib.util.spec_from_file_location("preview", Path(__file__).with_name("package_preview.py"))
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)


class PreviewPackagingTests(unittest.TestCase):
    def test_review_only_never_writes_executable_zip(self):
        files = {"dashboard.exe": b"synthetic", preview.NOTICE_PATH: gzip.compress(b"license")}
        with tempfile.TemporaryDirectory() as d, \
                patch.object(preview, "verified_evidence", return_value={"LICENSE": b"license"}), \
                patch.object(preview, "release_files", return_value=files):
            out = Path(d) / "out"
            preview.make_preview(Path(d), Path(d), out, "review", "")
            self.assertEqual((out / "notice-review/NOTICES.txt").read_bytes(), b"license")
            self.assertFalse((out / "delivery").exists())

    def test_unapproved_or_changed_notice_hash_blocks_delivery(self):
        files = {"dashboard.exe": b"synthetic", preview.NOTICE_PATH: gzip.compress(b"new license")}
        with tempfile.TemporaryDirectory() as d, \
                patch.object(preview, "verified_evidence", return_value={}), \
                patch.object(preview, "release_files", return_value=files):
            out = Path(d) / "out"
            with self.assertRaises(ValueError):
                preview.make_preview(Path(d), Path(d), out, "package", preview.sha(b"old license"))
            self.assertFalse((out / "delivery").exists())

    def test_approved_package_preserves_notices_and_executable(self):
        files = {"dashboard.exe": b"synthetic", preview.NOTICE_PATH: gzip.compress(b"license"),
                 "data/flutter_assets/fonts/MaterialIcons-Regular.otf": b"synthetic font"}
        with tempfile.TemporaryDirectory() as d, \
                patch.object(preview, "verified_evidence", return_value={"LICENSE": b"original"}), \
                patch.object(preview, "REVIEWED_NOTICE_SHA", preview.sha(b"license")), \
                patch.object(preview, "REVIEWED_FONT_SHA", preview.sha(b"synthetic font")), \
                patch.object(preview, "release_files", return_value=files):
            out = Path(d) / "out"
            preview.make_preview(Path(d), Path(d), out, "package", preview.sha(b"license"))
            path = out / "delivery" / (preview.NAME + ".zip")
            with zipfile.ZipFile(path) as archive:
                root = preview.NAME + "/"
                self.assertEqual(archive.read(root + "third-party-notices/LICENSE"), b"original")
                self.assertEqual(archive.read(root + "dashboard.exe"), b"synthetic")
                self.assertEqual(archive.read(root + preview.NOTICE_PATH), files[preview.NOTICE_PATH])
                self.assertEqual(archive.read(root + "NOTICES.txt"), b"license")
                self.assertIn(root + "SHA256SUMS.txt", archive.namelist())
                self.assertIn(b"Apache License", archive.read(root + "third-party-notices/material-icons/LICENSE.txt"))
                self.assertIn(b"subsetted", archive.read(root + "third-party-notices/material-icons/ATTRIBUTION.txt"))

    def test_material_icons_font_drift_blocks_packaging(self):
        with self.assertRaises(ValueError):
            preview.material_icons_notice(b"unreviewed font")

    def test_reject_unreviewed_artifact_and_unexpected_release_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            evidence = root / "fake.zip"
            evidence.write_bytes(b"unreviewed")
            with self.assertRaises(ValueError):
                preview.verified_evidence(evidence)
            release = root / "release"
            release.mkdir()
            (release / "secrets.env").write_text("synthetic")
            with self.assertRaises(ValueError):
                preview.release_files(release)


if __name__ == "__main__":
    unittest.main()
