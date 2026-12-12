# 自用运行手册

本文档用于本地自用，不面向公开发布。目标是让日常写作、验收、备份和故障定位有固定入口。真实 API Key、认证 token、数据库、导出正文和本地日志不得提交到仓库。

## 日常启动

在仓库根目录启动后端：

```powershell
python -m web.main
```

或执行本地冒烟脚本进行一键基线验证：

```powershell
python scripts\smoke_check.py --host 127.0.0.1 --port 8000 --wait-seconds 60 --log-level info --forwarded-allow-ips "*"
```

你也可以改为直接执行本地入口：

```powershell
scripts\self_use_smoke_check.bat
# 或（Unix/Linux/Mac）
./scripts/self_use_smoke_check.sh
```

与以下命令等价：

```bash
python scripts\smoke_check.py --host 127.0.0.1 --port 8000 --wait-seconds 60 --log-level info --forwarded-allow-ips "*"
```

参数说明：`--log-level` 与 `--forwarded-allow-ips` 可直接覆盖环境变量，未传时回退到 `LOG_LEVEL` 与 `FORWARDED_ALLOW_IPS`，默认值分别为 `info`、`*`。

在 `web/frontend` 目录启动前端：

```powershell
npm.cmd run dev
```

默认访问：

- 后端健康检查：`http://127.0.0.1:8000/health`
- API 文档：`http://127.0.0.1:8000/docs`
- 前端页面：`http://127.0.0.1:3000`

如前端端口被占用，以 Vite 控制台显示的实际端口为准。

## 推荐本地环境变量

只在本机设置，不写入仓库：

| 变量 | 用途 | 自用建议 |
| --- | --- | --- |
| `AUTH_TOKEN` | API 和 WebSocket 访问令牌 | 本机默认不设置；只有暴露到局域网或公网时才设置 |
| `ADMIN_TOKEN` | 数据库管理、API 配置等管理接口令牌 | 本机管理功能默认可用；远程部署时必须设置 |
| `ALLOWED_ORIGINS` | CORS 允许来源 | 写明确地址，不使用 `*` |
| `DB_DIR` | SQLite 数据目录 | 建议指向仓库外或可备份目录 |
| `LOG_LEVEL` | 后端日志级别 | 常用 `info`，排错时可设 `debug` |
| `FORWARDED_ALLOW_IPS` | 反向代理白名单 | 默认 `*`，生产/代理场景按部署实际值设置 |
| `VITE_API_URL` | 前端请求后端地址 | 本地通常为 `http://127.0.0.1:8000/api` |

PowerShell 临时设置示例：

```powershell
$env:AUTH_TOKEN="只放在本地的长随机字符串"
$env:ADMIN_TOKEN="只放在本地的另一个长随机字符串"
$env:ALLOWED_ORIGINS="http://127.0.0.1:3000,http://localhost:3000"
$env:DB_DIR="D:/writ-local-data"
```

不要把这些真实值复制到文档、提交信息、截图或聊天记录。

## API Key 配置

优先通过 Web 的 API 配置页面录入。配置后检查：

- 供应商处于启用状态。
- Base URL 和模型名称来自供应商官方页面或你自己的兼容服务。
- 测试连接失败时，先看余额、模型名、网络代理和 Base URL。
- 不把 `.env.local`、用户目录配置文件或任何真实 key 文件加入 git。

如果需要手工配置，只记录变量名和路径，不记录真实值。

## 数据与备份

默认数据库在 `data/novel_writer.db`，备份目录通常在 `data/backups/`。如果设置了 `DB_DIR`，以该目录为准。

建议：

1. 正式写作前设置固定 `DB_DIR`。
2. 每次真实生成前做一次数据库备份。
3. 每次大批量修订或恢复前再做一次备份。
4. 每周把 `DB_DIR` 整体复制到仓库外的备份位置。

PowerShell 备份示例：

```powershell
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
Copy-Item -Path "D:/writ-local-data" -Destination "D:/writ-backups/writ-data-$stamp" -Recurse
```

不得提交：

- `data/*.db`
- `data/backups/*`
- 真实导出 TXT/Markdown/JSON 正文
- 真实写作截图和包含正文的报告

## 日常验收命令

自用真实验收准备检查，在仓库根目录执行：

```powershell
.venv\Scripts\python.exe scripts\self_use_readiness_check.py
```

如需归档门禁结果，可增加：

```powershell
python scripts\self_use_readiness_check.py --json-output .tmp\self_use_readiness_report.json
```

如需严格核验，增加：

```powershell
python scripts\self_use_readiness_check.py --strict --json-output .tmp\self_use_readiness_report.json
```

该命令只做本地离线检查，不读取 API Key、不访问数据库、不调用真实 LLM。报告字段示例包含 `generated_at`、`root`、`summary`、`checks`，其中 `summary` 保留 `total/pass_count/fail_count/strict_required_checks_count`，用于归档快速决策。严格模式额外会输出 `strict` 项，明示关键门禁命中比例（如 `strict checks passed (7/7)`；失败时为 `strict checks failed (x/7): ...`）。输出中的 `audit_summary` 会同步复核 `self_use_audit.py` 的 `summary` 指标，确保脚本/文档链路无遗留失败。

### 归档清单字段（固定）

`self_use_readiness_report.json` 需包含并记录：

- `summary.total`：检查项总数
- `summary.pass_count`：通过数量
- `summary.fail_count`：失败数量
- `summary.strict_required_checks_count`：strict 门禁基准项数量
- `checks[].name`：检查项名称
- `checks[].passed`：是否通过
- `checks[].detail`：失败原因/通过摘要

固定回放扫描命令（可放到归档备注）：

```powershell
python scripts\self_use_readiness_check.py --json-output .tmp\self_use_readiness_report.json
python scripts\self_use_readiness_replay_check.py
python scripts\self_use_readiness_check.py --strict --json-output .tmp\self_use_readiness_report.json
python scripts\self_use_readiness_replay_check.py --strict
```

补充执行：记录命令口径与文件存在性（可复现审计）：

```powershell
python scripts\self_use_audit.py
```

需要更严格校验（要求关键文档出现对应命令）时可使用：

```powershell
python scripts\self_use_audit.py --strict
```

后端稳定基线，在仓库根目录执行：

```powershell
.venv\Scripts\python.exe -m pytest -q
```

前端稳定基线，在 `web/frontend` 执行：

```powershell
npm.cmd test
npm.cmd run build
npm.cmd run e2e:browser
```

这些命令不应调用真实 LLM。真实 API 验收按 `SELF_USE_ACCEPTANCE.md` 的小样本路径单独执行。

## 真实写作最小流程

1. 启动后端和前端。
2. 在 API 配置页确认供应商、Base URL、模型和余额。
3. 运行自用准备门禁：

```powershell
python scripts/self_use_readiness_check.py
```

4. 生成执行计划并确认预算：

```powershell
python scripts/self_use_trial_plan.py --chapters 3 --chapter-length 1000 --export-formats json,txt
```

5. 先使用受保护编排入口跑 dry-run：

```powershell
python scripts/self_use_live_trial.py
```

6. 确认本地 API Key、模型、余额和预算后，再显式执行真实调用：

```powershell
python scripts/self_use_live_trial.py --execute-live --confirm-live-cost
```

7. 如需要手工操作浏览器流程，创建一部测试小说。
8. 使用 3-5 章、每章 1000-2000 字的小样本启动全书生成。
9. 观察任务时间线、任务中心、日志和断点列表。
10. 生成完成后运行章节自检、发布就绪检查和 TXT 导出。
11. 如生成了 live JSON 统计报告，转换为 metadata-only Markdown 草稿：

```powershell
python scripts/self_use_trial_report_from_json.py .tmp\self-use-live-trial.json --output .tmp\self-use-live-trial.md
python scripts/self_use_trial_report_check.py .tmp\self-use-live-trial.md
```

12. 只记录章节数、字数、分数、阻断项、警告数、导出字符数和问题现象。

真实验收记录使用 `SELF_USE_TRIAL_REPORT_TEMPLATE.md`。填写时只保留 metadata-only 结论，不粘贴正文、prompt、密钥或私有路径。

## 常见故障定位

| 现象 | 优先检查 |
| --- | --- |
| 前端打不开 | Vite 端口、浏览器 Console、`npm.cmd run dev` 输出 |
| API 401 | `AUTH_TOKEN` 是否一致，浏览器本地 token 是否过期 |
| 管理接口不可用 | `ADMIN_TOKEN` 是否设置，前端是否传入管理 token |
| WebSocket 无进度 | `AUTH_TOKEN`、后端日志、浏览器 Network 的 WebSocket 状态 |
| 生成启动失败 | API 配置、余额、模型名、Base URL、生成配置范围 |
| 任务中断 | 任务中心、断点列表、后端日志、数据库是否可写 |
| 导出被阻断 | 发布就绪检查的 blockers 和 warnings |
| 数据丢失风险 | 先停止服务，再备份 `DB_DIR`，不要直接编辑 SQLite 文件 |

## 收工检查

每次准备提交或归档前，在仓库根目录执行：

```powershell
git status --short
git diff --check
python scripts/self_use_readiness_check.py --json-output .tmp\self_use_readiness_report.json
python scripts/self_use_readiness_replay_check.py
python scripts/self_use_readiness_check.py --strict --json-output .tmp\self_use_readiness_report.json
python scripts/self_use_readiness_replay_check.py --strict
python scripts/self_use_audit.py
python scripts/self_use_audit.py --strict
python scripts/self_use_trial_report_check.py SELF_USE_TRIAL_REPORT_TEMPLATE.md
rg --pcre2 -n "(?<![A-Za-z0-9_])(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{20,}|xox[baprs]-[0-9A-Za-z-]{10,}|ghp_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,}|Bearer\s+[A-Za-z0-9._-]{20,})" .
```

统一收口建议（推荐执行模板）：

```powershell
# 默认：完整一键收口（建议作为常规闭环起点）
scripts\self_use_verification.bat
# 或（Unix/Linux/Mac）
scripts/self_use_verification.sh
# 或直接执行统一 python 入口
python scripts/self_use_verification.py
```

```powershell
# 快速核验：仅保留轻量门禁
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
scripts\self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check
# 或（Unix/Linux/Mac）
scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check
```

```powershell
# 复盘优先：含入口矩阵扫描且失败后继续执行，便于一次性补齐日志
python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
scripts\self_use_verification.bat --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
# 或（Unix/Linux/Mac）
scripts/self_use_verification.sh --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```

默认执行到第一条失败会直接退出；如需每条仍按固定顺序继续用于复盘，请在上面任一命令追加 `--continue-on-failure`。

```powershell
scripts\self_use_verification.bat --continue-on-failure
python scripts\self_use_verification.py --continue-on-failure
```

如果本轮已生成 `.tmp\self-use-live-trial.md`，再额外运行：

```powershell
python scripts/self_use_trial_report_check.py .tmp\self-use-live-trial.md
```

如果命中真实密钥或正文文件，先停止提交，删除或迁移敏感文件，再重新检查。

## 相关文档

- `SELF_USE_ACCEPTANCE.md`：自用验收基线。
- `SELF_USE_TRIAL_REPORT_TEMPLATE.md`：真实写作小样本 metadata-only 报告模板。
- `DATABASE_MIGRATION_GUIDE.md`：数据库迁移和备份细节。
- `API_CONFIG_GUIDE.md`：API 配置页面说明。
- `RUNTIME_CHECKS.md`：完整自动化验证层级。
- `DEV_PROGRESS.md`：开发进度和每轮验证记录。
