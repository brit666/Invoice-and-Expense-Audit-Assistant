# Invoice and Expense Audit Assistant

A demo that reads uploaded invoices, extracts vendor / invoice no / total / date, flags duplicates and policy problems, and routes claims through reviewer and approver steps. Findings are advisory only; a separate approver authorizes spending.

## Quick start

```
cp .env.example .env
# fill DOMAIN, POSTGRES_PASSWORD, JWT_SECRET, SEED_PASSWORD (GEMINI_API_KEY optional)
docker compose up -d --build
```

Open `https://$DOMAIN`.

## HTTPS on a VPS

1. Create a free DuckDNS name pointing at the VPS IP.
2. Set `DOMAIN` in `.env` to that name.
3. Open ports 80 and 443.
4. Wait about a minute; Caddy obtains the certificate automatically.

## Demo logins and roles

Demo users are created by the seed on startup (emails are in `backend/app/seed.py`); the password is `SEED_PASSWORD`.

- **employee** - uploads invoices and submits claims; sees own claims only.
- **reviewer** - forwards or rejects claims in `scanned` state.
- **approver** - approves or rejects `forwarded` claims; downloads the approved CSV.

Nobody can review or approve a claim they submitted.

## Optional Gemini

`GEMINI_API_KEY` is optional. It is only used to fill fields that rules and OCR could not find. The free tier may use data to improve Google products, so use synthetic invoices only.

## Samples and tests

```
cd backend
python scripts/make_samples.py     # writes synthetic PNGs to ../samples/
docker compose exec backend pytest # 3 acceptance tests
```

Tests can also run locally from `backend/` after `pip install -r requirements.txt` (they use SQLite).

## Skipped on purpose

invoice_lines, encryption at rest, signatures, row-level security, Celery, load / race / restore tests.
