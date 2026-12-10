# 手工待办

这些事项由项目所有者或部署操作人处理。请勿在本文件中记录真实 API
Key、Bearer Token、密码、cookie 或其他私密值。

## 当前复核状态（2026-06-24）

- 本地 Web/API 代码侧快速检查通过：后端 13 passed，前端 Product Workspace 4 passed。
- 当前项目定位已改为本地自用，不准备公网发布。
- 默认配置检查改为 `self-use` profile，缺少 `AUTH_TOKEN`、`ADMIN_TOKEN`、公网 `ALLOWED_ORIGINS`、仓库外 `DB_DIR` 不再阻断当前自用。
- 本地 `.env.local` 存在但未被 Git 跟踪，且已被 `.gitignore` 忽略；不要把其中任何值复制进记录文档。
- 下面的生产待办保留为可选项，只在未来公网或多人共享时执行。

## 本地自用最小执行链路（建议顺序）

### 本地入口命令矩阵（统一口径）

- `start_web.bat` / `./start_web.bat`
  - `--help`、`-h`、`/?`
  - `--smoke-check [参数]`（会透传到 `scripts\smoke_check.py`）
- `start_gui.bat`
  - `--help`、`-h`、`/?`
- `install.bat` / `./install.sh`
  - `--help`、`-h`、`/?`
- `build_exe.bat`
  - `--help`、`-h`、`/?`
- `import_novels.bat`
  - 无参数直接启动交互导入，或传路径（如 `import_novels.bat "D:\novel_folder"`）
  - `--help`、`-h`、`/?`
- `tmp_mini3.bat`
  - `--help`、`-h`、`/?`
- `scripts\self_use_smoke_check.bat` / `./scripts/self_use_smoke_check.sh`
  - `--help`、`-h`、`/?`
- `scripts\self_use_verification.bat` / `./scripts/self_use_verification.sh`
  - `--help`、`-h`、`/?`
- `scripts\self_use_readiness_check.py`、`scripts\self_use_audit.py`、`scripts\self_use_verification.py`
  - 对应 `--help`（Python 参数约定）

建议优先使用对应的本地入口进行日常自用收口，减少环境差异带来的参数漂移。

可选自检：`python scripts/self_use_entry_matrix_check.py`（或 `python scripts/self_use_entry_matrix_check.py --json-output .tmp/self_use_entry_matrix_report.json`）用于一次性校验入口脚本与文档口径是否同步。
如需把该校验放入一键流程，可使用：`python scripts\self_use_verification.py --include-entry-matrix-check`。

- `python scripts\\self_use_readiness_check.py`
- `python scripts\\self_use_audit.py`
- `scripts\\self_use_smoke_check.bat`
  `./scripts/self_use_smoke_check.sh`
- `python scripts\\production_config_check.py --profile self-use --format json`
- `python scripts\\production_preflight.py --port 8000 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"`

说明：`self_use_smoke_check` 默认参数为 `--host 127.0.0.1 --port 8000 --wait-seconds 60 --log-level info --forwarded-allow-ips 127.0.0.1`；如需自定义可改为直接执行 `python scripts\\smoke_check.py ...`。

说明：`scripts\\self_use_audit.py` 会输出 `.tmp\\self_use_audit_report.json`，用于记录命令口径与脚本存在性核验结果。

说明：

- 上述命令用于本地自用场景的自检闭环；未包含远端发布门槛要求。
- `production_preflight.py` 仍可继续用于远端或 CI 场景。

新增：本地验收可一键执行（推荐先用，失败则按失败提示回补单步）：

```powershell
# 默认：完整一键收口（建议常规闭环）
scripts\self_use_verification.bat
python scripts\self_use_verification.py
```

```bash
./scripts/self_use_verification.sh
python scripts/self_use_verification.py
```

如果是快速核验，跳过 strict 与 trial 模版校验：

```powershell
scripts\self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check
python scripts\self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
```

```bash
./scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check
python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
```

如果你需要继续跑完所有步骤做复盘，加入复盘优先命令（含入口矩阵扫描）：

```powershell
python scripts\self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
scripts\self_use_verification.bat --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```

```bash
./scripts/self_use_verification.sh --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```

默认执行到第一条失败会直接退出；如需每条仍按固定顺序继续用于复盘，可追加 `--continue-on-failure`。例如：

```powershell
scripts\self_use_verification.bat --continue-on-failure
python scripts\self_use_verification.py --continue-on-failure
```

```bash
./scripts/self_use_verification.sh --continue-on-failure
python scripts/self_use_verification.py --continue-on-failure
```

## 公网/共享前可选项

- [ ] 在生产进程环境设置 `AUTH_TOKEN`。
  - 原因：缺失时后端会以本地开发模式运行，未启用 API 鉴权。
  - 位置：部署环境变量、进程管理器、容器密钥或托管平台控制台。
  - 密钥处理：仅存放在 Git 外，不得写入提交文件。
  - 验收：`scripts\production_config_check.py` 不再将 `auth.auth_token` 标记为 blocker。

- [ ] 将 `ADMIN_TOKEN` 与 `AUTH_TOKEN` 分开配置。
  - 原因：数据库与 API 配置接口建议使用独立管理员凭据。
  - 位置：部署环境变量、进程管理器、容器密钥或托管平台控制台。
  - 密钥处理：仅存放在 Git 外，不得写入提交文件。
  - 验收：`scripts\production_config_check.py` 将 `auth.admin_token` 显示为通过。

- [ ] 将 `ALLOWED_ORIGINS` 配置为真实部署前端来源。
  - 原因：本地主机默认值适合开发，但不适合远端部署。
  - 位置：生产环境变量。
  - 示例：`https://your-domain.example`。
  - 验收：`scripts\production_config_check.py` 不再报 CORS 警告。

- [ ] 将 `DB_DIR` 指向持久化且可备份的目录。
  - 原因：生产环境 SQLite 不应存放在仓库工作区。
  - 位置：部署环境变量与挂载卷/持久化存储配置。
  - 建议：设置为仓库外的绝对路径，如挂载卷或托管磁盘。
  - 验收：`scripts\production_config_check.py` 显示数据库目录可写。

- [ ] 在任何远端可见前先跑 production preflight。
  - 原因：该命令会聚合 auth、CORS、DB_DIR、LLM 提供商配置、忽略项、前端构建产物、发布脚本与离线故障演练的 blocker/警告/提示。
  - 位置：目标机器项目根目录或部署产物目录。
  - 验收：在目标环境成功执行 `scripts\production_preflight.py --port <port> --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"`，或依次执行 `scripts\production_config_check.py --strict` 与清单中的核验项。

## 服务提供商与内容侧操作

- [ ] 确认 MiniMax 账号配额、计费状态与 API Key 有效性。
  - 原因：真实生成、live 演练与长篇生成会消耗供应商配额。
  - 位置：MiniMax 提供商控制台。
  - 密钥处理：开发环境放在 `.env.local`，生产放在部署密钥；严禁提交。
  - 验收：在可接受小额费用的情况下，运行 `scripts\llm_connection_check.py --live --max-tokens 16 --timeout 45` 验证连通。

- [ ] 修复 Python 环境下的语义检索可用性。
  - 原因：当前本地向量索引存在，但 embedding 模型加载时可能因 `PreTrainedModel` 导入异常回退为关键词检索。
  - 现状诊断：`sentence-transformers` 与 `transformers` 已安装，`FlagEmbedding` 与 `torchvision` 缺失。
  - 处理方式：安装与当前 `torch` 兼容的 `torchvision`，或安装 `FlagEmbedding` 使用 BGE-M3 方案。
  - 密钥处理：该依赖修复不需要 API Key；不要提交下载模型缓存、向量索引文件或环境专属包产物。
  - 验收：访问 `/api/references/vector-index-stats?check_model=true`，确认 `semantic_search_ready=true`，并执行一次语义检索。

- [ ] 在需要时仅运行小规模 live 失败章节重试样本。
  - 原因：M107 已覆盖失败重试的合成场景，M110 报告会给出是否建议真实重试样本。
  - 触发：当新的 live 演练返回具体 `failed_chapter_numbers`，或在最终发布加固且配额/时间允许时运行。
  - 密钥处理：MiniMax 凭据仅放在 `.env.local` 或部署密钥中；不要提交密钥、live 报告、后端日志、数据库、导出文本或供应商载荷。
  - 验收：在 `.tmp` 下以小规模配置运行 `scripts\live_minimax_e2e_check.py --report-output ...`，并检查 `live_retry_decision` 与 `report_sections.manual_intervention`。

- [ ] 用完整样本校准发布就绪阈值。
  - 原因：当前门禁规则可用但仍需基于完整样本做最终阈值核对。
  - 位置：包含完整生成正文的本地数据库。
  - 流程：打开小说详情页人工复核后，在发布就绪面板保存 `manual_verdict`、问题标签、审阅人和备注。
  - 安全：不要在备注中粘贴正文片段、API Key、供应商 Token 或私有账号信息。
  - 验收：执行 `scripts\publish_readiness_check.py --novel-id <novel_id>`，并与人工复核结论比对，使用 `scripts\publish_calibration_report.py --novel-id <novel_id>` 导出 metadata-only 报告。

## 产品方向

- [x] 以 Web/API 作为主产品入口。
  - 决策：新写作流程功能优先在 `web/` 实现。
  - CLI 范围：`main.py` 保持遗留/维护模式，除非有明确兼容性需求不要扩展。
  - 持续维护：`scripts/` 的自动化与发布工具链（包括 production preflight、发布就绪检查、smoke 检查、live MiniMax 演练）。

## 可选后续项

- [ ] 决定是否移除或完整实现遗留的 CLI 标题改写命令。
  - 原因：`python main.py revise title` 目前仍返回“未实现”。
  - 影响：该问题不阻塞 Web 全流程写作主链路。
  - 后续：如保留该命令，需接入标题生成逻辑并补充 CLI 回归用例。
