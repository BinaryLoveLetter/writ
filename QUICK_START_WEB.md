# 🩸 暗黑哥特网文写作系统 - Web版快速开始

## ✅ 服务已启动！

您的Web服务正在运行：**http://localhost:8000**

---

## 📖 快速使用指南

### 1️⃣ 访问API文档（推荐）
打开浏览器访问：**http://localhost:8000/docs**

这是Swagger UI界面，您可以：
- 📋 查看所有API接口
- 🧪 在线测试每个接口
- 📝 查看请求/响应示例
- 💡 无需编写代码即可测试

### 2️⃣ 测试API接口

#### 创建第一篇小说
在 Swagger UI 中：
1. 找到 `/api/novels/` → `POST`
2. 点击 "Try it out"
3. 填写请求体：
```json
{
  "title": "霸道总裁爱上我",
  "author": "您的笔名",
  "genre": "ceo"
}
```
4. 点击 "Execute"
5. 复制返回的 `novel_id`

#### 获取小说列表
访问 `/api/novels/` → `GET` → "Execute"

#### 创建章节
使用刚才获得的 `novel_id`：
```json
{
  "novel_id": "刚才复制的ID",
  "title": "第一章：初遇",
  "content": "故事从这里开始..."
}
```

### 3️⃣ 使用curl测试

```bash
# 创建小说
curl -X POST "http://localhost:8000/api/novels/" \
  -H "Content-Type: application/json" \
  -d "{\"title\": \"霸道总裁爱上我\", \"author\": \"张三\", \"genre\": \"ceo\"}"

# 获取小说列表
curl "http://localhost:8000/api/novels/"
```

---

## 🎯 当前可用的API

### 📚 小说管理 `/api/novels`
- `GET /` - 获取所有小说
- `GET /{id}` - 获取单个小说
- `POST /` - 创建新小说
- `PUT /{id}` - 更新小说
- `DELETE /{id}` - 删除小说

### 📝 章节管理 `/api/chapters`
- `GET /?novel_id={id}` - 获取章节列表
- `POST /` - 创建章节

### 📖 参考数据库 `/api/references`
- `GET /` - 搜索参考小说
- `POST /` - 添加参考（开发中）

### ⚙️ API配置 `/api/config`
- `GET /` - 获取配置
- `POST /` - 保存配置

---

## 🛠️ 停止服务

在终端按 **Ctrl+C** 停止服务

---

## 📁 数据存放位置

- 数据库文件：`data/novel_writer.db`
- 所有数据自动保存，重启后保留

---

## 🚀 下一步

### 选项1：开发前端界面
我可以为您创建Vue 3前端，包含：
- ✨ 暗黑哥特风格UI
- 📊 仪表板
- ✍️ 章节编辑器
- 🔍 参考数据库搜索
- 🤖 AI生成功能

### 选项2：完善后端功能
- 🔗 集成AI章节生成
- 🔍 智能剧情匹配
- 📝 AI总结生成
- 📊 数据分析

### 选项3：部署到服务器
- 🐳 Docker容器化
- ☁️ 云端部署
- 🔒 HTTPS配置

---

## 💡 提示

- 所有API响应格式：`{"success": true/false, "data": ..., "message": ...}`
- 数据库使用SQLite，无需额外配置
- CORS已配置，支持跨域访问
- 热重载已启用，修改代码自动重启

---

**祝您创作愉快！** 🩸💀⚰️
