"""Source-level unit tests authored for R17; not executed without owner approval."""
import hashlib
import io
import zipfile
from unittest.mock import patch
import importlib.util
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).with_name("collect_license_evidence.py")
spec = importlib.util.spec_from_file_location("collector", MODULE)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


class NoticeCollectorTests(unittest.TestCase):
    def test_committed_lock_lists_all_27_exact_entries(self):
        lock = MODULE.parents[2] / "pubspec.lock"
        rows = collector.lock_rows(lock.read_bytes())
        self.assertEqual(len(rows), 27)
        self.assertEqual(sum(r["source"] == "hosted" for r in rows.values()), 23)
        self.assertEqual(rows["listen"]["version"], "1.0.1")
        self.assertEqual(rows["sky_engine"]["source"], "sdk")

    def test_lock_drift_is_rejected(self):
        with self.assertRaises(ValueError):
            collector.lock_rows(b"tampered")

    def test_preserve_original_notice_bytes_and_hash(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            raw = b"Copyright upstream\r\nOriginal license\r\n"
            entry = collector.write_notice(root, "nested/LICENSE", raw)
            self.assertEqual((root / "nested/LICENSE").read_bytes(), raw)
            self.assertEqual(entry["sha256"], hashlib.sha256(raw).hexdigest())

    def test_unsafe_paths_and_duplicate_destination_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for path in ("../LICENSE", "/LICENSE", r"..\LICENSE", "C:LICENSE"):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    collector.write_notice(root, path, b"original")
            collector.write_notice(root, "LICENSE", b"original")
            with self.assertRaises(ValueError):
                collector.write_notice(root, "LICENSE", b"replacement")
            self.assertEqual((root / "LICENSE").read_bytes(), b"original")

    def test_notice_recognition_preserves_nested_attributions(self):
        for name in ("LICENSE", "LICENSE.txt", "nested/NOTICE", "fonts/OFL.txt"):
            self.assertTrue(collector.is_notice(name))
        self.assertFalse(collector.is_notice("lib/main.dart"))
        self.assertFalse(collector.root_license("example/LICENSE"))


    def test_shared_framework_notice_only_for_reviewed_packages(self):
        header = b"Copyright The Flutter Authors.\nBSD-style license\nfound in the LICENSE file."
        raw = b"original reviewed framework license"
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive_bytes = io.BytesIO()
            with zipfile.ZipFile(archive_bytes, "w") as archive:
                archive.writestr("flutter/LICENSE", raw)
                for name in ("flutter_localizations", "flutter_test"):
                    archive.writestr(collector.SDK_PATHS[name] + f"lib/{name}.dart", header)
            with zipfile.ZipFile(archive_bytes) as archive:
                with patch.object(collector, "digest", return_value="a3a9fd82f800a47377f7d3f60c60a5c91cae0495be8f329031e1448ce0f5dab9"):
                    for name in ("flutter_localizations", "flutter_test"):
                        entry = collector.sdk_notices(archive, collector.SDK_PATHS[name], root / name)[0]
                        self.assertEqual(entry["source_archive_path"], "flutter/LICENSE")
                        self.assertEqual((root / name / entry["path"]).read_bytes(), raw)
                    with self.assertRaises(ValueError):
                        collector.sdk_notices(archive, collector.SDK_PATHS["sky_engine"], root / "sky_engine")
                with self.assertRaises(ValueError):
                    collector.sdk_notices(archive, collector.SDK_PATHS["flutter_test"], root / "unreviewed")


if __name__ == "__main__":
    unittest.main()
