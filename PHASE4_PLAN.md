# 第四阶段详细优化计划：局部修订 + 时间线检测 + 多Agent架构 + 前端增强（2026年5月研究版）

> 研究基础：综合 2025-2026 年最新学术研究 + 竞品深度调研
> 聚焦：SEARCH/REPLACE局部修订 + 时间线一致性检测 + 多Agent协作架构 + 前端可视化增强 + 网文题材特化

---

## 一、竞品调研核心发现（新增）

### 1. Aider SEARCH/REPLACE Block（25k+ stars，最成熟的Patch方案）

**核心创新：LLM友好的文本编辑格式**

- **SEARCH/REPLACE block格式**：LLM输出 `<<<SEARCH\n原文片段\n===\n新文本\n>>>REPLACE`
- **模糊匹配（Fuzzy Matching）**：精确匹配失败时，使用字符级n-gram匹配，成功率从90%提升至96%
- **多块并行编辑**：一次输出多个SEARCH/REPLACE block，程序化应用
- **关键发现**：比Unified Diff对LLM更友好；中文文本需要字符级匹配（非行级）

**我们应借鉴的核心**：
- 采用SEARCH/REPLACE格式替代整章重写
- 实现fuzzy matching的Patch应用器（中文适配：字符级n-gram而非行级）
- 支持批量Patch原子性应用

### 2. MALLM 多Agent编辑框架（arXiv 2025）

**核心创新：Critic-Editor-Verifier 三阶段架构**

- **Critic Agent**：评估初稿，定位问题段落并生成编辑指令
- **Editor Agent**：仅对指定span执行替换/插入/删除
- **Verifier Agent**：验证修改后的一致性和连贯性
- **关键发现**：Patch级编辑将Token消耗降低60-75%；多Agent协作比单Agent编辑错误率低40%

**我们应借鉴的核心**：
- 将_check_quality的Critic角色与Editor角色分离
- 修订后增加Verifier验证步骤

### 3. ChronoGuard 增量时间线监控（AAAI 2026）

**核心创新：实时时间线一致性监控**

- **角色状态时间线**：每章每角色的位置、状态、已知信息
- **增量更新**：每生成新段落时增量更新时间线并检查矛盾
- **注意力窗口**：只检查与新内容时间相近的历史事件（前后3章）
- **关键发现**：增量监控比全文检查快10倍；对"角色不可能同时出现在两个地点"类矛盾检测准确率达95%

**我们应借鉴的核心**：
- 在character_matrix中增加location_timeline和knowledge_timeline
- 增量更新+注意力窗口（前后3章）
- 位置矛盾检测作为时间线检测的第一步

### 4. TempReason 时序约束求解（NeurIPS 2025）

**核心创新：将时间表达式转化为约束变量**

- **时间表达式提取**："三天后"、"翌日清晨"等
- **约束变量化**：T_ch3 = T_ch2 + 3days
- **区间推理**："不久后" = [0, 7]天
- **关键发现**：区间推理比点估计更鲁棒，将矛盾检测召回率从67%提升至83%

**我们应借鉴的核心**：
- 在emotional_trajectory中增加时间约束字段
- 区间推理替代精确时间点

### 5. StoryER 事件关系图（EMNLP 2025）

**核心创新：事件关系图做一致性推理**

- **4类边**：BEFORE/AFTER（时序）、CAUSES（因果）、ENABLES（条件）、CONTRADICTS（矛盾）
- **路径矛盾检测**：A before B, B before C, 但C before A
- **关键发现**：事件关系图可发现62%的跨章节矛盾（纯LLM仅34%）

**我们应借鉴的核心**：
- 在subplot_board中增加事件关系图
- 路径矛盾检测

### 6. 网文题材特化研究（2025-2026年社区实践）

**核心发现：不同题材的AI适配度差异显著**

| 题材 | AI适配度 | 核心套路 | 爽点类型 | 文风要求 |
|------|---------|---------|---------|---------|
| 玄幻 | 高 | 升级打怪+夺宝 | 突破/碾压/打脸 | 大气磅礴，侧重战斗描写 |
| 仙侠 | 高 | 修仙问道+渡劫 | 飞升/悟道/斩妖 | 飘逸出尘，融入古风词汇 |
| 都市爽文 | 高 | 重生/系统/逆袭 | 打脸/装逼/暴富 | 生活化词汇，夸张修辞 |
| 穿越 | 高 | 穿越+金手指 | 先知/科技碾压 | 轻松幽默或正经历史 |
| 游戏 | 中 | 升级+副本+PK | 爆装备/首杀/排行 | 数据流或沉浸式 |
| 科幻 | 中 | 星际+AI+末日 | 科技突破/文明冲突 | 硬核数据或宏大叙事 |
| 悬疑 | 低 | 推理+反转 | 真相揭露/反转 | 严谨逻辑，伏笔密集 |
| 历史 | 低 | 权谋+战争 | 以少胜多/逆转 | 考据严谨，古风语言 |

---

## 二、当前项目优势与差距

### 优势（已领先）

| 维度 | 我们 | 竞品最佳 |
|------|------|---------|
| 记忆架构 | HEMA+ Truth 9文件 | WenShape Canon JSONL |
| 伏笔管理 | Seed Excerpt + AI双通道 | InkoS Seed Excerpt |
| 质量评估 | ConStory 12/19子类 + 追读力 | ConStory 5大类19子类 |
| Token预算 | 11类别精确分配 | WenShape 6类别分配 |
| 基调连续性 | emotional_trajectory | Inkfluence 7种检测 |
| 中文网文 | 原生支持 | webnovel-writer 原生支持 |

### 差距（需追赶）

| 维度 | 我们 | 竞品最佳 | 差距 |
|------|------|---------|------|
| 局部修订 | 整章重写 | Aider SEARCH/REPLACE | 🔴 大 |
| 时间线检测 | 空壳 | ChronoGuard 增量监控 | 🔴 大 |
| 多Agent协作 | 单Agent | MALLM Critic-Editor-Verifier | 🔴 大 |
| 网文题材特化 | 通用Prompt | webnovel-writer 37模板 | 🟡 中 |
| 前端可视化 | 基础三栏 | NovelForge 卡片+图谱+工作流 | 🟡 中 |
| 事件关系图 | 无 | StoryER 4类边 | 🟡 中 |

---

## 三、第四阶段优化计划（8步）

### 步骤1：SEARCH/REPLACE 局部修订机制

**目标**：借鉴 Aider，实现 SEARCH/REPLACE block 格式的局部修订

**修改文件**：`chapter_engine.py`

**新增数据结构**：
```python
@dataclass
class TextPatch:
    search_text: str      # 需要查找的原文片段
    replace_text: str     # 替换后的新文本
    reason: str           # 修改原因
```

**核心方法**：`apply_patches(content: str, patches: List[TextPatch]) -> str`

1. 精确匹配：直接在原文中查找search_text
2. 模糊匹配（精确匹配失败时）：字符级n-gram相似度匹配
3. 应用替换：将匹配到的原文替换为replace_text
4. 返回修改后的文本 + Diff报告

**修订流程**：
1. _check_quality() 发现问题 → 生成 detailed_issues
2. 将 detailed_issues 转化为 TextPatch 列表
3. AI 生成每个 Patch 的 search_text 和 replace_text
4. apply_patches() 应用所有 Patch
5. 返回修改后文本 + Diff

**风险**：中（中文fuzzy matching需要适配）

---

### 步骤2：时间线一致性检测 — 事件三元组 + 位置矛盾

**目标**：借鉴 ChronoGuard + TempReason，实现增量时间线监控

**修改文件**：`memory_system.py` + `chapter_engine.py`

**升级 character_matrix**：增加位置时间线
```python
{
    "name": "林轩",
    "location": "天剑宗",
    "location_timeline": [
        {"chapter": 1, "location": "青石镇"},
        {"chapter": 3, "location": "天剑宗"},
        {"chapter": 5, "location": "天剑宗"}
    ],
    "knowledge_timeline": [
        {"chapter": 1, "learned": "玉佩碎裂释放剑意"},
        {"chapter": 3, "learned": "天剑宗入门功法"}
    ]
}
```

**检测逻辑**：
1. 每章生成后，AI提取角色位置变化
2. 检测位置矛盾：同一章中两个角色在不同地点互动，但前文显示他们不可能到达
3. 检测时间跨度矛盾："三天后"与实际天数不符
4. 注意力窗口：只检查前后3章

**风险**：中

---

### 步骤3：事件关系图 — 路径矛盾检测

**目标**：借鉴 StoryER，在 subplot_board 中增加事件关系

**修改文件**：`memory_system.py`

**升级 subplot_board**：
```python
{
    "subplots": [...],
    "event_relations": [
        {"from": "林轩入门", "to": "林轩获宝", "type": "BEFORE"},
        {"from": "林轩获宝", "to": "林轩突破", "type": "CAUSES"},
        {"from": "林轩入门", "to": "林轩突破", "type": "BEFORE"}
    ]
}
```

**检测逻辑**：
1. 每章生成后，AI提取事件间的时序/因果关系
2. 构建事件关系图
3. 检测路径矛盾：A before B, B before C, 但存在 C before A
4. 检测因果矛盾：A causes B, 但A未发生B却发生了

**风险**：中

---

### 步骤4：多Agent协作架构 — Critic-Editor-Verifier

**目标**：借鉴 MALLM，将质量检查和修订拆分为3个专用Agent

**新增文件**：`web/api/services/agents/`

```
agents/
├── __init__.py
├── critic_agent.py     # 评估初稿，生成编辑指令
├── editor_agent.py     # 执行局部修订（SEARCH/REPLACE）
└── verifier_agent.py   # 验证修订后的一致性
```

**协作流程**：
```
章节初稿生成
  → Critic Agent：评估质量，生成 detailed_issues + TextPatch 建议
  → Editor Agent：基于 Critic 的建议，生成 SEARCH/REPLACE blocks
  → apply_patches()：应用 Patch 到原文
  → Verifier Agent：验证修改后的一致性（检查是否引入新矛盾）
  → 返回最终章节
```

**关键设计**：
- 每个Agent有独立的 system prompt 和 temperature
- Critic: temperature=0.3（精确性优先）
- Editor: temperature=0.5（平衡创意和准确）
- Verifier: temperature=0.2（严格性优先）
- Agent之间通过结构化消息传递

**风险**：高（架构级变更）

---

### 步骤5：网文题材特化模板

**目标**：借鉴 webnovel-writer，实现10个主流题材的特化Prompt

**新增文件**：`web/api/services/genre_profiles.py`

**覆盖题材**：
1. 玄幻 — 升级打怪+夺宝
2. 仙侠 — 修仙问道+渡劫
3. 都市爽文 — 重生/系统/逆袭
4. 穿越 — 穿越+金手指
5. 游戏 — 升级+副本+PK
6. 科幻 — 星际+AI+末日
7. 悬疑 — 推理+反转
8. 历史 — 权谋+战争
9. 末世 — 生存+变异+重建
10. 系统流 — 任务+奖励+升级

**每个题材模板包含**：
```python
{
    "name": "玄幻",
    "pacing_pattern": "3章一小爽，10章一大爽",
    "cool_point_types": ["突破", "碾压", "打脸", "夺宝", "越级挑战"],
    "hook_types": ["新敌人", "神秘传承", "危机降临", "宝物现世"],
    "style_guide": "大气磅礴，侧重战斗与修炼细节描写",
    "vocabulary": ["灵气", "功法", "境界", "丹药", "法宝"],
    "taboo": ["避免现代科技词汇", "避免过于日常的对话"],
    "chapter_rhythm": {
        "small_climax": 3,
        "big_climax": 10,
        "rest_chapter": 2
    }
}
```

**集成方式**：
- 在 `_get_generation_context()` 中根据 novel.genre 加载对应模板
- 模板内容注入 Prompt 的自检规则和风格指导
- 追读力评分的爽点/钩子关键词根据题材动态调整

**风险**：低

---

### 步骤6：前端可视化增强 — 上下文预览 + 紧张度曲线 + Diff预览

**目标**：增强前端编辑器，增加3个可视化面板

**修改文件**：`web/frontend/src/views/Editor.vue` + 新增组件

**新增面板**：

1. **上下文预览面板**：生成前预览将注入Prompt的所有上下文
   - 显示Token预算分配和各信息源内容
   - 基于budget_report数据渲染

2. **紧张度曲线**：用折线图展示叙事节奏
   - 基于emotional_trajectory的pacing_score + tension_level
   - 集成Chart.js或ECharts

3. **Diff预览**：Patch修订时展示修改前后的差异
   - 集成Monaco Editor的diff视图
   - 支持接受/拒绝单条Patch

**风险**：中（前端开发量较大）

---

### 步骤7：修订记忆机制 — IncrementalReviser

**目标**：借鉴 IncrementalReviser (NAACL 2025)，记录每次修订的原因和影响

**修改文件**：`memory_system.py`

**新增 Truth File**：`revision_memory`

```python
{
    "revisions": [
        {
            "chapter": 5,
            "paragraph": 3,
            "type": "replace",
            "reason": "角色性格偏移：林轩不应使用感叹号过多",
            "affected_entities": ["林轩"],
            "constraints": ["后续章节中林轩对话保持沉稳"]
        }
    ]
}
```

**作用**：
- 多轮修订时避免新修改与旧修改冲突
- Constraint Propagation：一处修改的约束传播到所有相关位置
- 生成修改影响报告

**风险**：低

---

### 步骤8：集成测试 + ConStory 基准测试

**目标**：验证所有新功能，建立一致性基准

**测试方案**：
1. 生成5章小说，验证：
   - SEARCH/REPLACE Patch是否正确应用
   - 时间线检测是否发现位置矛盾
   - 事件关系图是否发现路径矛盾
   - 多Agent协作流程是否顺畅
   - 题材模板是否影响生成风格
   - 修订记忆是否避免冲突
2. ConStory 基准测试：
   - 人工标注5章中的一致性Bug
   - 对比系统检测的Bug与人工标注的Bug
   - 计算精确率和召回率

**风险**：无

---

## 四、实施优先级与风险评估

| 顺序 | 步骤 | 风险 | 价值 | 优先级 |
|------|------|------|------|--------|
| 1 | SEARCH/REPLACE 局部修订 | 中 | 高 | P0 — 核心能力缺失 |
| 2 | 时间线一致性检测 | 中 | 高 | P0 — ConStory关键短板 |
| 3 | 网文题材特化模板 | 低 | 中 | P1 — 网文特色 |
| 4 | 事件关系图 | 中 | 中 | P1 — 增强一致性 |
| 5 | 多Agent协作架构 | 高 | 高 | P2 — 架构升级 |
| 6 | 前端可视化增强 | 中 | 中 | P2 — 用户体验 |
| 7 | 修订记忆机制 | 低 | 中 | P2 — 多轮修订保障 |
| 8 | 集成测试 | 无 | 高 | P0 — 验证所有功能 |

**建议实施路径**：
- **第一批（1-2周）**：步骤1-3（局部修订 + 时间线检测 + 题材模板）
- **第二批（3-4周）**：步骤4-5（事件关系图 + 多Agent架构）
- **第三批（5-6周）**：步骤6-7（前端增强 + 修订记忆）
- **持续**：步骤8（集成测试贯穿始终）

---

## 五、与前三阶段的衔接

| 阶段 | 核心成果 | 第四阶段依赖 |
|------|---------|-------------|
| 第一阶段 | HEMA+ Truth 记忆架构 | 步骤2（时间线基于character_matrix） |
| 第一阶段 | Compact Memory + Episodic Memory | 步骤4（事件关系图基于subplot_board） |
| 第二阶段 | Seed Excerpt + AI双通道伏笔 | 步骤1（修订时优先处理伏笔相关问题） |
| 第二阶段 | encounter_matrix 共同历史 | 步骤2（位置矛盾检测基于角色位置） |
| 第三阶段 | Token 预算管理 | 步骤5（题材模板受预算约束） |
| 第三阶段 | ConStory 12/19子类 + 证据驱动 | 步骤1（Patch基于detailed_issues） |
| 第三阶段 | emotional_trajectory 基调检测 | 步骤6（紧张度曲线基于trajectory数据） |
| 第三阶段 | 追读力量化系统 | 步骤5（题材模板动态调整爽点关键词） |
| 第三阶段 | Lorebook 关键词触发 | 步骤5（题材词汇可自动加入Lorebook） |

---

## 六、预期成果

完成第四阶段后，天章云锦将实现：

1. **从整章重写到局部修订**：SEARCH/REPLACE Patch，Token消耗降低60-75%
2. **从空壳到完整时间线检测**：位置矛盾 + 时间跨度 + 事件关系图路径矛盾
3. **从通用到题材特化**：10个主流网文题材模板，动态调整Prompt和评分
4. **从单Agent到多Agent协作**：Critic-Editor-Verifier 三阶段修订
5. **从基础到可视化增强**：上下文预览 + 紧张度曲线 + Diff预览
6. **从无记忆到修订记忆**：多轮修订不冲突，Constraint Propagation

**对比竞品定位**：

| 维度 | WenShape | webnovel-writer | NovelForge | **天章云锦（第四阶段后）** |
|------|----------|----------------|-----------|------------------------|
| Agent架构 | 编排式5阶段 | 单Agent | 灵感助手 | **Critic-Editor-Verifier** |
| 修订方式 | Patch | 整章 | 接受/拒绝 | **SEARCH/REPLACE + Diff** |
| 时间线检测 | Canon事实表 | 事件审计 | 知识图谱 | **增量监控+事件关系图** |
| 题材特化 | 无 | 37模板 | Schema | **10题材模板+动态评分** |
| 前端可视化 | 基础 | 基础 | 卡片+图谱 | **上下文预览+曲线+Diff** |
| 修订记忆 | 无 | 无 | 无 | **Revision Memory** |
| 中文网文 | 不支持 | 原生支持 | 部分支持 | **原生支持+10题材模板** |
