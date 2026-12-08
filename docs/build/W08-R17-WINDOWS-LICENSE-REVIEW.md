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
