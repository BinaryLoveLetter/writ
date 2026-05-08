# 天章云锦 - 项目规则

## 项目结构

- 路径: `writ/web/`
- 后端: `writ/web/api/` (FastAPI)
- 前端: `writ/web/frontend/` (Vue.js)
- 数据库: `writ/data/novel_writer.db`
- 配置: `writ/config.py`, `writ/llm_client.py`
- 依赖: litellm, pydantic v2, lxml, vector_search 等
- 启动: `cd web && python -m uvicorn web.main:app`

## 代码检查命令

- 后端: `cd writ && python -m pytest tests/`
- 前端: `cd writ/web/frontend && npm run lint`
