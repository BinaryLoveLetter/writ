# 本地自用与可选生产上线操作流程

这份文档记录当前本地自用口径，以及未来如果要公网或多人共享时才需要亲自完成的生产部署配置。不要把真实 API Key、访问 token、Cookie、密码或带密钥的私有 URL 写进本仓库。

## 当前状态

- 代码基线：最新记录已同步到 M166。
- 本地开发环境可以运行。
- 2026-06-11 本地快速验证：后端重点测试 13 passed，前端 Product Workspace 测试 4 passed。
- 当前定位：本地自用，不准备公网发布。
- 默认配置检查使用 `self-use` profile，不再因为缺少 `AUTH_TOKEN`、`ADMIN_TOKEN`、公网 `ALLOWED_ORIGINS`、仓库外 `DB_DIR` 阻断当前使用。
- 如果未来要公网或多人共享，必须先配置生产环境密钥、CORS 和持久化数据目录，并运行 `scripts\production_config_check.py --profile production --strict`。
- `.env.local` 只用于本地且已被 Git 忽略，不要把里面的任何值写入本文档或提交到仓库。

## 本地自用准备

1. 保留 `.env.local` 在本地使用，不提交。
2. 启动后只在本机或可信内网访问。
3. 如果只是本机使用，可以继续使用默认 localhost CORS 和仓库内 `data/`。
4. 定期备份 `data/`，尤其是保存了重要作品之后。

## 可选生产上线准备

以下内容只在未来要公网或多人共享时需要：

1. 部署方式：
   - Docker / Docker Compose，或
   - Windows / Linux 服务器直接运行 Python。
2. Web/API 的访问域名或私有访问地址。
3. 两个不同的高强度随机 token：
   - `AUTH_TOKEN`：普通 API 访问令牌。
   - `ADMIN_TOKEN`：数据库、配置等敏感操作令牌。
4. 一个仓库目录外的持久化数据目录：
   - Windows 示例：`D:\writ-data`
   - Linux 示例：`/var/lib/writ`
   - Docker Compose 默认使用 `writ-data` volume，并映射到容器内 `/data`。
5. 生产 LLM 配置：
   - `LLM_PROVIDER`
   - `LLM_API_KEY`
   - `LLM_MODEL`
   - 可选 `LLM_BASE_URL`

## 生成生产 Token

在服务器或本机终端运行两次：

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

把第一次输出作为 `AUTH_TOKEN`，第二次输出作为 `ADMIN_TOKEN`。

规则：

- 两个 token 不要相同。
- 不要提交到 git。
- 只放在服务器环境变量、部署平台密钥管理、或已被 `.gitignore` 忽略的生产环境文件里。

## 方案 A：Docker 部署

适合服务器已经安装 Docker 和 Docker Compose 的情况。

1. 从模板创建生产环境文件：

```powershell
Copy-Item .env.production.example .env.production
```

2. 编辑 `.env.production`，把占位值换成真实值。

需要填写的变量：

| 变量 | 应填写内容 |
| --- | --- |
| `LLM_PROVIDER` | `minimax` |
| `LLM_API_KEY` | 生产 LLM API Key |
| `LLM_MODEL` | 生产模型名 |
| `LLM_BASE_URL` | `https://api.minimaxi.com/v1` |
| `AUTH_TOKEN` | 生成的普通访问 token |
| `ADMIN_TOKEN` | 生成的管理员 token |
| `ALLOWED_ORIGINS` | 浏览器实际访问的生产域名 |

注意：

- `.env.production` 必须保持未跟踪状态。
- 简单值通常不需要加引号。
- 多个允许来源用英文逗号分隔，不要使用通配符。
- 示例来源值：`https://your-domain.example,https://www.your-domain.example`

3. 构建并启动：

```powershell
docker compose --env-file .env.production up -d --build
```

4. 检查容器状态和日志：

```powershell
docker compose ps
docker compose logs -f writ
```

5. 在同一个部署环境里跑生产配置检查：

```powershell
docker compose exec writ python scripts/production_config_check.py --strict
```

期望结果：

- 没有 blocker。
- 最好没有 warnings。

6. 从容器外跑 smoke check：

```powershell
python scripts/smoke_check.py --port 8000 --wait-seconds 90 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"
```

可选参数（与 `scripts/production_preflight.py` 使用一致）：

- `--host`：默认 `127.0.0.1`，用于绑定监听地址。
- `--log-level`：默认 `info`，用于日志级别。
- `--forwarded-allow-ips`：默认 `*`，用于允许的反向代理 IP。
- `--port` / `--wait-seconds`：保留现有默认行为。

7. 浏览器访问部署地址并确认：

- `/health` 正常。
- Web 页面能打开。
- 刷新 `/batches` 不会 404。
- 如果接口暴露在公网，受保护 API 请求要携带 `Authorization: Bearer <AUTH_TOKEN>`。

## 方案 B：直接运行 Python

适合你在 Windows 或 Linux 服务器上直接启动项目。

1. 安装前端依赖并构建前端：

```powershell
cd web\frontend
npm ci
npm run build
cd ..\..
```

2. 在当前 shell 或服务管理器里设置生产环境变量。

PowerShell 临时会话示例：

```powershell
$env:AUTH_TOKEN="<your-generated-auth-token>"
$env:ADMIN_TOKEN="<your-generated-admin-token>"
$env:ALLOWED_ORIGINS="https://your-domain.example"
$env:DB_DIR="D:\writ-data"
$env:LOG_DIR="D:\writ-logs"
$env:LLM_PROVIDER="minimax"
$env:LLM_MODEL="<your-production-model-name>"
$env:LLM_BASE_URL="https://api.minimaxi.com/v1"
$env:HOST="0.0.0.0"
$env:PORT="8000"
```

同一个 shell 或服务管理器里还要设置 `LLM_API_KEY`。为了避免把真实值留在共享记录里，可以用下面这种临时输入方式：

```powershell
Set-Item -Path Env:LLM_API_KEY -Value "<your-production-provider-key>"
```

Linux shell 示例：

```bash
export AUTH_TOKEN="<your-generated-auth-token>"
export ADMIN_TOKEN="<your-generated-admin-token>"
export ALLOWED_ORIGINS="https://your-domain.example"
export DB_DIR="/var/lib/writ"
export LOG_DIR="/var/log/writ"
export LLM_PROVIDER="minimax"
export LLM_MODEL="<your-production-model-name>"
export LLM_BASE_URL="https://api.minimaxi.com/v1"
export HOST="0.0.0.0"
export PORT="8000"
```

同一个 shell 或服务管理器里还要设置 `LLM_API_KEY`。Linux 临时输入示例：

```bash
read -rsp "LLM_API_KEY: " LLM_API_KEY
export LLM_API_KEY
```

3. 如果服务用户没有权限自动创建目录，先创建数据和日志目录。

Windows：

```powershell
New-Item -ItemType Directory -Force D:\writ-data,D:\writ-logs
```

Linux：

```bash
sudo mkdir -p /var/lib/writ /var/log/writ
sudo chown -R <service-user>:<service-user> /var/lib/writ /var/log/writ
```

4. 在同一个环境里跑生产预检：

```powershell
python scripts\production_config_check.py --strict
```

5. 启动生产服务：

```powershell
python scripts\start_production.py
```

6. 另开一个终端跑 smoke check：

```powershell
python scripts\smoke_check.py --port 8000 --wait-seconds 90 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"
```

可选参数（与 `scripts/production_preflight.py` 使用一致）：

- `--host`：默认 `127.0.0.1`，用于绑定监听地址。
- `--log-level`：默认 `info`，用于日志级别。
- `--forwarded-allow-ips`：默认 `*`，用于允许的反向代理 IP。
- `--port` / `--wait-seconds`：保留现有默认行为。

## 反向代理和 HTTPS

如果服务暴露到公网，必须放到 HTTPS 后面。

参考配置：

- `deploy/nginx-writ.example.conf`

检查点：

- TLS 在反向代理层终止。
- 反向代理转发到 `127.0.0.1:8000` 或容器端口。
- 保留 `Host`、`X-Forwarded-For`、`X-Forwarded-Proto`。
- `ALLOWED_ORIGINS` 填浏览器最终访问的域名，不填内部代理地址。

## 上线前最终检查

公开发布前执行：

```powershell
python scripts\production_config_check.py --strict
python scripts\production_preflight.py --port 8000 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"
```

确认：

- `AUTH_TOKEN` 已设置，且足够强。
- `ADMIN_TOKEN` 已设置，并且不同于 `AUTH_TOKEN`。
- `ALLOWED_ORIGINS` 包含真实生产域名，且不包含 `*`。
- `DB_DIR` 指向仓库外、可持久化、可备份的目录。
- `.env.local`、`.env.production`、日志、数据库、导出文件、截图、`.tmp` 报告没有被暂存或提交。
- 前端生产构建存在于 `web/frontend/dist`。
- `/health`、`/api`、`/`、`/batches` 部署后都能访问。
- 已有 SQLite 数据库和 WAL 文件的备份方案。

## 备份和回滚

更新生产前先备份：

```powershell
python scripts\backup_db.py --list
python scripts\backup_db.py
```

尽量把备份放在仓库目录外。

如果部署失败：

1. 停止新进程或新容器。
2. 恢复上一版镜像或代码。
3. 只有当失败部署改动了生产数据时，才恢复数据库备份。
4. 重新运行 smoke check。

## 不要做这些事

- 不要提交 `.env.production`、`.env.local`、数据库、日志或导出文件。
- 不要设置 `ALLOWED_ORIGINS=*`。
- 不要在没有 `AUTH_TOKEN` 的情况下暴露后端。
- 不要让 `ADMIN_TOKEN` 等于 `AUTH_TOKEN`。
- 不要把生产数据长期放在 git 仓库目录下。
