# W08-R17 — Windows preview third-party notices

Scope: Windows x64 synthetic preview only, exact 27 entries of
`apps/dashboard/pubspec.lock` (SHA256 f089c36d48b748252289c9594e183c826c56592723ec942ca93d3e9a0f0585c4).
No new package, paid service, purchase, live data, production license grant,
or automatic application build/test. Backend dependencies are a separate
distribution review; the preview does not bundle a backend.

## Preliminary license review

The existing [inventory](../../apps/dashboard/packaging/windows/licenses.yaml)
covers all 27 names and versions. Its metadata reports 19 hosted BSD-3-Clause,
3 hosted Apache-2.0 (clock, fake_async, material_color_utilities), one unresolved
hosted package (listen 1.0.1), and four SDK packages. Do not treat the
metadata counts as exact-license clearance. Flutter's framework is BSD-3-Clause;
sky_engine includes a compound engine/third-party notice bundle. SDK components,
font/ICU/engine notices and all exact versions must be checked in the actual inputs.
Some exact-version pub.dev pages were not retrievable during lead review.

BSD-3-Clause: preserve original copyright, license and disclaimer in source and
binary distributions; no unauthorized endorsement. Apache-2.0: include license,
retain applicable notices, preserve attribution, identify modified files where
required, and preserve NOTICE attribution if present. Both allow commercial use
without royalty payments, subject to their conditions. Do not assign an
unverified SPDX identifier to listen or to composite SDK notices. No paid
dependency was identified in the classified inventory; no guarantee is made
about unresolved items.

Sources: https://docs.flutter.dev/resources/faq ;
https://pub.dev/packages/characters/versions/1.4.1/license ;
https://pub.dev/packages/intl/versions/0.20.3/license ;
https://pub.dev/packages/clock/versions/1.1.3/license ;
https://pub.dev/packages/material_color_utilities/versions/0.13.0/license ;
https://www.apache.org/licenses/LICENSE-2.0 ;
https://opensource.org/license/bsd-3-clause .

## Implemented original-file collection

`collect_license_evidence.py` reads the locked package inventory, downloads the
23 exact hosted archives from pub.dev and checks each lock SHA-256. It reads the
four SDK package notice sets, Flutter and Dart SDK root notices, and any
platform-specific engine notices from the exact Windows Flutter SDK archive
verified in R16. It copies only license/notice document entries without
executing or extracting package code, retains original bytes, rejects unsafe
paths/duplicate destinations, and records file hashes. Missing primary licenses,
archive integrity failures and unknown package sources are errors. Evidence
collection is not legal clearance or test execution. Five focused unit tests
are authored but NOT_RUN.

The manual evidence workflow uploads only these original notice documents and
inventory as a review artifact, even on partial collection failure. Review the
actual texts and inventory; resolve any missing/conflicting/restrictive terms
before approving a downloadable binary. No automatically inferred approval.

## Preview delivery requirements

A subsequent separately authorized packaging build must carry all original
applicable license and NOTICE documents, the approved inventory, and the
unaltered Flutter-generated data/flutter_assets/NOTICES.Z from the actual
release bundle. Provide accessible readable notices alongside the executable
(e.g. the original notice folder and decoded generated notice text, preserving
the compressed file). Review engine/runtime license contents including any
additional obligations, not merely existence of NOTICES.Z. Retain hashes
against the exact source, archive and output revision. Do not ship whole SDKs,
test sources or customer configuration.

Use a portable unsigned ZIP for internal engineering preview only after the
notice review and owner authorization. Do not add Microsoft redistributable
binaries or installer until redistribution entitlement is confirmed. If a
target PC needs the x64 Visual C++ runtime, direct the owner to Microsoft's
official free redistributable download and terms; do not bundle it ourselves.
See https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/
and https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files .
No certificate purchase or paid package added.

The public source repository does not itself grant downstream rights in
Dashboard's own source; no project-wide LICENSE is selected by this review.
External production distribution/signing and backend review stay separate.
Status: evidence collection prepared, actual texts and final notice bundle
review pending. No public binary authorization, build, test or acceptance.

## R17 original evidence review (2026-12-08)

[Run 48107041171](https://github.com/abedkilany/Dashboard/actions/runs/48107041171) failed solely because two Flutter framework packages lacked separate package-root LICENSE files. Exact Windows SDK archive and all 23 hosted archive hashes matched. Downloaded [artifact 16188242449](https://github.com/abedkilany/Dashboard/actions/runs/48107041171/artifacts/16188242449), verified its SHA256 5b1d4d18cc5dc7d3773beebb65e8eff6ea18a29dc9433a398ef8aa0ac7d3f4ca and every listed file hash and length. Direct text inspection confirmed 20 BSD-3-Clause hosted packages (including listen 1.0.1) and three Apache-2.0. Flutter and Dart root BSD texts collected. sky_engine compound notice (1,331,982 bytes) collected; engine Windows release notice explicitly points to that compound license. No paid hosted dependency. No global application tests or build executed.

At exact framework revision 7ba05ddf9b7af365a5d690bd7c42718d74a17a75, the upstream packages/flutter_localizations/LICENSE and packages/flutter_test/LICENSE paths returned 404; both corresponding lib entrypoints contain Flutter Authors BSD license headers. The framework root LICENSE is present, identical in substance to the archived original (CRLF archive copy SHA256 a3a9fd82f800a47377f7d3f60c60a5c91cae0495be8f329031e1448ce0f5dab9). Correct collector to use this shared original only for these two known packages, checking archive SHA, source header and root license hash. Correct SDK engine inventory relative paths as well. Classification: 23 BSD framework/hosted entries, three Apache-2.0 entries, one composite sky_engine entry (not a single SPDX identifier). Original run remains failed, 25 direct package notice sets collected; correction NOT_RUN. Review exact generated NOTICES.Z and full engine/font/ICU obligations during subsequent packaging, and do not represent this as commercial legal clearance. No project-wide license grant. No purchases.
