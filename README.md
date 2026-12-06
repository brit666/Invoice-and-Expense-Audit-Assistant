# Invoice and Expense Audit Assistant

A web app that helps an organization catch duplicate and inconsistent expense claims before money is paid out. Employees upload invoices, the system reads them (Bangla and English), flags suspicious ones, and routes each claim through a reviewer and a separate finance approver.

It is a working demo of the "Invoice and Expense Audit Assistant" product concept: one buyer workflow, built end to end, small enough to run on a single cheap VPS with one command.

## The problem

Expense claims pile up as scanned bills, phone photos and PDFs. Spotting the same bill submitted twice (or a resized photo of it), a missing total, or an unusual amount means someone reading every document by hand. Typical users would be SMEs, NGOs and audit firms.

## What it does

- **Reads invoices.** Upload a PDF or image. Text is extracted directly from PDFs, or with OCR (Tesseract, Bangla and English) for images and scans. Vendor, invoice number, total and date are pulled out and normalized, including Bangla digits.
- **Keeps the evidence.** Every extracted field stores a confidence, where it came from (text, OCR, AI or manual) and a bounding box, so a reviewer can see exactly where on the invoice a value was read.
- **Lets people correct it.** A field editor shows the invoice next to the extracted values. Manual edits are versioned.
- **Finds duplicates.** Exact copies (file hash) and near-duplicates (same bill resized, re-photographed or re-scanned) are linked to the earlier claim, with the reasons shown.
- **Flags policy problems.** Missing critical fields, amounts over the cap and future-dated invoices are flagged. Recurring bills such as monthly rent are not wrongly rejected as duplicates.
- **Separates duties.** A reviewer forwards or rejects, a different approver releases. Nobody can review or approve their own claim.
- **Exports approved claims** to CSV, and records every transition in an audit log.

Findings are advisory. The software never approves spending by itself, and it does not certify that an invoice or the underlying purchase is genuine.

## How a claim flows

```mermaid
flowchart TD
    U["Employee uploads invoice"] --> X["Extraction job<br/>text / OCR, then rules,<br/>then optional Gemini"]
    X --> E["Employee checks fields<br/>and submits claim"]
    E --> S["Duplicate + policy scan"]
    S -- "findings + evidence" --> SC(["scanned"])
    SC --> R{"Reviewer"}
    R -- "forward" --> F(["forwarded"])
    R -- "reject" --> RJ(["rejected"])
    F --> A{"Approver"}
    A -- "approve" --> AP(["approved"])
    A -- "reject" --> RJ
    AP --> CSV["CSV export"]
```

## Architecture

```mermaid
flowchart LR
    Browser["Browser"]
    Gemini["Gemini API<br/>(optional)"]

    subgraph Host["VPS: docker compose"]
        Caddy["caddy: HTTPS + certificate<br/>serves React build"]
        API["backend: FastAPI"]
        Jobs["background tasks:<br/>extraction + scan"]
        OCR["PyMuPDF + Tesseract<br/>(bn + en)"]
        DB[("PostgreSQL")]
        Files[("uploads volume")]
    end

    Browser -- "HTTPS" --> Caddy
    Caddy -- "/api/*" --> API
    API --> DB
    API -- "invoice files" --> Files
    API -- "queue job" --> Jobs
    Jobs --> OCR
    Jobs --> DB
    Jobs --> Files
    Jobs -. "invoice text, missing fields only" .-> Gemini
```

Three containers run under Docker Compose: `caddy`, `backend` and `db`. Only Caddy is exposed to the internet (ports 80 and 443). The database and backend are reachable only inside the Compose network.

### Tech stack

| Layer | Choice |
|---|---|
| Frontend | React + Vite, plain JavaScript |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 |
| Database | PostgreSQL 16 |
| Documents | PyMuPDF (PDF text and rendering), Tesseract `ben+eng` (OCR), Pillow, imagehash |
| Matching | rapidfuzz (text similarity), perceptual image hashing |
| Auth | JWT, bcrypt password hashes, role checks on every endpoint |
| Optional AI | Gemini REST API with schema-validated output |
| Deployment | Docker Compose, Caddy |

### Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py              # app startup, router registration, seed
│   │   ├── config.py            # settings from environment
│   │   ├── db.py                # database engine and session
│   │   ├── models.py            # all tables
│   │   ├── schemas.py           # request/response models
│   │   ├── auth.py              # passwords and JWT
│   │   ├── deps.py              # current user and role checks
│   │   ├── audit.py             # audit log helper
│   │   ├── seed.py              # demo tenant and users
│   │   ├── routers/
│   │   │   ├── auth.py          # login, me, health
│   │   │   ├── uploads.py       # file upload, preview image
│   │   │   ├── invoices.py      # extraction, view, manual edit
│   │   │   ├── claims.py        # claims, duplicate scans
│   │   │   ├── reviews.py       # reviewer / approver decisions
│   │   │   ├── exports.py       # approved claims CSV
│   │   │   └── jobs.py          # job status polling
│   │   └── services/
│   │       ├── ocr.py           # PDF text, OCR, preview, image hash
│   │       ├── extract.py       # field extraction rules
│   │       ├── gemini.py        # optional AI fill for missing fields
│   │       ├── dupes.py         # exact and near-duplicate detection
│   │       ├── policy.py        # policy rules
│   │       ├── workflow.py      # review and approval state machine
│   │       └── jobs.py          # background job runner
│   ├── scripts/
│   │   └── make_samples.py      # synthetic invoice generator
│   ├── tests/
│   │   └── test_acceptance.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── screens/
│   │   │   ├── Login.jsx
│   │   │   ├── Upload.jsx
│   │   │   ├── FieldEditor.jsx
│   │   │   ├── Claims.jsx
│   │   │   ├── ClaimDetail.jsx
│   │   │   └── Export.jsx
│   │   ├── App.jsx
│   │   ├── api.js               # API client
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── deploy/
│   ├── Caddyfile                # HTTPS and /api proxy
│   └── Dockerfile.caddy         # builds frontend, serves it with Caddy
├── samples/                     # ready-made synthetic invoices
├── docs/
│   └── CONTRACT.md              # build contract
├── phases/                      # phase-0.md ... phase-6.md build plan
├── docker-compose.yml
├── .env.example
├── CLAUDE.md
└── README.md
```

### Data model

`users`, `invoices` (file hash, perceptual hash, extracted fields, raw text), `claims` (status and version), `findings` (kind, rule, severity, evidence), `jobs`, `reviews` (decisions) and `audit_events`. Money is stored as exact decimals, never floats.

## Detection rules

**Duplicates.** A claim's invoice is compared with invoices on other claims:

| Finding | Condition |
|---|---|
| `exact_duplicate` | Identical file hash |
| `near_duplicate` | Similar vendor and equal total, plus one of: same invoice number, visually near-identical image, or dates within 3 days and highly similar text |
| no finding | Same vendor and total but dates more than 7 days apart (for example recurring rent) |

**Policy** (`policy-1`): `missing_critical_field` (vendor, total or date), `over_cap` (total above 100,000), `future_date`, and `weekend_date` (Friday or Saturday, the Bangladesh weekend).

## Security

- Passwords hashed with bcrypt, JWT sessions, and server-side role and ownership checks on every request.
- Uploads are checked by file signature, size-limited, stored under generated names and served only to authorized users.
- Optimistic version checks on edits and decisions return 409 on stale data. Approved invoices cannot be edited afterwards.
- Self-review and self-approval are blocked.
- CSV export neutralizes spreadsheet formula injection.
- Invoice text is treated as untrusted data. If Gemini is used, its answers must validate against a schema and must appear in the invoice text, and it never influences duplicate detection or approvals.

## Getting started

You need Docker with Compose.

```bash
cp .env.example .env
# edit .env (see Configuration)
docker compose up -d --build
```

Open `https://<your DOMAIN>`. With `DOMAIN=localhost` Caddy uses a local certificate, so your browser will show a one-time warning.

### HTTPS on a VPS

1. Create a free name at [DuckDNS](https://www.duckdns.org) pointing to the VPS IP address.
2. Set `DOMAIN` in `.env` to that name (use a domain, not a bare IP).
3. Open ports 80 and 443 in the VPS firewall.
4. Run `docker compose up -d --build` and wait about a minute. Caddy obtains and renews the certificate automatically.

On a small VPS (1 GB RAM) add some swap if the frontend build runs out of memory.

### Configuration

| Variable | Purpose |
|---|---|
| `DOMAIN` | Hostname Caddy serves and gets a certificate for |
| `POSTGRES_PASSWORD` | Database password |
| `JWT_SECRET` | Session signing key. Generate one with `openssl rand -hex 32` |
| `SEED_PASSWORD` | Password for the demo users |
| `GEMINI_API_KEY` | Optional. Leave empty to run without AI |
| `GEMINI_MODEL` | Gemini model name (default in `.env.example`; change it if your key or tier uses another) |

Change `JWT_SECRET` and the passwords before exposing the app publicly. The free Gemini tier may use submitted data to improve Google products, so use synthetic invoices only.

### Everyday commands

```bash
docker compose logs -f backend     # watch the backend
docker compose up -d --build       # apply updates
docker compose down                # stop (data is kept)
docker compose down -v             # stop and delete all data
```

## Demo walkthrough

Demo users are created on first start. All share the `SEED_PASSWORD`:

| Email | Role |
|---|---|
| `employee1@demo.test`, `employee2@demo.test` | employee |
| `reviewer@demo.test` | reviewer |
| `approver@demo.test` | approver |

Try these with the files in `samples/`:

1. As `employee1`, upload `invoice_a_en.png`, check the fields and submit the claim.
2. Upload `invoice_a_exact_copy.png` and submit it. It is flagged `exact_duplicate`.
3. Upload `invoice_a_resized.png`. It is flagged `near_duplicate`.
4. Submit `rent_2026_01.png` and `rent_2026_02.png`. No duplicate is flagged, because they are different months.
5. Upload `invoice_bn_no_total.png`. It gets `missing_critical_field` (or, with a Gemini key, the total is filled in and labelled `llm`).
6. Log in as `reviewer@demo.test`, open a scanned claim and forward it.
7. Log in as `approver@demo.test`, approve it and download the CSV from the Export tab.

## Tests and samples

Run from the repository root:

```bash
docker compose exec backend pytest
```

Three acceptance tests cover the core guarantees: resized copies of one bill are linked, recurring rent is not flagged as a duplicate, and a claimant cannot approve their own claim. They also run locally from `backend/` after `pip install -r requirements.txt` (they use SQLite).

To regenerate the sample invoices: `python backend/scripts/make_samples.py` (needs Pillow).

## Status and limits

This is a demo built to show the workflow, not a production system. Extraction accuracy depends on invoice quality and has not been formally measured, so every extracted value should be reviewed by a person before it is relied on.
