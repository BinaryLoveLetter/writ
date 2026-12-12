"""
Web后端主应用 - FastAPI
天章云锦 - AI网文写作系统
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from contextlib import asynccontextmanager
import logging
import sys
import time
import os
from pathlib import Path
from collections import defaultdict

# 添加项目根目录到路径
_PROJECT_ROOT = str(Path(__file__).parent.parent.resolve())
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# 初始化配置
from config import init_config
init_config()

from web.api.routes import novels, chapters, references, api_config, characters, db_management, examples, generator, websocket, presets
from web.api.services import ai_generation, custom_api, auto_backup
from web.api.services.longform_run_worker import longform_run_worker
from web.api.services.revision_batch_worker import revision_batch_worker
from web.database import init_db

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def _env_value(key: str, default: str = "") -> str:
    raw_value = os.environ.get(key, default)
    if raw_value is None:
        return default
    return str(raw_value).strip()


def _env_int(key: str, default: int, min_value: int = None, max_value: int = None) -> int:
    raw_value = _env_value(key, str(default))
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        logger.warning("环境变量 %s 的值[%s]无法解析为整数，已回退到默认值 %s", key, raw_value, default)
        return default
    if min_value is not None and value < min_value:
        logger.warning("环境变量 %s 的值%s低于下限，已回退到下限%s", key, value, min_value)
        return min_value
    if max_value is not None and value > max_value:
        logger.warning("环境变量 %s 的值%s高于上限，已回退到上限%s", key, value, max_value)
        return max_value
    return value


def _env_bool(key: str, default: bool = False) -> bool:
    return _env_value(key, "true" if default else "false").lower() in ("1", "true", "yes", "on", "y")


class SPAStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code != 404:
                raise
            request_path = str(scope.get("path") or "").lstrip("/")
            if path == "api" or path.startswith("api/") or request_path == "api" or request_path.startswith("api/"):
                raise
            if path in {"health", "docs", "openapi.json"} or request_path in {"health", "docs", "openapi.json"}:
                raise
            if "." in Path(path).name:
                raise
            return await super().get_response("index.html", scope)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    try:
        from web.api.services.supabase_db_sync import download_database_snapshot, sync_enabled
        from web.database import DB_PATH

        if sync_enabled() and not DB_PATH.exists():
            logger.info("Supabase DB sync enabled; restoring SQLite snapshot before init_db")
            restore_result = download_database_snapshot(DB_PATH, overwrite=False)
            logger.info("Supabase DB restore result: %s", restore_result)
    except Exception as e:
        logger.error("Supabase DB restore failed before init_db: %s", e, exc_info=True)
        raise

    logger.info("🩸 初始化数据库...")
    init_db()
    
    logger.info("⚙️ 启动自动备份调度器...")
    auto_backup.init_auto_backup()

    logger.info("🧵 恢复低分修订批量任务...")
    recovered_revision_batches = await revision_batch_worker.recover_pending_batches()
    if recovered_revision_batches:
        logger.info("已调度 %s 个低分修订批量任务恢复", len(recovered_revision_batches))

    if _env_bool("LONGFORM_RUN_WORKER_ENABLED", True):
        longform_sweep_limit = _env_int("LONGFORM_RUN_WORKER_LIMIT", 20, 1, 100)
        logger.info("🧭 启动长跑总控巡检 worker...")
        recovered_longform_runs = await longform_run_worker.sweep_once(limit=longform_sweep_limit)
        logger.info(
            "长跑总控启动巡检：扫描 %s 个，更新 %s 个",
            recovered_longform_runs.get("scanned_count", 0),
            recovered_longform_runs.get("changed_count", 0),
        )
        started_longform_worker = longform_run_worker.start(
            interval_seconds=_env_int("LONGFORM_RUN_WORKER_INTERVAL_SECONDS", 60, 10, 3600),
            limit=longform_sweep_limit,
        )
        if started_longform_worker:
            logger.info("长跑总控巡检 worker 已启动")
    
    logger.info("✨ 天章云锦 - AI网文写作系统已启动")
    yield
    # 关闭时清理
    logger.info("⏹️ 停止低分修订批量任务 worker...")
    await revision_batch_worker.shutdown()

    logger.info("⏹️ 停止长跑总控巡检 worker...")
    await longform_run_worker.shutdown()

    logger.info("⏹️ 停止自动备份调度器...")
    auto_backup.shutdown_auto_backup()
    
    logger.info("⚰️  系统关闭")


# 创建FastAPI应用
app = FastAPI(
    title="天章云锦 - AI网文写作系统",
    description="基于AI的自动化网文创作平台",
    version="2.0.0",
    lifespan=lifespan
)

# 配置CORS（允许前端跨域访问）
import hmac

raw_allowed_origins = _env_value(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001"
)
ALLOWED_ORIGINS = [o.strip() for o in raw_allowed_origins.split(",") if o.strip()]

if "*" in ALLOWED_ORIGINS:
    logger.error("安全错误: allow_credentials=True 时不允许使用通配符 Origin '*'")
    ALLOWED_ORIGINS = [o for o in ALLOWED_ORIGINS if o != "*"]
if not ALLOWED_ORIGINS:
    ALLOWED_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)

_rate_limit_store = defaultdict(list)
_rate_limit_last_cleanup = time.time()
RATE_LIMIT_WINDOW = 60
RATE_LIMIT_MAX_REQUESTS = 120
RATE_LIMIT_AI_MAX = 20
RATE_LIMIT_CLEANUP_INTERVAL = 300

AUTH_TOKEN = _env_value("AUTH_TOKEN", "")
ADMIN_TOKEN = _env_value("ADMIN_TOKEN", "")
_AUTH_MODE = bool(AUTH_TOKEN)
if not AUTH_TOKEN:
    logger.warning("=" * 60)
    logger.warning("⚠️  安全警告: AUTH_TOKEN 未设置！")
    logger.warning("⚠️  本地开发模式：所有 API 端点无认证保护")
    logger.warning("⚠️  生产环境请务必设置 AUTH_TOKEN 环境变量")
    logger.warning("=" * 60)
PUBLIC_PATHS = {
    "/", "/health", "/api", "/api/auth/status", "/docs", "/openapi.json",
}
PUBLIC_PREFIXES = (
    "/assets/", "/api/presets",
)
SENSITIVE_PREFIXES = (
    "/api/database/", "/api/config/",
)
SENSITIVE_PATHS = {
    "/api/custom-api/save-config",
}


def _is_public_path(path: str) -> bool:
    if path in PUBLIC_PATHS:
        return True
    for prefix in PUBLIC_PREFIXES:
        if path.startswith(prefix):
            return True
    if path.endswith((".js", ".css", ".ico", ".png", ".jpg", ".svg", ".woff", ".woff2")):
        return True
    return False


def _is_sensitive_path(path: str) -> bool:
    for prefix in SENSITIVE_PREFIXES:
        if path.startswith(prefix):
            return True
    if path in SENSITIVE_PATHS:
        return True
    return False


def _extract_bearer_token(request: Request) -> str:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    if auth_header.startswith("Token "):
        return auth_header[6:].strip()
    return ""


def _token_matches(token: str, expected: str) -> bool:
    return bool(token and expected and hmac.compare_digest(token, expected))


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)

    if _is_public_path(request.url.path):
        return await call_next(request)

    if not AUTH_TOKEN:
        if _is_sensitive_path(request.url.path):
            logger.warning(f"开发模式下访问敏感端点: {request.url.path}")
        return await call_next(request)

    token = _extract_bearer_token(request)

    if not (_token_matches(token, AUTH_TOKEN) or _token_matches(token, ADMIN_TOKEN)):
        return JSONResponse(
            status_code=401,
            content={"detail": "未授权访问，请提供有效的认证令牌"}
        )

    return await call_next(request)


def _cleanup_rate_limit_store():
    global _rate_limit_last_cleanup
    now = time.time()
    if now - _rate_limit_last_cleanup < RATE_LIMIT_CLEANUP_INTERVAL:
        return
    _rate_limit_last_cleanup = now
    expired_keys = []
    for key, timestamps in _rate_limit_store.items():
        _rate_limit_store[key] = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW]
        if not _rate_limit_store[key]:
            expired_keys.append(key)
    for key in expired_keys:
        del _rate_limit_store[key]
    if expired_keys:
        logger.debug(f"清理限流存储: 移除 {len(expired_keys)} 个过期键")


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)

    path = request.url.path
    if path.startswith("/assets/") or path.endswith((".js", ".css", ".ico", ".png", ".jpg", ".svg", ".woff", ".woff2")):
        return await call_next(request)

    client_ip = request.headers.get("X-Real-IP") or request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    now = time.time()

    is_ai_endpoint = "/ai/" in path or "/generator/" in path
    max_requests = RATE_LIMIT_AI_MAX if is_ai_endpoint else RATE_LIMIT_MAX_REQUESTS
    window = RATE_LIMIT_WINDOW

    key = f"{client_ip}:{path if is_ai_endpoint else 'global'}"
    timestamps = _rate_limit_store[key]
    _rate_limit_store[key] = [t for t in timestamps if now - t < window]
    _rate_limit_store[key].append(now)

    if len(_rate_limit_store[key]) > max_requests:
        return JSONResponse(
            status_code=429,
            content={"detail": "请求过于频繁，请稍后再试"}
        )

    _cleanup_rate_limit_store()

    response = await call_next(request)
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"未处理异常 [{request.method} {request.url.path}]: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"}
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

# 注册路由
app.include_router(novels.router, prefix="/api/novels", tags=["小说管理"])
app.include_router(chapters.router, prefix="/api/chapters", tags=["章节管理"])
app.include_router(characters.router, prefix="/api/characters", tags=["角色管理"])
app.include_router(references.router, prefix="/api/references", tags=["参考数据库"])
app.include_router(api_config.router, prefix="/api/config", tags=["API配置"])

# AI服务路由
app.include_router(ai_generation.router, prefix="/api/ai", tags=["AI生成服务"])
app.include_router(custom_api.router, prefix="/api/custom-api", tags=["自定义API配置"])

# 数据库管理路由
app.include_router(db_management.router, prefix="/api/database", tags=["数据库管理"])
app.include_router(examples.router, prefix="/api", tags=["示例数据"])

# 小说生成路由
app.include_router(generator.router, prefix="/api/generator", tags=["一键生成"])

# AI检测与反检测路由
from web.api.routes import detection
app.include_router(detection.router, prefix="/api/detection", tags=["AI检测与反检测"])

# 预设/模板路由
app.include_router(presets.router, prefix="/api/presets", tags=["预设/模板"])

# WebSocket路由
app.include_router(websocket.router, prefix="/api/ws", tags=["WebSocket"])


@app.get("/api")
async def api_root():
    """API根路径"""
    return {
        "success": True,
        "data": {
            "message": "天章云锦 - AI网文写作系统 API",
            "version": "2.0.0",
            "docs": "/docs"
        }
    }


@app.get("/api/auth/status")
async def auth_status(request: Request):
    token = _extract_bearer_token(request)
    if not AUTH_TOKEN:
        return {
            "success": True,
            "data": {
                "auth_required": False,
                "authenticated": True,
                "is_admin": True,
            },
        }
    is_authenticated = _token_matches(token, AUTH_TOKEN) or _token_matches(token, ADMIN_TOKEN)
    return {
        "success": True,
        "data": {
            "auth_required": True,
            "authenticated": is_authenticated,
            "is_admin": _token_matches(token, ADMIN_TOKEN),
        },
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    from web.database import DB_DIR, DB_PATH, BACKUP_DIR

    logs_dir = Path(_env_value("LOG_DIR", str(Path(_PROJECT_ROOT) / "logs")))
    frontend_dist = _FRONTEND_DIST
    checks = {
        "database_dir": {
            "path": str(DB_DIR),
            "exists": DB_DIR.exists(),
            "writable": _path_writable(DB_DIR),
        },
        "database_file": {
            "path": str(DB_PATH),
            "exists": DB_PATH.exists(),
        },
        "backup_dir": {
            "path": str(BACKUP_DIR),
            "exists": BACKUP_DIR.exists(),
            "writable": _path_writable(BACKUP_DIR),
        },
        "logs_dir": {
            "path": str(logs_dir),
            "exists": logs_dir.exists(),
            "writable": _path_writable(logs_dir),
        },
        "frontend_dist": {
            "path": str(frontend_dist),
            "exists": frontend_dist.exists(),
            "index_exists": (frontend_dist / "index.html").exists(),
        },
    }
    blockers = [
        name for name, item in checks.items()
        if item.get("writable") is False
    ]
    return {
        "success": True,
        "data": {
            "status": "healthy" if not blockers else "degraded",
            "theme": "tianzhang_yunjin",
            "mode": "production" if not _env_bool("RELOAD", False) else "development",
            "checks": checks,
            "blockers": blockers,
            "network": {
                "configured_host": _env_value("HOST", "127.0.0.1"),
                "local_only_default": _env_value("HOST", "127.0.0.1") == "127.0.0.1",
            },
            "secret_values_exposed": False,
        }
    }


def _path_writable(path: Path) -> bool:
    current = path if path.exists() else path.parent
    while not current.exists() and current != current.parent:
        current = current.parent
    return os.access(str(current), os.W_OK)


# 挂载静态文件（前端构建产物）- 必须放在所有路由之后
_FRONTEND_DIST = Path(__file__).parent / "frontend" / "dist"

try:
    if _FRONTEND_DIST.exists():
        app.mount("/", SPAStaticFiles(directory=str(_FRONTEND_DIST.resolve()), html=True), name="frontend")
    else:
        logger.warning(f"前端构建产物目录不存在: {_FRONTEND_DIST.resolve()}")
except Exception as e:
    logger.warning(f"前端静态文件挂载失败: {e}")


if __name__ == "__main__":
    import uvicorn
    host = _env_value("HOST", "127.0.0.1")
    port = _env_int("PORT", 8000, 1, 65535)
    reload_mode = _env_bool("RELOAD", False)
    log_level = _env_value("LOG_LEVEL", "info").strip().lower() or "info"
    forwarded_allow_ips = _env_value("FORWARDED_ALLOW_IPS", "127.0.0.1")
    uvicorn.run(
        "web.main:app",
        host=host,
        port=port,
        reload=reload_mode,
        reload_dirs=["web"] if reload_mode else None,
        log_level=log_level,
        proxy_headers=True,
        forwarded_allow_ips=forwarded_allow_ips,
    )
