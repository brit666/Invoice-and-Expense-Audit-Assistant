# Phase 2 - Claims, duplicate scan, policy rules (Sonnet)
Read: `docs/CONTRACT.md` only. Read only files you edit.

Build:
1. `routers/claims.py`: POST /p03/claims (employee, invoice must be `extracted` and owned by caller, one claim per invoice -> 409), GET list (role-scoped), GET one (claim + invoice + findings).
2. `services/dupes.py`: exact and near-duplicate rules exactly as in CONTRACT. Pure function over (invoice, other invoices) so it is easy to test.
3. `services/policy.py`: the 4 rules, `policy-1`.
4. POST /p03/duplicate-scans (employee for own claim, or reviewer): 202 + job; job deletes old findings for the claim, writes new ones, sets claim `scanned`, bumps version, writes audit event. Re-running is safe (idempotent result).

Done when: two uploads of the same file -> second claim gets `exact_duplicate`; a downscaled copy -> `near_duplicate`; same vendor+amount 30 days apart -> no duplicate finding; an invoice missing a total -> `missing_critical_field`.
Don't: review/approval, frontend, tests.
