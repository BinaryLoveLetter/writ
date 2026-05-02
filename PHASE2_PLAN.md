# 第二阶段详细优化计划：伏笔生命周期管理 + 角色一致性保障（2026年5月研究版）

> 研究基础：综合 2026 年最新研究成果
> 聚焦：伏笔系统深度优化 + 角色一致性强化

---

## 2026年最新研究成果

### 1. Novarrium Logic-Locking 系统（2026年商业化产品）

**核心创新：叙事纹理保留 + 相关性加权注入**

关键发现：
- **摘要会丢失叙事纹理**：传统摘要只保留"伊莲对峙了马库斯"，丢失了具体措辞、颤抖的手、持有的物品等细节
- **被动参考文档无法驱动叙事连接**：Story Bible 只能告诉 AI 发生了什么，不能告诉 AI 这件事应该如何影响后续场景
- **Logic-Locking 三阶段**：
  1. **结构化事实提取**：不只提取二值状态，还提取情感效价、具体细节、角色动态、叙事意义
  2. **相关性加权注入**：当两个角色同场时，不只注入描述，还注入他们的共同历史——对峙、背叛、休战
  3. **伏笔种子追踪**：捕获伏笔元素后，当后续场景提供自然回收机会时，注入系统将该种子包含在生成上下文中

**我们应借鉴的核心**：
- 伏笔不只记录"发生了什么"，还要记录**叙事纹理**（具体措辞、情感效价、涉及物品）
- 注入伏笔时不只列出描述，还注入**该伏笔与当前场景的关联性**
- 伏笔回收不是被动等待，而是**主动在合适的场景中催收**

### 2. InkoS Hook Ledger 系统（v1.1.0 重大更新）

**核心创新：Seed Excerpt 替代 Lifecycle Pressure**

InkoS v1.1.0 的 PR #150 显示了一个重要的架构变更：
- 旧版：`lifecycle pressure system`（基于伏笔年龄的压力系统）
- 新版：`seed excerpt approach`（种子摘录方法）

关键改动：
- `feat(hooks): replace lifecycle pressure system with seed excerpt approach`
- `feat(pipeline): align hook audit with lifecycle semantics`
- `feat(pipeline): make hook agenda pressure-aware`
- `feat(pipeline): add hook budget hint and chapter ending trail`

**Seed Excerpt 方法**：
- 不再按年龄给伏笔加压，而是保存伏笔的**原始文本摘录**（seed excerpt）
- 当新章节的场景与某个 seed excerpt 语义相关时，该伏笔被标记为"回收窗口"
- `hook budget hint`：每章有伏笔预算，控制注入 Prompt 的伏笔数量
- `chapter ending trail`：章末追踪，确保章末钩子与伏笔系统联动

**我们应借鉴的核心**：
- 伏笔应保存原始文本摘录，而非仅关键词
- 伏笔回收应基于语义相关性，而非时间压力
- 每章有伏笔预算，避免 Prompt 中伏笔过多
- 章末钩子与伏笔系统联动

### 3. Novel Assistant（Go语言本地写作工具，2026年开源）

**核心创新：Hook Tracker 跨章节构建历史**

- Hook Tracker 随章节积累，越写越智能
- 章节摘要分层压缩成全书记忆
- 30章后工具"认识"你的世界、角色和未解决线索

### 4. Inkfluence AI（2026年商业化产品）

**核心创新：预防式一致性（Prevention > Detection）**

- 两种方法对比：预防（生成时保持一致）vs 检测（写完后再检查）
- **预防远优于检测**：在生成时就保持一致，比事后检查更有效
- Smart Continue：每次生成新章节时，自动注入前2-3章的上下文
- 7种一致性错误AI能捕获：角色一致性、时间线准确性、设定一致性、情节线追踪、物品追踪、基调连续性

### 5. Lost in Stories（2026年3月 arXiv，ConStory-Checker）

**核心创新：一致性Bug的5大类19子类 + ConStory-Checker 自动检测**

- ConStory-Checker 不仅标记问题，还**指向具体文本行作为证据**
- 错误不是随机的，而是聚集在可预测的叙事区域（中段）
- 事实追踪和时间推理是最薄弱的环节

---

## 方案对比与选型

| 方案 | 伏笔管理思路 | 角色一致性思路 | 适合我们？ |
|------|------------|-------------|----------|
| **Novarrium Logic-Locking** | 叙事纹理保留 + 相关性加权注入 | 共同历史注入场景 | ✅ 核心采用 |
| **InkoS Seed Excerpt** | 原始摘录 + 语义相关回收 + 伏笔预算 | — | ✅ 核心采用 |
| **Inkfluence Prevention** | 预防 > 检测 | 2-3章上下文窗口 | ✅ 已有基础 |
| **ConStory-Checker** | — | 5大类19子类检测 | ✅ 质量检查标准 |
| **Novel Assistant Hook Tracker** | 跨章节积累 | — | 部分参考 |

### 最终方案：Seed-Excerpt + Logic-Locking 融合架构

---

## 详细实施步骤

### 步骤1：升级伏笔数据结构 — Seed Excerpt

**文件**：`web/api/services/memory_system.py`

**当前伏笔结构**：
```python
{
    "id": "h1_0",
    "description": "[第1章] 神秘的伏笔，暗示着上古剑尊的秘密",
    "planted_chapter": 1,
    "status": "planted",
    "urgency": "注意",
    "related_characters": [],
    "suggested_resolution": "",
    "deadline_chapter": 31
}
```

**升级为 Seed Excerpt 结构**：
```python
{
    "id": "h1_0",
    "description": "玉佩碎裂释放神秘剑意",
    "seed_excerpt": "林轩母亲留下的玉佩在驱逐仪式上碎裂，一缕肉眼不可见的剑意从碎片中逸出，没入林轩眉心。",  # 原始文本摘录
    "planted_chapter": 1,
    "status": "planted",
    "urgency": "注意",
    "related_characters": ["林轩"],
    "emotional_valence": "震惊+神秘",  # 情感效价（Novarrium）
    "narrative_significance": "开启主线传承",  # 叙事意义
    "involved_objects": ["玉佩碎片"],  # 涉及物品
    "suggested_resolution": "揭示玉佩中封印的剑尊残魂",
    "payoff_chapter_range": [10, 30],  # 预期回收章节范围
    "semantic_tags": ["传承", "母亲遗物", "剑意"]  # 语义标签
}
```

**关键变化**：
- `seed_excerpt`：保存伏笔的原始文本（InkoS Seed Excerpt），用于语义匹配回收
- `emotional_valence`：情感效价（Novarrium），注入 Prompt 时提供情感方向
- `narrative_significance`：叙事意义，帮助 AI 理解这个伏笔为什么重要
- `involved_objects`：涉及物品，与 resource_ledger 联动
- `payoff_chapter_range`：预期回收范围，替代固定 deadline
- `semantic_tags`：语义标签，用于向量检索匹配

### 步骤2：升级伏笔检测 — 关键词 + AI 双通道

**文件**：`web/api/services/memory_system.py`

**当前**：`update_pending_hooks()` 只用22个关键词
**目标**：保留关键词快速通道 + 每5章 AI 扫描

新增 `_ai_detect_hooks()` 方法：
```python
async def _ai_detect_hooks(self, chapter_number, chapter_content):
    """每5章用AI检测隐含伏笔，提取Seed Excerpt"""
    if chapter_number % 5 != 0:
        return
    preview = chapter_content[:1500]
    
    prompt = f"""请分析以下章节内容，提取其中埋设的伏笔或悬念。
对每个伏笔，请提供：
1. description: 简短描述（10字以内）
2. seed_excerpt: 原文中的关键句子（保留原文措辞）
3. emotional_valence: 情感效价（如"神秘+期待"）
4. narrative_significance: 叙事意义（如"开启暗线"）
5. semantic_tags: 语义标签（2-3个关键词）
6. payoff_range: 预期回收的章节范围 [最早, 最晚]

只返回JSON数组。

章节内容（第{chapter_number}章）：
{preview}

伏笔列表："""
    
    result = self.llm.generate_json(prompt, max_tokens=500, temperature=0.2)
    # ... 写入 pending_hooks ...
```

### 步骤3：升级伏笔回收 — 语义相关回收（替代关键词匹配）

**文件**：`web/api/services/memory_system.py`

**删除**：L293-298 的关键词匹配回收逻辑

**新增**：`_ai_check_hook_resolution()` + `_semantic_match_hooks()`

```python
async def _ai_check_hook_resolution(self, chapter_number, chapter_content):
    """每5章用AI判断伏笔是否被回收"""
    if chapter_number % 5 != 0:
        return
    current = self.get_truth_file('pending_hooks')
    active_hooks = [h for h in current.get('hooks', [])
                    if h.get('status') in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE)]
    if not active_hooks:
        return
    
    # 只检查在回收窗口内的伏笔
    payoff_candidates = []
    for h in active_hooks:
        payoff_range = h.get('payoff_chapter_range', [0, 999])
        if payoff_range[0] <= chapter_number <= payoff_range[1]:
            payoff_candidates.append(h)
    if not payoff_candidates:
        return
    
    # 构建包含 seed_excerpt 的伏笔列表
    hooks_text = "\n".join([
        f"- [{h['id']}] {h.get('description', '')}\n  原文摘录：{h.get('seed_excerpt', '无')}"
        for h in payoff_candidates[:8]
    ])
    preview = chapter_content[:1200]
    
    prompt = f"""以下是小说中尚未回收的伏笔，以及最新章节的内容。
请判断哪些伏笔在本章中已经被回收或呼应。
判断标准：本章内容直接回应了伏笔的seed_excerpt中的情节或暗示。
只返回已被回收的伏笔ID列表（JSON数组），如果没有则返回空数组。

未回收伏笔：
{hooks_text}

最新章节（第{chapter_number}章）：
{preview}

已被回收的伏笔ID列表："""
    
    result = self.llm.generate_json(prompt, max_tokens=200, temperature=0.1)
    # ... 更新状态 ...
```

### 步骤4：伏笔预算与章末钩子联动

**文件**：`web/api/services/memory_system.py` + `quality_prompts.py`

**InkoS 的 hook budget hint**：每章最多注入3-5个伏笔到 Prompt

在 `format_truth_files_for_prompt()` 中实现：
```python
# 伏笔预算：按优先级排序，最多注入5个
active_hooks = [h for h in hooks if h.get('status') in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE)]
active_hooks.sort(key=lambda h: (
    0 if h.get('urgency') == HOOK_URGENCY_MUST else (1 if h.get('urgency') == HOOK_URGENCY_URGENT else 2),
    -h.get('planted_chapter', 0)
))
budget_hooks = active_hooks[:5]  # 伏笔预算：5个

lines = []
for h in budget_hooks:
    urgency = h.get('urgency', '')
    desc = h.get('description', '')
    excerpt = h.get('seed_excerpt', '')
    significance = h.get('narrative_significance', '')
    suggestion = h.get('suggested_resolution', '')
    
    line = f"[{urgency}] {desc}"
    if significance:
        line += f"\n  叙事意义：{significance}"
    if excerpt and len(excerpt) <= 80:
        line += f"\n  原文线索：{excerpt}"
    if suggestion:
        line += f"\n  建议方向：{suggestion}"
    lines.append(line)
```

**章末钩子联动**：在 Prompt 的自检规则中增加：
```
本章结尾必须设置一个钩子（悬念/转折/新发现），且该钩子应与至少一个活跃伏笔相关联。
```

### 步骤5：升级角色一致性 — 共同历史注入

**文件**：`web/api/services/memory_system.py` + `chapter_engine.py`

**Novarrium 的核心发现**：当两个角色同场时，不只注入角色描述，还注入他们的**共同历史**。

在 `format_truth_files_for_prompt()` 中增强角色信息：
```python
# 当前：只显示角色属性
# 升级：显示角色属性 + 与其他角色的共同历史

cm = truth_files.get('character_matrix', {})
chars = cm.get('characters', [])
encounters = cm.get('encounter_matrix', {})

if chars:
    lines = []
    for c in chars[:8]:
        name = c.get('name', '')
        parts = [f"- {name}"]
        if c.get('current_power'): parts.append(f"实力:{c['current_power']}")
        if c.get('location'): parts.append(f"位置:{c['location']}")
        if c.get('emotional_state'): parts.append(f"情绪:{c['emotional_state']}")
        if c.get('speech_samples'): parts.append(f"语言风格:{' / '.join(c['speech_samples'][:2])}")
        lines.append(' | '.join(parts))
        
        # 新增：共同历史
        for other_name, encounter in encounters.items():
            if name in other_name:
                trend = encounter.get('relationship_trend', '')
                last_met = encounter.get('last_met', '')
                if trend or last_met:
                    lines.append(f"  → 与{other_name.replace(name, '').strip('-')}的关系：{trend}（最近第{last_met}章互动）")
    
    result['characters_info'] = '\n'.join(lines)
```

### 步骤6：修复 _calc_consistency 使用 Truth Files

**文件**：`web/api/services/chapter_engine.py`，L982-1055

**当前问题**：`characters = context.get('characters', [])` 为空列表
**修复**：从 truth_files 读取 + 增加资源一致性检查

```python
@staticmethod
def _calc_consistency(content: str, context: Dict) -> float:
    score = 70.0
    
    # 从 Truth Files 读取
    truth_files = context.get('truth_files', {})
    character_matrix = truth_files.get('character_matrix', {})
    characters = character_matrix.get('characters', [])
    if not characters:
        characters = context.get('characters', [])
    if not characters:
        return 75.0
    
    # ... 保留原有角色名出现+语言习惯检查 ...
    
    # 新增：实力一致性
    for ch in characters:
        power = ch.get('current_power', '')
        name = ch.get('name', '')
        if name and power and name in content:
            downgrade_words = ['跌落', '倒退', '退化', '失去修为']
            if any(w in content for w in downgrade_words) and name in content:
                score -= 5
    
    # 新增：资源一致性
    resource_ledger = truth_files.get('resource_ledger', {})
    consumed = [it for it in resource_ledger.get('items', []) if it.get('status') == '已消耗']
    for it in consumed:
        name = it.get('name', '')
        if name and len(name) >= 3:
            use_patterns = [f'拿出{name[:3]}', f'取出{name[:3]}', f'使用{name[:3]}']
            if any(p in content for p in use_patterns):
                score -= 10
    
    return min(100, max(0, score))
```

### 步骤7：升级 _check_quality 增加 ConStory 标准

**文件**：`web/api/services/chapter_engine.py`

基于 ConStory-Bench 的5大类，增加检查：

```python
# 1. 角色化检查
# - 记忆矛盾：角色说出不知道的信息
# - 知识冲突：角色行为与知识边界矛盾
# - 实力波动：对比 character_matrix 的 current_power

# 2. 事实细节检查
# - 资源矛盾：使用已消耗物品

# 3. 伏笔一致性检查
# - 紧急伏笔是否被回应
# - 章末是否设置了新钩子

# 4. 时间线检查（简化版）
# - 事件顺序是否与摘要矛盾

# 5. 世界规则检查
# - 是否违反 world_state 的 core_rules
```

### 步骤8：集成测试

1. 生成3章，验证：
   - AI 伏笔检测是否发现隐含伏笔（含 seed_excerpt）
   - AI 伏笔回收检测是否准确
   - 伏笔预算是否生效（最多5个注入）
   - 角色信息是否包含共同历史
   - 资源一致性检查是否工作
2. 对比优化前后的质量检查结果

---

## 实施顺序

| 顺序 | 改动 | 文件 | 风险 |
|------|------|------|------|
| 1 | 升级伏笔数据结构为Seed Excerpt | memory_system.py | 低（数据格式扩展） |
| 2 | 新增AI伏笔检测（双通道） | memory_system.py | 低（新方法） |
| 3 | 升级伏笔回收为语义相关回收 | memory_system.py | 中（替换旧逻辑） |
| 4 | 伏笔预算+章末钩子联动 | memory_system.py + quality_prompts.py | 低 |
| 5 | 升级角色信息为共同历史注入 | memory_system.py | 低 |
| 6 | 修复_calc_consistency使用Truth Files | chapter_engine.py | 中 |
| 7 | 升级_check_quality增加ConStory标准 | chapter_engine.py | 低 |
| 8 | 集成测试 | 测试脚本 | 无 |

---

## 与原计划的关键差异

| 维度 | 原计划 | 更新后（2026年研究版） |
|------|--------|---------------------|
| 伏笔数据 | 只有description | **Seed Excerpt + 情感效价 + 叙事意义 + 语义标签** |
| 伏笔检测 | 22个关键词 | **关键词 + AI双通道** |
| 伏笔回收 | 关键词匹配（误判高） | **AI语义判断 + 回收窗口** |
| 伏笔注入 | 无限制 | **伏笔预算（5个/章）** |
| 角色信息 | 只显示属性 | **属性 + 共同历史 + 关系趋势** |
| 质量检查 | 19个AI感关键词 | **ConStory 5大类19子类** |
| 章末钩子 | 无联动 | **与伏笔系统联动** |
