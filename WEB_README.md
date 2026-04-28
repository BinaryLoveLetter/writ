# 🩸 暗黑哥特网文写作系统 - Web版

基于 **FastAPI + SQLite** 的Web端网文创作平台

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install fastapi uvicorn sqlalchemy pydantic python-dotenv
```

### 2. 启动后端服务

```bash
python -m web.main
```

服务将在 `http://localhost:8000` 启动

### 3. 访问API文档

打开浏览器访问：`http://localhost:8000/docs`

您将看到Swagger UI界面，可以测试所有API接口。

## 📁 项目结构

```
writ/
├── web/                    # Web后端
│   ├── main.py            # FastAPI主应用
│   ├── database.py        # 数据库管理
│   └── api/
│       └── routes/        # API路由
│           ├── novels.py      # 小说管理
│           ├── chapters.py    # 章节管理
│           ├── references.py  # 参考数据库
│           └── api_config.py  # API配置
├── models/                # 数据模型
├── business/             # 业务逻辑
├── llm_client/          # LLM客户端
└── prompts/             # Prompt模板
```

## 🔌 API接口

### 小说管理 `/api/novels`
- `GET /` - 获取小说列表
- `GET /{id}` - 获取小说详情
- `POST /` - 创建新小说
- `PUT /{id}` - 更新小说
- `DELETE /{id}` - 删除小说

### 章节管理 `/api/chapters`
- `GET /?novel_id={id}` - 获取章节列表
- `POST /` - 创建章节
- `PUT /{id}` - 更新章节内容

### 参考数据库 `/api/references`
- `GET /` - 搜索参考小说
- `POST /` - 添加参考小说
- `GET /{id}/summary` - 生成AI总结

### API配置 `/api/config`
- `GET /` - 获取配置
- `POST /` - 保存配置

## 🎨 前端开发（待实现）

目前后端已完成，您可以：

1. **使用Swagger UI测试API**
   - 访问 `http://localhost:8000/docs`
   
2. **自行开发前端**
   - 推荐使用 Vue 3 + Vite
   - 或 React + Vite
   - 暗黑哥特风格CSS已准备好

3. **使用Postman/Apifox测试**
   - Base URL: `http://localhost:8000/api`

## 📝 示例请求

### 创建小说
```bash
curl -X POST "http://localhost:8000/api/novels/" \
  -H "Content-Type: application/json" \
  -d '{"title": "霸道总裁爱上我", "author": "张三", "genre": "ceo"}'
```

### 获取小说列表
```bash
curl "http://localhost:8000/api/novels/"
```

## 🔧 开发说明

### 数据库
- 使用SQLite，数据库文件位于 `data/novel_writer.db`
- 自动创建表结构

### CORS
- 已配置允许所有域（开发环境）
- 生产环境应限制具体域名

### 静态文件
- 前端构建产物放在 `web/frontend/dist/`
- 会自动挂载到根路径

## 🎯 下一步

1. ✅ 后端API完成
2. ⏳ 前端界面开发
3. ⏳ AI功能集成
4. ⏳ Docker部署

## 💡 提示

- 查看 `http://localhost:8000/docs` 了解完整API
- 所有响应格式：`{"success": true/false, "data": ..., "message": ...}`
- 错误会返回标准HTTP状态码

---

**主题**: 🩸 暗黑哥特 | 💀 血色边框 | ⚰️ 阴森氛围
