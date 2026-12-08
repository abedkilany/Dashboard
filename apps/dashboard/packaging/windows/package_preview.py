"""Stage a portable synthetic preview, preserving reviewed notices byte-for-byte.

R18 review mode emits notice evidence only. Package mode requires approval of
the exact decoded Flutter-generated notice hash, and never signs an installer.
Standard library only; no app execution, tests, or network calls here.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
import stat
import zipfile

SOURCE = "163cf47059d7e9ece73c684cdea80c81c10e04f4"
LOCK = "f089c36d48b748252289c9594e183c826c56592723ec942ca93d3e9a0f0585c4"
SDK = "66e36808bef44e7eea605e13cb18e809ff6529d4fbda8bb330a0a1e6603775e8"
EVIDENCE = "8839eaabb80b421dab708957984f3d6cae716927f5739851a4b33ff69830c82b"
TOOLCHAIN = "e5a54e9f872a912efe34aa41eb662e9b79485524f1b65d604d4a1ce72cd456b6"
NAME = "Dashboard-Preview-v0.1.0-win-x64"
REVIEWED_NOTICE_SHA = "2b585deeaa610ac76dfad085003db3ab005012c90921af5d8d83be02103691ab"
MATERIAL_ICONS_LICENSE_BLOB = "7a4a3ea2424c09fbe48d455aed1eaa94d9124835"
MATERIAL_ICONS_SOURCE = "https://github.com/google/material-design-icons/blob/10ecc14790612ca8fd164e3f4ffe9c16fc50d5b7/LICENSE"
REVIEWED_FONT_SHA = "82bd4d5b7fecee22e3101d544b138794a1ea1b3c6045acbf6cc601c2ad5cfffa"
MAX_NOTICE = 32 * 1024 * 1024
NOTICE_PATH = "data/flutter_assets/NOTICES.Z"
EXPECTED_OUTPUT = {
    "dashboard.exe", "flutter_windows.dll", "data/app.so", "data/icudtl.dat",
    "data/flutter_assets/AssetManifest.bin", "data/flutter_assets/FontManifest.json",
    "data/flutter_assets/NativeAssetsManifest.json", NOTICE_PATH,
    "data/flutter_assets/fonts/MaterialIcons-Regular.otf",
    "data/flutter_assets/shaders/ink_sparkle.frag",
    "data/flutter_assets/shaders/stretch_effect.frag",
}
README = """Dashboard Preview 0.1.0 (Windows x64, unsigned)
================================================
Extract the entire ZIP into a folder. Open dashboard.exe inside that folder.
Keep data/ and flutter_windows.dll alongside it. Do not move the EXE alone.

This engineering preview uses synthetic sample data only. No live database,
backend deployment, login, or production functionality is claimed. Windows
runtime launch has not yet been verified. The preview is not an installer.
Windows may warn about unsigned applications. Do not disable system-wide
security protections. If the x64 Visual C++ runtime is missing, see the
official Microsoft documentation:
https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/
No Microsoft redistributable installers are included.

Third-party licenses: see third-party-notices/ and NOTICES.txt.
The original Flutter NOTICES.Z remains in data/flutter_assets/.
Material Icons by Google is licensed under Apache License 2.0.
The shipped MaterialIcons-Regular.otf is subsetted by Flutter for this app.
See third-party-notices/material-icons/LICENSE.txt and ATTRIBUTION.txt.
This software is based in part on the work of the FreeType Team.
This software is based in part on the work of the Independent JPEG Group.
Third-party notices grant no rights to Dashboard's own proprietary source.
This is an engineering preview, not an approved commercial release.
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(name):
    p = PurePosixPath(name)
    if (not name or p.is_absolute() or "\\" in name or ":" in name
            or ".." in p.parts or p.as_posix() != name
            or any(part.endswith((".", " ")) or not part.isprintable()
                   for part in p.parts)):
        raise ValueError("Unsafe archive path: " + repr(name))
    return p


def verified_evidence(path):
    # Bind to the actual reviewed R17B archive, not a mutable artifact name.
    raw = path.read_bytes()
    if sha(raw) != EVIDENCE:
        raise ValueError("Reviewed R17B artifact digest mismatch")
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        names = [i.filename for i in entries]
        if len(names) != len(set(n.casefold() for n in names)):
            raise ValueError("Duplicate notice paths")
        for item in entries:
            safe_path(item.filename)
            if (item.is_dir() or item.file_size > MAX_NOTICE
                    or stat.S_ISLNK(item.external_attr >> 16)):
                raise ValueError("Unexpected notice member: " + item.filename)
        inventory = json.loads(archive.read("inventory.json"))
        if (inventory["lock_sha256"] != LOCK or inventory["windows_sdk_sha256"] != SDK
                or inventory["errors"] or len(inventory["packages"]) != 27):
            raise ValueError("Unexpected or incomplete R17B inventory")
        expected = {}
        packages = set()
        for p in inventory["packages"]:
            identity = p["name"] + "-" + p["version"]
            if identity in packages or not p["files"]:
                raise ValueError("Duplicate or empty package notice set")
            packages.add(identity)
            for f in p["files"]:
                expected["packages/" + identity + "/" + f["path"]] = f
        for f in inventory["sdk_runtime"]:
            expected["sdk-runtime/" + f["path"]] = f
        if len(expected) != 47 or set(names) != set(expected) | {"inventory.json"}:
            raise ValueError("Notice archive inventory mismatch")
        output = {}
        for name, f in expected.items():
            data = archive.read(name)
            if len(data) != f["bytes"] or sha(data) != f["sha256"]:
                raise ValueError("Original notice digest mismatch: " + name)
            output[name] = data
        output["inventory.json"] = archive.read("inventory.json")
        return output


def release_files(release):
    root = release.resolve(strict=True)
    found = {}
    for p in root.rglob("*"):
        if p.is_symlink():
            raise ValueError("Symlink in release output")
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            safe_path(rel)
            if rel not in EXPECTED_OUTPUT:
                raise ValueError("Unexpected release output: " + rel)
            found[rel] = p.read_bytes()
    if set(found) != EXPECTED_OUTPUT or any(not x for x in found.values()):
        raise ValueError("Required release files missing or empty")
    return found


def decode_notices(data):
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as handle:
        raw = handle.read(MAX_NOTICE + 1)
    if not raw or len(raw) > MAX_NOTICE:
        raise ValueError("Empty or oversized generated notice")
    raw.decode("utf-8", errors="strict")
    return raw


def material_icons_notice(font):
    if sha(font) != REVIEWED_FONT_SHA:
        raise ValueError("Material Icons font differs from reviewed build")
    license_bytes = Path(__file__).with_name("material-icons-LICENSE.txt").read_bytes()
    # Git checkout on Windows may convert line endings; recover the exact
    # upstream LF document only if its Git blob identity matches.
    license_bytes = license_bytes.replace(b"\r\n", b"\n")
    blob = hashlib.sha1(f"blob {len(license_bytes)}\0".encode() + license_bytes).hexdigest()
    if blob != MATERIAL_ICONS_LICENSE_BLOB:
        raise ValueError("Material Icons upstream license blob mismatch")
    attribution = (
        "Material Icons by Google. Apache License, Version 2.0.\n"
        "MaterialIcons-Regular.otf was subsetted by Flutter for Dashboard Preview.\n"
        "Source license: " + MATERIAL_ICONS_SOURCE + "\n"
        "Pinned Flutter fonts archive: flutter_infra_release/flutter/fonts/"
        "3012db47f3130e62f7cc0beabff968a33cbec8d8/fonts.zip\n"
        "Reviewed subset SHA-256: " + REVIEWED_FONT_SHA + "\n"
    ).encode("utf-8")
    return {"material-icons/LICENSE.txt": license_bytes,
            "material-icons/ATTRIBUTION.txt": attribution}


def make_preview(release, evidence, output, operation, approved):
    originals = verified_evidence(evidence)
    files = release_files(release)
    notices = decode_notices(files[NOTICE_PATH])
    notice_hash = sha(notices)
    metadata = {
        "source_sha": SOURCE, "lock_sha256": LOCK, "sdk_sha256": SDK,
        "approved_toolchain_sha256": TOOLCHAIN,
        "original_notice_archive_sha256": EVIDENCE,
        "generated_notices_sha256": notice_hash,
        "compressed_notices_sha256": sha(files[NOTICE_PATH]),
        "release_files": {n: {"sha256": sha(b), "bytes": len(b)} for n,b in sorted(files.items())},
        "runtime_launch": "NOT_RUN", "production_release": False,
    }
    output.mkdir(parents=True, exist_ok=False)
    review = output / "notice-review"
    review.mkdir()
    (review / "NOTICES.txt").write_bytes(notices)
    (review / "NOTICES.Z").write_bytes(files[NOTICE_PATH])
    (review / "release-evidence.json").write_text(json.dumps(metadata, indent=2)+"\n", encoding="utf-8")
    print("GENERATED_NOTICES_SHA256=" + notice_hash)
    print("VERIFIED_ORIGINAL_NOTICE_FILES=47")
    if operation == "review":
        print("NOTICE_REVIEW_ONLY; no executable uploaded")
        return
    if operation != "package" or approved != REVIEWED_NOTICE_SHA or approved != notice_hash:
        raise ValueError("Generated notice content has not been approved; no executable archive")
    originals.update(material_icons_notice(files["data/flutter_assets/fonts/MaterialIcons-Regular.otf"]))
    metadata["material_icons_license_blob"] = MATERIAL_ICONS_LICENSE_BLOB
    metadata["material_icons_license_source"] = MATERIAL_ICONS_SOURCE
    metadata["material_icons_font_sha256"] = REVIEWED_FONT_SHA
    payload = dict(files)
    payload["NOTICES.txt"] = notices
    payload["README.txt"] = README.encode("utf-8")
    for name, data in originals.items():
        payload["third-party-notices/" + name] = data
    payload["release-evidence.json"] = (json.dumps(metadata, indent=2)+"\n").encode()
    payload["SHA256SUMS.txt"] = "".join(
        f"{sha(data)}  {name}\n" for name,data in sorted(payload.items())
    ).encode()
    deliver = output / "delivery"
    deliver.mkdir()
    archive_path = deliver / (NAME + ".zip")
    with zipfile.ZipFile(archive_path, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, data in sorted(payload.items()):
            safe_path(name)
            archive.writestr(NAME + "/" + name, data)
    with zipfile.ZipFile(archive_path) as archive:
        if set(archive.namelist()) != {NAME + "/" + n for n in payload}:
            raise ValueError("Packaged file list mismatch")
        for name, data in payload.items():
            if sha(archive.read(NAME + "/" + name)) != sha(data):
                raise ValueError("Packaged file digest mismatch: " + name)
    (deliver / (NAME + ".zip.sha256")).write_text(
        f"{sha(archive_path.read_bytes())}  {archive_path.name}\n", encoding="ascii")
    print("PORTABLE_PREVIEW_ZIP_READY")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--release", type=Path, required=True)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--operation", choices=("review","package"), required=True)
    p.add_argument("--approved-notices-sha256", default="")
    a = p.parse_args()
    make_preview(a.release, a.evidence, a.out, a.operation, a.approved_notices_sha256)


if __name__ == "__main__":
    main()
