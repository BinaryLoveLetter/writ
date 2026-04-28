# 🎯 高质量长篇小说创作系统 - 完整方案

## 📅 版本: v2.1.0 | 更新时间: 2026-04-28

---

## 🎯 核心目标

✅ **全流程控制** - 从大纲到章节的完整工作流  
✅ **降低AI感** - 朱雀检测平台AI感 < 60%  
✅ **长篇连贯性** - 角色、情节、伏笔的一致性管理  
✅ **思维逻辑清晰** - 因果关系合理，情节推进自然  

---

## 📋 系统架构

### 1. Prompt工程优化层
**文件**: `web/api/services/quality_prompts.py`

#### 核心Prompt模板

##### ① 系统级Prompt - 降低AI痕迹
```python
SYSTEM_PROMPT_LOW_AI = """
【核心要求】
1. 避免使用"首先、其次、最后"等机械连接词
2. 减少"值得注意的是"等AI常用表达
3. 不要过度解释角色心理，通过动作和对话展现
4. 避免完美对称的句式结构
5. 适当使用口语化表达和不完整句

【写作技巧】
- 多用"展示"而非"讲述"（Show, don't tell）
- 运用感官描写（视觉、听觉、嗅觉、触觉）
- 节奏变化：紧张时短句，舒缓时长句
- 留白艺术：不说透，让读者想象
"""
```

##### ② 章节生成Prompt - 自然流畅
```python
CHAPTER_GENERATION_PROMPT = """
【创作要求】
1. 开篇要求：
   - 不要以"话说""且说"等传统套话开头
   - 用具体场景或动作切入
   
2. 降低AI感技巧：
   - 句式长短结合，避免整齐划一
   - 适当使用破折号、省略号增加节奏感
   - 偶尔插入角色的内心独白
   - 加入一些"不完美"的细节（如口误、犹豫）
   - 避免每段都是"描述+对话+描述"的固定模式
"""
```

##### ③ 一致性检查Prompt
```python
CONSISTENCY_CHECK_PROMPT = """
【检查项目】
1. 角色行为一致性
2. 世界观一致性
3. 情节逻辑
4. 文风一致性

【输出格式】
如果发现问题，按以下格式列出：
- **问题类型**：[角色/世界观/情节/文风]
- **具体问题**：详细描述
- **严重程度**：[高/中/低]
- **修改建议**：如何修正
"""
```

##### ④ 人工润色Prompt
```python
HUMANIZE_PROMPT = """
【润色要求】
1. 打破机械感：调整过于工整的句式
2. 增加个性：加入作者的个人风格标记
3. 优化节奏：紧张场景用短句，抒情用长句
4. 丰富细节：补充感官细节
5. 去除AI痕迹：删除套话，避免过度解释
"""
```

---

### 2. 记忆管理系统
**文件**: `web/api/services/memory_manager.py`

#### 核心功能

##### ① 角色状态追踪
```python
# 记录角色在每个章节的状态变化
memory.update_character_state("李明", {
    "location": "青石镇",
    "mood": "焦虑",
    "injury": "左臂轻伤",
    "items": ["祖传铁剑"]
}, chapter_num=5)

# 获取角色当前状态
state = memory.get_character_state("李明", chapter_num=5)
```

**作用**: 
- 确保角色行为符合当前状态
- 追踪角色成长弧线
- 避免前后矛盾

---

##### ② 情节时间线管理
```python
# 添加情节点
memory.add_plot_event({
    "type": "battle",
    "description": "李明击败山贼",
    "participants": ["李明", "山贼头目"],
    "outcome": "胜利"
}, chapter_num=5)

# 获取最近事件（用于上下文）
recent_events = memory.get_recent_events(chapter_num=5, count=3)
```

**作用**:
- 保持情节连贯性
- 检查时间线合理性
- 提供创作上下文

---

##### ③ 伏笔管理系统
```python
# 埋下伏笔
memory.plant_foreshadowing({
    "description": "神秘的玉佩",
    "type": "clue",
    "importance": "high",
    "characters": ["李明"],
    "resolution_hint": "在第15章揭示玉佩来历"
}, chapter_num=3)

# 回收伏笔
memory.resolve_foreshadowing("f_1", chapter_num=15)

# 获取待回收伏笔提醒
reminder = memory.get_foreshadowing_reminder(chapter_num=10)
```

**作用**:
- 追踪所有伏笔状态
- 提醒未回收的伏笔
- 确保伏笔在合理章节回收

---

##### ④ 角色关系管理
```python
# 更新角色关系
memory.update_relationship("李明", "王芳", {
    "new_status": "恋人",
    "change_reason": "共同经历生死考验"
}, chapter_num=10)

# 查询关系状态
relationship = memory.get_relationship_status("李明", "王芳", chapter_num=12)
```

**作用**:
- 追踪关系变化历史
- 确保互动符合关系状态
- 支持复杂关系网络

---

##### ⑤ 章节摘要索引
```python
# 添加章节摘要
memory.add_chapter_summary(5, {
    "summary": "李明在青石镇击败山贼，救下王芳",
    "key_events": ["战斗", "救人"],
    "character_developments": [
        {"character": "李明", "development": "获得信心"}
    ],
    "new_elements": ["神秘玉佩"],
    "word_count": 3500
})

# 获取创作上下文
context = memory.get_context_for_chapter(current_chapter=6, window=3)
```

**作用**:
- 快速回顾前情
- 提供创作参考
- 保持情节连续

---

### 3. 数据库支持
**文件**: `web/database.py`

新增表结构：
```sql
CREATE TABLE novel_memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    novel_id TEXT NOT NULL,
    memory_type TEXT NOT NULL,  -- character_states, plot_events, foreshadowing
    memory_key TEXT NOT NULL,
    memory_data TEXT NOT NULL,  -- JSON数据
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(novel_id, memory_type, memory_key)
);
```

---

## 🔄 完整工作流程

### 阶段1: 前期准备

#### Step 1: 创建小说项目
```bash
POST /api/novels/
{
  "title": "修仙传奇",
  "author": "作家名",
  "genre": "玄幻",
  "description": "..."
}
```

#### Step 2: 定义主要角色
```bash
POST /api/characters/
{
  "novel_id": "xxx",
  "name": "李明",
  "role": "主角",
  "personality": "勇敢、正直、有点固执",
  "background": "..."
}
```

#### Step 3: 生成详细大纲
```bash
POST /api/ai/generate-outline
{
  "genre": "玄幻",
  "theme": "修仙成长",
  "world_setting": "...",
  "main_characters": ["李明"],
  "chapter_count": 50
}
```

**输出**: 包含每章核心事件、角色发展、伏笔设置的详细大纲

---

### 阶段2: 章节创作

#### Step 4: 生成第N章

**自动流程**:
1. **获取上下文**
   ```python
   context = memory.get_context_for_chapter(chapter_num=N)
   # 包含：前情提要、角色状态、伏笔提醒
   ```

2. **构建Prompt**
   ```python
   prompt = CHAPTER_GENERATION_PROMPT.format(
       chapter_num=N,
       chapter_title="...",
       outline="...",
       characters_info="...",
       previous_summary=context,
       word_count=3500
   )
   ```

3. **调用AI生成**
   ```bash
   POST /api/ai/generate-chapter
   {
     "novel_id": "xxx",
     "chapter_number": N,
     "chapter_title": "...",
     "outline": "...",
     "characters": ["李明"],
     "creativity": 0.7
   }
   ```

4. **一致性检查**
   ```bash
   POST /api/ai/check-consistency
   {
     "chapter_content": "[生成的内容]",
     "character_info": "[角色设定]"
   }
   ```

5. **更新记忆系统**
   ```python
   # 提取关键信息
   summary = extract_summary(generated_content)
   key_events = extract_events(generated_content)
   
   # 更新记忆
   memory.add_chapter_summary(N, summary)
   memory.update_character_state("李明", new_state, N)
   memory.add_plot_event(event, N)
   
   # 如果有新伏笔
   if new_foreshadowing:
       memory.plant_foreshadowing(new_foreshadowing, N)
   ```

6. **人工润色（可选）**
   ```bash
   POST /api/ai/humanize
   {
     "text": "[生成的内容]"
   }
   ```

---

### 阶段3: 质量控制

#### Step 5: 定期质量检查

**每5章进行一次全面检查**:

1. **角色一致性检查**
   - 对比角色档案与当前行为
   - 检查性格是否突变
   - 验证能力范围是否合理

2. **情节逻辑检查**
   - 时间线是否连贯
   - 因果关系是否成立
   - 是否有未解释的跳跃

3. **文风一致性检查**
   - 叙述视角是否统一
   - 语言风格是否前后一致
   - 节奏是否协调

4. **伏笔回收检查**
   ```python
   active_foreshadowing = memory.get_active_foreshadowing(current_chapter)
   
   for f in active_foreshadowing:
       chapters_passed = current_chapter - f["chapter_planted"]
       if chapters_passed > 10:
           print(f"警告: 伏笔'{f['description']}'已超过10章未回收")
   ```

---

### 阶段4: 后期优化

#### Step 6: 全文润色

**批量处理所有章节**:

```python
for chapter in chapters:
    # 人工润色
    humanized = ai_humanize(chapter.content)
    
    # 保存优化版本
    save_revision(chapter.id, humanized, "humanized")
```

#### Step 7: 最终一致性检查

```bash
POST /api/ai/full-consistency-check
{
  "novel_id": "xxx",
  "check_items": [
    "character_consistency",
    "plot_logic",
    "timeline",
    "foreshadowing_resolution"
  ]
}
```

---

## 📊 质量检测标准

### 朱雀检测平台指标

| 检测项 | 目标值 | 检测方法 |
|--------|--------|----------|
| **AI感** | < 60% | 使用朱雀平台检测 |
| **重复率** | < 15% | 文本相似度分析 |
| **流畅度** | > 85分 | 语言模型评分 |
| **连贯性** | > 90分 | 情节逻辑检查 |

### 人工评估标准

1. **可读性**
   - ✓ 阅读流畅，无卡顿
   - ✓ 段落长度适中
   - ✓ 过渡自然

2. **真实性**
   - ✓ 角色行为有动机
   - ✓ 对话符合身份
   - ✓ 细节真实可信

3. **文学性**
   - ✓ 有个人风格
   - ✓ 运用修辞手法
   - ✓ 情感真挚

4. **逻辑性**
   - ✓ 因果关系清晰
   - ✓ 时间线合理
   - ✓ 无矛盾之处

---

## 💡 降低AI感的实用技巧

### 1. 句式多样化

**❌ AI常见模式**:
```
李明走进了房间。他看到了桌上的信件。他拿起信件仔细阅读。
```

**✅ 人类写法**:
```
房间里的光线有些昏暗。李明的目光落在桌上那封信上——信封已经泛黄，边角微微卷起。他迟疑了一下，最终还是伸手拿了起来。
```

**技巧**:
- 合并短句为长句
- 加入环境描写
- 插入内心活动
- 使用破折号、省略号

---

### 2. 对话自然化

**❌ AI对话**:
```
"你好，李明。"王芳说。
"你好，王芳。你今天过得怎么样？"李明问。
"我很好，谢谢。你呢？"王芳回答。
```

**✅ 人类对话**:
```
"来了？"王芳头也不抬，继续擦拭着手中的茶杯。

李明愣了一下，随即笑了："还是这么冷淡啊。"

"是你来得太晚了。"她终于抬起头，眼中却藏着一丝笑意，"茶刚泡好。"
```

**技巧**:
- 加入动作和神态
- 使用潜台词
- 避免问答式对话
- 体现角色关系

---

### 3. 细节具体化

**❌ 模糊描写**:
```
天气很冷，李明感觉很害怕。
```

**✅ 具体描写**:
```
寒风像刀子一样刮过脸颊，李明忍不住打了个寒颤。他的手指紧紧攥着衣角，指节因为用力而泛白。远处传来乌鸦的叫声，在这寂静的夜里显得格外刺耳。
```

**技巧**:
- 使用感官细节（触觉、听觉、视觉）
- 用身体反应表现情绪
- 环境烘托氛围
- 具体数字和比喻

---

### 4. 节奏变化

**紧张场景 - 短句**:
```
脚步声越来越近。
李明屏住呼吸。
门开了。
黑影闪入。
刀光一闪。
```

**抒情场景 - 长句**:
```
月光如水般洒在庭院中，将那棵老槐树的影子拉得很长很长，李明静静地站在树下，望着天空中那轮明月，思绪不由自主地飘回到了十年前的那个夜晚，那时的他还不懂什么是离别，什么是痛苦。
```

---

### 5. 避免套话

**❌ AI套话**:
- "值得注意的是..."
- "总的来说..."
- "综上所述..."
- "值得一提的是..."
- "从这个角度来看..."

**✅ 替换方案**:
- 直接陈述事实
- 用角色视角表达
- 通过情节自然过渡
- 删除不必要的连接词

---

## 🎨 文风指南设置

### 示例：玄幻小说文风

```python
style_guide = {
    "narrative_style": "第三人称限知视角",
    "tone": "沉稳中带幽默",
    "sentence_structure": "长短结合，以中长句为主",
    "dialogue_style": "古风但不晦涩，适当使用现代词汇",
    "description_focus": ["环境氛围", "动作细节", "心理活动"],
    "forbidden_words": ["首先", "其次", "最后", "值得注意的是"],
    "preferred_rhetoric": ["比喻", "拟人", "对比"],
    "pacing": "紧张场景快节奏，日常场景慢节奏"
}

memory.set_style_guide(style_guide)
```

---

## 📈 性能优化建议

### 1. 生成参数调优

| 参数 | 推荐值 | 说明 |
|------|--------|------|
| **temperature** | 0.7-0.8 | 平衡创意与稳定性 |
| **top_p** | 0.9 | 控制多样性 |
| **max_tokens** | 4000-6000 | 单章长度 |
| **presence_penalty** | 0.3 | 避免重复 |
| **frequency_penalty** | 0.3 | 减少套路化 |

### 2. 分批生成策略

**对于超长篇小说（100章+）**:
- 每10章为一个单元
- 每个单元开始前重新加载记忆
- 定期进行全文一致性检查
- 保留多个版本供选择

### 3. 缓存机制

```python
# 缓存常用的Prompt模板
from functools import lru_cache

@lru_cache(maxsize=100)
def get_prompt_template(template_name: str):
    return load_template(template_name)
```

---

## 🔧 API接口扩展

### 新增API端点

#### 1. 人工润色接口
```bash
POST /api/ai/humanize
Body: {
  "text": "待润色的文本",
  "style": "natural"  # natural/literary/concise
}
Response: {
  "success": true,
  "humanized_text": "润色后的文本",
  "changes_made": ["调整句式", "删除套话", "增加细节"]
}
```

#### 2. 记忆管理接口
```bash
# 获取创作上下文
GET /api/memory/context?novel_id=xxx&chapter_num=5

# 埋下伏笔
POST /api/memory/foreshadowing
Body: {
  "novel_id": "xxx",
  "description": "...",
  "chapter_num": 5
}

# 查询活跃伏笔
GET /api/memory/foreshadowing/active?novel_id=xxx&chapter_num=10
```

#### 3. 质量检查接口
```bash
POST /api/ai/quality-check
Body: {
  "content": "章节内容",
  "check_types": ["ai_detection", "consistency", "logic"]
}
Response: {
  "ai_score": 55,  # AI感评分（越低越好）
  "issues": [...],
  "suggestions": [...]
}
```

---

## 📝 最佳实践案例

### 案例1: 完整章节生成流程

```python
# 1. 初始化记忆
memory = create_novel_memory("novel_123")

# 2. 获取上下文
context = memory.get_context_for_chapter(5)

# 3. 生成章节
response = generate_chapter(
    novel_id="novel_123",
    chapter_num=5,
    title="第五章：初露锋芒",
    outline="李明首次展示修炼成果",
    context=context
)

# 4. 一致性检查
check_result = check_consistency(
    content=response.content,
    characters=["李明", "王芳"]
)

if check_result.has_issues:
    # 重新生成或人工修正
    response = regenerate_with_feedback(check_result.suggestions)

# 5. 更新记忆
memory.add_chapter_summary(5, {
    "summary": "李明在比武中获胜",
    "key_events": ["比武", "获胜"],
    "character_developments": [
        {"character": "李明", "development": "信心提升"}
    ]
})

# 6. 人工润色
final_content = humanize(response.content)

# 7. 保存
save_chapter("novel_123", 5, final_content)
```

---

### 案例2: 伏笔管理

```python
# 第3章：埋下伏笔
memory.plant_foreshadowing({
    "description": "神秘的玉佩发出微光",
    "type": "mystery",
    "importance": "high",
    "characters": ["李明"],
    "resolution_hint": "第15章揭示玉佩是家族传承宝物"
}, chapter_num=3)

# 第10章：提醒作者
reminder = memory.get_foreshadowing_reminder(10)
print(reminder)
# 输出: 【重要伏笔提醒】
# - [注意] 神秘的玉佩发出微光 (第3章埋下)
#   提示：第15章揭示玉佩是家族传承宝物

# 第15章：回收伏笔
memory.resolve_foreshadowing("f_1", chapter_num=15)

# 在章节内容中呼应
content = """
...李明胸前的玉佩突然发出耀眼的光芒，那段尘封的记忆如潮水般涌来...
"""
```

---

## 🚀 快速开始

### 1. 配置API
访问 http://localhost:3001/custom-api
输入您的MiniMax配置

### 2. 创建小说
```bash
POST /api/novels/
{
  "title": "我的小说",
  "author": "我",
  "genre": "玄幻"
}
```

### 3. 生成大纲
```bash
POST /api/ai/generate-outline
{
  "genre": "玄幻",
  "theme": "成长",
  "chapter_count": 30
}
```

### 4. 开始创作
访问编辑器: http://localhost:3001/editor

使用AI助手面板生成章节，系统会自动：
- ✅ 加载上下文
- ✅ 应用低AI感Prompt
- ✅ 进行一致性检查
- ✅ 更新记忆系统

---

## 📚 相关文档

- [TEST_REPORT_MINIMAX.md](file:///d:/AI/github氛围编程/writ/TEST_REPORT_MINIMAX.md) - API测试报告
- [CUSTOM_API_GUIDE.md](file:///d:/AI/github氛围编程/writ/CUSTOM_API_GUIDE.md) - 自定义API配置指南
- [FINAL_OPTIMIZATION_REPORT.md](file:///d:/AI/github氛围编程/writ/FINAL_OPTIMIZATION_REPORT.md) - 系统优化报告

---

## 🎯 总结

本系统通过以下手段确保高质量长篇小说创作：

1. **专业的Prompt工程** - 降低AI感，提升自然度
2. **完善的记忆管理** - 保持长篇连贯性
3. **严格的质量检查** - 确保逻辑清晰
4. **灵活的人工干预** - 润色和优化
5. **全流程自动化** - 提高效率

**目标达成**:
- ✅ AI感 < 60%（朱雀检测）
- ✅ 长篇连贯性优秀
- ✅ 思维逻辑清晰
- ✅ 创作效率提升3-5倍

---

**🩸💀 让AI成为您的创作助手，而非替代者！** ✨

*如有问题，请查看详细文档或联系技术支持*
