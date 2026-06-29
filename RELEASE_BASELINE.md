# 发布基线快照

日期：2026-06-11

本文档记录 Web/API 主产品的当前发布基线，只保存安全的验证元数据。不要在这里加入 API Key、bearer token、Cookie、带密钥的私有 URL、正文内容、live 报告全文或本地数据库内容。

## 产品状态

- 主产品入口：Web/API。
- Legacy CLI 状态：维护模式；除非有明确兼容需求，否则新能力优先放在 Web/API。
- 当前最新记录：M167 self-use full local health check passed。
- 当前分支状态：`master` 本地领先 `origin/master` 26 个提交。
- 当前使用口径：本地自用，不准备公网发布。
- 当前自用配置状态：默认 `self-use` 检查不要求 `AUTH_TOKEN`、`ADMIN_TOKEN`、公网 `ALLOWED_ORIGINS` 或仓库外 `DB_DIR`。
- 可选发布口径：未来如果要公网或多人共享，再运行 `scripts\production_config_check.py --profile production --strict` 并补齐生产变量。

## 常规验证基线

除非明确标记为 Live LLM，以下检查都不应调用真实 LLM provider。

| Area | Command | Expected result |
| --- | --- | --- |
| Backend full regression | `.venv\Scripts\python.exe -m pytest -q --basetemp=.tmp\pytest_self_use_full -p no:cacheprovider` | 2026-06-11 本地自用基线：383 passed / 1 skipped |
| Backend focused check | `.venv\Scripts\python.exe -m pytest -q tests\test_task_snapshot.py tests\test_production_config_check.py` | 2026-06-11 本地复核：13 passed |
| Frontend full unit tests | `npm test -- --run` from `web/frontend` | 2026-06-11 本地自用基线：16 files / 116 tests passed |
| Frontend focused check | `npm test -- --run src/tests/product-workspace.test.js` from `web/frontend` | 2026-06-11 本地复核：1 file / 4 tests passed |
| Frontend production build | `npm run build` from `web/frontend` | Vite build and PWA generation pass |
| Browser E2E | `npm run e2e:browser` from `web/frontend` | Passes and writes `.tmp\browser-e2e-next-actions.png` |
| Offline recovery drill | `python scripts\failure_recovery_drill.py --output .tmp\failure_recovery_drill_report.json` | `llm_calls=false`, `content_included=false` |
| Local smoke check | `python scripts\smoke_check.py --port <port> --wait-seconds 90 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"` | `/health`, `/api`, and built frontend pass |
| Self-use config check | `.venv\Scripts\python.exe scripts\production_config_check.py --format json` | 2026-06-11 本地自用基线：ok=true, 0 blockers, 0 warnings |
| Optional production config check | `.venv\Scripts\python.exe scripts\production_config_check.py --profile production --strict` | 仅在未来公网或多人共享前运行 |
| Local smoke check | `.venv\Scripts\python.exe scripts\smoke_check.py --port 8000 --wait-seconds 90 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"` | 2026-06-11 本地自用基线：passes |
| Local service URL | `http://127.0.0.1:8000` | 2026-06-11 本地服务已启动并返回 HTTP 200 |
| Env tracking check | `git ls-files .env .env.local .env.production` | 2026-06-11 本地复核：no tracked env files |
| Runtime/private ignore check | `git check-ignore -v .env.local data .tmp output web\frontend\dist` | 2026-06-11 本地复核：ignored |
| Secret scan | Project workflow provider-key regex against tracked diffs | No matches |

## Live Provider 基线

Live checks are optional and quota-consuming. Run them only when explicitly
intended.

- M100 small live MiniMax drill passed: 2 chapters, one cancel/resume cycle,
  JSON/TXT/Markdown exports, publish readiness score 92, metadata-only report.
- Earlier medium live trial passed: 8 chapters, two cancel/resume cycles,
  JSON/TXT/Markdown exports, metadata-only report.
- M104 controlled 10-chapter MiniMax trial exposed a long-output timeout at
  chapter 3 after one successful checkpoint resume and 2 saved chapters. This is
  tracked in `PHASE13_LONGFORM_QUALITY_PLAN.md`; it is not a release blocker for
  the existing small/medium baselines, but it is a blocker for claiming robust
  unattended longform generation.
- Live reports under `.tmp` remain local runtime artifacts and must not be
  committed.

## 可选发布门槛

当前不发布时无需完成以下事项。未来如果要公网暴露或多人共享，必须完成：

1. Complete the manual production settings in `MANUAL_ACTIONS.md`.
2. Run the required checks in `PRODUCTION_CHECKLIST.md`.
3. Confirm `scripts\production_config_check.py --strict` has no blockers or
   warnings in the target environment.
4. Confirm a publish candidate passes `scripts\publish_readiness_check.py` and
   any required manual calibration review.
5. Keep `.env.local`, `.tmp`, `data`, logs, local databases, generated exports,
   screenshots, and live reports out of git.

## 已知剩余事项

- `python main.py revise title` remains a legacy CLI maintenance item. It does
  not block the Web/API full-flow writing path.
- Production credentials, CORS origin, persistent database volume, and provider
  quota validation are operator tasks and cannot be completed inside the repo.
- Robust unattended 10+ chapter live generation still needs timeout/retry
  hardening before it should be treated as a production promise.
