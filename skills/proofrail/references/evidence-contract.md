# Evidence contract

A completion claim is valid only when its evidence JSON contains:

- `claim`: a specific, testable statement.
- `checked_at`: RFC 3339/ISO 8601 timestamp with timezone, created after the final change.
- `subject`: component or path tested.
- `checks`: non-empty array of checks.
- Each check has `name`, `command`, `exit_code`, and `output_sha256` (64 lowercase hexadecimal characters).
- Every required check exits with zero.
- `final_change_at`: optional timestamp; when present it must not be later than `checked_at`.

Do not store raw sensitive output in the evidence file. Hash the captured output and keep a short redacted summary separately if useful. A model statement, plan, screenshot without provenance, stale log, or successful command unrelated to the claim is insufficient.
