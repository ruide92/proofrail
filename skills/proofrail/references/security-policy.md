# Security policy

## Verdicts

- `PASS`: no local rule matched. This means “no finding from this limited scan,” not “proven safe.”
- `REVIEW`: ambiguous or privileged behavior needs a human decision before use.
- `BLOCK`: strong indicators of prompt injection, credential access, destructive behavior, hidden execution, or unsafe indirection.

## Mandatory review boundaries

Require explicit approval before granting credentials, expanding permissions, installing dependencies with lifecycle hooks, writing to external systems, changing live orders, or accepting baseline drift.

Never place secrets in a skill, baseline, evidence report, log excerpt, repository, or prompt. Store only hashes and relative paths. Exclude `.git`, caches, logs, databases, model data, virtual environments, and common secret files from snapshots.

## Supply-chain rule

Pin releases or commits when practical. Inspect the exact artifact being installed, not only its repository page. Re-audit after every update. Keep the previous known-good package for rollback, but ensure only the approved version is enabled at runtime.

## External scanners

Independent scanners can improve coverage but do not remove the approval boundary. Preserve their original verdict and provenance. Never silently reinterpret a failure as success.
