# 第三阶段详细优化计划：多Agent协作架构 + 深度一致性保障（2026年5月研究版）

> 研究基础：综合 2025-2026 年最新研究成果 + 竞品深度调研
> 聚焦：多Agent协作写作 + 证据驱动质量评估 + 上下文工程优化 + 叙事基调连续性

---

## 一、竞品调研核心发现

### 1. 文枢 WenShape（2026年开源，最值得借鉴）

**核心创新：上下文工程（Context Engineering）+ 编排式写作流程**

- **5阶段编排**：场景准备(Archivist) → 上下文构建(Context Engine) → 草稿生成(Writer) → 修订循环(Editor/Writer) → 收尾分析(Archivist)
- **Token 预算管理**：128K Token 精确分配（系统5% + 卡片15% + 事实10% + 摘要20% + 草稿30% + 输出20%）
- **两层选择引擎**：确定性选择（必选项）+ 检索式选择（BM25 + 词重叠混合评分 Top-K）
- **动态事实表（Canon）**：JSONL 格式，章节确认后 LLM 提取新事实，启发式规则检测新角色/设定
- **Patch 修订**：以最小改动完成修改（replace/insert/delete），Diff 预览

**我们应借鉴的核心**：
- Token 预算精确分配策略（我们目前无预算管理，可能超限或浪费）
- 两层选择引擎（确定性+检索式，比纯向量检索更可靠）
- 修订循环（我们目前只有"重写整章"，没有"局部修订"）
- 动态事实表的 JSONL 格式（比我们的 Truth Files JSON 更易增量更新）

### 2. webnovel-writer（2026年开源，网文专用）

**核心创新：追读力系统 + Story System 合同机制**

- **追读力系统**：Hook（钩子）+ Cool-point（爽点）+ 微兑现 + 债务追踪
- **Story System**：合同种子 + 运行时合同 + 章节提交 + 事件审计
- **37个内置网文题材模板**
- **RAG 智能上下文**：auto/graph_hybrid 回退 BM25

**我们应借鉴的核心**：
- 追读力系统（量化每章的"钩子密度"和"爽点密度"，我们目前只有定性检查）
- 合同机制（确保每章遵守大纲约定，我们目前无此机制）
- 网文题材模板（我们目前只有通用的 Prompt 模板，无题材特化）

### 3. NovelForge（2026年开源，Schema驱动）

**核心创新：Schema驱动 + 知识图谱 + @DSL上下文注入**

- **Schema-first**：每种卡片定义 JSON Schema，AI 生成按结构校验
- **@DSL 上下文注入**：`@卡片标题`、`@type:角色卡`、`@self`、`@parent`，支持过滤器和字段级别选中
- **知识图谱**：Neo4j/SQLite 存储角色关系，写作时自动注入
- **工作流系统**：代码式工作流（Python风格），支持触发器
- **灵感助手 Agent**：可持续对话、引用卡片、调用工具修改内容

**我们应借鉴的核心**：
- Schema 驱动生成（确保 AI 输出结构一致，减少格式错误）
- @DSL 上下文注入（比我们的硬编码字段映射更灵活）
- 知识图谱存储角色关系（比我们的 encounter_matrix 字典更强大）

### 4. novel-multi-agents（2026年开源，多Agent协作）

**核心创新：5个专业化Agent协作**

- 大纲创建专家 → 角色开发专家 → 章节撰写专家 → 编辑专家 → 协调者
- 使用 OpenAI Agent SDK，支持 Ollama 本地模型
- 简单但有效的分工模式

**我们应借鉴的核心**：
- 多Agent分工模式（我们目前是单Agent，所有任务在一个引擎中完成）
- 协调者模式（统一调度各Agent的执行顺序和输入输出）

### 5. DeepWriter（AAAI 2025 论文，多Agent长篇写作）

**核心创新：3阶段流水线 + 多Agent审议**

- **Stage I**：OutlineBot 在多Agent审议框架中生成结构化大纲
- **Stage II**：DraftBot 逐节生成初稿，每节独立检索
- **Stage III**：RefineBot 逐节精炼，确保事实准确和风格一致
- **关键发现**：多Agent审议比单Agent生成质量高40%

**我们应借鉴的核心**：
- 多Agent审议框架（大纲生成时多个Agent"讨论"，而非一个Agent独断）
- 逐节精炼（我们目前是整章生成+整章重写，粒度太粗）

### 6. Inkfluence AI（2026年商业产品）

**核心创新：预防式一致性（Prevention > Detection）**

- **核心原则**：在生成时就保持一致，比事后检查更有效
- **7种一致性错误**：角色一致性、时间线准确性、设定一致性、情节线追踪、物品追踪、**基调连续性**、**情感连续性**
- **Smart Continue**：每次生成新章节时，自动注入前2-3章的上下文

**我们应借鉴的核心**：
- 基调连续性检测（我们目前完全缺失）
- 情感连续性追踪（我们只有 emotional_direction 但无连续性检查）
- 预防优先原则（将更多一致性保障前置到生成阶段）

---

## 二、我们当前的优势与差距

### 优势（已领先竞品）

| 维度 | 我们 | 竞品最佳 |
|------|------|---------|
| 记忆架构 | HEMA+ Truth 4层（最精细） | LightMem 3层 |
| 伏笔管理 | Seed Excerpt + AI双通道 | InkoS Seed Excerpt |
| 角色一致性 | 矩阵+互动+知识边界+实力检测 | Novarrium 共同历史注入 |
| 质量检查 | AI感+连贯+一致+ConStory 4大类 | ConStory 5大类19子类 |
| 中文网文 | 原生支持 | 大部分为英文 |

### 差距（需追赶竞品）

| 维度 | 我们 | 竞品最佳 | 差距程度 |
|------|------|---------|---------|
| 多Agent协作 | 单Agent | novel-multi-agents 5Agent | 🔴 大 |
| Token预算管理 | 无 | WenShape 128K精确分配 | 🔴 大 |
| 修订粒度 | 整章重写 | WenShape Patch级修订 | 🟡 中 |
| 证据驱动判定 | 无 | ConStory 行号+引用片段 | 🟡 中 |
| 基调/情感连续性 | 无 | Inkfluence 7种检测 | 🟡 中 |
| 追读力量化 | 无 | webnovel-writer Hook+Cool-point | 🟡 中 |
| Schema驱动 | 无 | NovelForge JSON Schema校验 | 🟢 小 |
| 知识图谱 | 字典 | NovelForge Neo4j | 🟢 小 |

---

## 三、第三阶段优化计划（8步）

### 步骤1：多Agent协作架构 — 从单引擎到编排器模式

**目标**：将 ChapterGenerationEngine 拆分为4个专用Agent + 1个编排器

**新增文件**：`web/api/services/agents/`

```
agents/
├── __init__.py
├── orchestrator.py      # 编排器：协调各Agent执行顺序
├── planner_agent.py     # 规划Agent：生成章节大纲和场景设计
├── writer_agent.py      # 写作Agent：基于大纲生成章节正文
├── editor_agent.py      # 编辑Agent：局部修订+质量评估
└── archivist_agent.py   # 档案Agent：事实提取+记忆更新
```

**编排流程**：
```
用户请求写第N章
  → Orchestrator 接收请求
  → Planner Agent：基于大纲+伏笔+角色状态，生成"场景简要"（Scene Brief）
  → Writer Agent：基于场景简要+上下文，生成初稿
  → Editor Agent：评估初稿质量，生成Patch（局部修订建议）
  → Writer Agent：应用Patch，生成修订稿
  → Archivist Agent：提取新事实、更新Truth Files、更新记忆
  → Orchestrator 返回最终章节
```

**关键设计**：
- 每个Agent有独立的 system prompt 和 temperature
- Agent之间通过结构化消息传递（非自由文本）
- Orchestrator 管理执行顺序、超时、重试
- 向后兼容：ChapterGenerationEngine 保留为高层接口，内部委托给Orchestrator

**风险**：高（架构级变更，需分步实施）

---

### 步骤2：Token 预算管理 — 精确控制上下文大小

**目标**：借鉴 WenShape 的 Token 预算分配策略，避免超限和浪费

**修改文件**：`memory_system.py` → `format_truth_files_for_prompt()`

**Token 预算分配**（基于128K模型）：

| 分配对象 | 比例 | Token数 | 说明 |
|----------|------|---------|------|
| 系统规则+Prompt | 8% | ~10K | STATIC_SYSTEM_PROMPT + 规则 |
| 角色/世界观卡片 | 12% | ~15K | character_matrix + world_state |
| 动态事实 | 10% | ~13K | pending_hooks + resource_ledger + emotional_arcs |
| 历史摘要 | 15% | ~19K | compact_memory + volume_summary |
| 当前草稿 | 25% | ~32K | 前一章正文 + 大纲 |
| 输出预留 | 30% | ~38K | 模型生成空间 |

**实现方式**：
1. 新增 `TokenBudgetManager` 类
2. `format_truth_files_for_prompt()` 改为按预算截断
3. 每个信息源标注预估 Token 数
4. 超出预算时按优先级裁剪（系统规则 > 当前草稿 > 动态事实 > 历史摘要 > 卡片）

**风险**：中（需要准确的 Token 估算）

---

### 步骤3：证据驱动质量评估 — ConStory 完整19子类

**目标**：升级 `_check_quality()` 为证据驱动判定，每项检查引用原文证据

**修改文件**：`chapter_engine.py` → `_check_quality()`

**新增数据结构**：
```python
@dataclass
class QualityIssue:
    category: str       # 5大类之一
    subcategory: str    # 19子类之一
    severity: str       # critical/warning/info
    description: str    # 问题描述
    evidence: str       # 原文证据（引用片段）
    evidence_location: str  # 证据位置（段落号或行号）
    suggestion: str     # 修复建议
```

**5大类19子类完整覆盖**：

1. **角色化矛盾**（Characterization）
   - 1.1 记忆矛盾：角色说出不应该知道的信息
   - 1.2 知识冲突：角色行为与知识边界矛盾
   - 1.3 实力波动：角色实力突然变化无解释
   - 1.4 性格偏移：角色行为与性格设定矛盾

2. **事实细节矛盾**（Factual Detail）
   - 2.1 资源矛盾：使用已消耗物品
   - 2.2 设定冲突：与世界观设定矛盾
   - 2.3 外貌矛盾：角色外貌描述前后不一致

3. **情节线矛盾**（Plot Line）
   - 3.1 伏笔遗忘：活跃伏笔长期未推进
   - 3.2 副线断裂：副线角色突然消失
   - 3.3 承诺未兑现：大纲承诺的事件未发生
   - 3.4 逻辑漏洞：情节发展缺乏因果链

4. **时间线矛盾**（Timeline）
   - 4.1 事件顺序：事件顺序与摘要矛盾
   - 4.2 时间跨度：时间描述不合理
   - 4.3 位置矛盾：角色不可能在短时间内出现在两个地点

5. **世界规则矛盾**（World Rule）
   - 5.1 规则违反：违反世界核心规则
   - 5.2 体系矛盾：修炼/魔法体系前后不一致
   - 5.3 社会规则：违反设定的社会规则

**实现方式**：
- 前3类用规则引擎（关键词+模式匹配）快速检测
- 后2类用 AI 辅助检测（每5章深度扫描）
- 每个问题必须附带 evidence（原文引用片段）

**风险**：中

---

### 步骤4：叙事基调连续性检测

**目标**：借鉴 Inkfluence AI，增加基调连续性和情感连续性检查

**修改文件**：`memory_system.py` + `chapter_engine.py`

**新增 Truth File**：`emotional_trajectory`

```python
{
    "current_tone": "紧张+压抑",           # 当前叙事基调
    "tone_history": [                       # 基调历史
        {"chapter": 1, "tone": "轻松+好奇"},
        {"chapter": 2, "tone": "紧张+期待"},
        {"chapter": 3, "tone": "紧张+压抑"}
    ],
    "emotional_arc": {                      # 情感弧
        "current_phase": "rising_tension",  # 上升紧张
        "trend": "intensifying",            # 趋势：加强
        "climax_chapter": 10                # 预期高潮章节
    },
    "pacing_score": 7.5,                    # 节奏评分（1-10）
    "tension_level": 8                      # 紧张度（1-10）
}
```

**检测逻辑**：
1. 每章生成后，AI 分析章节的叙事基调和情感
2. 对比前一章的基调，检测突变（如从"轻松"突然跳到"绝望"，无过渡）
3. 检测情感弧是否合理（上升→高潮→下降→上升）
4. 检测节奏是否单调（连续3章相同紧张度）

**风险**：低

---

### 步骤5：追读力量化系统

**目标**：借鉴 webnovel-writer，量化每章的"钩子密度"和"爽点密度"

**修改文件**：`chapter_engine.py` → `_check_quality()`

**新增指标**：

```python
{
    "hook_density": 0.6,        # 钩子密度（0-1）：悬念/转折/新发现的频率
    "cool_point_density": 0.4,  # 爽点密度（0-1）：升级/打脸/获宝/逆袭的频率
    "micro_payoff_count": 2,    # 微兑现数：小伏笔被回收的次数
    "debt_count": 3,            # 债务数：新埋伏笔/未兑现承诺的数量
    "readability_score": 75     # 追读力综合评分（0-100）
}
```

**计算方式**：
- **钩子密度**：统计悬念句/转折句/新发现句占全章比例
- **爽点密度**：统计升级/打脸/获宝/逆袭等爽点事件占全章比例
- **微兑现**：统计本章回收的小伏笔数量
- **债务**：统计本章新埋的伏笔 + 未推进的活跃伏笔
- **追读力**：综合评分 = 钩子密度*30 + 爽点密度*25 + 微兑现*20 + (1-债务/10)*25

**风险**：低

---

### 步骤6：局部修订机制 — Patch 级别修改

**目标**：借鉴 WenShape，支持局部修订而非整章重写

**修改文件**：`chapter_engine.py`

**新增方法**：`_apply_patch()`

```python
@dataclass
class TextPatch:
    patch_type: str     # "replace" / "insert" / "delete"
    location: str       # "第N段" / "第N段第M句"
    old_text: str       # 原文（replace/delete时）
    new_text: str       # 新文（replace/insert时）
    reason: str         # 修改原因
```

**修订流程**：
1. Editor Agent 评估初稿，发现问题
2. 生成 Patch 列表（而非整章重写指令）
3. 应用 Patch 到原文
4. 展示 Diff 给用户确认

**风险**：中（需要精确定位段落/句子位置）

---

### 步骤7：Lorebook 式关键词触发注入

**目标**：借鉴 NovelAI 的 Lorebook，当文本出现特定关键词时自动注入设定信息

**修改文件**：`memory_system.py` → `format_truth_files_for_prompt()`

**新增 Truth File**：`lorebook`

```python
{
    "entries": [
        {
            "keyword": "天剑宗",
            "trigger_scope": "any",     # any: 任何出现 / chapter_start: 仅章首
            "inject_content": "天剑宗是东域第一大宗，宗主剑无痕，太上长老...",
            "priority": 3,              # 1-5，5最高
            "enabled": True
        }
    ]
}
```

**触发逻辑**：
1. 在 `format_truth_files_for_prompt()` 中，扫描大纲+前文摘要中的关键词
2. 匹配到的 Lorebook 条目按优先级排序
3. 在 Token 预算内注入（受步骤2的预算管理约束）

**风险**：低

---

### 步骤8：集成测试 + ConStory 基准测试

**目标**：验证所有新功能，并建立一致性基准

**测试方案**：
1. 生成5章小说，验证：
   - 多Agent协作流程是否顺畅
   - Token 预算是否生效
   - 证据驱动质量评估是否准确
   - 基调连续性检测是否工作
   - 追读力评分是否合理
   - 局部修订是否精确
   - Lorebook 触发是否正确
2. ConStory 基准测试：
   - 人工标注5章中的一致性Bug
   - 对比系统检测的Bug与人工标注的Bug
   - 计算精确率和召回率

**风险**：无

---

## 四、实施优先级与风险评估

| 顺序 | 步骤 | 风险 | 价值 | 优先级 |
|------|------|------|------|--------|
| 1 | Token 预算管理 | 中 | 高 | P0 — 基础设施，其他步骤依赖 |
| 2 | 证据驱动质量评估 | 中 | 高 | P0 — 核心质量保障 |
| 3 | 叙事基调连续性 | 低 | 中 | P1 — 填补空白 |
| 4 | 追读力量化系统 | 低 | 中 | P1 — 网文特色 |
| 5 | Lorebook 关键词触发 | 低 | 中 | P1 — 增强上下文 |
| 6 | 局部修订机制 | 中 | 高 | P2 — 提升效率 |
| 7 | 多Agent协作架构 | 高 | 高 | P2 — 架构升级，可分步实施 |
| 8 | 集成测试 | 无 | 高 | P0 — 验证所有功能 |

**建议实施路径**：
- **第一批（1-2周）**：步骤1-5（Token预算 + 证据驱动 + 基调连续性 + 追读力 + Lorebook）
- **第二批（3-4周）**：步骤6-7（局部修订 + 多Agent架构）
- **持续**：步骤8（集成测试贯穿始终）

---

## 五、与第一、二阶段的衔接

| 阶段 | 核心成果 | 第三阶段依赖 |
|------|---------|-------------|
| 第一阶段 | HEMA+ Truth 记忆架构 | 步骤1（Token预算基于Truth Files） |
| 第一阶段 | Compact Memory + Episodic Memory | 步骤2（证据驱动需要记忆检索） |
| 第二阶段 | Seed Excerpt + AI双通道伏笔 | 步骤4（基调连续性需要伏笔状态） |
| 第二阶段 | encounter_matrix 共同历史 | 步骤3（角色化矛盾检测需要互动数据） |
| 第二阶段 | ConStory 4大类检查 | 步骤2（扩展为完整19子类） |
| 第二阶段 | 伏笔预算5个/章 | 步骤1（Token预算包含伏笔预算） |

---

## 六、预期成果

完成第三阶段后，天章云锦将实现：

1. **从单引擎到多Agent编排**：4个专用Agent + 1个编排器，各司其职
2. **从无预算到精确Token管理**：128K Token 按6:4分配（输入:输出），每类信息有预算上限
3. **从4大类到19子类**：ConStory 完整覆盖，每项检查附带原文证据
4. **从无到有基调检测**：叙事基调连续性 + 情感弧追踪 + 节奏评分
5. **从定性到定量追读力**：钩子密度 + 爽点密度 + 微兑现 + 债务追踪
6. **从整章重写到局部修订**：Patch 级别修改，精确到段落/句子
7. **从硬编码到Lorebook触发**：关键词自动注入设定信息

**对比竞品定位**：

| 维度 | WenShape | webnovel-writer | NovelForge | **天章云锦（第三阶段后）** |
|------|----------|----------------|-----------|------------------------|
| 记忆架构 | Canon JSONL | Story System | Schema Cards | **HEMA+ Truth 7文件** |
| 上下文工程 | Token预算+两层选择 | RAG+BM25 | @DSL注入 | **Token预算+向量检索+Lorebook** |
| 质量评估 | 人工审核 | 追读力 | Schema校验 | **ConStory 19子类+追读力+证据驱动** |
| 修订方式 | Patch | 整章 | 接受/拒绝 | **Patch+Diff预览** |
| Agent架构 | 编排式5阶段 | 单Agent | 灵感助手 | **4Agent+编排器** |
| 中文网文 | 不支持 | 原生支持 | 部分支持 | **原生支持+37题材模板** |
