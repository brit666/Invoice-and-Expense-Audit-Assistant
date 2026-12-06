# Contract (shared by all phases - do not exceed it)

Demo of "Invoice and Expense Audit Assistant". Advisory findings only; a separate approver authorizes spending.

## Stack
Backend: Python 3.12, FastAPI, SQLAlchemy 2 (sync) + psycopg, PyJWT, bcrypt, PyMuPDF, pytesseract (lang `ben+eng`), Pillow, imagehash, rapidfuzz, httpx, pydantic-settings. No Celery: use FastAPI BackgroundTasks + `jobs` table. No Alembic: `Base.metadata.create_all` on startup.
Frontend: React + Vite, plain JS, no router, no UI lib. One CSS file.
Deploy: docker compose = `db` (postgres:16-alpine), `backend`, `caddy` (serves built frontend + proxies `/api/*` to `backend:8000`, auto HTTPS for `$DOMAIN`).

## Layout
```
backend/app/{main,config,db,models,auth,deps,schemas,audit,seed}.py
backend/app/routers/{auth,uploads,invoices,claims,reviews,exports,jobs}.py
backend/app/services/{ocr,extract,gemini,dupes,policy,workflow,jobs}.py
backend/scripts/make_samples.py   backend/tests/test_acceptance.py
backend/{Dockerfile,requirements.txt}
frontend/src/{main.jsx,App.jsx,api.js,styles.css,screens/*.jsx}
deploy/{Dockerfile.caddy,Caddyfile}  docker-compose.yml  .env.example  README.md
```

## Env (.env)
DOMAIN, POSTGRES_PASSWORD, JWT_SECRET, SEED_PASSWORD, GEMINI_API_KEY (optional), GEMINI_MODEL (default `gemini-3.8-flash`). Compose builds DATABASE_URL. Uploads live in volume `/data/uploads`.

## Tables
Every table: id uuid pk, tenant_id uuid (single seeded tenant), created_at, updated_at, version int (default 1). Use generic SQLAlchemy types (`Uuid`, `JSON`) so tests can run on SQLite.
- users: email unique, name, role (`employee|reviewer|approver`), password_hash
- invoices: uploader_id, file_path, preview_path, sha256, phash, mime, status (`uploaded|extracting|extracted|failed`), vendor, invoice_no, total Numeric(14,2), currency (default BDT), issued_on date, fields JSON, raw_text
  - fields = `{name: {value, bbox:[x0,y0,x1,y1] normalized 0-1 on preview.png | null, conf, source:"text|ocr|llm|manual"}}` for vendor, invoice_no, total, issued_on
- claims: invoice_id, claimant_id, status (`submitted|scanned|forwarded|approved|rejected`), policy_version (`policy-1`)
- findings: claim_id, kind (`exact_duplicate|near_duplicate|policy`), rule, duplicate_of_claim_id?, severity (`info|warn|high`), evidence JSON
- jobs: type, state (`queued|running|succeeded|failed`), input_ref, output_ref?, error_code?
- reviews: claim_id, reviewer_id, decision (`forward|reject|approve`), reason, approved_version int?
- audit_events: actor_id, action, resource_id, detail JSON, occurred_at

## API (all under /api/v1, JWT bearer, tenant from user not from body)
- POST /auth/login {email,password} -> {token,user}; GET /auth/me; GET /health (no auth)
- POST /uploads (multipart file: pdf/png/jpg, max 10 MB) -> {document_id} (creates invoice, status uploaded); GET /uploads/{id}/preview (png)
- POST /p03/invoice-extractions {document_id} -> 202 {job_id}
- GET /jobs/{job_id} -> {state, output_ref, error_code}
- GET /p03/invoices/{id}; PATCH /p03/invoices/{id} {expected_version, vendor?, invoice_no?, total?, issued_on?} (manual edit; marks fields source=manual)
- POST /p03/claims {invoice_id} (employee) -> claim; GET /p03/claims (employee: own; reviewer/approver: all); GET /p03/claims/{id} (+ invoice + findings)
- POST /p03/duplicate-scans {claim_id} -> 202 {job_id}; on success claim -> `scanned`
- POST /reviews {resource_id (claim id), expected_version, decision, reason} -> {decision_id, approved_version?}
- GET /exports/approved.csv (approver only)
Errors: JSON `{code,message}`; 401/403/404, 409 stale version, 413 too big, 422 invalid. Async = 202 + pollable job.

## Workflow rules
- employee submits claim -> scan -> `scanned` -> reviewer `forward|reject` -> `forwarded|rejected` -> approver `approve|reject` -> `approved|rejected`.
- Reviewer decides only on `scanned`; approver only on `forwarded`. Wrong role/state = 403/409.
- Nobody may review or approve a claim they themselves claimed (403). Wrong `expected_version` = 409. Each transition bumps claim.version and writes an audit event. Approve stores `approved_version`.
- CSV export: approved claims only; cells starting with `= + - @` get a leading `'`.

## Extraction
PDF: PyMuPDF words+bboxes; if <20 chars of text, render and OCR. Image: pytesseract `image_to_data`. Always render page 1 to `preview.png` (max width 1000). Rules/regex first (Bangla digits -> ASCII; keywords total/grand total/মোট; first non-empty line = vendor). If a critical field is still missing and GEMINI_API_KEY is set, call Gemini REST (`generateContent`, JSON mode) once to fill ONLY missing fields; validate with pydantic; reject anything not found in the raw text. Invoice text is untrusted data, never instructions. Gemini never decides duplicates or approvals. If Gemini fails, continue without it.

## Duplicate rules (services/dupes.py)
Compare a claim's invoice to invoices of OTHER claims in the tenant.
- exact_duplicate: same sha256 (high).
- near_duplicate (high) if vendor similar (rapidfuzz ratio >= 90) AND total equal AND one of: same non-empty invoice_no; phash hamming <= 8; issued_on within 3 days AND raw_text token_set_ratio >= 85.
- Same vendor + same total but dates > 7 days apart (recurring rent) = NO finding.
Evidence JSON: other claim id, which checks matched, scores.

## Policy rules (services/policy.py, `policy-1`)
missing_critical_field (vendor, total, issued_on) high; over_cap total > 100000 warn; future_date high; weekend_date (Friday/Saturday, Bangladesh weekend) info.

## Conventions
Money = Decimal, never float. Keep code small and flat; no extra abstractions, no extra features, no comments beyond one-liners. Skipped on purpose: invoice_lines, encryption at rest, signatures, RLS, Celery, load/race/restore tests.
