# Web/API Deployment Runbook

This runbook is for deploying Writ as a Web/API product. It intentionally does
not contain real API keys, tokens, cookies, private URLs, or generated outputs.

## Product Surface

- Primary user surface: `web/frontend` built by Vite.
- Primary API: `web.main:app` served by FastAPI/Uvicorn.
- Support scripts: production preflight, smoke check, failure recovery drill, publish readiness, calibration report, release baseline, and live MiniMax drill.
- CLI remains a support surface; new daily workflow should route through Web.

## Required Environment

Use deployment secrets or process environment variables. Do not commit real
values.

- `AUTH_TOKEN`: required for remote exposure.
- `ADMIN_TOKEN`: separate admin token for sensitive config/database operations.
- `ALLOWED_ORIGINS`: exact deployed frontend origin.
- `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`: provider configuration.
- `LLM_BASE_URL`: required when using an OpenAI-compatible custom endpoint.
- `DB_DIR`: absolute persistent volume outside the git checkout.

Use `.env.production.example` only as a non-secret template.

## Build

```powershell
cd web\frontend
npm ci
npm run build
```

The built frontend should exist under `web\frontend\dist`.

## Preflight

Run before exposing the service:

```powershell
.venv\Scripts\python.exe scripts\production_config_check.py --strict
```

For deployment automation:

```powershell
.venv\Scripts\python.exe scripts\production_config_check.py --format json
```

The preflight must not print secret values. Fix blockers before release.
It also checks that `RELEASE_BASELINE.md` is present, so the deployed artifact
keeps a reviewable snapshot of current release gates and verification results.

## Smoke Check

From the repository root:

```powershell
.venv\Scripts\python.exe scripts\smoke_check.py --port 8795 --wait-seconds 90
```

This validates `/health`, `/api`, and the built frontend without calling real
LLM providers.

## One-Command Preflight

```powershell
.venv\Scripts\python.exe scripts\production_preflight.py --port 8800
```

This runs production config checks, backend tests, frontend build, and smoke
check in sequence. It also runs the offline failure recovery drill and writes
a stats-only report under `.tmp`. Use `--skip-tests`, `--skip-recovery`,
`--skip-frontend`, or `--skip-smoke` only when that step is already covered by
CI.

## Runtime

Example local production-like command:

```powershell
$env:RELOAD="false"
$env:DB_DIR="D:\writ-data"
$env:LOG_DIR="D:\writ-logs"
.venv\Scripts\python.exe scripts\start_production.py
```

Put the app behind HTTPS and a reverse proxy when exposing it outside a private
machine.

Docker:

```powershell
docker build -t writ-web .
docker run --rm -p 8000:8000 --env-file .env.local -v D:\writ-data:/data writ-web
```

Reverse proxy / HTTPS example: `deploy/nginx-writ.example.conf`.

## Data And Backups

- Keep `DB_DIR` outside the git checkout.
- Back up the SQLite database and WAL files together.
- Keep `.tmp`, generated exports, live reports, and screenshots out of git.

## Live Provider Checks

Only run live checks when provider quota usage is intentional:

```powershell
.venv\Scripts\python.exe scripts\llm_connection_check.py --live --max-tokens 16 --timeout 45
.venv\Scripts\python.exe scripts\live_minimax_e2e_check.py --root-url http://127.0.0.1:8000 --chapters 6 --chapter-length 1000 --breakpoint-count 2 --export-formats json,txt,markdown --report-output .tmp\live_minimax_report.json --keep-data
```

Reports under `.tmp` must remain untracked.
