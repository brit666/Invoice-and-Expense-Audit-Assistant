# Phase 4 - Frontend: upload, field editor, claims list (Haiku)
Read: `docs/CONTRACT.md` (API section) and `frontend/src/{App.jsx,api.js}`.

Build (plain React, simple CSS, no new dependencies):
1. `screens/Upload.jsx` (employee): file input -> POST /uploads -> POST /p03/invoice-extractions -> poll /jobs/{id} every 1s until done -> show the editor.
2. `screens/FieldEditor.jsx`: show `preview.png` (fetch with auth token as blob) and the 4 fields as inputs with confidence + source label. Focusing a field draws its bbox (normalized -> % absolute box) over the image. "Save" = PATCH with `expected_version` (show a message on 409). "Submit claim" = POST /p03/claims then POST /p03/duplicate-scans, poll the job.
3. `screens/Claims.jsx`: table of GET /p03/claims (vendor, total, date, status); click opens claim detail (placeholder for Phase 5).
4. Wire tabs in `App.jsx` by role: employee -> Upload, Claims; reviewer/approver -> Claims.

Done when: as employee1 in the browser you can upload a sample, correct a field, submit, and see the claim `scanned` in the list.
Don't: change backend, build findings/review/export screens.
