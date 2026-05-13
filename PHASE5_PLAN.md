# 第五阶段详细优化计划：成本优化 + 全链路出版 + 读者模拟 + Anti-Slop免疫（2026年5月研究版）

> 研究基础：综合 2025-2026 年最新学术研究 + 竞品深度调研（第二轮）
> 聚焦：写作/监控双模型路由 + 章末规则审查 + 全链路出版 + 读者模拟Agent + Anti-Slop免疫系统 + RAG反向检索 + 角色对白样本

---

## 一、竞品调研核心发现（第二轮新增）

### 1. xuanji-write（玄机写作，2026年5月，fork自webnovel-writer）

**核心创新：11层一致性堵漏 + 写作/监控双API路由**

- **写作/监控双模型路由**：写作用 deepseek-chat（$0.27/M），监控（伏笔抽取/L2/L3检查）用 qwen-turbo（$0.04/M），**节省6倍监控成本**
- **11层一致性堵漏**：Story System主合约 → 角色锚点 → 大纲驱动 → 长程上下文混合 → 卷头transition → 角色对白样本 → 章末audit正则 → audit失败retry → 伏笔自动追踪 → L2/L3自动检查 → RAG反向检索
- **章末7类正则审查**：修仙词串稿 / 主角名变体 / 元信息漏字 / 死活状态 / 字数异常 / 自造姓氏 / 姐姐错名
- **角色对白样本**：从已写章节提取角色对白模式，挑4条注入（每30章自动刷新）
- **RAG反向检索**：大纲与历史章节相似度≥0.7时，反向注入"避免桥段复读"
- **实测数据**：单章28秒，$0.003-$0.01/章，225个单元测试

**我们应借鉴的核心**：
- 写作/监控双模型路由（我们目前所有任务都用同一个贵模型，成本极高）
- 章末规则审查+失败自动retry（我们只有AI质量检查，没有正则快速审查）
- 角色对白样本自动提取+注入（我们只有encounter_matrix，没有对白风格保持）
- RAG反向检索防桥段复读（我们完全没有防重复机制）

### 2. autonovel（NousResearch，2026年4月）

**核心创新：全自动出版流水线 + 五层共演化 + 双免疫系统**

- **27个Python脚本**覆盖：Foundation → Drafting → Evaluation → Revision → Art → Audiobook → Orchestration
- **五层共演化**：voice.md → world.md → characters.md → outline.md → chapters，变更双向传播
- **双免疫系统**：
  - Mechanical（正则）：banned words、fiction clichés、show-don't-tell违规、句子均匀度
  - LLM Judge：prose quality、voice adherence、character distinctiveness、beat coverage
- **Opus双角色评审**：文学批评家 + 虚构教授双角色评审全书
- **Adversarial Editing**："Cut 500 words"分析 → 分类删减 → 应用
- **全链路出版**：LaTeX排版 + AI封面 + 有声书（ElevenLabs）+ ePub + 落地页
- **已产出首部小说**：The Second Son of the House of Bells，19章79456字

**我们应借鉴的核心**：
- Anti-Slop双免疫系统（我们只有AI感关键词检测，没有cliché/均匀度/Show-don't-tell检查）
- 全链路出版能力（我们只到"写完章节"，没有ePub/PDF/封面/有声书）
- Adversarial Editing（我们只有Patch修订，没有"精简冗余"能力）
- 五层共演化的变更传播（我们的Truth Files是单向更新，没有传播机制）

### 3. BookWorld（ACL 2025，复旦大学）

**核心创新：从小说构建交互式Agent社会**

- **角色Agent（RPAgent）**：每个角色有独立记忆、目标、性格，在虚拟世界中自主行动
- **世界Agent**：编排模拟，管理地理约束、时间推进、事件触发
- **涌现叙事**：角色互动产生意料之外的事件，而非作者预设
- **支持人类干预**：作者可以随时介入调整角色行为
- **应用场景**：故事生成、互动游戏、社会模拟

**我们应借鉴的核心**：
- 角色沙盒模拟（让作者"让角色活起来"，探索角色在不同情境下的反应）
- 但工程化难度极高，建议先做"轻量版"——ReaderAgent（读者模拟Agent）

### 4. StoryBox（arXiv 2025.10）

**核心创新：混合自底向上长篇叙事生成**

- **Agent沙盒环境**：角色在动态沙盒中互动，行为产生涌现事件
- **混合方法**：自底向上（涌现）+ 自顶向下（作者意图），两者融合
- **>10000字保持一致性**
- **关键发现**：涌现叙事比纯自顶向下更自然、更吸引人

**我们应借鉴的核心**：
- 与BookWorld类似，涌现叙事是前沿方向，但工程化成本高
- 短期可借鉴"写读者交互"机制

### 5. CreAgentive（arXiv 2025.09）

**核心创新：Story Prototype知识图谱 + 三阶段Agent工作流**

- **Story Prototype**：类型无关的知识图谱叙事表示，将角色/事件/环境编码为语义三元组
- **解耦故事逻辑与风格**：Story Prototype管逻辑，Writing Stage管风格
- **三阶段**：Initialization（叙事骨架）→ Generation（多Agent对话实例化）→ Writing（风格化输出）

**我们应借鉴的核心**：
- 语义三元组的事件关系（我们的事件关系图只支持4种边类型，可以扩展为更丰富的语义表示）
- 故事逻辑与风格的解耦思路

### 6. 长篇故事生成（arXiv 2025.08）

**核心创新：知识图谱 + 文学叙事学 + 写读者交互Agent**

- **故事主题障碍框架**：基于文学叙事学理论，引入不确定因素和评价标准
- **知识图谱增强**：计算前文相似度，集成新节点内容
- **写读者交互Agent**：模拟writer-reader对话，根据反馈修订文本
- **关键发现**：写读者交互显著提升故事一致性和吸引力

**我们应借鉴的核心**：
- **读者模拟Agent**（这是竞品尚未产品化的差异化机会）
- 故事主题障碍框架（可以增强我们的大纲生成质量）

### 7. 蛙蛙写作（2026年商业产品）

**核心创新：自研Weaver大模型 + 端云结合记忆架构**

- **端云结合上下文记忆**：突破传统RAG局限
- **端侧persona系统**：记忆、遗忘、更新的精准管控
- **AI工作流**：一键运行 + 分步确认两种模式
- **全链路**：灵感 → 大纲 → 正文 → 剧本 → 漫剧视频

**我们应借鉴的核心**：
- AI工作流的"一键/分步"双模式（我们目前只有分步模式）
- 全链路创作闭环的理念

---

## 二、当前项目优势与差距（更新版）

### 优势（已领先竞品）

| 维度 | 我们 | 竞品最佳 |
|------|------|---------|
| 记忆架构 | HEMA+ Truth 10文件 | xuanji-write Story System+11层 |
| 伏笔管理 | Seed Excerpt + AI双通道 + 语义回收 | xuanji-write 伏笔追踪+超20章回写 |
| 质量评估 | ConStory 12/19子类 + 追读力 + 时间线 + 事件关系图 | autonovel 双免疫系统 |
| Token预算 | 11类别精确分配 | 无竞品实现 |
| 局部修订 | SEARCH/REPLACE + 模糊匹配 | autonovel adversarial_edit |
| Agent协作 | Critic-Editor-Verifier | autonovel 27脚本流水线 |
| 题材特化 | 10题材模板 | webnovel-writer 37模板 |
| 修订记忆 | revision_memory | autonovel propagation debt |

### 差距（需追赶竞品）

| 维度 | 我们 | 竞品最佳 | 差距 |
|------|------|---------|------|
| 成本优化 | 无 | xuanji-write 写作/监控双API路由 | 🔴 大 |
| 章末规则审查 | 无 | xuanji-write 7类正则+失败retry | 🔴 大 |
| Anti-Slop免疫 | 仅AI感关键词 | autonovel 双免疫系统 | 🔴 大 |
| 全链路出版 | 仅txt/json导出 | autonovel LaTeX+封面+有声书+ePub | 🔴 大 |
| 读者模拟 | 无 | arXiv论文写读者交互 | 🟡 中（竞品也未产品化） |
| 角色对白样本 | 无 | xuanji-write 自动提取+注入 | 🟡 中 |
| RAG反向检索 | 无 | xuanji-write 防桥段复读 | 🟡 中 |
| Adversarial Editing | 无 | autonovel "Cut 500 words" | 🟢 小 |

---

## 三、第五阶段优化计划（8步）

### 步骤1：写作/监控双模型路由 — 成本优化6倍

**目标**：借鉴xuanji-write，将高频低精度任务路由到便宜模型，写作任务保留贵模型

**修改文件**：`llm_client.py` + `config.py` + `chapter_engine.py`

**新增配置项**（`.env.local`）：
```
MONITORING_LLM_PROVIDER=qwen
MONITORING_LLM_MODEL=qwen-turbo-latest
MONITORING_LLM_API_KEY=<your-monitoring-api-key>
MONITORING_LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

**新增类**：`LLMRouter`

```python
class LLMRouter:
    TASK_WRITING = "writing"
    TASK_MONITORING = "monitoring"

    TASK_MODEL_MAP = {
        "writing": None,
        "monitoring": None,
        "foreshadow_tracking": "monitoring",
        "quality_check": "monitoring",
        "hook_detection": "monitoring",
        "hook_resolution": "monitoring",
        "emotional_analysis": "monitoring",
        "timeline_extraction": "monitoring",
        "event_relation_extraction": "monitoring",
        "self_check": "monitoring",
        "critic_evaluation": "monitoring",
        "verifier_check": "monitoring",
        "reader_simulation": "monitoring",
    }

    def __init__(self, writing_client: LLMClient, monitoring_client: LLMClient = None):
        self.writing_client = writing_client
        self.monitoring_client = monitoring_client or writing_client

    def get_client(self, task_type: str) -> LLMClient:
        model_type = self.TASK_MODEL_MAP.get(task_type, "writing")
        return self.monitoring_client if model_type == "monitoring" else self.writing_client

    async def generate(self, task_type: str, prompt: str, **kwargs) -> str:
        client = self.get_client(task_type)
        return await client.generate(prompt, **kwargs)
```

**集成方式**：
1. `ChapterGenerationEngine.__init__` 创建 `LLMRouter` 实例
2. 所有 `self.llm_client.generate` 调用改为 `self.llm_router.generate(task_type, prompt, ...)`
3. 任务类型映射：
   - **writing**：章节正文生成、Patch生成、Editor Agent
   - **monitoring**：伏笔检测/回收、质量检查、情感分析、时间线提取、事件关系提取、Critic/Verifier Agent、读者模拟

**成本估算**（以deepseek-chat为例）：
- 当前：所有任务都用 deepseek-chat（$0.27/M input）
- 优化后：监控任务用 qwen-turbo（$0.04/M input），写作任务保留 deepseek-chat
- 监控任务约占总Token的60-70%，预计节省 **60%以上总成本**

**风险**：低（配置项可选，不配置monitoring则fallback到writing模型）

---

### 步骤2：章末规则审查 + 失败自动Retry

**目标**：借鉴xuanji-write，在AI质量检查之前增加快速正则审查，失败自动重写一次

**修改文件**：`chapter_engine.py`

**新增方法**：`_rule_based_audit()`

```python
@staticmethod
def _rule_based_audit(content: str, context: Dict) -> List[Dict]:
    issues = []

    character_matrix = context.get('truth_files', {}).get('character_matrix', {})
    characters = character_matrix.get('characters', [])
    dead_chars = [c['name'] for c in characters if c.get('status') == '死亡' or c.get('status') == 'dead']

    for name in dead_chars:
        if name and len(name) >= 2 and name in content:
            active_patterns = [f'{name}说', f'{name}道', f'{name}笑', f'{name}点头', f'{name}站起']
            for p in active_patterns:
                if p in content:
                    issues.append({
                        "type": "dead_character_active",
                        "severity": "critical",
                        "description": f"已死亡角色'{name}'出现主动行为：{p}",
                        "evidence": p
                    })

    genre_profile = context.get('genre_profile', {})
    taboo_words = genre_profile.get('taboo', [])
    for word in taboo_words:
        if word in content:
            issues.append({
                "type": "genre_taboo",
                "severity": "warning",
                "description": f"题材禁忌词出现：{word}",
                "evidence": word
            })

    protagonist = context.get('protagonist_name', '')
    if protagonist and len(protagonist) >= 2:
        surname = protagonist[0]
        similar_names = []
        for c in characters:
            cn = c.get('name', '')
            if cn != protagonist and cn.startswith(surname) and len(cn) == len(protagonist):
                similar_names.append(cn)
        for sn in similar_names:
            if sn in content:
                issues.append({
                    "type": "protagonist_name_variant",
                    "severity": "critical",
                    "description": f"疑似主角名变体：{sn}（主角名为{protagonist}）",
                    "evidence": sn
                })

    sentences = [s.strip() for s in content.replace('。', '。\n').replace('！', '！\n').replace('？', '？\n').split('\n') if s.strip()]
    if sentences:
        lengths = [len(s) for s in sentences if len(s) > 5]
        if lengths:
            avg_len = sum(lengths) / len(lengths)
            uniform_count = sum(1 for l in lengths if abs(l - avg_len) < 3)
            if uniform_count / len(lengths) > 0.7 and len(lengths) > 10:
                issues.append({
                    "type": "sentence_uniformity",
                    "severity": "warning",
                    "description": f"句子长度过于均匀（平均{avg_len:.0f}字，{uniform_count}/{len(lengths)}句偏差<3字）",
                    "evidence": f"均匀度{uniform_count/len(lengths):.0%}"
                })

    if len(content) < 1500:
        issues.append({
            "type": "word_count_abnormal",
            "severity": "warning",
            "description": f"章节字数过少：{len(content)}字",
            "evidence": f"{len(content)}字"
        })

    return issues
```

**集成方式**：
在 `generate_single_chapter` 中，AI生成后、`_check_quality` 之前，插入规则审查：

```python
rule_issues = self._rule_based_audit(content, context)
if any(i['severity'] == 'critical' for i in rule_issues):
    if retry_count < 1:
        feedback = "章末规则审查发现严重问题：\n"
        for i in rule_issues:
            if i['severity'] == 'critical':
                feedback += f"- {i['description']}\n"
        feedback += "\n请修正以上问题后重新生成。"
        return await self.generate_single_chapter(
            chapter_number, novel_id,
            retry_count=retry_count + 1,
            quality_feedback=feedback
        )
```

**风险**：低（正则审查极快，<0.1秒/章）

---

### 步骤3：Anti-Slop双免疫系统

**目标**：借鉴autonovel，增加词级和结构级AI痕迹检测

**修改文件**：`chapter_engine.py` + 新增 `web/api/services/anti_slop.py`

**新增文件**：`anti_slop.py`

```python
SLOP_WORDS_ZH = {
    "filler": ["不禁", "竟然", "居然", "赫然", "陡然", "蓦然", "骤然", "猛然", "霍然"],
    "emotion_tell": ["感到一阵", "心中一紧", "心中一动", "不由得", "忍不住", "情不自禁"],
    "action_cliche": ["嘴角微微上扬", " "眼中闪过一丝", "深吸一口气", "缓缓开口", "轻声说道"],
    "transition_lazy": ["与此同时", "话分两头", "且说", "再说", "却说"],
    "description_vague": ["某种", "一种难以言喻的", "说不出的", "莫名的", "无以名状的"],
}

SLOP_PATTERNS = {
    "show_dont_tell": [
        (r"他感到(.{2,6})", "直接描写感受而非通过行为展示"),
        (r"她觉得(.{2,6})", "直接描写感受而非通过行为展示"),
        (r"他很(.{1,4})", "用形容词代替具体行为展示"),
    ],
    "sentence_uniformity": "已在_rule_based_audit中实现",
    "dialogue_tag_repetition": [
        (r"(.{2,6})说道[，。]", "连续使用'说道'作为对话标签"),
    ],
}

class AntiSlopChecker:
    def __init__(self, custom_banned_words: List[str] = None):
        self.banned_words = custom_banned_words or []
        self.slop_words = SLOP_WORDS_ZH
        self.slop_patterns = SLOP_PATTERNS

    def check(self, content: str) -> List[Dict]:
        issues = []

        for category, words in self.slop_words.items():
            count = sum(content.count(w) for w in words)
            density = count / max(len(content) / 100, 1)
            threshold = 3.0 if category == "filler" else 2.0
            if density > threshold:
                found = [w for w in words if w in content]
                issues.append({
                    "type": f"slop_{category}",
                    "severity": "warning",
                    "description": f"AI痕迹词密度过高（{category}）：{density:.1f}次/百字",
                    "evidence": f"发现：{'、'.join(found[:5])}",
                    "suggestion": f"减少'{'、'.join(found[:3])}'的使用，用更具体的描写替代"
                })

        for pattern_name, patterns in self.slop_patterns.items():
            if isinstance(patterns, list):
                for regex, advice in patterns:
                    import re
                    matches = re.findall(regex, content)
                    if len(matches) > 3:
                        issues.append({
                            "type": f"slop_{pattern_name}",
                            "severity": "info",
                            "description": f"Show-don't-Tell违规：'{regex}'出现{len(matches)}次",
                            "evidence": f"示例：{matches[0]}",
                            "suggestion": advice
                        })

        for word in self.banned_words:
            if word in content:
                issues.append({
                    "type": "banned_word",
                    "severity": "warning",
                    "description": f"禁用词出现：{word}",
                    "evidence": word
                })

        return issues
```

**集成方式**：
在 `_check_quality` 中调用 `AntiSlopChecker.check()`，将结果合并到 `detailed_issues` 中，并影响 `ai_score` 计算。

**风险**：低

---

### 步骤4：全链路出版 — ePub + PDF + AI封面 + 有声书脚本

**目标**：借鉴autonovel，从"写作工具"升级为"出版平台"

**修改文件**：`web/api/routes/chapters.py` + 新增 `web/api/services/publishing.py`

**新增文件**：`publishing.py`

```python
class PublishingService:
    async def export_epub(self, novel_id: str, include_cover: bool = True) -> str:
        pass

    async def export_pdf(self, novel_id: str, template: str = "trade_paperback") -> str:
        pass

    async def generate_cover(self, novel_id: str, style: str = "auto") -> str:
        pass

    async def generate_audiobook_script(self, novel_id: str) -> str:
        pass

    async def generate_landing_page(self, novel_id: str) -> str:
        pass
```

**4a. ePub导出**：
- 使用 `ebooklib`（已在requirements.txt中）
- 从数据库读取小说元数据+所有章节
- 生成标准ePub 3.0格式
- 支持自定义封面、目录、CSS样式

**4b. PDF导出**：
- 使用 HTML → PDF 方案（`weasyprint` 或浏览器打印）
- 提供多种模板：贸易平装本（trade paperback）、A4、电子阅读器优化
- 支持页眉页脚、章节标题页

**4c. AI封面生成**：
- 调用LLM生成封面描述Prompt（基于小说题材、主题、关键场景）
- 支持多种AI绘图API：DALL-E / Stable Diffusion / 通义万相
- 封面尺寸适配：KDP（6×9英寸）、标准电子书（1600×2400）

**4d. 有声书脚本生成**：
- 解析章节文本，按说话人分段
- 标注情感标签（平静/激动/紧张/悲伤）
- 输出JSON格式脚本，兼容ElevenLabs等TTS服务

**4e. API端点**：
```
POST /publishing/export-epub/{novel_id}
POST /publishing/export-pdf/{novel_id}
POST /publishing/generate-cover/{novel_id}
POST /publishing/generate-audiobook-script/{novel_id}
GET /publishing/status/{task_id}
```

**风险**：中（ePub/PDF技术成熟，AI封面依赖外部API）

---

### 步骤5：读者模拟Agent — ReaderAgent

**目标**：借鉴"长篇故事生成"论文的写读者交互机制，新增ReaderAgent模拟不同读者画像的反馈

**新增文件**：`web/api/services/agents/reader_agent.py`

**读者画像**：

```python
READER_PROFILES = {
    "binge_reader": {
        "name": "追更党",
        "description": "追求快节奏、强爽感，对注水零容忍",
        "focus": ["钩子密度", "爽点频率", "节奏紧凑度"],
        "tolerance": {"slow_pacing": "低", "info_dump": "极低", "filler": "极低"},
        "catchphrase": "这章太水了，跳过"
    },
    "lore_hound": {
        "name": "考据党",
        "description": "关注设定一致性、伏笔回收、世界观细节",
        "focus": ["设定一致性", "伏笔回收", "时间线逻辑"],
        "tolerance": {"contradiction": "极低", "plot_hole": "极低", "retcon": "低"},
        "catchphrase": "这里和第3章矛盾了"
    },
    "character_fan": {
        "name": "角色粉",
        "description": "关注角色塑造深度、情感弧线、CP互动",
        "focus": ["角色一致性", "情感弧线", "对话质量"],
        "tolerance": {"ooc": "极低", "flat_character": "低", "rushed_arc": "低"},
        "catchphrase": "我家XX不可能说出这种话"
    },
    "casual_reader": {
        "name": "休闲读者",
        "description": "追求沉浸感和代入感，对文笔要求高",
        "focus": ["文笔质量", "沉浸感", "情感共鸣"],
        "tolerance": {"ai_tone": "低", "cliche": "中", "slow_pacing": "中"},
        "catchphrase": "写得挺好看的，但总觉得哪里不对"
    }
}
```

**ReaderAgent核心方法**：

```python
class ReaderAgent:
    def __init__(self, llm_router: LLMRouter, profile: str = "binge_reader"):
        self.llm_router = llm_router
        self.profile = READER_PROFILES.get(profile, READER_PROFILES["casual_reader"])

    async def simulate_reading(self, content: str, context: Dict) -> Dict:
        prompt = f"""你是一个{self.profile['name']}类型的读者。
{self.profile['description']}

你最关注：{', '.join(self.profile['focus'])}

请阅读以下章节，以该读者视角给出评价：

1. 阅读体验评分（1-10）
2. 最喜欢的部分（引用原文）
3. 最不喜欢的部分（引用原文）
4. 是否会继续阅读下一章（是/否/犹豫）
5. 具体建议

章节内容：
{content[:3000]}

读者评价："""

        result = await self.llm_router.generate("reader_simulation", prompt, max_tokens=500, temperature=0.7)
        return self._parse_response(result)

    async def multi_profile_review(self, content: str, context: Dict) -> Dict:
        reviews = {}
        for profile_key in READER_PROFILES:
            agent = ReaderAgent(self.llm_router, profile_key)
            reviews[profile_key] = await agent.simulate_reading(content, context)

        overall = {
            "average_score": sum(r.get("score", 0) for r in reviews.values()) / len(reviews),
            "continue_rate": sum(1 for r in reviews.values() if r.get("will_continue") == "是") / len(reviews),
            "top_concerns": self._extract_concerns(reviews),
            "profiles": reviews
        }
        return overall
```

**集成方式**：
1. 在 `Editor.vue` 的AI面板中新增"读者模拟"标签页
2. 后端新增API：`POST /novels/{id}/reader-simulation/{chapter_number}`
3. 可选：在质量检查后自动触发ReaderAgent，将结果纳入质量评分

**风险**：中（需要额外Token消耗，但使用monitoring模型可降低成本）

---

### 步骤6：角色对白样本自动提取 + 注入

**目标**：借鉴xuanji-write，从已写章节提取角色对白模式，注入Prompt保持语言风格一致

**修改文件**：`memory_system.py`

**新增Truth File字段**：在 `character_matrix.characters[]` 中增加 `speech_samples`

```python
{
    "name": "林轩",
    "speech_samples": [
        "「修为不够，便用命来凑。」",
        "「这条路，我选的，不后悔。」",
        "「你不必解释，我信你。」"
    ],
    "speech_sample_updated_chapter": 15
}
```

**新增方法**：`update_speech_samples()`

```python
async def update_speech_samples(self, chapter_number: int, chapter_content: str):
    cm = self.get_truth_file('character_matrix')
    characters = cm.get('characters', [])

    for char in characters:
        name = char.get('name', '')
        if not name:
            continue

        last_updated = char.get('speech_sample_updated_chapter', 0)
        if chapter_number - last_updated < 30 and last_updated > 0:
            continue

        dialogues = self._extract_dialogues(name, chapter_content)
        if not dialogues:
            continue

        existing = char.get('speech_samples', [])

        prompt = f"""以下是角色"{name}"的现有对白样本和本章新对白。
请选出最能体现该角色语言风格的4条对白（保留原文措辞）。

现有样本：
{chr(10).join(f'- {s}' for s in existing)}

本章新对白：
{chr(10).join(f'- {d}' for d in dialogues[:10])}

选出的4条对白（JSON数组）："""

        result = await self.llm_router.generate("monitoring", prompt, max_tokens=300, temperature=0.2)
        try:
            new_samples = json.loads(result)
            if isinstance(new_samples, list) and len(new_samples) > 0:
                char['speech_samples'] = new_samples[:4]
                char['speech_sample_updated_chapter'] = chapter_number
        except (json.JSONDecodeError, ValueError):
            pass

    self._save_truth_file('character_matrix', cm, chapter_number, f"第{chapter_number}章更新角色对白样本")
```

**注入方式**：
在 `format_truth_files_for_prompt` 的角色信息区块中，增加对白样本：

```python
if c.get('speech_samples'):
    samples = ' / '.join(c['speech_samples'][:2])
    parts.append(f"对白风格:{samples}")
```

**风险**：低

---

### 步骤7：RAG反向检索防桥段复读

**目标**：借鉴xuanji-write，当新章节大纲与历史章节相似度过高时，注入"避免桥段复读"提示

**修改文件**：`chapter_engine.py` + `memory_system.py`

**新增方法**：`_check_plot_repetition()`

```python
async def _check_plot_repetition(self, outline: str, chapter_number: int, context: Dict) -> List[str]:
    truth_files = context.get('truth_files', {})
    compact_memory = truth_files.get('compact_memory', {})
    chapters_summary = compact_memory.get('chapter_summaries', [])

    if not chapters_summary:
        return []

    summaries_text = "\n".join([
        f"第{s.get('chapter', i+1)}章：{s.get('summary', '')[:100]}"
        for i, s in enumerate(chapters_summary[-30:])
    ])

    prompt = f"""以下是新章节的大纲和最近30章的摘要。
请判断新章节大纲是否与已有章节存在桥段重复（相似度≥0.7）。
只返回重复的桥段描述，如果没有则返回空数组。

新章节大纲（第{chapter_number}章）：
{outline[:500]}

最近章节摘要：
{summaries_text}

重复桥段列表（JSON数组，每项含chapter和description）："""

    result = await self.llm_router.generate("monitoring", prompt, max_tokens=300, temperature=0.1)
    try:
        repetitions = json.loads(result)
        if isinstance(repetitions, list):
            return [f"与第{r.get('chapter', '?')}章重复：{r.get('description', '')}" for r in repetitions]
    except (json.JSONDecodeError, ValueError):
        pass
    return []
```

**集成方式**：
在 `generate_single_chapter` 的上下文构建阶段，调用 `_check_plot_repetition`，将结果注入Prompt：

```python
repetitions = await self._check_plot_repetition(outline, chapter_number, context)
if repetitions:
    context['plot_repetition_warning'] = "⚠️ 以下桥段与已有章节相似，请避免复读：\n" + "\n".join(f"- {r}" for r in repetitions)
```

**风险**：低

---

### 步骤8：集成测试 + 成本基准测试

**目标**：验证所有新功能，建立成本和效率基准

**测试方案**：

1. **双模型路由测试**：
   - 生成5章，对比单模型 vs 双模型的Token消耗和成本
   - 验证monitoring模型的输出质量是否满足要求

2. **规则审查测试**：
   - 构造包含"死亡角色复活"、"主角名变体"、"禁忌词"的测试章节
   - 验证规则审查是否正确检出
   - 验证retry机制是否工作

3. **Anti-Slop测试**：
   - 构造包含大量AI痕迹词的测试章节
   - 验证检测密度和分类准确性

4. **出版导出测试**：
   - 生成ePub并在Apple Books / Calibre中验证
   - 生成PDF并验证排版
   - 生成有声书脚本并验证说话人标注

5. **读者模拟测试**：
   - 生成3章，分别用4种读者画像模拟
   - 对比不同画像的评价差异
   - 验证评价是否与人工直觉一致

6. **对白样本测试**：
   - 生成5章后检查speech_samples是否自动更新
   - 验证注入Prompt后角色语言风格是否更一致

7. **RAG反向检索测试**：
   - 构造与已有章节相似的大纲
   - 验证是否检测到桥段重复

**风险**：无

---

## 四、实施优先级与风险评估

| 顺序 | 步骤 | 风险 | 价值 | 优先级 |
|------|------|------|------|--------|
| 1 | 写作/监控双模型路由 | 低 | 极高 | P0 — 成本优化是用户最直接感知的改进 |
| 2 | 章末规则审查+失败retry | 低 | 高 | P0 — 快速拦截低级错误，减少AI检查负担 |
| 3 | Anti-Slop双免疫系统 | 低 | 高 | P0 — AI痕迹是用户最大痛点之一 |
| 4 | 全链路出版 | 中 | 极高 | P1 — 从写作工具升级为出版平台 |
| 5 | 读者模拟Agent | 中 | 高 | P1 — 差异化竞争，竞品未产品化 |
| 6 | 角色对白样本 | 低 | 中 | P2 — 增强角色一致性 |
| 7 | RAG反向检索 | 低 | 中 | P2 — 防桥段复读 |
| 8 | 集成测试 | 无 | 高 | P0 — 验证所有功能 |

**建议实施路径**：
- **第一批**：步骤1-3（双模型路由 + 规则审查 + Anti-Slop）— 成本优化+质量提升，用户感知最强
- **第二批**：步骤4-5（全链路出版 + 读者模拟）— 平台升级+差异化竞争
- **第三批**：步骤6-7（对白样本 + RAG反向检索）— 锦上添花
- **持续**：步骤8（集成测试贯穿始终）

---

## 五、与前四阶段的衔接

| 阶段 | 核心成果 | 第五阶段依赖 |
|------|---------|-------------|
| 第一阶段 | HEMA+ Truth 记忆架构 | 步骤6（对白样本存入character_matrix） |
| 第一阶段 | Compact Memory | 步骤7（RAG反向检索基于chapter_summaries） |
| 第二阶段 | Seed Excerpt + AI双通道伏笔 | 步骤1（伏笔检测/回收路由到monitoring模型） |
| 第二阶段 | encounter_matrix 共同历史 | 步骤6（对白样本补充角色信息） |
| 第三阶段 | Token 预算管理 | 步骤1（双模型路由需考虑预算分配） |
| 第三阶段 | ConStory 12/19子类 + 证据驱动 | 步骤2-3（规则审查+Anti-Slop补充质量检查） |
| 第三阶段 | 追读力量化系统 | 步骤5（读者模拟可验证追读力评分） |
| 第三阶段 | Lorebook 关键词触发 | 步骤2（禁忌词可从Lorebook/taboo获取） |
| 第四阶段 | SEARCH/REPLACE 局部修订 | 步骤2（规则审查失败可触发Patch修订） |
| 第四阶段 | 时间线+事件关系图 | 步骤1（时间线提取路由到monitoring模型） |
| 第四阶段 | Critic-Editor-Verifier | 步骤1（Critic/Verifier路由到monitoring模型） |
| 第四阶段 | 题材特化模板 | 步骤2（禁忌词从genre_profile.taboo获取） |
| 第四阶段 | 修订记忆 | 步骤2（retry原因记录到revision_memory） |

---

## 六、预期成果

完成第五阶段后，天章云锦将实现：

1. **从单模型到双模型路由**：写作用贵模型，监控用便宜模型，成本降低60%+
2. **从纯AI检查到双免疫系统**：正则快速审查 + AI深度检查，低级错误0.1秒拦截
3. **从AI感关键词到Anti-Slop全面免疫**：5大类AI痕迹词 + Show-don't-Tell + 句子均匀度
4. **从txt导出到全链路出版**：ePub + PDF + AI封面 + 有声书脚本
5. **从无到有读者模拟**：4种读者画像模拟反馈，量化"不同读者会怎么评价"
6. **从无到有对白风格保持**：自动提取角色对白样本，注入Prompt保持语言一致
7. **从无到有桥段复读检测**：RAG反向检索，避免"第N章又写了一遍"

**对比竞品定位**：

| 维度 | xuanji-write | autonovel | **天章云锦（第五阶段后）** |
|------|-------------|-----------|------------------------|
| 成本优化 | 写作/监控双API | 无 | **写作/监控双模型路由 + Token预算** |
| 质量检查 | 7类正则+L2/L3 | 双免疫系统 | **规则审查+Anti-Slop+ConStory 19子类+追读力** |
| 读者反馈 | 无 | reader_panel(4人) | **ReaderAgent(4画像)+追读力** |
| 出版能力 | 无 | LaTeX+封面+有声书+ePub | **ePub+PDF+AI封面+有声书脚本** |
| 角色一致性 | 对白样本 | character registry | **对白样本+encounter_matrix+知识边界** |
| 防复读 | RAG反向检索 | 无 | **RAG反向检索+事件关系图** |
| 记忆架构 | Story System+11层 | 5层共演化 | **HEMA+ Truth 10文件+修订记忆** |
| 中文网文 | 原生支持 | 不支持 | **原生支持+10题材模板** |
