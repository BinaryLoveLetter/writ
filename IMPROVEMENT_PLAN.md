# 天章云锦 — 六阶段改进计划

> 创建日期：2026-05-02
> 状态：待执行
> 当前阶段：未开始

---

## 项目现状快照

| 指标 | 数值 |
|------|------|
| 参考小说总数 | 36,120 部 |
| 有题材标签 | 23,761 (65.8%) |
| 有摘要 | 23,996 (66.4%) |
| 有风格分析 | 23,996 (66.4%) |
| 参考库总字数 | 108.5 亿字 |
| 全文存储目录 | 24,162 个 |
| 创作小说 | 0 部 |
| 章节数 | 64 章 |
| 角色数 | 163 个 |
| 数据库大小 | 402.5 MB |
| FAISS 向量索引 | 148.9 MB |

---

## 阶段一：紧急 Bug 修复（P0）

> 目标：消除运行时崩溃和功能失效，确保系统基本可用
> 预计工作量：1-2 天

### 1.1 修复 chapter_engine.py 变量引用 Bug

- **问题**：`chapter_engine.py:628` 中 `ref_ids = context.get('reference_ids')`，但 `context` 是正在构建中的字典，尚未赋值，永远返回 None，导致章节生成时参考小说功能完全失效
- **修复方案**：`reference_ids` 应从方法参数或小说元数据中获取，而非从 `context` 字典
- **修改文件**：`web/api/services/chapter_engine.py` — `_get_generation_context()` 方法
- **验证**：创建小说 → 设定参考小说 ID → 生成章节 → 检查日志确认参考风格被正确加载

### 1.2 修复 DatabaseManager.vue 运行时 Bug

- **问题**：`DatabaseManager.vue:349-350` 调用了不存在的 `loadDatabaseInfo()` 和 `loadBackups()` 函数，导入数据库后页面崩溃
- **修复方案**：替换为 `databaseStore.fetchInfo()` 和 `databaseStore.fetchBackups()`
- **修改文件**：`web/frontend/src/views/DatabaseManager.vue`
- **验证**：在前端执行数据库导入操作，确认页面正常刷新

### 1.3 统一数据库连接管理策略

- **问题**：`database.py` 设计了线程级连接缓存（`get_connection()`），但 `chapter_engine.py` 多处手动 `conn.close()` 破坏了缓存机制，关闭后缓存中保留无效连接引用
- **修复方案**：移除所有手动 `conn.close()` 调用，统一使用 `get_connection()` 的缓存机制；可选增加 `close_connection()` 显式关闭函数
- **修改文件**：`web/api/services/chapter_engine.py`（移除约 6 处 `conn.close()`）、`web/database.py`
- **验证**：连续生成多个章节，检查无 SQLite 连接错误

### 1.4 修复 FAISS 向量索引 ID 映射问题

- **问题**：`vector_search.py:305-309` 中 `remove_ids` 传入的是 `_id_map` 的列表索引，但 FAISS 内部 ID 是递增整数，两者不一定对应，可能删除错误的向量
- **修复方案**：使用 `faiss.IndexIDMap` 包装索引，将 UUID 映射到 FAISS 内部 ID；或改用独立的 ID 映射表
- **修改文件**：`web/api/services/vector_search.py` — `add_to_index()` 和索引构建逻辑
- **验证**：添加 → 删除 → 重新添加一条向量，检查搜索结果正确

### 1.5 修复 AI 生成章节未自动保存

- **问题**：`ai_generation.py:85-133` 中 `generate_chapter()` 仅返回内容不存库，客户端若未保存则生成结果丢失
- **修复方案**：增加可选参数 `auto_save: bool = True`，当 `auto_save=True` 且提供了 `novel_id` 和 `chapter_number` 时，自动保存到数据库
- **修改文件**：`web/api/services/ai_generation.py`、`web/api/routes/chapters.py`
- **验证**：通过 API 生成章节后查询数据库确认内容已保存

---

## 阶段二：安全与数据保护（P1）

> 目标：保护 36,120 部参考数据安全，优化存储空间
> 预计工作量：1 天

### 2.1 启用数据库自动备份

- **现状**：`backups/` 目录不存在，自动备份默认关闭，402.5 MB 数据库无任何备份
- **改进方案**：
  1. 创建 `data/backups/` 目录
  2. 立即执行一次全量备份
  3. 启用自动备份调度器（默认每日凌晨 2 点）
  4. 设置保留策略为 7 天
- **修改文件**：`web/api/services/auto_backup.py`（修改默认 `enabled: True`）、`web/main.py`
- **验证**：重启服务后检查 `data/backups/` 目录有备份文件生成

### 2.2 执行全文压缩策略

- **现状**：36,120 部中仅 6 部执行了 gzip 压缩，浪费数 GB 磁盘空间
- **改进方案**：
  1. 编写批量压缩脚本，对已分析（`analysis_status='completed'`）的参考小说执行 gzip 压缩
  2. 压缩后删除原始 `full_text.txt`，保留 `full_text.txt.gz`
  3. 预计节省约 70% 空间
- **修改文件**：新建 `scripts/batch_compress.py`、`web/api/services/ref_storage.py`
- **验证**：执行后检查 `reference_texts/` 目录中 `.gz` 文件比例

### 2.3 错误响应脱敏

- **现状**：`ai_generation.py` 等多处 `str(e)` 直接暴露异常信息，可能泄露 API Key、文件路径
- **改进方案**：
  - 所有 HTTP 错误响应统一使用 `logger.error()` 记录详细错误
  - 返回给客户端的错误信息仅包含通用描述
  - 在 `main.py` 增加全局异常处理器
- **修改文件**：`web/main.py`、`web/api/services/ai_generation.py`、其他 route 文件
- **验证**：故意传入错误 API Key，确认返回信息不包含 Key 原文

### 2.4 向量索引线程安全保护

- **现状**：`vector_search.py` 的全局变量无锁保护
- **改进方案**：增加 `threading.RLock()` 保护所有全局状态的读写
- **修改文件**：`web/api/services/vector_search.py`
- **验证**：并发调用搜索和添加接口，无数据损坏

---

## 阶段三：创作流程打通（P1-P2）

> 目标：让用户能从创建小说到导出成书走通完整流程
> 预计工作量：3-5 天

### 3.1 修复 reference_search.py 异步/同步混用

- **问题**：`reference_search.py:309-328` 中 `_ensure_analyzed()` 在同步函数中调用 `asyncio.get_event_loop()` + `run_until_complete()`，在 FastAPI 异步上下文中会失败
- **修复方案**：
  - 将 `_ensure_analyzed()` 改为 `async def`
  - 将 `search_references_for_generation()` 也改为 `async def`
  - 调用方使用 `await` 调用
  - 或将深度分析改为后台任务（`BackgroundTasks`），不阻塞当前请求
- **修改文件**：`web/api/services/reference_search.py`、`web/api/services/chapter_engine.py`、`web/api/services/ai_generation.py`
- **验证**：在章节生成中触发未分析的参考小说，确认自动分析正常工作

### 3.2 完善章节生成 → 自动保存链路

- **问题**：`generate_chapter()` 和 `chapter_engine` 的生成逻辑分离，前者不保存，后者保存但流程复杂
- **改进方案**：
  1. 统一章节生成入口：所有生成请求走 `chapter_engine`
  2. 生成后自动保存到 `chapters` 表
  3. 自动更新 `novel_memory`（角色状态、伏笔等）
  4. 前端 Editor.vue 的"生成章节"按钮调用统一接口
- **修改文件**：`web/api/services/chapter_engine.py`、`web/api/routes/chapters.py`、`web/frontend/src/views/Editor.vue`
- **验证**：在编辑器中点击"生成下一章"，确认内容自动保存并可刷新查看

### 3.3 完善大纲编辑界面

- **现状**：有 `chapter_outlines` 表和 API，但前端缺少完整的大纲编辑界面
- **改进方案**：
  1. 在 NovelDetail.vue 中增加"大纲管理"Tab
  2. 支持批量创建大纲（AI 生成 + 手动编辑）
  3. 大纲与章节关联：生成章节时自动读取对应大纲
  4. 支持大纲拖拽排序
- **修改文件**：`web/frontend/src/views/NovelDetail.vue`、`web/api/routes/chapters.py`、`web/frontend/src/stores/chapter.js`
- **验证**：创建小说 → 生成大纲 → 编辑大纲 → 基于大纲生成章节

### 3.4 端到端创作流程测试

- **测试流程**：
  1. 创建一部玄幻小说
  2. 配置 API 连接
  3. 设定角色（2-3 个）
  4. 生成/编辑大纲（5 章）
  5. 逐章生成内容
  6. 检查一致性
  7. 导出为 TXT
- **验证**：完整走通上述流程，记录每个环节的问题

---

## 阶段四：前端统一化与体验优化（P2）

> 目标：统一前端代码风格，提升用户体验
> 预计工作量：2-3 天

### 4.1 统一模态框组件

- **现状**：GothicModal 仅在 Characters.vue 使用，其他 6+ 页面手写重复模态框代码
- **改进方案**：
  1. 增强 GothicModal 支持更多场景（确认框、表单框、信息展示框）
  2. 逐页面替换：Novels → NovelDetail → References → DatabaseManager
  3. 统一 ESC 关闭、焦点陷阱、动画效果
- **修改文件**：`web/frontend/src/components/GothicModal.vue`、6+ 个 View 文件
- **验证**：所有模态框操作正常，ESC 关闭一致

### 4.2 统一 Toast 调用方式

- **现状**：3 种调用方式并存（`inject('toast')` / `useToastStore()` / `showToast()`）
- **改进方案**：统一使用一种方式（推荐 `showToast()` 工具函数或 `useToastStore()`）
- **修改文件**：所有 View 文件和 composable
- **验证**：全局搜索确认无其他调用方式

### 4.3 修复 Editor.vue 流式续写硬编码路径

- **问题**：`Editor.vue:544` 使用 `fetch('/api/chapters/ai-continue')` 而非 axios 实例
- **改进方案**：改用 axios 实例或从 `utils/axios.js` 获取 baseURL
- **修改文件**：`web/frontend/src/views/Editor.vue`
- **验证**：流式续写功能正常工作

### 4.4 统一确认对话框

- **现状**：部分使用浏览器原生 `confirm()`，部分使用自定义确认框
- **改进方案**：封装 `useConfirm()` composable，基于 GothicModal，替换所有 `confirm()` 调用
- **修改文件**：新建 `web/frontend/src/composables/useConfirm.js`、所有使用 `confirm()` 的 View 文件
- **验证**：所有删除/危险操作使用统一确认框

### 4.5 删除死代码

- `SkeletonLoader.vue` — 完全未使用，删除或集成到实际页面
- `NovelDetail.vue` 中 `formatDate` 重复定义 — 使用 `constants.js` 版本
- `NovelDetail.vue` 中 `json` 导出分支 — 不可达代码，删除
- `Novels.vue` 中未使用的 `watch` 导入
- **验证**：前端构建无报错，功能无回归

---

## 阶段五：性能与可扩展性优化（P3）

> 目标：为更大规模数据和更高并发做准备
> 预计工作量：2-3 天

### 5.1 FAISS 索引升级

- **现状**：`IndexFlatIP` 暴力搜索，36,120 条尚可，10 万+ 时延迟显著
- **改进方案**：切换到 `IndexIVFFlat`（倒排索引）或 `IndexHNSWFlat`，设置 `nlist` 参数平衡精度与速度
- **修改文件**：`web/api/services/vector_search.py`
- **验证**：搜索延迟对比测试

### 5.2 参考小说题材覆盖率提升

- **现状**：34.2% 的参考小说无题材标签（12,359 部）
- **改进方案**：
  1. 对无标签的小说执行批量题材推断（基于标题 + 文本前 500 字）
  2. 增加更多题材关键词规则
  3. 可选：使用 LLM 对疑难小说进行分类
- **修改文件**：`web/api/services/reference_search.py`、新建 `scripts/batch_classify.py`
- **验证**：题材覆盖率提升至 90%+

### 5.3 限流存储过期清理

- **问题**：`main.py` 的 `_rate_limit_store` 无过期清理，长时间运行内存泄漏
- **改进方案**：增加定时清理任务，每 5 分钟清理过期记录；或改用 `collections.OrderedDict` + LRU 淘汰
- **修改文件**：`web/main.py`
- **验证**：长时间运行后内存稳定

### 5.4 Pydantic v2 兼容

- **问题**：`novel_generator.py` 使用 `progress.dict()` 属于 Pydantic v1 API
- **改进方案**：替换为 `progress.model_dump()`（v2 兼容），或增加兼容层
- **修改文件**：`web/api/services/novel_generator.py`
- **验证**：一键生成全书功能正常

---

## 阶段六：Watch Folder 清理与优化（P3）

> 目标：提升导入质量和效率
> 预计工作量：0.5 天

### 6.1 清理 Watch Folder 无效文件

- **现状**：`watch_folder/` 中包含大量 `.xltd`（未完成下载）、`.txt.part`、`.mp4`、`.iso` 等无关文件
- **改进方案**：
  1. 导入时跳过非小说格式文件（`.xltd`, `.part`, `.mp4`, `.iso` 等）
  2. 清理已成功导入的原始文件（可选）
  3. 在前端显示导入统计和跳过原因
- **修改文件**：`web/api/routes/references.py`、`web/api/services/text_extractor.py`
- **验证**：导入后无无效文件入库

---

## 执行记录

| 阶段 | 开始日期 | 完成日期 | 状态 | 备注 |
|------|---------|---------|------|------|
| 一 | 2026-05-02 | 2026-05-02 | ✅ 已完成 | 紧急 Bug 修复 |
| 二 | 2026-05-02 | 2026-05-02 | ✅ 已完成 | 安全与数据保护 |
| 三 | 2026-05-02 | 2026-05-02 | ✅ 已完成 | 创作流程打通 |
| 四 | 2026-05-02 | 2026-05-02 | ✅ 已完成 | 前端统一化与体验优化 |
| 五 | 2026-05-02 | 2026-05-02 | ✅ 已完成 | 性能与可扩展性优化 |
| 六 | 2026-05-02 | 2026-05-02 | ✅ 已完成 | Watch Folder 清理与优化 |

---

## 关键里程碑

- ✅ 阶段一+二完成后：系统稳定、数据安全
- ✅ 阶段三完成后：**用户可以完整创作一部小说**（最重要的里程碑）
- ✅ 阶段四完成后：代码质量显著提升
- ✅ 阶段五+六完成后：系统可支撑更大规模
