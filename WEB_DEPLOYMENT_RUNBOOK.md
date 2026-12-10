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

For local self-use, run:

```powershell
.venv\Scripts\python.exe scripts\production_config_check.py --format json
```

For future public or shared deployment, run:

```powershell
.venv\Scripts\python.exe scripts\production_config_check.py --profile production --strict
```

For deployment automation:

```powershell
.venv\Scripts\python.exe scripts\production_config_check.py --format json
```

The preflight must not print secret values. Fix blockers before release.
It also checks that `RELEASE_BASELINE.md` is present, so the deployed artifact
keeps a reviewable snapshot of current release gates and verification results.

2026-06-11 自用口径更新：默认 profile 是 `self-use`，缺少 `AUTH_TOKEN`、
`ADMIN_TOKEN`、公网 `ALLOWED_ORIGINS`、仓库外 `DB_DIR` 不再阻断本地自用。
这些要求只在 `--profile production --strict` 下作为发布或共享部署门槛。

## Smoke Check

From the repository root:

```powershell
.venv\Scripts\python.exe scripts\smoke_check.py --port 8795 --wait-seconds 90 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"
```

This validates `/health`, `/api`, and the built frontend without calling real
LLM providers.

## Narrative OS Release Review

Use this review before any future Narrative OS context-pack or shadow-prompt
experiment. This process is metadata-only and must not enable
`NARRATIVE_OS_USE_CONTEXT_PACK`.

1. Open the target novel detail page and go to the Narrative OS diagnostics
   section.
2. Confirm diagnostics load: scene/event counts, readiness, persisted shadow
   trend, prompt-preview metadata, and safety guards.
3. Run the bounded chapter-range drill only when audit evidence needs to be
   refreshed. Keep the range at 20 chapters or fewer. The drill persists
   metadata-only audit rows and does not call an LLM.
4. Review the go/no-go checklist. GO means only that the work is ready for
   human review of a future disabled-by-default shadow prompt experiment.
5. Click save evidence to persist the backend-computed go/no-go snapshot.
6. Export the latest snapshot as Markdown or JSON and attach it to the release
   review notes.
7. Run the shadow prompt audit only after the go/no-go evidence is saved. This
   persists metadata for one target chapter, compares prompt budget and guard
   status, and still does not assemble full prompt text or call an LLM.
8. Export the latest shadow prompt audit as Markdown or JSON. Treat `GO` as
   approval for human review only, not permission to change generation behavior.

Required API equivalents:

```text
GET  /api/novels/{novel_id}/narrative-diagnostics
GET  /api/novels/{novel_id}/narrative-context-shadow/trend
GET  /api/novels/{novel_id}/narrative-prompt-assembly-preview
GET  /api/novels/{novel_id}/narrative-go-no-go
POST /api/novels/{novel_id}/narrative-go-no-go
GET  /api/novels/{novel_id}/narrative-go-no-go/export?format=md
GET  /api/novels/{novel_id}/narrative-shadow-prompt-audit
POST /api/novels/{novel_id}/narrative-shadow-prompt-audit
GET  /api/novels/{novel_id}/narrative-shadow-prompt-audit/trend
GET  /api/novels/{novel_id}/narrative-shadow-prompt-audit/export?format=md
```

Local browser smoke:

```powershell
$env:NARRATIVE_SMOKE_BASE_URL="http://127.0.0.1:3000"
cd web\frontend
npm run e2e:narrative-real
```

Run this against a locally started backend and frontend, with the same local
access credential environment available to the smoke process. The script seeds
an isolated smoke novel through the real API, opens the real Narrative OS
diagnostics panel, saves the backend-computed go/no-go snapshot, downloads the
Markdown and JSON go/no-go exports, runs the shadow prompt audit, downloads the
shadow prompt Markdown and JSON exports, checks they are metadata-only, writes
artifacts under `.tmp`, and deletes the smoke novel afterward.

Do not proceed to any generation-chain experiment unless the exported go/no-go
snapshot and shadow prompt audit are reviewed by a human and the code change
remains behind an off-by-default feature flag. Exports must remain
metadata-only: no manuscript text, full evidence text, prompt text, provider
payloads, API keys, tokens, database files, or logs.

## One-Command Preflight

```powershell
.venv\Scripts\python.exe scripts\production_preflight.py --port 8800 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"
```

可选参数会原样透传到 `scripts/smoke_check.py`：

```powershell
.venv\Scripts\python.exe scripts\production_preflight.py --port 8800 --host 0.0.0.0 --log-level debug --forwarded-allow-ips 127.0.0.1,10.0.0.1
```

该命令会按顺序执行生产配置检查、后端测试、前端构建与 smoke check，
并额外运行离线故障恢复演练，报告写入 `.tmp` 的统计文件。`--skip-tests`、
`--skip-recovery`、`--skip-frontend`、`--skip-smoke` 仅在对应步骤已被 CI 覆盖时使用。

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

容器以 UID/GID `10001` 的非 root 用户运行。`/data` 同时保存数据库、导出文件、
向量索引、Hugging Face 缓存及 Web 端写入的运行配置；使用宿主机绑定目录时，
请确保该目录允许 UID/GID `10001` 写入。

Docker 默认不安装 PyTorch/FlagEmbedding 等大型语义检索依赖。启用时必须显式选择
CPU 或 CUDA 13.0 后端；没有兼容 NVIDIA 驱动和容器运行时的机器应使用 CPU：

```powershell
docker build --build-arg INSTALL_SEMANTIC=true --build-arg SEMANTIC_BACKEND=cpu -t writ-web-semantic-cpu .
# 仅用于已配置 NVIDIA 运行时的宿主机
docker build --build-arg INSTALL_SEMANTIC=true --build-arg SEMANTIC_BACKEND=cu130 -t writ-web-semantic-cu130 .
```

CPU 与 CUDA 依赖分别由 `requirements-semantic-cpu.lock` 和
`requirements-semantic-cu130.lock` 固定；两者都受 `requirements.lock` 约束，
不会静默替换 FastAPI、LiteLLM 等核心依赖。

使用 Compose 时，宿主机端口由 `HOST_PORT` 控制，容器内端口固定为 8000：

```powershell
Copy-Item .env.production.example .env.production
# 编辑 .env.production，填入部署环境的真实配置；不要提交该文件。
$env:HOST_PORT="8800"
docker compose up --build
```

Compose 启用 CPU 语义能力：

```powershell
$env:INSTALL_SEMANTIC="true"
$env:SEMANTIC_BACKEND="cpu"
docker compose up --build
```

反向代理和 HTTPS 示例：`deploy/nginx-writ.example.conf`。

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
