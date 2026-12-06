# Phase 5 - Frontend: findings, review, approval, export (Haiku)
Read: `docs/CONTRACT.md` (API + Workflow rules) and `frontend/src/screens/Claims.jsx`.

Build:
1. `screens/ClaimDetail.jsx`: invoice preview + fields (read-only), findings list grouped by severity with the evidence (for duplicates show the other claim's id and which checks matched), claim status and version.
2. Decision panel by role and state: reviewer on `scanned` -> Forward / Reject; approver on `forwarded` -> Approve / Reject; reason textbox required; sends `expected_version`; show friendly messages for 403 (own claim) and 409 (stale - reload).
3. `screens/Export.jsx` (approver): button downloading `/exports/approved.csv` with the auth token (fetch -> blob -> download).
4. Add Export tab for approver only. Replace the Phase 4 placeholder.

Done when: full flow works in the browser: employee1 submits, reviewer forwards, approver approves and downloads the CSV; employee1's own claim cannot be decided by them.
Don't: change backend or add libraries.
