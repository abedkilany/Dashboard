# Lead repair after R02-COMPAT-01 review

Static source repair of six review findings in issue #156: instance platform guard; persisted consent binding and v3 reset; serialized import and connect operations; fixture trust-store wiring and platform restriction; native Win32 UTF-8 conversion with bounded strict PEM input; localized certificate errors and draft CA reset. Added migration/tamper and bounded-read tests; corrected nonconstant test fixtures and old binding expectations. No security downgrades, new dependencies, production data or server changes.

Tests authored NOT_RUN. Windows build and native/live TLS validation NOT_RUN. A reset modifies the draft only until a successful verified save. Imported CA files may remain locally after an abandoned draft; no OS trust changes. This still requires a trusted CA and matching identity; no Optional encryption support or guarantee of legacy compatibility.
