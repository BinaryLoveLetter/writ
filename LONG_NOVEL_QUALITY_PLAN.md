# 第一阶段详细优化计划：记忆架构升级（源码审查版）

> 基于对全部源码的逐行审查，精确到行号和函数
> 融合 2026 年最新研究成果：InkoS Truth Files + LightMem + CMA + Lost in Stories

---

## 现有代码精确审计

### 已有的基础设施（可复用）

| 组件 | 文件 | 行号 | 现状 | 可复用程度 |
|------|------|------|------|----------|
| ContextHygienePipeline | chapter_engine.py | L50-322 | 4层压缩管道（Snip/Microcompact/Collapse/Autocompact） | ✅ 保留，扩展 |
| _get_generation_context() | chapter_engine.py | L557-748 | 15+个独立查询拼装上下文 | ⚠️ 需重构 |
| _extract_character_states() | chapter_engine.py | L1184-1244 | 关键词匹配提取角色状态，写入novel_memory | ⚠️ 需升级 |
| _extract_foreshadowing() | chapter_engine.py | L1246-1280 | 关键词匹配提取伏笔，写入novel_memory | ⚠️ 需升级 |
| _save_chapter() | chapter_engine.py | L1127-1182 | 保存后调用_extract_character_states + _extract_foreshadowing | ⚠️ 需扩展 |
| _check_quality() | chapter_engine.py | L913-986 | AI感检测+连贯性+一致性 | ⚠️ 需增强 |
| _calc_consistency() | chapter_engine.py | L1051-1125 | 角色名出现+语言习惯+性格匹配 | ⚠️ 需增强 |
| PromptAssembler | quality_prompts.py | L836-1002 | 管道式Prompt组装 | ✅ 保留，扩展 |
| novel_memory表 | database.py | L181-193 | 扁平结构，无章节范围 | ⚠️ 需扩展 |
| volumes表 | database.py | L195-208 | 已有summary字段 | ✅ 直接用 |
| story_arcs表 | database.py | L211-226 | 只有active/completed | ⚠️ 需扩展 |
| chapter_self_checks表 | database.py | L228-239 | 存自检结果 | ✅ 直接用 |

### 现有代码的精确问题定位

**问题1：_get_generation_context() 查询无限制**
- L579-582: `SELECT * FROM characters WHERE novel_id = ?` — 无LIMIT，300章后可能有30+角色
- L588-592: `SELECT * FROM novel_memory WHERE novel_id = ? ORDER BY created_at DESC LIMIT 10` — 只取10条，但伏笔和角色状态混在一起
- L634-638: `SELECT memory_data FROM novel_memory WHERE novel_id = ? AND memory_type = 'foreshadowing'` — 无LIMIT，300章后200+条伏笔
- L660-664: `SELECT memory_key, memory_data FROM novel_memory WHERE novel_id = ? AND memory_type = 'character_states'` — 无LIMIT
- L689-694: `SELECT chapter_number, title, content FROM chapters WHERE ... LIMIT 10` — SELECT content加载全文

**问题2：_extract_character_states() 只追加不压缩**
- L1224-1226: `old_changes.update(changes)` — changes字典无限增长，从不压缩

**问题3：_extract_foreshadowing() 只种不收**
- L1266-1278: `INSERT OR REPLACE` 写入planted状态，从不标记resolved

**问题4：previous_summary拼接无总长控制**
- L727-731: 直接拼接mid_term_memory + long_term_memory + previous_summary，无总长度限制

**问题5：ai_generation.py的generate_chapter()是简化路径**
- L86-202: 独立的生成入口，不走ChapterGenerationEngine，不触发记忆更新
- L119-125: 只取前一章content[-3000:]，没有ContextHygienePipeline

**问题6：task_manager.py断点续传已修复**
- L71-82: start_chapter已正确从checkpoint计算，之前的Bug已修复

---

## 详细实施计划

### 步骤1：数据库 Schema 升级

**文件**：`web/database.py`

**改动1**：novel_memory表新增字段（在_migrate_db()中添加，L275-353区域）

```python
# 在_migrate_db()函数末尾添加
cursor.execute("PRAGMA table_info('novel_memory')")
mem_columns = [col[1] for col in cursor.fetchall()]
mem_new_cols = {
    'chapter_start': 'INTEGER DEFAULT 0',
    'chapter_end': 'INTEGER DEFAULT 0',
    'priority': 'INTEGER DEFAULT 0',
    'heat': 'INTEGER DEFAULT 0'
}
for col_name, col_type in mem_new_cols.items():
    if col_name not in mem_columns:
        cursor.execute(f'ALTER TABLE novel_memory ADD COLUMN {col_name} {col_type}')
```

**改动2**：新增compact_memory表和truth_files表（在init_db()的conn.commit()之前添加，L241区域）

```python
cursor.execute("""
    CREATE TABLE IF NOT EXISTS compact_memory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        novel_id TEXT NOT NULL,
        content TEXT NOT NULL,
        chapter_number INTEGER NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS truth_files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        novel_id TEXT NOT NULL,
        file_type TEXT NOT NULL,
        content TEXT NOT NULL,
        delta_log TEXT DEFAULT '[]',
        chapter_number INTEGER DEFAULT 0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
        UNIQUE(novel_id, file_type)
    )
""")
```

**改动3**：新增索引（在_create_indexes()中添加，L250-272区域）

```python
cursor.execute('CREATE INDEX IF NOT EXISTS idx_compact_memory_novel ON compact_memory(novel_id, chapter_number)')
cursor.execute('CREATE INDEX IF NOT EXISTS idx_truth_files_novel_type ON truth_files(novel_id, file_type)')
cursor.execute('CREATE INDEX IF NOT EXISTS idx_memory_chapter_range ON novel_memory(novel_id, memory_type, chapter_start, chapter_end)')
```

### 步骤2：新建 memory_system.py

**文件**：新建 `web/api/services/memory_system.py`

核心类 `NovelMemorySystem`，约400行代码，包含：

1. **Compact Memory**（~60行）
   - `update_compact_memory()`: 用AI更新全局叙事线
   - `get_compact_memory()`: 取最新叙事线

2. **Truth Files**（~200行）
   - `init_truth_files()`: 从小说+角色+大纲初始化7个文件
   - `update_truth_file()`: JSON Delta增量更新 + 简单Schema验证
   - `get_truth_file()` / `get_all_truth_files()`: 读取
   - 7个文件的专用更新方法：
     - `update_world_state()`: 每10章，AI扫描更新
     - `update_character_matrix()`: 每5章，AI提取变化
     - `update_pending_hooks()`: 每章，自动检测回收+紧急度升级
     - `update_resource_ledger()`: 每章，规则匹配（不需要AI）
     - `update_subplot_board()`: 每章，AI判断副线进展
     - `update_emotional_arcs()`: 每5章，AI分析情感变化
     - `check_main_promise()`: 每20章，AI检查偏离

3. **Episodic Memory**（~100行）
   - `update_episodic_memory()`: 生成近期摘要（AI）
   - `get_episodic_memory()`: 分层拼接（近期+中期+远期）
   - `consolidate_episodic_mid()`: 每5章合并为中期摘要（AI）

4. **上下文构建**（~40行）
   - `build_context()`: 组装完整上下文dict

### 步骤3：重构 _get_generation_context()

**文件**：`web/api/services/chapter_engine.py`，L557-748

**当前**：15+个独立查询，结果直接拼入dict
**目标**：委托给NovelMemorySystem.build_context()，保留少量直接查询

```python
async def _get_generation_context(self, novel_id, chapter_number):
    from web.api.services.memory_system import NovelMemorySystem
    memory = NovelMemorySystem(novel_id)
    
    # 获取小说基本信息（仍需直接查询）
    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        return None
    
    outline = fetch_one(
        "SELECT * FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number)
    )
    
    # 通过记忆系统获取所有上下文
    memory_context = await memory.build_context(chapter_number)
    
    # 参考风格（独立逻辑，不走记忆系统）
    reference_styles = ""
    try:
        genre = novel.get('genre', '')
        ref_ids_str = novel.get('reference_ids', '')
        ref_ids = [rid.strip() for rid in ref_ids_str.split(',') if rid.strip()] if ref_ids_str else None
        refs = await search_references_for_generation(genre=genre, reference_ids=ref_ids, limit=3)
        reference_styles = format_reference_styles(refs)
    except Exception:
        pass
    
    return {
        "novel": novel,
        "outline": dict(outline) if outline else None,
        "reference_styles": reference_styles,
        # 以下全部由记忆系统提供
        "compact": memory_context.get("compact", ""),
        "truth_files": memory_context.get("truth_files", {}),
        "episodic": memory_context.get("episodic", {}),
        "vector_recall": memory_context.get("vector_recall", ""),
    }
```

**删除的旧代码**（不再需要）：
- L579-582: characters查询 → 由truth_files.character_matrix提供
- L588-592: memories查询 → 由episodic memory提供
- L632-656: foreshadowing查询 → 由truth_files.pending_hooks提供
- L658-683: character_states查询 → 由truth_files.character_matrix提供
- L685-725: mid_term/long_term拼接 → 由episodic分层提供
- L727-731: previous_summary拼接 → 由episodic统一管理

### 步骤4：重构 _call_ai_api() 的上下文映射

**文件**：`web/api/services/chapter_engine.py`，L787-911

**当前**：从context dict中取各字段，传给PromptAssembler
**目标**：适配新的context结构

关键变化：
- `context['characters']` → 从 `context['truth_files']['character_matrix']` 格式化
- `context['previous_summary']` → 从 `context['episodic']` 拼接
- `context['foreshadowing_reminder']` → 从 `context['truth_files']['pending_hooks']` 格式化
- `context['character_states_text']` → 从 `context['truth_files']['character_matrix']` 格式化
- 新增：`context['compact']` → 叙事线注入Prompt首部
- 新增：`context['truth_files']['resource_ledger']` → 资源约束注入
- 新增：`context['truth_files']['emotional_arcs']` → 情感方向注入
- 新增：`context['truth_files']['main_promise']` → 主线承诺注入

### 步骤5：扩展 _save_chapter() 后的记忆更新流水线

**文件**：`web/api/services/chapter_engine.py`，L1127-1182

**当前**：保存后只调用_extract_character_states() + _extract_foreshadowing()
**目标**：委托给NovelMemorySystem.post_chapter_update()

```python
# 在_save_chapter()的conn.commit()之后（L1176后），替换L1179-1180
from web.api.services.memory_system import NovelMemorySystem
memory = NovelMemorySystem(novel_id)
await memory.post_chapter_update(chapter_number, chapter_data['content'])
```

**删除的旧代码**：
- L1179: `self._extract_character_states(...)` → 由memory_system接管
- L1180: `self._extract_foreshadowing(...)` → 由memory_system接管
- L1184-1244: `_extract_character_states()` 整个方法 → 迁移到memory_system
- L1246-1280: `_extract_foreshadowing()` 整个方法 → 迁移到memory_system

### 步骤6：升级 PromptAssembler

**文件**：`web/api/services/quality_prompts.py`

**改动1**：CHAPTER_DYNAMIC_TEMPLATE（L536-572）增加新字段

在"核心创作约束"区域增加：
```
**叙事主线**：{compact_memory}

{resource_constraints}

{emotional_direction}

{main_promise_check}
```

**改动2**：PromptAssembler.assemble_chapter_prompt()（L853-960）增加新参数

新增参数：
- `compact_memory: str = ""`
- `resource_constraints: str = ""`
- `emotional_direction: str = ""`
- `main_promise_check: str = ""`

### 步骤7：升级质量检查

**文件**：`web/api/services/chapter_engine.py`

**改动1**：_check_quality()（L913-986）增加一致性检测

基于Lost in Stories的5大类，增加：
- 资源一致性检查：对比truth_files.resource_ledger
- 知识边界检查：角色是否说出不该知道的信息
- 时间线检查：事件顺序是否与episodic memory矛盾

**改动2**：_calc_consistency()（L1051-1125）增强

当前只检查角色名出现+语言习惯+性格匹配，增加：
- 对比character_matrix的current_power，检测实力波动
- 对比character_matrix的knowledge_boundary，检测信息泄漏
- 对比resource_ledger，检测凭空道具

### 步骤8：修复 ai_generation.py 的简化路径

**文件**：`web/api/services/ai_generation.py`

**当前问题**：generate_chapter()（L86-202）是独立的简化生成路径，不走ChapterGenerationEngine，不触发记忆更新。

**改动**：在auto_save保存后（L187后），添加记忆更新调用：

```python
if saved:
    from web.api.services.memory_system import NovelMemorySystem
    memory = NovelMemorySystem(request.novel_id)
    await memory.post_chapter_update(request.chapter_number, content)
```

### 步骤9：集成测试

1. 启动服务，创建测试小说
2. 生成3章，验证：
   - compact_memory表是否有数据
   - truth_files表7个文件是否初始化
   - 记忆更新流水线是否正常执行
3. 生成第4-6章，对比优化前后的质量差异
4. 检查Prompt组装是否正确包含新字段

---

## 实施顺序（精确到文件和行号）

| 顺序 | 改动 | 文件 | 影响行号 | 风险 |
|------|------|------|---------|------|
| 1 | 数据库Schema升级 | database.py | L241区域+L275区域+L250区域 | 低（纯新增） |
| 2 | 新建memory_system.py | 新文件 | 全新~400行 | 无（新文件） |
| 3 | 重构_get_generation_context | chapter_engine.py | L557-748 | **高**（核心方法） |
| 4 | 重构_call_ai_api上下文映射 | chapter_engine.py | L787-911 | **高**（核心方法） |
| 5 | 扩展_save_chapter后逻辑 | chapter_engine.py | L1127-1182 | 中（替换旧方法） |
| 6 | 升级PromptAssembler | quality_prompts.py | L536-572+L853-960 | 中（模板变更） |
| 7 | 升级质量检查 | chapter_engine.py | L913-986+L1051-1125 | 低（增强） |
| 8 | 修复ai_generation简化路径 | ai_generation.py | L187后 | 低（追加） |
| 9 | 集成测试 | 测试脚本 | - | 无 |

**风险控制**：
- 步骤1-2是纯新增，不影响现有功能
- 步骤3-5是核心重构，每步完成后立即测试
- 步骤6-8是增强，逐步叠加
- 每步完成后git commit，便于回滚

---

## 与原计划的关键修正（基于源码审查）

| 维度 | 原计划（未审查代码） | 修正后（审查代码后） |
|------|-------------------|-------------------|
| ContextHygienePipeline | 未提及 | ✅ **保留并扩展**，已有4层压缩管道 |
| _extract_character_states | 未提及 | ⚠️ **需迁移到memory_system**，当前在L1184-1244 |
| _extract_foreshadowing | 未提及 | ⚠️ **需迁移到memory_system**，当前在L1246-1280 |
| ai_generation.py简化路径 | 未提及 | ⚠️ **需修复**，L86-202不走引擎，不更新记忆 |
| task_manager断点续传 | 认为有Bug | ✅ **已修复**，L71-82正确计算start_chapter |
| novel_memory表结构 | 需要新建 | ⚠️ **扩展而非替换**，已有表需加字段 |
| volumes.summary | 未提及 | ✅ **已有**，database.py L203，可直接用 |
| story_arcs表 | 需要升级 | ⚠️ **暂不改动**，第一阶段聚焦记忆，故事弧升级放第四阶段 |
