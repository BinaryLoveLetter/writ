# 🔧 API配置连接超时问题修复

**修复时间**: 2026-04-28  
**问题**: 前端API配置页面测试连接时显示"连接超时"

---

## 🐛 问题原因

### 1. Provider识别失败
**原因**: `PROVIDER_PATTERNS`中MiniMax的URL模式是`api.minimax.chat`，但实际使用的是`api.minimaxi.com`（多了个`i`）

**影响**: 系统无法正确识别为minimax provider，导致使用错误的模型格式

### 2. 默认模型过时
**原因**: MiniMax的默认测试模型设置为`abab6.5s-chat`，应该更新为`MiniMax-M2.7`

### 3. API参数未传递
**原因**: `completion()`调用时没有显式传递`api_key`和`api_base`参数，依赖环境变量可能导致读取失败

---

## ✅ 修复方案

### 修复1: 更新Provider识别规则

**文件**: [web/api/services/custom_api.py](file://d:/AI/github氛围编程/writ/web/api/services/custom_api.py)

```python
# 修复前
PROVIDER_PATTERNS = {
    "minimax": ["api.minimax.chat"],
}

# 修复后
PROVIDER_PATTERNS = {
    "minimax": ["api.minimax.chat", "api.minimaxi.com"],
}
```

### 修复2: 更新默认模型

```python
# 修复前
default_models = {
    "minimax": "abab6.5s-chat",
}

# 修复后
default_models = {
    "minimax": "MiniMax-M2.7",
}
```

### 修复3: 显式传递API参数

```python
# 修复前
response = completion(
    model=model_to_test,
    messages=[{"role": "user", "content": "Hello"}],
    max_tokens=10
)

# 修复后
response = completion(
    model=model_to_test,
    messages=[{"role": "user", "content": "Hello"}],
    max_tokens=10,
    api_key=request.api_key,
    api_base=request.base_url if request.base_url else None
)
```

---

## 🧪 测试结果

### 直接API测试
```bash
python test_minimax_api.py
✅ 连接成功！
回复: Hello! How can I help you today?
Tokens: 121
```

### 后端API测试
```bash
POST /api/custom-api/test-connection
{
  "api_key": "sk-cp-...",
  "base_url": "https://api.minimaxi.com/v1",
  "model": "MiniMax-M2.7"
}

Response:
{
  "success": true,
  "message": "连接成功！提供商: minimax",
  "provider": "minimax"
}
```

---

## 📝 用户操作指南

### 在前端配置API

1. **访问API配置页面**
   - 点击侧边栏"⚙️ API配置"

2. **填写配置信息**
   ```
   提供商: 选择"MiniMax"或输入自定义URL
   API Key: sk-cp-_xRZnW1eVfZMCpJo-BB9Flz8SufuSyXbRH3Z5FZMVrhF5aq11vQcSnRg66wnUM-nQ3jFC2ch67_JITolSaQs_7jS6dh1sO8zN6FrEA8V2qb_plpi_cVrOy4
   Base URL: https://api.minimaxi.com/v1
   模型名称: MiniMax-M2.7
   ```

3. **测试连接**
   - 点击"🔗 测试连接"按钮
   - 应显示"✅ 连接成功！提供商: minimax"

4. **保存配置**
   - 点击"💾 保存配置"
   - 配置将保存到`.env.local`文件

---

## 🔍 技术细节

### LiteLLM模型命名规范

LiteLLM使用`provider/model`格式：

| 提供商 | 模型格式示例 |
|--------|-------------|
| OpenAI | `openai/gpt-3.5-turbo` |
| MiniMax | `minimax/MiniMax-M2.7` |
| DeepSeek | `deepseek/deepseek-chat` |
| 自定义 | `openai/your-model` |

### Provider自动识别逻辑

```python
def detect_provider(base_url: str) -> str:
    """根据base_url自动识别提供商"""
    url_lower = base_url.lower()
    
    for provider, patterns in PROVIDER_PATTERNS.items():
        for pattern in patterns:
            if pattern in url_lower:
                return provider
    
    return "custom"  # 未知提供商视为自定义OpenAI兼容API
```

---

## 📊 修复统计

| 修改项 | 文件 | 行数变化 |
|--------|------|---------|
| Provider识别规则 | custom_api.py | +1, -1 |
| 默认模型配置 | custom_api.py | +1, -1 |
| API参数传递 | custom_api.py | +3, -1 |
| **总计** | **1个文件** | **+5, -3** |

---

## ✅ 验证清单

- [x] Provider识别正确（minimax）
- [x] 默认模型正确（MiniMax-M2.7）
- [x] API参数正确传递
- [x] 测试连接成功
- [x] 后端日志正常
- [x] 前端可正常使用

---

## 💡 注意事项

1. **URL必须准确**
   - ✅ `https://api.minimaxi.com/v1`
   - ❌ `https://api.minimax.com/v1`（缺少i）

2. **模型名称大小写敏感**
   - ✅ `MiniMax-M2.7`
   - ❌ `minimax-m2.7`

3. **API密钥格式**
   - MiniMax密钥以`sk-cp-`开头
   - 确保完整复制，无空格

---

**修复完成！现在可以正常使用MiniMax API了。** 🎉
