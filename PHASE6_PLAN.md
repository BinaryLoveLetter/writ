# 第六阶段详细优化计划：动态大纲 + 交互式叙事 + 强化学习写作 + 端到端体验（2026年5月研究版）

> 研究基础：综合 2025-2026 年最新学术研究 + 竞品深度调研（第三轮）
> 聚焦：动态层次大纲(DOME) + 交互式分支叙事 + 强化学习写作优化 + 全链路端到端体验

---

## 一、竞品调研核心发现（第三轮新增）

### 1. DOME（NAACL 2025）— 动态层次大纲 + 记忆增强

**核心创新**：
- **Dynamic Hierarchical Outline (DHO)**：先生成粗略大纲（基于小说写作理论），再在写作过程中动态扩展详细大纲
- **Memory Enhancement Module (MEM)**：基于时序知识图谱(Temporal Knowledge Graph)存储已生成内容，语义过滤检索相关信息
- **Temporal Conflict Analyzer**：时序冲突分析器，自动评估上下文一致性
- **关键数据**：冲突率降低87.61%，情节连贯性提升6.87%，生成长度从3904字提升至7113字

**我们应借鉴的核心**：
- 🔴 **动态大纲**：我们目前的大纲是静态的（一次性生成），DOME的DHO机制可以在写作过程中动态调整大纲
- 🔴 **时序知识图谱**：我们的事件关系图只有4种边类型，DOME的TKG更丰富
- 🟡 **时序冲突分析器**：我们的_check_timeline_consistency只检查位置矛盾，DOME的TCA更全面

### 2. Story Weaver（Microsoft Agents League 2026）— 交互式分支叙事

**核心创新**：
- 每章末尾提供3个分支选择，读者选择影响后续剧情
- 支持多种体裁（奇幻/科幻/悬疑/恐怖/浪漫/冒险）
- 语音旁白（Web Speech API）
- 场景配图（Picsum CDN）
- 导出为txt/json

**我们应借鉴的核心**：
- 🔴 **分支叙事**：我们目前只支持线性叙事，分支叙事是2026年最热门趋势
- 🟡 **语音旁白**：浏览器原生TTS，零成本
- 🟡 **场景配图**：每章自动匹配氛围图片

### 3. StoryNight（2026）— AI互动故事平台

**核心创新**：
- 四步流水线：gather state → compose prompt → generate response → validate output
- 隐藏变量系统：信任/吸引力/恐惧/风险承受力等，读者选择影响这些变量
- 三层影响：即时场景反应 / 中期关系状态 / 路线级结局
- 验证门控：检查长度/基调/禁用矛盾/分支支持

**我们应借鉴的核心**：
- 🔴 **隐藏变量系统**：我们目前没有追踪角色间的信任/恐惧等隐藏变量
- 🟡 **三层影响模型**：读者选择应影响即时/中期/长期三个层面
- 🟡 **验证门控**：生成后的自动验证机制

### 4. Reverie Novel Mode（2026）— 导演式协作写作

**核心创新**：
- 三种模式：Chat Mode（聊天）/ Story Mode（结构化叙事）/ Novel Mode（导演式）
- 四种输入类型：动作描述 → 场景扩展 / 对话 → 交互扩展 / 叙述 → 氛围扩展 / 描写请求 → 画面扩展
- 角色带入：每个角色携带完整profile，AI"扮演"角色而非简单引用

**我们应借鉴的核心**：
- 🟡 **导演模式**：用户给方向，AI写细节，降低创作门槛
- 🟡 **四种输入类型**：不同输入触发不同扩展策略

### 5. DPWriter（ACL 2026，人大）— 基于强化学习的多样化规划

**核心创新**：
- **多样化规划分支(DPB)**：在规划阶段根据多样性变化策略性地引入分支
- **群体感知多样性奖励**：鼓励生成具有差异性的路径
- **半结构化长链式思维(Semi-structured CoT)**：将生成过程分解为显式规划的中间步骤

**我们应借鉴的核心**：
- 🟡 **多样化规划分支**：大纲生成时提供多个分支选项
- 🟡 **多样性奖励**：评估大纲/章节的多样性

### 6. Writer-R1 / Writing-RL / RLMR（2026）— 强化学习写作优化

**核心创新**：
- **Writer-R1**：记忆增强回放策略优化，将动态checklist映射为可学习奖励信号
- **Writing-RL**：自适应课程强化学习，边际感知数据选择 + 成对比较奖励 + 动态参考调度
- **RLMR**：混合奖励强化学习，动态调整写作质量奖励和约束遵循奖励的权重

**我们应借鉴的核心**：
- 🟡 **动态checklist**：写作过程中的动态质量检查清单
- 🟡 **成对比较奖励**：对比不同版本的质量评分
- 🟢 强化学习训练需要大量计算资源，短期不可行，但评估框架可借鉴

### 7. Midreal AI（MIT/NYU/剑桥）— 互动式AI小说

**核心创新**：
- 用户在关键节点选择剧情走向
- 自动生成配图
- 高度互动能力

### 8. OpenClaw — 14子代理写作系统

**核心创新**：
- 14个专业子代理（主编、编辑、校对等）
- 3种创作模式
- 实测效果显著

---

## 二、当前项目优势与差距（更新版）

### 优势（已领先竞品）

| 维度 | 我们 | 竞品最佳 |
|------|------|---------|
| 记忆架构 | HEMA+ Truth 10文件 + 缓存 | DOME TKG |
| 伏笔管理 | Seed Excerpt + AI双通道 + 语义回收 + 预算 | xuanji-write 伏笔追踪 |
| 质量评估 | ConStory 19子类 + 追读力 + Anti-Slop + 规则审查 | DOME TCA |
| Token管理 | 11类别精确分配 | 无竞品实现 |
| 局部修订 | SEARCH/REPLACE + 模糊匹配 | autonovel adversarial_edit |
| Agent协作 | Critic-Editor-Verifier + ReaderAgent | OpenClaw 14子代理 |
| 题材特化 | 10题材模板 | webnovel-writer 37模板 |
| 成本优化 | 写作/监控双模型路由 | xuanji-write 双API路由 |
| 出版能力 | ePub + PDF + 封面 + 有声书 | autonovel 全链路 |
| 读者模拟 | 4种画像 ReaderAgent | arXiv论文写读者交互 |

### 差距（需追赶竞品）

| 维度 | 我们 | 竞品最佳 | 差距 |
|------|------|---------|------|
| 动态大纲 | 静态大纲（一次性生成） | DOME DHO动态层次大纲 | 🔴 大 |
| 分支叙事 | 仅线性叙事 | Story Weaver 3分支选择 | 🔴 大 |
| 隐藏变量 | 无 | StoryNight 信任/恐惧等 | 🟡 中 |
| 时序知识图谱 | 事件关系图(4种边) | DOME TKG(更丰富) | 🟡 中 |
| 导演模式 | 无 | Reverie Novel Mode | 🟡 中 |
| 语音旁白 | 有声书脚本(需外部TTS) | Story Weaver 浏览器原生TTS | 🟢 小 |
| 场景配图 | 封面Prompt(需外部绘图) | Story Weaver Picsum CDN | 🟢 小 |

---

## 三、第六阶段优化计划（8步）

### 步骤1：动态层次大纲 — DOME DHO机制

**目标**：借鉴DOME，将静态大纲升级为动态层次大纲，写作过程中可动态调整

**修改文件**：`chapter_engine.py` + `memory_system.py` + `web/api/routes/generator.py`

**核心设计**：

```python
class DynamicOutlineManager:
    """
    动态层次大纲管理器 — 借鉴DOME的DHO机制
    
    三层大纲结构：
    - L1 粗略大纲（全书骨架）：卷/幕/转折点
    - L2 阶段大纲（当前卷详细）：章节概要 + 伏笔安排
    - L3 章节大纲（即将写作的章节）：详细节拍 + 对话要点
    
    动态调整规则：
    - 每写完一章，检查L2大纲是否需要调整
    - 每写完一卷，检查L1大纲是否需要调整
    - 重大剧情转折时，触发L1重规划
    """
    
    def __init__(self, novel_id: str):
        self.novel_id = novel_id
    
    async def generate_rough_outline(self, seed_concept: str, genre: str) -> Dict:
        """生成L1粗略大纲（全书骨架）"""
        # 基于小说写作理论（三幕结构/英雄之旅等）
        # 输出：卷结构 + 主要转折点 + 角色弧线 + 主题线
        
    async def expand_stage_outline(self, volume_number: int, rough_outline: Dict, 
                                    written_chapters: List[Dict]) -> Dict:
        """动态扩展L2阶段大纲"""
        # 基于已写章节 + L1大纲，生成/调整当前卷的详细章节规划
        # 包含：每章概要、伏笔安排、情感节奏、冲突设计
        
    async def generate_chapter_beats(self, chapter_number: int, stage_outline: Dict,
                                      prev_chapter: Dict) -> Dict:
        """生成L3章节大纲（详细节拍）"""
        # 包含：场景列表、对话要点、情感节拍、钩子设计
        
    async def check_outline_adaptation(self, chapter_number: int, 
                                        written_content: str) -> Dict:
        """检查大纲是否需要动态调整"""
        # 评估已写内容与大纲的偏差
        # 如果偏差超过阈值，建议调整L2/L1大纲
```

**API端点**：
```
POST /outline/generate-rough          — 生成粗略大纲
POST /outline/expand-stage/{volume}   — 扩展阶段大纲
POST /outline/chapter-beats/{ch}      — 生成章节节拍
POST /outline/check-adaptation/{ch}   — 检查大纲适配度
PUT  /outline/update/{level}          — 更新大纲（L1/L2/L3）
```

**风险**：中（需要较多LLM调用，但可用monitoring模型降低成本）

---

### 步骤2：交互式分支叙事 — 分支选择系统

**目标**：借鉴Story Weaver，在章节末尾生成分支选择，读者选择影响后续剧情

**新增文件**：`web/api/services/branching.py`

**核心设计**：

```python
class BranchingNarrativeSystem:
    """
    交互式分支叙事系统 — 借鉴Story Weaver
    
    每章末尾生成2-3个分支选项：
    - 每个选项影响：即时场景 / 中期关系 / 长期路线
    - 隐藏变量追踪：信任/恐惧/好感/势力等
    - 分支合并：避免分支爆炸，相似分支自动合并
    """
    
    async def generate_choices(self, chapter_content: str, context: Dict) -> List[Dict]:
        """为章节末尾生成分支选择"""
        # 返回2-3个选项，每个含：
        # - choice_text: 选项描述
        # - immediate_effect: 即时影响
        # - hidden_variable_changes: 隐藏变量变化
        # - branch_id: 分支标识
        
    async def apply_choice(self, novel_id: str, chapter_number: int, 
                           choice_id: str) -> Dict:
        """应用读者的选择，更新隐藏变量和后续大纲"""
        
    async def track_hidden_variables(self, novel_id: str) -> Dict:
        """追踪隐藏变量状态"""
        
    async def merge_similar_branches(self, novel_id: str) -> Dict:
        """合并相似分支，防止分支爆炸"""
```

**隐藏变量系统**：
```python
HIDDEN_VARIABLES = {
    "trust": {},        # 角色间信任度
    "fear": {},         # 角色恐惧度
    "affection": {},    # 角色好感度
    "faction": {},      # 势力倾向
    "knowledge": {},    # 已知信息
    "reputation": {},   # 角色声望
}
```

**前端**：在Editor.vue的章节末尾显示分支选择卡片

**风险**：中（分支管理复杂，但可限制最大分支数）

---

### 步骤3：时序知识图谱 — DOME TKG增强

**目标**：借鉴DOME的时序知识图谱，增强我们的事件关系图

**修改文件**：`memory_system.py` + `chapter_engine.py`

**核心设计**：

当前事件关系图只有4种边类型（BEFORE/AFTER/CAUSES/ENABLES），升级为：

```python
TEMPORAL_KG_EDGES = {
    # 时间关系
    "BEFORE": "A在B之前发生",
    "AFTER": "A在B之后发生", 
    "DURING": "A在B期间发生",
    "SIMULTANEOUS": "A与B同时发生",
    
    # 因果关系
    "CAUSES": "A导致B发生",
    "ENABLES": "A使B成为可能",
    "PREVENTS": "A阻止B发生",
    "TRIGGERS": "A触发B（条件因果）",
    
    # 叙事关系
    "FORESHADOWS": "A伏笔B",
    "RESOLVES": "A回收伏笔B",
    "CONTRASTS": "A与B形成对比",
    "PARALLELS": "A与B平行/呼应",
    
    # 角色关系
    "INVOLVES": "事件A涉及角色B",
    "AFFECTS": "事件A影响角色B的状态",
    "MOTIVATES": "A是B的动机",
}
```

**时序冲突分析器（TCA）**：
```python
class TemporalConflictAnalyzer:
    """时序冲突分析器 — 借鉴DOME"""
    
    def analyze(self, temporal_kg: Dict) -> List[Dict]:
        """检测时序冲突"""
        conflicts = []
        # 1. 时间环检测：A→BEFORE→B→BEFORE→A
        # 2. 因果矛盾：A→CAUSES→B 但 A→PREVENTS→B
        # 3. 角色状态矛盾：角色死亡后仍INVOLVES后续事件
        # 4. 知识边界违反：角色在KNOWS事件A之前使用了A的信息
        return conflicts
```

**风险**：低

---

### 步骤4：导演模式 — 用户给方向，AI写细节

**目标**：借鉴Reverie Novel Mode，新增"导演模式"交互方式

**修改文件**：`chapter_engine.py` + `Editor.vue`

**核心设计**：

四种输入类型，每种触发不同的扩展策略：
1. **动作描述** → 场景扩展（"他走进古堡" → 完整场景描写）
2. **对话** → 交互扩展（"我知道你做了什么" → 完整对话场景）
3. **叙述** → 氛围扩展（"清晨的城市苏醒了" → 氛围描写）
4. **描写请求** → 画面扩展（"古老的图书馆" → 画面描写）

```python
class DirectorModeEngine:
    """导演模式引擎 — 借鉴Reverie Novel Mode"""
    
    INPUT_TYPES = {
        "action": "动作描述 → 场景扩展",
        "dialogue": "对话 → 交互扩展",
        "narration": "叙述 → 氛围扩展",
        "description": "描写请求 → 画面扩展"
    }
    
    def classify_input(self, user_input: str) -> str:
        """分类用户输入类型"""
        
    async def expand(self, user_input: str, input_type: str, context: Dict) -> str:
        """根据输入类型扩展为完整叙事文本"""
```

**前端**：Editor.vue中新增"导演模式"切换按钮，输入框变为简洁方向输入

**风险**：低

---

### 步骤5：浏览器原生语音旁白

**目标**：借鉴Story Weaver，使用浏览器Web Speech API实现零成本语音旁白

**修改文件**：`Editor.vue`

**核心设计**：
- 使用浏览器原生 `speechSynthesis` API
- 支持语速/音调调节
- 按段落朗读，自动暂停
- 角色对话时切换不同语音

**风险**：极低（纯前端实现，无需后端改动）

---

### 步骤6：场景氛围配图

**目标**：借鉴Story Weaver，为每章自动匹配氛围配图

**修改文件**：`chapter_engine.py` + `Editor.vue`

**核心设计**：
- 生成章节后，用LLM提取场景关键词和氛围标签
- 使用免费图片API（Picsum/Unsplash）按关键词匹配
- 确定性种子：相同章节+题材 → 相同图片
- 前端在章节顶部显示氛围配图

**风险**：低

---

### 步骤7：写作过程动态Checklist

**目标**：借鉴Writer-R1的动态checklist机制，写作过程中实时追踪质量目标

**修改文件**：`chapter_engine.py` + `memory_system.py`

**核心设计**：

```python
class WritingChecklist:
    """写作过程动态Checklist — 借鉴Writer-R1"""
    
    def generate_chapter_checklist(self, chapter_number: int, outline: Dict, 
                                    genre: str, truth_files: Dict) -> List[Dict]:
        """为即将写作的章节生成质量检查清单"""
        return [
            {"item": "本章必须推进主线剧情", "type": "plot", "priority": "must"},
            {"item": "回收第3章伏笔'神秘信件'", "type": "foreshadow", "priority": "should"},
            {"item": "展示林轩的内心成长", "type": "character", "priority": "should"},
            {"item": "章末设置钩子", "type": "hook", "priority": "must"},
            {"item": "避免修仙词汇（都市题材）", "type": "taboo", "priority": "must"},
        ]
    
    def check_completed(self, content: str, checklist: List[Dict]) -> List[Dict]:
        """检查已写内容是否满足checklist"""
        # 返回每项的完成状态
```

**风险**：低

---

### 步骤8：端到端体验优化 — 一键创作流程

**目标**：整合所有功能，打造从灵感到成书的完整创作流程

**核心设计**：

```
灵感种子 → L1粗略大纲 → L2阶段大纲 → 章节生成（含动态checklist）
    ↓                                                    ↓
  题材选择 ← ← ← ← ← ← ← ← ← ← ← ← ← ← ← ← ←  分支选择
    ↓                                                    ↓
  角色创建                                         质量检查+Anti-Slop
    ↓                                                    ↓
  世界设定                                         读者模拟反馈
    ↓                                                    ↓
  开始写作 ← ← ← ← ← ← ← ← ← ← ← ← ← ← ← ←  大纲动态调整
    ↓
  出版导出（ePub/PDF/封面/有声书）
```

**前端**：新增"一键创作"向导页面，引导用户完成全流程

**风险**：中

---

## 四、实施优先级与风险评估

| 顺序 | 步骤 | 风险 | 价值 | 优先级 |
|------|------|------|------|--------|
| 1 | 动态层次大纲（DOME DHO） | 中 | 极高 | P0 — 大纲是写作的骨架，动态调整是核心差异化 |
| 2 | 交互式分支叙事 | 中 | 极高 | P0 — 2026年最热门趋势，竞品纷纷跟进 |
| 3 | 时序知识图谱增强 | 低 | 高 | P1 — 增强一致性检测能力 |
| 4 | 导演模式 | 低 | 高 | P1 — 降低创作门槛，扩大用户群 |
| 5 | 浏览器语音旁白 | 极低 | 中 | P2 — 零成本增值功能 |
| 6 | 场景氛围配图 | 低 | 中 | P2 — 提升阅读体验 |
| 7 | 写作动态Checklist | 低 | 高 | P1 — 写作过程质量保障 |
| 8 | 端到端体验优化 | 中 | 极高 | P0 — 整合所有功能的最终交付 |

**建议实施路径**：
- **第一批**：步骤1-2（动态大纲 + 分支叙事）— 核心差异化功能
- **第二批**：步骤3-4-7（时序KG + 导演模式 + Checklist）— 质量与体验提升
- **第三批**：步骤5-6-8（语音 + 配图 + 端到端）— 体验打磨

---

## 五、与前五阶段的衔接

| 阶段 | 核心成果 | 第六阶段依赖 |
|------|---------|-------------|
| 第一阶段 | HEMA+ Truth 10文件 | 步骤1（L1/L2/L3大纲存入truth_files） |
| 第一阶段 | Compact Memory | 步骤3（TKG基于compact_memory构建） |
| 第二阶段 | Seed Excerpt + 伏笔管理 | 步骤1（大纲中安排伏笔种植/回收） |
| 第二阶段 | encounter_matrix | 步骤2（隐藏变量基于角色关系初始化） |
| 第三阶段 | Token预算管理 | 步骤1-2（动态大纲和分支选择需考虑Token预算） |
| 第三阶段 | Lorebook关键词触发 | 步骤4（导演模式可触发Lorebook注入） |
| 第四阶段 | 事件关系图 | 步骤3（升级为时序知识图谱） |
| 第四阶段 | 题材特化模板 | 步骤1（不同题材的大纲结构不同） |
| 第四阶段 | 修订记忆 | 步骤2（分支选择记录到修订记忆） |
| 第五阶段 | LLMRouter双模型路由 | 步骤1-2（大纲生成用writing，检查用monitoring） |
| 第五阶段 | Anti-Slop + 规则审查 | 步骤7（动态checklist集成Anti-Slop检查项） |
| 第五阶段 | 读者模拟ReaderAgent | 步骤2（分支选择可参考读者模拟反馈） |
| 第五阶段 | 出版导出 | 步骤8（端到端流程的最终环节） |

---

## 六、预期成果

完成第六阶段后，天章云锦将实现：

1. **从静态大纲到动态层次大纲**：L1/L2/L3三层大纲，写作过程中动态调整
2. **从线性叙事到交互式分支叙事**：每章2-3个选择，隐藏变量追踪，分支合并
3. **从4种边到16种边的时序知识图谱**：更丰富的事件关系 + 时序冲突分析器
4. **从纯AI生成到导演模式**：用户给方向，AI写细节，四种输入类型
5. **从纯文字到多媒体**：浏览器语音旁白 + 场景氛围配图
6. **从静态检查到动态Checklist**：写作过程中实时追踪质量目标
7. **从分散功能到端到端流程**：灵感→大纲→写作→质量→出版的一键创作

**对比竞品定位（第六阶段后）**：

| 维度 | DOME | Story Weaver | xuanji-write | **天章云锦（第六阶段后）** |
|------|------|-------------|-------------|------------------------|
| 大纲 | DHO动态层次 | 固定3章 | Story System | **L1/L2/L3动态层次大纲** |
| 叙事模式 | 线性 | 分支选择 | 线性 | **线性+分支+导演三模式** |
| 一致性 | TKG+TCA | 验证门控 | 11层堵漏 | **TKG+TCA+ConStory+Anti-Slop+规则审查** |
| 记忆 | MEM时序KG | 状态追踪 | 11层混合 | **HEMA+ Truth 10文件+TKG+缓存** |
| 读者互动 | 无 | 分支选择 | 无 | **分支选择+ReaderAgent 4画像** |
| 成本优化 | 无 | 无 | 双API路由 | **双模型路由+Token预算** |
| 出版 | 无 | txt/json | 无 | **ePub+PDF+封面+有声书** |
| 中文网文 | 不支持 | 不支持 | 原生支持 | **原生支持+10题材+动态大纲** |
