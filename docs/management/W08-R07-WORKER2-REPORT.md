# W08-R07 Worker 2 report

- Assignment: W2, 12 Flutter v1 gateway contract cases (historical declarations at lines 12, 22, 29, 60, 76, 118, 151, 220, 250, 256, 293, 345).
- Worker: `/root/w08_worker2`; requested model `gpt-6-luna`, high. Runtime identity is not exposed, recorded as `RUNTIME_UNVERIFIED`.
- Work branch: `w08-r07-worker2`, based on the authorized starting integration SHA `9e20b43fca76322821063a973b64d6964b216eba`.
- SDK: Flutter 3.50.2, revision `7ba05ddf9b`, Dart 3.14.2. `flutter pub get --enforce-lockfile` completed for this worktree using the committed lockfile and shared package cache.
- Test commands were individual per identity: `flutter test --no-pub test/widget/dashboard_v1_contract_test.dart --plain-name '<literal name>'`, from `apps/dashboard`, with XDG config/cache locations under `/workspace/work/w08-r07` and analytics suppressed.
- Results: 12 PASS, 0 body FAIL, 0 remaining ERROR, 12 test bodies executed once. Each case first had one selector-path ERROR with 0 bodies because an incorrect app-relative prefix was used; the command path was corrected and each identity was then executed individually exactly once. These setup errors were not body failures. No test body was retried after a failure; no failures occurred.
- Per-case historic IDs, current literal test names, exact commands, source SHA, durations, attempts and logs are in [`evidence/w08-r07-worker2/cases.jsonl`](evidence/w08-r07-worker2/cases.jsonl). Successful process transcripts and the selector path error transcript are in its `logs/` directory.
- Start/end UTC: first invocation 2026-12-07 17:17:50; final successful case ended 17:20:21. Total assigned test runtime was 106.7 seconds across the 12 successful runs; elapsed wall time including startup/setup was about 2 minutes 31 seconds.
- Changes: report and evidence only; no application or test source changed. No branch integration or mission-point/acceptance claim is made by this worker.
- Blockers: none for this assignment. Manager may integrate this report/evidence commit into `integration/w08-final-readiness`; tests were executed against the unmodified authorized starting SHA.
