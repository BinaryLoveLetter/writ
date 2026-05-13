# ⚙️ 自定义API配置功能说明

## 📅 完成时间: 2026-04-28

---

## 🎯 功能概述

强大的自定义API配置系统，支持：
- ✅ **自动识别提供商** - 根据URL自动判断AI服务提供商
- ✅ **列出可用模型** - 测试成功后显示该提供商的可用模型
- ✅ **一键测试连接** - 验证API配置是否正确
- ✅ **快速填充** - 点击提供商卡片自动填充配置
- ✅ **可视化反馈** - 彩色徽章显示识别结果

---

## 🚀 使用方法

### 1. 访问配置页面

点击导航栏的 **"⚙️ API配置"** 或访问：
```
http://localhost:3001/custom-api
```

---

### 2. 配置API

#### 方式A：快速填充（推荐）
1. 在右侧"支持的提供商"列表中
2. 点击任意提供商卡片
3. 自动填充对应的API URL
4. 输入您的API Key
5. 点击"🧪 测试连接"

#### 方式B：手动输入
1. 在"API URL"输入框中输入端点地址
2. 在"API Key"输入框中输入密钥
3. 系统会自动识别提供商（显示彩色徽章）
4. 点击"🧪 测试连接"

---

### 3. 测试连接

点击 **"🧪 测试连接"** 按钮后：

**成功时**:
- ✅ 显示绿色成功消息
- ✅ 显示识别的提供商名称
- ✅ 列出可用模型列表
- ✅ "💾 保存配置"按钮变为可用

**失败时**:
- ❌ 显示红色错误消息
- ❌ 说明失败原因（密钥无效/连接超时/模型不支持等）
- ❌ "💾 保存配置"按钮保持禁用

---

### 4. 选择模型

测试成功后：
- 在"可用模型"区域会显示模型标签
- **点击任意模型标签**可快速选择
- 或从下拉菜单中选择
- 留空则使用默认模型

---

### 5. 保存配置

点击 **"💾 保存配置"** 按钮：
- 配置保存到localStorage
- 显示成功提示
- 后续AI功能将使用此配置

---

## 📋 支持的提供商

| 提供商 | 图标 | 默认URL |
|--------|------|---------|
| OpenAI | 🟢 | https://api.openai.com/v1 |
| Anthropic Claude | 🔴 | https://api.anthropic.com |
| DeepSeek | 🔵 | https://api.deepseek.com/v1 |
| MiniMax | 🟡 | https://api.minimax.chat/v1 |
| 阿里云通义千问 | 🟠 | https://dashscope.aliyuncs.com/api/v1 |
| SiliconFlow | ⚪ | https://api.siliconflow.cn/v1 |
| 智谱AI | 🟣 | https://open.bigmodel.cn/api/paas/v4 |
| 月之暗面 | 🌙 | https://api.moonshot.cn/v1 |
| 自定义 | ⚙️ | 任意OpenAI兼容API |

---

## 🎨 界面元素说明

### 左侧：配置表单

1. **API URL输入框**
   - 必填项
   - 输入时自动识别提供商
   - 支持任何OpenAI兼容的API端点

2. **API Key输入框**
   - 必填项
   - 密码模式显示（可切换可见）
   - 点击👁️/🙈按钮切换显示

3. **识别的提供商徽章**
   - 彩色边框标识不同提供商
   - 实时更新
   - 未识别时显示灰色

4. **可用模型列表**
   - 测试成功后显示
   - 点击标签快速选择
   - 悬停高亮效果

5. **模型选择下拉框**
   - 包含所有可用模型
   - 可选择"自动选择"

6. **操作按钮**
   - 🧪 测试连接 - 验证配置
   - 💾 保存配置 - 保存成功配置

7. **测试结果区域**
   - 绿色 = 成功
   - 红色 = 失败
   - 显示详细消息

---

### 右侧：提供商列表

- **9个预配置提供商**
- 点击任意卡片自动填充URL
- 显示提供商名称和默认URL
- 悬停时有位移动画

---

## 🔍 自动识别规则

系统根据API URL中的域名自动识别：

```javascript
api.openai.com      → OpenAI 🟢
api.anthropic.com   → Anthropic 🔴
api.deepseek.com    → DeepSeek 🔵
api.minimax.chat    → MiniMax 🟡
aliyuncs.com        → 阿里云 🟠
siliconflow.cn      → SiliconFlow ⚪
bigmodel.cn         → 智谱AI 🟣
moonshot.cn         → 月之暗面 🌙
其他                → 自定义 ⚙️
```

---

## 💡 使用技巧

### 1. MiniMax配置示例
```
API URL: https://api.minimax.chat/v1
API Key: <your-minimax-api-key>
识别结果: MiniMax 🟡
可用模型: abab6.5s-chat, abab6-chat
```

### 2. DeepSeek配置示例
```
API URL: https://api.deepseek.com/v1
API Key: <your-provider-api-key>
识别结果: DeepSeek 🔵
可用模型: deepseek-chat, deepseek-coder
```

### 3. 阿里云通义千问
```
API URL: https://dashscope.aliyuncs.com/api/v1
API Key: <your-provider-api-key>
识别结果: 阿里云 🟠
可用模型: qwen-max, qwen-plus
```

### 4. 自定义OpenAI兼容API
```
API URL: http://your-server:8000/v1
API Key: your-api-key
识别结果: 自定义 ⚙️
可用模型: 取决于您的服务器
```

---

## ⚠️ 常见问题

### Q1: 测试连接失败怎么办？

**检查清单**:
1. ✅ API URL是否正确（注意https/http）
2. ✅ API Key是否完整且有效
3. ✅ 网络连接是否正常
4. ✅ 防火墙是否阻止请求
5. ✅ 提供商服务是否正常

**常见错误**:
- `API密钥无效` → 检查Key是否正确复制
- `连接超时` → 检查网络和URL
- `模型不存在` → 更换可用模型

---

### Q2: 为什么识别的提供商不对？

**可能原因**:
- URL中包含多个匹配关键词
- 使用了非标准域名

**解决方法**:
- 手动选择正确的提供商
- 或使用"自定义"选项

---

### Q3: 可用模型列表为空？

**原因**:
- 测试连接尚未成功
- 提供商不支持模型列表查询

**解决**:
- 先确保测试连接成功
- 手动输入已知模型名称

---

### Q4: 配置保存后在哪里查看？

**当前实现**:
- 保存在浏览器localStorage
- 键名: `custom_api_config`

**查看方法**:
```javascript
// 浏览器控制台
console.log(localStorage.getItem('custom_api_config'))
```

---

### Q5: 如何切换不同的API提供商？

**步骤**:
1. 进入API配置页面
2. 点击新的提供商卡片
3. 输入新的API Key
4. 测试并保存

---

## 🔧 技术实现

### 后端API

**测试连接接口**:
```
POST /api/custom-api/test-connection
Body: {
  "api_key": "xxx",
  "base_url": "https://...",
  "model": "optional"
}
Response: {
  "success": true,
  "message": "✅ 连接成功！",
  "provider": "minimax",
  "available_models": ["abab6.5s-chat"]
}
```

**获取提供商列表**:
```
GET /api/custom-api/providers
Response: {
  "success": true,
  "data": [
    {"id": "openai", "name": "OpenAI", "url": "..."},
    ...
  ]
}
```

### 前端组件

**文件位置**:
- `web/frontend/src/views/CustomAPI.vue`

**核心功能**:
- `autoDetectProvider()` - 自动识别
- `testConnection()` - 测试连接
- `saveConfig()` - 保存配置
- `quickFill()` - 快速填充

---

## 📊 功能对比

| 功能 | 旧版API配置 | 新版自定义API |
|------|------------|--------------|
| 手动输入 | ✅ | ✅ |
| 自动识别 | ❌ | ✅ |
| 模型列表 | ❌ | ✅ |
| 连接测试 | ❌ | ✅ |
| 快速填充 | ❌ | ✅ |
| 可视化反馈 | 基础 | 丰富 |
| 多提供商 | 有限 | 9+ |

---

## 🎯 下一步优化

### 短期
- [ ] 实现真正的配置持久化（后端数据库）
- [ ] 添加配置历史记录
- [ ] 支持多配置切换

### 中期
- [ ] 批量导入/导出配置
- [ ] 配置模板分享
- [ ] API使用统计

### 长期
- [ ] 智能推荐最佳提供商
- [ ] 自动负载均衡
- [ ] 成本优化建议

---

## 📝 更新日志

### v2.0.0 (2026-04-28)
- ✅ 初始版本发布
- ✅ 支持9家主流提供商
- ✅ 自动识别功能
- ✅ 连接测试功能
- ✅ 可用模型展示
- ✅ 快速填充功能

---

**🩸 让AI创作更加灵活自由！**

*如有问题，请查看控制台错误或联系技术支持* 💀⚙️
