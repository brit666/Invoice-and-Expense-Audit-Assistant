# Phase 6 - Samples, 3 tests, README (Haiku)
Read: `docs/CONTRACT.md` and `backend/app/services/{dupes,workflow}.py`.

Build:
1. `backend/scripts/make_samples.py`: with Pillow, generate ~6 synthetic invoice PNGs into `samples/` (mix of English and Bangla text; one exact copy, one resized copy of invoice A, two "rent" invoices 30 days apart with the same vendor/amount, one with no total). Use a Bangla-capable font if present (e.g. Noto Sans Bengali), else fall back gracefully.
2. `backend/tests/test_acceptance.py` (pytest, SQLite via `DATABASE_URL`, call the services directly or via TestClient; keep it small - exactly these 3):
   - resized copy of one bill is linked (near_duplicate)
   - recurring rent 30 days apart is NOT flagged as duplicate
   - claimant cannot self-approve (403)
   Add `pytest` to requirements.
3. `README.md` (short): what it is; quick start (`cp .env.example .env`, fill values, `docker compose up -d --build`); HTTPS on a VPS: create a free DuckDNS name pointing at the VPS IP, set `DOMAIN` to it, open ports 80/443, wait a minute for the certificate; demo logins and roles; GEMINI_API_KEY optional (free tier may use data to improve Google products, so use synthetic invoices only); run samples and tests; the "skipped on purpose" list from CONTRACT.

Done when: `docker compose exec backend pytest` passes 3 tests and README steps work on a clean clone.
Don't: add features or more tests.
