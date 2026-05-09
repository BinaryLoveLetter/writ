# Runtime Checks

This project has three verification levels. Keep them separate so routine checks
do not make real LLM calls or depend on a manually running server.

## 1. Stable Unit Checks

Run from the repository root:

```bash
.venv\Scripts\python.exe -m pytest -q
```

Expected result at the current baseline:

```text
32 passed
```

The default pytest run excludes the manual integration scripts:

- `tests/test_all_endpoints.py`
- `tests/test_e2e_5chapters.py`

Those scripts require a running backend and may call real API/LLM workflows, so
they should be run intentionally.

`tests/test_api_smoke.py` is included in the stable run. It uses an isolated
temporary SQLite database and exercises the core non-LLM API CRUD path without
touching `data/novel_writer.db`.

## 2. Frontend Checks

Run from `web/frontend`:

```bash
npm test -- --run
npm run build
```

Expected result at the current baseline:

```text
25 frontend tests passed
vite build completed
```

## 3. Local Smoke Check

Build the frontend first, then run:

```bash
.venv\Scripts\python.exe scripts\smoke_check.py
```

The smoke check starts a temporary backend, verifies:

- `GET /health`
- `GET /api`
- `web/frontend/dist` build output

It does not call real LLM endpoints.

## Manual Integration Scripts

Run these only when you explicitly want real API coverage:

```bash
.venv\Scripts\python.exe tests\test_all_endpoints.py
.venv\Scripts\python.exe tests\test_e2e_5chapters.py
```

Before running them, start the backend and confirm `.env.local` points to a
valid provider/key if LLM endpoints are included.
