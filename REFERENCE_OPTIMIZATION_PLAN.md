# 参考库高效利用优化计划

> 核心目标：让参考库从"摆设"变成真正驱动生成质量的核心引擎
> 核心问题：当前参考库只用了 style_notes 的文本描述，LLM对抽象描述的模仿效果极差

---

## 问题诊断：当前参考库的3大瓶颈

### 瓶颈1：抽象描述 vs 具体示例

**当前**：注入Prompt的是这样的抽象描述——
```
语言风格：文白夹杂，善用排比和对仗
节奏特征：每3-5章一小高潮
模仿建议：1.保持文白夹杂 2.每3章反转
```

**问题**：LLM看到"文白夹杂"4个字，根本不知道具体怎么写。就像告诉一个人"你要像剑来那样写"，不如直接给他看剑来的3段原文。

**应该**：注入具体的代表性段落，让LLM从示例中学习风格——
```
【参考风格示例 — 《剑来》高潮段落】
陈平安猛然抬头，瞳孔中倒映出那道从天而降的剑光。
他没有退。
退一步，身后就是那座城，城里住着的人他认识，名字他记得，脸他忘不掉。
所以他不退。
剑光落下来的时候，他抬起手，一拳轰出。
拳风和剑光在半空中撞在一起，炸开的气浪把整条街的瓦片都掀飞了。
——模仿要点：短句推进节奏、用"不退"制造人物弧光、动作描写简洁有力
```

### 瓶颈2：随机采样 vs 场景匹配

**当前**：5个固定位置采样（开头/前段/1/2/后段/3/4/结尾），不管当前生成什么类型的章节

**问题**：生成高潮章时，参考的可能是《剑来》的日常喝茶片段，风格指导完全错位

**应该**：根据当前章节的节奏类型，从参考作品中找到**同类型场景**的段落

### 瓶颈3：注入位置偏后

**当前**：参考风格放在"前情提要"和"大纲"之间

**问题**：LLM的注意力被紧邻的大纲占据，参考风格容易被"淹没"

**应该**：将风格示例放在系统Prompt的"行为宪法"之后，作为"风格锚定"

---

## 优化方案

### 方案1：参考段落库 — 从"描述风格"到"示例风格"

#### 1.1 新增参考段落表

```sql
CREATE TABLE IF NOT EXISTS reference_passages (
    id TEXT PRIMARY KEY,
    reference_id TEXT NOT NULL,          -- 关联 references 表
    passage_text TEXT NOT NULL,          -- 段落原文（200-500字）
    passage_type TEXT NOT NULL,          -- 场景类型：climax/transition/revelation/cooldown/opening/dialogue/action/emotion
    emotion_intensity TEXT DEFAULT 'medium',  -- high/medium/low
    style_tags TEXT,                     -- 风格标签 JSON 数组
    quality_score REAL DEFAULT 0,        -- 代表性评分 0-1
    chapter_source TEXT,                 -- 来源章节号
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (reference_id) REFERENCES "references"(id)
);
CREATE INDEX IF NOT EXISTS idx_passages_ref_type ON reference_passages(reference_id, passage_type);
CREATE INDEX IF NOT EXISTS idx_passages_type ON reference_passages(passage_type, quality_score);
```

#### 1.2 段落提取算法

在 `_do_deep_analyze` 中增加段落提取步骤：

```
输入：参考作品全文（或采样片段）
输出：6种场景类型的代表性段落，每种2-3段

算法：
1. 将全文按段落分割
2. 对每个段落计算：
   - 情绪强度分（基于情绪关键词密度）
   - 对话密度分（对话行占比）
   - 动作密度分（动词/动作词密度）
   - 描写密度分（形容词/感官词密度）
3. 分类规则：
   - climax：情绪强度>0.7 + 动作密度>0.5 → 高潮段落
   - dialogue：对话密度>0.6 → 对话段落
   - action：动作密度>0.5 + 对话密度<0.3 → 动作段落
   - emotion：情绪强度>0.5 + 描写密度>0.4 → 情感段落
   - transition：情绪强度<0.3 + 对话密度<0.3 → 过渡段落
   - cooldown：情绪强度<0.3 + 描写密度>0.3 → 缓冲段落
4. 每种类型取质量评分最高的2-3段
5. 质量评分 = 段落长度适中度 + 信息密度 + 文学性指标
```

#### 1.3 段落注入格式

```python
# 新的 format_reference_styles 实现
def format_reference_styles(refs: List[Dict], rhythm_type: str = "transition") -> str:
    parts = []
    for r in refs:
        # 获取匹配当前节奏类型的段落
        passages = fetch_all(
            "SELECT passage_text, style_tags FROM reference_passages "
            "WHERE reference_id = ? AND passage_type = ? "
            "ORDER BY quality_score DESC LIMIT 2",
            (r['id'], rhythm_type)
        )

        analysis = json.loads(r.get('style_notes', '{}'))

        if passages:
            # 有具体段落 → 示例驱动
            parts.append(f"【参考风格 — 《{r['title']}》】")
            parts.append(f"风格概要：{analysis.get('language_style', '')}")
            parts.append(f"模仿要点：{analysis.get('imitation_guide', '')}")
            parts.append("")
            for p in passages:
                tags = json.loads(p['style_tags']) if p['style_tags'] else []
                parts.append(f"示例段落：")
                parts.append(p['passage_text'])
                if tags:
                    parts.append(f"——技法标注：{'、'.join(tags[:3])}")
                parts.append("")
        else:
            # 无段落 → 降级为描述模式
            parts.append(f"【参考风格 — 《{r['title']}》】")
            parts.append(f"语言风格：{analysis.get('language_style', '')}")
            parts.append(f"模仿建议：{analysis.get('imitation_guide', '')}")

    return "\n".join(parts)
```

#### 1.4 改动清单

| 文件 | 改动 |
|------|------|
| `database.py` | 新增 reference_passages 表 + 索引 |
| `references.py` | _do_deep_analyze 增加段落提取步骤 |
| `reference_search.py` | format_reference_styles 重写为示例驱动 |
| `chapter_engine.py` | 传入 rhythm_type 到 format_reference_styles |

---

### 方案2：场景感知采样 — 从参考作品中找"同类场景"

#### 2.1 段落级情绪标注

在段落提取时，同时标注每个段落的情绪特征：

```python
EMOTION_LABELS = {
    "tension": ["紧张", "危险", "威胁", "逼近", "对峙"],
    "explosion": ["爆发", "怒吼", "厮杀", "粉碎", "毁灭"],
    "revelation": ["发现", "真相", "秘密", "揭露", "震惊"],
    "warmth": ["温暖", "微笑", "安宁", "陪伴", "守护"],
    "loss": ["失去", "离别", "死亡", "牺牲", "消逝"],
    "hope": ["希望", "突破", "觉醒", "重生", "黎明"],
}
```

#### 2.2 生成时匹配逻辑

```
当前章节节奏类型 = climax
    → 从 reference_passages 中查找 passage_type = 'climax'
    → 按质量评分排序，取 Top 2 段落
    → 注入 Prompt 作为"风格锚定示例"

当前章节节奏类型 = cooldown
    → 从 reference_passages 中查找 passage_type = 'cooldown' OR 'emotion'
    → 按质量评分排序，取 Top 2 段落
    → 注入 Prompt
```

#### 2.3 多参考混合策略

当有多条参考时，不是简单拼接，而是**智能混合**：

```
参考1《剑来》→ 高潮段落2段（动作+短句风格）
参考2《凡人修仙传》→ 高潮段落1段（策略+智谋风格）

混合策略：
- 如果2条参考的风格关键词重叠率>30% → 都注入（风格互补）
- 如果重叠率<30% → 只注入与当前小说题材更匹配的那条
```

---

### 方案3：风格锚定 — 注入位置前移 + 双重锚定

#### 3.1 系统Prompt中的"风格锚定"

当前 Prompt 结构：
```
STATIC_SYSTEM_PROMPT（行为宪法 + 硬性禁止）
    ↓
缓存边界（前文摘要）
    ↓
动态区（参考风格 ← 当前位置，容易被淹没）
    ↓
本章大纲（LLM注意力集中在这里）
```

优化后 Prompt 结构：
```
STATIC_SYSTEM_PROMPT（行为宪法 + 硬性禁止）
    ↓
★ 风格锚定（参考段落示例 + 模仿要点）← 前移到系统层
    ↓
缓存边界（前文摘要）
    ↓
动态区（节奏指令 + 爽点类型）
    ↓
★ 风格提醒（1句话提醒：请参照上述《剑来》的风格写作）← 尾部锚定
    ↓
本章大纲
```

**双重锚定原理**：
- 头部锚定：在系统Prompt层注入具体示例，LLM在生成时"记住"这个风格
- 尾部锚定：在大纲前1行再次提醒，确保LLM不会"忘记"风格要求

#### 3.2 quality_prompts.py 改动

```python
# 在 STATIC_SYSTEM_PROMPT 之后新增风格锚定槽位
STYLE_ANCHOR_SLOT = """
## 风格锚定（请严格参照以下示例的写作风格）

{style_examples}

**核心模仿要点**：
{imitation_points}

在后续创作中，你的语言风格、句式节奏、描写方式必须与上述示例保持一致。
"""

# 在大纲之前新增风格提醒
STYLE_REMINDER = "⚠️ 写作风格提醒：请参照上方《{ref_title}》的风格示例创作，保持{style_keywords}的语言特征。"
```

---

### 方案4：参考作品风格指纹 — 量化风格特征

#### 4.1 风格指纹维度

在 `_do_deep_analyze` 中增加量化分析：

| 维度 | 计算方式 | 示例值 |
|------|---------|--------|
| 平均段落长度 | 全文章落长度的均值 | 187字 |
| 段落长度变异系数 | 标准差/均值 | 0.52 |
| 对话占比 | 对话行字数/总字数 | 23% |
| 平均句长 | 句号间字数的均值 | 18.2字 |
| 四字成语密度 | 成语数/千字 | 3.2/千字 |
| 感官描写密度 | 五感词数/千字 | 1.8/千字 |
| 动词占比 | 动词数/总词数 | 18% |
| 文白比 | 文言词汇/白话词汇 | 0.15 |
| 短句占比 | <10字句子占比 | 32% |
| 长句占比 | >30字句子占比 | 12% |

#### 4.2 风格指纹注入

将量化指标转化为LLM可理解的指令：

```python
def fingerprint_to_instructions(fingerprint: dict) -> str:
    instructions = []

    avg_para = fingerprint.get('avg_paragraph_length', 150)
    if avg_para < 100:
        instructions.append("段落要短促有力，多数段落不超过3句话")
    elif avg_para > 250:
        instructions.append("段落可以较长，允许5-8句的详细描写")
    else:
        instructions.append("段落长度适中，长短交替出现")

    dialogue_ratio = fingerprint.get('dialogue_ratio', 0.2)
    if dialogue_ratio > 0.3:
        instructions.append(f"对话占比约{dialogue_ratio:.0%}，用对话推进剧情")
    elif dialogue_ratio < 0.1:
        instructions.append("对话较少，以叙述和描写为主")

    short_ratio = fingerprint.get('short_sentence_ratio', 0.2)
    if short_ratio > 0.3:
        instructions.append("多用短句制造节奏感，关键处用1-3字的极短句")

    return "；".join(instructions)
```

---

### 方案5：参考库与Anti-Slop联动

#### 5.1 从参考作品中学习"替代词"

当前 Anti-Slop v2 的替代词是手工编写的。可以从参考作品中自动提取：

```
算法：
1. 在参考作品段落中搜索"心中一紧"等AI高频词
2. 找到该词出现的上下文（前后50字）
3. 统计该参考作品中替代"心中一紧"的实际写法
4. 将这些真实替代词注入 Anti-Slop 的替代建议

示例：
《剑来》中表达"紧张"的方式：
- "手按在剑柄上"（动作替代）
- "脚步顿了一拍"（微动作替代）
- "喉咙里那口气没吐出来"（生理反应替代）

→ 自动更新 EMOTION_ALTERNATIVES["心中一紧"]["climax"] 
   加入这些从真实作品中学到的替代方式
```

#### 5.2 参考作品的"AI感基线"

用 Anti-Slop 检测参考作品，建立"真人作品的AI感基线"：

```
《剑来》的 Anti-Slop 检测结果：
- filler密度：0.8次/百字（低于阈值3.0）
- emotion_tell密度：0.3次/百字（低于阈值2.0）
- action_cliche密度：0.1次/百字

→ 结论：真人作品的AI感指标远低于当前阈值
→ 优化：将生成内容的AI感目标设定为"不超过参考作品的1.5倍"
```

---

## 实施优先级

| 优先级 | 方案 | 预期收益 | 改动量 |
|--------|------|---------|--------|
| **P0** | 方案1：参考段落库（示例驱动） | 生成风格一致性提升50%+ | 中 |
| **P0** | 方案3：风格锚定（位置前移+双重锚定） | 参考风格被LLM"记住"的概率翻倍 | 小 |
| **P1** | 方案2：场景感知采样 | 高潮章参考高潮段落，风格指导不再错位 | 中 |
| **P1** | 方案4：风格指纹 | 量化风格特征，从"感觉像"到"数据证明像" | 中 |
| **P2** | 方案5：Anti-Slop联动 | 从真实作品学习替代词，AI感进一步降低 | 小 |

---

## 预期效果对比

| 维度 | 当前 | 优化后 |
|------|------|--------|
| 参考风格影响力度 | 低（抽象描述，LLM经常忽略） | 高（具体示例+双重锚定，LLM必须遵循） |
| 场景匹配度 | 无（随机采样） | 高（高潮章参考高潮段落） |
| 风格可量化性 | 无（只有文字描述） | 有（10维风格指纹） |
| AI感降低效果 | 依赖手工替代词 | 从真实作品自动学习替代方式 |
| 参考库利用率 | ~20%（只用style_notes文本） | ~80%（段落+指纹+替代词+场景匹配） |

---

## 文件改动预估

| 文件 | 方案1 | 方案2 | 方案3 | 方案4 | 方案5 |
|------|-------|-------|-------|-------|-------|
| `database.py` | +15行（新表） | - | - | - | - |
| `references.py` | +80行（段落提取） | +30行（场景标注） | - | +40行（指纹计算） | - |
| `reference_search.py` | +50行（格式化重写） | +20行（场景匹配） | - | +20行（指纹注入） | +30行（替代词提取） |
| `quality_prompts.py` | - | - | +30行（锚定槽位） | +15行（指纹指令） | - |
| `chapter_engine.py` | +5行 | +5行 | +10行（位置调整） | +5行 | +10行 |
| `anti_slop.py` | - | - | - | - | +30行（动态替代） |

**总计约350行新增代码，0个新文件**
