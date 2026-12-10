# Runtime Checks

This project has several verification layers. Keep routine checks separate from
live provider drills so normal regression runs do not make real LLM calls.

## 1. Stable Unit Checks

Run from the repository root:

```bash
.venv\Scripts\python.exe -m pytest -q
```

Expected result at the current baseline:

```text
170 passed
```

On Windows, if pytest reports a permission error under the default temp/cache
directory, run with an explicit writable temporary base:

```bash
.venv\Scripts\python.exe -m pytest -q --basetemp=.tmp\pytest_<unique> -p no:cacheprovider
```

The default pytest run excludes the manual end-to-end script:

- `tests/test_e2e_5chapters.py`

That script requires a running backend and may call real API/LLM workflows, so
it should be run intentionally.

`tests/test_api_smoke.py` is included in the stable run. It uses an isolated
temporary SQLite database and exercises the core non-LLM API CRUD path without
touching `data/novel_writer.db`. It also covers the publish-readiness and
publish-gated export HTTP endpoints without making LLM calls.

`tests/test_pipeline_persistence.py` is included in the stable run. It uses an
isolated temporary SQLite database and verifies one-click generation pipeline
status can be restored from SQLite after the in-memory cache is cleared. It
also verifies terminal generation task states are synced back to the persisted
pipeline with follow-up action hints.

`tests/test_generation_resume.py` verifies checkpoint resume behavior,
checkpoint interval defaults, checkpoint persistence when a generation task is
cancelled, pause/continue route wrappers, and reported paused/running task
status after pause/resume operations. It also verifies checkpoint listings
include the associated `novel_id` for frontend filtering and that task list
snapshots expose progress and paused status.

`tests/test_agents.py` verifies the Planner, Observer, Reader, Verifier,
Critic, Editor, Normalizer, and Radar agents with fake LLM clients and rule
fallbacks. It does not make real API calls.

`tests/test_prompt_engine.py` verifies the legacy CLI/GUI prompt rendering
engine against the real Jinja2 templates. It does not make LLM calls.

`tests/test_publish_readiness.py` is included in the stable run. It verifies the
deterministic publish-readiness gate, the `GET
/api/novels/{novel_id}/publish-export` wrapper, and blocked export behavior
without making LLM calls. It also verifies metadata-only manual calibration
records and the calibration report CLI.

`tests/test_production_config_check.py` is included in the stable run. It
verifies the production preflight script reports missing blockers, redacts
secret values, groups blocker/warning/info output, warns on local-only CORS,
shared admin tokens, and repository-local `DB_DIR` settings without making LLM
calls.

`tests/test_live_minimax_e2e_check.py` verifies live MiniMax drill option
parsing and dry-run report output. It does not call the backend or any real
LLM provider.

`tests/test_chapter_text_tools.py` verifies chapter text patching, evidence
extraction, timeline checks, and the legacy `chapter_engine.apply_patches`
import path without making LLM calls.

`tests/test_chapter_context_hygiene.py` verifies context snipping,
micro-compaction, collapse summaries, rule fallback autocompaction, and the
legacy `chapter_engine.ContextHygienePipeline` import path without making LLM
calls.

`tests/test_rule_audit.py` verifies deterministic chapter rule audits and the
legacy `ChapterGenerationEngine._rule_based_audit` entrypoint without making
LLM calls.

`tests/test_chapter_quality_metrics.py` verifies deterministic chapter
coherence and consistency metrics and their legacy `ChapterGenerationEngine`
entrypoints without making LLM calls.

`tests/test_chapter_memory_extractors.py` verifies fallback character state and
foreshadowing memory extractors with an isolated temporary SQLite database. It
does not touch `data/novel_writer.db` or make LLM calls.

`tests/test_chapter_task_registry.py` verifies in-memory chapter task lifecycle
tracking and the legacy `ChapterGenerationEngine` task helper entrypoints
without making LLM calls.

`tests/test_chapter_character_format.py` verifies character prompt formatting
and the legacy `ChapterGenerationEngine._format_character_info` entrypoint
without making LLM calls.

`tests/test_chapter_plot_repetition.py` verifies plot repetition prompt
building, fake-LLM result parsing, skip paths, and the legacy
`ChapterGenerationEngine._check_plot_repetition` entrypoint without making
real LLM calls.

`tests/test_chapter_quality_thresholds.py` verifies quality-threshold preset
resolution, fallback behavior, database error handling, and the legacy
`ChapterGenerationEngine._load_quality_threshold` entrypoint without making
LLM calls.

## 2. Frontend Checks

Run from `web/frontend`:

```bash
npm test -- --run
npm run build
npm run e2e:browser
```

Expected result at the current baseline:

```text
12 frontend test files passed
63 frontend tests passed
vite build completed
browser E2E check completed
```

`web/frontend/src/tests/generator.test.js` verifies the one-click generation
composable polls persisted pipeline status, exposes follow-up actions, and
handles `completed_with_issues` without calling the backend. It also verifies
the generation start -> pause -> continue control calls, local paused state,
checkpoint listing, checkpoint resume calls, and paused/running state syncing
from pipeline generation progress. It now also verifies follow-up action
execution for publish-readiness checks, publish-gated TXT export downloads, and
blocked downloads when the publish gate fails.

`web/frontend/src/tests/task-center.test.js` verifies the generation task
center renders filtered task snapshots, exposes failed chapter numbers, calls
pause/continue-style task actions, and resumes saved checkpoints without
calling the backend.

`web/frontend/src/tests/publish-readiness-panel.test.js` verifies the publish
readiness panel loads deterministic gate results, renders blockers and
warnings, opens chapter-linked issues, and fetches the threshold guide on
demand without calling the backend or any real LLM. It also verifies saving a
manual calibration record without sending manuscript content.

`npm run e2e:browser` starts a temporary Vite server, launches local Chrome or
Edge through `playwright-core`, and mocks every `/api` call. It covers the UI
flow for create novel -> create chapter -> generate mock AI text -> save a
manual revision -> save a metadata-only publish calibration record -> export
TXT -> complete a mocked generation task -> run the post-generation
publish-readiness and publish-gated export actions without calling the backend
or any real LLM. It writes a visual verification screenshot to
`.tmp/browser-e2e-next-actions.png`.

## 3. Local Smoke Check

Build the frontend first, then run:

```bash
.venv\Scripts\python.exe scripts\smoke_check.py --host 127.0.0.1 --port <port> --wait-seconds 60 --log-level info --forwarded-allow-ips "*"
```

或在本地执行统一入口（Windows/Unix）：

```bash
scripts\self_use_smoke_check.bat
# 或
./scripts/self_use_smoke_check.sh
```

入口默认参数为 `--host 127.0.0.1 --port 8000 --wait-seconds 60 --log-level info --forwarded-allow-ips 127.0.0.1`；如需自定义可改为直接执行 `python scripts\\smoke_check.py ...`。

The smoke check starts a temporary backend, verifies:

- `GET /health`
- `GET /api`
- `web/frontend/dist` build output

It does not call real LLM endpoints.

The script writes backend startup output to a temporary log under `.tmp/`
instead of piping server output directly, which avoids Windows pipe buffering
from blocking backend startup during the check.

可选参数口径与 `scripts/production_preflight.py` 保持一致：
`--host`、`--log-level`、`--forwarded-allow-ips`、`--wait-seconds`。
`smoke_check.py` 的默认 `--forwarded-allow-ips` 为 `*`；`self_use_smoke_check` 的脚本默认值固定为
`127.0.0.1`（减少 Windows 通配符参数展开副作用），其余参数与
`--log-level=info`、`--wait-seconds=60` 保持一致。

## 4. Production Config Preflight

Run this for local self-use:

```bash
.venv\Scripts\python.exe scripts\production_config_check.py
```

The script does not call external services and does not print API keys or token
values. It groups blockers, warnings, and info while checking production
authentication, admin-token separation, CORS origins, LLM provider settings,
ignored secret/runtime paths, frontend build output, database directory
persistence, and release tooling.

Use JSON output in deployment automation:

```bash
.venv\Scripts\python.exe scripts\production_config_check.py --format json
```

2026-06-11 自用口径更新：默认 profile 是 `self-use`，缺少公网发布变量不会阻断
本地自用。`LLM_API_KEY`、provider 和 model 只显示来源与 `value hidden`，
不输出真实值。

If future public or shared deployment is needed, run the production profile:

```bash
.venv\Scripts\python.exe scripts\production_config_check.py --profile production --strict
```

For the full one-command local release preflight, run:

```bash
.venv\Scripts\python.exe scripts\production_preflight.py --port 8800 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"
```

This runs production config checks, backend tests with a stable Windows temp
path, the offline failure recovery drill, frontend build, and smoke check. Use
skip flags only when that step is already covered by CI.

## Manual Integration Checks

Run these only when you explicitly want live API coverage:

```bash
.venv\Scripts\python.exe scripts\api_integration_check.py
.venv\Scripts\python.exe tests\test_e2e_5chapters.py
```

`scripts\api_integration_check.py` defaults to non-LLM checks. Add
`--include-llm` only when `.env.local` points to a valid provider/key and real
LLM cost is expected.

`scripts\api_integration_check.py` talks to an already running backend and
does not start one by itself. It also disables environment proxy use by
default so localhost checks do not get routed through a system proxy. Pass
`--trust-env-proxy` only when checking a remote backend that intentionally
requires proxy settings.

## LLM Provider Checks

Validate local LLM configuration without spending API quota:

```bash
.venv\Scripts\python.exe scripts\llm_connection_check.py
```

Send one tiny live request to the configured provider:

```bash
.venv\Scripts\python.exe scripts\llm_connection_check.py --live --max-tokens 16 --timeout 45
```

The live check redacts configured secrets from error output, but it still uses
real provider quota. Keep it separate from routine checks.

## Live MiniMax End-to-End Drill

Run this only when you intentionally want to spend real provider quota. Start a
backend first, then run:

```bash
.venv\Scripts\python.exe scripts\live_minimax_e2e_check.py --root-url http://127.0.0.1:8000
```

The default drill creates a 2-chapter test novel at the minimum supported
chapter length, starts generation, cancels after chapter 1, verifies the
checkpoint, resumes from chapter 2, exports JSON, and runs the offline publish
readiness gate. Use `--keep-data` if you want to inspect the generated local
database records afterward.

For a longer live sample, run the same script with explicit chapter settings:

```bash
.venv\Scripts\python.exe scripts\live_minimax_e2e_check.py --root-url http://127.0.0.1:8000 --chapters 5 --chapter-length 1000
```

The script has built-in outline seeds for at least 10 chapters and can fall
back to generated outline stubs for larger counts. It supports configurable
breakpoints, export formats, and JSON stats reports:

```bash
.venv\Scripts\python.exe scripts\live_minimax_e2e_check.py --root-url http://127.0.0.1:8000 --chapters 8 --chapter-length 1000 --breakpoint-count 2 --export-formats json,txt,markdown --report-output .tmp\live_minimax_report.json --keep-data
```

Validate a drill plan without touching the backend or spending provider quota:

```bash
.venv\Scripts\python.exe scripts\live_minimax_e2e_check.py --dry-run --chapters 8 --chapter-length 1000 --breakpoint-count 2 --export-formats json,txt,markdown --report-output .tmp\live_minimax_dry_report.json
```

The latest Phase 12 MiniMax small live drill generated 2 chapters, cancelled
after chapter 1, resumed from checkpoint, exported JSON/TXT/Markdown, and
produced a publish-readiness score of 92. Its local report path was
`.tmp\m100_live_minimax_report.json`; do not commit that runtime report.

An earlier medium live trial generated 8 chapters, cancelled and resumed twice,
and exported JSON/TXT/Markdown as metadata-only reports. Treat all live reports
under `.tmp` as local runtime artifacts.

The Phase 13 M104 10-chapter MiniMax trial is a known controlled failure sample:
it completed chapters 1-2, resumed once from checkpoint, then hit the backend
chapter timeout on chapter 3. Use `PHASE13_LONGFORM_QUALITY_PLAN.md` for the
safe summary and follow-up plan; do not commit its `.tmp` reports, logs, local
database, or generated text.

## Offline Failure Recovery Drill

Run this as a routine recovery check. It creates an isolated temporary SQLite
database, seeds stale generation and low-score revision batch states, verifies
checkpoint recovery metadata, task monitoring, event pagination, worker recovery,
and writes a stats-only JSON report. It does not call real LLM providers and
does not include manuscript content.

```bash
.venv\Scripts\python.exe scripts\failure_recovery_drill.py --output .tmp\failure_recovery_drill_report.json
```

Use `--keep-data` only when you want to inspect the temporary drill database.
Do not commit `.tmp` reports or drill databases.

## Publish Readiness Gate

Run this after generation and before export/manual publishing review:

```bash
.venv\Scripts\python.exe scripts\publish_readiness_check.py --novel-id <novel_id>
```

The gate reads the local SQLite database and does not call real LLM providers.
It checks manuscript progress, chapter numbering, health score, outlines,
characters, self-check coverage, anti-slop score, and rule-based audit findings.
Use `--json` for automation-friendly output.

Print the current gate thresholds without evaluating a novel:

```bash
.venv\Scripts\python.exe scripts\publish_readiness_check.py --explain-thresholds
```

This threshold guide is offline and does not call real LLM providers. Use it as
the baseline when calibrating the gate against a real complete-book sample.

Export manual calibration records without manuscript content:

```bash
.venv\Scripts\python.exe scripts\publish_calibration_report.py --novel-id <novel_id>
```

Use `--json` or `--output <path>` for machine-readable review archives. The
report includes scores, verdicts, tags, notes, and sanitized issue summaries
only; it does not include chapter text or API keys.
