# Production Checklist

Use this before exposing the app outside a private local machine.

## Required Preflight

```bash
.venv\Scripts\python.exe scripts\production_config_check.py
```

The script prints pass/warn/blocker items and never prints secret values. It
checks authentication, CORS, LLM provider settings, ignored credential/runtime
paths, frontend build output, database location, and the publish-readiness CLI.

For automation-friendly output:

```bash
.venv\Scripts\python.exe scripts\production_config_check.py --format json
```

## Must Configure

- `AUTH_TOKEN`: required before the backend is reachable over a network.
- `ADMIN_TOKEN`: recommended as a separate token for database/config endpoints.
- `ALLOWED_ORIGINS`: set to the exact deployed frontend origin; do not use `*`.
- `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, optional `LLM_BASE_URL`: configure outside committed files.
- `DB_DIR`: point to a persistent backed-up volume in production.

## Do Not Commit

- `.env`, `.env.local`, API keys, bearer tokens, cookies, private URLs with embedded secrets.
- `data/`, `.tmp/`, logs, generated exports, local SQLite databases.

## Release Flow

1. Run stable backend tests: `.venv\Scripts\python.exe -m pytest -q`.
2. Run frontend tests and build from `web/frontend`: `npm test -- --run` and `npm run build`.
3. Run `scripts\smoke_check.py` against the built frontend/backend.
4. Run `scripts\production_config_check.py`; fix blockers before deployment.
5. After generation, run `scripts\publish_readiness_check.py --novel-id <novel_id>` before export/manual publishing review.
