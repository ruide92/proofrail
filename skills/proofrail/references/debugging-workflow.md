# Evidence-first debugging workflow

1. Preserve the failure: capture exact time, input, component, exit status, and the smallest useful log excerpt. Redact secrets.
2. Reproduce it with the smallest deterministic test. If it cannot be reproduced, improve observability before editing.
3. Trace the data and control flow backward to the first incorrect state. Distinguish trigger, root cause, and collateral symptoms.
4. State one falsifiable hypothesis: “X causes Y because Z; test T will distinguish it.”
5. Make the smallest reversible change that tests that hypothesis. Do not mix cleanup, upgrades, and behavioral changes.
6. Run the failing test first, then nearby regression tests, then the end-to-end path.
7. Record fresh evidence after the final edit. Compare expected and actual behavior.
8. If three attempted fixes fail, stop. Recheck environment, ownership, interfaces, stale instances, duplicated services, and architectural assumptions.

For service incidents also check: only one intended version is enabled; restart policy points to that version; no duplicate containers, units, cron jobs, or orphan processes can revive an old copy.
