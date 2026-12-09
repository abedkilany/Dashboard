"""Collect original license/notice files from verified release inputs.

Source evidence only; never executes downloaded code, builds or approves a
release. Standard library only. No network access in the archive reader.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
import urllib.request
import zipfile

# Candidate hash is supplied by the evidence-only workflow; approval remains separate.
SDK_SHA = "66e36808bef44e7eea605e13cb18e809ff6529d4fbda8bb330a0a1e6603775e8"
SDK_REV = "7ba05ddf9b7af365a5d690bd7c42718d74a17a75"
MAX_FILE = 16 * 1024 * 1024
MAX_PACKAGE = 64 * 1024 * 1024
SDK_PATHS = {
    "flutter": "flutter/packages/flutter/",
    "flutter_localizations": "flutter/packages/flutter_localizations/",
    "flutter_test": "flutter/packages/flutter_test/",
    "flutter_web_plugins": "flutter/packages/flutter_web_plugins/",
    "sky_engine": "flutter/bin/cache/pkg/sky_engine/",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def lock_rows(raw, expected_lock_sha):
    if digest(raw) != expected_lock_sha:
        raise ValueError("Unapproved dependency lock bytes")
    block = raw.decode("utf-8").split("\npackages:\n", 1)[1].split("\nsdks:", 1)[0]
    rows = {}
    for match in re.finditer(r"(?m)^  ([a-z][a-z0-9_]*):\n((?: {4}[^\n]*\n?)*)", block):
        name, body = match.groups()
        if name in rows:
            raise ValueError("Duplicate locked package")
        def field(key):
            m = re.search(rf"(?m)^ +{key}: *\"?([^\"\n]+)\"?$", body)
            if not m:
                raise ValueError(f"{name}: missing {key}")
            return m.group(1)
        source = field("source")
        version = field("version")
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?", version):
            raise ValueError(f"{name}: unsupported version")
        row = {"name": name, "source": source, "version": version}
        if source == "hosted":
            sha = field("sha256")
            if field("url") != "https://pub.dev" or not re.fullmatch(r"[0-9a-f]{64}", sha):
                raise ValueError(f"{name}: unapproved archive source")
            row["archive_sha256"] = sha
        elif source != "sdk" or name not in SDK_PATHS or field("description") != "flutter":
            raise ValueError(f"{name}: unapproved SDK source")
        rows[name] = row
    declared = re.findall(r"(?m)^  ([a-z][a-z0-9_]*):$", block)
    if not declared or len(declared) != len(set(declared)) or set(declared) != set(rows):
        raise ValueError("Incomplete or ambiguous locked package inventory")
    if {n for n,r in rows.items() if r["source"] == "sdk"} != set(SDK_PATHS):
        raise ValueError("Unexpected SDK package inventory")
    if rows.get("file_selector", {}).get("version") != "1.1.0" or "file_selector_windows" not in rows:
        raise ValueError("Expected file_selector 1.1.0 and Windows implementation")
    return rows


def safe_relative(name):
    if "\\" in name or ":" in name:
        raise ValueError(f"Unsafe archive path: {name}")
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError(f"Unsafe archive path: {name}")
    return p


def is_notice(name):
    return bool(re.fullmatch(
        r"(?:licen[cs]e|licen[cs]es|copying|notice|notices|copyright|authors|ofl|third[-_ ]party[-_ ](?:notices|licen[cs]es))(?:[-_][A-Za-z0-9_-]+)*(?:(?:\.[A-Za-z0-9_-]+)?\.(?:txt|md|markdown|rst|html))?",
        PurePosixPath(name).name, flags=re.I,
    ))


def root_license(name):
    p = safe_relative(name)
    return len(p.parts) == 1 and bool(re.fullmatch(
        r"(?:licen[cs]e|copying|ofl)(?:[._-].*)?", p.name, flags=re.I
    ))


def write_notice(out, name, data):
    p = safe_relative(name)
    if not data or len(data) > MAX_FILE:
        raise ValueError(f"Empty or oversized notice: {name}")
    # Original bytes, including copyright and disclaimers; no text rewriting.
    path = out.joinpath(*p.parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise ValueError(f"Duplicate notice destination: {name}")
    path.write_bytes(data)
    return {"path": p.as_posix(), "sha256": digest(data), "bytes": len(data)}


def hosted_notices(row, out):
    url = f"https://pub.dev/api/archives/{row['name']}-{row['version']}.tar.gz"
    with urllib.request.urlopen(url, timeout=90) as response:
        data = response.read(MAX_PACKAGE + 1)
    if len(data) > MAX_PACKAGE or digest(data) != row["archive_sha256"]:
        raise ValueError(f"{row['name']}: archive exceeds limit or hash mismatch")
    files = []
    has_root = False
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for item in tar:
            if not is_notice(item.name):
                continue
            rel = safe_relative(item.name)
            if not item.isfile() or item.size > MAX_FILE:
                continue
            content = tar.extractfile(item).read(MAX_FILE + 1)
            files.append(write_notice(out, rel.as_posix(), content))
            has_root |= root_license(rel.as_posix())
    if not has_root:
        raise ValueError(f"{row['name']}: primary original license missing")
    return files


def sdk_notices(archive, prefix, out):
    files = []
    has_root = False
    for item in archive.infolist():
        if item.is_dir() or not item.filename.startswith(prefix):
            continue
        name = item.filename[len(prefix):]
        if not name or not is_notice(name):
            continue
        if item.file_size > MAX_FILE:
            raise ValueError(f"Oversized SDK notice: {item.filename}")
        files.append(write_notice(out, name, archive.read(item)))
        has_root |= root_license(name)
    if not has_root:
        # These upstream packages may refer to the framework's root BSD license.
        # Accept only this reviewed scope, archive and source-header evidence.
        shared = {
            SDK_PATHS["flutter_localizations"]: "lib/flutter_localizations.dart",
            SDK_PATHS["flutter_test"]: "lib/flutter_test.dart",
            SDK_PATHS["flutter_web_plugins"]: "lib/flutter_web_plugins.dart",
        }
        if prefix not in shared:
            raise ValueError(f"Primary SDK package license missing: {prefix}")
        header = archive.read(prefix + shared[prefix])[:512]
        if (b"The Flutter Authors" not in header
                or b"BSD-style license" not in header
                or b"found in the LICENSE file" not in header):
            raise ValueError(f"Shared Flutter license header missing: {prefix}")
        license_bytes = archive.read("flutter/LICENSE")
        if digest(license_bytes) != "a3a9fd82f800a47377f7d3f60c60a5c91cae0495be8f329031e1448ce0f5dab9":
            raise ValueError("Reviewed framework root license hash mismatch")
        entry = write_notice(out, "LICENSE.shared-flutter", license_bytes)
        entry["source_archive_path"] = "flutter/LICENSE"
        entry["source_header_path"] = prefix + shared[prefix]
        files.append(entry)
    return files


def collect(lock, sdk_zip, out, expected_lock_sha):
    rows = lock_rows(lock.read_bytes(), expected_lock_sha)
    if file_digest(sdk_zip) != SDK_SHA:
        raise ValueError("Windows SDK archive hash mismatch")
    out.mkdir(parents=True, exist_ok=False)
    report = {"lock_sha256": expected_lock_sha, "windows_sdk_sha256": SDK_SHA,
              "flutter_revision": SDK_REV, "status": "EVIDENCE_ONLY_NOT_LEGAL_APPROVAL",
              "packages": [], "sdk_runtime": [], "errors": []}
    with zipfile.ZipFile(sdk_zip) as archive:
        for name, row in rows.items():
            destination = out / "packages" / (name + "-" + row["version"])
            try:
                if row["source"] == "hosted":
                    files = hosted_notices(row, destination)
                else:
                    files = sdk_notices(archive, SDK_PATHS[name], destination)
                report["packages"].append({**row, "files": files})
            except Exception as exc:
                report["errors"].append({"package": name, "error": str(exc)})
                print(f"License evidence error for {name}: {exc}", flush=True)
        # Flutter and Dart runtime attribution separate from pub lock entries.
        for member, label in [
            ("flutter/LICENSE", "flutter-framework-LICENSE"),
            ("flutter/bin/cache/dart-sdk/LICENSE", "dart-sdk-LICENSE"),
        ]:
            try:
                item = archive.getinfo(member)
                if item.file_size > MAX_FILE:
                    raise ValueError("Oversized SDK license")
                report["sdk_runtime"].append(write_notice(
                    out / "sdk-runtime", label, archive.read(item)))
            except Exception as exc:
                report["errors"].append({"sdk": member, "error": str(exc)})
        # Keep platform-specific engine notices if present in the verified SDK.
        for item in archive.infolist():
            prefix = "flutter/bin/cache/artifacts/engine/"
            if not item.is_dir() and item.filename.startswith(prefix):
                relative = item.filename[len(prefix):]
                if relative.startswith("windows-") and is_notice(relative):
                    try:
                        if item.file_size > MAX_FILE:
                            raise ValueError("Oversized engine notice")
                        report["sdk_runtime"].append(write_notice(
                            out / "sdk-runtime", "engine/" + relative, archive.read(item)))
                    except Exception as exc:
                        report["errors"].append({"sdk": item.filename, "error": str(exc)})
    (out / "inventory.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Collected {len(report['packages'])}/{len(rows)} original package notice sets; "
          f"{len(report['errors'])} evidence errors. Review required.")
    return not report["errors"] and len(report["packages"]) == len(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--sdk-zip", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--candidate-lock-sha256", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{64}", args.candidate_lock_sha256):
        parser.error("candidate lock SHA-256 must be lowercase hexadecimal")
    raise SystemExit(0 if collect(args.lock, args.sdk_zip, args.out, args.candidate_lock_sha256) else 1)


if __name__ == "__main__":
    main()
