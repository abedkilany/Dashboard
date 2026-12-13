# R02 Windows connection diagnostics repair

Owner-authorized source change after manual prototype launch and persistence succeeded; negative connection probe handled without crashing, another attempted connection was not verified. No customer-specific data recorded here.

- Classify typed socket, timeout and TLS failures, allowlisted SQL Server error numbers and narrow recognized driver signals.
- Display stable localized safe codes; never output raw driver messages or credentials. Unknown failures remain generic; exact underlying cause is not guaranteed by the driver.
- Separate local credential-store and profile-save failures from SQL connection failures.
- Preserve encryption, certificate validation, read-only policy and original dependency lock.
- Tests authored: connector safe classification and UI TLS diagnostic/secret suppression. NOT_RUN; no owner authorization for new builds or tests yet.
- Manual installer feedback: MSI lacks explicit completion/launch feedback; remains separate follow-up.
- Next: owner authorize pinned Windows prototype packaging; test only against synthetic fixture unless separate real-data approval.

No worker dispatch; direct lead repair. No Android, production trial, or merge to main.
