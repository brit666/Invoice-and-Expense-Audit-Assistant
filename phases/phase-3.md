# Phase 3 - Review/approval workflow, audit, export (Haiku)
Read: `docs/CONTRACT.md` (Workflow rules section) and `backend/app/routers/claims.py`.

Build:
1. `services/workflow.py`: `decide(db, user, claim_id, expected_version, decision, reason)` enforcing Workflow rules: role vs state, no self-review/approval (403), stale version (409), bump version, set status, store `approved_version` on approve, write audit event, create `reviews` row.
2. `routers/reviews.py`: POST /reviews calling `decide`.
3. `routers/exports.py`: GET /exports/approved.csv (approver only). Columns: claim_id, vendor, invoice_no, total, currency, issued_on, claimant, approved_version. Apply the formula-injection guard.
4. Register routers in `main.py`.

Done when: with curl, employee1 claim -> scanned -> reviewer forwards -> approver approves -> CSV contains it; employee1 acting as reviewer/approver is refused; replaying with an old `expected_version` returns 409.
Don't: touch extraction/dupes code, frontend, or add tests.
