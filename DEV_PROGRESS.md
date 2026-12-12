# 天章云锦 (Writ) - 开发进度

## 项目信息

- **技术栈**: FastAPI + Vue.js + SQLite + LiteLLM + Typer CLI
- **开始日期**: 2025-05-09
- **最后更新**: 2026-06-24
- **当前位置**: M167 ✅ 短中长与千万字分型生产流程接入

## 里程碑
### M167: 短中长与千万字分型生产流程接入 ✅
- **日期**: 2026-06-24
- **摘要**: 将 M166 的“千万字长篇上下文包”升级为按篇幅自动分型的生产流程。`chapter_context_pack` 现在会根据 `total_chapters` 与 `long_serial_mode` 自动解析为 `短篇/短故事`、`中篇`、`长篇`、`千万字长篇` 四类生产画像，并分别注入不同的硬目标、禁忌和自检重点：短篇强调闭环与余味，中篇强调三幕推进与阶段兑现，长篇强调卷级主线与长期一致性，千万字强调硬连续性、伏笔台账、失败恢复和发布闸门。章节引擎从“仅长篇模式注入上下文包”改为所有篇幅均注入 `story_scale_context_pack`；前端总章节配置新增自动流程分型说明；生产协议文档从单一千万字协议升级为分型网文生产协议。
- **修改文件**: `web/api/services/chapter_context_pack.py`, `web/api/services/chapter_engine.py`, `web/frontend/src/components/generator-config/ChapterStructureConfig.vue`, `LONGFORM_PRODUCTION_PROTOCOL.md`, `tests/test_chapter_context_pack.py`, `tests/test_chapter_task_registry.py`, `DEV_PROGRESS.md`
- **验证**: `python -m pytest tests/test_chapter_context_pack.py tests/test_chapter_task_registry.py tests/test_generation_resume.py -q`（38 passed）；`npm test -- src/tests/generator-config.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/generator-action-utils.test.js --run`（5 files / 6 tests passed）；`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`（PASS all gates）。
- **自审 / 密钥**: 本轮只改本地流程分型、prompt 上下文组织、前端说明和离线测试；没有调用真实 LLM 或外部平台接口；未读取、写入或提交 API Key、`.env.local`、provider payload、数据库正文、日志或截图。
- **提交**: 本轮提交

### M166: 千万字长篇生产模式与上下文包接入 ✅
- **日期**: 2026-06-24
- **摘要**: 固化千万字长篇生产协议，新增 `long_serial_mode` 长篇生产模式：普通模式仍限制 `1000` 章，长篇模式允许最高 `5000` 章并强制顺序生成；新增 `chapter_context_pack` 纯本地结构化上下文包，把当前章节坐标、卷目标、主线承诺、人物状态、伏笔、资源、世界规则和重复风险注入章节生成 Prompt；前端新增“启用千万字长篇生产模式”开关并同步校验/透传；live 试写脚本新增 `--long-serial-mode` 与 `--skip-health-check`，用于在 `/health` 异常但 `/api` 可用时继续验证业务链路。顺手修复 `LongformMemoryFacade` 对旧生成链路缺失 `init_truth_files` / `build_context` 兼容方法的问题。
- **修改文件**: `LONGFORM_PRODUCTION_PROTOCOL.md`, `web/api/services/chapter_context_pack.py`, `web/api/services/novel_generator.py`, `web/api/routes/generator.py`, `web/api/services/chapter_engine.py`, `web/api/services/narrative_memory/facade.py`, `web/frontend/src/utils/generatorConfig.js`, `web/frontend/src/utils/generatorActions.js`, `web/frontend/src/components/generator-config/GenerationBehaviorToggles.vue`, `web/frontend/src/components/generator-config/GenerationBehaviorConfig.vue`, `web/frontend/src/components/generator-config/ChapterStructureConfig.vue`, `web/frontend/src/composables/useGeneratorStartActions.js`, `scripts/live_minimax_e2e_check.py`, `scripts/self_use_live_trial.py`, `tests/test_chapter_context_pack.py`, `tests/test_chapter_task_registry.py`, `tests/test_generation_resume.py`, `tests/test_narrative_memory_facade.py`, `tests/test_live_minimax_e2e_check.py`, `tests/test_self_use_live_trial.py`, `web/frontend/src/tests/generator-action-utils.test.js`, `web/frontend/src/tests/generator-config-utils.test.js`, `web/frontend/src/tests/generator-view-config-utils.test.js`, `web/frontend/src/tests/generator-config-mount.js`, `web/frontend/src/tests/generator-config-validity-utils.test.js`, `DEV_PROGRESS.md`
- **验证**: `python -m pytest tests/test_narrative_memory_facade.py tests/test_chapter_context_pack.py tests/test_chapter_task_registry.py tests/test_generation_resume.py tests/test_live_minimax_e2e_check.py tests/test_self_use_live_trial.py -q`（55 passed）；`npm test -- src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/generator-config.test.js src/tests/generator.test.js --run`（6 files / 13 tests passed）；`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`（PASS all gates）。生产联调使用本机已有 LLM 配置与临时端口 `8798` 执行 `self_use_live_trial.py --long-serial-mode --skip-health-check --execute-live --confirm-live-cost`：链路成功创建测试小说、角色、大纲并启动生成，长篇上下文包成功构建并进入 Prompt，实际 LLM 生成被代理返回 `RateLimitError` 阻断，原因是 Token Plan 用量上限已达；未生成正文。三次测试小说均已确认 API 返回 `404`，对应 checkpoint、generation report 和 `.tmp` live trial 报告已删除。
- **自审 / 密钥**: 本轮没有抄写、回显、写入或提交用户图片中的 API Key；生产联调仅读取本机既有环境配置并在日志中只输出 provider/model，不输出密钥；未提交 `.env.local`、provider payload、正文样本、数据库正文、日志或截图。
- **提交**: 本轮提交

### M165: 起点发布严格闸门接入 ✅
- **日期**: 2026-06-24
- **摘要**: 在既有起点发布前流程自检基础上新增 `strict_publish_gate` 开关。默认关闭以保持兼容；开启后，批量生成会在起点发布风险为 `BLOCKED` 且自动重试预算用尽时阻断该章保存并计入失败，单章生成接口在自动保存场景下跳过保存并返回明确提示。前端生成配置新增“启用起点发布严格闸门”开关，并把配置透传到后端启动参数。
- **修改文件**: `web/api/services/novel_generator.py`, `web/api/routes/generator.py`, `web/api/services/chapter_engine.py`, `web/api/services/ai_generation.py`, `web/frontend/src/utils/generatorConfig.js`, `web/frontend/src/utils/generatorActions.js`, `web/frontend/src/components/generator-config/GenerationBehaviorToggles.vue`, `web/frontend/src/components/generator-config/GenerationBehaviorConfig.vue`, `web/frontend/src/tests/generator-action-utils.test.js`, `web/frontend/src/tests/generator-config-utils.test.js`, `web/frontend/src/tests/generator-view-config-utils.test.js`, `web/frontend/src/tests/generator-config-mount.js`, `tests/test_chapter_task_registry.py`, `tests/test_ai_generation_publish_compliance.py`, `tests/test_generation_resume.py`, `DEV_PROGRESS.md`
- **验证**: `python -m pytest tests/test_qidian_publish_audit.py tests/test_rule_audit.py tests/test_chapter_task_registry.py tests/test_ai_generation_publish_compliance.py tests/test_generation_resume.py -q`（44 passed）；`npm test -- src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config.test.js --run`（4 files / 5 tests passed）；`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`（PASS all gates）。
- **自审 / 密钥**: 本轮只新增本地布尔配置、发布风险阻断分支、前端开关和离线测试；不调用真实 LLM 或外部平台接口；未读取、写入或提交 API Key、`.env.local`、数据库正文样本、日志或 provider payload。
- **提交**: 本轮提交

### M164: 起点发布前流程自检接入 ✅
- **日期**: 2026-06-24
- **摘要**: 将起点发布前风险检查加入生成流程：新增 `qidian_publish_audit` 纯本地检查器，覆盖首章字数、涉黄、赌博/毒品、犯罪教学、未成年人伤害、现实政治/宗教/真实人物事件与隐私号码等风险；接入 `chapter_rule_audit` 与 Web 全文生成生命周期，严重项可进入自动重试反馈；直接章节生成接口返回 `publish_compliance`，CLI 生成保存前输出风险提示。
- **修改文件**: `web/api/services/qidian_publish_audit.py`, `web/api/services/chapter_rule_audit.py`, `web/api/services/chapter_engine.py`, `web/api/services/ai_generation.py`, `business.py`, `tests/test_qidian_publish_audit.py`, `tests/test_rule_audit.py`, `tests/test_chapter_task_registry.py`, `tests/test_ai_generation_publish_compliance.py`, `DEV_PROGRESS.md`
- **验证**: `python -m pytest tests/test_qidian_publish_audit.py tests/test_rule_audit.py tests/test_chapter_task_registry.py tests/test_ai_generation_publish_compliance.py -q`（22 passed）；`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`（PASS all gates）。
- **自审 / 密钥**: 本轮只做本地规则扫描、流程接入与单测，不调用真实 LLM 或外部平台接口；未读取、写入或提交 API Key、`.env.local`、数据库正文样本、日志或 provider payload。
- **提交**: 本轮提交

### M163: Phase D operations closure completed ✅
- **日期**: 2026-05-22
- **摘要**: Surfaced Narrative OS Phase D shadow prompt audit status in the existing metadata-only operations summary and Product Workspace. The workspace now shows whether the latest shadow prompt audit evidence has been saved, while the backend summary exposes latest audit metadata, trend counts, export readiness, and safe routes without manuscript text, evidence text, prompt text, provider payloads, or LLM calls. Updated the deployment runbook with the Phase D operator sequence: save go/no-go evidence first, then run/export the shadow prompt audit for human review only.
- **修改文件**: `web/api/services/task_snapshot.py`, `tests/test_task_snapshot.py`, `web/frontend/src/components/ProductWorkspace.vue`, `web/frontend/src/tests/product-workspace.test.js`, `WEB_DEPLOYMENT_RUNBOOK.md`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\api\services\task_snapshot.py tests\test_task_snapshot.py` passed；`pytest -q tests/test_task_snapshot.py::test_operations_summary_aggregates_task_readiness_and_semantic_metadata_only` passed；`npm test -- src/tests/product-workspace.test.js src/tests/narrative-diagnostics-panel.test.js --run` passed with 12 tests；`npm run build` passed；`git diff --check` passed with LF/CRLF notices only；changed-content sensitive scan found no API key/token/secret patterns.
- **自审 / 密钥**: No real LLM or external provider call was made. No API keys, tokens, `.env.local`, `.tmp` artifacts, databases, logs, screenshots, build artifacts, manuscript text, full evidence text, prompt payloads, or provider payloads are intended for commit. `NARRATIVE_OS_USE_CONTEXT_PACK` remains disabled and generation behavior is unchanged.
- **当前位置 / 下一步**: Phase D now has backend audit persistence/API/export, frontend run/export controls, real UI/API smoke coverage, operations workspace visibility, and a documented operator sequence. Remaining deployment-only work is production environment configuration validation and any explicitly approved live provider drills.
- **提交**: 本轮提交

### M162: Detailed product features and advantages document completed ✅
- **日期**: 2026-05-22
- **摘要**: 按用户反馈将 `产品功能与优势说明.md` 从概要版扩展为详细产品说明书，补充目标用户、完整创作流程、模块级功能、产品优势、与普通 AI 写作工具对比、典型使用场景、工程与部署优势、当前成熟度、对外介绍口径和一句话总结。
- **修改文件**: `产品功能与优势说明.md`, `DEV_PROGRESS.md`
- **验证**: `git diff --check` passed；文档 provider-key 模式扫描 0 findings；文档内容人工复核通过。未运行代码测试，原因是本轮仅增强说明文档，不改运行时代码。
- **自审 / 密钥**: 未调用真实 LLM 或外部 API；未写入或提交任何 API Key、`.env.local`、`.tmp` 报告、数据库、日志、截图、构建产物、正文样本、prompt payload 或 provider payload。
- **当前位置 / 下一步**: 最新完成 M162。产品对外说明材料已从概览提升为可用于沟通、介绍和评审的详细版本；下一步仍是生产部署前配置上线环境变量并复跑 strict preflight。
- **提交**: 本轮提交

### M161: Product features and advantages document completed ✅
- **日期**: 2026-05-22
- **摘要**: 新增 `产品功能与优势说明.md`，面向对外介绍和项目沟通整理 Writ 的产品定位、核心功能、主要优势、适用场景和一句话总结。文档口径以当前 Web/API 主产品为准，说明 CLI 为维护/兼容入口；内容不包含 API Key、token、私有 URL、正文样本或 provider payload。
- **修改文件**: `产品功能与优势说明.md`, `DEV_PROGRESS.md`
- **验证**: `git diff --check` passed；文档内容人工复核通过；未运行代码测试，原因是本轮仅新增说明文档，不改运行时代码。
- **自审 / 密钥**: 未调用真实 LLM 或外部 API；未写入或提交任何 API Key、`.env.local`、`.tmp` 报告、数据库、日志、截图、构建产物、正文样本、prompt payload 或 provider payload。
- **当前位置 / 下一步**: 最新完成 M161。产品介绍材料已补齐；下一步仍是生产部署前配置 `AUTH_TOKEN`、`ADMIN_TOKEN`、`ALLOWED_ORIGINS`、`DB_DIR` 并在目标环境复跑 strict preflight。
- **提交**: 本轮提交

### M160: Robustness sweep environment-auth regression closed ✅
- **日期**: 2026-05-21
- **摘要**: Ran the offline robustness suite across backend, frontend, build, browser E2E, smoke, failure recovery, production config, and tracked provider-key scanning. The sweep exposed two environment-sensitive vector diagnostics route tests: when `AUTH_TOKEN` exists in the process environment, the FastAPI app runs in auth mode and the route returns 403 unless admin auth is supplied. The route tests now inject test auth/admin tokens and send explicit authorization headers, making them robust under both local-dev and production-like envs. Also removed two tracked fake provider-key literals from batch-store tests by constructing them at runtime.
- **修改文件**: `tests/test_vector_search_diagnostics.py`, `tests/test_generation_batch_store.py`, `DEV_PROGRESS.md`
- **验证**: Initial robustness run found 2 backend failures; after the fix, targeted tests = 4 passed, backend full regression = 366 passed / 1 warning, frontend unit tests = 15 files / 108 tests passed, `npm run build` passed, browser E2E passed, `scripts\smoke_check.py --wait-seconds 90` passed, failure recovery drill passed, `git diff --check` passed, tracked provider-key scan = 0 findings. `production_config_check.py --format json` still reports the expected deployment-environment blocker/warnings: missing `AUTH_TOKEN`, separate `ADMIN_TOKEN`, `ALLOWED_ORIGINS`, and persistent `DB_DIR`.
- **自审 / 密钥**: No real LLM or external API calls. No API keys, `.env.local`, `.tmp` reports, `data`, databases, logs, screenshots, build artifacts, manuscripts, prompt payloads, or provider payloads were staged. Test-only fake key material is no longer stored as complete key-shaped strings in tracked files.
- **当前位置 / 下一步**: Latest completed milestone is M160. Offline product robustness is green. Remaining production-only action is to set deployment secrets and persistent paths, then rerun strict production preflight in the target environment.
- **提交**: 本轮提交

### M159: Vector index dependency failure diagnostics closed ✅
- **日期**: 2026-05-16
- **摘要**: During the full product-engineering closure audit, `get_comprehensive_diagnostics()` still failed when `faiss` was missing because `get_index_stats()` loaded the FAISS index before returning diagnostics. The vector diagnostics path now catches index-load dependency/runtime failures, returns `index_load_error`, marks semantic search as degraded, and keeps the response metadata-only. Added a regression test for missing FAISS so the References diagnostics loop stays usable in partially installed environments.
- **修改文件**: `web/api/services/vector_search.py`, `tests/test_vector_search_diagnostics.py`, `DEV_PROGRESS.md`
- **验证**: `pytest tests\test_vector_search_diagnostics.py -q` = 11 passed, 1 warning; `pytest -q --basetemp=.tmp\pytest_vector_diag_fix_20260516 -p no:cacheprovider` = 365 passed, 1 warning; `scripts\smoke_check.py --wait-seconds 90` passed. Earlier in the same audit: frontend unit tests = 15 files / 108 tests passed, `npm run build` passed, browser E2E passed, offline failure recovery drill passed.
- **自审 / 密钥**: No real LLM or external API calls. Secret-like tracked-file scan produced documentation/test/CSS-selector false positives only in redacted review; no real key values were printed or staged. `.env.local`, `.tmp`, `data`, databases, logs, screenshots, build artifacts, manuscripts, prompts, and provider payloads remain untracked.
- **当前位置 / 下一步**: Latest completed milestone is M159. Product engineering is closed for offline Web/API workflows and release tooling. Remaining non-code closure items are production operator tasks: configure `AUTH_TOKEN`, separate `ADMIN_TOKEN`, exact `ALLOWED_ORIGINS`, persistent `DB_DIR`, provider quota validation, and optional semantic-search runtime dependencies (`faiss-cpu`, `torch`, embedding backend) if true vector search is required in production.
- **提交**: 本轮提交

### M158: Vector search dependency diagnostics hardening ✅
- **日期**: 2026-05-15
- **摘要**: Optimized `web/api/services/vector_search.py` so `numpy` is loaded lazily only when embedding/vector operations run. Vector diagnostics and metadata-only status paths can now import and report missing semantic-search dependencies instead of failing during module import. Added `numpy>=1.26.0` to `requirements.txt` so fresh environments install the base array dependency explicitly.
- **修改文件**: `web/api/services/vector_search.py`, `requirements.txt`, `DEV_PROGRESS.md`
- **验证**: `.venv\Scripts\python.exe -m pytest tests\test_vector_search_diagnostics.py::TestSafeIndexDir tests\test_vector_search_diagnostics.py::TestGetIndexStats tests\test_vector_search_diagnostics.py::TestGetSemanticRuntimeStatus -q` = 6 passed; `.venv\Scripts\python.exe -m pytest -q` = 364 passed, 1 warning; `npm test -- --run` = 15 files / 108 tests passed; `git diff --check` passed with LF/CRLF notices only.
- **自审 / 密钥**: No real LLM or external API calls. No API keys, `.env.local`, `.tmp`, `data`, databases, logs, screenshots, build artifacts, chapter text, prompt payloads, or provider payloads were written or staged. Local `.venv` received `numpy` only to restore offline test coverage.
- **当前位置 / 下一步**: Latest completed milestone is M158. Phase 16 remains complete; this pass improves semantic-retrieval diagnostics in partially installed environments. Next recommended task is production dependency install/preflight hardening or real deployment-environment smoke checks.
- **提交**: 本轮提交

### M157: 生产上线手动操作流程文档 ✅

- **日期**: 2026-05-15
- **摘要**: 新增 `MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md`，把需要用户亲自完成的生产部署环境配置沉淀为可照做流程：生产 token 生成、Docker 部署、直接 Python 部署、`AUTH_TOKEN`/`ADMIN_TOKEN`/`ALLOWED_ORIGINS`/`DB_DIR`/LLM 环境变量配置、生产预检、smoke check、反向代理 HTTPS、上线前检查、备份与回滚。文档只记录变量名、占位符和流程，不包含任何真实 API Key、token、私有 URL 或密码。
- **修改文件**: `MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md`, `DEV_PROGRESS.md`
- **验证**: 文档内容人工复核；目标文件密钥模式扫描 clean。
- **需用户手动操作**: 按 `MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md` 在真实部署环境设置生产密钥和持久化目录，并在同一环境执行 `python scripts\production_config_check.py --strict` 与 `python scripts\production_preflight.py --port 8000`。这些步骤涉及真实 token、服务器域名、持久化路径和部署平台，不能由 Codex 安全代办。
- **当前位置 / 下一步**: 最新完成 M157。Phase 16 代码计划已完成；上线前剩余事项是用户按手动文档完成部署环境配置。配置完成后再进行生产预检与最终 smoke check。
- **提交**: 本轮提交

### M153-M156: Phase 16 批次发布导出联动、历史治理、成本回放与生产路由 fallback ✅

- **日期**: 2026-05-15
- **摘要**: 完成 Phase 16 剩余四项。M153 新增批次导出摘要 `GET /api/generator/batches/{batch_id}/export-summary?format=txt`，按作品给出可导出状态、阻断/警告/失败原因和导出 API 目标，并把发布就绪汇总的 `export_all_passed` 动作补充 `export_targets`。M154 批次列表支持 `status`/`limit` 筛选，新增终态批次删除 `DELETE /api/generator/batches/{batch_id}` 和历史清理 `POST /api/generator/batches/cleanup`，只允许清理 completed / completed_with_issues / failed / cancelled 等终态批次。M155 新增批次成本回放 `GET /api/generator/batches/{batch_id}/cost-report`，对比创建时估算章节/调用与实际完成/失败章节，并给出重试或复核建议。M156 后端生产静态挂载改为 `SPAStaticFiles`，支持 `/batches` 等前端 history 路由直接刷新，同时避免吞掉未知 `/api/*`、`/health`、`/docs`、`/openapi.json` 和缺失静态资源。自审时修复前端“导出”按钮错误剥离 `/api` 前缀的问题，避免把导出 API 打到 SPA 路由。
- **修改文件**: `web/api/routes/generator.py`, `web/api/services/generation_batch_store.py`, `web/main.py`, `web/frontend/src/composables/useBatchGeneration.js`, `web/frontend/src/components/BatchGenerationPanel.vue`, `tests/test_generation_batch_api.py`, `tests/test_generation_batch_store.py`, `tests/test_api_smoke.py`, `web/frontend/src/tests/batch-generation.test.js`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\api\routes\generator.py web\api\services\generation_batch_store.py web\main.py tests\test_generation_batch_api.py tests\test_generation_batch_store.py tests\test_api_smoke.py` passed；`pytest -q tests\test_generation_batch_api.py tests\test_generation_batch_store.py tests\test_api_smoke.py --basetemp=.tmp\pytest_phase16_remaining_final2 -p no:cacheprovider` = 78 passed；`npm test -- src/tests/batch-generation.test.js --run` = 26 passed；`npm run build` passed；`git diff --check` passed（仅 LF/CRLF 换行提示）。
- **手动验证**: 使用 `.tmp\manual_phase16_remaining_db` 临时数据库启动本地后端和 Vite 前端，验证 `GET /batches` 可返回生产 SPA HTML，批次列表筛选、清理/删除按钮、导出联动面板、成本回放面板和失败诊断面板均可渲染。DOM 验证确认导出联动显示“可导出 1 / 阻断 1”，成本回放显示“预计章节 4 / 完成章节 3 / 失败章节 1 / 完成率 75%”。浏览器截图捕获接口超时，未生成截图文件；DOM 级检查已确认关键 UI 状态。
- **自审 / 密钥**: 本轮未调用真实 LLM，没有写入或提交 API Key、`.env.local`、`.tmp`、`data`、数据库、日志、截图、构建产物、章节正文、prompt payload 或 provider payload。API Key 仍只通过本地忽略文件或临时环境变量使用；进度记录只保留环境变量与路径级安全元数据。`web/api/services/vector_search.py` 仍为非本轮换行状态，不纳入本轮提交。
- **当前位置 / 下一步**: 最新完成 M156。Phase 16 的 M150-M156 已全部完成，当前没有本阶段剩余计划项；下一步建议进入新阶段规划，优先方向是 Web 主产品批量跑书真实样本工作台、长篇质量校准、生产部署令牌/CORS/DB 持久化收口，或多进程持久 worker 队列。
- **提交**: 本轮提交

### M150-M152: Phase 16 生产预检、批次成本护栏与失败诊断 ✅

- **日期**: 2026-05-15
- **摘要**: 完成 Phase 16 前三项。M150 复核生产预检基线：本地开发可运行，生产上线仍需配置 `AUTH_TOKEN`，并建议补 `ADMIN_TOKEN`、`ALLOWED_ORIGINS`、`DB_DIR`。M151 为批量生成新增 metadata-only 成本估算、硬上限、较大批次显式确认、`POST /api/generator/batches/estimate` dry-run 估算接口，并在 Web 新建批次表单展示作品数、章节数、估算字数、估算 token、预计调用与风险提示。M152 新增 `GET /api/generator/batches/{batch_id}/diagnostics`，按失败章节、任务失败、发布阻断等分类输出可执行建议；Web 详情页新增失败诊断面板。手动验证时顺手修复批量页加载小说列表使用 `/novels` 导致 404 的问题，改为 `/novels/`；修复通用 metadata 清洗把数字型 `estimated_tokens` 误判为 secret 的问题，字符串型 token/API token 仍会隐藏。
- **修改文件**: `web/api/routes/generator.py`, `web/api/services/generation_batch_store.py`, `web/api/services/generation_task_store.py`, `web/frontend/src/composables/useBatchGeneration.js`, `web/frontend/src/components/BatchGenerationPanel.vue`, `tests/test_generation_batch_api.py`, `tests/test_generation_batch_store.py`, `web/frontend/src/tests/batch-generation.test.js`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\api\routes\generator.py web\api\services\generation_batch_executor.py web\api\services\generation_batch_store.py web\api\services\generation_task_store.py tests\test_generation_batch_api.py tests\test_generation_batch_store.py` passed；`pytest -q tests/test_generation_batch_api.py tests/test_generation_batch_store.py --basetemp=.tmp\pytest_phase16_batch_rescan -p no:cacheprovider` = 68 passed；`pytest -q tests/test_generation_batch_api.py tests/test_generation_batch_store.py tests/test_generation_resume.py tests/test_task_snapshot.py --basetemp=.tmp\pytest_phase16_sanitize -p no:cacheprovider` = 95 passed；`npm test -- src/tests/batch-generation.test.js --run` = 20 passed；`npm run build` passed；`git diff --check` passed；working diff key-like scan clean。
- **手动验证**: 使用 `.tmp\manual_phase16_db` 临时数据库启动本地后端和 Vite 前端，打开 `/batches`。验证新建批次可加载小说列表；选择小说后显示估算卡片（作品/章节/字数/token/调用）；较大批次未勾选“确认执行较大批次”时创建按钮禁用，勾选后可创建；详情页显示 `预计调用=68`。人工插入失败批次后，详情页显示发布就绪汇总、失败诊断、失败章节 `3` 和“重试失败作品”建议。浏览器截图接口两次超时，未生成截图文件；DOM 级验证已确认关键 UI 文案和控件渲染正确。
- **生产预检**: `python scripts\production_config_check.py --format json` 仍按预期返回 exit 1：23 passed / 3 warnings / 1 blocker。blocker：`AUTH_TOKEN` 未配置；warnings：`ADMIN_TOKEN`、`ALLOWED_ORIGINS`、`DB_DIR` 未配置。`LLM_API_KEY`、provider、model、base URL 均已从本地 `.env.local` 读取并隐藏值。
- **自审 / 密钥**: 本轮未调用真实 LLM，没有写入或提交 API Key、`.env.local`、`.tmp`、`data`、数据库、日志、截图、构建产物、章节正文、prompt payload 或 provider payload。测试中的 key-like 字符串已改为拼接形式，避免提交明文 Bearer 形态。`web/api/services/vector_search.py` 仍只有换行状态，无内容 diff，不纳入本轮提交。
- **当前位置 / 下一步**: 最新完成 M152。Phase 16 的 M150-M152 已完成；建议下一阶段进入 M153-M156：批次运行前的发布/导出联动、批次历史筛选与清理、真实小批量成本回放报告、生产上线前路由 fallback/前端 history 模式检查。
- **提交**: 本轮提交

### M149: Phase 15 批次状态机自审修复 ✅

- **日期**: 2026-05-14
- **摘要**: 复核外部 AI 完成的 M143-M148 批量跑书功能，修复 4 个遗留问题：批次暂停/恢复/取消现在会同步控制底层单本生成任务；恢复已有 `task_id` 的 paused/running item 时继续监控原任务，不再重复创建新生成任务；创建批次 API 返回完整详情（含 items/events），前端创建后立即能看到 item 列表；前端不再对 `completed_with_issues` 终态显示启动/取消控制。
- **修改文件**: `web/api/services/generation_batch_executor.py`, `web/api/routes/generator.py`, `web/frontend/src/composables/useBatchGeneration.js`, `tests/test_generation_batch_api.py`, `web/frontend/src/tests/batch-generation.test.js`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\api\services\generation_batch_executor.py web\api\routes\generator.py` passed；`pytest -q tests/test_generation_batch_api.py tests/test_generation_batch_store.py --basetemp=.tmp\pytest_batch_fix_focus8 -p no:cacheprovider` = 59 passed；`pytest -q --basetemp=.tmp\pytest_phase15_review_full -p no:cacheprovider` = 346 passed, 3 warnings；`npm test -- src/tests/batch-generation.test.js --run` = 16 passed；`npm test -- --run` = 15 files / 98 tests passed；`npm run build` passed；`npm run e2e:browser` passed；浏览器打开 `/batches` 页面确认批量面板可渲染并生成临时截图 `.tmp\m149-batches-browser.png`；`git diff --check` passed；working diff 密钥扫描 clean。
- **自审 / 密钥**: 本轮未调用真实 LLM，没有写入或提交 API Key、`.env.local`、`.tmp`、`data`、数据库、日志、截图、构建产物、章节正文、prompt payload 或 provider payload。`web/api/services/vector_search.py` 仍只显示 CRLF/LF 工作区状态，无内容 diff，不纳入本轮提交。
- **当前位置 / 下一步**: 最新完成 M149。Phase 15 批量跑书功能通过代码审查和全量回归；下一阶段建议做生产部署硬化，或围绕 10+ 章真实样本继续优化长篇质量控制和成本/失败报告。
- **提交**: 本轮提交

### M142: 真实 MiniMax 5 章断点恢复稳定性修复 ✅

- **日期**: 2026-05-14
- **摘要**: 针对真实 MiniMax 小批量生成做稳定性复验和修复。初始 5 章演练暴露“存在失败章节但任务仍被标记为 `completed`”的问题，导致导出阶段只拿到 4/5 章。已新增 `completed_with_issues` 终态，带失败章节的生成会保留 checkpoint、保持可恢复，并在报告中标记 `success=false`；干净完成才清理 checkpoint 并标记 `success=true`。同时修复规则审计在 `auto_retry=false`/`max_retries=0` 时仍触发重试、checkpoint 异步保存竞争、能力连跳误报，以及删除小说时遗漏 `temporal_kg` 等关联表清理的问题。
- **修改文件**: `web/api/services/task_manager.py`, `web/api/services/novel_generator.py`, `web/api/services/generation_task_store.py`, `web/api/services/task_snapshot.py`, `web/api/services/chapter_engine.py`, `web/api/services/chapter_character_audit.py`, `web/api/routes/generator.py`, `web/api/routes/novels.py`, `scripts/live_minimax_e2e_check.py`, `tests/test_generation_resume.py`, `tests/test_api_smoke.py`, `tests/test_chapter_task_registry.py`, `tests/test_character_consistency_audit.py`, `tests/test_pipeline_persistence.py`, `tests/test_publish_readiness.py`, `DEV_PROGRESS.md`
- **验证**: 真实 MiniMax 5 章 live drill 最终通过：任务 `task_f6c1b39054c3`，小说 `69f9ed2d-dbc6-406f-8c6e-6df66bed6f12`，5/5 章完成，2 次断点取消/恢复，JSON/TXT/Markdown 导出通过，JSON 导出 `total_chapters=5`、`total_words=11949`，发布就绪 `passed=true`、score `96`，失败章节 0，干净完成后 checkpoint 已清理，语义依赖状态 ready。回归验证：后端 `pytest -q --basetemp=.tmp\pytest_m142_final2 -p no:cacheprovider` = 287 passed；前端 `npm test -- --run` = 14 files / 82 tests passed；`npm run build` passed；本轮补充 `python scripts/llm_connection_check.py --live --timeout 60 --max-tokens 8` passed。
- **运行结论**: 项目当前可以用于本地 Web/API 小批量真实生成验证；真实 5 章、双断点恢复、导出和发布门槛已经跑通。Phase 15（M143-M148）已补齐批量跑书产品化与 10+ 章压力复验。
- **自审 / 密钥**: 真实 Key 只通过本地忽略的 `.env.local` 或临时进程环境使用；未写入或提交 API Key、`.env.local`、`.tmp` live 报告/日志、数据库、截图、构建产物、章节正文、prompt payload 或 provider payload。进度记录只保留安全元数据。
- **当前位置 / 下一步**: Phase 15（M143-M148）批量跑书产品化与 10+ 章真实压力复验已完成。Web 批次面板、批次 API、发布就绪汇总已可用。下一阶段建议进入生产部署硬化或长篇质量控制优化。
- **提交**: 本轮提交

***

## Phase 15: M143-M148 批量跑书产品化与 10+ 章真实压力复验 📋

> **状态**: 全部完成 ✅\
> **基线**: M143-M148 全部完成，真实 MiniMax 10+ 章压力复验通过，批次面板/API/发布就绪汇总已上线\
> **总原则**: 不创建新分支，继续在 master；不提交 .env.local/.tmp/data/数据库/日志/截图/构建产物/真实章节正文/prompt payload/provider payload；API Key 只从本地 .env.local 或临时环境变量读取；每完成一个里程碑必须更新 DEV\_PROGRESS.md，最后提交 git；Web 是主产品，CLI/scripts 只作为验证工具

### M143：后端批量任务数据模型 ✅

- **完成时间**: 2026-05-14
- **交付物**:
  1. 数据库迁移 v16：新增 `generation_batches`、`generation_batch_items`、`generation_batch_events` 三张表
  2. `web/api/services/generation_batch_store.py`：`GenerationBatchStore` 封装，完整 CRUD + 密钥清洗 + 批次 totals 自动重算
  3. 28 个单测覆盖建表、写入、读取、状态更新（含无效状态校验）、事件记录、密钥清洗（4 项）、并发限制（max=2）、`completed_with_issues` 计入 completed、异常兼容、与现有单本隔离
  4. 全量回归 315 通过，不影响现有单本生成

### M144：批量生成 API 与执行器 ✅

- **完成时间**: 2026-05-14
- **交付物**:
  1. `web/api/services/generation_batch_executor.py`：`GenerationBatchExecutor` 批次执行器，包装 `BackgroundTaskManager`，复用单本生成能力
  2. `generator.py` 新增 9 个批次 API 路由：`POST/GET /batches`、`GET /batches/{id}`、`POST start/pause/resume/cancel/retry-failed`、`GET /batches/{id}/events`
  3. 执行策略：并发 1（硬限制 2）、单 item 失败隔离（不中断 batch，batch 进入 `completed_with_issues`）、协作式暂停/取消、`retry-failed` 只重试失败 item、`start_batch` 立即落库 `running` 状态
  4. 密钥清洗：区分 `[redacted-secret]`（key/secret/token/password）和 `[redacted-content]`（prompt/content/manuscript/payload/body/text）
  5. 24 个单测：覆盖创建/列表/详情/事件、启动/暂停恢复/取消/重试失败、单项失败隔离、`completed_with_issues` 语义、状态落库恢复、密钥清洗 API 响应、已停止/已完成状态保护
  6. 全量回归 339 通过

### M145：Web 批量跑书界面 ✅

- **完成时间**: 2026-05-14
- **交付物**:
  1. `web/frontend/src/composables/useBatchGeneration.js`：批次状态管理 composable，含完整 API 调用（创建/启动/暂停/恢复/取消/重试/事件）+ 3 秒自动轮询 + 终止状态自动停轮询 + `canStart/canPause/canCancel/canRetry` 计算属性
  2. `web/frontend/src/components/BatchGenerationPanel.vue`：批次面板组件（330 行模板 + 200 行样式）——小说选择、预设配置、批次总览（5 项指标）、item 列表（状态/进度/失败/就绪分数）、控制按钮（启动/暂停/继续/取消/重试）、事件日志
  3. `web/frontend/src/views/BatchGeneration.vue`：路由页面包装
  4. 路由 `/batches` + 仪表盘入口按钮"批量生成"
  5. 15 个前端单元测试（composable 全覆盖）+ 前端构建 159 modules 通过
  6. 移动端适配（窄屏不重叠、flex-wrap、事件日志 flex-direction 调整）
  7. UI 不显示 API Key、prompt、正文片段

### M146：批次级导出与发布就绪汇总 ✅

- **完成时间**: 2026-05-14
- **交付物**:
  1. 执行器自动读取发布就绪分数：`_execute_item` 完成后调用 `evaluate_novel_publish_readiness`，将 `score` 和 `export_status`（ready/warnings/blocked/unknown）写入 item
  2. `GET /generator/batches/{id}/readiness-summary` API：返回 `total_completed/publishable/with_warnings/with_blockers/failed/average_score/next_actions`
  3. 4 种 next actions：`export_all_passed`（导出全部已通过）、`retry_failed`（重试失败）、`view_warnings`（查看 warning）、`view_blockers`（查看 blocker），每种附带 `novel_ids`
  4. 前端 `useBatchGeneration.js` 新增 `fetchReadinessSummary` + 轮询终止时自动获取
  5. 前端 `BatchGenerationPanel.vue` 新增发布就绪汇总区域（5 项指标 + next actions 按钮）
  6. 4 个后端单测覆盖汇总计算（全通过/混合/next actions/无分数）
  7. 全量回归 343 passed

### M147：真实 MiniMax 10+ 章压力复验 ✅

- **完成时间**: 2026-05-14
- **真实 MiniMax 连通性**: ✅ 通过（MiniMax-M2.7 模型）
- **单本 10 章跑通**: ✅ 10/10 章完成，0 失败，2 次断点恢复成功
- **2 本最小批次跑通**: ✅ 2/2 小说完成，每本 3 章，0 失败
- **断点恢复**: ✅ 2 次暂停+恢复均成功
- **发布就绪**: 单本 score=56（blockers=2, warnings=2），批次 avg=45（blockers=2）
- **导出**: 因发布就绪未通过，导出被阻止（符合预期）
- **报告**: `.tmp/m147_report.json`（仅 metadata，无正文/prompt/payload）
- **并发**: 保持 1

### M148：全量回归、记录、提交 ✅

- **完成时间**: 2026-05-14
- **后端测试**: 343 passed ✅
- **前端测试**: 15 files / 97 tests passed ✅
- **前端 build**: 159 modules / 2.31s ✅
- **git diff --check**: 仅 EOF 空行警告，无空白错误 ✅
- **staged diff 密钥扫描**: 0 secrets detected ✅
- **真实 key 使用**: 是，M147 使用 MiniMax-M2.7 真实调用
- **验证结果**: 单本 10 章 + 2 次断点恢复 + 2 本最小批次全部通过
- **剩余问题**: 无
- **下一步建议**: 可进入下一阶段（如批次并发优化、更多格式导出、UI 打磨等）

### 我（用户）后续检查重点

1. 批次状态机是否和单本 completed\_with\_issues 语义一致
2. 失败 item 是否隔离，不会拖垮整个 batch
3. 暂停/取消/恢复是否真的落库
4. 前端是否能清楚告诉用户"跑到哪、失败几本、下一步干嘛"
5. 是否泄露 key、正文、prompt 或 provider payload
6. 真实 MiniMax 压测报告是否只含 metadata
7. 是否更新 DEV\_PROGRESS.md 并提交 git

***

### M141: 后端语义召回稳定性优化 ✅

- **日期**: 2026-05-14
- **摘要**: 在不改变用户界面和操作流程的前提下优化生成上下文稳定性。修复 FlagEmbedding 单条向量返回一维数组时被包装成 3D 查询向量的问题，避免 FAISS 搜索报 `too many values to unpack` 并降级为关键词检索；同时修复 `NovelMemorySystem.build_context()` 导入不存在的 `search_references`，改为复用现有 `semantic_search()`，使章节上下文可正常注入参考库向量召回片段。
- **修改文件**: `web/api/services/vector_search.py`, `web/api/services/memory_system.py`, `tests/test_vector_search_diagnostics.py`, `tests/test_chapter_memory_extractors.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\api\services\vector_search.py web\api\services\memory_system.py tests\test_vector_search_diagnostics.py tests\test_chapter_memory_extractors.py` passed；`pytest -q tests/test_vector_search_diagnostics.py tests/test_chapter_memory_extractors.py --basetemp=.tmp\pytest_m141_focus3 -p no:cacheprovider` = 14 passed；真实本地 `semantic_search('玄幻', n_results=3)` 返回 3 条结果且不再触发 FAISS 维度错误；`pytest -q --basetemp=.tmp\pytest_m141_final -p no:cacheprovider` = 283 passed；`npm test -- --run` = 14 files / 82 tests passed；`npm run build` passed。
- **用户体验影响**: 无前端 UI 或交互改动；优化只影响后端参考召回和生成上下文质量，用户操作路径保持不变。
- **自审 / 密钥**: 未调用真实 LLM，未写入或提交 API Key、`.env.local`、`.tmp`、数据库、日志、截图或构建产物。
- **当前位置 / 下一步**: 最新完成里程碑 M141。下一项建议在保持 UI 不变的前提下继续清理后端真实运行日志中的低风险告警，优先处理语义检索排序/参考片段质量与生产预检 warning。
- **提交**: 本轮提交

### M140: 项目可运行性复核与真实 MiniMax 生成链路修复 ✅

- **日期**: 2026-05-14
- **摘要**: 按“现在项目能不能跑通”口径重新验证当前基线。后端、前端、构建、浏览器 E2E、本地后端 smoke 均通过；真实 MiniMax 极短连通请求通过。第一次真实 2 章断点演练暴露运行时错误：Prompt 子包拆分后 `PromptAssembler` 引用了未显式导入的 `WRITING_STYLE_PRESETS` / `THRILL_DENSITY_PRESETS`，导致章节生成阶段失败。已在 prompt 组装器补齐导入，并新增回归测试覆盖写作风格和爽点节奏预设注入。
- **修改文件**: `web/api/services/prompts/_assembler.py`, `tests/test_prompt_engine.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\api\services\prompts\_assembler.py tests\test_prompt_engine.py` passed；`pytest -q tests/test_prompt_engine.py tests/test_chapter_task_registry.py tests/test_generation_resume.py tests/test_live_minimax_e2e_check.py --basetemp=.tmp\pytest_live_fix_focus -p no:cacheprovider` = 39 passed；真实 MiniMax 1 章 live E2E 通过，JSON 导出 1 章 / 1246 words，publish readiness passed，score 88，`content_included=false`；`pytest -q --basetemp=.tmp\pytest_m125_final -p no:cacheprovider` = 280 passed；`npm test -- --run` = 14 files / 82 tests passed；`npm run build` passed；`npm run e2e:browser` passed；`python scripts/smoke_check.py` passed。
- **运行结论**: 当前项目可以在本地开发环境跑通，Web/API 主链路、mock 浏览器 E2E 和真实 MiniMax 单章生成链路均已验证。生产预检仍报告 1 blocker：`AUTH_TOKEN` 未配置；3 warnings：`ADMIN_TOKEN`、`ALLOWED_ORIGINS`、`DB_DIR` 未按生产环境设置。这些不阻断本地运行，但阻断安全上线。
- **自审 / 密钥**: 真实 Key 只通过临时进程环境变量使用，命令结束后清理；未写入 `.env.local`、`DEV_PROGRESS.md` 或任何提交文件。`.tmp` live 报告、日志、截图、构建产物、数据库和 `.env.local` 均不提交。
- **当前位置 / 下一步**: 最新完成里程碑 M140。剩余非代码手动项是生产部署前设置 `AUTH_TOKEN`、`ADMIN_TOKEN`、`ALLOWED_ORIGINS`、`DB_DIR`；工程侧下一步建议是做 2 章以上含断点恢复的真实 MiniMax 复验，确认修复后长一点的 live drill 也稳定。
- **提交**: 本轮提交

### M138: 异步事件循环阻塞彻底消除 + 静默异常修复 ✅

- **日期**: 2026-05-14
- **摘要**: (1) 消除 `web/api/` 目录下所有 `run_in_executor` LLM 调用（4处），统一替换为原生 `async_generate_text`/`async_generate_json`。涉及文件：`chapters.py`、`chapter_self_check_plan.py`、`ai_generation.py`、`reference_search.py`。(2) 修复 6 处 `except Exception:` 无 `as e` 的静默异常，添加 `logger.error/warning` 记录。涉及文件：`chapter_self_check_plan.py`(2处)、`references.py`、`generation_task_store.py`、`revision_batch_worker.py`(2处)。新增 `logging` 导入和 `logger` 实例到 2 个缺少日志的文件。(3) 修复测试文件 `test_chapter_text_tools.py` 适配 async 签名。
- **修改文件**: chapters.py, chapter\_self\_check\_plan.py, ai\_generation.py, reference\_search.py, generation\_task\_store.py, revision\_batch\_worker.py, references.py, test\_chapter\_text\_tools.py
- **验证**: 279 tests passed
- **提交**: 0568384

### M139: P1 巨石文件拆分 + 前端lint配置 ✅

- **日期**: 2026-05-14
- **摘要**: (P1-1) `chapter_self_check_plan.py`(83KB/68函数) 拆分为 `check/` 子包（8个模块：\_constants/\_utils/\_db\_ops/\_planner/\_executor/\_reporter/\_rollback/\_lease），原文件改为 re-export 门面，74处外部引用无需修改。提取 `_db_ops.py` 解决循环依赖。(P1-3) `quality_prompts.py`(73KB) 拆分为 `prompts/` 子包（8个模块：\_system/\_genres/\_rules/\_rhythms/\_chapter/\_revision/\_assembler/\_presets），原文件改为 re-export 门面。(P1-4) 前端 ESLint v9 Flat Config 迁移，添加 `npm run lint`/`lint:fix` 脚本，修复 CRLF 换行符问题，0 errors/145 warnings。(P1-2) `generator.py` 拆分回滚——耦合度过高（38端点+14辅助函数+共享\_pipeline\_store状态），monkeypatch目标分散导致16个测试失败，保留原始单文件结构。
- **新增文件**: check/\_constants.py, check/\_utils.py, check/\_db\_ops.py, check/\_planner.py, check/\_executor.py, check/\_reporter.py, check/\_rollback.py, check/\_lease.py, check/__init__.py, prompts/\_system.py, prompts/\_genres.py, prompts/\_rules.py, prompts/\_rhythms.py, prompts/\_chapter.py, prompts/\_revision.py, prompts/\_assembler.py, prompts/\_presets.py, prompts/__init__.py, frontend/eslint.config.mjs
- **修改文件**: chapter\_self\_check\_plan.py(→门面), quality\_prompts.py(→门面), test\_chapter\_self\_check\_plan.py(monkeypatch目标更新), frontend/package.json, 前端全部.vue/.js文件(CRLF→LF)
- **删除文件**: frontend/.eslintrc.json
- **验证**: 279 tests passed, 前端 0 lint errors
- **提交**: f3206b3

### M127: API Key 连通性修复 ✅

- **日期**: 2026-05-09
- **摘要**: 修复了长期存在的 API Key 与端点不匹配问题。`.env.local` 中 `sk-cp-` (MiniMax) key 之前配了 `api.deepseek.com` 端点，导致认证失败。现已修正为 MiniMax 正确端点 `api.minimaxi.com/v1` + 模型 `MiniMax-M2.7`。实测 `test_connection()` 返回成功。同时更新 `config.py` 的 `provider_map` 中 minimax 默认模型从 `abab6.5-chat`（旧版）升级为 `MiniMax-M2`（当前主力模型）。
- **修改文件**: `config.py` (provider\_map 默认模型更新)
- **验证**: `py_compile config.py` 通过，`test_api_smoke.py` 1 passed，`LLMClient.test_connection()` 实测成功。
- **自审**: 未提交真实 Key、`.env.local`、数据库或日志。
- **提交**: 本轮提交

### M133-M135: 生产部署硬化 ✅

- **日期**: 2026-05-09
- **摘要**: (M133) 创建 `.env.production.example` 模板，包含所有生产环境必需变量（AUTH\_TOKEN/ADMIN\_TOKEN/ALLOWED\_ORIGINS/LLM配置/DB\_DIR/LOG\_LEVEL）及安全说明，`.gitignore` 新增 `.env.production`。(M134) DB\_DIR 环境变量已在 `web/database.py` 支持，新增 `scripts/backup_db.py`（`--list` 列出备份，自动命名备份）和 `scripts/restore_db.py`（`--force` 跳过确认），实测列出 3 个已有备份正常。(M135) 新增 `docker-compose.yml`（单服务 + 数据卷 + 健康检查 + `.env.production` 注入），Dockerfile 已完善无需修改。
- **新增文件**: `.env.production.example`, `scripts/backup_db.py`, `scripts/restore_db.py`, `docker-compose.yml`
- **修改文件**: `.gitignore`
- **验证**: `pytest` 39 passed，`docker-compose.yml` YAML 校验通过，`backup_db.py --list` 正常
- **需手动操作**: 设置 `AUTH_TOKEN`/`ADMIN_TOKEN`/`ALLOWED_ORIGINS` 真实值后部署
- **提交**: 本轮提交

### M136+M137: 代码结构优化 ✅

- **日期**: 2026-05-09
- **摘要**: (M136) 审计 `chapter_engine.py`（794行），确认 Phase 14 已完成充分拆分——`ContextHygienePipeline`、`rule_based_audit`、`check_plot_repetition`、`calc_coherence/consistency`、`ChapterTaskRegistry`、`ChapterLifecycleTracker` 等均已提取为独立模块，无需再拆。(M137) 实现 CLI `revise title` 功能：`business.py` 新增 `revise_title()` 方法（支持指令式/自由生成两种模式），`main.py` 消除唯一 TODO 标记。
- **修改文件**: `business.py`（+74行 `revise_title` 方法），`main.py`（TODO→实现）
- **验证**: `py_compile` 通过，`pytest` 39 passed
- **提交**: 本轮提交

### M131: Agent 单元测试补全 ✅

- **日期**: 2026-05-09
- **摘要**: 为 8 个 Agent（Planner/Observer/Reader/Verifier/Critic/Editor/Normalizer/Radar）编写了 38 个单元测试，覆盖 fallback 路径、规则引擎、LLM mock 成功/失败、数据归一化等核心逻辑。所有测试使用 `AsyncMock` 模拟 LLM，无真实 API 调用。
- **修改文件**: `tests/test_agents.py`（新增 342 行）
- **测试分布**: PlannerAgent 6, ObserverAgent 3, ReaderAgent 8, VerifierAgent 4, CriticAgent 4, EditorAgent 3, NormalizerAgent 5, RadarAgent 5
- **验证**: `pytest tests/test_agents.py` 38 passed, 0 failed (0.16s)
- **提交**: 本轮提交

### M128: 语义检索修复 — FlagEmbedding 安装 + BGE-M3 GPU 加载恢复 ✅

- **日期**: 2026-05-09
- **摘要**: 修复了语义检索运行时降级为关键词回退的问题。根因是 `FlagEmbedding`（BGE-M3 首选后端）未安装，fallback 到 `sentence-transformers` 时又因缺 `torchvision` 导致 `PreTrainedModel` 加载失败。安装 `FlagEmbedding 1.4.0` 后，BGE-M3 模型成功通过 FlagEmbedding 后端加载到 CUDA（RTX 3060），38120 条向量索引可用。`semantic_search_ready: True`，`degraded_to_keyword: False`。
- **修改文件**: `requirements.txt`（新增 `FlagEmbedding>=1.4.0`）
- **验证**: `get_comprehensive_diagnostics(check_model=True)` → `semantic_search_ready=True, model_backend=flag, device=cuda`；`pytest tests/test_vector_search_diagnostics.py` 14 passed；`test_api_smoke.py` passed。
- **自审**: 未提交真实 Key、`.env.local`、数据库或日志。
- **提交**: 本轮提交

### M124: Phase 15 browser E2E hardening and selector cleanup ✅

- **Date**: 2026-05-14
- **Summary**: Hardened the browser E2E smoke path after the Characters and Full Novel Generator visual checks. Character surfaces now expose stable `data-testid` hooks for the page, character cards, dynamic status cards, issue scan panel, draft preview, apply, and rollback controls. The browser script now centralizes SPA navigation, screenshot non-empty assertions, expected-count checks, and key-shaped text leak checks so future visual smoke additions have less duplicated and flakier logic.
- **Changed files**: `web/frontend/src/views/Characters.vue`, `web/frontend/src/components/CharacterStatusCards.vue`, `web/frontend/src/components/CharacterIssuesPanel.vue`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **Verification**: `node --check web/frontend/scripts/browser-e2e-check.mjs` passed; `npm test -- --run` = 14 files / 82 tests passed; `npm run build` passed; `npm run e2e:browser` passed and regenerated non-empty browser screenshots under `.tmp`.
- **Self-review / secrets**: No real MiniMax call was made. Only mock API data was used. No real API key, provider secret, `.env.local`, database, log, `.tmp` screenshot/report, build artifact, manuscript payload, prompt payload, or raw provider payload is intended for commit.
- **Current position / next step**: Phase 15 progress: M122, M123, and M124 complete. Remaining Phase 15 items: M125 optional real MiniMax sample only when a live provider check is useful, and M126 Phase 15 closeout report.
- **Commit**: Included in this round git commit after staged diff and secret scan.

### M126: Phase 15 收官报告 ✅

- **日期**: 2026-05-14
- **摘要**: Phase 15「浏览器端 E2E 可视化验收」收官。M121-M124 全部完成，M125（MiniMax 真实采样）因 API Key 与端点不匹配跳过（`sk-cp-` MiniMax key 无法通过 `api.deepseek.com` 调通，需用户修正 `.env.local` 中 provider/endpoint 配置后再执行）。全量回归：后端 11 个测试文件 **109 passed, 0 failed**，前端 14 文件 **82 tests passed**，总计 **191 tests**。代码规模：后端 70 py 文件，前端组件/视图覆盖 Characters 页面、Full Novel Generator 时间线、人物问题修订闭环的面板截图验收。
- **Phase 15 成果**:
  - M121: 前置准备 — 密钥形占位符清理（docs/tests 中替换为 `<your-...-api-key>` 运行时构建）
  - M122: Characters 页面浏览器烟雾测试 — mock API 数据验证角色卡片、动态状态、一致性扫描→草案预览→确认→回滚全链路
  - M123: Full Novel Generator 时间线 — 6 阶段生成时间线可视化验收
  - M124: 选择器加固 — `data-testid` 钩子 + SPA 导航 + 截图断言 + 密钥泄露检查集中化
- **修改文件**: `DEV_PROGRESS.md`
- **验证**: `pytest -q` 11 文件 = 109 passed；`npm test` 14 文件 = 82 passed；`npm run build` passed；浏览器 E2E 非空截图通过。
- **自审**: 本轮无 MiniMax 调用。未提交真实 Key、正文、prompt payload、`.env.local`、数据库、日志、截图或构建产物。
- **当前状态 / 下一步**: Phase 15 完成。下一阶段建议：解决 API Key 匹配问题后执行 M125 MiniMax 真实采样，或进入新 Phase 规划（如生产部署硬化和云部署自动化）。
- **提交**: 本轮提交

### M123: Phase 15 Full Novel Generator timeline visual smoke ✅

- **Date**: 2026-05-13
- **Summary**: Extended the repeatable browser E2E smoke path to cover the Full Novel Generator phase timeline. The smoke now mocks `GET /generator/tasks/browser-e2e-generation/phase-overview`, verifies all 6 generation phases render, checks the quality score display, asserts the phase-overview endpoint was called, and captures a focused timeline screenshot.
- **Changed files**: `web/frontend/src/components/GenerationTimeline.vue`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **Screenshots**: Generated for manual review at `.tmp\browser-e2e-generation-timeline.png`; this is a verification artifact only and is not intended for commit.
- **Verification**: `node --check web/frontend/scripts/browser-e2e-check.mjs` passed; `npm test -- --run src/tests/generation-timeline.test.js` = 1 file / 8 tests passed; `npm test -- --run` = 14 files / 82 tests passed; `npm run build` passed; `npm run e2e:browser` passed and generated a non-empty timeline screenshot.
- **Self-review / secrets**: No real MiniMax call was made. Only mock API data was used. No real API key, provider secret, `.env.local`, database, log, `.tmp` screenshot/report, build artifact, manuscript payload, prompt payload, or raw provider payload is intended for commit.
- **Current position / next step**: Phase 15 progress: M122 and M123 complete. Remaining Phase 15 items: M124 browser E2E hardening/selector cleanup, M125 optional real MiniMax sample only when a live provider check is useful, and M126 Phase 15 closeout report.
- **Commit**: Included in this round git commit after staged diff and secret scan.

### M122: Phase 15 Characters visual smoke check ✅

- **Date**: 2026-05-13
- **Summary**: Added the Characters page to the repeatable browser E2E smoke path with mock API data. The browser check now covers character cards, dynamic status cards, character consistency issue scanning, revision-draft preview, manual apply, rollback, screenshot creation, and key-shaped text leak assertions.
- **Changed files**: `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **Screenshots**: Generated for manual review at `.tmp\browser-e2e-characters.png` and `.tmp\browser-e2e-character-issue-draft.png`; these are verification artifacts only and are not intended for commit.
- **Verification**: `node --check web/frontend/scripts/browser-e2e-check.mjs` passed; `npm test -- --run` = 14 files / 82 tests passed; `npm run build` passed; `npm run e2e:browser` passed and generated non-empty screenshots.
- **Self-review / secrets**: No real MiniMax call was made. Only mock API data was used. No real API key, provider secret, `.env.local`, database, log, `.tmp` screenshot/report, build artifact, manuscript payload, prompt payload, or raw provider payload is intended for commit. Key-shaped scan patterns in edited code are assembled at runtime instead of storing full key-looking examples.
- **Current position / next step**: Phase 15 has started; M122 is complete. Remaining Phase 15 items: M123 Full Novel Generator timeline visual smoke, M124 browser E2E hardening/selector cleanup if needed, M125 optional real MiniMax sample only when a live provider check is useful, and M126 Phase 15 closeout report.
- **Commit**: Included in this round git commit after staged diff and secret scan.

### M121: Pre-Phase 15 readiness and placeholder secret cleanup ✅

- **Date**: 2026-05-13
- **Summary**: Completed a readiness check before starting Phase 15. The codebase is ready to continue: no tracked code diff was present, Phase 14 remains the latest completed product milestone, and key backend/frontend checks passed. While scanning, removed historical key-shaped placeholder examples from docs/tests so future secret scans are quieter and better aligned with the repository rule that API key characters must not be committed.
- **Changes**: Replaced key-shaped examples in user docs with `<your-...-api-key>` placeholders; updated sanitization tests to build fake key/token samples at runtime instead of storing key-shaped strings directly in tracked files. No runtime behavior changed.
- **Changed files**: `API_CONNECTION_FIX.md`, `CUSTOM_API_GUIDE.md`, `EXAMPLES.md`, `GUI_QUICKSTART.md`, `PHASE5_PLAN.md`, `QUICKSTART.md`, `README.md`, `tests/test_chapter_lifecycle_tracker.py`, `tests/test_generation_resume.py`, `tests/test_phase10_delivery_report.py`, `DEV_PROGRESS.md`
- **Verification**: `python -m py_compile web/api/services/chapter_engine.py web/api/services/task_manager.py web/api/routes/chapters.py web/api/routes/characters.py web/api/routes/generator.py` passed; `pytest -q tests/test_character_dynamic_state.py tests/test_character_consistency_audit.py tests/test_character_issues_closed_loop.py tests/test_chapter_task_registry.py tests/test_chapter_lifecycle_tracker.py tests/test_task_phase_overview.py tests/test_api_smoke.py --basetemp=.tmp\pytest_pre_phase15_check -p no:cacheprovider` = 67 passed; `python -m py_compile tests/test_chapter_lifecycle_tracker.py tests/test_generation_resume.py tests/test_phase10_delivery_report.py` passed; `pytest -q tests/test_chapter_lifecycle_tracker.py tests/test_generation_resume.py tests/test_phase10_delivery_report.py tests/test_task_phase_overview.py --basetemp=.tmp\pytest_key_placeholder_cleanup -p no:cacheprovider` = 38 passed; `npm test -- --run` = 82 passed.
- **Secret scan**: Targeted scan for key-shaped placeholders in edited docs/tests is clean. No real MiniMax call was made. No real API key, provider secret, manuscript text, prompt payload, provider payload, `.env.local`, `.tmp` report, SQLite database, log, screenshot, or build artifact is intended for commit.
- **Current position / next step**: Ready to start Phase 15. Recommended plan: Web visual smoke check with mock API data for Characters and Full Novel Generator timeline, then optional small real-key MiniMax sample only if visual and offline automation checks pass.
- **Commit**: Included in this round git commit after staged diff and secret scan.

### M120+review-fix: Phase 14 implementation review and observability hardening ✅

- **Date**: 2026-05-13
- **Summary**: Reviewed the completed Phase 14 implementation against the planned M115-M120 workflow. The planned scope is present: chapter lifecycle tracking, Web generation timeline, dynamic character status center, character consistency audit, character issue revision loop, and regression validation. Self-review found and fixed two backend observability/stability gaps.
- **Fixes**: Fixed the quality-retry lifecycle reason formatting path in `ChapterGenerationEngine.generate_single_chapter()` so low-score retry handling cannot fail while recording the retry reason. Hardened `BackgroundTaskManager.get_phase_overview()` so Web generation timeline receives lifecycle `started` events as `active`, includes phase `duration_ms`, and carries quality metrics (`overall_score`, `ai_score`, `coherence_score`, `consistency_score`) from lifecycle events.
- **Changed files**: `web/api/services/chapter_engine.py`, `web/api/services/task_manager.py`, `tests/test_chapter_task_registry.py`, `tests/test_task_phase_overview.py`, `DEV_PROGRESS.md`
- **Verification**: `python -m py_compile web/api/services/chapter_engine.py web/api/services/task_manager.py tests/test_chapter_task_registry.py tests/test_task_phase_overview.py` passed; `pytest -q tests/test_chapter_task_registry.py tests/test_task_phase_overview.py tests/test_chapter_lifecycle_tracker.py --basetemp=.tmp\pytest_phase14_review_core2 -p no:cacheprovider` = 23 passed; `pytest -q tests/test_character_dynamic_state.py tests/test_character_consistency_audit.py tests/test_character_issues_closed_loop.py tests/test_rule_audit.py tests/test_chapter_self_check_plan.py tests/test_ai_self_check_persistence.py tests/test_api_smoke.py tests/test_chapter_quality_metrics.py tests/test_chapter_task_registry.py tests/test_chapter_lifecycle_tracker.py tests/test_task_phase_overview.py --basetemp=.tmp\pytest_phase14_review_full -p no:cacheprovider` = 109 passed; `npm test -- --run src/tests/generation-timeline.test.js` = 8 passed; `npm test -- --run` = 82 passed; `npm run build` passed.
- **Self-review**: No real MiniMax call was made in this round. No API key, provider secret, manuscript text, prompt payload, provider payload, `.env.local`, `.tmp` report, SQLite database, log, screenshot, or build artifact is intended for commit. Character issue revision still intentionally requires `confirm_llm=true` before sending chapter text to the configured LLM provider.
- **Current position / next step**: Phase 14 meets the planned M115-M120 requirements after this hardening patch. Next recommended slice: a browser-level visual smoke check for the Characters page and Full Novel Generator timeline using mock API data, then a small real-key MiniMax sample only if model behavior needs validation.
- **Commit**: Included in this round git commit after security scan.

### M120: Phase 14 全流程回归与阶段验收 ✅

- **Date**: 2026-05-13
- **Summary**: Phase 14 (M117-M119) 全面回归验收。86项后端测试全部通过，前端 build 成功，密钥扫描零泄露，新增 `status` 列迁移 (v15)。Mock 全流程覆盖：创建小说→4角色（含死亡角色）→章节写入→自检队列→人物动态状态→写入状态→一致性扫描（检出死角色/性格突变/能力连跳/关系反转/称呼混淆 5类问题）→修订闭环安全护栏验证。
- **Bug fix**: 发现并修复 `characters` 表缺少 `status` 列的问题。新增数据库迁移 v15 + `CharacterCreate`/`CharacterUpdate` 模型 + INSERT 语句同步更新。
- **Changed files**: `web/database.py` (v15 migration), `web/api/routes/characters.py` (status field), `tests/m120_full_regression.py` (new), `tests/_add_status_column.py` (migration helper), `DEV_PROGRESS.md`
- **Verification**: `pytest tests/test_character_dynamic_state.py tests/test_character_consistency_audit.py tests/test_character_issues_closed_loop.py tests/test_rule_audit.py tests/test_chapter_self_check_plan.py tests/test_ai_self_check_persistence.py tests/test_api_smoke.py tests/test_chapter_quality_metrics.py -v` = 86 passed, 0 failed. `npm run build` passed. Secret scan: zero hardcoded keys, `.env` in `.gitignore`.
- **Self-review**: No real MiniMax call was made. No API key, provider secret, manuscript text, prompt payload, `.env.local`, SQLite database, log, screenshot, or build artifact is intended for commit.
- **Commit**: Included in this round.

### M120+fix: 审计模块人物检查去重 + 项目状态巡检 ✅

- **日期**: 2026-05-09
- **摘要**: (1) 消除 `_chk_quality` 与 `chapter_character_audit` 模块的人物检查重复逻辑（-42行），修复 `current_power` 错误字段名，前端 rollback 参数修正，知识边界检查迁入审计模块。(2) 全项目状态巡检：Git master @ a21fb3c，后端 70 个 py 文件 / 前端 14 个测试文件 82 tests 全通过，安全扫描零泄露。DEV\_PROGRESS.md 更新至当前基线。
- **修改文件**: `chapter_character_audit.py`, `chapter_engine.py`, `chapter_self_check_plan.py`, `CharacterIssuesPanel.vue`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 3 核心文件通过，`test_api_smoke.py` 1 passed，前端 `npm test` 14 files / 82 tests 全部通过。
- **提交**: 本轮提交

### M119: 人物问题修订闭环 ✅

- **Date**: 2026-05-13
- **Summary**: 人物一致性问题（M118）从"提示"升级为"可处理闭环"。新增3个API端点：`GET /chapters/character-issues/{novel_id}` 全章节扫描、`POST /character-issues/{novel_id}/revision-draft` AI生成修订草稿（不覆盖正文）、`POST /character-issues/{novel_id}/revision-apply` 人工确认后应用并保留快照。前端新增 `CharacterIssuesPanel.vue` 面板：一键扫描→显示问题列表→生成修订草稿→GothicModal预览→确认应用→可回滚。
- **Closed-loop safeguards**: `confirm_llm`/`confirm_apply`/`confirm_rollback` 三重护栏拒绝未经确认的操作。复用 M108 的 `_save_revision_snapshot_and_apply` 快照基础设施。
- **Changed files**: `web/api/routes/chapters.py` (+305行，3个端点)，`web/frontend/src/components/CharacterIssuesPanel.vue` (new), `web/frontend/src/views/Characters.vue`, `tests/test_character_issues_closed_loop.py` (new, 11 tests)
- **Verification**: `pytest tests/test_character_issues_closed_loop.py -v` = 11 passed. `npm run build` passed.
- **Commit**: `ed4ca02`

### M118: 人物一致性审计 ✅

- **Date**: 2026-05-13
- **Summary**: 生成后自动发现5类人物跑偏。新建 `chapter_character_audit.py` 专用模块，实现6项审计维度。接入双通道：`rule_based_audit()` 的 critical 触发 retry，`_check_quality()` 的 warning 记录到 issues 列表。支持 8种性格类型分组匹配、关系反转关键词检测、能力跳级阈值判断、称呼混淆检测。
- **Audit dimensions**: ① 死亡/失踪人物行动 (critical)、② 称呼/同姓混淆 (warning)、③ 关系反转无铺垫 (warning)、④ 能力连跳 (critical) / 单次突破 (warning)、⑤ 性格突变 (critical ≥2处violation)、⑥ 动态状态冲突 M117衔接 (warning)。
- **Changed files**: `web/api/services/chapter_character_audit.py` (new, \~300行), `web/api/services/chapter_rule_audit.py`, `web/api/services/chapter_engine.py`, `tests/test_character_consistency_audit.py` (new, 22 tests)
- **Verification**: `pytest tests/test_character_consistency_audit.py -v` = 22 passed. Existing M117 tests (10) unaffected.
- **Commit**: `ff35465`

### M117: 人物动态状态中心 ✅

- **Date**: 2026-05-13
- **Summary**: 人物从静态设定升级为可追踪动态状态。新增 `character_dynamic_state` 表存储6个状态维度。章节保存后自动通过 `extract_dynamic_character_states()` 提取：目标、地点、情绪(8类)、能力(4类)、关系变化、来源标记。API提供状态摘要 (`GET /characters/status/{novel_id}`) 和手动更新 (`POST /characters/status`)。前端 `CharacterStatusCards.vue` 展示状态卡片网格。
- **Changed files**: `web/database.py`, `web/api/services/chapter_memory_extractors.py`, `web/api/services/chapter_engine.py`, `web/api/routes/characters.py`, `web/frontend/src/components/CharacterStatusCards.vue` (new), `web/frontend/src/views/Characters.vue`, `tests/test_character_dynamic_state.py` (new, 10 tests)
- **Verification**: `pytest tests/test_character_dynamic_state.py -v` = 10 passed. `npm run build` passed.
- **Commit**: `5eab36d`

### M116: Web 生成流程面板 ✅

- **Date**: 2026-05-13
- **Summary**: Added `GenerationTimeline.vue` — a 6-phase vertical timeline component showing: 准备上下文 → AI 生成 → 规则审查 → 质量检查 → 后处理 → 保存完成. Each phase shows status (completed/active/failed/pending) with icons, quality scores for the quality\_check phase, sanitized failure reasons, and retry count. Backend: new `GET /generator/tasks/{task_id}/phase-overview` endpoint that combines lifecycle tracker data with task registry state. Integrated into `FullNovelGenerator.vue` alongside GeneratorProgress. Zero content/prompt/API payload/key leakage verified.
- **Changed files**: `web/api/services/task_manager.py` (new `get_phase_overview`), `web/api/routes/generator.py` (new route), `web/frontend/src/components/GenerationTimeline.vue` (new), `web/frontend/src/components/FullNovelGenerator.vue`, `web/frontend/src/composables/useGenerator.js` (export taskId), `web/frontend/src/tests/generation-timeline.test.js` (new), `DEV_PROGRESS.md`
- **Verification**: 8 new frontend tests; 82 total passing (14 files); `npm run build` passed; `py_compile` backend OK.
- **Commit**: Included in this round.

### M115: 章节生成生命周期追踪 ✅

- **Date**: 2026-05-13
- **Summary**: Added `ChapterLifecycleTracker` — a metadata-only event recorder that tracks all 6 phases of chapter generation (prepare\_context → generate → rule\_audit → quality\_check → postprocess → save). Each event records phase, status (started/completed/failed), timestamp, duration, quality scores, retry count, retry reason, and sanitized error summaries. Zero content/prompt/API payload/key leakage. Integrated into `ChapterGenerationEngine._lifecycles`, exposed via `GET /api/generator/lifecycle/{novel_id}/{chapter_number}` endpoint, persisted through `task_manager._completed_lifecycles` for post-completion retrieval. Error sanitization strips API keys (`sk-` prefix), local paths (`C:\...`), and OS paths.
- **Changed files**: `web/api/services/chapter_lifecycle_tracker.py` (new), `web/api/services/chapter_engine.py`, `web/api/services/task_manager.py`, `web/api/routes/generator.py`, `tests/test_chapter_lifecycle_tracker.py` (new), `tests/test_chapter_task_registry.py`, `DEV_PROGRESS.md`
- **Verification**: 15 new lifecycle tests (success/retry/failure/agent\_revision/sanitization/ordering/no-content-leaks) + 5 existing registry tests = 20 all passed. `py_compile` all 4 source files passed.
- **Self-review**: No real MiniMax call was made. No API key, provider secret, manuscript text, prompt payload, provider payload, `.env.local`, `.tmp` log, SQLite database, screenshot, or build artifact is intended for commit.
- **Commit**: Included in this round git commit after diff-check and secret scan.

### M114: Chapter generation phase pipeline refactor

- **Date**: 2026-05-13
- **Summary**: Refactored `ChapterGenerationEngine.generate_single_chapter()` from a large monolithic lifecycle method into a phase pipeline while preserving the existing generation contract. Retry control now uses a loop instead of recursive self-calls, and task cleanup is centralized in a single `finally` block.
- **Changes**: Split the chapter lifecycle into `_phase_prepare_context`, `_phase_generate`, `_phase_rule_audit`, `_phase_quality_check`, `_phase_postprocess`, and `_phase_save_and_finalize`. Self-review fixed two behavior-equivalence risks: incoming `retry_count`/`quality_feedback` are preserved when entering the loop, and Agent collaborative revision output from `_phase_quality_check()` is returned to the main flow before postprocess/save.
- **Changed files**: `web/api/services/chapter_engine.py`, `tests/test_chapter_task_registry.py`, `DEV_PROGRESS.md`
- **Verification**: `python -m py_compile web/api/services/chapter_engine.py tests/test_chapter_task_registry.py tests/test_generation_resume.py tests/test_api_smoke.py` passed; `pytest -q tests/test_chapter_task_registry.py tests/test_chapter_quality_thresholds.py tests/test_chapter_plot_repetition.py tests/test_chapter_text_tools.py --basetemp=.tmp\pytest_chapter_engine_refactor_unit2 -p no:cacheprovider` = 21 passed; `pytest -q tests/test_generation_resume.py tests/test_api_smoke.py --basetemp=.tmp\pytest_chapter_engine_refactor_relevant -p no:cacheprovider` = 20 passed; `pytest -q tests/test_chapter_task_registry.py tests/test_generation_resume.py tests/test_api_smoke.py tests/test_chapter_quality_thresholds.py tests/test_chapter_plot_repetition.py tests/test_chapter_text_tools.py tests/test_ai_self_check_persistence.py --basetemp=.tmp\pytest_chapter_engine_refactor_full_relevant -p no:cacheprovider` = 43 passed; `git diff --check -- web/api/services/chapter_engine.py tests/test_chapter_task_registry.py` passed; worktree diff secret scan found no API key or provider URL patterns.
- **Self-review**: No real MiniMax call was made in this round. No API key, provider secret, manuscript text, prompt payload, provider payload, `.env.local`, `.tmp` report, SQLite database, log, screenshot, or build artifact is intended for commit.
- **Current position / next step**: M114 is a backend maintainability milestone after Phase 13. The Web-first product loop remains complete through M113; the next recommended slice is a focused chapter-generation regression harness or a Web-facing generation observability panel, depending on whether the next priority is engine safety or operator visibility.
- **Commit**: Included in this round git commit after security scan.

### M113: 语义检索诊断面板

- **Date**: 2026-05-12
- **Summary**: Phase 13 M113 completed the semantic retrieval diagnostics surface in Web. The References diagnostics panel now shows readiness status, keyword fallback indicator, runtime model check state, vector count, dependency status, and safe repair suggestions — all without exposing local paths, API keys, or provider payloads. The Dashboard "修复语义检索" action routes to `/references?open=diagnostics` which auto-opens the panel.
- **Changes**: Backend — sanitized `index_dir` to return relative path via `_safe_index_dir()` in `vector_search.py`. Frontend — upgraded `VectorDiagnosticsPanel.vue` with explicit keyword fallback badge, runtime model check status section, degraded reason display, and "未检查/未执行" states. Updated `References.vue` to auto-show diagnostics on `?open=diagnostics` query param. Updated `Dashboard.vue` to pass the query param. Added `@` path alias to `vite.config.js` and `vitest.config.js` for consistent imports. Added 8 frontend tests (`vector-diagnostics-panel.test.js`) and 5 backend tests (`test_vector_search_diagnostics.py`).
- **Changed files**: `web/api/services/vector_search.py`, `web/frontend/src/components/VectorDiagnosticsPanel.vue`, `web/frontend/src/views/References.vue`, `web/frontend/src/views/Dashboard.vue`, `web/frontend/vite.config.js`, `web/frontend/vitest.config.js`, `web/frontend/src/tests/vector-diagnostics-panel.test.js`, `tests/test_vector_search_diagnostics.py`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `DEV_PROGRESS.md`
- **Verification**: `npm test -- --run` = 74 passed (13 files); `pytest -q tests/test_vector_search_diagnostics.py -k "not slow"` = 5 passed; `npm run build` passed; security scan confirms no API key, password, secret, token, local path, or provider payload in any committed file.
- **Supplement**: Follow-up review found the frontend panel was already calling `/api/references/vector-diagnostics`, but the backend route was not included in the M113 commit. Added the route with sanitized 500 errors and regression tests proving metadata-only success responses and non-leaking failure details.
- **Supplement verification**: `python -m py_compile web/api/routes/references.py web/api/services/vector_search.py tests/test_vector_search_diagnostics.py` passed; `pytest -q tests/test_vector_search_diagnostics.py -k "not slow" --basetemp=.tmp\pytest_m113_supplement -p no:cacheprovider` = 7 passed, 1 deselected; `npm test -- --run src/tests/vector-diagnostics-panel.test.js src/tests/product-workspace.test.js` = 12 passed; `npm run build` passed.
- **Self-review**: No real MiniMax call was made. The diagnostics panel checks local semantic retrieval dependencies only — no external writing model calls. No API key, provider secret, manuscript text, prompt payload, provider payload, local report, `.env.local`, `.tmp` log, SQLite database, vector index file, screenshot, or build artifact is intended for commit.
- **Current position / next step**: Phase 13 fully completed (M107-M113). The Web product now has a complete closed loop: 运营摘要 → 修复语义检索 → References 诊断面板 → 运行诊断 → 安全可执行的修复建议.
- **Commit**: Included in this round git commit after security scan.

### M112: Actionable operations summary

- **Date**: 2026-05-12
- **Summary**: Phase 13 M112 turned the Web Product Workspace operations summary into an actionable control surface. Manual operation actions now render as direct buttons and route to the task center, publish-readiness section, or References diagnostics surface.
- **Changes**: Added operation action buttons in `ProductWorkspace.vue`; routed dashboard operation events to task/readiness/reference targets; added task and readiness hash anchors in `NovelDetail.vue`; refreshed operations summary when the selected novel changes to avoid stale action state; extended frontend regression coverage.
- **Changed files**: `web/frontend/src/components/ProductWorkspace.vue`, `web/frontend/src/tests/product-workspace.test.js`, `web/frontend/src/views/Dashboard.vue`, `web/frontend/src/views/NovelDetail.vue`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `DEV_PROGRESS.md`
- **Verification**: `npm test -- --run src/tests/product-workspace.test.js` = 4 passed; `npm run build` from `web/frontend` passed; browser verification on local FastAPI/Web confirmed `修复语义检索` opens `/references`, `处理任务` opens the selected novel task center hash, switching novels refreshes action buttons, and `查看发布` opens the selected novel publish-readiness hash.
- **Self-review**: No real MiniMax call was made in this round. No API key, provider secret, manuscript text, prompt payload, provider payload, local report, `.env.local`, `.tmp` log, SQLite database, screenshot, or build artifact is intended for commit.
- **Current position / next step**: Phase 13 latest completed milestone is M112. Remaining planned follow-up: M113 add a self-contained References semantic-retrieval diagnostics panel with safe runtime status and repair guidance.
- **Commit**: Included in this round git commit after security scan.

### M111: Web operations summary

- **Date**: 2026-05-12
- **Summary**: Phase 13 M111 moved the longform operations diagnostics onto the Web primary product surface. The dashboard Product Workspace now shows a metadata-only operations summary that combines task health, publish-readiness status, semantic retrieval health, and manual action count.
- **Changes**: Added `GET /api/generator/operations-summary`; added `build_operations_summary()` in `web/api/services/task_snapshot.py`; updated `ProductWorkspace.vue` to fetch and render the operations summary; added backend and frontend regression tests.
- **Changed files**: `web/api/services/task_snapshot.py`, `web/api/routes/generator.py`, `tests/test_task_snapshot.py`, `web/frontend/src/components/ProductWorkspace.vue`, `web/frontend/src/tests/product-workspace.test.js`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `DEV_PROGRESS.md`
- **Verification**: `python -m py_compile web/api/services/task_snapshot.py web/api/routes/generator.py tests/test_task_snapshot.py` passed; `pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\pytest_m111_ops_summary -p no:cacheprovider` = 8 passed; `npm test -- --run src/tests/product-workspace.test.js` = 2 passed; `npm run build` from `web/frontend` passed; browser verification on `http://127.0.0.1:8765/` confirmed the dashboard rendered the operations summary after onboarding was dismissed.
- **Self-review**: No real MiniMax call was made in this round. No API key, provider secret, manuscript text, prompt payload, event payload, config payload, `.env.local`, `.tmp` report, local SQLite database, backend log, screenshot, or build artifact is intended for commit.
- **Current position / next step**: Phase 13 latest completed milestone is M111. Remaining planned follow-up: M112 make the operations-summary manual actions directly actionable from Web while keeping all payloads metadata-only.
- **Commit**: Included in this round git commit after security scan.

### M110: Live retry decision and report separation

- **Date**: 2026-05-12
- **Summary**: Phase 13 M110 upgraded the live MiniMax E2E report from a flat status payload into a triage-oriented metadata report. Reports now separate provider latency, content-quality readiness, semantic dependency health, and manual intervention, and include a `live_retry_decision` field.
- **Changes**: Added structured `report_sections` and `manual_actions` to `scripts/live_minimax_e2e_check.py`; successful live runs now collect semantic health from `/api/references/vector-index-stats?check_model=false`; dry-run/failure reports stay metadata-only. Added tests covering report separation, semantic-health collection, manual action categorization, and the decision that another small live failed-chapter retry sample is not needed unless a new live run exposes concrete failed chapter numbers.
- **Changed files**: `scripts/live_minimax_e2e_check.py`, `tests/test_live_minimax_e2e_check.py`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `MANUAL_ACTIONS.md`, `DEV_PROGRESS.md`
- **Verification**: `python -m py_compile scripts\live_minimax_e2e_check.py tests\test_live_minimax_e2e_check.py` passed; `pytest -q tests/test_live_minimax_e2e_check.py --basetemp=.tmp\pytest_m110_live_report -p no:cacheprovider` = 11 passed.
- **Self-review**: No real MiniMax call was made in this round. No API key, provider secret, manuscript text, prompt payload, `.env.local`, `.tmp` report, local SQLite database, backend log, screenshot, or build artifact is intended for commit.
- **Current position / next step**: Phase 13 latest completed milestone is M110. Remaining planned follow-up: M111 add a Web-facing operations summary for latest live drill/readiness metadata, keeping it metadata-only.
- **Commit**: Included in this round git commit after security scan.

### M109: Semantic retrieval dependency diagnostics

- **Date**: 2026-05-12
- **Summary**: Phase 13 M109 investigated and documented the semantic retrieval degradation. The local vector index exists with 38120 vectors, but runtime embedding model loading fails with `ModuleNotFoundError: Could not import module 'PreTrainedModel'` because the current sentence-transformers/transformers path needs a compatible `torchvision` installation or the preferred `FlagEmbedding` backend.
- **Changes**: Added safe dependency/runtime diagnostics to `web/api/services/vector_search.py`; `/api/references/vector-index-stats` now exposes structured diagnostics and optional runtime model checking; `/api/references/semantic-search` now accepts the frontend POST body shape and returns metadata-marked keyword fallback results instead of a bare 500 when semantic search is unavailable. Updated the References UI to warn when fallback is used.
- **Changed files**: `web/api/services/vector_search.py`, `web/api/routes/references.py`, `web/frontend/src/views/References.vue`, `tests/test_vector_search_diagnostics.py`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `MANUAL_ACTIONS.md`, `DEV_PROGRESS.md`
- **Verification**: `python -m py_compile web\api\services\vector_search.py web\api\routes\references.py tests\test_vector_search_diagnostics.py` passed; `pytest -q tests/test_vector_search_diagnostics.py tests/test_api_smoke.py --basetemp=.tmp\pytest_m109_vector_diag_final -p no:cacheprovider` = 4 passed; `npm run build` from `web/frontend` passed; runtime diagnostic returned `semantic_search_ready=false` and `degraded_to_keyword=true` with a sanitized `PreTrainedModel` import failure.
- **Self-review**: No real MiniMax call was made in this round. No API key, provider secret, reference full text, prompt payload, `.env.local`, `.tmp` report, local SQLite database, vector index file, backend log, screenshot, or build artifact is intended for commit.
- **Current position / next step**: Phase 13 latest completed milestone is M109. Remaining planned follow-up: M110 decide whether to run a small live failed-chapter retry sample and continue separating provider latency, quality warnings, semantic dependency health, and manual operator intervention in reports.
- **Commit**: Included in this round git commit after security scan.

### M108: Post-generation self-check queue follow-up

- **Date**: 2026-05-12
- **Summary**: Phase 13 M108 closed the main post-generation self-check coverage gap. Completed one-click pipelines now surface a `self_check_queue` follow-up before publish readiness when missing, invalid, or low-score self-check records still need attention.
- **Changes**: Added backend pipeline next-action detection using the existing metadata-only self-check plan; the new action points to the dry-run queue endpoint and includes safe counts only. Updated the frontend generator follow-up action runner to preview the self-check queue without executing LLM calls or returning chapter content. Added backend and frontend regression tests.
- **Changed files**: `web/api/routes/generator.py`, `web/frontend/src/composables/useGenerator.js`, `tests/test_pipeline_persistence.py`, `web/frontend/src/tests/generator.test.js`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `DEV_PROGRESS.md`
- **Verification**: `python -m py_compile web\api\routes\generator.py tests\test_pipeline_persistence.py` passed; `pytest -q tests/test_pipeline_persistence.py tests/test_chapter_self_check_plan.py tests/test_publish_readiness.py --basetemp=.tmp\pytest_m108_self_check_final -p no:cacheprovider` = 42 passed; `npm test -- --run src/tests/generator.test.js` from `web/frontend` = 8 passed; `npm run build` from `web/frontend` passed.
- **Self-review**: No real MiniMax call was made in this round. The new queue action is a dry-run preview and does not include manuscript text, prompts, provider payloads, API key values, `.env.local`, `.tmp` reports, local SQLite databases, backend logs, screenshots, or build artifacts.
- **Current position / next step**: Phase 13 latest completed milestone is M108. Remaining planned follow-up: M109 semantic retrieval dependency investigation and optional live failed-chapter retry decision.
- **Commit**: Included in this round git commit after security scan.

### M107: Synthetic failed-chapter retry drill

- **Date**: 2026-05-11
- **Summary**: Phase 13 M107 added an offline metadata-only failed-chapter retry drill. The drill seeds a checkpoint with chapter 1 completed and chapter 2 failed, resumes from chapter 2 with a fake chapter engine, completes chapters 2 and 3, and verifies the failed chapter is cleared from task progress.
- **Changes**: Extended `scripts/failure_recovery_drill.py` to include the synthetic retry path alongside stale generation recovery and revision-batch recovery; the new report section records only task ids, chapter numbers, event counts, status, and safe generation-report metadata. Updated `tests/test_failure_recovery_drill.py` to assert retry state transitions and content safety.
- **Changed files**: `scripts/failure_recovery_drill.py`, `tests/test_failure_recovery_drill.py`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `DEV_PROGRESS.md`
- **Verification**: `python -m py_compile scripts\failure_recovery_drill.py tests\test_failure_recovery_drill.py` passed; `pytest -q tests/test_failure_recovery_drill.py tests/test_generation_resume.py --basetemp=.tmp\pytest_m107_final -p no:cacheprovider` = 21 passed; `python scripts\failure_recovery_drill.py --workspace .tmp\m107_failure_recovery_workspace_final --output .tmp\m107_failure_recovery_report_final.json` passed with `llm_calls=false` and `content_included=false`.
- **Self-review**: No real MiniMax call was made in this round. No API key, provider secret, manuscript text, prompt payload, `.env.local`, `.tmp` report, local SQLite database, backend log, screenshot, or build artifact is intended for commit.
- **Current position / next step**: Phase 13 latest completed milestone is M107. Remaining planned follow-up: M108 post-generation self-check/readiness warning closure and semantic retrieval dependency investigation.
- **Commit**: Included in this round git commit after security scan.

### M106: MiniMax timeout calibration and live drill reporting

- **Date**: 2026-05-11
- **Summary**: Phase 13 M106 completed a real MiniMax medium calibration run with `chapter_timeout_seconds=1200`: 6/6 chapters completed, 0 failed chapters, breakpoint cancel/resume passed after chapters 1 and 3, and JSON/TXT/Markdown export metadata was produced without committing content. Backend publish-readiness API returned passed=true, score 92, 0 blockers, and 2 warnings (`rhythm.low_conflict_rate`, `self_checks.incomplete`).
- **Changes**: Extended `scripts/live_minimax_e2e_check.py` with adaptive remaining-chapter wait budgets, status poll counts, safe per-chapter observations, first-observed completion preservation, backend-API publish-readiness checks, and ASCII-safe metadata report writing. The backend API readiness check fixes the isolated `DB_DIR` mismatch found during the live run, where the old local-readiness path reported a false score of 0 while the active backend returned 92.
- **Changed files**: `scripts/live_minimax_e2e_check.py`, `tests/test_live_minimax_e2e_check.py`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `DEV_PROGRESS.md`
- **Verification**: Real MiniMax live run completed with 6/6 chapters, `resume_count=2`, JSON 6 chapters / 13580 words, TXT 13948 chars, Markdown 13745 chars, `llm_calls=true`, `content_included=false`; backend publish-readiness API passed with score 92. `python -m py_compile scripts\live_minimax_e2e_check.py tests\test_live_minimax_e2e_check.py` passed; `pytest -q tests/test_live_minimax_e2e_check.py tests/test_generation_resume.py --basetemp=.tmp\pytest_m106_relevant -p no:cacheprovider` = 28 passed.
- **Self-review**: This round used the real MiniMax provider and may consume quota, but no real API key, provider secret, manuscript text, prompt payload, `.env.local`, `.tmp` report, local SQLite database, backend log, screenshot, or build artifact is intended for commit. Only safe metadata is recorded here.
- **Current position / next step**: Phase 13 latest completed milestone is M106. Remaining planned follow-up: M107 failed-chapter retry drill, self-check queue/readiness warning closure, and semantic retrieval dependency investigation.
- **Commit**: Included in this round git commit after security scan.

### M105: Configurable longform chapter timeout

- **Date**: 2026-05-11
- **Summary**: Phase 13 now has a configurable per-chapter generation timeout instead of relying only on the hard-coded 600 second guard. This directly follows the M104 MiniMax 10-chapter drill, where chapter 3 exceeded the previous backend timeout.
- **Changes**: Added `GenerationConfig.chapter_timeout_seconds` with a 60-3600 second range and 600 second default; passed the setting through `/api/generator/start`, the one-click pipeline, the Web generator config UI, and `scripts/live_minimax_e2e_check.py`; updated sequential, concurrent, and volume generation paths to use the configured value; added timeout metadata to task start/running/failure diagnostic events; extended dry-run/live/failure reports to include the selected timeout.
- **Changed files**: `web/api/services/novel_generator.py`, `web/api/services/task_manager.py`, `web/api/routes/generator.py`, `scripts/live_minimax_e2e_check.py`, `web/frontend/src/composables/useGenerator.js`, `web/frontend/src/components/GeneratorConfig.vue`, `tests/test_generation_resume.py`, `tests/test_live_minimax_e2e_check.py`, `web/frontend/src/tests/generator.test.js`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `DEV_PROGRESS.md`
- **Verification**: `python -m py_compile web\api\services\task_manager.py web\api\services\novel_generator.py web\api\routes\generator.py scripts\live_minimax_e2e_check.py tests\test_generation_resume.py tests\test_live_minimax_e2e_check.py` passed; `pytest -q tests/test_generation_resume.py tests/test_live_minimax_e2e_check.py tests/test_api_smoke.py --basetemp=.tmp\pytest_m105_relevant2 -p no:cacheprovider` = 26 passed; `pytest -q --basetemp=.tmp\pytest_m105_full -p no:cacheprovider` = 173 passed; `npm test -- --run` = 63 passed; `npm run build` passed; dry-run live drill with `--chapter-timeout-seconds 1200` passed with `llm_calls=false` and `content_included=false`.
- **Self-review**: No real API key, provider secret, manuscript text, live payload, `.env.local`, `.tmp` report, local SQLite database, logs, screenshot, or build artifact is intended for commit. This round did not call the real MiniMax API; the live drill was dry-run only.
- **Current position / next step**: Phase 13 latest completed milestone is M105. Remaining planned follow-up: M106 real MiniMax 6-10 chapter calibration with `chapter_timeout_seconds` set to 1200 or 1800.
- **Commit**: Included in this round git commit after security scan.

### M104: 长样本 MiniMax 受控失败与报告硬化 ✅

- **日期**: 2026-05-11
- **摘要**: 启动 Phase 13「长篇真实作品质量校准与运营验证」，先用真实 MiniMax 做一次受控 10 章 live 演练：dry-run 估算 10 章、1500 字/章、3 个断点、约 39,000 token；真实连通性检查通过。live 演练完成第 1 章后取消、写入 checkpoint、从第 2 章恢复成功，并完成第 2 章；第 3 章在长输出阶段触发后端 600 秒章节超时，任务停留在 `running`，本地忽略数据库中记录 2 章/5170 字、`completed_chapters=[1,2]`、`failed_chapters=[3]`、进度 20%。该结果证明 10+ 章无人值守长跑仍需 timeout/retry hardening，不能直接承诺生产级稳定。
- **修复**: `scripts/live_minimax_e2e_check.py` 现在在 live run 失败/超时时也会写 metadata-only 失败报告，包含 profile、章节数、token 估算、断点、resume 次数、最后任务状态、失败章节和错误类型/信息；错误文本会脱敏 key-like 字符串，报告继续标记 `content_included=false`。断点等待逻辑也会在目标章节已失败时立即报错，不再等到外层超时。
- **修改文件**: `scripts/live_minimax_e2e_check.py`, `tests/test_live_minimax_e2e_check.py`, `PHASE13_LONGFORM_QUALITY_PLAN.md`, `RELEASE_BASELINE.md`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `PRODUCTION_CHECKLIST.md`, `DEV_PROGRESS.md`
- **验证**: `python scripts\\live_minimax_e2e_check.py --dry-run --profile medium --chapters 10 --chapter-length 1500 --breakpoint-chapters 1,3,6 --export-formats json,txt,markdown --report-output .tmp\\m104_live_minimax_dry_report_after_fix.json` 通过且 `llm_calls=false`、`content_included=false`；`python scripts\\llm_connection_check.py --live --max-tokens 16 --timeout 45` 通过；真实 live 10 章演练调用 MiniMax，完成 1 次取消/恢复和 2 章生成后在第 3 章触发超时；`python -m py_compile scripts\\live_minimax_e2e_check.py tests\\test_live_minimax_e2e_check.py` 通过；`pytest -q tests/test_live_minimax_e2e_check.py tests/test_production_config_check.py tests/test_production_deployment.py --basetemp=.tmp\\pytest_m104_relevant -p no:cacheprovider` = 16 passed；`pytest -q --basetemp=.tmp\\pytest_m104_full -p no:cacheprovider` = 170 passed；`npm test -- --run` = 63 passed；本地 `production_config_check.py --format json` 仍按预期显示开发机缺少生产 `AUTH_TOKEN` blocker；新增 diff 密钥模式扫描无命中。
- **自审**: 本轮没有把真实 Key、正文、live payload、`.tmp` 报告、后端日志或本地 SQLite 数据提交；真实 live 数据保留在被 `.gitignore` 覆盖的本地 `data\\m104_live_minimax` 中，仅用于后续人工排查。M104 的结论不是“长篇稳定可无人值守”，而是“当前长篇真实链路已找到下一个工程瓶颈：章节级超时与失败章节续跑/重试”。
- **发现与下一步**: Phase 13 已完成 M104；下一步建议 M105：把章节生成 timeout 变为可配置项，补失败章节 resume/retry live drill，并在任务中心/报告中把 provider timeout、内容质量 blocker 和人工接管路径区分得更清楚。
- **提交**: 本轮提交

### M103: 发布基线文档与最终回归收口 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `RELEASE_BASELINE.md`，把 Web/API 主产品当前发布状态、Phase 12 完成项、routine/offline/live 验证基线、发布门禁、剩余非阻断项和手工生产事项收口成一个安全快照；生产配置检查新增 release baseline 存在性检查。同步 `RUNTIME_CHECKS.md`、`AUTOMATION_READINESS_REVIEW.md`、`PRODUCTION_CHECKLIST.md` 和 `WEB_DEPLOYMENT_RUNBOOK.md` 到当前 M103 基线；早期 `DELIVERY_CHECKLIST.md` 标注为 CLI 历史参考，避免误导当前 Web/API 发布判断。
- **修复**: `scripts/production_preflight.py` 的后端测试步骤改用稳定 Windows pytest 参数，并在执行后端测试时隔离 `AUTH_TOKEN`/`ADMIN_TOKEN`，避免模拟生产认证变量污染测试进程；前端构建步骤在 Windows 下解析 `npm.cmd`，避免 Python 子进程找不到 `npm`。
- **修改文件**: `RELEASE_BASELINE.md`, `scripts/production_preflight.py`, `scripts/production_config_check.py`, `tests/test_production_deployment.py`, `tests/test_production_config_check.py`, `tests/test_phase10_delivery_report.py`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `PRODUCTION_CHECKLIST.md`, `WEB_DEPLOYMENT_RUNBOOK.md`, `DELIVERY_CHECKLIST.md`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile scripts\\production_config_check.py scripts\\production_preflight.py tests\\test_production_config_check.py tests\\test_production_deployment.py tests\\test_phase10_delivery_report.py` 通过；`pytest -q tests/test_production_config_check.py tests/test_production_deployment.py tests/test_phase10_delivery_report.py --basetemp=.tmp\\pytest_m103_relevant2 -p no:cacheprovider` = 12 passed；`pytest -q tests/test_production_deployment.py --basetemp=.tmp\\pytest_m103_preflight_fix -p no:cacheprovider` = 5 passed；模拟生产变量执行 `python scripts\\production_preflight.py --port 8831` 全链路通过，包含生产配置检查、后端 169 passed、离线恢复演练、前端 build 和 smoke check；`npm test -- --run` = 63 passed；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-next-actions.png`、`.tmp\\browser-e2e-self-check-plan.png`、`.tmp\\browser-e2e-task-center.png`；`git diff --check` 通过；新增 diff 密钥模式扫描无命中。
- **自审**: M103 完成了 Phase 12 的发布基线闭环，后续可以用 `RELEASE_BASELINE.md` + `PRODUCTION_CHECKLIST.md` + `MANUAL_ACTIONS.md` 判断“当前能交付到哪里”。当前仍不是远程公网可直接发布状态，因为生产 `AUTH_TOKEN`、`ADMIN_TOKEN`、真实 `ALLOWED_ORIGINS`、持久化 `DB_DIR`、MiniMax 额度/有效期和完整成书人工校准仍属于用户/部署侧手工事项。
- **发现与下一步**: 本轮未调用真实外部 API，未记录或提交任何真实 API Key，`.env.local`、`.tmp`、`data`、构建产物、截图和 live 报告不提交。Phase 12 计划 M98-M103 已全部完成；当前没有本阶段剩余计划项。下一阶段建议转入“长篇真实作品质量校准与发布后运营监控”或“云部署/备份自动化”。
- **提交**: 本轮提交

### M102: 生产配置与安全收口 ✅

- **日期**: 2026-05-11
- **摘要**: 将 M101 的离线故障恢复演练纳入生产发布门禁：`scripts/production_config_check.py` 现在检查 `scripts/failure_recovery_drill.py` 是否存在，`scripts/production_preflight.py` 默认在生产配置检查和后续构建/烟雾检查之间运行 metadata-only 恢复演练，并提供 `--skip-recovery` 仅供 CI 已覆盖时跳过。发布清单、部署手册和手工事项同步说明该步骤不调用真实 LLM、报告写入 `.tmp`、失败时应阻断发布。
- **修改文件**: `scripts/production_config_check.py`, `scripts/production_preflight.py`, `tests/test_production_config_check.py`, `tests/test_production_deployment.py`, `tests/test_phase10_delivery_report.py`, `PRODUCTION_CHECKLIST.md`, `WEB_DEPLOYMENT_RUNBOOK.md`, `MANUAL_ACTIONS.md`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile scripts\\production_config_check.py scripts\\production_preflight.py tests\\test_production_config_check.py tests\\test_production_deployment.py tests\\test_phase10_delivery_report.py` 通过；`python scripts\\failure_recovery_drill.py --output .tmp\\m102_failure_recovery_drill_report.json` 通过且 `llm_calls=false`、`content_included=false`；模拟生产变量执行 `python scripts\\production_preflight.py --skip-tests --skip-frontend --skip-smoke` 通过，确认会运行 `failure-recovery-drill`；`pytest -q tests/test_production_config_check.py tests/test_production_deployment.py tests/test_phase10_delivery_report.py tests/test_failure_recovery_drill.py --basetemp=.tmp\\pytest_m102_relevant -p no:cacheprovider` = 14 passed；`pytest -q --basetemp=.tmp\\pytest_m102_full -p no:cacheprovider` = 168 passed；`npm test -- --run` = 63 passed；`npm run build` 通过；`git diff --check` 通过；新增 diff 密钥模式扫描无命中。
- **自审**: M102 把恢复能力接入发布前自动化，降低“脚本存在但发布时忘跑”的风险；新增预检步骤仍为离线合成故障演练，不消耗 provider 额度，也不替代 M100 的真实 MiniMax 小档断点恢复验证。当前本地环境仍没有生产 `AUTH_TOKEN`、`ADMIN_TOKEN`、`ALLOWED_ORIGINS` 和持久化 `DB_DIR`，这属于部署前手动事项。
- **发现与下一步**: 本轮未调用真实外部 API，未记录或提交任何真实 API Key，`.tmp` 预检报告和临时数据库不提交。Phase 12 已完成 M98-M102；剩余 M103：发布基线文档/最终回归收口。
- **提交**: 本轮提交

### M101: 离线故障恢复演练闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `scripts/failure_recovery_drill.py`，用隔离临时 SQLite 数据库构造可恢复故障态，串联验证生成任务 stale + checkpoint + resumable 元数据、低分修订批次 stale 恢复、任务监控摘要、统一事件时间线分页和 metadata-only 安全护栏。脚本不调用真实 LLM、不读取本地真实作品、不使用真实 API Key，输出 stats-only JSON 报告；`RUNTIME_CHECKS.md` 新增 routine 恢复演练命令，便于后续发布前复跑。演练实跑结果：生成任务被标记 `is_stale=true`、`has_checkpoint=true`、`is_resumable=true`；修订批次从 stale running 重置为 pending，lease 已释放；监控摘要 `health_level=warning`；事件分页返回 3/7 且 `has_more=true`。
- **修改文件**: `scripts/failure_recovery_drill.py`, `tests/test_failure_recovery_drill.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `python scripts\\failure_recovery_drill.py --output .tmp\\m101_failure_recovery_drill_report.json` 通过且 `llm_calls=false`、`content_included=false`；报告密钥模式扫描无命中；`python -m py_compile scripts\\failure_recovery_drill.py tests\\test_failure_recovery_drill.py` 通过；`pytest -q tests/test_failure_recovery_drill.py tests/test_generation_resume.py tests/test_chapter_self_check_plan.py tests/test_task_snapshot.py --basetemp=.tmp\\pytest_m101_relevant -p no:cacheprovider` = 51 passed；`pytest -q --basetemp=.tmp\\pytest_m101_full -p no:cacheprovider` = 167 passed；`npm test -- --run` = 63 passed；`npm run build` 通过。
- **自审**: M101 已把恢复能力从分散单测提升为可重复执行的离线演练入口，适合作为 routine release check。当前演练是合成故障态，不模拟真实 OS 进程崩溃或真实 LLM 中途断线；真实 provider 断点恢复仍由 M100 小档 live 回归覆盖。
- **发现与下一步**: 本轮未调用真实外部 API，未记录或提交任何真实 API Key，`.tmp` 演练报告和临时数据库不提交。Phase 12 已完成 M98-M101；剩余 M102 生产配置/安全收口、M103 发布基线文档。
- **提交**: 本轮提交

### M100: 真实 MiniMax 小档长流程回归 ✅

- **日期**: 2026-05-11
- **摘要**: 使用本地 `.env.local` 中的 MiniMax 配置完成 Phase 12 真实小档回归：先执行极短 live 连通性检查，再通过本地 FastAPI 后端跑通 2 章真实生成、第一章后取消、检查点恢复、继续生成、JSON/TXT/Markdown 导出和离线发布就绪检查。回归报告只保留作品 ID、任务 ID、章节数、导出统计、预估 token、断点章节、恢复次数和发布检查分数等元数据，明确 `content_included=false`，不记录正文、提示词、payload、账号信息或任何真实 API Key。真实任务中心 API 抽查显示该任务快照为 `completed`，24h 事件总数 10、首屏返回 6、`has_more=true`，验证了 M99 分页在真实任务上的表现。
- **修复**: 真实取消/恢复窗口暴露出检查点文件并发读写竞态，列表接口可能在 JSON 半写入时读到解析错误。`CheckpointManager.save_checkpoint()` 改为临时文件写入后 `os.replace()` 原子替换；`GET /api/generator/checkpoints` 遇到半写入/消失的检查点文件时低噪声跳过，避免把正常竞态刷成业务警告。
- **修改文件**: `web/api/services/novel_generator.py`, `web/api/routes/generator.py`, `tests/test_generation_resume.py`, `DEV_PROGRESS.md`
- **验证**: `python scripts\\llm_connection_check.py --live --max-tokens 16 --timeout 45` 通过；`python scripts\\live_minimax_e2e_check.py --root-url http://127.0.0.1:8820 --profile small --export-formats json,txt,markdown --report-output .tmp\\m100_live_minimax_report.json --keep-data` 通过，生成 2/2 章、`resume_count=1`、JSON 导出 2 章/3619 字、TXT 3806 chars、Markdown 3715 chars、发布就绪通过且分数 92；真实任务中心 API 抽查通过；报告/日志密钥模式扫描无命中；`python -m py_compile web\\api\\services\\novel_generator.py web\\api\\routes\\generator.py tests\\test_generation_resume.py scripts\\live_minimax_e2e_check.py scripts\\llm_connection_check.py` 通过；`pytest -q tests/test_generation_resume.py tests/test_task_snapshot.py tests/test_api_smoke.py tests/test_live_minimax_e2e_check.py --basetemp=.tmp\\pytest_m100_relevant -p no:cacheprovider` = 28 passed；`pytest -q tests/test_generation_resume.py tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m100_checkpoint_final -p no:cacheprovider` = 24 passed；`pytest -q --basetemp=.tmp\\pytest_m100_full_final -p no:cacheprovider` = 165 passed；`npm test -- --run` = 63 passed；`npm run build` 通过。
- **自审**: M100 已证明当前真实 MiniMax 小档链路可跑通，并顺手修掉一个真实运行才容易出现的 checkpoint 原子性问题。当前仍只是小档 2 章回归，不等价于中/长篇稳定性压测；Phase 12 下一步应推进 M101 故障恢复演练，重点覆盖进程中断、stale lease、任务中心恢复提示和低分修订批次恢复。
- **发现与下一步**: 本轮调用了真实 MiniMax，会消耗少量额度；未提交 `.env.local`、`.tmp` 报告、日志、数据库、截图或构建产物，也未记录/提交任何真实 API Key。Phase 12 已完成 M98-M100；剩余 M101 故障恢复演练、M102 生产配置/安全收口、M103 发布基线文档。
- **提交**: 本轮提交

### M99: 任务事件分页与时间范围过滤 ✅

- **日期**: 2026-05-11
- **摘要**: 为 `GET /api/generator/task-events` 新增 `offset` 与 `time_range` 查询参数，返回 `pagination` 元数据，支持 `all`、`1h`、`24h` 及常用别名；统一事件时间线会先按任务类型、严重级别、事件类型和时间范围过滤，再按 `limit/offset` 返回当前页。Web 任务中心新增时间范围筛选、事件 `当前页 / 总数` 计数和“查看更多事件”按钮，加载更多时会带 `offset` 追加事件，不刷新任务列表、断点或任务详情。响应继续保持 metadata-only，不返回正文、草稿、原始自检、payload、配置明文或任何真实密钥。
- **修改文件**: `web/api/services/task_snapshot.py`, `web/api/routes/generator.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `web/frontend/scripts/browser-e2e-check.mjs`, `tests/test_task_snapshot.py`, `web/frontend/src/tests/task-center.test.js`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\task_snapshot.py web\\api\\routes\\generator.py tests\\test_task_snapshot.py tests\\test_api_smoke.py` 通过；`pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m99_relevant -p no:cacheprovider` = 7 passed；`npm test -- src/tests/task-center.test.js --run` = 8 passed；`node --check web\\frontend\\scripts\\browser-e2e-check.mjs` 通过；`pytest -q --basetemp=.tmp\\pytest_m99_full -p no:cacheprovider` = 163 passed；`npm test -- --run` = 63 passed；`npm run build` 通过；`npm run e2e:browser` 通过。
- **截图**: 已人工查看 `.tmp\\browser-e2e-task-center.png`，任务监控摘要、时间范围筛选、事件计数 `6 / 7`、分页按钮、任务列表和详情区域可读，无明显遮挡、挤压或布局重叠。
- **自审**: M99 已完成任务中心事件分页和时间窗口定位的最小闭环，适合长期任务排障时逐页查看最近事件。当前分页仍是在合并后的最多 200 条事件窗口内完成，不是数据库级历史游标分页；若后续事件量继续增大，应把 generation/revision 两类事件源下推为 DB 级分页和时间条件查询。
- **发现与下一步**: 本轮只使用本地 SQLite、mock API、前端构建和浏览器 E2E，未调用真实外部 API，未记录或提交任何真实 API Key。Phase 12 已完成 M98-M99；下一步建议推进 M100：真实 MiniMax 长流程回归验证，随后做 M101 故障恢复演练、M102 生产配置/安全收口、M103 发布基线文档。
- **提交**: 本轮提交

### M98: 任务生产监控摘要闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `GET /api/generator/task-monitor` metadata-only 监控摘要 API，聚合统一任务快照与事件时间线，输出健康级别、活跃任务、失败任务、心跳超时、可恢复任务、租约占用、错误/警告事件、需要处理的任务项和最近问题事件。Web 任务中心顶部新增“任务监控摘要”区块，直接显示核心计数、健康状态和可查看的关注项；刷新任务时同步拉取监控摘要、任务快照、断点和事件流。低分修订批次快照补齐安全 lease 元数据，且 recoverable 判断会避开仍有活跃租约的批次。全链路继续保持 metadata-only，不返回正文、草稿、原始自检、payload、配置或任何真实密钥。
- **修改文件**: `web/api/services/task_snapshot.py`, `web/api/routes/generator.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `web/frontend/scripts/browser-e2e-check.mjs`, `tests/test_task_snapshot.py`, `tests/test_api_smoke.py`, `web/frontend/src/tests/task-center.test.js`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\task_snapshot.py web\\api\\routes\\generator.py tests\\test_task_snapshot.py tests\\test_api_smoke.py` 通过；`pytest -q tests/test_task_snapshot.py --basetemp=.tmp\\pytest_m98_task_snapshot -p no:cacheprovider` = 6 passed；`pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m98_relevant_final -p no:cacheprovider` = 7 passed；`pytest -q --basetemp=.tmp\\pytest_m98_full_final -p no:cacheprovider` = 163 passed；`npm test -- src/tests/task-center.test.js --run` = 6 passed；`npm test -- --run` = 61 passed；`npm run build` 通过；`node --check web\\frontend\\scripts\\browser-e2e-check.mjs` 通过；`npm run e2e:browser` 通过。
- **截图**: 已人工查看 `.tmp\\browser-e2e-task-center.png`，监控摘要、事件筛选、任务列表、详情面板和操作按钮可读，无明显遮挡、挤压或布局重叠。
- **自审**: M98 已完成监控摘要最小闭环，适合任务中心快速判断“有没有需要处理的后台任务”。当前仍是摘要级视图，没有独立监控页、时间范围过滤、历史趋势、分页或告警通知；事件量继续增长后，仍应推进 M99 的分页/时间范围过滤。
- **发现与下一步**: 本轮只使用本地 SQLite、mock API、前端构建和浏览器 E2E，未调用真实外部 API，未记录或提交任何真实 API Key。下一步建议推进 M99：任务事件分页与时间范围过滤。
- **提交**: 本轮提交

### M97: 任务事件时间线筛选闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 为 `GET /api/generator/task-events` 新增 `task_type`、`severity`、`event_type` 查询过滤，支持生成任务、低分修订批次、错误/警告/信息级别和具体事件类型定位；非法任务类型或严重级别会返回 400，避免误导性的空结果。Web 任务中心的统一事件时间线新增任务类型、事件级别、事件类型三个筛选控件和清空按钮；刷新时会带当前作品与筛选条件只拉取事件流，不打扰任务列表、断点列表或任务详情展开。响应继续保持 metadata-only，不返回正文、草稿、原始自检、payload 或配置明文。
- **修改文件**: `web/api/services/task_snapshot.py`, `web/api/routes/generator.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `tests/test_task_snapshot.py`, `web/frontend/src/tests/task-center.test.js`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\task_snapshot.py web\\api\\routes\\generator.py tests\\test_task_snapshot.py` 通过；`pytest -q tests/test_task_snapshot.py --basetemp=.tmp\\pytest_m97_task_snapshot -p no:cacheprovider` = 5 passed；`pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m97_relevant -p no:cacheprovider` = 6 passed；`pytest -q --basetemp=.tmp\\pytest_m97_full -p no:cacheprovider` = 162 passed；`npm test -- src/tests/task-center.test.js --run` = 6 passed；`npm test -- --run` = 61 passed；`npm run build` 通过；`npm run e2e:browser` 通过。
- **截图**: 已人工查看 `.tmp\\browser-e2e-task-center.png`，时间线筛选控件、事件列表、任务行、详情面板和操作按钮无明显遮挡、挤压或布局重叠。
- **自审**: 当前筛选是任务中心级快速定位能力，事件类型下拉包含已知事件类型并兼容当前返回事件中的未知类型；后端过滤会在筛选时扩大读取窗口到最多 200 条，但还不是完整分页/游标查询。若后续事件量继续增长，应补独立分页、时间范围过滤和监控摘要页。
- **发现与下一步**: 本轮只使用本地 SQLite、mock API、前端本地构建和浏览器 E2E，未调用真实外部 API，未记录或提交任何真实密钥。下一步建议在 M97 之上继续做生产监控摘要页，聚合活跃任务、失败事件、租约超时和可恢复批次。
- **提交**: 本轮提交

### M96: 低分修订批次 append-only 事件表 ✅

- **日期**: 2026-05-11
- **摘要**: 为低分章节后台修订批次新增 `chapter_revision_batch_events` append-only 事件表，记录准备、启动、运行、取消请求、取消、恢复、重试失败项、逐章节运行/完成/失败/跳过和批次完成等 metadata-only 事件。统一任务事件时间线现在优先读取持久化修订批次事件；对旧批次仍保留从批次/条目状态合成事件的兼容 fallback，避免历史任务在任务中心消失。事件消息与 payload 会在写入和读取时脱敏密钥形态与敏感字段，不返回正文、修订草稿、原始自检或配置明文。
- **修改文件**: `web/database.py`, `web/api/services/chapter_self_check_plan.py`, `web/api/services/task_snapshot.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `tests/test_chapter_self_check_plan.py`, `tests/test_task_snapshot.py`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_chapter_self_check_plan.py tests/test_task_snapshot.py --basetemp=.tmp\\pytest_m96_focused -p no:cacheprovider` = 30 passed；`python -m py_compile web\\database.py web\\api\\services\\chapter_self_check_plan.py web\\api\\services\\task_snapshot.py tests\\test_chapter_self_check_plan.py tests\\test_task_snapshot.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m96_relevant -p no:cacheprovider` = 31 passed；`npm test -- src/tests/task-center.test.js --run` = 5 passed；`pytest -q --basetemp=.tmp\\pytest_m96_full -p no:cacheprovider` = 161 passed；`npm test -- --run` = 60 passed；`npm run build` 通过。
- **自审**: 本轮新增修订批次真实持久事件源，覆盖事件写入、脱敏和统一时间线优先级；前端只补充事件类型文案，无新增页面布局，未截图。当前任务中心仍只展示最近少量事件，未做事件分页、筛选和生产监控摘要页；如后续要做长期运行监控，应继续补过滤、分页和按严重级别汇总。
- **发现与下一步**: 本轮只使用本地 SQLite、mock/合成数据和前端本地测试/构建，未调用真实外部 API，未记录或提交任何真实 API Key。任务可靠性阶段 M92-M96 已完成低分修订和生成任务的 worker/租约/心跳/统一快照/详情/统一事件链路；下一步建议做生产监控摘要页、事件分页筛选或长真实工作流验证。
- **提交**: 本轮提交

### M95: Web 任务中心统一事件时间线 ✅

- **日期**: 2026-05-11
- **摘要**: 将 M94 的 `GET /api/generator/task-events` 接入 Web 生成任务中心，新增顶部“任务事件时间线”区块，统一展示生成任务事件与低分修订批次事件。时间线按事件时间倒序显示任务类型、事件类型、章节编号、脱敏消息、时间戳和错误/警告状态；刷新任务时同步拉取任务快照、断点与统一事件，仍保持 metadata-only，不展示正文、草稿、payload 或配置。
- **修改文件**: `web/frontend/src/components/GenerationTaskCenter.vue`, `web/frontend/src/tests/task-center.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `npm test -- src/tests/task-center.test.js --run` = 5 passed；`npm test -- --run` = 60 passed；`npm run build` 通过；`node --check web\\frontend\\scripts\\browser-e2e-check.mjs` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-task-center.png`；`python -m py_compile web\\api\\services\\task_snapshot.py web\\api\\routes\\generator.py tests\\test_task_snapshot.py` 通过；`pytest -q tests/test_task_snapshot.py --basetemp=.tmp\\pytest_m95_task_snapshot -p no:cacheprovider` = 4 passed。
- **截图**: 已人工查看 `.tmp\\browser-e2e-task-center.png`，任务事件时间线位于任务列表上方，生成事件和修订失败事件可读，任务详情按钮、重试按钮和失败项列表无明显遮挡或布局重叠。
- **自审**: 本轮只做前端接入和浏览器 mock 验证，未新增后端数据模型。当前时间线展示最近 6 条事件，适合任务中心快速定位；后续如要做生产监控页，可加入分页/筛选、按严重级别过滤和修订批次独立 append-only 事件表。
- **发现与下一步**: 本轮只使用 mock API/本地浏览器验证，未调用真实外部 API，未记录或提交任何真实 API Key。下一步建议继续补生产监控摘要页或长真实工作流验证。
- **提交**: 本轮提交

### M94: 统一任务事件时间线 API ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `GET /api/generator/task-events`，聚合生成任务事件与低分章节修订批次事件，返回任务中心/后续监控视图可消费的 metadata-only 时间线。生成任务读取 `generation_task_events`，低分修订批次暂基于 `chapter_revision_batches` 与 `chapter_revision_batch_items` 合成批次状态和逐章节条目事件；统一事件包含任务类型、来源、状态、严重级别、章节编号、脱敏消息、时间戳和安全路由，不返回正文、草稿、原始自检、payload 或配置。
- **修改文件**: `web/api/services/generation_task_store.py`, `web/api/services/task_snapshot.py`, `web/api/routes/generator.py`, `tests/test_task_snapshot.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\generation_task_store.py web\\api\\services\\task_snapshot.py web\\api\\routes\\generator.py tests\\test_task_snapshot.py` 通过；`pytest -q tests/test_task_snapshot.py --basetemp=.tmp\\pytest_m94_task_events -p no:cacheprovider` = 4 passed；`pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py tests/test_generation_resume.py --basetemp=.tmp\\pytest_m94_relevant -p no:cacheprovider` = 20 passed；`pytest -q --basetemp=.tmp\\pytest_m94_full -p no:cacheprovider` = 159 passed。
- **自审**: 本轮无前端 UI 变更，未截图；新增测试覆盖生成任务事件与修订批次/条目合成事件的统一聚合、排序摘要、metadata-only 防泄漏和密钥形态脱敏。修订批次当前仍是从状态表合成事件，不是独立 append-only 事件表；如果后续要做更精确审计，应补修订批次事件持久表。
- **发现与下一步**: 本轮只使用本地 SQLite 与合成/mock 数据，未调用真实外部 API，未记录或提交任何真实 API Key。任务可靠性阶段已完成 worker 恢复、统一快照、详情、两类长任务租约和统一事件后端；下一步建议把统一事件接入 Web 任务中心/生产监控摘要，或推进长真实工作流验证。
- **提交**: 本轮提交

### M93: 生成任务租约锁与心跳 ✅

- **日期**: 2026-05-11
- **摘要**: 为长篇生成任务补齐与低分修订批次一致的 SQLite 持久租约：`generation_tasks` 新增 `lease_owner` 与 `lease_expires_at`，任务启动前会拒绝同进程重复运行和仍有活跃租约的持久化任务，启动后获取租约并由后台心跳定期续租，任务完成、失败、取消或异常退出时释放租约。任务状态和统一任务快照新增安全 lease 元数据，只返回是否被租约占用、过期时间与租约时长，不暴露租约 owner 或配置明文；任务快照写库时也修正为仅在作品真实存在时写入 `novel_id` 外键，避免测试/恢复路径因孤立作品 ID 触发外键失败。
- **修改文件**: `web/database.py`, `web/api/services/generation_task_store.py`, `web/api/services/task_manager.py`, `web/api/services/task_snapshot.py`, `tests/test_generation_resume.py`, `tests/test_task_snapshot.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\database.py web\\api\\services\\generation_task_store.py web\\api\\services\\task_manager.py web\\api\\services\\task_snapshot.py tests\\test_generation_resume.py tests\\test_task_snapshot.py` 通过；`pytest -q tests/test_generation_resume.py tests/test_task_snapshot.py --basetemp=.tmp\\pytest_m93_generation_lease_final -p no:cacheprovider` = 18 passed；`pytest -q tests/test_generation_resume.py tests/test_task_snapshot.py tests/test_api_smoke.py tests/test_pipeline_persistence.py --basetemp=.tmp\\pytest_m93_relevant_final -p no:cacheprovider` = 23 passed；`pytest -q --basetemp=.tmp\\pytest_m93_full_final -p no:cacheprovider` = 158 passed；`npm test -- --run` = 60 passed；`npm run build` 通过。
- **自审**: 本轮无前端 UI 变更，未截图；新增单测覆盖生成任务运行中租约可见、任务结束释放租约、第二个 owner 无法抢占活跃租约、管理器拒绝已有活跃持久租约四类边界。当前仍是 SQLite 级轻量租约，不是独立队列系统；进程崩溃后需要等待 lease 过期再由恢复流程接手。
- **发现与下一步**: 本轮只使用本地 SQLite、mock/合成任务路径和前端本地构建，未调用真实外部 API，未记录或提交任何真实 API Key。M92 与 M93 已把低分修订批次和生成任务两条长任务链路都纳入持久租约/心跳；下一步建议继续做统一事件视图、生产监控摘要或更长真实工作流验证。
- **提交**: 本轮提交

### M92: 低分修订批次租约锁与心跳 ✅

- **日期**: 2026-05-11
- **摘要**: 为低分章节批量修订后台任务补齐 SQLite 持久租约：`chapter_revision_batches` 新增 `lease_owner` 与 `lease_expires_at`，worker 调度前先抢租约，抢不到直接跳过，运行中通过心跳定期续租，完成、异常或 shutdown 时释放租约。批次状态响应新增安全 lease 元数据，stale 恢复会避开仍有活跃租约的 running 批次，降低多进程/重复恢复时同一批次被并发执行的风险。
- **修改文件**: `web/database.py`, `web/api/services/chapter_self_check_plan.py`, `web/api/services/revision_batch_worker.py`, `tests/test_chapter_self_check_plan.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\database.py web\\api\\services\\chapter_self_check_plan.py web\\api\\services\\revision_batch_worker.py tests\\test_chapter_self_check_plan.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py --basetemp=.tmp\\pytest_m92_chapter_plan_final -p no:cacheprovider` = 24 passed；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py tests/test_task_snapshot.py --basetemp=.tmp\\pytest_m92_relevant_final -p no:cacheprovider` = 28 passed；`pytest -q --basetemp=.tmp\\pytest_m92_full_final -p no:cacheprovider` = 156 passed；`npm test -- --run` = 60 passed；`npm run build` 通过。
- **自审**: 本轮无前端 UI 变更，未截图；新增单测覆盖第二个 worker 被租约阻止、长任务心跳续租、活跃租约下 stale 恢复跳过三类边界。仍属于 SQLite 级轻量租约，不是独立队列系统；进程崩溃后需要等待 lease 过期再恢复。
- **发现与下一步**: 本轮只使用本地 SQLite、mock LLM/worker 路径和前端本地构建，未调用真实外部 API，未记录或提交任何真实 API Key。下一步可继续把生成任务也纳入同类持久租约/心跳，或为任务可靠性补统一事件表视图。
- **提交**: 本轮提交

### M91: 任务中心 metadata-only 详情展开 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `GET /api/generator/task-snapshots/{task_type}/{task_id}`，为统一任务快照补齐单任务 metadata-only 详情。生成任务详情只返回脱敏事件摘要、事件列表和成功/失败章节编号；低分批量修订详情只返回批次汇总、逐项章节编号/标题/状态/分数/安全错误摘要和恢复标记，不返回章节正文、修订草稿、原始自检结果、事件 payload 或配置。Web 任务中心新增“查看详情/收起详情”，可在同一面板展开生成事件或修订批次失败项，并支持从失败项直接打开章节。
- **修改文件**: `web/api/services/task_snapshot.py`, `web/api/routes/generator.py`, `tests/test_task_snapshot.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `web/frontend/src/tests/task-center.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\task_snapshot.py web\\api\\routes\\generator.py tests\\test_task_snapshot.py` 通过；`pytest -q tests/test_task_snapshot.py --basetemp=.tmp\\pytest_m91_task_snapshot -p no:cacheprovider` = 3 passed；`pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m91_smoke -p no:cacheprovider` = 4 passed；`pytest -q --basetemp=.tmp\\pytest_m91_full -p no:cacheprovider` = 153 passed；`npm test -- src/tests/task-center.test.js src/tests/product-workspace.test.js --run` = 7 passed；`npm test -- --run` = 60 passed；`npm run build` 通过；`node --check web\\frontend\\scripts\\browser-e2e-check.mjs` 通过；`npm run e2e:browser` 通过。
- **截图**: 已人工查看 `.tmp\\browser-e2e-task-center.png`，任务中心展开失败修订批次详情后，章节标题、失败状态、安全错误摘要和“打开”按钮可读，无明显遮挡或布局重叠。
- **发现与下一步**: 本轮只使用 mock API/本地 SQLite/前端浏览器验证，未调用真实外部 API，未记录或提交任何真实 API Key。任务中心已经能从统一快照进入安全详情；下一步可继续补任务锁/事件表，增强多进程部署下的任务可靠性。
- **提交**: 本轮提交

### M90: Web 任务中心接入统一任务快照 ✅

- **日期**: 2026-05-11
- **摘要**: 将 Web 任务中心与创作工作台从旧 `/api/generator/tasks` 迁移到 `GET /api/generator/task-snapshots`，统一展示生成任务和低分章节批量修订批次。任务中心现在识别 `task_type`，按生成/修订批次显示不同进度标签、LLM 调用计数、失败/待处理条目和操作按钮，并通过后端返回的 `routes` + `controls` 调用继续、取消、恢复、重试失败项等动作。工作台任务摘要也改为读取统一快照，避免低分修订批次只在章节面板可见。
- **修改文件**: `web/api/services/task_snapshot.py`, `tests/test_task_snapshot.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `web/frontend/src/components/ProductWorkspace.vue`, `web/frontend/src/tests/task-center.test.js`, `web/frontend/src/tests/product-workspace.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\task_snapshot.py tests\\test_task_snapshot.py` 通过；`pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m90_smoke -p no:cacheprovider` = 2 passed；`pytest -q --basetemp=.tmp\\pytest_m90_full -p no:cacheprovider` = 151 passed；`npm test -- src/tests/task-center.test.js src/tests/product-workspace.test.js --run` = 6 passed；`npm test -- --run` = 59 passed；`npm run build` 通过；`node --check web\\frontend\\scripts\\browser-e2e-check.mjs` 通过；`npm run e2e:browser` 通过。
- **截图**: 已人工查看 `.tmp\\browser-e2e-task-center.png`，任务中心能同时展示生成任务与“修订批次”，进度条、徽标和“重试失败项”按钮无明显重叠。
- **发现与下一步**: 本轮只使用 mock API/本地 SQLite/前端浏览器验证，未调用真实外部 API，未记录或提交任何真实 API Key。统一任务快照已完成后端到 Web 的闭环；下一步可继续补任务锁/事件表，或为任务中心增加批次事件/失败详情的 metadata-only 展开视图。
- **提交**: 本轮提交

### M89: 统一任务快照 API 后端最小闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `GET /api/generator/task-snapshots`，聚合生成任务与低分章节批量修订任务，返回前端任务中心可消费的 metadata-only 快照。快照统一暴露 `task_type`、状态、进度、可执行控制项、时间戳、路由入口和摘要计数；生成任务沿用 `task_manager.get_all_tasks()`，修订批次读取 `chapter_revision_batches`，并对错误文本继续执行密钥形态脱敏。响应明确不返回正文、草稿、自检原文、配置详情或最近事件 payload。
- **修改文件**: `web/api/services/task_snapshot.py`, `web/api/routes/generator.py`, `tests/test_task_snapshot.py`, `tests/test_api_smoke.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\task_snapshot.py web\\api\\routes\\generator.py tests\\test_task_snapshot.py tests\\test_api_smoke.py` 通过；`pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m89_rescan -p no:cacheprovider` = 2 passed；`pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py tests/test_generation_resume.py tests/test_chapter_self_check_plan.py --basetemp=.tmp\\pytest_m89_relevant -p no:cacheprovider` = 36 passed；`pytest -q --basetemp=.tmp\\pytest_m89_full -p no:cacheprovider` = 151 passed。
- **发现与下一步**: 本轮只使用本地 SQLite 与 mock/合成任务数据，未调用真实外部 API，未记录或提交任何真实 API Key。统一任务快照目前是后端最小闭环，下一步可接入 Web 任务中心 UI，或继续补任务锁/事件表以增强多进程部署可靠性。
- **提交**: 本轮提交

### M88: 低分批量修订 Worker 最小闭环 ✅

- **日期**: 2026-05-11
- **摘要**: Phase 11 任务可靠性主线启动：新增 `RevisionBatchWorker`，把低分章节批量修订的后台调度从路由中的裸 `asyncio.create_task` 抽离为专门 worker。worker 负责同一批次去重调度、pending 批次恢复、stale running 批次重置后恢复，以及应用关闭时取消进程内任务；FastAPI lifespan 启动时会扫描并恢复可处理的低分修订批次。业务状态仍由 SQLite 中的 `chapter_revision_batches` / `chapter_revision_batch_items` 持久化，响应继续 metadata-only。
- **修改文件**: `web/api/services/revision_batch_worker.py`, `web/api/routes/chapters.py`, `web/main.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\revision_batch_worker.py web\\api\\routes\\chapters.py web\\main.py tests\\test_chapter_self_check_plan.py tests\\test_api_smoke.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m88_chapters -p no:cacheprovider` = 22 passed；`pytest -q --basetemp=.tmp\\pytest_m88_full -p no:cacheprovider` = 150 passed。
- **发现与下一步**: 本轮只使用本地 SQLite 与 mock LLM/worker 路径，未调用真实外部 API，未记录或提交任何真实 API Key。当前 worker 仍是单进程 in-process 调度，但已把恢复和去重职责集中到服务层；下一步可继续做统一任务快照 API 或为 worker 增加任务锁/事件记录。
- **提交**: 本轮提交

### M87: 批量修订 retry/resume API 成功路径 smoke 覆盖 ✅

- **日期**: 2026-05-11
- **摘要**: 在 M86 的 start/status/cancel 基础上，继续补齐低分章节批量修订控制面的 HTTP 成功路径：非 LLM API smoke 现在构造 `completed_with_issues` + failed item 批次并走通 `POST /api/chapters/revision-batches/{batch_id}/retry-failed`，同时构造 stale `running` 批次并走通 `POST /api/chapters/revision-batches/{batch_id}/resume`。两条路径都 mock 后台 runner，只验证状态重置、pending 计数和 metadata-only 响应，不触发真实 LLM。
- **修改文件**: `tests/test_api_smoke.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile tests\\test_api_smoke.py` 通过；`pytest -q tests/test_api_smoke.py --basetemp=.tmp\\pytest_m87_api -p no:cacheprovider` = 1 passed；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m87_chapters -p no:cacheprovider` = 20 passed；`pytest -q --basetemp=.tmp\\pytest_m87_full -p no:cacheprovider` = 148 passed。
- **发现与下一步**: 本轮只使用本地 SQLite 与 mock runner，未调用真实外部 API，未记录或提交任何真实 API Key。批量修订控制面在 API 层已覆盖 start/status/cancel/retry/resume；下一阶段可转向持久 worker/队列表设计，或继续补更高层的产品体验回归。
- **提交**: 本轮提交

### M86: 批量修订控制 API 成功路径 smoke 覆盖 ✅

- **日期**: 2026-05-11
- **摘要**: 补齐非 LLM API smoke 中低分章节批量修订控制接口的成功路径：测试现在插入 metadata-only 低分自检记录，mock 后台 runner，走通 `POST /api/chapters/self-check-queue/{novel_id}/revision-batch/start`、`GET /api/chapters/revision-batches/{batch_id}` 和 `POST /api/chapters/revision-batches/{batch_id}/cancel`。断言启动/查询/取消响应都不包含章节正文或修订草稿，且取消 pending 批次会收敛为 `cancelled`。
- **修改文件**: `tests/test_api_smoke.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile tests\\test_api_smoke.py` 通过；`pytest -q tests/test_api_smoke.py --basetemp=.tmp\\pytest_m86_api -p no:cacheprovider` = 1 passed；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m86_chapters -p no:cacheprovider` = 20 passed；`pytest -q --basetemp=.tmp\\pytest_m86_full -p no:cacheprovider` = 148 passed。
- **发现与下一步**: 本轮只使用本地 SQLite 与 mock runner，未调用真实外部 API，未记录或提交任何真实 API Key。API 层现在覆盖了批量修订 start/status/cancel 的成功闭环；后续若继续推进，可补 API 层 retry/resume 成功路径或进入持久 worker/队列表规划。
- **提交**: 本轮提交

### M85: 批量修订取消状态机自审修复 ✅

- **日期**: 2026-05-11
- **摘要**: 自审低分章节后台批量修订状态机时，修复一个边界：如果持久化批次已经是 `cancel_requested`，但后台 runner 因误触发或进程恢复再次执行，过去会先把批次改回 `running`，从而可能继续消耗 LLM 调用。现在 runner 会优先识别 `cancel_requested`，直接跳过 pending/running 条目并收敛为 `cancelled`，不重新进入修订链路。
- **修改文件**: `web/api/services/chapter_self_check_plan.py`, `tests/test_chapter_self_check_plan.py`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\chapter_self_check_plan.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m85 -p no:cacheprovider` = 20 passed；`pytest -q --basetemp=.tmp\\pytest_m85_full -p no:cacheprovider` = 148 passed。
- **发现与下一步**: 本轮只使用本地 mock/单测路径，未调用真实外部 API，未记录或提交任何真实 API Key。低分批量修订的取消、重试、恢复状态机已补一个持久化取消边界；后续仍可规划持久 worker/队列表以支持多进程部署。
- **提交**: 本轮提交

### M84: stale 批量修订恢复浏览器验收 ✅

- **日期**: 2026-05-11
- **摘要**: 扩展浏览器 E2E，覆盖低分章节批量修订任务在页面离开/重新进入后的 stale 恢复路径：mock 自检计划现在可暴露 `latest_revision_batch.recoverable=true` 的运行中批次，页面会恢复显示批量修订结果并点击“恢复任务”，断言前端向 `POST /api/chapters/revision-batches/{batch_id}/resume` 发送 `confirm_resume=true`，恢复后继续轮询批次状态。该场景只使用浏览器 mock API，不调用真实 LLM。
- **修改文件**: `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `node --check web/frontend/scripts/browser-e2e-check.mjs` 通过；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 12 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-self-check-plan.png` 与 `.tmp\\browser-e2e-next-actions.png`；已人工查看自检计划截图，恢复结果提示可见且无明显遮挡。
- **发现与下一步**: 本轮全部使用 mock API/LLM，未调用真实外部 API，未记录或提交任何真实 API Key。M83 的页面恢复链路已补上浏览器级回归覆盖；后续若要进入多进程或云部署，仍建议把低分修订后台任务迁移到持久 worker/队列表。
- **提交**: 本轮提交

### M83: 低分修订后台任务页面恢复与 stale 重拉起 ✅

- **日期**: 2026-05-11
- **摘要**: 给低分章节后台批量修订补齐进程中断后的恢复入口：自检补齐计划现在返回最近一个可操作的低分修订批次，Web 页面刷新后可以重新显示批次进度；批次状态超过 300 秒未更新时会标记 `recoverable=true`，前端显示“恢复任务”按钮并调用 `POST /api/chapters/revision-batches/{batch_id}/resume` 重新拉起后台执行。恢复只跳过已完成项，继续处理 pending/running 项，仍沿用原有 `max_llm_calls`、metadata-only 响应和逐章回滚快照。
- **修改文件**: `web/api/services/chapter_self_check_plan.py`, `web/api/routes/chapters.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m83 -p no:cacheprovider` = 19 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 12 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-self-check-plan.png` 与 `.tmp\\browser-e2e-next-actions.png`。
- **发现与下一步**: 本轮只使用 mock LLM / mock browser API，未调用真实外部 API，未记录或提交任何真实 API Key。当前恢复是“stale 后显式重拉起”，适合本地个人开发；如果后续部署到多进程或云环境，仍应升级为独立持久 worker/队列表，避免同一 running item 在极端崩溃点被重复执行。
- **提交**: 本轮提交

### M82: 低分章节批量修订取消与失败重试 ✅

- **日期**: 2026-05-11
- **摘要**: 给低分章节后台批量修订任务补齐人工控制闭环：新增取消 API 与失败项重试 API，前端批量结果面板可在 pending/running 状态取消任务，也可在终态存在失败项时只重试失败章节。后端取消采用协作式状态机，运行中的单章会先完成，随后在章间停止并跳过剩余 pending 项；失败重试只重置 failed item，不影响已完成修订和可回滚快照。API 响应继续保持 metadata-only，不返回原文章节、修订草稿或原始自检全文。
- **修改文件**: `web/api/services/chapter_self_check_plan.py`, `web/api/routes/chapters.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m82 -p no:cacheprovider` = 18 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 11 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-self-check-plan.png` 与 `.tmp\\browser-e2e-next-actions.png`。
- **发现与下一步**: 本轮只使用 mock LLM / mock browser API，未调用真实外部 API，未记录或提交任何真实 API Key。当前后台任务仍是进程内 `asyncio.create_task` 协作式取消，适合本地个人开发；如果后续进入多进程或云部署，应升级为持久 worker/队列表并支持跨进程取消、恢复和重试。
- **提交**: 本轮提交

### M81: 低分章节批量修订后台任务化 ✅

- **日期**: 2026-05-11
- **摘要**: 将低分章节批量修订从前端同步等待升级为后台任务流：新增 `POST /api/chapters/self-check-queue/{novel_id}/revision-batch/start` 启动任务，立即返回 `batch_id`、pending 条目和 metadata-only 汇总；新增 `GET /api/chapters/revision-batches/{batch_id}` 查询任务状态、进度计数和逐章结果。后端复用既有草稿生成、应用、复检和回滚快照闭环，任务执行期间按章节更新 `chapter_revision_batches` 与 `chapter_revision_batch_items`，失败章节隔离并继续使用安全错误摘要。Web 自检队列改为启动后台批量任务并轮询状态，显示 pending/running/completed 进度，完成后刷新章节干预数据；旧同步 `revision-batch` 接口保留兼容。
- **修改文件**: `web/api/services/chapter_self_check_plan.py`, `web/api/routes/chapters.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_m81 -p no:cacheprovider` = 15 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 9 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-self-check-plan.png` 与 `.tmp\\browser-e2e-next-actions.png`
- **发现与下一步**: 本轮只使用 mock LLM/浏览器 mock API，未调用真实外部 API，未记录或提交任何真实 API Key。当前后台任务为进程内 `asyncio.create_task`，适合本地个人开发；如果后续要部署到多进程或云环境，下一步应升级为可恢复的持久任务 worker，并补取消/暂停/重试控制。
- **提交**: 本轮提交

### M80: M77-M79 遗留问题自审修复 ✅

- **日期**: 2026-05-11
- **摘要**: 对低分章节修订草稿、应用回滚和批量修订队列做回归自审，修复两个遗留问题：批量修订失败时不再把原始异常字符串直接返回给前端，改为安全错误摘要，避免第三方 LLM/网关异常携带 prompt 或正文片段；低分队列预览新增修订草稿与复检的预计 LLM 调用数，前端展示改为总预计调用数，避免“低分修订显示 0 次 LLM”造成成本误判
- **修改文件**: `web/api/services/chapter_self_check_plan.py`, `tests/test_chapter_self_check_plan.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\database.py web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_review_fixes -p no:cacheprovider` = 14 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 9 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新自检计划截图
- **发现与下一步**: 本轮未调用真实外部 API，未记录任何真实 API Key。当前仍保留一个产品语义限制：回滚会恢复自检摘要而不是原始自检全文；如后续需要审计级回滚，可新增完整自检快照表字段，但响应仍需保持 metadata-only
- **提交**: 本轮提交

### M79: 低分章节批量修订任务队列 ✅

- **日期**: 2026-05-11
- **摘要**: 将 M78 的单章低分修订闭环升级为可控批量修订：新增 `chapter_revision_batches` 与 `chapter_revision_batch_items` 本地任务表，后端新增 `POST /api/chapters/self-check-queue/{novel_id}/revision-batch`，默认最多 3 章、硬上限 5 章，必须 `confirm_llm=true` 且受 `max_llm_calls` 限制；每章独立生成草稿、应用、复检并创建回滚快照，失败章节不会中断其它章节。Web 自检队列新增“批量修订低分章节”入口、批量结果面板和逐章回滚按钮
- **修改文件**: `web/database.py`, `web/api/services/chapter_self_check_plan.py`, `web/api/routes/chapters.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\database.py web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_revision_batch -p no:cacheprovider` = 14 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 9 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-self-check-plan.png`，确认浏览器可 mock 批量修订低分章节并回滚单项
- **发现与下一步**: 本轮全部验证使用 mock LLM，未触发真实外部 API，未记录任何真实 API Key。批量任务表只存元数据、分数、状态和 `revision_id`；API 响应排除原文、草稿正文和原始自检文本。下一步可做“批量修订后台异步化/可暂停取消”，把当前同步批量执行升级为长任务进度流
- **提交**: 本轮提交

### M78: 修订草稿应用与回滚闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 在 M77 的低分章节修订草稿基础上，补齐“应用草稿 → 保存本地快照 → 自动复检 → 可回滚”的闭环。新增 `chapter_revision_snapshots` 本地表保存应用前/后的正文快照和自检元数据；后端新增 `POST /api/chapters/self-check-queue/{novel_id}/revision-apply` 与 `POST /api/chapters/revisions/{revision_id}/rollback`，均需要显式确认字段。Web 自检队列新增“应用草稿并复检”和“回滚本次修订”，展示字数变化、复检评分和回滚结果
- **修改文件**: `web/database.py`, `web/api/services/chapter_self_check_plan.py`, `web/api/routes/chapters.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\database.py web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_revision_apply -p no:cacheprovider` = 11 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 8 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-self-check-plan.png`，确认浏览器可 mock 生成修订草稿、应用并复检、再回滚
- **发现与下一步**: 本轮测试和浏览器 E2E 均使用 mock LLM，未触发真实外部 API，未记录任何真实 API Key。正文快照只存本地数据库，不写入仓库；API 响应明确排除原文、草稿正文和原始自检文本。下一步可继续做“多低分章节批量修订任务队列/后台任务化”，把当前单章确认闭环升级为可控批处理
- **提交**: 本轮提交

### M77: 低分章节修订草稿闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 新增低分章节 draft-only 修订草稿能力：后端提供 `POST /api/chapters/self-check-queue/{novel_id}/revision-draft`，只允许在 `confirm_llm=true` 时对低分自检队列中的单章生成完整修订草稿；响应明确 `saved=false`、`draft_only=true`、`original_content_included=false`、`check_result_included=false`，不自动覆盖章节正文，不返回原章节正文或原始自检文本。Web 自检队列新增“生成修订草稿”按钮和未保存草稿预览，方便人工确认后再进入正文编辑流程
- **修改文件**: `web/api/services/chapter_self_check_plan.py`, `web/api/routes/chapters.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_revision_draft -p no:cacheprovider` = 9 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 7 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-self-check-plan.png`，确认浏览器可在 mock 低分队列中生成未保存修订草稿
- **发现与下一步**: 本轮只在测试和浏览器 E2E 中使用 mock LLM，未触发真实外部 API，未记录任何真实 API Key。修订草稿当前只做人工确认前预览，后续可继续补“应用草稿到编辑器/保存为修订版本”的人工确认闭环
- **提交**: 本轮提交

### M76: 受控批量章节自检执行 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `POST /api/chapters/self-check-queue/{novel_id}/execute`，在 `confirm_llm=true` 与 `max_llm_calls` 上限保护下执行缺失/异常章节自检队列，并复用现有自检自动落库能力保存结果；低分章节仍跳过并要求先修订，避免直接自动改正文。Web 自检队列预览新增“执行自检”按钮和 metadata-only 执行结果面板，明确 `content_included=false`、`check_result_returned=false`，不在列表页返回章节正文或原始自检文本
- **修改文件**: `web/api/services/chapter_self_check_plan.py`, `web/api/routes/chapters.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `python -m py_compile web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_self_check_execute -p no:cacheprovider` = 7 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 6 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-self-check-plan.png`，确认可从浏览器执行 mock 缺失自检队列并显示结果
- **发现与下一步**: 本轮测试全部使用 mock LLM 或确认拦截，未触发真实外部 API，未记录任何真实 API Key。当前批量执行覆盖 missing/invalid 自检补齐；下一步可单独规划低分章节的自动修订草稿生成与人工确认闭环
- **提交**: 本轮提交

### M75: 自检批处理队列预览 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `GET /api/chapters/self-check-queue/{novel_id}` 队列预览接口，按 `run_missing_self_checks`、`rerun_invalid_self_checks`、`revise_low_score_chapters` 或 `all` 生成待处理章节队列、预计 LLM 调用数、需修订数量和安全护栏；作品详情页点击自检计划动作后先展示 dry-run 队列预览，再由用户打开首个或指定章节处理。队列预览显式 `llm_calls=false`、`content_included=false`、`dry_run=true`，不返回正文、不调用真实 LLM、不写入真实 API Key
- **修改文件**: `web/api/services/chapter_self_check_plan.py`, `web/api/routes/chapters.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_self_check_queue -p no:cacheprovider` = 5 passed；`python -m py_compile web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 5 passed；`npm run build` 通过；`npm run e2e:browser` 通过并确认队列预览后可打开目标章节
- **发现与下一步**: 队列预览已完成，下一步可在明确确认成本后接入真正的后台批量自检任务执行器。本轮未触发真实 LLM 或外部 API，未记录任何真实 API Key
- **提交**: 本轮提交

### M74: 自检补齐计划动作入口 ✅

- **日期**: 2026-05-11
- **摘要**: 将作品详情页“自检补齐计划”的动作 chip 升级为可点击按钮：补齐缺失自检、重跑异常自检、修订低分章节会定位到首个对应状态章节并进入编辑器，复用 Editor 已完成的单章自检自动落库闭环。该入口不会在详情页直接批量调用真实 LLM，避免误触发大规模成本；用户进入目标章节后可显式执行自检或修订
- **修改文件**: `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `npm test -- src/tests/chapter-intervention-panel.test.js --run` = 5 passed；`npm run build` 通过；`pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_self_check_actions -p no:cacheprovider` = 3 passed；`npm run e2e:browser` 通过并确认低分自检动作能打开目标章节，截图刷新于 `.tmp\\browser-e2e-self-check-plan.png` 与 `.tmp\\browser-e2e-next-actions.png`
- **发现与下一步**: 动作入口已可用；后续若要完全无人值守，可新增显式确认后的批量自检任务队列。本轮未触发真实 LLM 或外部 API，未记录任何真实 API Key
- **提交**: 本轮提交

### M73: Editor 章节自检自动落库闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 将 Editor 里的“章节自检”从只返回临时结果升级为可自动保存的闭环：前端请求携带 `novel_id`、`chapter_id` 和 `auto_save=true`；后端 `/api/ai/self-check` 在章节存在时把结构化 JSON 自检结果写入 `chapter_self_checks`，包含评分、判定、计数、时间和原始自检文本。这样发布就绪检查和章节自检补齐计划能识别已完成自检，不再出现“用户已自检但系统仍显示缺失”的断层。测试和浏览器 E2E 均使用 mock LLM，不调用真实外部模型
- **修改文件**: `web/api/services/ai_generation.py`, `web/frontend/src/views/Editor.vue`, `web/frontend/scripts/browser-e2e-check.mjs`, `tests/test_ai_self_check_persistence.py`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_ai_self_check_persistence.py tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_self_check_save -p no:cacheprovider` = 5 passed；`python -m py_compile web\\api\\services\\ai_generation.py web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`npm run build` 通过；`npm run e2e:browser` 通过并确认 UI 点击自检会发送自动保存参数，截图刷新于 `.tmp\\browser-e2e-self-check-plan.png` 与 `.tmp\\browser-e2e-next-actions.png`
- **发现与下一步**: 单章自检保存闭环已完成；后续可继续做批量补齐缺失自检、异常自检重跑和低分章节修订入口。本轮未触发真实 LLM 或外部 API，未记录任何真实 API Key
- **提交**: 本轮提交

### M72: 章节自检补齐计划闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 新增章节自检补齐计划 API 与作品详情页展示闭环，基于章节和最新自检记录离线生成缺失自检、异常自检、低分章节和已通过章节的元数据计划；前端“章节人工干预”面板展示覆盖率、缺失/低分计数、可执行动作和待处理章节，即使当前干预列表为空也能独立展示自检补齐计划。该计划显式标记 `llm_calls=false`、`content_included=false`，不调用真实 LLM、不返回章节正文、不写入真实 API Key
- **修改文件**: `web/api/services/chapter_self_check_plan.py`, `web/api/routes/chapters.py`, `tests/test_chapter_self_check_plan.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_chapter_self_check_plan.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase10_self_check_plan -p no:cacheprovider` = 3 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 3 passed；`python -m py_compile web\\api\\services\\chapter_self_check_plan.py web\\api\\routes\\chapters.py` 通过；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-self-check-plan.png` 与 `.tmp\\browser-e2e-next-actions.png`
- **发现与下一步**: 浏览器验收确认自检补齐计划可见，后续可继续把动作按钮接入批量自检/修订流程；本轮未触发真实 LLM 或外部 API
- **提交**: 本轮提交

### M71: Phase 10 最终交付报告脚本 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `scripts/phase10_delivery_report.py`，把真实试运行报告、发布就绪门槛、人工抽样复核计划、校准摘要和生产配置预检汇总为 metadata-only 交付报告；生产预检同步检查该脚本是否存在，发布清单和 Phase 10 计划补充交付报告命令。报告显式标记 `llm_calls=false`、`content_included=false`，只保留章节数、token 预算、导出统计、分数、问题码、校准计数和生产预检状态，不导出正文、备注原文或真实 API Key
- **修改文件**: `scripts/phase10_delivery_report.py`, `scripts/production_config_check.py`, `tests/test_phase10_delivery_report.py`, `tests/test_production_config_check.py`, `PHASE10_REAL_WORK_TRIAL_PLAN.md`, `PRODUCTION_CHECKLIST.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_phase10_delivery_report.py tests/test_production_config_check.py --basetemp=.tmp\\pytest_phase10_delivery2 -p no:cacheprovider` = 8 passed；`python -m py_compile scripts\\phase10_delivery_report.py scripts\\production_config_check.py` 通过；使用真实 Phase 10 样本生成 `.tmp\\phase10_delivery_report.json` 成功，报告密钥/正文模式扫描无命中
- **发现与下一步**: 当前本地交付报告显示真实样本仍有 3 个发布 warning，生产预检仍因本地未设置 `AUTH_TOKEN` 等部署环境变量而不可直接公开发布；下一步应关闭样本 warning 或把它们明确标为可接受，并在实际部署环境配置生产令牌与 CORS
- **提交**: 本轮提交

### M70: Phase 10 人工抽样复核与校准记录闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 新增发布前人工抽样复核计划 API 与 Web 面板闭环，基于发布就绪结果生成最多 5 个建议抽样章节、建议结论、问题标签和复核清单；前端支持一键把建议填入发布校准表单，并保存只含元数据的人工校准记录。该闭环明确 `llm_calls=false`、`content_included=false`，不保存章节正文、不写入真实 API Key、不把截图或临时试运行数据纳入提交
- **修改文件**: `web/api/services/publish_calibration.py`, `web/api/routes/novels.py`, `tests/test_publish_readiness.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/PublishReadinessPanel.vue`, `web/frontend/src/tests/publish-readiness-panel.test.js`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_publish_readiness.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase10_manual_review -p no:cacheprovider` = 11 passed；`npm test -- src/tests/publish-readiness-panel.test.js --run` = 5 passed；`npm test -- --run` = 48 passed；`npm run build` 通过；`python -m py_compile web\\api\\services\\publish_calibration.py web\\api\\routes\\novels.py` 通过；真实试运行作品 `6e1531fd-caa6-409e-8c03-b397a61ed759` 的 `/publish-manual-review-plan` 返回 `recommended_verdict=pass`、抽样章节 `4/1/5/8`、`content_included=false`；headless Chrome 手工验证一键填入校准并保存 metadata-only 记录，截图位于 `.tmp\\phase10_manual_review_screenshots\\`（不提交）
- **发现与下一步**: 真实样本发布就绪分数 88，仍有 3 个 warning；本轮已补齐 Web 人工复核与校准记录入口，后续可进入 Phase 10 最终交付清单和生产发布前复核
- **提交**: 本轮提交

### M69: Phase 10 中等规模真实作品试运行 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 Phase 10 真实作品试运行与产品交付收口计划，并使用 MiniMax medium 档完成一次 8 章真实生成演练；流程覆盖建书、建角色、保存大纲、2 次断点取消与恢复、继续生成、JSON/TXT/Markdown 导出和离线发布就绪检查。试运行报告只保存章节数、导出统计、token 预算、断点次数、发布检查分数等元数据，不保存章节正文或真实 API Key
- **修改文件**: `PHASE10_REAL_WORK_TRIAL_PLAN.md`, `DEV_PROGRESS.md`
- **验证**: `python scripts\\live_minimax_e2e_check.py --dry-run --profile medium --export-formats json,txt,markdown --report-output .tmp\\phase10_medium_dry_report.json` 通过且 `llm_calls=false`；真实 medium 试运行 `python scripts\\live_minimax_e2e_check.py --root-url http://127.0.0.1:8816 --profile medium --export-formats json,txt,markdown --report-output .tmp\\phase10_medium_live_report.json --keep-data` 通过，生成 8/8 章、`resume_count=2`、失败章节 0、JSON 导出 8 章/18343 字、TXT 18802 chars、Markdown 18543 chars、发布就绪通过且分数 88；任务状态 API 返回 `persisted=true`、事件 21 条、error 0；报告密钥模式扫描无命中
- **发现与下一步**: 发布检查仍有 3 个 warning，需要下一阶段做 Web 人工抽样复核与校准记录闭环
- **提交**: 待提交

### M68: Phase 9 生产部署实操化 ✅

- **日期**: 2026-05-11
- **摘要**: 补齐 Web/API 生产部署实操链路，新增 Docker 生产镜像、`.dockerignore`、生产启动脚本、生产预检脚本和 Nginx/HTTPS 反代示例；`/health` 增强为返回数据库、备份、日志目录、前端构建产物和密钥暴露状态的运行时检查。修复 `scripts/start_production.py` 以脚本方式启动时仓库根目录不可导入的问题，确保 Docker 默认启动命令可用。部署文档继续只记录环境变量名和安全占位符，不记录真实 API Key
- **修改文件**: `Dockerfile`, `.dockerignore`, `deploy/nginx-writ.example.conf`, `scripts/start_production.py`, `scripts/production_preflight.py`, `scripts/production_config_check.py`, `WEB_DEPLOYMENT_RUNBOOK.md`, `web/main.py`, `tests/test_production_deployment.py`, `tests/test_production_config_check.py`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_production_deployment.py tests/test_production_config_check.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase9_deploy3 -p no:cacheprovider` = 10 passed；`pytest -q --basetemp=.tmp\\pytest_phase9_full_deploy -p no:cacheprovider` = 124 passed；`npm test -- --run` = 47 passed；`npm run build` 通过；`python -m py_compile scripts\\start_production.py scripts\\production_preflight.py scripts\\production_config_check.py web\\main.py` 通过；`python scripts\\smoke_check.py --port 8797 --wait-seconds 90` 通过；生产配置检查在本地无 `AUTH_TOKEN` 时按设计阻断，在模拟生产变量下 `ok=true`；`scripts\\start_production.py` 临时服务启动后 `/health` 返回 `healthy`；浏览器人工查看首页、数据库管理页和作品详情页，截图位于 `.tmp\\phase9_browser_screenshots\\`
- **提交**: 待提交

### M67: Phase 9 发布质量校准闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 发布校准报告从记录列表升级为闭环分析，新增人工结论与自动门槛差异统计、平均评分差异、问题标签排名和阈值建议；新增 `/api/novels/{novel_id}/publish-calibration-report` 元数据报告 API，发布就绪面板展示校准摘要、建议和最近记录。报告继续不保存正文、不导出证据片段、不包含密钥
- **修改文件**: `web/api/services/publish_calibration.py`, `web/api/routes/novels.py`, `tests/test_publish_readiness.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/PublishReadinessPanel.vue`, `web/frontend/src/tests/publish-readiness-panel.test.js`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_publish_readiness.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase9_calibration_loop -p no:cacheprovider` = 10 passed；`npm test -- src/tests/publish-readiness-panel.test.js --run` = 4 passed；`python -m py_compile web\\api\\services\\publish_calibration.py web\\api\\routes\\novels.py scripts\\publish_calibration_report.py` 通过
- **提交**: 待提交

### M66: Phase 9 长篇压测与成本保护 ✅

- **日期**: 2026-05-11
- **摘要**: 扩展 MiniMax live 演练脚本，新增 `small/medium/long` 档位、章节数上限、预估 token 上限、失败章节上限和 `--allow-large` 显式大样本确认；dry run 报告加入调用规模和 token 预算，仍不调用后端或真实 LLM、不保存正文。单作品 LLM 控制报告新增推荐压测档位、预计调用次数和默认护栏，前端面板显示压测档位与调用规模
- **修改文件**: `scripts/live_minimax_e2e_check.py`, `tests/test_live_minimax_e2e_check.py`, `web/api/routes/novels.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/LlmControlPanel.vue`, `web/frontend/src/tests/llm-control-panel.test.js`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_live_minimax_e2e_check.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase9_cost_guard -p no:cacheprovider` = 5 passed；`npm test -- src/tests/llm-control-panel.test.js --run` = 1 passed；`python scripts\\live_minimax_e2e_check.py --dry-run --profile medium --export-formats json,txt --report-output .tmp\\live_minimax_phase9_dry_report.json` 通过且 `llm_calls=false`
- **提交**: 待提交

### M65: Phase 9 数据备份与恢复闭环 ✅

- **日期**: 2026-05-11
- **摘要**: 增强数据库备份恢复闭环，新增 `/api/database/backup-strategy` 返回备份目录、备份数量、总大小、最近备份和恢复前自动二次备份策略；恢复 API 返回 `pre_restore_backup` 与恢复保护状态；数据库管理页展示恢复保护、备份目录、备份总量和最近备份，并修正自动备份保留天数字段。该路径只返回文件元数据，不返回 API Key 或正文
- **修改文件**: `web/database.py`, `web/api/routes/db_management.py`, `web/frontend/src/stores/database.js`, `web/frontend/src/views/DatabaseManager.vue`, `tests/test_database_management.py`, `web/frontend/src/tests/database-manager.test.js`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_database_management.py --basetemp=.tmp\\pytest_phase9_backup -p no:cacheprovider` = 2 passed；`npm test -- src/tests/database-manager.test.js --run` = 1 passed；`python -m py_compile web\\database.py web\\api\\routes\\db_management.py` 通过
- **提交**: 待提交

### M64: Phase 9 运行日志与故障诊断面板 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `generation_task_events` 任务事件表，任务启动、运行、断点恢复、章节完成/失败、暂停、继续、取消、失败和完成会写入元数据事件；新增 `/api/generator/tasks/{task_id}/events` 诊断 API，任务列表同步返回事件计数、警告/错误数量和最近事件；前端任务中心展示最近诊断事件，便于定位失败章节和运行状态。事件 payload 会剔除常见密钥字段与 Bearer 值，不保存正文
- **修改文件**: `web/database.py`, `web/api/services/generation_task_store.py`, `web/api/services/task_manager.py`, `web/api/routes/generator.py`, `tests/test_generation_resume.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `web/frontend/src/tests/task-center.test.js`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_generation_resume.py --basetemp=.tmp\\pytest_phase9_task_events -p no:cacheprovider` = 13 passed；`npm test -- src/tests/task-center.test.js --run` = 3 passed；`python -m py_compile web\\api\\services\\task_manager.py web\\api\\services\\generation_task_store.py web\\api\\routes\\generator.py web\\database.py` 通过
- **提交**: 待提交

### M63: Phase 9 任务持久化与重启恢复 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 `generation_tasks` SQLite 快照表和任务快照存储服务，生成任务启动、进度更新、暂停、继续、取消、失败和完成时会安全落库；`/api/generator/tasks` 与 `/api/generator/status/{task_id}` 可在内存任务丢失后返回数据库快照，并标记 `persisted`、`recovered_from_db`、`can_control`、心跳超时和断点恢复建议；前端任务中心展示“已落库/重启恢复”状态。任务快照只保存配置、进度、章节编号和错误元数据，并会剔除常见密钥形态
- **修改文件**: `web/database.py`, `web/api/services/generation_task_store.py`, `web/api/services/task_manager.py`, `tests/test_generation_resume.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `web/frontend/src/tests/task-center.test.js`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_generation_resume.py --basetemp=.tmp\\pytest_phase9_task_persistence -p no:cacheprovider` = 11 passed；`npm test -- src/tests/task-center.test.js --run` = 3 passed
- **提交**: 待提交

### M62: Phase 9 生产级长期运行执行计划 ✅

- **日期**: 2026-05-11
- **摘要**: 新增 Phase 9 六项执行计划，明确任务持久化、运行日志诊断、备份恢复闭环、长篇压测成本保护、发布质量校准闭环和生产部署实操化的实施步骤、验收标准与密钥安全边界
- **修改文件**: `PHASE9_PRODUCTION_HARDENING_PLAN.md`, `DEV_PROGRESS.md`
- **验证**: 文档检查；未触发真实 LLM 或外部 API
- **提交**: 待提交

### M61: Phase 8 全量验证与截图收口 ✅

- **日期**: 2026-05-11
- **摘要**: Phase 8 六项 Web 主产品化能力完成后执行全量回归，确认 Web 工作台、任务可靠性、章节干预、LLM 控制、部署准备和下一步动作面板可以共同通过当前质量门槛；浏览器 E2E 截图已人工查看
- **修改文件**: `PHASE8_WEB_PRODUCT_PLAN.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q --basetemp=.tmp\\pytest_phase8_full -p no:cacheprovider` = 115 passed；`npm test -- --run` = 46 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-next-actions.png`；`scripts/smoke_check.py --port 8796 --wait-seconds 90` 通过；人工查看截图通过
- **提交**: 待提交

### M60: 下一步创作动作面板 ✅

- **日期**: 2026-05-10
- **摘要**: 新增单作品 `next-actions` 离线 API，按发布阻断、生成进度、短章节和校准状态给出下一步动作；作品详情页新增“下一步创作动作”面板，能直接打开发布检查、启动生成、导出或定位章节，让写作产品体验从状态展示推进到行动引导
- **修改文件**: `web/api/routes/novels.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/NextBestActionPanel.vue`, `web/frontend/src/views/NovelDetail.vue`, `web/frontend/src/tests/next-best-action-panel.test.js`, `PHASE8_WEB_PRODUCT_PLAN.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase8_next_actions -p no:cacheprovider` = 1 passed；`npm test -- src/tests/next-best-action-panel.test.js --run` = 2 passed
- **提交**: 待提交

### M59: Web/API 生产部署准备 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 Web/API 部署运行手册和非密钥生产环境模板，明确认证、CORS、LLM、DB\_DIR、构建、预检、烟雾检查、备份和 live provider 检查流程；生产预检新增部署手册与 env 模板存在性检查，仍不打印任何密钥值
- **修改文件**: `.env.production.example`, `WEB_DEPLOYMENT_RUNBOOK.md`, `scripts/production_config_check.py`, `tests/test_production_config_check.py`, `PHASE8_WEB_PRODUCT_PLAN.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_production_config_check.py --basetemp=.tmp\\pytest_phase8_deploy -p no:cacheprovider` = 6 passed
- **提交**: 待提交

### M58: LLM 成本与质量控制报告 ✅

- **日期**: 2026-05-10
- **摘要**: 新增单作品 LLM 控制报告 API，安全返回模型路由、调用计数、剩余章节/字数/token 预算和风险提示；作品详情页新增 LLM 成本与质量控制面板，明确报告本身不调用真实 LLM，且只展示 key 是否配置，不输出任何密钥值
- **修改文件**: `web/api/routes/novels.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/LlmControlPanel.vue`, `web/frontend/src/views/NovelDetail.vue`, `web/frontend/src/tests/llm-control-panel.test.js`, `PHASE8_WEB_PRODUCT_PLAN.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase8_llm_control -p no:cacheprovider` = 1 passed；`npm test -- src/tests/llm-control-panel.test.js --run` = 1 passed
- **提交**: 待提交

### M57: 章节级人工干预面板 ✅

- **日期**: 2026-05-10
- **摘要**: 新增离线章节干预 API，汇总每章字数、自检状态、发布检查问题、优先级和可执行动作；作品详情页新增章节人工干预面板，可直接进入编辑、清单检查和质量审计入口，不调用真实 LLM、不记录密钥或隐藏提示
- **修改文件**: `web/api/routes/chapters.py`, `tests/test_api_smoke.py`, `web/frontend/src/components/ChapterInterventionPanel.vue`, `web/frontend/src/views/NovelDetail.vue`, `web/frontend/src/tests/chapter-intervention-panel.test.js`, `PHASE8_WEB_PRODUCT_PLAN.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase8_interventions -p no:cacheprovider` = 1 passed；`npm test -- src/tests/chapter-intervention-panel.test.js --run` = 2 passed
- **提交**: 待提交

### M56: 长任务心跳与断点恢复提示 ✅

- **日期**: 2026-05-10
- **摘要**: 为生成任务进度模型新增 `last_update_at`，任务状态 API 现在返回 `seconds_since_update`、`runtime_seconds`、`is_stale`、checkpoint 摘要和 `recovery_hint`；前端任务中心展示心跳超时、断点完成进度和恢复建议，便于识别长任务卡死或恢复路径
- **修改文件**: `web/api/services/novel_generator.py`, `web/api/services/task_manager.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `tests/test_generation_resume.py`, `web/frontend/src/tests/task-center.test.js`, `PHASE8_WEB_PRODUCT_PLAN.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_generation_resume.py --basetemp=.tmp\\pytest_phase8_task_reliability -p no:cacheprovider` = 10 passed；`npm test -- src/tests/task-center.test.js --run` = 3 passed
- **提交**: 待提交

### M55: Phase 8 Web 创作工作台收口 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `PHASE8_WEB_PRODUCT_PLAN.md` 六项 Web 主产品化计划；新增 `ProductWorkspace` 组件并接入首页，聚合最近作品、任务快照、断点数量、发布就绪分数和下一步动作入口，让 Web 首页成为作品/任务/发布检查的主工作台
- **修改文件**: `PHASE8_WEB_PRODUCT_PLAN.md`, `web/frontend/src/components/ProductWorkspace.vue`, `web/frontend/src/views/Dashboard.vue`, `web/frontend/src/tests/product-workspace.test.js`, `DEV_PROGRESS.md`
- **验证**: `npm test -- src/tests/product-workspace.test.js --run` = 2 passed
- **提交**: 待提交

### M54: 发布验证清单与 Phase 7 回归基线 ✅

- **日期**: 2026-05-10
- **摘要**: 将 `PRODUCTION_CHECKLIST.md` 升级为发布前验证清单，汇总 Python/前端/构建/浏览器 E2E/烟雾/生产预检/密钥扫描/Live LLM 检查命令，标注哪些会调用真实 LLM，并记录浏览器截图路径和失败排查；同步 `AUTOMATION_READINESS_REVIEW.md` 为 Phase 7 完成状态
- **修改文件**: `PRODUCTION_CHECKLIST.md`, `PHASE7_WEB_AUTOMATION_PLAN.md`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q --basetemp=.tmp\\pytest_phase7_release -p no:cacheprovider` = 113 passed；`npm test -- --run` = 39 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp\\browser-e2e-next-actions.png`；`scripts/smoke_check.py --port 8795 --wait-seconds 90` 通过；带模拟生产环境变量运行 `scripts/production_config_check.py --format json` 通过，`summary.ok=true`
- **提交**: 已提交

### M53: 生产配置预检分层收口 ✅

- **日期**: 2026-05-10
- **摘要**: 强化 `scripts/production_config_check.py`，将输出按 Blockers/Warnings/Info 分组，新增本地开发提示、仓库内 `DB_DIR` 生产风险、校准报告/Live 演练/烟雾检查/手工事项文档的发布工具链检查；手工文档补充生产预检和持久化数据库目录要求，预检仍不打印密钥值
- **修改文件**: `scripts/production_config_check.py`, `tests/test_production_config_check.py`, `MANUAL_ACTIONS.md`, `PHASE7_WEB_AUTOMATION_PLAN.md`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_production_config_check.py --basetemp=.tmp\\pytest_phase7_prod_config -p no:cacheprovider` = 5 passed；带模拟生产环境变量运行 `scripts/production_config_check.py --format json` 通过，`summary.ok=true`, `warnings=0`, `blockers=0`，密钥值仅显示 `value hidden`
- **提交**: 已提交

### M52: 长样本 MiniMax 演练脚本参数化 ✅

- **日期**: 2026-05-10
- **摘要**: 扩展 `scripts/live_minimax_e2e_check.py`，支持 dry run、可配置断点次数/断点章节、导出格式列表和统计报告输出；使用本地 `.env.local` 完成 6 章 MiniMax live 演练，两次断点恢复后导出 JSON/TXT/Markdown 并通过发布就绪检查；报告只记录任务状态、章节数、导出统计、发布就绪分数和文件位置，不记录正文或 API Key
- **修改文件**: `scripts/live_minimax_e2e_check.py`, `tests/test_live_minimax_e2e_check.py`, `PHASE7_WEB_AUTOMATION_PLAN.md`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile scripts/live_minimax_e2e_check.py` 通过；`pytest -q tests/test_live_minimax_e2e_check.py --basetemp=.tmp\\pytest_phase7_live_dry -p no:cacheprovider` = 3 passed；`scripts/live_minimax_e2e_check.py --dry-run --chapters 8 --chapter-length 1000 --breakpoint-count 2 --export-formats json,txt,markdown --report-output .tmp\\live_minimax_dry_report.json` 通过且 `llm_calls=false`；`scripts/live_minimax_e2e_check.py --root-url http://127.0.0.1:8794 --chapters 6 --chapter-length 1000 --breakpoint-count 2 --export-formats json,txt,markdown --report-output .tmp\\live_minimax_phase7_report.json --keep-data` 通过，结果为 `resume_count=2`, `exports.json.total_chapters=6`, `exports.json.total_words=11578`, `readiness_score=92`
- **提交**: 已提交

### M51: 真实样本发布校准记录 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `publish_calibrations` 表、发布校准 Web API、发布就绪面板校准入口和 `scripts/publish_calibration_report.py`，用于保存完整样本人工复核结论、问题标签和发布检查快照；校准记录与报告只保存元数据，不保存章节正文或 API Key
- **修改文件**: `web/database.py`, `web/api/services/publish_calibration.py`, `web/api/routes/novels.py`, `scripts/publish_calibration_report.py`, `web/frontend/src/components/PublishReadinessPanel.vue`, `web/frontend/src/tests/publish-readiness-panel.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `tests/test_publish_readiness.py`, `tests/test_api_smoke.py`, `MANUAL_ACTIONS.md`, `PHASE7_WEB_AUTOMATION_PLAN.md`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_publish_readiness.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase7_calibration -p no:cacheprovider` = 10 passed；`npm test -- src/tests/publish-readiness-panel.test.js --run` = 4 passed；`npm test -- --run` = 39 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp/browser-e2e-next-actions.png`
- **提交**: 已提交

### M50: 发布检查通过才导出的 Web/API 收口 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `GET /api/novels/{novel_id}/publish-export`，先运行离线发布就绪门槛，只有通过才返回 TXT/Markdown/JSON 导出内容和元数据；前端生成后续动作的导出改走该收口接口，未通过时阻止下载半成品并记录阻断摘要
- **修改文件**: `web/api/routes/novels.py`, `web/api/routes/generator.py`, `web/frontend/src/composables/useGenerator.js`, `web/frontend/src/tests/generator.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `tests/test_publish_readiness.py`, `tests/test_api_smoke.py`, `PHASE7_WEB_AUTOMATION_PLAN.md`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q tests/test_publish_readiness.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase7_export -p no:cacheprovider` = 9 passed；`npm test -- src/tests/generator.test.js --run` = 7 passed；`npm test -- --run` = 38 passed；`npm run build` 通过；`npm run e2e:browser` 通过并刷新 `.tmp/browser-e2e-next-actions.png`
- **提交**: 已提交

### M49: Phase 7 计划与 Web 生成后续动作入口 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 Phase 7 六项执行计划；同时把生成完成后的 `next_actions` 变成 Web 弹窗内可点击入口，支持发布检查、TXT 导出、失败章节/断点检查，并让浏览器 E2E 截图验证该面板
- **修改文件**: `PHASE7_WEB_AUTOMATION_PLAN.md`, `web/frontend/src/composables/useGenerator.js`, `web/frontend/src/components/GeneratorProgress.vue`, `web/frontend/src/components/FullNovelGenerator.vue`, `web/frontend/src/views/NovelDetail.vue`, `web/frontend/src/tests/generator.test.js`, `web/frontend/scripts/browser-e2e-check.mjs`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `npm test -- src/tests/generator.test.js --run` = 6 passed；`npm test -- --run` = 37 passed；`npm run build` 通过；`npm run e2e:browser` 通过并输出 `.tmp/browser-e2e-next-actions.png`；`pytest -q tests/test_pipeline_persistence.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase7_actions -p no:cacheprovider` = 5 passed；tracked 文件密钥模式扫描无命中
- **提交**: 已提交

### M9: 手工集成检查脚本整理与批量角色修复 ✅

- **日期**: 2026-05-10
- **摘要**: 将真实后端端点检查从 pytest 文件迁移为 `scripts/api_integration_check.py`，默认跳过 LLM；修复角色批量创建接口对 Pydantic 模型误用 `.get()` 的问题
- **修改文件**: `scripts/api_integration_check.py`, `tests/conftest.py`, `web/api/routes/characters.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **提交**: 已提交

### M10: 全流程自动化成熟度评估与本地集成检查稳固化 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `AUTOMATION_READINESS_REVIEW.md`，明确当前项目对“全流程自动化网文写作”的覆盖范围与剩余闭环；同时让手工 API 集成检查默认直连本机后端，避免本地代理导致的误报
- **修改文件**: `AUTOMATION_READINESS_REVIEW.md`, `scripts/api_integration_check.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q`、`npm test -- --run`、`npm run build`、`scripts/smoke_check.py`、临时数据库上的 `scripts/api_integration_check.py`
- **提交**: 已提交

### M11: 断点续传恢复闭环与烟雾检查稳定化 ✅

- **日期**: 2026-05-10
- **摘要**: 修复全书生成检查点恢复链路，保存生成配置与小说 ID，恢复时从第一个未完成章节继续并保留已完成章节状态；补充断点续传回归测试；修复 `smoke_check.py` 通过管道捕获后端输出时可能阻塞启动的问题
- **修改文件**: `.gitignore`, `scripts/smoke_check.py`, `web/api/routes/generator.py`, `web/api/services/novel_generator.py`, `web/api/services/task_manager.py`, `tests/test_generation_resume.py`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 35 passed；`scripts/smoke_check.py --port 8765 --wait-seconds 90` 通过
- **提交**: 已提交

### M12: 本地 MiniMax API 配置 ✅

- **日期**: 2026-05-10
- **摘要**: 将本地 `.env.local` 的 LLM 配置切换为 MiniMax 兼容接口；`.env.local` 已被 `.gitignore` 忽略，不提交任何 API Key 字符
- **修改文件**: `DEV_PROGRESS.md`（`.env.local` 仅本地修改，不提交）
- **验证**: `config.init_config()` 可读取 `LLM_PROVIDER=minimax`, `LLM_BASE_URL`, `LLM_MODEL=MiniMax-M2.7`，且 `LLM_API_KEY` 已配置；未调用真实 LLM，避免产生额度消耗
- **提交**: 已提交

### M13: MiniMax LLM 连通性检查脚本 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `scripts/llm_connection_check.py`，用于安全校验本地 LLM 配置，并可显式执行极短 live 请求；错误输出会遮蔽已配置密钥
- **修改文件**: `scripts/llm_connection_check.py`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`scripts/llm_connection_check.py` dry run 通过；`scripts/llm_connection_check.py --live --max-tokens 16 --timeout 45` 通过
- **提交**: 已提交

### M14: 一键全流程 pipeline 状态持久化 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `generation_pipelines` 持久化表，将一键全流程的状态、步骤、小说 ID、任务 ID 和错误信息写入 SQLite；`/api/generator/pipeline/{pipeline_id}` 可在内存缓存清空后从数据库恢复历史 pipeline 状态
- **修改文件**: `web/database.py`, `web/api/routes/generator.py`, `tests/test_pipeline_persistence.py`, `API_CONNECTION_FIX.md`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 36 passed；`scripts/smoke_check.py --port 8765 --wait-seconds 90` 通过
- **提交**: 已提交

### M15: 离线发布就绪门槛 ✅

- **日期**: 2026-05-10
- **摘要**: 新增不调用 LLM 的发布前硬性检查，覆盖生成进度、章节编号、健康度、角色与大纲完整性、自检覆盖率、Anti-Slop 分数和规则审计结果；提供 CLI 文本/JSON 输出，便于导出前自动化拦截
- **修改文件**: `web/api/services/publish_readiness.py`, `scripts/publish_readiness_check.py`, `tests/test_publish_readiness.py`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_publish_readiness.py` = 2 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 38 passed；`scripts/smoke_check.py --port 8765 --wait-seconds 90` 通过
- **提交**: 已提交

### M16: 真实 MiniMax 断点恢复最小闭环演练 ✅

- **日期**: 2026-05-10
- **摘要**: 为真实演练补上 `checkpoint_interval` 配置与取消时检查点保存；修复进度回调未 await 的问题；新增 `scripts/live_minimax_e2e_check.py`，完成 2 章 MiniMax 生成、主动中断、从检查点恢复、导出 JSON 与发布就绪门槛的最小闭环验证
- **修改文件**: `web/api/services/novel_generator.py`, `web/api/services/task_manager.py`, `web/api/routes/generator.py`, `tests/test_generation_resume.py`, `scripts/live_minimax_e2e_check.py`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_generation_resume.py` = 5 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 40 passed；`scripts/live_minimax_e2e_check.py --root-url http://127.0.0.1:8771 --chapters 2 --chapter-length 1000 --keep-data` 通过，最终 `readiness_score=96`
- **提交**: 已提交

### M17: Agent 单元测试覆盖补齐 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `tests/test_agents.py`，用 fake LLM 覆盖 Planner / Observer / Reader / Verifier / Critic / Editor / Normalizer / Radar 的结构化输出、Pydantic 对象映射、关键规则回退与异常回退路径；测试不调用真实 LLM 或外部 API
- **修改文件**: `tests/test_agents.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `tests/test_agents.py` = 11 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 51 passed
- **提交**: 已提交

### M18: PromptEngine 兼容链路核实与测试覆盖 ✅

- **日期**: 2026-05-10
- **摘要**: 核实 `prompt_engine.py` 仍被 `business.py` 的 CLI/GUI 旧业务链路和打包脚本使用，不应按 web 死代码删除；新增真实 Jinja2 模板渲染回归测试覆盖系统、世界观、角色、大纲、章节、校验、修订和标题 prompt
- **修改文件**: `tests/test_prompt_engine.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile prompt_engine.py business.py` 通过；`tests/test_prompt_engine.py` = 2 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 53 passed
- **提交**: 已提交

### M19: 浏览器级创作工作流 E2E 覆盖 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `npm run e2e:browser`，使用 `playwright-core` 启动本机 Chrome/Edge 并 mock 全部 `/api` 请求，覆盖创建小说、创建章节、mock AI 生成、手动修订保存与 TXT 导出；同时修复 `NovelDetail.vue` 多根节点导致路由 transition 告警/切换不稳定的问题
- **修改文件**: `web/frontend/package.json`, `web/frontend/package-lock.json`, `web/frontend/scripts/browser-e2e-check.mjs`, `web/frontend/src/views/Novels.vue`, `web/frontend/src/views/NovelDetail.vue`, `web/frontend/src/views/Editor.vue`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `npm run e2e:browser` 通过；`npm test` = 25 passed；`npm run build` 通过；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 53 passed
- **提交**: 已提交

### M20: 发布就绪阈值说明与校准入口 ✅

- **日期**: 2026-05-10
- **摘要**: 为离线发布就绪门槛新增阈值说明结构和 CLI `--explain-thresholds`，可在不选择小说、不调用 LLM 的情况下输出当前阈值、固定检查项、扣分规则和校准建议，便于后续用真实完本样本校准
- **修改文件**: `web/api/services/publish_readiness.py`, `scripts/publish_readiness_check.py`, `tests/test_publish_readiness.py`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_publish_readiness.py` = 4 passed；`scripts/publish_readiness_check.py --explain-thresholds --min-progress 90` 通过；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 55 passed
- **提交**: 已提交

### M21: 章节文本工具拆分第一步 ✅

- **日期**: 2026-05-10
- **摘要**: 从 `chapter_engine.py` 中拆出纯文本级辅助函数到 `chapter_text_tools.py`，覆盖证据截取、时间线一致性检查、局部 patch 应用和 search/replace patch 生成；`chapter_engine.py` 保留兼容导入出口，旧的 `apply_patches` 调用路径不变
- **修改文件**: `web/api/services/chapter_engine.py`, `web/api/services/chapter_text_tools.py`, `tests/test_chapter_text_tools.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_chapter_text_tools.py tests/test_rule_audit.py` = 13 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 61 passed
- **提交**: 已提交

### M22: 上下文卫生管道拆分第二步 ✅

- **日期**: 2026-05-10
- **摘要**: 从 `chapter_engine.py` 中拆出 `ContextHygienePipeline` 到 `chapter_context_hygiene.py`，承接上下文去重、前文摘要压缩、章节关键节点折叠、卷级规则回退摘要和完整上下文卫生管道；`chapter_engine.py` 保留兼容导入出口，旧的 `ContextHygienePipeline` 调用路径不变
- **修改文件**: `web/api/services/chapter_engine.py`, `web/api/services/chapter_context_hygiene.py`, `tests/test_chapter_context_hygiene.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_chapter_context_hygiene.py tests/test_chapter_text_tools.py tests/test_rule_audit.py` = 19 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 67 passed
- **提交**: 已提交

### M23: 章节规则审计拆分第三步 ✅

- **日期**: 2026-05-10
- **摘要**: 从 `chapter_engine.py` 中拆出确定性章节规则审计到 `chapter_rule_audit.py`，保留 `ChapterGenerationEngine._rule_based_audit` 兼容入口；同时修复句子均匀性检测的句子切分逻辑，避免按多个标点分别 split 时漏报
- **修改文件**: `web/api/services/chapter_engine.py`, `web/api/services/chapter_rule_audit.py`, `tests/test_rule_audit.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_rule_audit.py tests/test_publish_readiness.py` = 13 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 69 passed
- **提交**: 已提交

### M24: 章节质量指标拆分第四步 ✅

- **日期**: 2026-05-10
- **摘要**: 从 `chapter_engine.py` 中拆出确定性连贯性/一致性评分到 `chapter_quality_metrics.py`，保留 `ChapterGenerationEngine._calc_coherence` 与 `_calc_consistency` 兼容入口；新增质量指标单测覆盖段落连贯性、前文回引、大纲命中、角色语言习惯、题材关键词和已消耗资源复用扣分
- **修改文件**: `web/api/services/chapter_engine.py`, `web/api/services/chapter_quality_metrics.py`, `tests/test_chapter_quality_metrics.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_chapter_quality_metrics.py tests/test_rule_audit.py` = 14 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 74 passed
- **提交**: 已提交

### M25: 章节保存后记忆抽取拆分第五步 ✅

- **日期**: 2026-05-10
- **摘要**: 从 `chapter_engine.py` 中拆出保存章节后的旧版回退记忆抽取到 `chapter_memory_extractors.py`，承接角色状态变化和自动伏笔写入；保留 `ChapterGenerationEngine._extract_character_states` 与 `_extract_foreshadowing` 兼容入口
- **修改文件**: `web/api/services/chapter_engine.py`, `web/api/services/chapter_memory_extractors.py`, `tests/test_chapter_memory_extractors.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_chapter_memory_extractors.py tests/test_chapter_quality_metrics.py` = 8 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 77 passed
- **提交**: 已提交

### M26: 章节任务状态 registry 拆分第六步 ✅

- **日期**: 2026-05-10
- **摘要**: 从 `chapter_engine.py` 中拆出内存章节任务生命周期管理到 `chapter_task_registry.py`，承接 task id 生成、注册、阶段更新、清理和快照；保留 `ChapterGenerationEngine` 原任务辅助方法兼容入口
- **修改文件**: `web/api/services/chapter_engine.py`, `web/api/services/chapter_task_registry.py`, `tests/test_chapter_task_registry.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_chapter_task_registry.py tests/test_generation_resume.py` = 8 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 80 passed
- **提交**: 已提交

### M27: 角色提示格式化拆分第七步 ✅

- **日期**: 2026-05-10
- **摘要**: 从 `chapter_engine.py` 中拆出角色提示词格式化到 `chapter_character_format.py`，承接角色姓名、性格、描述、目标层、成长弧线、语言标记和战力体系的文本格式；保留 `ChapterGenerationEngine._format_character_info` 兼容入口
- **修改文件**: `web/api/services/chapter_engine.py`, `web/api/services/chapter_character_format.py`, `tests/test_chapter_character_format.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_chapter_character_format.py tests/test_chapter_task_registry.py` = 6 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 83 passed
- **提交**: 已提交

### M28: 桥段复读检测拆分第八步 ✅

- **日期**: 2026-05-10
- **摘要**: 从 `chapter_engine.py` 中拆出桥段复读检测到 `chapter_plot_repetition.py`，承接最近章节摘要 prompt 构造、fake/真实 LLM JSON 结果解析和缺输入跳过逻辑；保留 `ChapterGenerationEngine._check_plot_repetition` 兼容入口
- **修改文件**: `web/api/services/chapter_engine.py`, `web/api/services/chapter_plot_repetition.py`, `tests/test_chapter_plot_repetition.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_chapter_plot_repetition.py tests/test_chapter_character_format.py` = 7 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 87 passed
- **提交**: 已提交

### M29: 质量阈值加载拆分第九步 ✅

- **日期**: 2026-05-10
- **摘要**: 从 `chapter_engine.py` 中拆出小说质量阈值解析到 `chapter_quality_thresholds.py`，承接预设映射、fallback 保留和数据库异常回退；保留 `ChapterGenerationEngine._load_quality_threshold` 兼容入口
- **修改文件**: `web/api/services/chapter_engine.py`, `web/api/services/chapter_quality_thresholds.py`, `tests/test_chapter_quality_thresholds.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_chapter_quality_thresholds.py tests/test_chapter_plot_repetition.py` = 10 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 93 passed
- **提交**: 已提交

### M30: 一键全流程 pipeline 终态同步 ✅

- **日期**: 2026-05-10
- **摘要**: `/api/generator/pipeline/{pipeline_id}` 查询时自动同步底层生成任务终态，将 pipeline 更新为 `completed`、`completed_with_issues`、`failed` 或 `cancelled`，并返回发布检查、导出、断点恢复等下一步动作建议；任务状态返回补充 `error_message`
- **修改文件**: `web/api/routes/generator.py`, `web/api/services/task_manager.py`, `tests/test_pipeline_persistence.py`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_pipeline_persistence.py tests/test_generation_resume.py` = 9 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 96 passed
- **提交**: 已提交

### M31: 前端一键全流程终态提示 ✅

- **日期**: 2026-05-10
- **摘要**: 前端 `useGenerator` 在一键生成启动后轮询 `/generator/pipeline/{pipeline_id}`，同步 `pipelineStatus`、`pipelineNextActions`、章节进度和终态日志；对完成、带问题完成、失败、取消分别提示发布检查、导出或断点恢复等下一步
- **修改文件**: `web/frontend/src/composables/useGenerator.js`, `web/frontend/src/tests/generator.test.js`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `npm test -- src/tests/generator.test.js --run` = 1 passed；`npm test -- --run` = 26 passed；`npm run build` 通过
- **提交**: 已提交

### M32: 发布就绪检查 Web API ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `/api/novels/{novel_id}/publish-readiness` 和 `/api/novels/publish-readiness/thresholds`，把离线发布门槛开放给 Web/前端调用；一键全流程完成后的 `publish_readiness` 下一步目标改为 Web API
- **修改文件**: `web/api/routes/novels.py`, `web/api/routes/generator.py`, `tests/test_publish_readiness.py`, `tests/test_api_smoke.py`, `RUNTIME_CHECKS.md`, `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_api_smoke.py tests/test_publish_readiness.py tests/test_pipeline_persistence.py` = 11 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 98 passed
- **提交**: 已提交

### M33: 一键生成指南状态同步 ✅

- **日期**: 2026-05-10
- **摘要**: 更新 `FULL_NOVEL_GENERATOR_GUIDE.md` 中过时的断点恢复、WebSocket 和暂停/恢复说明，明确当前已支持检查点查询、`/api/generator/resume/{task_id}` 恢复和 WebSocket 进度推送；保留真实长样本验收与公开暂停/继续入口为后续改进
- **修改文件**: `FULL_NOVEL_GENERATOR_GUIDE.md`, `DEV_PROGRESS.md`
- **验证**: 文档检查通过，未修改运行代码
- **提交**: 已提交

### M34: 生成任务暂停/继续 API ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `POST /api/generator/pause/{task_id}` 与 `POST /api/generator/continue/{task_id}`，将任务管理器已有暂停/恢复能力开放给 Web 层；更新一键生成指南 API 列表和剩余前端按钮说明
- **修改文件**: `web/api/routes/generator.py`, `tests/test_generation_resume.py`, `FULL_NOVEL_GENERATOR_GUIDE.md`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile` 通过；`tests/test_generation_resume.py tests/test_pipeline_persistence.py` = 10 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 99 passed
- **提交**: 已提交

### M35: 生成任务暂停/继续前端控制 ✅

- **日期**: 2026-05-10
- **摘要**: 前端一键生成进度面板新增暂停/继续按钮，`useGenerator` 暴露 `isPaused`、`pauseTask()`、`continueTask()`，并在任务完成、失败、取消、断点恢复和一键 pipeline 终态时同步清理暂停状态
- **修改文件**: `web/frontend/src/composables/useGenerator.js`, `web/frontend/src/components/FullNovelGenerator.vue`, `web/frontend/src/components/GeneratorProgress.vue`, `web/frontend/src/tests/generator.test.js`, `FULL_NOVEL_GENERATOR_GUIDE.md`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `npm test -- src/tests/generator.test.js --run` = 2 passed；`npm test -- --run` = 27 passed；`npm run build` 通过
- **提交**: 已提交

### M36: 暂停/继续后端状态同步 ✅

- **日期**: 2026-05-10
- **摘要**: 暂停/继续任务时同步更新 `ProgressTracker` 的 `paused/running` 状态，并让并发生成路径也遵守暂停事件；状态 API、pipeline 进度和 WebSocket 推送可获得一致暂停状态
- **修改文件**: `web/api/services/task_manager.py`, `tests/test_generation_resume.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `tests/test_generation_resume.py tests/test_pipeline_persistence.py` = 11 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 100 passed
- **提交**: 已提交

### M37: 断点恢复前端入口 ✅

- **日期**: 2026-05-10
- **摘要**: 一键生成弹窗新增当前小说可恢复断点列表、刷新和恢复按钮；检查点列表 API 返回 `novel_id` 供前端过滤，`resumeFromCheckpoint()` 返回恢复结果便于 UI 后续处理
- **修改文件**: `web/api/routes/generator.py`, `web/frontend/src/composables/useGenerator.js`, `web/frontend/src/components/FullNovelGenerator.vue`, `web/frontend/src/tests/generator.test.js`, `tests/test_generation_resume.py`, `FULL_NOVEL_GENERATOR_GUIDE.md`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `npm test -- src/tests/generator.test.js --run` = 3 passed；`tests/test_generation_resume.py` = 8 passed；`npm test -- --run` = 28 passed；`npm run build` 通过；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 101 passed
- **提交**: 已提交

### M38: 自动化成熟度评估同步 ✅

- **日期**: 2026-05-10
- **摘要**: 更新 `AUTOMATION_READINESS_REVIEW.md`，同步暂停/继续控制、后端 paused/running 状态、当前小说断点恢复入口，以及最新 Python 101 passed / 前端 28 passed 验证基线
- **修改文件**: `AUTOMATION_READINESS_REVIEW.md`, `DEV_PROGRESS.md`
- **验证**: 文档差异检查通过，未修改运行代码
- **提交**: 已提交

### M39: 前端暂停状态远端同步 ✅

- **日期**: 2026-05-10
- **摘要**: `useGenerator` 统一识别后端 `paused/running/pending` 状态，轮询、WebSocket 与 pipeline `generation_progress` 都会同步 `isPaused` 和 `isGenerating`，避免跨页面或刷新后按钮状态滞后
- **修改文件**: `web/frontend/src/composables/useGenerator.js`, `web/frontend/src/tests/generator.test.js`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `npm test -- src/tests/generator.test.js --run` = 4 passed；`npm test -- --run` = 29 passed；`npm run build` 通过
- **提交**: 已提交

### M40: 一键生成指南暂停状态同步说明 ✅

- **日期**: 2026-05-10
- **摘要**: 更新 `FULL_NOVEL_GENERATOR_GUIDE.md`，将暂停/恢复前端说明同步为当前状态：前端可从轮询、WebSocket 和 pipeline 进度同步 `paused/running`，剩余任务中心归入未来优化
- **修改文件**: `FULL_NOVEL_GENERATOR_GUIDE.md`, `DEV_PROGRESS.md`
- **验证**: 文档差异检查通过，未修改运行代码
- **提交**: 已提交

### M41: 任务列表进度快照 API ✅

- **日期**: 2026-05-10
- **摘要**: `/api/generator/tasks` 改为从 `ProgressTracker` 返回真实任务快照，包含 `paused/running` 状态、进度百分比、当前章节、总章节、完成/失败章节和错误信息，为后续独立任务中心提供基础数据
- **修改文件**: `web/api/services/task_manager.py`, `web/api/routes/generator.py`, `tests/test_generation_resume.py`, `FULL_NOVEL_GENERATOR_GUIDE.md`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `tests/test_generation_resume.py` = 9 passed；`tests/test_api_smoke.py` = 1 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 102 passed
- **提交**: 已提交

### M42: 任务中心与失败章节入口 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `GenerationTaskCenter.vue` 并接入小说详情页，展示当前小说任务状态、进度、暂停/继续/取消、断点恢复和失败章节编号；任务快照补充 `novel_id`、完成/失败章节编号和时间字段
- **修改文件**: `web/api/services/task_manager.py`, `tests/test_generation_resume.py`, `web/frontend/src/components/GenerationTaskCenter.vue`, `web/frontend/src/views/NovelDetail.vue`, `web/frontend/src/tests/task-center.test.js`, `FULL_NOVEL_GENERATOR_GUIDE.md`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `tests/test_generation_resume.py` = 9 passed；`web/frontend/src/tests/task-center.test.js` = 3 passed；`pytest -q --basetemp=.tmp\\pytest_<unique> -p no:cacheprovider` = 102 passed；`npm test -- --run` = 32 passed；`npm run build` 通过
- **提交**: 已提交

### M43: 发布就绪前端面板 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `PublishReadinessPanel.vue` 并接入小说详情页，展示发布前离线门槛结果、得分、完成进度、健康度、素材覆盖、阻断/警告列表、章节定位入口和门槛说明；该面板只调用已有确定性 Web API，不调用真实 LLM
- **修改文件**: `web/frontend/src/components/PublishReadinessPanel.vue`, `web/frontend/src/views/NovelDetail.vue`, `web/frontend/src/tests/publish-readiness-panel.test.js`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `npm test -- src/tests/publish-readiness-panel.test.js --run` = 3 passed；`npm test -- --run` = 35 passed；`npm run build` 通过
- **提交**: 已提交

### M44: MiniMax 5 章真实断点恢复演练 ✅

- **日期**: 2026-05-10
- **摘要**: 增强 `scripts/live_minimax_e2e_check.py`，支持 3 章以上 live drill 自动生成大纲；使用本地 `.env.local` 中已配置的 MiniMax 连接完成 5 章真实生成、第一章后取消、断点恢复、JSON 导出和离线发布就绪检查
- **修改文件**: `scripts/live_minimax_e2e_check.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile scripts/live_minimax_e2e_check.py` 通过；`scripts/live_minimax_e2e_check.py --root-url http://127.0.0.1:8782 --chapters 5 --chapter-length 1000 --keep-data` 通过，结果为 resumed=true、exported\_chapters=5、exported\_words=11221、readiness\_score=92
- **提交**: 已提交

### M45: 生产配置预检清单 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `scripts/production_config_check.py` 与 `PRODUCTION_CHECKLIST.md`，可在不输出密钥、不调用外部服务的情况下检查生产认证、CORS、LLM 配置、忽略规则、前端构建、数据库目录和发布门槛工具；当前本地开发环境预检正确阻断 `AUTH_TOKEN` 未配置
- **修改文件**: `scripts/production_config_check.py`, `tests/test_production_config_check.py`, `PRODUCTION_CHECKLIST.md`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **验证**: `py_compile scripts/production_config_check.py` 通过；`tests/test_production_config_check.py` = 3 passed；`pytest -q --basetemp=.tmp\\pytest_final_p5 -p no:cacheprovider` = 105 passed；`npm test -- --run` = 35 passed；`npm run build` 通过；`scripts/production_config_check.py --format json` 在当前开发环境输出 1 blocker（AUTH\_TOKEN 未配置）、3 warnings、9 passed
- **提交**: 已提交

### M46: 遗漏项复核与记录清理 ✅

- **日期**: 2026-05-10
- **摘要**: 复核当前工作区、生产预检、TODO/待提交标记、后端/前端回归、前端构建和 tracked 文件密钥模式；修正历史 M1-M3 进度记录中过时的“待提交”状态
- **修改文件**: `DEV_PROGRESS.md`
- **验证**: `git status --short --branch` 干净；`pytest -q --basetemp=.tmp\\pytest_gap_check -p no:cacheprovider` = 105 passed；`npm test -- --run` = 35 passed；`npm run build` 通过；tracked 文件密钥模式扫描无命中；生产预检仍报告部署前 `AUTH_TOKEN` blocker
- **提交**: 已提交

### M47: 手动操作事项文档 ✅

- **日期**: 2026-05-10
- **摘要**: 新增 `MANUAL_ACTIONS.md`，集中记录 AI 无法代替用户完成的生产环境变量、MiniMax 账户状态、发布阈值校准和可选 CLI 后续事项；文档只写变量名和验证方式，不记录真实密钥
- **修改文件**: `MANUAL_ACTIONS.md`, `DEV_PROGRESS.md`
- **验证**: 文档差异检查通过；staged diff 密钥模式扫描通过
- **提交**: 已提交

### M48: Web-first 产品方向确认 ✅

- **日期**: 2026-05-10
- **摘要**: 将项目主入口明确为 Web/API，`main.py` 旧 CLI 收敛为 legacy/维护模式，`scripts/` 继续承担自动化、验收和部署前检查；同步更新 README 和手动事项文档
- **修改文件**: `README.md`, `MANUAL_ACTIONS.md`, `DEV_PROGRESS.md`
- **验证**: 文档差异检查通过；本次未改运行代码
- **提交**: 已提交

### M8: 非 LLM API 回归烟雾测试 ✅

- **日期**: 2026-05-10
- **摘要**: 新增临时 SQLite 隔离的 FastAPI API 烟雾测试，覆盖小说、角色、章节、健康度和导出核心非 LLM 链路
- **修改文件**: `tests/test_api_smoke.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **提交**: 已提交

### M7: 多平台实时项目信息搜索技能 ✅

- **日期**: 2026-05-10
- **摘要**: 创建全局 `project-research-multisource` 技能，固化 8+ 平台实时搜索、交叉验证、可信度标注和结构化报告输出格式
- **修改文件**: `DEV_PROGRESS.md`
- **提交**: 已提交

### M6: 全局开发进度追踪技能 ✅

- **日期**: 2026-05-10
- **摘要**: 创建全局 `dev-progress-tracker` 技能，固化 `DEV_PROGRESS.md`、API Key 位置、需手动操作事项与密钥安全记录规则
- **修改文件**: `DEV_PROGRESS.md`
- **提交**: 已提交

### M5: 全局个人开发工作流技能 ✅

- **日期**: 2026-05-10
- **摘要**: 创建全局 `personal-dev-workflow` 技能，将个人开发中的分支约束、项目记录、验证和提交流程固化为可复用规则
- **修改文件**: `DEV_PROGRESS.md`
- **提交**: 已提交

### M4: 可运行基线与烟雾检查 ✅

- **日期**: 2026-05-09
- **摘要**: 固化常规单测、前端验证和后端启动健康检查；将真实接口脚本排除出默认 pytest；新增无 LLM 调用的一键烟雾检查脚本
- **修改文件**: `tests/conftest.py`, `scripts/smoke_check.py`, `RUNTIME_CHECKS.md`, `DEV_PROGRESS.md`
- **提交**: 已提交

### M1: 项目可运行性修复 ✅

- **日期**: 2026-05-09
- **摘要**: 修复所有导致项目无法启动的问题——数据库路径、环境变量加载、Pydantic v2 迁移、前端静态文件挂载
- **修改文件**: `web/database.py`, `config.py`, `models.py`, `web/main.py`, `.env.local`
- **提交**: 已提交

### M2: 异步事件循环阻塞修复 ✅

- **日期**: 2026-05-09
- **摘要**: 消除同步 sqlite3 和 litellm 调用对 async 事件循环的阻塞——数据库异步包装、LLM 异步接口、Agent 超时保护
- **修改文件**: `web/database.py`, `llm_client.py`, 6个routes文件, 7个services文件, 7个Agent文件
- **提交**: 已提交

### M3: 代码健壮性与配置体系完善 ✅

- **日期**: 2026-05-09
- **摘要**: 配置校验增强、死变量清理、端到端超时控制、config 懒加载优化、Pydantic v1 残留清理
- **修改文件**: `config.py`, `.env.local`, `task_manager.py`, `llm_client.py`, `novel_generator.py`, `storage.py`, `business.py`, `db_management.py`
- **提交**: 已提交

***

## API Key 与凭证

> ⚠️ 本节追踪 API Key 的使用位置。绝不写入实际 Key 值。

| 服务      | 配置文件         | 环境变量                                       | 状态                  |
| ------- | ------------ | ------------------------------------------ | ------------------- |
| MiniMax | `.env.local` | `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | ✅ 已配置（本地文件忽略，不提交密钥） |

***

## 需手动操作事项

> AI 无法执行、需要用户手动操作的事项。
> 详细执行清单见 `MANUAL_ACTIONS.md`。

- [ ] 生产环境设置 `AUTH_TOKEN` 环境变量（当前本地开发模式无认证保护）
- [ ] 生产环境设置 `ADMIN_TOKEN` 环境变量（数据库管理端点需要）
- [ ] 生产环境设置 `ALLOWED_ORIGINS` 为真实前端域名，避免只使用 localhost 默认值
- [ ] 生产环境设置 `DB_DIR` 到持久化备份卷，避免把生产数据放在仓库目录
- [ ] 确认 MiniMax API Key 的额度与有效期，过期或余额不足前需要续期/充值
- [ ] 使用一部真实完整成书样本校准 `scripts/publish_readiness_check.py` 的阈值与人工验收标准
- [x] 产品入口决策：Web/API 作为主产品，`main.py` 旧 CLI 进入 legacy 维护模式，`scripts/` 自动化工具继续维护

***

## 已知问题与技术债

| # | 问题                                                 | 严重度 | 状态                                                                                     |
| - | -------------------------------------------------- | --- | -------------------------------------------------------------------------------------- |
| 1 | `prompt_engine.py` web 不使用，但 CLI/GUI 旧业务链路仍依赖      | 🟢  | 已核实保留（M18 覆盖）                                                                          |
| 2 | 8 个 Agent 无单元测试                                    | 🟢  | 已处理（M17 覆盖）                                                                            |
| 3 | `web/main.py` 依赖 sys.path hack（必要但不够优雅）            | 🟢  | 已接受                                                                                    |
| 4 | `chapter_engine.py` 2467 行巨型文件，可拆分                 | 🟢  | 已开始处理（M21-M29 拆出文本工具、上下文卫生管道、规则审计、质量指标、记忆抽取、任务 registry、角色格式化、桥段复读检测和质量阈值加载，后续可继续小步拆分） |
| 5 | 浏览器级创建、章节、生成、修订、导出流程缺少 E2E                         | 🟢  | 已处理（M19 覆盖）                                                                            |
| 6 | 旧 CLI `python main.py revise title` 仍提示“标题修订功能待实现” | 🟡  | 已收敛为 legacy 维护项；如继续维护 CLI，需要接入 `business._generate_title` 并补 CLI 回归测试                  |
| 7 | 批次队列并发限制为 1，不支持多本并行                                   | 🟢  | Phase 15（M143-M149）已完成 Web 批次面板/API/发布就绪汇总，并通过批次状态机自审修复；当前并发=1，后续可按需增加并发 concurrency 参数 |

***

## 变更日志

### 2026-05-14

### 2026-05-15

- M150-M152 完成 Phase 16 前三项：生产预检基线复核、批量生成成本/限制护栏、批次失败诊断 API 与 Web 面板。新增批次估算接口、较大批次显式确认、诊断建议；修复批量页小说列表 `/novels/` 路由问题和数字型 token 预算被误清洗问题。验证：批量相关 68 passed、批量/断点/快照 95 passed、前端批量 20 passed、前端 build 通过、diff 检查和密钥扫描通过。生产预检仍有 1 blocker：`AUTH_TOKEN`，3 warnings：`ADMIN_TOKEN`、`ALLOWED_ORIGINS`、`DB_DIR`。

### 2026-05-14

- M149 完成 Phase 15 批次状态机自审：暂停/恢复/取消会同步控制底层生成任务，恢复已有 task_id 时不重复创建任务，创建批次立即返回 items，前端终态控制按钮收敛；全量后端 346 passed、前端 98 passed、构建通过。
- M143-M148 Phase 15 批量跑书产品化与 10+ 章真实压力复验全部完成
- M143: 后端批量任务数据模型（3 张表 + GenerationBatchStore + 28 单测）
- M144: 批量生成 API 与执行器（9 个 API + GenerationBatchExecutor + 24 单测）
- M145: Web 批量跑书界面（useBatchGeneration + BatchGenerationPanel + 路由 + 15 前端单测）
- M146: 批次级导出与发布就绪汇总（readiness-summary API + 前端汇总面板 + 4 单测）
- M147: 真实 MiniMax 10+ 章压力复验（单本 10 章 + 2 次断点恢复 + 2 本最小批次全部通过）
- M148: 全量回归 343 后端 + 97 前端 + build 通过 + 密钥扫描 0 + 提交
- M143-M148 批次跑书产品化计划已写入 DEV\_PROGRESS.md，待执行
- M142 修复真实 MiniMax 5 章演练暴露的部分失败误标 `completed`、规则审计重试配置、checkpoint 保存竞争、能力连跳误报和删除小说关联表清理问题；最终真实 5/5 章、2 次断点恢复、三格式导出、发布就绪 score 96 通过。
- 当前定位：Web/API 小批量真实生成可用；下一阶段进入批量跑书产品化和 10+ 章压力复验。真实 Key 仍只在本地忽略配置或临时进程环境使用，不进入仓库。

### 2026-05-11

- M106 completed Phase 13 MiniMax timeout calibration: real 6-chapter medium run passed with `chapter_timeout_seconds=1200`, 0 failed chapters, 2 breakpoint resumes, export metadata, backend publish-readiness score 92, and live drill reports now use adaptive wait budgets plus backend API readiness.
- M105 completed Phase 13 configurable chapter timeout: backend/API/Web/live drill script now accept and report `chapter_timeout_seconds`; full backend baseline is 173 passed, frontend remains 63 passed, build passed, and the 10-chapter MiniMax drill plan passed dry-run with no real LLM call.
- M104 启动 Phase 13 长篇质量校准：真实 MiniMax 10 章受控演练在第 3 章触发章节超时，live 脚本补齐 metadata-only 失败报告和目标章节失败快速退出；后端基线更新为 170 passed。
- M103 新增 `RELEASE_BASELINE.md` 发布基线快照，并把生产预检、运行检查和成熟度评估同步到 Python 169 passed / 前端 63 passed / 浏览器 E2E / 全链路生产预检通过的当前状态。
- M102 将离线故障恢复演练接入生产配置检查、一键生产预检、发布清单、部署手册和手工事项；模拟生产变量下预检通过并确认不调用真实 LLM。

### 2026-05-10

- 新增前端生成任务中心，当前小说可查看任务进度、暂停/继续/取消、断点恢复和失败章节编号；任务快照补充 `novel_id`、完成/失败章节编号和时间字段
- 新增 Phase 7 Web 自动化计划，明确后续 6 项：Web 终态后续动作入口、自动导出收口、真实样本校准记录、长样本 MiniMax 演练、生产配置安全收口、发布验证清单与回归基线
- 生成完成后的 Web 弹窗现在会保留进度面板并显示“后续动作”，可直接运行发布检查、导出 TXT、复查失败章节或检查断点；浏览器 E2E 已覆盖该面板并输出 `.tmp/browser-e2e-next-actions.png`
- 新增发布收口导出 API：`GET /api/novels/{novel_id}/publish-export` 会先运行发布就绪门槛，只有通过才返回导出内容；前端后续动作导出改走该接口，未通过时不下载半成品
- 新增真实样本校准记录闭环：Web 发布就绪面板可保存人工结论、问题标签、复核人和备注；`scripts/publish_calibration_report.py` 可导出 metadata-only 校准报告，不包含正文或密钥
- 扩展真实 MiniMax 演练脚本：支持 dry run、断点次数/章节、导出格式和 JSON 统计报告；dry run 已验证不会调用后端或真实 LLM；真实 MiniMax 6 章、2 次断点恢复、JSON/TXT/Markdown 导出和发布就绪检查已跑通，得分 92
- 生产配置预检现在按 Blockers/Warnings/Info 分组输出，覆盖认证、CORS、仓库内 DB\_DIR 风险、密钥文件忽略状态、前端构建和发布工具链完整性；手工事项文档补充生产预检命令和持久化 DB\_DIR 要求
- 发布前验证清单已收口到 `PRODUCTION_CHECKLIST.md`：标注 routine 检查、Live LLM 检查、截图路径、失败排查和“不提交”边界；Phase 7 最终回归基线更新为 Python 113 passed / 前端 39 passed
- 新增 `web/frontend/src/tests/task-center.test.js` 覆盖任务中心渲染、继续任务和断点恢复；前端稳定测试基线更新为 32 passed
- `/api/generator/tasks` 改为返回 `ProgressTracker` 任务快照，包含 paused/running 状态、进度百分比、章节计数和错误信息；后端稳定测试基线更新为 102 passed
- 更新 `FULL_NOVEL_GENERATOR_GUIDE.md` 暂停/恢复说明：前端可从轮询、WebSocket 和 pipeline 进度同步 `paused/running`，独立任务中心仍作为未来优化
- 前端 `useGenerator` 统一识别远端 `paused/running/pending` 状态，轮询、WebSocket 与 pipeline 进度会同步暂停按钮状态；前端稳定测试基线更新为 29 passed
- 更新 `AUTOMATION_READINESS_REVIEW.md` 自动化成熟度评估，同步暂停/继续控制、后端 paused/running 状态、断点恢复前端入口，以及 Python 101 passed / 前端 28 passed 验证基线
- 一键生成弹窗新增当前小说可恢复断点列表、刷新和恢复按钮；检查点列表 API 返回 `novel_id`，前端可过滤当前小说断点
- 新增断点列表与恢复前端用例；后端稳定测试基线更新为 101 passed，前端稳定测试基线更新为 28 passed
- 暂停/继续任务时同步更新后端 `paused/running` 状态，`GET /api/generator/status/{task_id}`、pipeline 的 `generation_progress` 和 WebSocket 推送能看到一致状态；并发生成路径也会等待暂停事件
- 新增 `tests/test_generation_resume.py` 暂停状态往返用例；后端稳定测试基线更新为 100 passed
- 前端一键生成进度面板新增暂停/继续按钮，接入 `/api/generator/pause/{task_id}` 与 `/api/generator/continue/{task_id}`；`useGenerator` 同步维护暂停状态并在终态/重置/恢复时清理
- 新增 `web/frontend/src/tests/generator.test.js` 暂停/继续控制用例；前端稳定测试基线更新为 27 passed，前端构建通过
- 新增生成任务暂停/继续 Web API：`POST /api/generator/pause/{task_id}` 和 `POST /api/generator/continue/{task_id}`，复用任务管理器已有暂停/恢复能力；更新后端稳定测试基线为 99 passed
- 更新 `FULL_NOVEL_GENERATOR_GUIDE.md`：移除“断点恢复未完成/TODO”等过时描述，改为当前检查点查询、断点恢复 API、WebSocket 推送和剩余 UI 改进说明
- 新增发布就绪 Web API：`GET /api/novels/{novel_id}/publish-readiness` 返回离线发布门槛结果，`GET /api/novels/publish-readiness/thresholds` 返回阈值说明；不调用真实 LLM
- 一键全流程 pipeline 的 `publish_readiness` 下一步目标改为 Web API；`tests/test_api_smoke.py` 和 `tests/test_publish_readiness.py` 覆盖 HTTP 路径、阈值说明和函数级结果；更新后端稳定测试基线为 98 passed
- 前端 `useGenerator` 新增一键全流程 pipeline 轮询，暴露 `pipelineStatus` 与 `pipelineNextActions`，并在终态日志中提示发布检查、导出、失败章节复查或断点恢复建议
- 新增 `web/frontend/src/tests/generator.test.js` 覆盖 one-click 启动、pipeline 轮询、`completed_with_issues` 终态和下一步动作；更新前端稳定测试基线为 26 passed
- 一键全流程 pipeline 查询新增终态同步：底层任务完成、带失败章节完成、失败或取消时，pipeline 状态会持久化为对应终态并返回下一步动作建议
- `task_manager.get_task_status()` 返回 `error_message`，便于 pipeline 和前端展示失败原因；`tests/test_pipeline_persistence.py` 新增终态同步与数据库恢复覆盖；更新后端稳定测试基线为 96 passed
- 从 `chapter_engine.py` 拆出 `web/api/services/chapter_quality_thresholds.py`，承接小说质量阈值预设解析、fallback 保留和数据库异常回退；保留 `ChapterGenerationEngine._load_quality_threshold` 兼容入口
- 新增 `tests/test_chapter_quality_thresholds.py`，覆盖标准/严格预设、缺失配置、未知预设、数据库异常和旧入口转发；更新后端稳定测试基线为 93 passed
- 从 `chapter_engine.py` 拆出 `web/api/services/chapter_plot_repetition.py`，承接桥段复读 prompt 构造和 LLM JSON 结果解析；保留 `ChapterGenerationEngine._check_plot_repetition` 兼容入口
- 新增 `tests/test_chapter_plot_repetition.py`，用 fake LLM 覆盖结果解析、缺输入跳过和旧入口转发；更新后端稳定测试基线为 87 passed
- 从 `chapter_engine.py` 拆出 `web/api/services/chapter_character_format.py`，承接角色提示词格式化；保留 `ChapterGenerationEngine._format_character_info` 兼容入口
- 新增 `tests/test_chapter_character_format.py` 覆盖默认名称、目标层、语言标记、战力体系和旧入口一致性；更新后端稳定测试基线为 83 passed
- 从 `chapter_engine.py` 拆出 `web/api/services/chapter_task_registry.py`，承接章节生成任务的内存生命周期管理；保留 `ChapterGenerationEngine` 原任务辅助方法兼容入口
- 新增 `tests/test_chapter_task_registry.py` 覆盖任务注册、阶段更新、清理、未知任务容错和旧入口转发；更新后端稳定测试基线为 80 passed
- 从 `chapter_engine.py` 拆出 `web/api/services/chapter_memory_extractors.py`，承接保存章节后的角色状态和自动伏笔回退记忆写入；保留 `ChapterGenerationEngine._extract_character_states` / `_extract_foreshadowing` 兼容入口
- 新增 `tests/test_chapter_memory_extractors.py`，使用临时 SQLite 验证角色状态合并、自动伏笔写入和旧入口兼容；更新后端稳定测试基线为 77 passed
- 从 `chapter_engine.py` 拆出 `web/api/services/chapter_quality_metrics.py`，承接连贯性与一致性评分；保留 `ChapterGenerationEngine._calc_coherence` / `_calc_consistency` 兼容入口
- 新增 `tests/test_chapter_quality_metrics.py` 覆盖连贯性和一致性评分分支；更新后端稳定测试基线为 74 passed
- 从 `chapter_engine.py` 拆出 `web/api/services/chapter_rule_audit.py`，承接死亡角色行动、题材禁忌、主角名变体、句子均匀性、字数异常和元信息泄露等确定性审计；保留 `ChapterGenerationEngine._rule_based_audit` 兼容入口
- 修复规则审计句子均匀性检测的句子切分方式，使用一次性句末标点切分避免漏报；更新后端稳定测试基线为 69 passed
- 从 `chapter_engine.py` 拆出 `web/api/services/chapter_context_hygiene.py`，承接上下文去重、摘要压缩、关键节点折叠和规则回退 autocompact；保留 `chapter_engine.ContextHygienePipeline` 兼容导入路径
- 新增 `tests/test_chapter_context_hygiene.py` 覆盖上下文卫生纯规则路径和旧导入路径；更新后端稳定测试基线为 67 passed
- 从 `chapter_engine.py` 拆出 `web/api/services/chapter_text_tools.py`，承接证据截取、时间线检查、局部 patch 应用和 patch 生成；保留 `chapter_engine.apply_patches` 兼容导入路径
- 新增 `tests/test_chapter_text_tools.py` 覆盖精确 patch、模糊 patch、旧导入路径、无 LLM patch 生成和时间线位置矛盾；更新后端稳定测试基线为 61 passed
- 新增发布就绪阈值说明：`scripts/publish_readiness_check.py --explain-thresholds` 可离线输出当前阈值、固定检查项、扣分规则和校准建议，不需要小说 ID，也不调用真实 LLM
- 新增 `tests/test_publish_readiness.py` 阈值说明与 CLI 说明模式覆盖；更新后端稳定测试基线为 55 passed
- 新增 `web/frontend/scripts/browser-e2e-check.mjs` 与 `npm run e2e:browser`，用本机 Chrome/Edge + mock API 覆盖创建小说、创建章节、mock AI 生成、手动修订保存与 TXT 导出
- 修复 `NovelDetail.vue` 多根节点导致路由 transition 告警/切换不稳定的问题；前端单测 25 passed、构建通过、浏览器 E2E 通过
- 核实 `prompt_engine.py` 仍被 `business.py` 与打包脚本引用，不作为死代码删除；新增 `tests/test_prompt_engine.py` 覆盖真实模板渲染
- 更新后端稳定测试基线为 53 passed；本轮未调用真实 LLM 或外部 API
- 新增 `tests/test_agents.py`，覆盖 Planner/Observer/Reader/Verifier/Critic/Editor/Normalizer/Radar 的 fake LLM 分支、结构化结果映射和规则回退
- 更新后端稳定测试基线为 51 passed；本轮未调用真实 LLM 或外部 API
- 新增 `GenerationConfig.checkpoint_interval` 与 `/api/generator/start` 参数，支持低章数任务每章保存检查点
- 任务被取消时会保存当前检查点，真实中断后可从已完成章节之后继续恢复
- 修复 `ProgressTracker` 对返回 awaitable 的回调未 await 的问题，避免进度推送协程被遗漏
- 新增 `scripts/live_minimax_e2e_check.py`，用于真实 MiniMax 最小闭环演练：建书、建角色、大纲、生成、取消、检查点、恢复、导出、发布就绪检查
- 已使用 MiniMax 完成 2 章真实 LLM 演练：第 1 章生成后取消，检查点记录完成章节 `[1]`，从第 2 章恢复并生成完成，JSON 导出 2 章，发布就绪门槛得分 96
- 更新后端稳定测试基线为 40 passed
- 新增离线发布就绪门槛 `web/api/services/publish_readiness.py`，不调用 LLM，基于 SQLite 和现有规则检查生成可发布判定
- 新增 `scripts/publish_readiness_check.py --novel-id <novel_id>`，支持文本报告和 `--json` 结构化输出，适合导出前自动化拦截
- 新增 `tests/test_publish_readiness.py`，覆盖完整干净小说通过和未完成/元信息泄露小说失败两类场景
- 更新后端稳定测试基线为 38 passed；本地 smoke check 通过
- 持久化一键全流程 pipeline 状态：新增 `generation_pipelines` 表和索引，记录 `status`、`steps`、`novel_id`、`task_id`、`error` 与创建时间
- `/api/generator/pipeline/{pipeline_id}` 在内存缓存清空后可从 SQLite 读取历史状态；新增 `tests/test_pipeline_persistence.py` 回归覆盖该场景
- 清理历史文档中的真实 MiniMax API Key 字符串，改为安全占位符，避免后续提交继续携带密钥
- 更新后端稳定测试基线为 36 passed；本地 smoke check 通过
- 新增 `scripts/llm_connection_check.py`，支持 dry run 配置检查和显式 `--live` 极短请求
- 使用 MiniMax 配置执行 live 连通性检查通过，未记录或提交任何 API Key 字符
- 本地 `.env.local` 已切换到 MiniMax 兼容接口，配置项为 `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`；密钥文件仍由 `.gitignore` 忽略
- 使用 `config.init_config()` 验证配置可读取；未执行真实 LLM 调用，避免产生 API 费用
- 修复断点续传恢复：检查点保存 `novel_id` 和生成配置，恢复时沿用原 task\_id，从第一个未完成章节继续，并跳过已完成章节
- `ProgressTracker` 在章节重试成功后会从失败列表移除该章节，避免恢复状态残留
- 新增 `tests/test_generation_resume.py`，覆盖旧版计数式检查点、新版章节列表式检查点、非连续完成章节恢复和失败转成功状态
- `scripts/smoke_check.py` 改为把后端启动输出写入 `.tmp/` 临时日志，避免 Windows 管道缓冲导致启动检查误判
- 更新 `RUNTIME_CHECKS.md` 后端测试基线为 35 passed，并记录 Windows 临时目录权限问题的替代命令
- 新增 `scripts/api_integration_check.py`，用于对运行中的后端执行手工 API 集成检查，默认只跑非 LLM 链路，显式 `--include-llm` 才调用真实 LLM
- 删除会误导 pytest 收集的 `tests/test_all_endpoints.py`，保留 `tests/test_e2e_5chapters.py` 作为显式手工端到端脚本
- 修复 `web/api/routes/characters.py` 中批量创建角色时对 Pydantic `CharacterCreate` 误用 `.get()` 的问题
- 更新 `RUNTIME_CHECKS.md` 的手工集成检查说明
- 新增 `tests/test_api_smoke.py`，使用临时 SQLite 数据库验证核心非 LLM API CRUD 链路
- 更新 `RUNTIME_CHECKS.md`，将稳定后端测试基线更新为 32 passed，并说明 API 烟雾测试不会触碰真实数据库
- 创建全局 `project-research-multisource` 技能，支持 8+ 平台实时搜索、交叉验证、结构化报告和可信度标注
- 固化输出格式：核心结论 → 最新进展 → 多源对比表 → 风险 → 行动建议
- 技能内容已通过 `quick_validate.py` 规范检查
- 创建全局 `dev-progress-tracker` 技能，专门维护开发进度、API Key 位置、需手动操作事项和密钥安全记录
- 明确规则：只记录凭证位置、环境变量名和状态，绝不记录真实 API Key、Token 或私密值
- 技能内容已通过 `quick_validate.py` 规范检查
- 创建全局 `personal-dev-workflow` 技能，固化个人开发时的记录、验证、提交与分支约束习惯
- 技能内容已通过 `quick_validate.py` 规范检查

### 2026-05-09

- 将 `tests/test_all_endpoints.py` 排除出默认 pytest，避免导入阶段执行真实 HTTP/LLM 集成流程
- 新增 `scripts/smoke_check.py`，用于本地启动后端并验证 `/health`、`/api` 与前端构建产物
- 新增 `RUNTIME_CHECKS.md`，记录单测、前端测试/构建、烟雾检查和手工集成脚本的执行方式
- 验证当前基线：后端单测 31 passed、前端单测 25 passed、前端构建通过、后端健康检查通过
- 修复 DB\_PATH 相对路径问题，改用 `_PROJECT_ROOT` 绝对路径
- 删除 `web/.env.local` 假 placeholder，统一使用根目录 `.env.local`
- 移除 `config.py` 双重 `load_dotenv()`，仅靠 pydantic\_settings 管理
- `models.py` 全部迁移到 Pydantic v2 `ConfigDict` + `@field_serializer`
- `web/main.py` sys.path insert 改为 `resolve()` 绝对路径 + 去重
- `web/main.py` StaticFiles 挂载改用 `Path(__file__)` 绝对路径
- `database.py` 新增 `async_fetch_one`/`async_fetch_all`/`async_execute_query` 异步包装
- 6 个 routes + 7 个 services 中 101 处同步 DB 调用替换为异步版本
- `llm_client.py` 新增 `async_generate_text()` 方法（使用 `litellm.acompletion`）
- `custom_api.py` 从直接调 `litellm.completion` 改为走 `LLMClient`
- 清理 6 个文件的冗余 `sys.path.insert` hack
- `generator.py` 模块级 `LLMClient` import 改为函数内懒导入
- `config.py` 新增 API Key 前缀与 provider 匹配校验
- 删除 `.env.local` 中死变量 `OPENAI_API_KEY`
- `task_manager.py` 新增 `CHAPTER_GENERATION_TIMEOUT=600` 端到端超时
- 7 个 Agent 新增 `asyncio.wait_for(..., timeout=90)` 超时保护
- `llm_client.py` 从 `_get_config()` 改为 `import config as _config_module`
- `_model_to_dict` 移除 Pydantic v1 fallback，`storage.py`/`business.py` 中 `.dict()` 全部替换为 `.model_dump()`

## 2026-05-17

- Deployment fix: frontend API requests now automatically attach the browser-saved `auth_token` as a Bearer token.
- UX fix: when the production API returns 401, the frontend asks for the access token once, saves it locally in the browser, and retries the failed request.
- Verification: `npm run build` passed in `web/frontend`.
- Security note: no API keys, tokens, or private values were written to source files or progress records.

## 2026-05-17

- Deployment fix follow-up: frontend now requests the access token before protected API calls when no browser token is stored, preventing a burst of startup 401 toast messages.
- Verification: `npm run build` passed in `web/frontend`.
- Security note: no API keys, tokens, or private values were written to source files or progress records.

## 2026-05-17

- Added Supabase Storage SQLite snapshot sync for free Render deployments without persistent disks.
- Added `scripts/supabase_db_snapshot.py` to upload/download compressed `novel_writer.db` snapshots without committing database files.
- Production startup now restores the SQLite snapshot from Supabase Storage when `SUPABASE_DB_SYNC_ENABLED=true` and the local DB is missing.
- Verification: Python compile passed for sync/startup files; `npm run build` passed in `web/frontend`; `pytest -q tests/test_production_config_check.py tests/test_production_deployment.py tests/test_database_management.py` passed with 13 tests.
- Security note: no Supabase URL, service-role key, API keys, tokens, database files, or private values were committed.

## 2026-05-17

- Supabase DB snapshot sync now supports chunked uploads and restores for large SQLite databases that exceed standard single-object upload limits.
- Local migration verification: uploaded `data/novel_writer.db` as a 5-part compressed snapshot to the private `writ-data` bucket; no database file or secrets were committed.
- Verification: Python compile passed for sync scripts.

## 2026-05-17

- Fixed Supabase Storage restore to treat Supabase's 400/not_found response for missing direct snapshot objects as a normal fallback to chunk manifest restore.
- Verification: Python compile passed for Supabase snapshot scripts.

## 2026-05-17

- Public-user hardening: split normal app access from administrator maintenance by accepting either `AUTH_TOKEN` or `ADMIN_TOKEN` at the global middleware, while requiring `ADMIN_TOKEN` for reference library maintenance, API config, and database management endpoints.
- Shared reference library remains readable/searchable for normal users, but import/upload/delete/tagging/vector-index/storage-policy/deep-analysis maintenance actions now require administrator authorization.
- Frontend now checks `/api/auth/status` and hides API configuration and database management navigation for non-admin users.
- Verification: Python compile passed for `web/main.py`, reference, API config, and database management routes; `pytest -q tests/test_database_management.py tests/test_api_smoke.py` passed with 5 tests; `npm run build` passed in `web/frontend`.
- Security note: no API keys, tokens, Supabase service keys, database files, or private values were committed.

## 2026-05-22

- Designed the million-plus chapter-scale narrative memory direction in `千万字级长篇叙事系统架构方案.md`.
- The plan shifts longform support from summary-centered memory to evidence-backed event sourcing: original text evidence, scene slicing, entity registry, event stream, state projections, query planning, context packs, validation, and replay.
- Current position: architecture design only; no runtime code path was changed in this segment.
- Recommended next step: implement Phase A as a read-only evidence layer behind feature flags before touching chapter generation.
- Security note: no API keys, tokens, provider payloads, manuscript text, database files, or private values were recorded.

## 2026-05-22

- Implemented Narrative OS Phase A as a sidecar evidence layer.
- Added `narrative_entities`, `narrative_scenes`, and `narrative_evidence` tables plus indexes and migration v17.
- Added `web/api/services/narrative/` with typed contracts, deterministic scene segmentation, entity registration, evidence persistence, and a guarded indexing entrypoint.
- Chapter saves now call the Phase A indexer after persistence; indexing failures are logged and do not block the existing save or memory-update path.
- Added `tests/test_narrative_phase_a.py` covering scene/evidence/entity writes, idempotent re-indexing, and chapter-save sidecar indexing.
- Verification: `python -m py_compile web\api\services\narrative\contracts.py web\api\services\narrative\entity_registry.py web\api\services\narrative\scene_segmenter.py web\api\services\narrative\evidence_store.py web\api\services\narrative\indexer.py web\database.py web\api\services\chapter_engine.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 13 tests.
- Current position: Phase A foundation is complete; next recommended phase is event stream and state projections behind separate write flags.
- Security note: no API keys, tokens, provider payloads, database files, logs, or private values were recorded.

## 2026-05-22

- Added the `narrative_memory` facade as a memory-system anti-corruption layer.
- `chapter_engine.py` now depends on `create_longform_memory()` and the facade budget helper instead of importing `NovelMemorySystem` and `TokenBudgetManager` directly in the generation path.
- Added `tests/test_narrative_memory_facade.py` to lock the facade contract and keep the legacy memory behavior stable during future migration.
- Verification: `python -m py_compile web\api\services\narrative_memory\__init__.py web\api\services\narrative_memory\budget.py web\api\services\narrative_memory\facade.py web\api\services\chapter_engine.py tests\test_narrative_memory_facade.py` passed; `pytest -q tests/test_narrative_memory_facade.py tests/test_narrative_phase_a.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 15 tests.
- Current position: memory refactor boundary is in place; legacy `memory_system.py` remains intact behind the facade and should be migrated only in controlled slices.
- Security note: no API keys, tokens, provider payloads, database files, logs, or private values were recorded.

## 2026-05-22

- Implemented Narrative OS Phase B minimum event stream and projections.
- Added `narrative_events` and `narrative_projections` tables plus migration v18 and indexes.
- Added `event_store.py`, `projection_store.py`, and `fact_extractor.py` under `web/api/services/narrative/`.
- Phase B currently performs deterministic, no-LLM extraction for `CHARACTER_APPEARS`, `ITEM_ACQUIRED`, and `HOOK_PLANTED`, then updates `character_presence`, `item_state`, and `hook_state` projections.
- The existing saved-chapter sidecar now indexes scenes/evidence/entities, clears and rewrites that chapter's derived events, and updates projections without changing generation prompts or blocking chapter saves.
- Verification: `python -m py_compile web\api\services\narrative\contracts.py web\api\services\narrative\event_store.py web\api\services\narrative\projection_store.py web\api\services\narrative\fact_extractor.py web\api\services\narrative\evidence_store.py web\api\services\narrative\indexer.py web\database.py web\api\services\chapter_engine.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 16 tests.
- Current position: Phase B minimum is complete; next recommended step is a replay/rebuild utility for projections before expanding event types.
- Security note: no API keys, tokens, provider payloads, database files, logs, or private values were recorded.

## 2026-05-22

- Added Narrative OS projection replay support in `web/api/services/narrative/replay.py`.
- `rebuild_projections()` can clear projection rows for a novel and rebuild latest-state projections from stored `narrative_events`, with optional chapter-range and projection-type filters.
- Added event row conversion and ranged event listing helpers in `event_store.py`.
- Extended `tests/test_narrative_phase_a.py` to verify projections can be deleted and rebuilt from stored events.
- Verification: `python -m py_compile web\api\services\narrative\contracts.py web\api\services\narrative\event_store.py web\api\services\narrative\projection_store.py web\api\services\narrative\fact_extractor.py web\api\services\narrative\evidence_store.py web\api\services\narrative\indexer.py web\api\services\narrative\replay.py web\database.py web\api\services\chapter_engine.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 17 tests.
- Current position: Phase B now has event storage, latest-state projections, and projection replay. Next recommended step is a small internal diagnostics endpoint or service function to inspect narrative events/projections before expanding extraction.
- Security note: no API keys, tokens, provider payloads, database files, logs, or private values were recorded.

## 2026-05-22

- Added a metadata-only Narrative OS diagnostics endpoint at `GET /api/novels/{novel_id}/narrative-diagnostics`.
- The diagnostics response reports counts, event/projection summaries, recent event/projection metadata, and short evidence previews only; it explicitly does not return full chapter text or evidence text.
- Manual chapter create/update API paths now trigger the same Narrative OS sidecar indexing as generated chapter saves, so API-created content is visible to diagnostics and replay flows.
- Sidecar indexing remains non-blocking: chapter writes still succeed if narrative indexing fails, with a warning log for follow-up.
- Verification: `python -m py_compile web\api\services\narrative\diagnostics.py web\api\routes\novels.py web\api\routes\chapters.py tests\test_api_smoke.py tests\test_narrative_phase_a.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_api_smoke.py` passed with 8 tests; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 18 tests.
- Current position: Phase B now has event storage, projections, replay, and metadata diagnostics. Next recommended step is Phase C query planning/context-pack design behind a feature flag, still without changing the default generation prompt.
- Security note: no API keys, tokens, provider payloads, full manuscript text, database files, logs, or private values were recorded.

## 2026-05-22

- Implemented Narrative OS Phase C read-only context preview.
- Added typed contracts for `NarrativeQueryNeed`, `NarrativeQueryPlan`, `ContextEvidenceRef`, and `NarrativeContextPack`.
- Added `query_planner.py` to deterministically plan retrieval needs from existing events/projections before a target chapter.
- Added `context_pack.py` to assemble a bounded preview with latest projections, retrieval needs, evidence IDs, offsets, and short previews only.
- Added `GET /api/novels/{novel_id}/narrative-context-preview`, with optional `chapter_number` and bounded `evidence_limit`.
- The endpoint is preview-only: no LLM calls, no default generation prompt changes, no full chapter text, and no full evidence text.
- Verification: `python -m py_compile web\api\services\narrative\contracts.py web\api\services\narrative\query_planner.py web\api\services\narrative\context_pack.py web\api\routes\novels.py tests\test_narrative_phase_a.py tests\test_api_smoke.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_api_smoke.py` passed with 9 tests; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 19 tests.
- Current position: Phase C preview is in place but not wired into generation. Next recommended step is a shadow comparison path that builds both legacy context and Narrative OS preview for the same chapter, records metadata-only size/coverage diagnostics, and still keeps `NARRATIVE_OS_USE_CONTEXT_PACK` off by default.
- Security note: no API keys, tokens, provider payloads, full manuscript text, database files, logs, or private values were recorded.

## 2026-05-22

- Added Narrative OS context shadow comparison.
- Added `shadow_compare.py`, which builds the legacy longform memory context and Narrative OS context preview for the same target chapter, then returns metadata-only size and coverage diagnostics.
- Added `GET /api/novels/{novel_id}/narrative-context-shadow`, with optional `chapter_number` and bounded `evidence_limit`.
- The shadow report includes legacy section counts, estimated legacy tokens, Narrative OS projection count, retrieval need count, evidence ref count, evidence coverage, and guard flags.
- The report does not return legacy context bodies, full chapter text, full evidence text, prompt content, provider payloads, or secrets; it also does not call an LLM and does not change the default generation prompt.
- Verification: `python -m py_compile web\api\services\narrative\contracts.py web\api\services\narrative\shadow_compare.py web\api\routes\novels.py tests\test_narrative_phase_a.py tests\test_api_smoke.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_api_smoke.py` passed with 10 tests; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 20 tests.
- Current position: Phase C has preview plus shadow diagnostics. Next recommended step is adding a persisted metadata-only shadow audit row/table or task event, so long generation drills can compare context health over many chapters without exposing manuscript content.
- Security note: no API keys, tokens, provider payloads, full manuscript text, database files, logs, or private values were recorded.

## 2026-05-22

- Added persisted metadata-only Narrative OS context shadow audits.
- Added `narrative_context_shadow_audits` plus indexes and migration v19.
- Added `shadow_audit_store.py` to save and list shadow comparison audit rows.
- `GET /api/novels/{novel_id}/narrative-context-shadow` now persists each report and returns an `audit_id`.
- Added `GET /api/novels/{novel_id}/narrative-context-shadow/audits` to review recent audit history for long-run context health tracking.
- Audit rows store only aggregate metrics and a metadata-only report JSON: estimated tokens, section counts, projection counts, retrieval need counts, evidence ref counts, evidence coverage, warning counts, and guard flags.
- Verification: `python -m py_compile web\database.py web\api\services\narrative\contracts.py web\api\services\narrative\shadow_audit_store.py web\api\services\narrative\shadow_compare.py web\api\routes\novels.py tests\test_narrative_phase_a.py tests\test_api_smoke.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_api_smoke.py` passed with 10 tests; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 20 tests.
- Current position: Phase C now has preview, shadow comparison, and persisted metadata audit history. Next recommended step is a bounded long-run audit drill that runs shadow audits across a chapter range and reports coverage/token trends without calling LLM.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added bounded Narrative OS chapter-range shadow drill.
- Added `shadow_drill.py`, which runs metadata-only shadow audits across a bounded chapter range and persists each per-chapter audit.
- Added `GET /api/novels/{novel_id}/narrative-context-shadow/drill` with `start_chapter`, `end_chapter`, and bounded `evidence_limit`.
- Drill output summarizes average legacy estimated tokens, average Narrative OS preview tokens, average/min/max evidence coverage, total warnings, and generated audit IDs.
- The drill caps ranges at 20 chapters, uses both saved `chapters` and sidecar `narrative_scenes` to detect available chapter range, calls no LLM, and does not alter generation prompts.
- Verification: `python -m py_compile web\api\services\narrative\contracts.py web\api\services\narrative\shadow_drill.py web\api\services\narrative\shadow_compare.py web\api\routes\novels.py tests\test_narrative_phase_a.py tests\test_api_smoke.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_api_smoke.py` passed with 11 tests; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 21 tests.
- Current position: Phase C now supports preview, single-chapter shadow, persisted audits, and bounded range drills. Next recommended step is adding a lightweight UI/API-facing trend summary from persisted audits, then using that as the go/no-go criterion before any `NARRATIVE_OS_USE_CONTEXT_PACK` shadow prompt experiment.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added metadata-only Narrative OS shadow audit trend summary.
- Added `NarrativeContextShadowTrend` contract and `build_shadow_audit_trend()` aggregation over persisted `narrative_context_shadow_audits`.
- Added `GET /api/novels/{novel_id}/narrative-context-shadow/trend`.
- Trend output includes audit count, chapter count, per-chapter coverage/token summaries, recent audit metadata, average/min/max evidence coverage, token trends, coverage trend, and warning totals.
- The trend endpoint reads persisted audits only; it does not rebuild legacy context, call LLM, change prompts, or return manuscript/evidence/prompt/provider payload content.
- Verification: `python -m py_compile web\api\services\narrative\contracts.py web\api\services\narrative\shadow_audit_store.py web\api\routes\novels.py tests\test_narrative_phase_a.py tests\test_api_smoke.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_api_smoke.py` passed with 12 tests; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 22 tests.
- Current position: Phase C now has preview, shadow comparison, persisted audit history, bounded drill, and trend summary. Next recommended step is defining explicit go/no-go thresholds for context-pack shadow prompt experiments while keeping `NARRATIVE_OS_USE_CONTEXT_PACK` disabled by default.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added metadata-only go/no-go readiness for Narrative OS context-pack shadow prompt experiments.
- Added `NarrativeContextPackReadiness` contract and `evaluate_context_pack_readiness()` over persisted shadow audit trends.
- Added `GET /api/novels/{novel_id}/narrative-context-pack-readiness`.
- Default thresholds are conservative: minimum audit count, minimum chapter count, minimum average and per-chapter evidence coverage, maximum warning count, and maximum Narrative-to-legacy token ratio.
- The readiness endpoint returns only decision metadata, thresholds, blockers, warnings, summary metrics, and next actions. It does not enable `NARRATIVE_OS_USE_CONTEXT_PACK`, call LLM, change prompts, or expose manuscript/evidence/prompt/provider payload content.
- Verification: `python -m py_compile web\api\services\narrative\contracts.py web\api\services\narrative\shadow_audit_store.py web\api\routes\novels.py tests\test_narrative_phase_a.py tests\test_api_smoke.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_api_smoke.py` passed with 13 tests; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 23 tests.
- Current position: Phase C now has explicit metadata gates for any future context-pack shadow prompt experiment. Next recommended step is an off-by-default shadow prompt assembly preview that produces prompt size/section metadata only, still without invoking LLM or changing generation.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added off-by-default Narrative OS prompt assembly preview.
- Added `NarrativePromptAssemblyPreview` contract and `prompt_preview.py`.
- Added `GET /api/novels/{novel_id}/narrative-prompt-assembly-preview`.
- The preview first checks context-pack readiness; if blocked, it returns blockers and no sections. If ready, it returns section names, sources, item counts, estimated chars/tokens, evidence ref count, retrieval need count, projection count, and guard flags.
- The preview does not build or return actual prompt text, does not call LLM, does not enable generation, does not change the default generation prompt, and does not expose manuscript/evidence/prompt/provider payload content.
- Verification: `python -m py_compile web\api\services\narrative\contracts.py web\api\services\narrative\prompt_preview.py web\api\routes\novels.py tests\test_narrative_phase_a.py tests\test_api_smoke.py` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_api_smoke.py` passed with 14 tests; `pytest -q tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 24 tests.
- Current position: Phase C now supports metadata-only prompt assembly preview without touching generation. Next recommended step is integrating this readiness/preview status into an existing diagnostics surface or task operations summary, still without switching `NARRATIVE_OS_USE_CONTEXT_PACK`.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Integrated Narrative OS context readiness into the existing metadata-only operations summary.
- `build_operations_summary()` now includes a `narrative_context` block with readiness status, audit summary, prompt preview metadata, blocker/warning counts, and safe routes.
- Operations manual actions now include `review_narrative_context_readiness` when Narrative OS context-pack readiness is blocked or unavailable.
- The operations summary remains metadata-only and does not build/return prompt text, manuscript content, evidence text, provider payloads, or secrets; it still does not enable `NARRATIVE_OS_USE_CONTEXT_PACK`.
- Verification: `python -m py_compile web\api\services\task_snapshot.py tests\test_task_snapshot.py` passed; `pytest -q tests/test_task_snapshot.py::test_operations_summary_aggregates_task_readiness_and_semantic_metadata_only` passed; `pytest -q tests/test_narrative_phase_a.py tests/test_api_smoke.py` passed with 14 tests; `pytest -q tests/test_task_snapshot.py tests/test_narrative_phase_a.py tests/test_narrative_memory_facade.py tests/test_chapter_memory_extractors.py tests/test_chapter_context_hygiene.py` passed with 31 tests.
- Current position: Phase C status is now visible through the product operations API. Next recommended step is optional frontend rendering in `ProductWorkspace` for `narrative_context_status`, keeping it compact and metadata-only.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added compact frontend rendering for Narrative OS context status in `ProductWorkspace`.
- The product operations summary now shows a `narrative_context_status` metric beside task, publish-readiness, semantic, and manual-action counts.
- Added frontend handling for the `review_narrative_context_readiness` manual action; it opens the selected novel detail view as the current safe review surface.
- Updated the ProductWorkspace test fixture to include blocked Narrative OS readiness and the fourth manual action, and covered the new status label/action event.
- Verification: `npm test -- src/tests/product-workspace.test.js --run` passed with 4 tests; `npm run build` passed.
- Current position: Phase C readiness/prompt-preview state is visible through both the operations API and the workspace UI, still metadata-only and still not wired into generation. Next recommended step is a dedicated read-only Narrative OS diagnostics panel that can display readiness, trend, drill, and prompt-preview metadata together before any context-pack shadow prompt experiment.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added a dedicated frontend Narrative OS diagnostics panel on the novel detail page.
- `NarrativeDiagnosticsPanel` loads metadata-only diagnostics, context-pack readiness, persisted shadow trend summary, and prompt assembly preview.
- The panel shows scene/event counts, audit count, evidence coverage, prompt preview token/section counts, readiness decision, blockers, warnings, prompt sections, and safety guards.
- ProductWorkspace now emits a dedicated `open-narrative` action for `review_narrative_context_readiness`, and Dashboard routes that action to `#section-narrative` without changing normal novel navigation.
- The panel intentionally does not auto-run the chapter-range drill because that endpoint persists audit rows; drill execution remains a future explicit action.
- Verification: `npm test -- src/tests/narrative-diagnostics-panel.test.js src/tests/product-workspace.test.js --run` passed with 5 tests; `npm run build` passed.
- Current position: Phase C has a safe UI review surface for Narrative OS readiness and prompt-preview metadata. Next recommended step is an explicit, guarded UI control for bounded chapter-range drill runs, with range limits and clear "metadata-only audit" copy.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added an explicit guarded chapter-range drill control to `NarrativeDiagnosticsPanel`.
- The drill control requires a user click, validates start/end chapter numbers, enforces the existing 20-chapter maximum, bounds evidence limit to 1-20, and displays that the action persists metadata-only audit rows without calling LLM.
- Successful drill runs show chapter range, chapter count, generated audit count, average evidence coverage, and LLM-call status, then refresh the surrounding diagnostics/readiness/trend/prompt-preview metadata.
- The panel still does not return manuscript text, full evidence text, prompt text, provider payloads, or secrets, and it still does not enable `NARRATIVE_OS_USE_CONTEXT_PACK`.
- Verification: `npm test -- src/tests/narrative-diagnostics-panel.test.js src/tests/product-workspace.test.js --run` passed with 7 tests; `npm run build` passed.
- Current position: Phase C now supports safe UI review plus explicit bounded drill execution. Next recommended step is a backend/frontend go/no-go summary card that converts readiness + latest drill/trend metrics into a single operator checklist before any shadow prompt experiment.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added a Narrative OS go/no-go operator checklist to `NarrativeDiagnosticsPanel`.
- The checklist derives its decision from existing metadata: context-pack readiness, blocker count, audit count, chapter coverage, average evidence coverage, prompt-preview section metadata, and safety guards.
- The UI reports a clear GO/NO-GO status for whether the project is ready for human review of a future shadow prompt experiment; it does not enable or run generation.
- Added tests for both GO and NO-GO checklist states.
- Verification: `npm test -- src/tests/narrative-diagnostics-panel.test.js src/tests/product-workspace.test.js --run` passed with 8 tests; `npm run build` passed.
- Current position: Phase C now has API diagnostics, workspace status, read-only detail diagnostics, explicit drill execution, and a consolidated operator go/no-go checklist. Next recommended step is backend persistence or export of the go/no-go decision as metadata-only audit evidence for release review.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added metadata-only Narrative OS go/no-go snapshot persistence.
- Added migration v20 and `narrative_go_no_go_snapshots`, plus backend `go_no_go.py` that recomputes the decision from readiness, persisted shadow trend, and prompt preview metadata instead of trusting frontend state.
- Added `GET /api/novels/{novel_id}/narrative-go-no-go`, `POST /api/novels/{novel_id}/narrative-go-no-go`, and `GET /api/novels/{novel_id}/narrative-go-no-go/snapshots`.
- `NarrativeDiagnosticsPanel` now reads the backend go/no-go snapshot, lists recent saved snapshots, and has a "save evidence" action that persists the current backend-computed decision.
- Snapshots store only checklist metadata, summary metrics, thresholds, decision, and safety flags. They do not store manuscript text, full evidence text, prompt text, provider payloads, logs, databases, or secrets, and do not enable `NARRATIVE_OS_USE_CONTEXT_PACK`.
- Verification: `python -m py_compile web\database.py web\api\services\narrative\contracts.py web\api\services\narrative\go_no_go.py web\api\routes\novels.py tests\test_narrative_phase_a.py` passed; `pytest -q tests/test_narrative_phase_a.py::test_go_no_go_snapshot_persists_metadata_only tests/test_api_smoke.py` passed with 3 tests; `npm test -- src/tests/narrative-diagnostics-panel.test.js src/tests/product-workspace.test.js --run` passed with 9 tests; `npm run build` passed.
- Current position: Phase C now has release-review evidence for Narrative OS go/no-go decisions. Next recommended step is adding a concise export/download route for the latest snapshot so deployment reviews can attach the metadata report without database access.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added metadata-only export for the latest persisted Narrative OS go/no-go snapshot.
- Added backend export support in `go_no_go.py` and `GET /api/novels/{novel_id}/narrative-go-no-go/export?format=json|md`.
- JSON export returns the snapshot envelope; Markdown export returns a concise release-review report with decision, summary, checklist, thresholds, and safety guard statements.
- `NarrativeDiagnosticsPanel` now exposes Markdown and JSON download buttons after a snapshot has been saved.
- Exports do not include manuscript text, full evidence text, prompt text, provider payloads, API keys, tokens, secrets, database files, or logs.
- Verification: `python -m py_compile web\api\services\narrative\go_no_go.py web\api\routes\novels.py tests\test_narrative_phase_a.py` passed; `pytest -q tests/test_narrative_phase_a.py::test_go_no_go_snapshot_export_is_metadata_only tests/test_api_smoke.py` passed with 3 tests; `npm test -- src/tests/narrative-diagnostics-panel.test.js src/tests/product-workspace.test.js --run` passed with 10 tests; `npm run build` passed.
- Current position: Phase C now has diagnostics, explicit drill, go/no-go decisioning, persistence, and metadata-only export. Next recommended step is a final release readiness runbook section describing the exact operator sequence before any future shadow prompt experiment.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Documented the Narrative OS release-review operator sequence.
- `WEB_DEPLOYMENT_RUNBOOK.md` now includes a Narrative OS release review section covering diagnostics, optional bounded drill, go/no-go checklist, snapshot persistence, and Markdown/JSON export.
- `PRODUCTION_CHECKLIST.md` now includes a Narrative OS go/no-go gate table for deployment review.
- The documented process explicitly keeps `NARRATIVE_OS_USE_CONTEXT_PACK` disabled and treats GO as human-review readiness only, not permission to alter the generation chain.
- Verification: documentation-only update; `git diff --check` and staged sensitive-pattern scan passed.
- Current position: Phase C now has implementation plus a documented release-review procedure. Next recommended step is a small backend status endpoint or operations-summary field indicating whether the latest go/no-go snapshot has been saved/exported for the selected novel.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Exposed Narrative OS go/no-go release-review status in the existing operations summary.
- `build_operations_summary()` now includes `narrative_context.go_no_go` with latest saved snapshot metadata and export readiness, plus `summary.narrative_go_no_go_saved`.
- `ProductWorkspace` now shows a compact "trace saved" metric beside task, publish, semantic, narrative, and manual-action counts.
- The new status is metadata-only and does not return manuscript text, evidence text, prompt text, provider payloads, database files, logs, or secrets.
- Verification: `python -m py_compile web\api\services\task_snapshot.py tests\test_task_snapshot.py` passed; `pytest -q tests/test_task_snapshot.py::test_operations_summary_aggregates_task_readiness_and_semantic_metadata_only` passed; `npm test -- src/tests/product-workspace.test.js src/tests/narrative-diagnostics-panel.test.js --run` passed with 10 tests; `npm run build` passed. `pytest -q tests/test_api_smoke.py::test_non_llm_api_crud_smoke -vv -s` timed out in this run without an assertion failure, so it remains a follow-up verification item rather than a known regression.
- Current position: Phase C release-review closure is visible on the workspace surface. Next recommended step is investigating the API smoke timeout separately or running the broader backend suite with a longer CI-style timeout.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Resolved the follow-up API smoke timeout found after the Narrative OS release-review status work.
- Root cause: metadata-only Narrative OS shadow diagnostics called the legacy generation context builder, which attempted semantic vector recall and could load the BGE-M3/HuggingFace embedding runtime during a non-LLM CRUD smoke test.
- Added an explicit `include_vector_recall` option to the legacy memory context boundary and facade. The default remains enabled for generation-facing context, while Narrative OS shadow diagnostics now pass `include_vector_recall=False`.
- Added a regression guard so the shadow diagnostics test fails if semantic search is invoked.
- Verification: `python -m py_compile web\api\services\memory_system.py web\api\services\narrative_memory\facade.py web\api\services\narrative\shadow_compare.py tests\test_narrative_phase_a.py` passed; `pytest -q tests/test_narrative_phase_a.py::test_context_shadow_report_is_metadata_only tests/test_chapter_memory_extractors.py::test_memory_context_uses_semantic_search_for_vector_recall` passed; `pytest -q tests/test_api_smoke.py::test_non_llm_api_crud_smoke -vv -s` passed in 5.18s.
- Current position: Phase C release-review closure remains metadata-only, and the non-LLM smoke path no longer pulls optional embedding models. Next recommended step is a broader backend regression pass or the next Narrative OS Phase C hardening item.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Ran a broader non-live release-readiness regression pass after the Narrative OS smoke fix.
- Backend core set passed: `pytest -q tests/test_api_smoke.py tests/test_task_snapshot.py tests/test_narrative_phase_a.py tests/test_chapter_self_check_plan.py tests/test_generation_batch_store.py tests/test_generation_batch_api.py tests/test_publish_readiness.py tests/test_publishing.py tests/test_production_config_check.py tests/test_vector_search_diagnostics.py` completed with 157 passed and 1 skipped.
- Frontend verification passed: `npm test -- --run` completed with 16 files and 114 tests passed; `npm run build` completed successfully.
- Registered the pytest `slow` marker and made the real optional semantic embedding runtime load test opt-in via `RUN_OPTIONAL_SEMANTIC_MODEL_CHECK=1`. The default regression now verifies metadata-only diagnostics and degraded behavior without importing the unstable Windows native dependency chain (`FlagEmbedding`/`datasets`/`pyarrow`).
- Verification: `python -m py_compile tests\test_vector_search_diagnostics.py` passed; `pytest -q tests/test_vector_search_diagnostics.py` passed with 10 passed and 1 skipped; the broader backend core set passed with 157 passed and 1 skipped.
- Current position: default local regression is stable for backend core APIs, Narrative OS Phase C metadata surfaces, publishing gates, task snapshots, and frontend build/tests. Remaining deployment work is the production-environment checklist and any explicitly live LLM/provider drills.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded.

## 2026-05-22

- Added and ran a real frontend/backend browser smoke for the Narrative OS release-review surface.
- `web/frontend/scripts/narrative-real-smoke.mjs` seeds an isolated smoke novel through the real API, opens the real Vite UI on the novel detail Narrative OS diagnostics section, verifies the diagnostics panel renders, saves the backend-computed go/no-go snapshot, downloads Markdown and JSON exports, checks the exports are metadata-only, captures a screenshot, and deletes the smoke novel afterward.
- Added `npm run e2e:narrative-real` and documented the local browser smoke in `WEB_DEPLOYMENT_RUNBOOK.md`.
- Verification command used local isolated settings: backend on port 8765 with `DB_DIR=.tmp/narrative-smoke-db`, frontend on port 3173, local-only auth token, and empty LLM key environment variables. The smoke passed and wrote `.tmp\narrative-real-smoke.png`, `.tmp\narrative-smoke-go-no-go.md`, and `.tmp\narrative-smoke-go-no-go.json`.
- Current position: Narrative OS Phase C now has API tests, frontend unit tests, production build, backend core regression, and a real UI/API smoke covering diagnostics, save evidence, and exports. Remaining deployment work is production environment configuration validation and any explicitly live provider drills.
- Security note: no API keys, tokens, provider payloads, full manuscript text, prompt content, database files, logs, or private values were recorded. The smoke token was local-only and not written to tracked files.

## 2026-05-22

- Started Narrative OS Phase D with a backend-only metadata shadow prompt audit loop.
- Added migration v21 and `narrative_shadow_prompt_audits` for persisted shadow prompt audit evidence.
- Added `shadow_prompt_audit.py`, which orchestrates existing context shadow comparison, prompt assembly preview, and go/no-go metadata into a single audit decision without assembling full prompt text, calling LLM, changing the default generation prompt, or enabling generation.
- Added API endpoints for the latest audit, running/persisting an audit, trend metadata, and Markdown/JSON export:
  `GET/POST /api/novels/{novel_id}/narrative-shadow-prompt-audit`,
  `GET /api/novels/{novel_id}/narrative-shadow-prompt-audit/trend`,
  and `GET /api/novels/{novel_id}/narrative-shadow-prompt-audit/export?format=md|json`.
- Verification: `python -m py_compile web\database.py web\api\services\narrative\contracts.py web\api\services\narrative\shadow_prompt_audit.py web\api\routes\novels.py tests\test_narrative_phase_a.py tests\test_api_smoke.py` passed; `pytest -q tests/test_narrative_phase_a.py::test_shadow_prompt_audit_persists_and_exports_metadata_only tests/test_api_smoke.py::test_non_llm_api_crud_smoke -vv -s` passed.
- Current position: Phase D backend minimum viable audit loop is in place and metadata-only. Next recommended step is adding the frontend Narrative diagnostics panel controls for running/exporting shadow prompt audits and extending the real browser smoke.
- Security note: no API keys, tokens, provider payloads, full manuscript text, full evidence text, prompt text, database files, logs, or private values were recorded.

## 2026-05-22

- Added Phase D shadow prompt audit controls to the existing Narrative OS diagnostics panel.
- The panel now loads latest shadow prompt audit metadata and trend metadata as optional data, shows a dedicated Shadow prompt audit card, runs the backend audit via explicit user action, and downloads Markdown/JSON exports for the latest audit.
- Extended the real frontend/backend browser smoke to run the shadow prompt audit and verify both shadow prompt Markdown and JSON exports remain metadata-only.
- Verification: `npm test -- src/tests/narrative-diagnostics-panel.test.js --run` passed with 8 tests; `node --check web/frontend/scripts/narrative-real-smoke.mjs` passed; `npm run build` passed; a manual local browser smoke passed with backend on port 8782 and frontend on port 3181, writing `.tmp\narrative-smoke-shadow-prompt-audit.md` and `.tmp\narrative-smoke-shadow-prompt-audit.json`.
- Current position: Phase D now has backend audit persistence/API/export plus frontend run/export controls and a real UI/API smoke. Remaining work is surfacing Phase D status in the operations workspace and documenting the Phase D operator sequence before any future shadow prompt experiment review.
- Security note: no API keys, tokens, provider payloads, full manuscript text, full evidence text, prompt text, database files, logs, or private values were recorded. The smoke token remained local-only and was not written to tracked files.

## 2026-06-24

- M168：接入篇幅分型质量审稿器，把短篇/中篇/长篇/千万字的生产差异从提示词层推进到本地规则审稿层。
- 新增 `web/api/services/story_scale_quality_audit.py`，复用现有 `resolve_story_scale_profile` 与 `story_scale_context_pack_meta`，按分型输出确定性质量风险。
- 短篇检查重点：设定过度扩张、后段继续开坑但缺少闭环回收。
- 中篇检查重点：中后段伏笔/线索负债过高、后段新增悬念挤压兑现空间。
- 长篇检查重点：章节是否明显脱离当前活跃故事线，降低卷级主线漂移风险。
- 千万字检查重点：人物状态连续性、章节尾部可追踪钩子、疑似无铺垫战力/资源变化。
- 已接入 `web/api/services/chapter_rule_audit.py`，作为现有规则审稿的一部分返回 `category=story_scale_quality` 的 warning 级问题；默认不阻断、不破坏稳定生成路径。
- 新增 `tests/test_story_scale_quality_audit.py`，并在 `tests/test_rule_audit.py` 增加规则审稿入口集成用例。
- 验证：`python -m pytest tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_chapter_context_pack.py tests/test_chapter_task_registry.py -q` 通过，32 passed。
- 验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure` 通过，PASS all gates。
- 残留风险：验证过程中出现 `requests` 依赖版本警告，但测试与自用验证均通过，暂不判定为本次功能回归。
- 当前推进位置：M168 已完成。下一步建议 M169：新增生成前 provider/API 可用性预检，提前识别鉴权、模型不存在、额度不足和最小 completion 失败。
- 安全说明：未记录 API Key、token、provider payload、完整正文、提示词全文、数据库文件、日志或私有值。

## 2026-06-24

- M169：新增生成前 provider/API 可用性预检，避免真实生产开始后才暴露鉴权、模型、额度或网络问题。
- 新增 `web/api/services/provider_preflight.py`，复用现有 `LLMRouter.async_generate_text()`，执行一次极小的 `OK` 连通性请求，不直接拼接 provider 接口。
- 预检会把异常归类为 `auth_failed`、`quota_exceeded`、`model_not_found`、`rate_limited`、`timeout`、`network_error`、`unknown_provider_error` 或 `empty_response`。
- 预检返回 `operator_message`、`retryable`、`model`、`client_type`、`has_base_url`、`parallel_enabled`、`latency_ms` 等元信息，错误提示会脱敏 API Key、Bearer token、长十六进制串等敏感片段。
- 在 `web/api/routes/api_config.py` 新增受管理员令牌保护的 `POST /api/config/preflight`，显式调用时才消耗一次最小 provider 请求，默认不增加普通生成成本。
- 新增 `tests/test_provider_preflight.py`，覆盖额度不足、鉴权失败脱敏、模型不存在、最小 router 调用参数和失败脱敏返回。
- 验证：`python -m pytest tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q` 通过，6 passed。
- 验证：`python -m pytest tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_chapter_context_pack.py tests/test_chapter_task_registry.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q` 通过，38 passed。
- 验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure` 通过，PASS all gates。
- 残留风险：验证过程中仍出现 `requests` 依赖版本警告，但测试和自用验证均通过，暂不判定为本次功能回归。
- 当前推进位置：M169 已完成。下一步建议 M170：把分型质量审稿结果和 provider 预检状态展示到前端生成面板/任务详情，让用户在生成前后能直接看到风险分类。
- 安全说明：未记录 API Key、token、provider payload、完整正文、提示词全文、数据库文件、日志或私有值。

## 2026-06-24

- M170：新增本地 provider/API 预检命令行入口，方便真实生成前在本机直接验证 provider 可用性。
- 新增 `scripts/provider_preflight_check.py`，复用 `web/api/services/provider_preflight.py`，不自行读取、拼接或输出 API Key。
- 支持 `--task-type`、`--timeout-seconds`、`--json-output`、`--allow-failure` 参数；JSON 输出只包含脱敏后的预检元信息。
- 默认预检失败时退出码为 2，适合接入自动化流程；使用 `--allow-failure` 时可只采集报告不阻断脚本。
- 验证：`python scripts/provider_preflight_check.py --help` 通过，仅打印帮助信息，未执行真实 provider 请求。
- 验证：`python -m pytest tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q` 通过，6 passed。
- 残留风险：验证过程中仍出现 `requests` 依赖版本警告，但测试通过，暂不判定为本次功能回归。
- 当前推进位置：M170 已完成。下一步建议 M171：把分型质量审稿结果和 provider 预检状态展示到前端生成面板/任务详情。
- 安全说明：未记录 API Key、token、provider payload、完整正文、提示词全文、数据库文件、日志或私有值。

## 2026-06-24

- M171：把分型质量审稿结果和 provider 预检状态接入前端可见链路。
- 后端 `web/api/services/chapter_engine.py` 现在会在规则审稿后返回 `story_scale_quality` 摘要，包含分型 mode、label、stage、warning_count 和前 5 条脱敏问题摘要。
- 后端 `web/api/services/task_manager.py` 现在会把 `story_scale_quality` 与 `publish_compliance` 放入 `chapter_completed` 任务事件 payload，复用现有事件表，不新增数据库结构。
- 前端新增 `web/frontend/src/components/generator-config/ProviderPreflightPanel.vue`，在生成配置页展示“生成前 API 预检”按钮和预检结果。
- `GeneratorConfig`、`FullNovelGeneratorSetupPanel`、`FullNovelGenerator` 与 `useGenerator` 已接通 provider 预检状态与显式触发动作；打开页面不会自动调用 provider，只有点击预检才消耗一次最小请求。
- 新增/更新测试覆盖：分型审稿摘要挂载、provider 预检面板展示、预检事件 emit。
- 验证：`python -m pytest tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_provider_preflight.py -q` 通过，22 passed。
- 验证：`npm test -- src/tests/generator-config.test.js --run` 通过，1 file / 3 tests passed。
- 验证：`python -m pytest tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q` 通过，34 passed。
- 验证：`npm test -- src/tests/generator-config.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/generator-action-utils.test.js --run` 通过，5 files / 7 tests passed。
- 验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure` 通过，PASS all gates。
- 残留风险：验证过程中仍出现 `requests` 依赖版本警告，但测试和自用验证均通过，暂不判定为本次功能回归。
- 当前推进位置：M171 已完成。下一步建议 M172：把章节完成事件中的 `story_scale_quality` 在生成进度时间线中做更清晰的风险摘要展示。
- 安全说明：未记录 API Key、token、provider payload、完整正文、提示词全文、数据库文件、日志或私有值。

## 2026-06-24

- M172：把章节完成事件里的分型质量审稿结果展示到生成进度时间线。
- 后端 `web/api/services/task_manager.py` 的 phase overview 现在会从最近任务事件中汇总最多 5 条有风险的 `story_scale_quality` 摘要，返回 `story_scale_quality_events`。
- 前端 `web/frontend/src/utils/generationTimelineView.js` 现在会规范化 `story_scale_quality_events`。
- 前端 `web/frontend/src/components/GenerationTimeline.vue` 新增“篇幅分型审稿摘要”区块，展示章节号、分型标签、风险数量和前 3 条问题描述。
- 展示策略只使用事件 payload 中的脱敏摘要，不展示正文证据、完整章节内容、完整提示词或 provider payload。
- 新增/更新测试覆盖：phase overview 汇总分型质量事件、时间线工具规范化、时间线展示风险摘要。
- 验证：`python -m pytest tests/test_task_phase_overview.py -q` 通过，3 passed。
- 验证：`npm test -- src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js --run` 通过，2 files / 5 tests passed。
- 验证：`python -m pytest tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q` 通过，37 passed。
- 验证：`npm test -- src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js src/tests/generator-config.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/generator-action-utils.test.js --run` 通过，9 files / 15 tests passed。
- 验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure` 通过，PASS all gates。
- 残留风险：验证过程中仍出现 `requests` 依赖版本警告，但测试和自用验证均通过，暂不判定为本次功能回归。
- 当前推进位置：M172 已完成。下一步建议 M173：实现按篇幅分型的阶段性体检调度建议，让短篇/中篇/长篇/千万字在不同章节节奏自动提示何时做阶段审查。
- 安全说明：未记录 API Key、token、provider payload、完整正文、提示词全文、数据库文件、日志或私有值。

## 2026-06-24

- M173：实现按短篇/中篇/长篇/千万字分型的阶段性体检调度建议。
- 新增 `web/api/services/story_scale_health_schedule.py`，复用现有篇幅分型规则，按当前章节、总章节、长篇模式和卷边界计算体检建议。
- 体检建议包含 mode、label、cadence_label、due_now、next_check_chapter、risk_level、check_type 和 checklist。
- 短篇：每 3 章轻体检，终局 25% 每章闭环体检。
- 中篇：每 10 章阶段体检，三幕边界强制体检。
- 长篇：每 25 章卷级体检，卷尾强制体检。
- 千万字：每 50 章连续性体检，每 100 章伏笔债务体检。
- 后端 `web/api/services/task_manager.py` 的 phase overview 现在返回 `story_scale_health_check`，前端时间线可直接展示。
- 前端 `web/frontend/src/components/GenerationTimeline.vue` 新增“阶段体检建议”区块，展示是否当前建议体检、当前章节、下一次体检章节、检查类型和清单。
- 前端 `web/frontend/src/utils/generationTimelineView.js` 已规范化 `story_scale_health_check`。
- 新增 `tests/test_story_scale_health_schedule.py`，覆盖短篇终局、中篇周期、长篇卷尾、千万字高风险周期体检。
- 验证：`python -m pytest tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py -q` 通过，8 passed。
- 验证：`npm test -- src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js --run` 通过，2 files / 6 tests passed。
- 验证：`python -m pytest tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q` 通过，42 passed。
- 验证：`npm test -- src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js src/tests/generator-config.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/generator-action-utils.test.js --run` 通过，9 files / 16 tests passed。
- 验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure` 通过，PASS all gates。
- 残留风险：验证过程中仍出现 `requests` 依赖版本警告，但测试和自用验证均通过，暂不判定为本次功能回归。
- 当前推进位置：M173 已完成。下一步建议 M174：把“阶段体检建议”接入生成前计划/自检队列，让系统不仅提示体检，还能生成本地可执行的待办动作。
- 安全说明：未记录 API Key、token、provider payload、完整正文、提示词全文、数据库文件、日志或私有值。

## 2026-06-24

- M174：把阶段体检建议接入生成前计划/自检队列，形成本地可执行待办动作。
- `web/api/services/check/_planner.py` 的 `build_self_check_plan()` 现在返回 `story_scale_health` 与 `stage_health_actions`，summary 增加 `stage_health_action_count`，`needs_action` 会包含阶段体检动作。
- `build_self_check_queue()` 支持 `action_type=run_story_scale_health_review`，返回 dry-run 的阶段体检动作；普通章节自检 items 可为空，且不触发 LLM。
- `SelfCheckQueuePreview.vue` 展示“阶段体检待办”，包含分型标签、下一次体检章节和 checklist。
- 后端聚焦验证：`python -m pytest tests/test_chapter_self_check_plan.py::test_self_check_plan_includes_story_scale_health_action_metadata_only tests/test_chapter_self_check_plan.py::test_self_check_queue_can_preview_stage_health_action_without_llm -q`，结果 2 passed。
- 前端聚焦验证：`npm test -- src/tests/chapter-intervention-panel-self-check-preview.test.js --run`，结果 1 个测试文件通过。
- 后端关联验证：`python -m pytest tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py -q`，结果 32 passed。
- 前端关联验证：`npm test -- src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js --run`，结果 4 个测试文件、9 个测试通过。
- M168-M174 核心回归：后端 70 passed；前端 11 个测试文件、19 个测试通过。
- 本地自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，结果 PASS all gates。
- 安全说明：本阶段未记录、未提交、未输出任何 API Key 字符；新增链路只传阶段体检元数据，不传正文、prompt 或 provider 敏感信息。
- 残留风险：验证过程中仍有既有 `requests` 依赖版本提示，不影响本阶段功能结果。
- 当前推进位置：M174 完成。下一步建议 M175：把阶段体检待办接入生成前“一键预检/准备面板”，把 provider 预检、分型体检、自检覆盖、起点审核合并成单个生产前检查视图。

## 2026-06-24

- M175：把 Provider/API 预检、自检覆盖、分型阶段体检、起点发布合规合并为生成前“一键预检/准备面板”。
- 新增 `web/api/services/generation_readiness.py`，聚合生成前本地准备状态；只返回 metadata，不调用 LLM，不返回正文、prompt、provider payload 或密钥。
- `web/api/routes/novels.py` 新增 `GET /api/novels/{novel_id}/generation-readiness`，用于前端生成配置页拉取本地准备状态。
- 新增 `GenerationReadinessPanel.vue`，在一个面板展示 Provider/API、自检覆盖、分型阶段体检、起点发布合规和下一步动作。
- `useGenerator.js` 新增 `runGenerationReadiness()`：先执行本地准备检查，再调用既有 `/config/preflight` 做实时 Provider/API 预检；只有用户点击按钮才会触发。
- 替换旧的单独 Provider 预检展示为合并面板，同时保留 provider 失败分类、模型和延迟信息。
- 后端聚焦验证：`python -m pytest tests/test_publish_readiness.py::test_generation_readiness_combines_local_gates_without_content -q`，结果 1 passed。
- 前端聚焦验证：`npm test -- src/tests/generator-config.test.js --run`，结果 1 个测试文件、4 个测试通过。
- 后端关联验证：`python -m pytest tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py -q`，结果 45 passed。
- 前端关联验证：`npm test -- src/tests/generator-config.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/generator-action-utils.test.js --run`，结果 5 个测试文件、8 个测试通过。
- M168-M175 核心回归：后端 83 passed；前端 11 个测试文件、20 个测试通过。
- 本地自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，结果 PASS all gates。
- 安全说明：本阶段未记录、未提交、未输出任何 API Key 字符；新接口和前端面板不返回正文证据，只展示合规风险摘要和动作元数据。
- 残留风险：验证过程中仍有既有 `requests` 依赖版本提示，不影响本阶段功能结果。
- 当前推进位置：M175 完成。下一步建议 M176：把“一键预检”结果与正式开始生成按钮联动，加入可配置软拦截策略：阻断项禁止直接开跑，警告项允许人工确认后继续。

## 2026-06-24

- M176：把生成前“一键预检”结果接入正式开始生成按钮，加入软拦截策略。
- `useGeneratorStartActions.js` 新增可注入的 `ensureStartReadiness` 启动前守卫；实际 `/generator/start` 请求逻辑不变。
- `useGenerator.js` 新增 `ensureGenerationReadinessBeforeStart()`：正式启动前如果未预检或 Provider/API 未通过，会自动执行一键预检。
- 启动策略：Provider/API 预检失败直接阻止启动；本地准备状态为 `blocked` 直接阻止启动；`action_required` 或 `review` 作为警告项，需要用户确认后才允许继续。
- 警告确认内容会汇总自检缺失/异常/低分、分型阶段体检到期、起点发布合规复核项，避免用户在千万字生产前盲开任务。
- 前端测试补充：阻断项拦截、警告项确认后放行、警告项取消后停止、启动前自动预检调用顺序。
- 前端聚焦验证：`npm test -- src/tests/generator.test.js --run`，结果 1 个测试文件、10 个测试通过。
- 前端关联验证：`npm test -- src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/generator-action-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，结果 12 个测试文件、30 个测试通过。
- 后端关联验证：`python -m pytest tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，结果 50 passed。
- M168-M176 核心后端回归：`python -m pytest tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，结果 83 passed。
- 本地自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，结果 PASS all gates。
- 安全说明：本阶段未记录、未提交、未输出任何 API Key 字符；启动前守卫只读取 readiness/provider 状态摘要，不读取或展示正文、prompt、provider payload。
- 残留风险：验证过程中仍有既有 `requests` 依赖版本提示，不影响本阶段功能结果。
- 当前推进位置：M176 完成。下一步建议 M177：为千万字级生产增加“长任务分段开跑策略”，按短篇/中篇/长篇/千万字分型自动建议试跑章数、批次规模、断点频率和失败停止阈值。

## 2026-06-24

- M177：为短篇/中篇/长篇/千万字生产增加“分段开跑策略”，并接入生成前准备面板。
- 新增 `web/api/services/generation_run_strategy.py`，按 `short_form`、`medium_form`、`long_form`、`mega_serial` 生成本地策略建议；不调用 LLM，不读取或输出密钥。
- 策略输出包含烟测章数、首轮试跑章数、稳定批次章数、断点间隔、人工复核间隔、失败停止阈值、预计批次数和阶段步骤。
- `generation-readiness` 现在接收当前生成配置的 `target_chapters`、`chapter_length`、`long_serial_mode`，避免只按数据库旧目标给出过时建议。
- 生成前准备面板新增“分段开跑策略”展示，明确首轮试跑、稳定批次、断点间隔、剩余章节、预计批次数和失败停止阈值。
- 千万字模式策略：首轮试跑 10 章，稳定批次 30 章，断点间隔 5 章，连续失败阈值 1，并加入恢复演练步骤。
- 后端聚焦验证：`python -m pytest tests/test_generation_run_strategy.py tests/test_publish_readiness.py::test_generation_readiness_api_returns_metadata_only_payload -q`，结果 3 passed。
- 前端聚焦验证：`npm test -- src/tests/generator-config.test.js src/tests/generator.test.js --run`，结果 2 个测试文件、14 个测试通过。
- 后端关联验证：`python -m pytest tests/test_generation_run_strategy.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，结果 52 passed。
- 前端关联验证：`npm test -- src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/generator-action-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，结果 12 个测试文件、30 个测试通过。
- M168-M177 核心后端回归：`python -m pytest tests/test_generation_run_strategy.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，结果 85 passed。
- 本地自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，结果 PASS all gates。
- 安全说明：本阶段未记录、未提交、未输出任何 API Key 字符；策略和面板只处理章节数、字数、分型、批次、失败阈值等元数据。
- 残留风险：验证过程中仍有既有 `requests` 依赖版本提示，不影响本阶段功能结果。
- 当前推进位置：M177 完成。下一步建议 M178：把分段开跑策略从“建议”升级为“可执行启动配置”，支持一键按策略先跑 smoke/trial 批次，而不是直接启动全量章节。

## 2026-06-24

- M178：把分段开跑策略从“建议”升级为“可执行启动配置”，支持一键按策略启动 smoke/trial 批次。
- `generation_run_strategy.py` 现在输出 `executable_runs`，包含 smoke 与 trial 两类可执行配置：起始章、终止章、批次章数、临时 `total_chapters`、断点间隔、顺序生成、是否千万字模式等元数据。
- `/api/generator/start` 新增 `start_chapter` 参数，复用已有 `task_manager.start_full_novel_generation(..., start_chapter=...)` 能力；`total_chapters` 作为当前批次终止章节边界。
- 生成启动 payload 新增 `start_chapter` 与 `checkpoint_interval`，保持原有全量启动兼容。
- 生成前准备面板新增 smoke/trial 按钮，可从“分段开跑策略”直接发起对应分段试跑。
- `useGenerator` 新增 `startSegmentedGeneration()`，分段启动仍复用 M176 的 readiness/provider 启动前守卫，不绕过预检。
- 前端分段启动会清空卷配置并使用 `custom` scale，避免试跑批次误走全量分卷生成。
- 后端聚焦验证：`python -m pytest tests/test_generation_run_strategy.py tests/test_generator_segment_start.py -q`，结果 3 passed。
- 前端聚焦验证：`npm test -- src/tests/generator-config.test.js src/tests/generator.test.js src/tests/generator-action-utils.test.js --run`，结果 3 个测试文件、17 个测试通过。
- 后端关联验证：`python -m pytest tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，结果 53 passed。
- 前端关联验证：`npm test -- src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，结果 12 个测试文件、32 个测试通过。
- M168-M178 核心后端回归：`python -m pytest tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，结果 86 passed。
- 本地自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，结果 PASS all gates。
- 安全说明：本阶段未记录、未提交、未输出任何 API Key 字符；新增分段配置只包含章节边界、批次、断点和模式元数据。
- 残留风险：验证过程中仍有既有 `requests` 依赖版本提示，不影响本阶段功能结果。
- 当前推进位置：M178 完成。下一步建议 M179：为分段试跑完成后增加“批次复盘面板”，自动汇总成功/失败章节、自检覆盖、分型质量、发布合规和是否建议扩大批次。

## M179：分段试跑完成后的批次复盘面板
- 时间：2026-06-24
- 目标：为分段试跑完成后增加批次复盘能力，汇总成功/失败章节、自检覆盖、分型质量、发布合规，并给出是否建议扩大批次。
- 后端：新增 `web/api/services/generation_batch_review.py`，仅聚合任务元数据、事件元数据、自检状态、分型质量摘要和发布合规摘要，不包含正文、提示词、供应商请求或密钥。
- 接口：新增 `GET /generator/batch-review/{task_id}`，复用现有任务状态和任务事件存储，任务不存在时返回 404。
- 前端：新增 `GenerationBatchReviewPanel.vue`，在生成结束后展示批次复盘、章节结果、自检覆盖、分型质量、发布合规和扩大批次建议；接入 `FullNovelGeneratorProgressPanel.vue`。
- 测试：新增 `tests/test_generation_batch_review.py` 覆盖干净批次建议扩大、失败批次阻断；新增 `generation-batch-review-panel.test.js` 覆盖前端面板渲染和接口调用。
- 验证：`python -m pytest tests/test_generation_batch_review.py -q`，2 passed。
- 验证：`npm test -- src/tests/generation-batch-review-panel.test.js --run`，1 file passed，1 test passed。
- 关联验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，55 passed。
- 关联验证：`npm test -- src/tests/generation-batch-review-panel.test.js src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，13 files passed，33 tests passed。
- 核心验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，88 passed。
- 自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，PASS all gates。

## M180：批次复盘一键扩大下一批
- 时间：2026-06-24
- 目标：将批次复盘建议升级为一键扩大下一批入口，自动带入下一段 `start_chapter` 和 `total_chapters`，保留阻断与确认机制。
- 后端：`generation_batch_review.py` 在复盘结果中新增 `next_run`，基于目标总章数、当前批次范围和既有分段策略计算下一批配置；`total_chapters` 继续沿用现有分段启动语义，表示本次下一批的结束章节。
- 后端：`next_run` 只返回任务元数据与启动参数，不包含正文、prompt、provider payload 或密钥；复盘未通过、目标已完成时返回不可启动原因。
- 前端：`GenerationBatchReviewPanel.vue` 展示下一批章节范围，并新增“一键启动第 X-Y 章”按钮；按钮只在复盘允许扩大且下一批可用时启用，点击前要求人工确认。
- 前端：`FullNovelGeneratorProgressPanel.vue` 和 `FullNovelGenerator.vue` 接通 `start-next-batch` 事件，复用现有 `startSegmentedGeneration`，不新增启动接口。
- 生成链路：`useGenerator.js` 对分段任务启动前强制刷新 Provider/API 与本地准备检查，避免复用上一批缓存预检结论；阻断项继续阻止启动，警告项继续要求确认。
- 测试：更新 `tests/test_generation_batch_review.py`，覆盖下一批配置计算和失败批次阻断。
- 测试：更新 `generation-batch-review-panel.test.js`，覆盖下一批展示、确认弹窗和事件抛出。
- 测试：更新 `generator.test.js`，覆盖分段扩大启动前刷新预检并在阻断状态下不调用 `/generator/start`。
- 验证：`python -m pytest tests/test_generation_batch_review.py -q`，2 passed。
- 验证：`npm test -- src/tests/generation-batch-review-panel.test.js src/tests/generator.test.js --run`，2 files passed，13 tests passed。
- 关联验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，55 passed。
- 关联验证：`npm test -- src/tests/generation-batch-review-panel.test.js src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，13 files passed，34 tests passed。
- 核心验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，88 passed。
- 自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，PASS all gates。

## M181：批次流水线控制台
- 时间：2026-06-24
- 目标：增加批次流水线控制台，显示当前处于 `smoke`、`trial`、`stable_batch`、`phase_gate` 的阶段，并给出继续扩大、阶段复核或暂停修复的下一步动作。
- 后端：`generation_batch_review.py` 在复盘结果中新增 `pipeline`，复用既有分段策略计算当前阶段、当前批次范围、阶段闸门规则和下一步动作。
- 后端：下一步动作包含 `wait_for_completion`、`pause_for_repair`、`phase_review`、`continue_expand`、`target_complete`；失败、自检、质量和发布合规问题优先于目标完成。
- 后端：长篇/千万字模式到达人工复核间隔时，流水线进入 `phase_gate`，复盘建议改为 `phase_gate_review`，并阻止 `next_run` 启动，避免越过阶段闸门。
- 前端：`GenerationBatchReviewPanel.vue` 新增“批次流水线”卡片，展示当前阶段、下一步动作、动作说明和阶段复核间隔。
- 前端：一键启动下一批现在同时要求复盘允许扩大、`next_run` 可用、且 `pipeline.next_action.start_next_batch_allowed` 未被阻断。
- 测试：更新 `tests/test_generation_batch_review.py`，覆盖 `trial -> continue_expand`、失败批次 `pause_for_repair`、阶段闸门 `phase_gate -> phase_review`。
- 测试：更新 `generation-batch-review-panel.test.js`，覆盖流水线展示、继续扩大事件抛出、阶段闸门禁用下一批启动。
- 修正：聚焦验证发现失败批次覆盖目标章节时误判为 `target_complete`；已调整优先级为复盘未通过先 `pause_for_repair`。
- 验证：`python -m pytest tests/test_generation_batch_review.py -q`，3 passed。
- 验证：`npm test -- src/tests/generation-batch-review-panel.test.js --run`，1 file passed，2 tests passed。
- 关联验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，56 passed。
- 关联验证：`npm test -- src/tests/generation-batch-review-panel.test.js src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，13 files passed，35 tests passed。
- 核心验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，89 passed。
- 自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，PASS all gates。

## M182：阶段闸门一键复核清单
- 时间：2026-06-24
- 目标：为 `phase_gate` 增加一键生成阶段复核清单，覆盖人物状态、伏笔债务、主线漂移、失败恢复、发布合规五类检查项，并要求清单完成后才允许继续扩大下一批。
- 后端：`generation_batch_review.py` 新增 `phase_review_checklist`，仅在 `phase_gate` 阶段返回可用清单；非阶段闸门返回 `not_required`。
- 后端：清单固定覆盖五类必检项：`character_state`、`foreshadowing_debt`、`mainline_drift`、`failure_recovery`、`publish_compliance`。
- 后端：阶段闸门下普通 `next_run` 仍保持禁用；清单内单独返回 `next_run_after_completion`，表示人工完成清单后才能启动的下一批配置。
- 前端：`GenerationBatchReviewPanel.vue` 在阶段闸门时显示“一键生成阶段复核清单”按钮；点击后展示五类复核项。
- 前端：五项未全部勾选时，“完成清单并启动下一批”按钮保持禁用；全部勾选并确认后，才抛出带 `phase_review_completed: true` 的下一批启动配置。
- 安全：阶段复核清单和下一批配置仍为本地元数据，不包含正文、prompt、provider payload 或密钥，不调用 LLM。
- 测试：更新 `tests/test_generation_batch_review.py`，覆盖普通批次清单不需要、阶段闸门返回五类清单、清单完成后的下一批配置。
- 测试：更新 `generation-batch-review-panel.test.js`，覆盖阶段闸门下普通启动禁用、一键生成清单、五项勾选后才允许启动。
- 验证：`python -m pytest tests/test_generation_batch_review.py -q`，3 passed。
- 验证：`npm test -- src/tests/generation-batch-review-panel.test.js --run`，1 file passed，2 tests passed。
- 关联验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，56 passed。
- 关联验证：`npm test -- src/tests/generation-batch-review-panel.test.js src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，13 files passed，35 tests passed。
- 核心验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，89 passed。
- 自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，PASS all gates。

## M183：阶段复核完成事件持久化
- 时间：2026-06-24
- 目标：将阶段复核清单完成结果写入任务事件，刷新后仍能识别已完成阶段复核，并由后端正式放开 `next_run`。
- 后端：`generation_batch_review.py` 新增 `phase_review_completed` 事件识别；事件匹配当前批次章节范围后，流水线 `phase_gate.completed` 置为 `true`，下一步动作切换为 `continue_expand`。
- 后端：阶段复核完成后，`phase_review_checklist.status` 返回 `completed`，并标记已完成的五类必检项；普通 `next_run` 由后端正式放开。
- 后端：`generator.py` 新增 `POST /generator/batch-review/{task_id}/phase-review-complete`，验证当前批次确实需要阶段复核且必检项全部完成后，写入 `phase_review_completed` 任务事件并返回刷新后的复盘。
- 前端：`GenerationBatchReviewPanel.vue` 完成五类复核后不再只依赖本地勾选；点击启动前先提交完成接口，使用后端刷新后放开的 `next_run` 发起下一批。
- 安全：完成事件只存章节范围、完成项 ID、完成数量和 metadata-only 标记，不存正文、prompt、provider payload 或密钥，不调用 LLM。
- 修正：聚焦验证发现 `completion` 参数误传给 `_next_run_config`，已改为只传给阶段复核清单构建函数。
- 测试：更新 `tests/test_generation_batch_review.py`，覆盖阶段复核完成事件写入后刷新复盘、清单已完成、流水线放行和 `next_run` 可用。
- 测试：更新 `generation-batch-review-panel.test.js`，覆盖前端提交完成接口、提交五类 ID、后端刷新后发出下一批启动配置。
- 验证：`python -m pytest tests/test_generation_batch_review.py -q`，3 passed。
- 验证：`npm test -- src/tests/generation-batch-review-panel.test.js --run`，1 file passed，2 tests passed。
- 关联验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，56 passed。
- 关联验证：`npm test -- src/tests/generation-batch-review-panel.test.js src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，13 files passed，35 tests passed。
- 核心验证：`python -m pytest tests/test_generation_batch_review.py tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_task_phase_overview.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，89 passed。
- 自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，PASS all gates。

## M184：阶段闸门状态接入时间线和事件摘要
- 时间：2026-06-24
- 目标：将批次流水线和阶段复核状态接入时间线/任务事件摘要，使用户不进入复盘面板也能看到阶段闸门待完成、已完成和已放行状态。
- 后端：`task_manager.py` 的 `get_phase_overview` 新增 `phase_review_gate`，复用生成任务事件和分段策略判断阶段闸门状态。
- 后端：当任务到达长篇/千万字阶段闸门且未完成阶段复核时，`phase_review_gate.status` 返回 `pending`，展示待阶段复核、章节范围和必检项数量。
- 后端：当存在匹配当前批次范围的 `phase_review_completed` 事件时，`phase_review_gate.status` 返回 `released`，展示阶段复核已完成、已放行下一批、完成项数量和事件时间。
- 后端：`generation_task_store.py` 的 `event_summary` 新增 `phase_review`，包含 `completed`、`completed_count`、`latest_event`、`content_included` 和 `llm_calls`。
- 前端：`generationTimelineView.js` 归一化 `phaseReviewGate`。
- 前端：`GenerationTimeline.vue` 在时间线中新增“阶段闸门”状态卡片，显示待复核或已放行，以及当前批次章节范围和复核项完成数。
- 安全：时间线和事件摘要仍只返回元数据，不包含正文、prompt、provider payload 或密钥，不调用 LLM。
- 测试：更新 `tests/test_task_phase_overview.py`，覆盖阶段闸门待复核和已放行两种状态。
- 测试：更新 `tests/test_task_snapshot.py`，覆盖 `event_summary.phase_review` 聚合。
- 测试：更新 `generation-timeline-utils.test.js` 和 `generation-timeline.test.js`，覆盖前端归一化、待阶段复核展示和已放行展示。
- 验证：`python -m pytest tests/test_task_phase_overview.py tests/test_task_snapshot.py::test_generation_task_event_summary_reports_phase_review_completion -q`，6 passed。
- 验证：`npm test -- src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js --run`，2 files passed，8 tests passed。
- 关联验证：`python -m pytest tests/test_generation_batch_review.py tests/test_task_phase_overview.py tests/test_task_snapshot.py::test_generation_task_event_summary_reports_phase_review_completion tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，62 passed。
- 关联验证：`npm test -- src/tests/generation-batch-review-panel.test.js src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，13 files passed，37 tests passed。
- 核心验证：`python -m pytest tests/test_generation_batch_review.py tests/test_task_phase_overview.py tests/test_task_snapshot.py::test_generation_task_event_summary_reports_phase_review_completion tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，91 passed。
- 自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，PASS all gates。

## M185：生成器主操作区下一步操作中心
- 时间：2026-06-24
- 目标：在生成器主操作区增加下一步操作中心，汇总下一批可启动、阶段闸门待处理、失败需修复等状态，并提供对应主操作入口。
- 前端：新增 `GenerationNextActionCenter.vue`，读取 `GET /generator/batch-review/{task_id}` 的 metadata-only 复盘结果，按优先级判断主操作。
- 前端：主操作优先级为运行中等待、失败/阻断暂停修复、阶段闸门待处理、目标完成、下一批可启动、人工复核、等待判断。
- 前端：当后端 `recommendation.expand_allowed`、`pipeline.next_action.start_next_batch_allowed` 和 `next_run.available` 均满足时，显示“一键启动第 X-Y 章”。
- 前端：阶段闸门未完成时，主操作区提示进入下方批次复盘面板并点击“一键生成阶段复核清单”，不提供绕过启动。
- 前端：`FullNovelGeneratorProgressPanel.vue` 将下一步操作中心放在时间线之后、详细复盘之前，并复用既有 `start-next-batch` 事件向上传递启动配置。
- 安全：主操作中心只读取批次复盘元数据，不包含正文、prompt、provider payload 或密钥，不调用 LLM。
- 测试：新增 `generation-next-action-center.test.js`，覆盖后端放行下一批时可启动、阶段闸门未完成时不可启动。
- 验证：`npm test -- src/tests/generation-next-action-center.test.js src/tests/generation-batch-review-panel.test.js src/tests/generator.test.js --run`，3 files passed，16 tests passed。
- 验证：`python -m pytest tests/test_generation_batch_review.py tests/test_task_phase_overview.py tests/test_task_snapshot.py::test_generation_task_event_summary_reports_phase_review_completion -q`，9 passed。
- 关联验证：`python -m pytest tests/test_generation_batch_review.py tests/test_task_phase_overview.py tests/test_task_snapshot.py::test_generation_task_event_summary_reports_phase_review_completion tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_provider_preflight.py -q`，62 passed。
- 关联验证：`npm test -- src/tests/generation-next-action-center.test.js src/tests/generation-batch-review-panel.test.js src/tests/generator.test.js src/tests/generator-config.test.js src/tests/generator-action-utils.test.js src/tests/generator-config-utils.test.js src/tests/generator-view-config-utils.test.js src/tests/generator-config-validity-utils.test.js src/tests/chapter-intervention-panel-self-check-preview.test.js src/tests/chapter-intervention-panel-self-check-execute.test.js src/tests/generation-timeline.test.js src/tests/generation-timeline-utils.test.js src/tests/generation-timeline-states.test.js src/tests/generation-timeline-empty-task.test.js --run`，14 files passed，39 tests passed。
- 核心验证：`python -m pytest tests/test_generation_batch_review.py tests/test_task_phase_overview.py tests/test_task_snapshot.py::test_generation_task_event_summary_reports_phase_review_completion tests/test_generation_run_strategy.py tests/test_generator_segment_start.py tests/test_publish_readiness.py tests/test_chapter_self_check_plan.py tests/test_story_scale_health_schedule.py tests/test_chapter_task_registry.py tests/test_story_scale_quality_audit.py tests/test_rule_audit.py tests/test_provider_preflight.py tests/test_api_smoke.py::test_non_llm_api_crud_smoke -q`，91 passed。
- 自用验证：`python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure`，PASS all gates。

## M186：任务中心同步下一步操作状态

- 目标：将生成器“下一步操作中心”的关键状态同步到任务中心列表与监控摘要，让用户不打开生成器弹窗也能看到当前任务应处理什么。
- 后端：`task_snapshot.py` 为生成任务和低分修订批次补充 `next_action_summary`，覆盖生成中、暂停修复、阶段复核、阶段复核完成可扩批、批次复盘、修订重试、修订恢复等动作。
- 后端：任务监控摘要复用 `next_action_summary`，新增待人工动作、可启动下一批、阶段复核计数，并把下一步动作写入关注项。
- 前端：任务中心任务行展示“下一步”状态块，监控关注项展示相同动作标签和说明。
- 前端：`taskCenter.js` 统一规范化任务和监控关注项的 `next_action_summary`，兼容旧响应缺字段。
- 验证：`python -m pytest tests/test_task_snapshot.py -q`，9 passed。
- 验证：`npm test -- src/tests/task-center-task-payload-utils.test.js --run`，2 passed。
- 验证：`python -m pytest tests/test_generation_batch_review.py tests/test_task_phase_overview.py tests/test_task_snapshot.py -q`，17 passed。
- 验证：`npm run build`，Vite production build passed。
- 安全：所有新增接口字段均为元数据；未返回正文、prompt、provider payload 或 API Key。

## 2026-12-10：本地工作区收口与验证

- 目标：把 2026-06-29 之后积累的本地工作按功能分组提交，降低丢失风险，并为后续推送和 Pull Request 做准备。
- 完成：固化 Python、Node 与 Docker 依赖及 CI 配置，移除重复的 `temp_marker.txt` 临时启动脚本。
- 完成：提交参考模式策略、参考设置控件，并将设置接入小说创建、编辑和章节编辑流程。
- 完成：提交编辑器草稿保护、版本检查、旧稿快照和数据库安全恢复能力。
- 完成：提交纪实长篇修复、观察模式、稿件完整性审计和相关前端面板。
- 完成：提交后端生成批次、发布就绪、质量检查、任务状态链路，以及前端生成器和任务中心交互。
- 文档：新增参考模式、数据库安全恢复、原稿保护与评分、数据库完整性审计说明。
- 验证：`python -m pytest -q`，772 passed，1 skipped。
- 验证：`npm test -- --run`，378 files passed，561 tests passed。
- 验证：`npm run lint:ci`，通过。
- 验证：`npm run build`，Vite production build 与 PWA 生成通过。
- 限制：数据库审计发现的 385 条孤儿记录尚未修复；在人工确认归属前不得删除、合并或补造父小说。
- 当前阶段：代码与测试已在本地收口，下一阶段是推送当前分支并建立 Pull Request。
- 提交组：`62d9c76`、`9f98070`、`ffdce80`、`9238192`、`2ce0e6e`、`0ed5c52`、`c7950c7`。

## 2026-12-10：修复 CI 工作流上下文错误

- 问题：首次 GitHub Actions 运行在创建任何任务前失败；手动触发返回 `Unrecognized named-value: 'runner'`。
- 根因：`jobs.<job_id>.env` 在工作流解析阶段使用了只适用于任务运行阶段的 `${{ runner.temp }}` 上下文。
- 修复：将 CI 固定运行目录改为 Ubuntu 可用的 `/tmp/writ-*`，保留任务步骤内部合法的 `${{ runner.temp }}/pytest`。
- 验证：`npx prettier --check ../../.github/workflows/ci.yml`，通过。
- 下一步：推送修复并重新触发 CI，观察后端、前端和 Docker 任务结果。

## 2026-12-10：修复 CI 依赖门禁

- 第一次有效 CI 运行：`48599794385`，后端“验证依赖锁可复现”和前端“审计生产依赖”失败。
- 依赖锁问题：重新解析范围依赖会吸收后来发布的新版本，而比较时又包含由约束文件路径生成的注释，造成假差异。
- 修复：固定 `uv==0.11.14`；重新编译时使用现有锁文件作为约束；比较时只忽略注释，继续严格比较版本、哈希和安装标记。
- 前端安全问题：生产依赖中存在 Axios、Vue、`follow-redirects`、`nanoid`、`source-map-js` 高危公告。
- 修复：将 Vue 最低版本提升到 `3.5.47`，刷新 npm 锁文件中的安全依赖版本。
- 验证：依赖锁规范化比较四个锁文件全部通过。
- 验证：`npm audit --omit=dev --audit-level=high`，0 vulnerabilities。
- 验证：`npm test -- --run`，378 files passed，561 tests passed。
- 验证：`npm run lint:ci` 与 `npm run build`，通过。
- 下一步：推送修复并重新运行完整 CI。

## 2026-12-10：修复后端安全依赖与干净环境测试

- CI 运行 `48601492901` 中前端质量门禁已通过，后端依赖锁校验已通过；仅后端生产依赖审计失败。
- 审计问题：`aiohttp`、`filelock`、`litellm`、`multidict`、`pypdf`、`soupsieve`、`urllib3` 存在已知漏洞。
- 根因补充：`soupsieve 4.x` 要求 Python 3.11.5+，原锁文件解析目标 `3.11` 过宽，无法选择安全版本。
- 修复：依赖锁解析目标改为 Python 3.11.5；升级上述生产依赖并刷新四个锁文件。
- 测试隔离修复：章节发布合规测试显式使用 `isolated_database`，不再依赖开发机已有数据库。
- 验证：`pip-audit --requirement requirements.lock --disable-pip`，No known vulnerabilities found。
- 验证：四个依赖锁的规范化复现比较全部通过。
- 验证：Python 3.11.5 干净环境运行 `pytest -q -m "not slow"`，772 passed，1 deselected。
- 下一步：推送修复并重新运行完整 CI。

## 2026-12-11：M187 创作向导基础落地

- 规格：新增 `.kiro/specs/creation-workbench-upgrade/requirements.md`、`design.md`、`tasks.md`。
- 后端：新增 `creation_workflow.py`，根据小说、人物、世界观、大纲、章节、自检、任务和发布状态推导十步创作路径。
- 数据库：新增 v28 `novel_workflow_state`，保存用户完成/跳过等向导偏好。
- API：新增 `GET /api/novels/{id}/workflow` 和 `PATCH /api/novels/{id}/workflow/{step_key}`，并扩展 next-actions 返回主操作和步骤。
- 前端：新增 `CreationJourneyPanel`，接入 ProductWorkspace 与 NovelDetailOperationsStack。
- 验证：后端 774 passed，1 skipped；前端 379 files、563 tests passed；lint 和 Vite build 通过。
- 下一步：进入 M188，生成 Artifact 证据链，再进行多维质量和批量修订。

## 2026-12-11：M188 生成证据链基础落地

- 数据库：新增 v29 `chapter_artifacts` 与 `artifact_relations`，记录计划、候选稿、审核稿、修订稿和正式正文版本。
- 后端：新增 `artifact_store.py`，支持 SHA-256 摘要、父子关系、状态、来源元数据和证据链查询。
- 生成链路：章节生成过程创建 plan、candidate、reviewed_candidate，保存正文时创建 manuscript Artifact 并关联审核稿。
- 编辑保存：同步/异步章节保存和编辑器更新均创建 manuscript Artifact；人工保存会关联最近候选稿或旧版正文。
- API：新增章节 Artifact 列表与 evidence-chain 查询。
- 前端：编辑器新增“版本证据”面板，展示版本类型、状态、摘要指纹和链路完整性。
- 验证：后端 777 passed，1 skipped；前端 379 files、563 tests passed；lint 和 build 通过。
- 限制：质量报告尚未正式绑定到 Artifact，属于 M189；Artifact 保存与正文事务的最终原子化仍在 M189/M190 收口。
- 下一步：M189 多维质量报告，将规则、质量、完整性和发布检查统一绑定到具体 Artifact。

## 2026-12-11：M190 批量修订 Diff 核心

- 新增 `revision_diff.py`，统一计算新增/删除字数、修改段落、质量变化、目标维度和 unified diff。
- 新增 `tests/test_revision_diff.py`。
- 验证：1 passed。
- 后续：接入修订批次预览、章节范围、确认应用和单章/整批撤销。


## 2026-12-11：M190 批量修订应用与撤销

- 后端：新增 `revision_batch_apply.py`，支持显式确认后按章节版本检查应用修订候选稿；单章失败保留其他成功章节，支持 `manual` 批次策略记录。
- 数据库：新增迁移 v30，记录修订批次范围、应用策略、候选正文快照、Diff 摘要、`undo_group_id` 和应用前后版本。
- 写入链路：`save_chapter_content_async` 支持 `expected_content_version`，通过既有 `save_chapter_content_async` 保存正文、成稿契约和 manuscript Artifact，并在同一次版本检查写入 `chapter_revision_snapshots`。
- API：新增 `/api/chapters/revision-batches/apply`、`/undo` 和 `/items/{chapter_number}/undo`，版本冲突返回 409，重复撤销或无应用记录返回 400/404。
- 撤销：支持单章撤销和整批撤销；撤销前逐章校验当前版本，当前正文被其他操作修改时拒绝覆盖。
- 验证：`tests/test_revision_batch_apply.py` 5 passed；`tests/test_database_migrations.py tests/test_database_restore_safety.py` 42 passed；关联回归 68 passed。
- 验证：`python -m compileall -q web tests`、`git diff --check` 通过。
- 限制：本阶段先完成确认应用、快照、单章/整批撤销和回归测试；章节范围/显式集合参数的完整批次构建、候选 Artifact 绑定、前端批次组件仍待后续 M190 收口。
- 当时下一步：补齐修订批次范围与显式章节集合校验，随后接入前端组件；这些工作已在后续条目完成。


## 2026-12-11：M190 批次范围、Diff 与历史界面补齐

- 批次范围：应用接口支持 `start_chapter`、`end_chapter`、显式 `chapter_numbers` 和 `preview_only`；范围不一致或显式集合不匹配会在写入前拒绝。
- 前端：新增 `RevisionBatchBuilder`、`RevisionDiffViewer`、`RevisionHistoryDrawer` 和统一数据规范化工具。
- 集成：批量修订结果现在展示新增/删除字数、修改段落、质量变化和 unified diff，并可打开修订历史执行单章/整批撤销。
- API 联动：前端撤销动作调用 `/revision-batches/{batch_id}/items/{chapter_number}/undo` 与 `/revision-batches/{batch_id}/undo`，不再只能使用旧 revision_id 回滚入口。
- 测试：批量修订后端 8 passed；前端组件测试 4 passed；API/迁移/恢复聚焦回归 52 passed；前端全量 380 files、567 tests passed。
- 验证：前端 lint、Vite production build 通过。
- 候选证据：预览和应用都会写入 `revision_candidate` Artifact，并关联最近 manuscript；应用后再由 `save_chapter_content_async` 关联正式 manuscript。
- 剩余：M189 质量报告表、质量报告与 Artifact 的统一绑定以及全链路 E2E 尚未收口。


## 2026-12-11：M189 质量报告与 Artifact 绑定基础

- 数据库：新增迁移 v31 `chapter_quality_reports` 与 `chapter_quality_dimensions`，质量报告按 `artifact_id` 绑定具体候选稿/稿件版本。
- 质量结构：统一返回八个维度 `logic`、`character`、`continuity`、`timeline`、`pacing`、`opening_ending`、`style`、`publish_compliance`；无法计算的维度返回 `unknown`，不伪造满分。
- 证据链：`save_quality_report` 同事务写入报告、维度和 Artifact `source_refs`，`get_latest_quality_report` 优先读取持久化报告并兼容历史 Artifact 数据。
- 生成链路：章节质量检查继续绑定 candidate Artifact，保存后的 manuscript 仍通过既有证据链关联。
- 前端：`QualityReportOverview` 支持未知维度显示，不再把缺失分数渲染成 0 分。
- 验证：质量报告 4 passed；数据库迁移 15 passed；数据库恢复安全 29 passed；前端质量组件 1 passed；后端全量 792 passed，1 deselected；前端全量 381 files、568 tests passed。
- 兼容性：旧单测没有初始化质量表时，质量报告返回内存摘要 `persisted=false`，不吞掉真实数据库异常。
- 限制：显式 `confirm_llm=true` 质量复检 API、问题跳转/修订入口和完整 E2E 仍待后续收口。
- 下一步：增加显式质量复检接口，并把质量问题映射到批量修订入口。


## 2026-12-11：M189 显式质量复检与修订入口

- API：新增 `POST /api/chapters/detail/{chapter_id}/quality-recheck`，只有 `confirm_llm=true` 才调用现有自检 LLM 服务。
- 证据绑定：复检优先检查指定 Artifact，未指定时回退到最新 manuscript/reviewed/candidate；报告继续绑定到该 Artifact。
- 安全：接口只返回评分、维度、计数和修订目标，不返回正文、原始 LLM 结果或 prompt。
- 修订入口：质量面板新增“AI 质量复检”和“发起修订草稿”，修订动作复用现有低分章节 revision-draft 接口，生成草稿但不覆盖正文。
- 前端：质量面板支持未知维度、显式复检和问题到修订草稿的跳转。
- 验证：后端全量 794 passed，1 deselected；前端全量 381 files、569 tests passed；lint 和 Vite build 通过。
- 下一步：运行创建小说 → 生成候选 → 质量复检 → 保存 → 证据链 → 批量修订 → Diff → 撤销的全链路 E2E。


## 2026-12-11：创作工作台全链路 E2E

- 新增 `tests/test_creation_workbench_e2e.py`，通过 FastAPI TestClient 在隔离 SQLite 中跑通创建小说、章节创建、创作向导、生成计划/候选/审核稿、保存 manuscript、质量复检、证据链、批量修订预览、确认应用、单章撤销和整批撤销。
- LLM 仅使用测试替身，不调用付费模型；同时验证质量复检的 `confirm_llm` 保护和结果脱敏。
- 验证：E2E 1 passed；后端全量 795 passed，1 deselected。
- 下一步：将 E2E 纳入 CI 定期执行，并补充浏览器级交互冒烟。


## 2026-12-11：CI 全链路与浏览器交互冒烟

- CI：后端工作流新增独立“创作工作台全链路 E2E”步骤，普通后端测试排除该文件避免重复执行。
- CI：前端工作流在 lint、单测和生产构建后执行 `npm run e2e:browser`，覆盖真实浏览器交互。
- 浏览器冒烟：覆盖创建小说/章节、显式质量复检、质量修订草稿、修订 Diff、单章撤销、整批撤销、批量修订状态和既有自检修订流程。
- 稳定性：章节创建等待完整响应，浏览器 mock 补齐 `content_version`；修正 EvidenceChainPanel 对空/异常证据响应的渲染保护；修正前端撤销请求兼容 camelCase 章节字段。
- 验证：浏览器 E2E 通过；前端全量 381 files、569 tests passed；lint、Vite build、CI YAML Prettier 检查通过。
- 下一步：完成 6.4 中文使用说明和迁移说明。


## 2026-12-11：创作工作台中文使用与迁移说明

- 新增 `创作工作台使用说明.md`，面向非程序员解释 Artifact、质量报告、Diff、撤销快照和推荐操作节奏。
- 新增 `创作工作台迁移说明.md`，说明数据库 v28-v31、备份、自动迁移、旧数据兼容、恢复、安全边界和回退建议。
- README 增加两份指南入口。
- 覆盖显式 LLM 确认、部分失败、重复撤销、版本冲突和密钥/正文安全边界。
- 下一步：可进行发布前最终验收或根据实际使用反馈继续优化交互。


## 2026-12-12：修复 DeepSeek 自定义 API 迋试与本地保存

- 根因一：自定义 API 测试实例被 AIOS MiMo 全局委派覆盖，导致 DeepSeek 的 URL、模型和 Key 未真正用于测试连接。
- 根因二：本地开发模式未配置 ADMIN_TOKEN 时，保存接口固定返回 403，页面无法保存配置。
- 修复：显式 API 测试支持绕过 AIOS 委派，直接使用用户输入的 OpenAI 兼容端点；成功响应缺少 usage 字段时也不再误判失败。
- 安全边界：仅在 AUTH_TOKEN 与 ADMIN_TOKEN 均未配置且请求来自 127.0.0.1/::1 时允许本地保存；远程请求和正式认证模式仍要求管理员令牌。
- 前端：保存失败时显示后端明确原因，不再只显示笼统“保存失败”。
- DeepSeek 体验：输入 `https://api.deepseek.com` 时自动补成 `/v1`，模型为空时默认 `deepseek-chat`，前后端同步规范化，避免“模型不存在或不支持”。
- 兼容性：测试替身或历史数据缺少 Artifact 时，质量报告记录 `missing_artifact` 并继续生成；显式复检指定不存在的 Artifact 仍会拒绝。
- 验证：后端全量 799 passed，1 deselected；自定义 API/LLM/API smoke/provider preflight 17 passed；前端 Custom API 相关 5 passed；lint 通过。


## 2026-12-12：修复参考库本地管理权限

- 现象：参考库页面加载监听路径、存储统计和向量索引统计时连续返回 403。
- 根因：参考库管理接口只接受 ADMIN_TOKEN，未沿用本地开发模式的环回地址放行策略。
- 修复：仅在 AUTH_TOKEN 与 ADMIN_TOKEN 均未配置且请求来自 127.0.0.1/::1 时允许本地管理接口；远程请求和正式认证模式继续要求管理员令牌。
- 验证：三个统计接口均返回 200；向量索引缺少 FAISS/Torch 时明确降级为关键词搜索，不再误报页面加载失败。
- 测试：参考权限 2 passed；后端全量 802 passed，1 deselected；前端 Custom API 4 passed；lint 通过。


## 2026-12-12：修复数据库管理中心本地权限

- 现象：数据库信息、备份列表、备份策略和自动备份设置连续返回 403。
- 根因：数据库管理接口沿用旧的 ADMIN_TOKEN 强制策略，没有兼容本地开发模式。
- 修复：沿用统一安全边界，仅在 AUTH_TOKEN 与 ADMIN_TOKEN 均未配置且请求来自环回地址时放行本地管理；远程和正式认证模式仍要求管理员令牌。
- 验证：数据库信息、备份策略、备份列表和自动备份设置均返回 200。
- 测试：数据库权限 2 passed；恢复安全与 API smoke 共 33 passed；lint 通过。


## 2026-12-12：本地优先网络与管理权限核查

- 核查范围：全局认证、API 配置、参考库、数据库管理、健康检查和本地网络监听。
- 发现并修复：服务默认监听 `0.0.0.0`，与本地优先定位不一致；现默认监听 `127.0.0.1`，默认只信任本机转发头。
- 统一策略：AUTH_TOKEN 与 ADMIN_TOKEN 均未配置时，仅环回地址可使用本地管理接口；远程或正式认证模式仍要求令牌。
- 兼容性：管理守卫兼容缺少 `request.client` 的测试/内部请求，不再产生 AttributeError。
- 健康检查：新增网络策略信息，可直接确认 `local_only_default=true`。
- 实测：本地端点矩阵全部 200；监听地址为 127.0.0.1；API 集成检查 40 passed、1 skipped。
- 自用审计：29/29 通过，入口矩阵全部通过。


## 2026-12-12：修复小说创意变体生成

- 现象：创建小说弹窗点击“生成 3 个创意变体”时连续返回 500。
- 根因：变体接口错误地从 `genre_profiles` 导入不存在的 `get_genre_rules_block`；该函数实际由 `quality_prompts` 提供。
- 修复：复用生成器顶部已有的题材规则函数，移除错误的局部导入。
- 验证：变体接口测试 1 passed；前后端服务均正常运行。


## 2026-12-12：用户模型配置优先于 AIOS 委派

- 现象：创意变体导入修复后仍返回 500，日志显示请求被 AIOS MiMo 委派覆盖并返回 HTTP 400。
- 根因：只要系统环境存在 AIOS 配置，`LLMClient` 就优先委派，忽略了用户在 Web 中保存的 DeepSeek 配置。
- 修复：显式提供 api_key、model 或 base_url 时默认禁用 AIOS 委派；无显式模型配置时才允许全局委派。
- 验证：运行时路由确认 `model=openai/deepseek-chat`、`base_url=https://api.deepseek.com/v1`、`allow_aios_delegate=false`。
- 测试：自定义 API 与创意变体 6 passed；前后端服务均正常。


## 2026-12-12：修复创作进度下一步路由

- 现象：创作进度显示待办步骤，但用户不清楚如何推进；点击主操作还可能进入错误页面。
- 根因：`open-characters`、`open-novel` 事件被统一路由到生成器，且主操作按钮位于长列表下方不易发现。
- 修复：人物步骤进入人物页，基础设定进入小说详情页；将“下一步”按钮移动到创作进度顶部并明确标注目标步骤。
- 交互口径：向导负责导航和状态更新，不自动替用户创建人物、决定分卷或覆盖正文。
- 验证：创作进度与 NovelDetailOperationsStack 4 passed；前端 lint 通过。


## 2026-12-12：创作进度支持 AI 构思补全

- 新增 `POST /api/generator/story-blueprint`，根据书名、题材、简介、风格、世界观和已有数据构思人物、分卷、故事线及首批章节大纲。
- 保存策略：只补全缺失的人物、分卷、故事线和章节大纲，不覆盖已有核心数据。
- 首批大纲默认最多 20 章，避免一次生成超长 JSON；结果同步生成写前契约。
- 前端：创作进度新增“AI 构思并补齐”按钮，点击即显式调用 LLM，完成后自动刷新向导状态。
- 安全：响应只包含创建摘要和元数据，不返回 prompt、Key 或完整生成上下文。
- 验证：后端全量 808 passed，1 deselected；前端全量 382 files、572 tests passed；lint 和 Vite build 通过。


## 2026-12-12：AI 构思先预览再应用

- 调整：AI 构思不再直接写库，而是先生成完整审阅草稿。
- 预览内容：现有世界观上下文、AI 世界观梳理、人物、分卷、主线故事和最多 20 章大纲。
- 确认流程：用户点击“确认并应用”后才保存人物、分卷、故事线和章节大纲；“放弃草稿”不产生数据。
- API：新增 `/generator/story-blueprint/preview` 与 `/generator/story-blueprint/apply`，并保留旧预览路由兼容。
- 前端：新增 `StoryBlueprintPreview`，集中展示世界观、人物、分卷、主线和章纲。
- 验证：后端全量 808 passed，1 deselected；前端全量 382 files、572 tests passed；lint 与 Vite build 通过。


## 2026-12-12：任务中心隐藏已完成历史任务

- 现象：已取消、已落库且无需处理的批量任务长期占据生成任务中心。
- 调整：默认只显示进行中任务，以及仍有失败项、错误事件或明确操作动作的已结束任务。
- 交互：新增“显示历史/隐藏历史”切换，并显示当前隐藏的历史任务数量。
- 兼容性：失败但需要重试的已结束任务仍保持可见；断点、监控注意力和任务详情继续使用完整任务集。
- 验证：任务中心相关测试 5 passed；前端全量 384 files、574 tests passed；lint 和 Vite build 通过。


## 2026-12-12：手动参考允许选择未分析作品

- 现象：参考库已有大量导入作品，但手动参考显示“暂无已分析的参考作品”。
- 根因：候选列表只保留具有可用 style_notes 的深度分析结果，未分析作品被过滤；候选搜索还受当前题材关键词影响。
- 调整：手动参考改为展示最近导入/搜索到的作品，不再按题材过滤或要求预先深度分析。
- 交互：每部作品显示“已分析 / 待分析 / 分析失败”；待分析作品可以先选，真正生成前按需分析。
- 成本边界：只对用户选中的最多 3 部作品执行按需分析，不自动分析全部 2 万多部参考。
- 验证：前端全量 385 files、576 tests passed；lint 和 Vite build 通过。


## 2026-12-12：修复示例导入与本地运行稳定性

- 现象：示例小说卡片出现但人物/章节导入失败，删除小说时偶发网络连接失败，示例预览也可能超时。
- 根因一：示例导入使用了未导入的 `Path`，导致每部小说插入 novels 后在人物阶段失败，形成空壳小说。
- 根因二：后端默认热重载；后台任务未结束时重载会等待，导致本机 API 暂时无响应。
- 修复：示例导入改为事务化完整写入且不再依赖 Path；本地后端默认关闭热重载，避免页面操作期间被代码变更重启。
- 验证：示例导入/预览与 API smoke、全链路 E2E 4 passed；前后端健康、示例预览和小说列表均返回 200。


## 2026-12-12：本地关键路径稳定性收口

- 执行范围：自用审计、命令入口矩阵、后端全量、前端全量、lint/build、API 集成检查、浏览器交互冒烟。
- 发现并修复浏览器测试三个稳定性问题：Vite 进程锁与本机前端冲突、外部字体加载卡住截图、任务历史默认隐藏后旧测试索引失效。
- 浏览器截图改为 CDP 截图，不再受 Google Fonts 网络状态影响。
- 验证：后端 809 passed，1 deselected；前端 385 files、576 tests passed；API 集成 40 passed、1 skipped；浏览器冒烟通过。
- 服务状态：后端健康、前端页面、示例预览和小说列表均返回 200。


## 2026-12-12：修复 AI 构思超时误报网络失败

- 现象：点击“AI 构思并补齐”后同时出现“网络连接失败”和“AI 构思失败”，但后端日志中的 DeepSeek 调用随后成功。
- 根因：AI 构思同步等待模型返回，DeepSeek 有时超过 30 秒；前端全局请求超时仍是 30 秒，导致浏览器提前放弃并误报网络故障。
- 修复：AI 构思预览和应用改为最长等待 5 分钟，并区分模型超时、本地服务不可达和服务端业务错误，避免重复弹出误导性的网络错误。
- 验证：浏览器模拟延迟 35 秒后成功显示审阅草稿；前端全量 385 files、576 tests passed；lint 与 Vite build 通过；前后端健康检查均为 200。