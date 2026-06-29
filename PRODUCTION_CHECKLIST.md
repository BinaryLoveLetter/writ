# Production And Release Verification Checklist

Use this before exposing the Web/API product outside a private local machine.
Routine checks below do not call real LLM providers unless marked `Live LLM`.

## 2026-06-11 本地复核快照

- 当前代码侧本地验证通过：`tests\test_task_snapshot.py` 与 `tests\test_production_config_check.py` 共 13 passed；前端 `src/tests/product-workspace.test.js` 共 4 passed。
- 当前项目定位已改为本地自用，不准备公网发布。
- 默认配置检查改为 `self-use` profile，不再因为缺少 `AUTH_TOKEN`、`ADMIN_TOKEN`、公网 `ALLOWED_ORIGINS`、仓库外 `DB_DIR` 阻断当前使用。
- 未来如果要公网或多人共享，再运行 `scripts\production_config_check.py --profile production --strict`。
- `.env.local` 未被 Git 跟踪；`.env.local`、`data/`、`.tmp/`、`output/`、`web/frontend/dist/` 已被忽略。
- 这次复核没有调用真实 LLM 或外部 API，也没有记录任何密钥值。

## Required Preflight

| Check | Command | Live LLM | Expected |
| --- | --- | --- | --- |
| Python regression | `.venv\Scripts\python.exe -m pytest -q --basetemp=.tmp\pytest_release -p no:cacheprovider` | No | Current baseline passes |
| Frontend unit tests | `npm test -- --run` from `web/frontend` | No | Current baseline passes |
| Frontend build | `npm run build` from `web/frontend` | No | `dist/` is generated |
| Browser E2E and screenshot | `npm run e2e:browser` from `web/frontend` | No | Passes and writes `.tmp\browser-e2e-next-actions.png` |
| Smoke check | `.venv\Scripts\python.exe scripts\smoke_check.py --port 8795 --wait-seconds 90 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"` | No | `/health`, `/api`, and built frontend pass |
| Offline failure recovery drill | `.venv\Scripts\python.exe scripts\failure_recovery_drill.py --output .tmp\failure_recovery_drill_report.json` | No | Metadata-only recovery drill passes |
| Release baseline snapshot | Confirm `RELEASE_BASELINE.md` exists and matches current verification results | No | Current release gates and baselines are explicit |
| Self-use config check | `.venv\Scripts\python.exe scripts\production_config_check.py --format json` | No | No blockers for local/private use |
| Optional production preflight | `.venv\Scripts\python.exe scripts\production_config_check.py --profile production --strict` | No | Only required before public/shared deployment |
| Secret scan | Run the tracked-file provider-key regex scan used in the project workflow | No | No tracked-file matches |

## Publishing Gate

Run after generation and before export/manual publishing review:

```bash
.venv\Scripts\python.exe scripts\publish_readiness_check.py --novel-id <novel_id>
.venv\Scripts\python.exe scripts\publish_calibration_report.py --novel-id <novel_id>
.venv\Scripts\python.exe scripts\phase10_delivery_report.py --novel-id <novel_id> --live-report .tmp\phase10_medium_live_report.json --json --output .tmp\phase10_delivery_report.json --no-fail
```

These commands are offline and do not call real LLM providers. The calibration
and Phase 10 delivery reports are metadata-only and must not contain manuscript
text or provider keys.

## Narrative OS Go/No-Go Gate

Run before any future Narrative OS shadow prompt or context-pack experiment:

| Check | Route / UI | Live LLM | Expected |
| --- | --- | --- | --- |
| Diagnostics loaded | Novel detail -> Narrative OS diagnostics | No | Scene/event counts and safety guards render |
| Shadow trend reviewed | `/api/novels/{novel_id}/narrative-context-shadow/trend` | No | Audit/chapter counts and coverage are visible |
| Bounded drill, if needed | UI drill control or `/api/novels/{novel_id}/narrative-context-shadow/drill` | No | Range is 20 chapters or fewer; metadata-only audit rows persist |
| Go/no-go checklist | `/api/novels/{novel_id}/narrative-go-no-go` | No | GO or NO-GO is explicit with checklist details |
| Snapshot saved | `POST /api/novels/{novel_id}/narrative-go-no-go` | No | Backend-computed metadata snapshot is persisted |
| Snapshot exported | `/api/novels/{novel_id}/narrative-go-no-go/export?format=md` | No | Markdown or JSON report attaches to release review |

This gate does not permit enabling `NARRATIVE_OS_USE_CONTEXT_PACK`. It only
creates release-review evidence for a later, disabled-by-default shadow prompt
experiment. The exported report must not contain manuscript text, full evidence
text, prompt text, provider payloads, API keys, tokens, database files, or logs.

## Optional Live LLM Checks

Run only when provider quota usage is intentional:

| Check | Command | Output |
| --- | --- | --- |
| Provider connectivity | `.venv\Scripts\python.exe scripts\llm_connection_check.py --live --max-tokens 16 --timeout 45` | Redacted status output |
| MiniMax production drill | `.venv\Scripts\python.exe scripts\live_minimax_e2e_check.py --root-url http://127.0.0.1:8000 --chapters 6 --chapter-length 1000 --breakpoint-count 2 --export-formats json,txt,markdown --report-output .tmp\live_minimax_report.json --keep-data` | Stats-only JSON report |

For 10+ chapter unattended live runs, first review
`PHASE13_LONGFORM_QUALITY_PLAN.md`; M104 showed that longer MiniMax chapters can
hit the current backend chapter timeout and require retry/timeout hardening.

## Manual Production Settings

- `AUTH_TOKEN`: required before the backend is reachable over a network.
- `ADMIN_TOKEN`: set separately from `AUTH_TOKEN`.
- `ALLOWED_ORIGINS`: set to the exact deployed frontend origin; do not use `*`.
- `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, optional `LLM_BASE_URL`: configure outside committed files.
- `DB_DIR`: use a persistent backed-up absolute path outside the git checkout.

## Do Not Commit

- `.env`, `.env.local`, API keys, bearer tokens, cookies, private URLs with embedded secrets.
- `data/`, `.tmp/`, logs, generated exports, local SQLite databases.
- Browser screenshots and live drill reports under `.tmp/`.

## Troubleshooting

- If Python tests fail under the default temp/cache path on Windows, rerun with `--basetemp=.tmp\pytest_<unique> -p no:cacheprovider`.
- If browser E2E fails to launch, set `BROWSER_EXECUTABLE_PATH` to local Chrome or Edge.
- If `production_config_check.py --strict` fails locally because `AUTH_TOKEN` or production `DB_DIR` is missing, that is expected for local development; deployment environments must clear it.
- If the offline failure recovery drill fails, do not release until stale generation tasks, checkpoint metadata, revision-batch recovery, and task event pagination are fixed.
- If publish-gated export returns `ready=false`, fix the blockers from `/api/novels/{novel_id}/publish-readiness` before exporting.
