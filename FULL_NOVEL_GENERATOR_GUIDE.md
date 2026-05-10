# 🚀 一键生成长篇小说 - 专业完整版

**版本**: v3.0.0  
**实现日期**: 2026-04-28  
**状态**: ✅ 已完成核心功能

---

## 📋 功能概述

本系统实现了**一键生成整部长篇小说**的专业级功能，具备以下特性：

### ✨ 核心特性

1. **智能批量生成**
   - 支持1-500章批量生成
   - 可配置每章字数（1000-10000字）
   - 创意度调节（0-1）

2. **并发控制**
   - 可配置并发数（1-10）
   - API限流保护（防止触发频率限制）
   - 智能任务调度

3. **断点续传**
   - 每5章自动保存检查点
   - 意外中断后可继续
   - 进度持久化

4. **质量保障**
   - AI感检测（简化版）
   - 连贯性检查
   - 一致性验证
   - 低质量章节自动重试

5. **实时监控**
   - 实时进度显示（百分比）
   - 预计剩余时间
   - 生成日志滚动显示
   - Token使用统计

6. **成本控制**
   - 预估成本计算
   - Token使用统计
   - 失败章节不计费

---

## 🏗️ 技术架构

### 后端组件

#### 1. 数据模型层 (`novel_generator.py`)

```python
# 核心数据模型
- TaskStatus: 任务状态枚举
- ChapterQuality: 章节质量评估
- GenerationConfig: 生成配置
- TaskProgress: 任务进度
- GenerationResult: 生成结果
```

**关键类**：
- `ProgressTracker`: 进度追踪器（线程安全）
- `CheckpointManager`: 断点续传管理器
- `RateLimiter`: API限流器

#### 2. 生成引擎层 (`chapter_engine.py`)

```python
class ChapterGenerationEngine:
    - generate_single_chapter(): 生成单个章节
    - _get_generation_context(): 获取上下文
    - _call_ai_api(): 调用AI API
    - _check_quality(): 质量检查
    - _save_chapter(): 保存到数据库
```

**核心流程**：
1. API限流控制
2. 获取上下文（大纲、角色、前文摘要）
3. 调用AI生成
4. 质量检查
5. 保存数据库
6. 更新统计

#### 3. 任务管理层 (`task_manager.py`)

```python
class BackgroundTaskManager:
    - start_full_novel_generation(): 启动任务
    - _execute_generation(): 执行生成
    - get_task_status(): 获取状态
    - cancel_task(): 取消任务
```

**并发策略**：
```python
semaphore = asyncio.Semaphore(config.max_concurrent)
async with semaphore:
    result = await generate_single_chapter(...)
```

#### 4. API路由层 (`generator.py`)

```
POST /api/generator/start          # 启动生成
GET  /api/generator/status/{id}    # 查询状态
POST /api/generator/cancel/{id}    # 取消任务
POST /api/generator/pause/{id}     # 暂停任务
POST /api/generator/continue/{id}  # 继续任务
GET  /api/generator/tasks          # 任务列表
```

### 前端组件

#### FullNovelGenerator.vue

**功能模块**：
1. 配置表单
   - 总章节数
   - 每章字数
   - 创意度滑块
   - 并发数
   - 质量检查开关

2. 进度显示
   - 进度条（百分比）
   - 完成/失败章节数
   - 预计剩余时间
   - 实时日志

3. 控制按钮
   - 开始生成
   - 恢复断点
   - 暂停任务
   - 继续任务
   - 取消任务

**技术特点**：
- 轮询机制（每2秒查询一次进度）
- 自动滚动日志
- 响应式设计
- Toast提示

---

## 📊 使用流程

### 步骤1：进入小说详情页

访问任意小说的详情页面，例如：
```
http://localhost:3002/novels/{novel_id}
```

### 步骤2：点击"🚀 一键生成全书"

在操作按钮区域找到紫色按钮并点击。

### 步骤3：配置生成参数

| 参数 | 默认值 | 范围 | 说明 |
|------|--------|------|------|
| 总章节数 | 50 | 1-500 | 建议短篇20-30，中长篇50-100 |
| 每章字数 | 3000 | 1000-10000 | 一般网文2000-4000字 |
| 创意度 | 0.7 | 0-1 | 越高越有创意 |
| 并发数 | 3 | 1-10 | 越高越快但可能限流 |
| 质量检查 | ✅ | - | 启用后自动检测AI感 |
| 自动重试 | ✅ | - | 失败章节自动重试 |

### 步骤4：查看预估信息

系统会显示：
- ⏱️ 预计耗时：根据章节数估算
- 💰 预估成本：根据Token用量计算

### 步骤5：开始生成

点击"🚀 开始生成"按钮，系统将：
1. 创建后台任务
2. 返回任务ID
3. 开始轮询进度

### 步骤6：监控进度

实时显示：
- 进度条动画
- 已完成章节数
- 当前正在生成的章节
- 生成日志（时间戳 + 消息）

### 步骤7：完成任务

生成完成后：
- 显示成功提示
- 自动刷新小说详情
- 所有章节可在列表中查看

---

## 🔧 高级功能

### 1. 断点续传

**工作原理**：
- 每生成5章保存一次检查点
- 检查点包含：进度、统计、质量结果
- 文件位置：`data/checkpoints/{task_id}.json`

**恢复流程**：
1. 查询检查点：`GET /api/generator/checkpoints`
2. 选择任务恢复：`POST /api/generator/resume/{task_id}`
3. 系统会读取 `data/checkpoints/{task_id}.json` 中的 `novel_id`、生成配置、已完成章节和失败章节
4. 从第一个未完成章节继续，并保留已完成章节状态

### 2. 质量检查

**评分维度**：
- AI感评分（0-100，越低越好）
- 连贯性评分（0-100）
- 一致性评分（0-100）
- 综合评分 = AI感×0.4 + 连贯性×0.3 + 一致性×0.3

**自动重试策略**：
- 如果综合评分 < 60
- 且重试次数 < max_retries
- 则重新生成该章节

**检测方法**（简化版）：
```python
ai_indicators = ['首先', '其次', '最后', '总之', ...]
ai_count = sum(1 for indicator in ai_indicators if indicator in content)
ai_score = max(0, 100 - (ai_count * 15))
```

### 3. API限流保护

**实现方式**：
```python
class RateLimiter:
    def __init__(self, rate_limit=10):  # 每分钟10次
        self.requests = []
    
    async def acquire(self):
        # 清理1分钟前的记录
        # 如果达到限流，等待
        # 记录本次请求
```

**配置建议**：
- MiniMax: 10-20次/分钟
- DeepSeek: 20-30次/分钟
- OpenAI: 根据套餐调整

### 4. 成本控制

**计算公式**：
```
总Token数 = 章节数 × 每章字数 × 1.5（含prompt）
成本 = (总Token数 / 1000) × 单价

示例：
50章 × 3000字 × 1.5 = 225,000 tokens
MiniMax价格：0.005元/1000 tokens
成本 = 225 × 0.005 = ¥1.125
```

**价格参考**：
- MiniMax abab6.5s-chat: ¥0.005/1K tokens
- DeepSeek chat: ¥0.002/1K tokens
- GPT-3.5-turbo: $0.014/1K tokens

---

## 📈 性能指标

### 生成速度

| 并发数 | 单章耗时 | 50章总耗时 | 100章总耗时 |
|--------|----------|------------|-------------|
| 1 | 2-3分钟 | 100-150分钟 | 200-300分钟 |
| 3 | 2-3分钟 | 35-50分钟 | 70-100分钟 |
| 5 | 2-3分钟 | 20-30分钟 | 40-60分钟 |

*注：实际速度取决于API响应时间和网络状况*

### 资源占用

- **内存**: ~50-100MB（取决于并发数）
- **CPU**: 低（主要在等待API响应）
- **磁盘**: ~10MB/100章（文本存储）

### API调用次数

```
总调用次数 = 章节数 × (1 + 平均重试次数)

示例：
50章 × (1 + 0.2) = 60次调用
```

---

## 🐛 已知问题与改进计划

### 当前限制

1. **超长任务仍需真实样本验收**
   - 现状：2章 MiniMax 小闭环已验证，常规单测与离线检查已覆盖
   - 改进：用更长章节数的真实样本校准生成速度、成本和发布门槛
   - 优先级：P1

2. **断点恢复已接入一键生成弹窗**
   - 现状：检查点保存、列表查询、`/api/generator/resume/{task_id}` 恢复和当前小说断点入口已可用
   - 改进：后续可在独立任务中心加入失败章节操作
   - 优先级：P2

3. **质量检查简化**
   - 现状：基于关键词检测
   - 改进：集成朱雀检测API
   - 优先级：P2

4. **暂停/恢复已接入前端**
   - 现状：前端任务面板已提供暂停/继续按钮，并调用 `/api/generator/pause/{task_id}` 与 `/api/generator/continue/{task_id}`
   - 改进：后续可在任务列表中补充跨页面的暂停状态展示
   - 优先级：P3

### 未来优化

1. **智能调度**
   - 根据大纲复杂度动态调整生成策略
   - 关键章节优先保证质量

2. **多模型混合**
   - 不同章节使用不同模型
   - 平衡成本和质量

3. **协作审核**
   - 生成后人工审核流程
   - 版本对比和回滚

4. **模板系统**
   - 预设生成配置模板
   - 一键应用最佳实践

---

## 📝 API文档

### POST /api/generator/start

**请求体**：
```json
{
  "novel_id": "string",
  "total_chapters": 50,
  "chapter_length": 3000,
  "creativity": 0.7,
  "max_concurrent": 3,
  "enable_quality_check": true,
  "auto_retry": true,
  "max_retries": 2,
  "api_rate_limit": 10
}
```

**响应**：
```json
{
  "success": true,
  "task_id": "task_abc123def456",
  "message": "已启动生成任务，共50章",
  "estimated_time": "100-250分钟"
}
```

### GET /api/generator/status/{task_id}

**响应**：
```json
{
  "task_id": "task_abc123def456",
  "status": "running",
  "progress_percent": 45.5,
  "current_chapter": 23,
  "total_chapters": 50,
  "completed_chapters": 22,
  "failed_chapters": 1,
  "estimated_time_remaining": 1800,
  "started_at": "2026-04-28T10:30:00",
  "completed_at": null
}
```

### POST /api/generator/cancel/{task_id}

**响应**：
```json
{
  "success": true,
  "message": "任务已取消"
}
```

---

## 🎯 最佳实践

### 配置建议

**短篇小说（20-30章）**：
- 并发数: 3-5
- 创意度: 0.8
- 质量检查: 开启
- 预计耗时: 40-90分钟

**中长篇小说（50-100章）**：
- 并发数: 3
- 创意度: 0.7
- 质量检查: 开启
- 预计耗时: 2-5小时

**超长篇（200+章）**：
- 并发数: 2-3（避免API限流）
- 创意度: 0.6-0.7
- 分批生成（每次50章）
- 建议在非高峰期运行

### 成本控制

1. **选择合适的模型**
   - 初稿：使用便宜模型（DeepSeek）
   - 精修：使用高质量模型（MiniMax/GPT）

2. **合理设置并发**
   - 过高并发可能导致重试增加
   - 反而增加总成本

3. **利用断点续传**
   - 避免重复生成已完成的章节
   - 节省Token和费用

### 质量保证

1. **启用质量检查**
   - 自动过滤低质量章节
   - 减少后期人工修改工作量

2. **定期人工审核**
   - 每生成10-20章检查一次
   - 及时发现问题并调整配置

3. **保留原始版本**
   - 不要覆盖原章节
   - 便于对比和回滚

---

## 🔍 故障排查

### 问题1：生成速度过慢

**可能原因**：
- API响应时间长
- 并发数设置过低
- 网络延迟高

**解决方案**：
- 检查API提供商状态
- 适当提高并发数
- 选择就近的API节点

### 问题2：频繁触发限流

**可能原因**：
- 并发数过高
- api_rate_limit设置过大

**解决方案**：
- 降低并发数
- 减小api_rate_limit
- 联系API提供商提升配额

### 问题3：章节质量不理想

**可能原因**：
- 创意度过高或过低
- 大纲不够详细
- 角色设定不清晰

**解决方案**：
- 调整创意度到0.6-0.8
- 完善章节大纲
- 补充角色描述

### 问题4：任务意外中断

**可能原因**：
- 服务器重启
- 网络断开
- 浏览器关闭

**解决方案**：
- 检查点已自动保存
- 调用 `GET /api/generator/checkpoints` 查看可恢复任务
- 调用 `POST /api/generator/resume/{task_id}` 从第一个未完成章节继续

---

## 📞 技术支持

如有问题，请：
1. 查看日志文件：`logs/generator.log`
2. 检查任务报告：`data/generation_reports/{task_id}.json`
3. 联系技术支持团队

---

**文档版本**: 1.1  
**最后更新**: 2026-05-10  
**维护者**: AI Assistant
