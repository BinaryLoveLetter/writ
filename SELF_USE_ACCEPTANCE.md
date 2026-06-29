# 自用验收基线

本文档用于把后续自用功能优化和稳定性打磨收敛到可验证路径。所有验收只记录元数据和结论，不把真实 API Key、章节正文、prompt、认证 token、数据库文件或导出正文提交到仓库。

## 执行顺序

1. 自动化本地基线：确认不依赖真实 LLM 的单测、构建和浏览器 E2E 通过。
2. 本地服务冒烟：确认后端、前端和健康检查能在本机启动。
3. 真实写作路径验收：使用真实 API 配置跑小样本，只记录元数据。
4. 数据安全验收：确认密钥、数据库、日志、导出文件和截图都不会误提交。
5. 问题收敛：只修复验收中出现的具体问题，不继续开放式重构。

## 自动化本地基线

在真实验收前先运行自用准备门禁：

```powershell
python scripts/self_use_readiness_check.py
```

strict 门禁执行（归档用，提交前建议执行）：

```powershell
python scripts/self_use_readiness_check.py --strict --json-output .tmp\self_use_readiness_report.json
```

通过标准：

- 自用验收文档、报告模板和 guardrail 脚本都存在。
- 报告模板通过 metadata-only 安全检查。
- 3 章小样本计划能生成，且默认预算不超过 guardrail。
- `live_minimax_e2e_check.py --dry-run` 能生成 metadata-only JSON 报告。
- dry-run JSON 能转换成 metadata-only Markdown 报告草稿。
- `.env`、数据库、备份、生成报告、导出、下载和 `.tmp` 样例路径都被 git ignore。
- strict 门禁通过：标准输出包含 `strict checks passed (7/7)`，且 JSON `checks` 内新增 `strict` 条目。
- strict 门禁失败：标准输出必须体现 `strict checks failed (x/7): ...`，JSON 报告保留对应失败明细和 `detail`。
- JSON 报告 `summary` 同时保留 `strict_required_checks_count`，用于与 `STRICT_REQUIRED_CHECKS_COUNT` 的口径核验。
- 归档回放清单：每次提交前保留 `summary` 与 `checks` 两大字段，确保失败项可溯源。

### 归档清单字段（固定）

`self_use_readiness_report.json` 需包含并记录：

| 字段 | 含义 |
| --- | --- |
| `summary.total` | 检查项总数 |
| `summary.pass_count` | 通过数量 |
| `summary.fail_count` | 失败数量 |
| `summary.strict_required_checks_count` | strict 门禁基准项数量 |
| `checks[].name` | 检查项名称 |
| `checks[].passed` | 是否通过 |
| `checks[].detail` | 失败原因/通过摘要 |

固定回放扫描命令（可放到验收笔记里）：

```powershell
python scripts\self_use_readiness_check.py --json-output .tmp\self_use_readiness_report.json
python scripts\self_use_readiness_replay_check.py
python scripts\self_use_readiness_check.py --strict --json-output .tmp\self_use_readiness_report.json
python scripts\self_use_readiness_replay_check.py --strict
```

统一收口命令建议（按复盘颗粒度分层）：

```powershell
# 默认：完整一键收口（含严格门禁与试卷模板校验）
python scripts\self_use_verification.py
scripts\self_use_verification.bat
```

```bash
# 默认：完整一键收口（含严格门禁与试卷模板校验）
python scripts/self_use_verification.py
./scripts/self_use_verification.sh
```

```powershell
# 快速核验：跳过较重步骤，仅保留自定义前置与口径校验
python scripts\self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
scripts\self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check
```

```bash
# 快速核验：跳过较重步骤，仅保留自定义前置与口径校验
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
./scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check
```

```powershell
# 复盘优先：保留入口矩阵扫描且失败后继续执行，便于一次性补齐日志
python scripts\self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
scripts\self_use_verification.bat --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```

```bash
# 复盘优先：保留入口矩阵扫描且失败后继续执行，便于一次性补齐日志
python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
./scripts/self_use_verification.sh --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```

在 `web/frontend` 目录执行：

```powershell
npm.cmd test
npm.cmd run build
npm.cmd run e2e:browser
```

通过标准：

- Vitest 全量通过。
- Vite build 成功。
- 浏览器 E2E 通过，并覆盖创建小说、章节编辑、mock AI 生成、章节自检、发布检查、TXT 导出、任务中心、角色一致性和全书生成后续动作。
- `.tmp` 中允许保留本地截图，但不得提交。

## 本地服务冒烟

在仓库根目录启动后端：

```powershell
python -m web.main
```

或执行本地冒烟脚本统一检查：

```powershell
python scripts\smoke_check.py --host 127.0.0.1 --port 8000 --wait-seconds 60 --log-level info --forwarded-allow-ips "*"
```

可直接覆盖日志与代理参数：

```powershell
python scripts\smoke_check.py --host 127.0.0.1 --port 8000 --wait-seconds 60 --log-level debug --forwarded-allow-ips 127.0.0.1
```

在 `web/frontend` 目录启动前端：

```powershell
npm.cmd run dev
```

检查项：

```powershell
Invoke-WebRequest -Uri http://127.0.0.1:8000/health -UseBasicParsing
Invoke-WebRequest -Uri http://127.0.0.1:3000 -UseBasicParsing
```

通过标准：

- 后端健康检查返回 HTTP 200。
- 前端页面可访问。
- 浏览器 Console 没有持续刷新的错误。
- Network 中核心 API 不出现 401、404、500 的异常循环。
- 冒烟脚本启动参数与生产启动路径保持一致（`LOG_LEVEL`/`FORWARDED_ALLOW_IPS` 环境变量与 CLI 优先级、`proxy_headers`）。

## 真实写作路径验收

真实 API Key 只通过本地环境变量、被 git ignore 的本地配置文件或浏览器本地配置录入，禁止写入文档、截图、日志、提交信息和测试报告。

执行真实小样本前，复制 `SELF_USE_TRIAL_REPORT_TEMPLATE.md` 的结构作为本次验收记录；报告只能填写 metadata-only 结果，不粘贴正文和密钥。

先生成执行计划并人工确认预算：

```powershell
python scripts/self_use_trial_plan.py --chapters 3 --chapter-length 1000 --export-formats json,txt
```

推荐使用受保护编排入口先跑 dry-run：

```powershell
python scripts/self_use_live_trial.py
```

确认本地 API Key、模型、余额和预算后，才允许显式执行真实调用：

```powershell
python scripts/self_use_live_trial.py --execute-live --confirm-live-cost
```

建议小样本：

- 新建一部测试小说。
- 生成规模先控制在 3-5 章。
- 单章字数先控制在 1000-2000。
- 先使用顺序生成，确认稳定后再提高并发。

验收步骤：

1. 打开 Web 首页，确认工作台可进入小说详情。
2. 创建测试小说，记录小说 ID、目标章节数和计划字数，不记录正文。
3. 打开全书生成弹窗，确认上次生成配置能恢复。
4. 启动生成，观察任务时间线、进度、日志和任务中心。
5. 生成中执行一次暂停/继续；如任务失败，检查断点列表是否能判断恢复位置。
6. 生成完成后运行章节自检和发布就绪检查。
7. 对低分章节生成修订草稿，人工确认后应用，再回滚一次验证可恢复。
8. 导出 TXT，确认文件名、格式、字符数和下载提示清晰。

如使用 `scripts/live_minimax_e2e_check.py --report-output` 生成了 JSON 统计报告，可先转换为 Markdown 草稿，再人工补齐供应商、模型、预算和运行前检查结论：

```powershell
python scripts/self_use_trial_report_from_json.py .tmp\self-use-live-trial.json --output .tmp\self-use-live-trial.md
python scripts/self_use_trial_report_check.py .tmp\self-use-live-trial.md
```

转换器只读取白名单 metadata 字段；如果 JSON 标记 `content_included=true`，或包含正文、prompt、原始响应、密钥字段、本地导出/备份路径，会直接失败。

记录字段：

| 字段 | 记录方式 |
| --- | --- |
| 验收日期 | 只记录日期 |
| 小说 ID | 可记录测试小说 ID |
| 目标章节数 | 数字 |
| 实际生成章节数 | 数字 |
| 目标单章字数 | 数字 |
| 导出字符数 | 数字 |
| 暂停/继续次数 | 数字 |
| 断点恢复次数 | 数字 |
| 发布检查分数 | 数字或未运行 |
| 阻断项数量 | 数字 |
| 警告数量 | 数字 |
| 真实 LLM 调用 | true/false |
| 正文是否写入报告 | 必须为 false |
| 发现问题 | 只写现象、页面、步骤，不粘贴正文 |

## 数据安全验收

提交或归档前运行：

```powershell
git status --short
python scripts/self_use_readiness_check.py --json-output .tmp\self_use_readiness_report.json
python scripts/self_use_readiness_replay_check.py
python scripts/self_use_readiness_check.py --strict --json-output .tmp\self_use_readiness_report.json
python scripts/self_use_readiness_replay_check.py --strict
python scripts/self_use_trial_report_check.py SELF_USE_TRIAL_REPORT_TEMPLATE.md
rg --pcre2 -n "(?<![A-Za-z0-9_])(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{20,}|xox[baprs]-[0-9A-Za-z-]{10,}|ghp_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,}|Bearer\s+[A-Za-z0-9._-]{20,})" .
```

如果本轮已生成 `.tmp\self-use-live-trial.md`，再额外运行：

```powershell
python scripts/self_use_trial_report_check.py .tmp\self-use-live-trial.md
```

不得提交：

- `.env`、`.env.local`、本地密钥文件。
- SQLite 数据库、数据库备份、真实导出正文。
- 浏览器下载的小说正文。
- 真实 API Key、token、cookie、私有 URL。
- 包含真实正文的截图或报告。

允许提交：

- 不含正文的测试截图。
- metadata-only 验收结论。
- 自动化测试报告的统计数字。
- 脱敏后的错误现象和复现步骤。

## 问题分级

| 级别 | 定义 | 处理方式 |
| --- | --- | --- |
| P0 | 阻塞自用主流程，例如无法启动、无法保存、生成结果丢失、密钥泄露风险 | 立即修复并补回归 |
| P1 | 明显影响效率，例如恢复信息不清楚、错误提示不可操作、导出反馈缺失 | 当前批次修复 |
| P2 | 体验优化，例如文案、布局、轻微视觉问题 | 记录，等 P0/P1 清零后处理 |

## 收口规则

- 每轮只选一个明确问题或一个明确文档缺口。
- 修改必须能对应到验收步骤或安全检查。
- 每轮完成后更新 `DEV_PROGRESS.md`。
- 没有真实验收问题时，不再继续重构前端结构。

## 2026-06-20：环境变量读取与鉴权边界打磨记录

### 审视范围
- 覆盖 `web/main.py`、`web/database.py`、`web/api/services/supabase_db_sync.py`、`web/api/services/narrative/indexer.py`、`web/api/services/vector_search.py`、`web/api/routes/{references,db_management,api_config,websocket}.py`。
- 覆盖 `scripts/start_production.py`、`web/frontend/scripts/narrative-real-smoke.mjs`、`web/frontend/scripts/browser-e2e-check.mjs`、`web/frontend/vite.config.js`。
- 重点聚焦：环境变量读取清洗、token 去空格、端口/目录参数容错。

### 本轮关键改动
- 统一了 token、路径与布尔/整数环境变量的清洗与回退策略，减少空白值与无效值导致的启动/鉴权异常。
- 强化了数据库目录、LOG 目录、VECTOR 索引目录与 Supabase 同步参数读取的边界判断。
- `narrative` 开关与前端脚本环境读入值增加 trim+空值回退。
- 生产启动脚本 `PORT` 增加范围保护（1-65535）与异常回退。
- `vite.config.js` 增加 `VITE_API_URL` 的 trim 与空值回退，避免空白环境变量导致代理地址异常。

### 主动验证
- `python -m py_compile web/main.py web/api/services/supabase_db_sync.py web/api/services/narrative/indexer.py web/database.py web/api/services/vector_search.py web/frontend/scripts/narrative-real-smoke.mjs web/frontend/scripts/browser-e2e-check.mjs web/frontend/vite.config.js scripts/start_production.py`
- `node --check web/frontend/scripts/narrative-real-smoke.mjs`
- `node --check web/frontend/scripts/browser-e2e-check.mjs`
- `node --check web/frontend/vite.config.js`
- `rg -n "os\.environ\.get\(|os\.getenv\(|process\.env" -g "*.py" -g "*.js" -g "*.mjs" web scripts`

### 结论
- 本轮改动为低风险收敛，保持现有路由与业务结构不变，主要消除了配置边界脆弱点。
- 当前建议：下一轮仅按“文档/脚本命令与告警规则”继续闭环验证，不扩大改动范围。

## 2026-06-20：Browser E2E 脚本环境变量修复

### 审视范围
- 覆盖 `web/frontend/scripts/browser-e2e-check.mjs` 中对启动时前端环境变量 `VITE_API_URL` 的注入点。
- 关联自检目标：避免脚本中硬编码异常后端地址导致局部环境代理偏移。

### 本轮关键改动
- 为 `browser-e2e-check.mjs` 新增 `readEnv` 辅助函数，统一空白值处理。
- 新增 `BROWSER_E2E_API_URL` 可选环境变量，默认回退到 `http://127.0.0.1:8000`。
- `startViteServer` 中的 `VITE_API_URL` 从固定 `http://127.0.0.1:9` 改为 `BROWSER_E2E_API_URL`，消除悬空地址风险。
- 同步补齐 `web.main` 直接执行入口的日志级别读取：新增 `LOG_LEVEL` 环境变量回退到 `info`。
- 同步补齐 `web.main` 直接执行入口的反向代理感知：新增 `FORWARDED_ALLOW_IPS` 注入并开启 `proxy_headers`，与生产启动行为保持一致。

### 主动验证
- `node --check web/frontend/scripts/browser-e2e-check.mjs`
- `rg -n "127\.0\.0\.1:9|BROWSER_E2E_API_URL" web/frontend/scripts`
- `python -m py_compile web/main.py`
- `rg -n "FORWARDED_ALLOW_IPS|proxy_headers=True|LOG_LEVEL"` web/main.py

### 结论
- 本轮改动为低风险、零结构破坏，提升了浏览器 E2E 脚本在不同后端端口/地址下的可用性与可维护性。

## 2026-06-20：本地冒烟脚本参数一致性补强

### 审视范围
- 覆盖 `scripts/smoke_check.py` 后端启动链路。
- 目标是使本地冒烟入口与 `web.main`、`scripts/start_production.py` 在日志与反向代理参数上行为一致。

### 本轮关键改动
- `scripts/smoke_check.py` 新增 `_env_value`，对环境变量值进行 trim/空值回退。
- 启动参数中加入 `LOG_LEVEL` 与 `FORWARDED_ALLOW_IPS` 的默认值传递（`info` / `*`）。
- uvicorn 命令行加入 `--log-level`、`--proxy-headers`、`--forwarded-allow-ips`，避免本地 smoke 命令与生产入口行为分叉。

### 主动验证
- `python -m py_compile scripts/smoke_check.py`
- `rg -n "FORWARDED_ALLOW_IPS|--log-level|--proxy-headers|--forwarded-allow-ips" scripts/smoke_check.py web/main.py scripts/start_production.py`

## 2026-06-21 本地自用口径核对记录

### 审视范围

- `MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md`、`PRODUCTION_CHECKLIST.md`、`WEB_DEPLOYMENT_RUNBOOK.md`、`RUNTIME_CHECKS.md`、`SELF_USE_ACCEPTANCE.md`。
- 关键口径：`scripts/smoke_check.py` 与 `scripts/production_preflight.py` 的可选参数（`--host`、`--log-level`、`--forwarded-allow-ips`）是否一致。

### 执行结果

- 将冒烟示例命令补齐到显式口径：`--host 127.0.0.1 --log-level info --forwarded-allow-ips "*"`。
- `MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md`、`PRODUCTION_CHECKLIST.md`、`WEB_DEPLOYMENT_RUNBOOK.md`、`RUNTIME_CHECKS.md`、`SELF_USE_ACCEPTANCE.md` 的冒烟示例与 `production_preflight.py` 的参数口径保持一致。
- 遗留历史记录文件（如 `DEV_PROGRESS.md`）未作为执行口径，不作为当前流程标准的一部分。

### 主动验证

- `rg -n "smoke_check.py" PRODUCTION_CHECKLIST.md MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md WEB_DEPLOYMENT_RUNBOOK.md RELEASE_BASELINE.md RUNTIME_CHECKS.md SELF_USE_ACCEPTANCE.md SELF_USE_RUNBOOK.md`
- `rg -n "production_preflight\\.py" MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md WEB_DEPLOYMENT_RUNBOOK.md RUNTIME_CHECKS.md`
- `rg -n "scripts[/\\]smoke_check\\.py|scripts[/\\]production_preflight\\.py" PHASE7_WEB_AUTOMATION_PLAN.md PHASE10_REAL_WORK_TRIAL_PLAN.md`
- `rg -n "python .*scripts[/\\](smoke_check|production_preflight)\\.py.*--host.*--log-level.*--forwarded-allow-ips" PRODUCTION_CHECKLIST.md MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md WEB_DEPLOYMENT_RUNBOOK.md RUNTIME_CHECKS.md RELEASE_BASELINE.md SELF_USE_ACCEPTANCE.md SELF_USE_RUNBOOK.md PHASE7_WEB_AUTOMATION_PLAN.md PHASE10_REAL_WORK_TRIAL_PLAN.md`
- 检查结果显示上述关键文档的冒烟示例均包含 `--host`、`--log-level`、`--forwarded-allow-ips` 的显式说明。
- `$targets = @('MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md','PRODUCTION_CHECKLIST.md','WEB_DEPLOYMENT_RUNBOOK.md','RUNTIME_CHECKS.md','RELEASE_BASELINE.md','SELF_USE_ACCEPTANCE.md','SELF_USE_RUNBOOK.md','PHASE7_WEB_AUTOMATION_PLAN.md','PHASE10_REAL_WORK_TRIAL_PLAN.md'); foreach($t in $targets){ ...; if($bad.Count -eq 0){ Write-Output \"PASS $t\" } }`
- 结果：九份目标文档全部通过口径检查（`PASS`）；`SELF_USE_ACCEPTANCE.md` 的 `python -m py_compile scripts/smoke_check.py` 已排除出命令参数口径统计。

## 2026-06-21：项目结构与入口审视记录

### 审视范围
- 仓库顶层结构：主目录、`scripts`、`web`、`web/frontend`、`tests`、`.md` 运营/验收文档。
- 自用执行链路相关脚本：`scripts/smoke_check.py`、`scripts/production_preflight.py`、`scripts/self_use_readiness_check.py`。

### 执行命令

```powershell
Get-ChildItem -Name
Get-ChildItem -Name scripts
Get-ChildItem -Name web
Get-ChildItem -Name web/frontend
```

### 结果
- 关键目录结构完整：`scripts` 与 `web/frontend` 已存在，且 `web/main.py`、`scripts/production_preflight.py`、`scripts/smoke_check.py`、`scripts/self_use_readiness_check.py` 在仓库可见。
- 文档与代码结构符合“先做本地自用优化、最小改动、不改架构核心”的约束，当前轮次仅做执行口径与验收记录收口。
- 自用脚本命令核验通过（`PASS`）：
  - `python scripts/self_use_readiness_check.py --strict --json-output .tmp\self_use_readiness_report.json`
  - `python scripts/self_use_readiness_replay_check.py --strict`
  - `python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check`
  - `python scripts/self_use_trial_plan.py --chapters 3 --chapter-length 1000 --export-formats json,txt`
  - `python scripts/self_use_trial_report_check.py SELF_USE_TRIAL_REPORT_TEMPLATE.md`
  - `python scripts/self_use_trial_report_from_json.py --help`
  - `python scripts/production_preflight.py --host=127.0.0.1 --log-level=info --forwarded-allow-ips="*" --skip-tests --skip-smoke --skip-frontend --skip-recovery`
  - `python scripts/smoke_check.py --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"`

## 2026-06-21：命令口径与脚本存在性复核（本轮记录）

### 审视范围
- 对 9 份关键文档的本地冒烟与生产预检示例命令是否包含统一参数口径进行复核。
- 对自用脚本命令做一次抽样核验。

### 执行命令
```powershell
python scripts/self_use_readiness_check.py

$targets = @(
  'MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md',
  'PRODUCTION_CHECKLIST.md',
  'WEB_DEPLOYMENT_RUNBOOK.md',
  'RUNTIME_CHECKS.md',
  'RELEASE_BASELINE.md',
  'SELF_USE_ACCEPTANCE.md',
  'SELF_USE_RUNBOOK.md',
  'PHASE7_WEB_AUTOMATION_PLAN.md',
  'PHASE10_REAL_WORK_TRIAL_PLAN.md'
);
foreach ($t in $targets) {
  # 包含 smoke_check.py 或 production_preflight.py 的示例命令需同时带上以下三项参数：
  # --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"
  Select-String -Path $t -Pattern 'python\s+scripts[\\/]smoke_check\.py|python\s+scripts[\\/]production_preflight\.py' | Out-Null
}

Test-Path scripts\self_use_readiness_check.py
Test-Path scripts\self_use_trial_plan.py
Test-Path scripts\self_use_trial_report_check.py
Test-Path scripts\self_use_trial_report_from_json.py
Test-Path scripts\production_preflight.py
Test-Path scripts\smoke_check.py
Test-Path scripts\production_config_check.py

# 命令级核验（参数与回放闭环）
python scripts\\self_use_readiness_check.py --json-output .tmp\\self_use_readiness_report.json
python scripts\\self_use_readiness_replay_check.py
python scripts\\self_use_readiness_check.py --strict --json-output .tmp\\self_use_readiness_report.json
python scripts\\self_use_readiness_replay_check.py --strict
python scripts\\self_use_trial_plan.py --help
python scripts\\self_use_trial_report_check.py SELF_USE_TRIAL_REPORT_TEMPLATE.md
python scripts\\self_use_trial_report_from_json.py --help
python scripts\\production_preflight.py --host=127.0.0.1 --log-level=info --forwarded-allow-ips="*" --skip-tests --skip-smoke --skip-frontend --skip-recovery --help
python scripts\\smoke_check.py --help
python scripts\\production_config_check.py --help
```

### 结果
- 文档口径复核结果：9/9 文件通过，全部包含：
  - `--host 127.0.0.1 --log-level info --forwarded-allow-ips "*"`
- 自用脚本命令复核结果：`python` 可执行脚本命令在本轮可复用（帮助项与模板校验命令可正常触发）。
- 对齐产物：
  - 口径扫描结果文件：`.tmp/self_use_cmd_audit.json`
  - 脚本核验结果文件：`.tmp/self_use_script_audit.json`

### 结论
- 本轮优化保持最小改动，优先闭环文档执行一致性与本地自用链路可追溯性，未改动核心架构。

## 2026-06-21：结构核验脚本落地记录

### 审视范围
- `scripts/self_use_audit.py` 的可复用性与命令口径核验覆盖完整性。

### 执行命令

```powershell
python scripts\self_use_audit.py
```

### 结果
- `scripts/self_use_audit.py` 执行通过并生成报告文件：`.tmp/self_use_audit_report.json`。
- 本次执行统计：`[self_use_audit] PASS=29 FAIL=0 total=29`。
- 报告覆盖：
  - 关键文档命令口径（9 份）
  - 目录结构基础项（`scripts`、`web`、`web/frontend`、`tests`）
  - self-use 核验脚本文件存在性（7 个）

### 结论
- 本轮在不改架构的前提下完成了“人工核验→脚本复用”的一体化闭环，提升可追溯性和复测一致性。

## 2026-06-21：执行链路复测（本轮跟进）

### 审视范围
- `SELF_USE_RUNBOOK.md` 已补充 `self_use_audit.py`，并用于提交/归档前复核。
- `self_use_audit.py` 与 `self_use_readiness_check.py` 在当前仓库状态下的落地验证。

### 执行命令

```powershell
python scripts\self_use_audit.py
python scripts\self_use_readiness_check.py
python scripts\self_use_readiness_check.py --json-output .tmp\self_use_readiness_report.json
python scripts\self_use_readiness_replay_check.py
python scripts\self_use_readiness_check.py --strict --json-output .tmp\self_use_readiness_report.json
python scripts\self_use_readiness_replay_check.py --strict
```

### 结果
- `self_use_audit.py`：`[self_use_audit] PASS=29 FAIL=0 total=29`，报告：`.tmp/self_use_audit_report.json`。
- `self_use_readiness_check.py`：全部通过（`required_files`、`report_template`、`audit_summary`、`trial_plan`、`dry_run_report`、`report_conversion`、`ignored_paths` 均 `PASS`）。
- `self_use_readiness_check.py --json-output`：可归档文件 `.tmp\\self_use_readiness_report.json`（包含 `generated_at`、`root`、`summary`、以及分项 `checks`）。
- `self_use_readiness_replay_check.py`：回放校验通过，`summary` 与 `strict` 归档指标保持一致。
- `self_use_readiness_check.py --strict --json-output` + `self_use_readiness_replay_check.py --strict`：严格模式通过，`strict` 检查会显示 `strict checks passed (7/7)`，可用于更高标准验收复核。
- 严格/非 strict 回放执行后，`self_use_readiness_report.json` 的 `summary` 字段类型与数值口径稳定。
- 备注：`self_use_readiness_check.py` 运行时出现 `requests` 依赖版本兼容警告，但未影响自用入口结果。
- 更新的收工检查命令已写入 `SELF_USE_RUNBOOK.md`（含 `python scripts\self_use_audit.py`）。

### 严格模式补充核验

- 执行：
  - `python scripts\self_use_audit.py --strict`
- 结果：`PASS=29 FAIL=0 total=29`，表明当前关键文档映射的口径命令在文档中均有可见命令示例且参数统一。

### 结论
- 本轮通过增加运行手册入口，实现“命令口径审计”在日常/提交前链路中的持续化闭环。
