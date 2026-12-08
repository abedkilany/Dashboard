# W08-R18 — portable Windows preview delivery

Owner requested R18 after successful original notice collection. Scope:
- Exact successfully compiled R16 application source `163cf47059d7e9ece73c684cdea80c81c10e04f4`; no product edits, no backend, no customer data, no tests, no installer/signature purchase.
- Exact approved Windows x64 host fingerprint and Flutter/Dart/lock pins from R16.
- R17B run 48116735731, artifact 16192854047, verified digest `8839eaabb80b421dab708957984f3d6cae716927f5739851a4b33ff69830c82b`: 27 notice sets, all 47 original documents, inventory. Artifact expires 2026-12-15T17:19:23Z. Fail closed if unavailable or changed.
- Stage only the 11 expected files from successful R16 release (exe, engine DLL, AOT/ICU data, Flutter assets including font/shaders and NOTICES.Z). No copied runtime installer or SDK.
- Keep exact original license bytes, generated compressed and readable notice contents, attribution for FreeType and Independent JPEG Group, README, source and per-file SHA256 manifest.
- R18 review operation rebuilds the identical explicit synthetic target because R16 outputs were deliberately not uploaded. It uploads generated notice text and build evidence only, never an executable. Review the actual decoded release-specific notice text against the earlier verified originals and record exact approval hash.
- R18 package operation requires explicit owner dispatch, same source/host/SDK/lock, approved exact decoded notice hash, and acknowledgment that Actions artifacts from this public repository are not private. If notices or toolchain drift, no executable archive is uploaded. The portable ZIP and SHA256 sidecar are generated only after matching approved notice content. Upload is limited to an engineering preview, not a GitHub Release or commercial/legal clearance.
- Actual launch remains NOT_RUN; the owner extracts the complete ZIP and opens dashboard.exe. Microsoft Visual C++ x64 redistributable may be needed; no system-wide security changes or purchase authorized.

Four regression cases authored for the packager (NOT_RUN). All build/packaging checks are scoped to owner-dispatched delivery, not product test execution. No acceptance credit or main product merge. Host/evidence gates and production/signing/distribution limitations are retained. This is not an approval to distribute a public commercial product. 
