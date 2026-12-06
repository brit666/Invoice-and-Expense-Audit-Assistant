# Phase 0 - Skeleton, Docker, HTTPS, auth (Sonnet)
Read: `docs/CONTRACT.md` only.

Build:
1. Folders per Layout. `.gitignore` (.env, node_modules, __pycache__, data).
2. Backend: `config.py` (pydantic-settings), `db.py`, `models.py` (ALL tables in Tables), `auth.py` (bcrypt, JWT), `deps.py` (`current_user`, `require_role(*roles)`), `audit.py` (`log(db, actor, action, resource_id, detail)`), JSON error handler `{code,message}`.
3. `main.py`: create_all on startup, seed one tenant + users `employee1@demo.test`, `employee2@demo.test`, `reviewer@demo.test`, `approver@demo.test` (password = SEED_PASSWORD) if no users. Routers: `auth.py` (login, me), health.
4. `requirements.txt` (all libs in Stack) and `backend/Dockerfile` (python:3.12-slim + `tesseract-ocr tesseract-ocr-ben tesseract-ocr-eng`, uvicorn on 8000).
5. Frontend: Vite React, `api.js` (fetch wrapper, token in memory+sessionStorage, base `/api/v1`), Login screen, `App.jsx` with a nav of placeholder tabs per role.
6. Deploy: `deploy/Caddyfile` (`{$DOMAIN}`: `handle /api/*` reverse_proxy backend:8000; else serve /srv with try_files to index.html), `deploy/Dockerfile.caddy` (multi-stage: node builds frontend, copy dist to caddy:2 `/srv`), `docker-compose.yml` (db with healthcheck + volume, backend with uploads volume + depends_on healthy, caddy ports 80/443 + volumes caddy_data/caddy_config), `.env.example`.

Done when: `cp .env.example .env && docker compose up -d --build` works; `curl -k https://localhost/api/v1/health` is OK with `DOMAIN=localhost`; login works in the browser for all 4 users.
Don't: add other endpoints, tests, or README.
