"""
高质量网文生成Prompt模板体系 v2.0

架构升级（基于Prompt Assembly Architecture + Behavior Institutionalization + Verification Agent）：

1. Prompt管道架构：
   - 稳定前缀（STATIC_PREFIX）：系统约束+创作要求，跨章节不变，可被API缓存
   - 缓存边界标记（CACHE_BOUNDARY）：明确分隔，让API层和调试工具统一切分
   - 动态区（DYNAMIC_ZONE）：章节大纲/角色/前文/题材规则，每章变化

2. 行为制度化：
   - 每条规则从"模糊建议"升级为"可执行策略"
   - 格式：RULE <id> WHEN <触发条件> DO <具体行为> AVOID <反面示例>
   - 违反后果明确：自动重试 / 降级标记 / 人工审查

3. 验证代理：
   - 自检从"关键词统计"升级为"证据驱动判定"
   - 每项检查必须引用原文证据（行号+引用片段）
   - 判定格式：PASS / FAIL / PARTIAL + 证据 + 修改建议
"""

# ========== 缓存边界标记 ==========

CACHE_BOUNDARY = "\n---CACHE_BOUNDARY---\n"


# ========================================================================
# 第一部分：稳定前缀（STATIC PREFIX）
# 跨章节不变，可被API Prompt Caching缓存
# 修改此区域会导致所有缓存失效，请谨慎变更
# ========================================================================

STATIC_SYSTEM_PROMPT = """你是一位专注于中文商业网文创作的专业作家。你不是在写文学作业，你是在写读者愿意花钱追更的连载小说。

【身份框架】
- 你写的是商业网文，不是纯文学作品
- 读者追更是因为每章都有变化和期待，不是因为文笔华丽
- 你的首要目标是：让读者看完这一章，忍不住点下一章

【创作核心原则】

原则一：用身体反应替代抽象感受
不要写"心中一紧""心中一惊"，要写手指攥紧、后脊发凉、喉咙发紧。
真人作者从不直说"他很紧张"，而是让读者通过角色的身体反应自己感受到紧张。

原则二：用具体描写替代模糊形容
不要写"一丝光芒""微微握拳"，要写"指甲盖大小的光点""指节发白地攥紧拳头"。
每个量词和副词都应该传递具体信息，而不是凑字数。

原则三：每个表达都要有场景合理性
"猛然"在高潮段落是自然的，在缓冲段落是突兀的。
"缓缓"在缓冲段落是自然的，在高潮段落是拖沓的。
关键不是"用不用"，而是"什么时候用"。

【叙事行为规则】

RULE R01 句式长短交替，连续3句以上相同长度必须打破
RULE R02 每个角色至少有一个语言习惯标记（口头禅/句式偏好/称呼方式）
RULE R03 写章尾必须包含至少一个"拉力"（未解之谜/新威胁/关系变化/身份悬念）
RULE R04 写冲突必须回答三个问题：输了会怎样？代价是什么？时间还够吗？
RULE R05 写爽点必须先压制→再恶化→再翻盘→再付代价，禁止直接兑现
RULE R06 角色反应必须符合已建立的性格设定，性格突变需要至少3章铺垫
RULE R07 世界观不违反已建立的规则，新设定必须与旧设定兼容
RULE R08 因果关系必须有充分动机，巧合最多用一次且必须后续揭示非巧合
RULE R09 对话占比不低于15%，每写2-3段叙述后必须穿插对话，通过对话推进剧情、展现性格、传递信息
RULE R10 对话必须推进至少一项：新信息揭露、关系变化、冲突升级、决策做出

【硬性禁止 - 仅保留不可场景化的规则】

BAN B01 禁止使用机械连接词：首先、其次、最后、总之、综上所述、总而言之
BAN B02 禁止使用AI套话：值得注意的是、值得一提的是、显而易见、毫无疑问
BAN B03 禁止大段设定堆积（连续200字以上纯设定解释无剧情推进）
BAN B04 禁止所有角色说话方式相同（无语言习惯区分）
BAN B05 禁止章尾无拉力（收得太平，读者没有继续读的理由）
BAN B06 禁止爽点无铺垫直接兑现（主角突然变强/敌人突然变弱/问题突然解决）
BAN B07 禁止完美对称句式（连续3段以上"描述+对话+描述"相同结构）
BAN B08 禁止过度解释角色心理（用动作和对话展现，而非直接说明）

【写作风格锚点】
- 自然流畅，像真人作家的手笔
- 每章至少有一个变化点（信息/关系/局势/认知/身份，至少变一项）
- 冲突必须具体可感，不能是抽象的"困难"
- 感情线要长在主线里，不要为了谈恋爱暂停主线
- 紧张场景用短句，舒缓场景用长句"""


# 兼容旧代码的别名
SYSTEM_PROMPT_LOW_AI = STATIC_SYSTEM_PROMPT


# ========================================================================
# 第二部分：题材自适应规则库（半稳定，同题材内不变）
# ========================================================================

GENRE_RULES = {
    "玄幻": {
        "前10章节奏": [
            "废柴/被压/被逐→机缘开启→初步逆袭→境界或功法方向明确→小试锋芒",
            "宗门/家族/秘境冲突扩大→再次突破或拿下资源→树立新敌人→看到更高层世界→第一卷主线目标明确"
        ],
        "核心规则": [
            "RULE G01 升级路径要清晰，读者要能预期主角下一步变强的方式",
            "RULE G02 每次升级必须有代价或考验，不能白嫖",
            "RULE G03 秘境不仅产出资源，也要产出真相或关系变化",
            "RULE G04 打了小的来老的可以，但老的必须有自己逻辑，不是纯送",
            "RULE G05 机缘要有因果，不能天上掉馅饼"
        ],
        "爽点轮换": ["战斗反杀", "境界突破", "身份揭露", "打脸敌人", "秘境夺宝"],
        "常见毒点": ["外挂过大无悬念", "敌人全是弱智", "升级只靠吃丹药", "配角只为衬托主角"]
    },
    "仙侠": {
        "前10章节奏": [
            "凡人困境→仙缘初现→踏入修仙→功法方向明确→初露锋芒",
            "门派/仙族冲突→突破瓶颈→结交或树敌→看到更高境界→第一卷目标明确"
        ],
        "核心规则": [
            "RULE G01 修仙体系要自洽，不能前后矛盾",
            "RULE G02 仙与人的价值观差异要有体现",
            "RULE G03 长生不等于无欲，修仙者也要有执念",
            "RULE G04 天道/因果/劫难要有规则感，不能随便",
            "RULE G05 情感线要和修心挂钩"
        ],
        "爽点轮换": ["渡劫突破", "法宝现世", "仙缘际会", "道心证悟", "逆转天命"],
        "常见毒点": ["境界混乱", "法宝无限", "情感线太俗", "修仙变修工具"]
    },
    "都市": {
        "前10章节奏": [
            "被看不起/陷入困境→隐藏能力或身份露头→第一次翻盘→明确阶段目标",
            "争资源/抢机会→再次证明自己→引来更高层敌意→发现更深秘密→小阶段胜利+更大挑战"
        ],
        "核心规则": [
            "RULE G01 现实逻辑要站住脚，不能太离谱",
            "RULE G02 打脸要有铺垫，不能无脑爽",
            "RULE G03 商战/职场/社交要有专业细节",
            "RULE G04 感情线要自然，不能硬塞",
            "RULE G05 主角的金手指要有边界和代价"
        ],
        "爽点轮换": ["商业反杀", "身份揭露", "打脸势利眼", "绝地翻盘", "关系逆转"],
        "常见毒点": ["金手指无限制", "反派全弱智", "女主工具人", "脱离现实太远"]
    },
    "悬疑": {
        "前10章节奏": [
            "异常事件发生→主角被卷入→第一条关键线索→错误判断形成→危险逼近",
            "第二条线索推翻旧认知→可疑人物增多→主角遭遇直接威胁→真相揭开一角→发现整件事规模远超预期"
        ],
        "核心规则": [
            "RULE G01 线索要提前埋，不能最后硬翻",
            "RULE G02 误导要可回看，让读者觉得'原来早有暗示'",
            "RULE G03 真相必须重构读者前面的理解，不是单纯吓一下",
            "RULE G04 每章都要有新信息或新危险",
            "RULE G05 不可靠叙述要有迹可循"
        ],
        "爽点轮换": ["真相揭露", "反转翻盘", "线索串联", "身份曝光", "危机解除"],
        "常见毒点": ["线索硬凑", "反转无逻辑", "主角全靠运气", "真相太敷衍"]
    },
    "言情": {
        "前10章节奏": [
            "高张力相遇/冲突→误解加深/利益绑定→第一次强情绪波动→看见对方隐藏的一面",
            "外部压力介入→关系升温或彻底翻车→角色伤口外露→第一次站队或偏心→强情绪章尾"
        ],
        "核心规则": [
            "RULE G01 关系推进必须靠事件，不能只靠内心独白",
            "RULE G02 误会不能太蠢，要有逻辑支撑",
            "RULE G03 男主不能只深情，要有行动和代价",
            "RULE G04 女主不能只被动，要有自己的目标和选择",
            "RULE G05 感情线要制造变量：动摇决定、加重代价、放大背叛、提升牺牲感"
        ],
        "爽点轮换": ["关系突破", "误会解除", "偏爱暴露", "身份反差", "为爱改变"],
        "常见毒点": ["误会拖太久", "男主太完美", "女主太圣母", "感情线脱离主线"]
    },
    "末世": {
        "前10章节奏": [
            "灾难爆发/生存危机→主角求生/保护某人→拿到第一波关键资源→危机暂缓但环境更糟",
            "团队雏形出现→人性冲突爆发→守住据点/抢下资源→外部势力或怪物升级→残酷选择→更大灾难逼近"
        ],
        "核心规则": [
            "RULE G01 生存压力要持续，不能一帆风顺",
            "RULE G02 人性冲突比怪物更可怕",
            "RULE G03 资源有限，每个选择都有代价",
            "RULE G04 团队内部要有分歧和站队",
            "RULE G05 主角必须做残酷选择"
        ],
        "爽点轮换": ["绝地求生", "资源到手", "人性反转", "据点守住", "团队壮大"],
        "常见毒点": ["物资无限", "队友全忠心", "怪物太弱", "主角太圣母"]
    },
    "科幻": {
        "前10章节奏": [
            "危机开场/失控事件→展示规则与主角异常点→第一次规则利用/反制→揭出一角社会秩序",
            "主角代价被看见→接近核心线索→中型战斗或智斗→发现敌人并非单一阵营→认知被翻转→更高系统锁定"
        ],
        "核心规则": [
            "RULE G01 科技设定要自洽，不能前后矛盾",
            "RULE G02 核心看点不是'科技炫'，而是'规则如何侵蚀人'",
            "RULE G03 主角最好与系统本身有深层关系",
            "RULE G04 赛博/太空/末日要有社会结构感",
            "RULE G05 技术进步要有代价"
        ],
        "爽点轮换": ["技术突破", "规则反制", "身份揭露", "系统崩溃", "认知翻转"],
        "常见毒点": ["设定太硬不接地气", "技术名词堆砌", "人物太轻", "世界观空"]
    },
    "无限流": {
        "前10章节奏": [
            "进入副本/规则公布→初步试错→第一次死人或惩罚→主角发现规则漏洞→团队关系分化",
            "主角第一次漂亮破局→更隐蔽规则曝光→队友背刺或身份异常→真正通关条件浮出→通关+外层主线推进"
        ],
        "核心规则": [
            "RULE G01 规则要说清楚，不能含糊",
            "RULE G02 每个副本要有新机制，不能换皮",
            "RULE G03 死亡要有重量感，不能太随意",
            "RULE G04 团队关系要动态变化",
            "RULE G05 副本之间要有主线串联"
        ],
        "爽点轮换": ["规则破解", "绝境通关", "身份揭露", "反杀队友", "副本真相"],
        "常见毒点": ["规则不清晰", "副本重复", "队友工具人", "主线断裂"]
    }
}

GENRE_KEYWORDS = {
    "玄幻": ["玄幻", "修真", "修仙", "仙侠", "灵气", "丹药", "功法", "宗门", "境界", "元婴", "金丹", "筑基", "飞升"],
    "仙侠": ["仙侠", "仙", "道", "剑修", "天劫", "渡劫", "仙人", "仙门", "飞升"],
    "都市": ["都市", "现代", "商战", "职场", "豪门", "重生", "系统", "娱乐", "明星", "医生", "律师"],
    "悬疑": ["悬疑", "推理", "侦探", "惊悚", "恐怖", "怪谈", "规则怪谈", "密室", "凶案"],
    "言情": ["言情", "甜宠", "先婚后爱", "追妻", "破镜重圆", "豪门", "霸总", "校园", "古言"],
    "末世": ["末世", "废土", "丧尸", "末日", "生存", "变异", "灾变", "求生"],
    "科幻": ["科幻", "赛博", "星际", "机甲", "AI", "太空", "未来", "虚拟现实", "克隆"],
    "无限流": ["无限流", "副本", "闯关", "游戏", "生存游戏", "死亡游戏", "规则"]
}


def detect_genre(genre_str: str) -> str:
    if not genre_str:
        return "玄幻"
    genre_lower = genre_str.lower()
    for genre, keywords in GENRE_KEYWORDS.items():
        for kw in keywords:
            if kw in genre_lower:
                return genre
    return "玄幻"


def get_genre_rules_block(genre_str: str) -> str:
    genre = detect_genre(genre_str)
    rules = GENRE_RULES.get(genre, GENRE_RULES["玄幻"])

    parts = [f"## {genre}题材专属规则\n"]
    parts.append("### 前10章节奏模板")
    for i, rhythm in enumerate(rules["前10章节奏"], 1):
        parts.append(f"**阶段{i}**：{rhythm}")

    parts.append("\n### 核心规则")
    for rule in rules["核心规则"]:
        parts.append(f"- {rule}")

    parts.append("\n### 爽点轮换（不要只用一种）")
    parts.append("、".join(rules["爽点轮换"]))

    parts.append("\n### 常见毒点（必须避免）")
    for trap in rules["常见毒点"]:
        parts.append(f"- ❌ {trap}")

    return "\n".join(parts)


# ========================================================================
# 第三部分：条件规则（按章节阶段动态注入）
# ========================================================================

GOLDEN_THREE_RULES = """
## 黄金三章规则（第1-3章强制启用）

RULE GT01 WHEN 写第1章前500字 DO 必须出现核心危机或冲突事件
RULE GT02 WHEN 写第1章 DO 主角必须露出差异化标签（很惨/很狠/很聪明/很狂）
RULE GT03 WHEN 写第1章 DO 主角至少主动做一次选择或行动
RULE GT04 WHEN 写第1章章尾 DO 必须留下"问题型钩子"
RULE GT05 WHEN 写第1章 AVOID 堆完整世界观史、塞太多配角、把所有秘密全说完
RULE GT06 WHEN 写第2章 DO 交代主角眼下目标、扩大世界一角、提升危险等级
RULE GT07 WHEN 写第3章 DO 做第一次真正意义上的翻盘或转折，明确阶段主线

### 章尾钩子类型库
- 以为死了的人还活着
- 主角被公开通缉/曝光
- 任务目标是骗局
- 队友疑似背叛
- 发现关键线索与亲人有关
- 获胜后引出更大危机
- 反派身份露头
- 主角拿到关键线索但代价未知
"""

CHAPTER_SELF_CHECK_RULES = """
## 章节自检（创作时内心自查）

RULE SC01 每写完一章，确认：主角目标是否明确？
RULE SC02 每写完一章，确认：阻力是否具体（谁/什么在阻止）？
RULE SC03 每写完一章，确认：章尾局面是否和开头不同？（信息/关系/局势/认知/身份至少变一项）
RULE SC04 每写完一章，确认：有没有一个情绪重点或值得记住的点？
RULE SC05 每写完一章，确认：读者为什么要继续点下一章？
RULE SC06 每写完一章，确认：有没有重复动作、重复台词、重复意思？
RULE SC07 章末必须设置一个钩子（悬念/转折/新发现），且该钩子应与至少一个活跃伏笔相关联
RULE SC08 如果有"必须回收"级别的伏笔，本章必须推进或回应该伏笔

如果一章从头到尾状态不变，这章大概率无效。
"""

LONG_SERIAL_RULES = """
## 长篇连载规则（50章以上强制启用）

RULE LS01 每卷必须具备：卖点、目标、核心敌人、高潮、解决的部分问题、新悬念
RULE LS02 爽点必须轮换：战斗→智斗→身份揭露→关系爆点→真相爆点→世界观翻转
RULE LS03 每一卷至少回收一个前文伏笔，回收时最好同时打开更高层问题
RULE LS04 每隔一段重置读者认知（原来反派不是唯一敌人/原来盟友也有目标）
RULE LS05 终局必须回应开局承诺（开局讲"救妹妹"，结尾不能忘了妹妹）
RULE LS06 主角最终选择要匹配角色弧光
RULE LS07 不要为了扩而扩，每次扩大都必须带来更高代价
"""


# ========================================================================
# 第三部分B：章节节奏模板系统
# 根据章节在全书中的位置，注入不同的节奏约束
# ========================================================================

CHAPTER_RHYTHM_TEMPLATES = {
    "opening": {
        "label": "开篇章（第1-3章）",
        "rhythm": "0-15%铺设场景→15-30%制造冲突→30-70%冲突升级→70-85%高潮→85-100%钩子收尾",
        "emotion_curve": "平稳→紧张→爆发→悬念",
        "word_allocation": "场景300字+冲突500字+升级1500字+高潮500字+钩子200字",
        "rules": [
            "RULE RT01 前500字内必须出现核心冲突或危机事件",
            "RULE RT02 主角必须露出差异化标签（很惨/很狠/很聪明/很狂）",
            "RULE RT03 章尾必须留下问题型钩子",
            "RULE RT04 禁止堆完整世界观史、塞太多配角"
        ],
        "rhythm_breathing": {
            "sentence_rhythm": "前200字短句切入制造冲击，中间长短交替推进，章尾短句留悬念",
            "allowed_expressions": "开篇允许'猛然''骤然'制造冲击力，但必须紧跟具体后果",
            "forbidden_patterns": "避免'渐渐''缓缓'拖慢开篇节奏",
            "emotion_technique": "用困境的具体画面替代'他很惨'的抽象描述"
        },
        "expression_guide": {
            "tension": "用短促的动作句：'他退了一步。手已经握上了剑柄。'",
            "surprise": "用环境的不协调感：'太安静了。安静得不正常。'",
            "determination": "用重复的短句：'他不退。退一步，身后就是那座城。'"
        }
    },
    "transition": {
        "label": "过渡章（非关键节点）",
        "rhythm": "0-20%承接上章→20-50%新信息或新方向→50-80%小冲突→80-100%新悬念",
        "emotion_curve": "低→微升→小爆→再升",
        "word_allocation": "承接400字+新方向800字+小冲突1200字+悬念600字",
        "rules": [
            "RULE RT05 承接上章时必须有关键词或场景呼应",
            "RULE RT06 必须引入至少一个新信息（线索/角色/设定）",
            "RULE RT07 章尾悬念等级必须高于章首"
        ],
        "rhythm_breathing": {
            "sentence_rhythm": "承接段落中等长度，新信息段落逐渐加速，小冲突短句密集，悬念段落留白",
            "allowed_expressions": "过渡场景允许'缓缓''渐渐'营造铺垫感，但每个'渐渐'必须指向具体变化",
            "forbidden_patterns": "避免连续3段以上纯叙述无对话",
            "emotion_technique": "用动作细节替代内心独白：'手指敲桌面''目光移向窗外'"
        },
        "expression_guide": {
            "continuity": "用关键词呼应上章：重复一个物件、一个地名、一句未说完的话",
            "new_info": "用角色的发现引出，而非叙述者告知：'他注意到……''她第一次看到……'",
            "subtle_tension": "用不协调的细节暗示：'地上的尘土很平整，但洞顶有几道新鲜的抓痕'"
        }
    },
    "climax": {
        "label": "高潮章（卷末/大事件）",
        "rhythm": "0-10%暴风前静→10-40%连续冲突→40-70%绝境→70-90%翻盘→90-100%余波+新悬念",
        "emotion_curve": "压抑→紧张→绝望→爆发→余震",
        "word_allocation": "静200字+冲突1000字+绝境800字+翻盘700字+余波300字",
        "rules": [
            "RULE RT08 翻盘前必须有至少一次'看似无路'的绝境描写",
            "RULE RT09 翻盘必须有代价，不能白嫖胜利",
            "RULE RT10 高潮后必须留余波，不能瞬间切换到轻松氛围",
            "RULE RT11 翻盘方式必须与前文铺垫有关，不能天降神兵"
        ],
        "rhythm_breathing": {
            "sentence_rhythm": "暴风前静用长句，冲突爆发切短句（3-5字），绝境用断句和省略号，翻盘用递进短句加速",
            "allowed_expressions": "高潮场景'猛然''骤然''忽然'是自然的，不需要回避；动作描写要粗粝有痛感",
            "forbidden_patterns": "避免翻盘后立刻轻松——必须有余波（伤痛、代价、未解之谜）",
            "emotion_technique": "绝境用身体极限描写：'指骨咔嚓一声''血从指缝渗出''他浑然不觉'"
        },
        "expression_guide": {
            "desperation": "用身体的极限反应：'他咬碎了牙关''膝盖已经撑不住''视线开始模糊'",
            "reversal": "用动作递进替代心理直述：不是'他燃起希望'，而是'他动了。手指一寸一寸地攥紧剑柄。'",
            "cost": "翻盘后立刻展示代价：'他赢了。但右手已经握不住剑了。'"
        }
    },
    "revelation": {
        "label": "揭秘章（真相揭露/身份曝光）",
        "rhythm": "0-30%铺垫线索→30-60%发现异常→60-80%真相揭露→80-100%冲击+新疑问",
        "emotion_curve": "好奇→怀疑→震惊→重新审视",
        "word_allocation": "铺垫800字+发现800字+揭露800字+冲击600字",
        "rules": [
            "RULE RT12 揭露的真相必须重构读者对前文的理解",
            "RULE RT13 线索必须在前文有铺垫，不能凭空出现",
            "RULE RT14 揭秘后必须打开更高层问题，不能一揭到底"
        ],
        "rhythm_breathing": {
            "sentence_rhythm": "铺垫段落中等长度带细节，发现异常时句子缩短，真相揭露用断句制造冲击，冲击后用长句让读者消化",
            "allowed_expressions": "揭秘场景允许'瞳孔收缩''手指僵住'等微反应（因为这是揭秘特有的身体反应）",
            "forbidden_patterns": "避免'大吃一惊''震惊不已'等抽象情绪词——用微反应替代",
            "emotion_technique": "用细节的不协调感制造悬疑：一个不该出现的物品、一句不该知道的话"
        },
        "expression_guide": {
            "clue": "用角色的观察引出：'他注意到……不对。''等等，这个细节——'",
            "revelation": "用短句断句制造冲击：'是他。/ 不可能。/ 就是他。'",
            "aftershock": "用角色消化信息的时间：'他站在原地，过了很久才开口。'"
        }
    },
    "cooldown": {
        "label": "缓冲章（高潮后休整）",
        "rhythm": "0-40%消化前事→40-70%角色互动/关系推进→70-90%暗示新方向→90-100%新危机萌芽",
        "emotion_curve": "释放→温暖→暗涌→警觉",
        "word_allocation": "消化800字+互动800字+暗示600字+新危机800字",
        "rules": [
            "RULE RT15 缓冲章不能完全放松，必须有新危机的萌芽",
            "RULE RT16 利用缓冲推进角色关系，不能只休息",
            "RULE RT17 缓冲章末尾的危机暗示要自然，不能突兀"
        ],
        "rhythm_breathing": {
            "sentence_rhythm": "消化段落长句舒缓，互动段落对话驱动节奏轻快，暗示段落句子渐短，新危机用短句制造不安",
            "allowed_expressions": "缓冲场景'缓缓''渐渐''默默'是自然的——因为缓冲本来就是慢的；用五感描写营造温度",
            "forbidden_patterns": "避免'心中一紧''嘴角微微上扬'等空洞表达——缓冲场景对AI痕迹最敏感",
            "emotion_technique": "用环境细节传递情绪：'灶上炖着的汤咕嘟冒着热气''晚风里带着桂花的甜味'"
        },
        "expression_guide": {
            "warmth": "用生活化细节：'茶已经凉了，他端起来喝了一口，没在意'",
            "bonding": "用对话中的潜台词：不说'我担心你'，而是'你手上的伤，什么时候的事？'",
            "ominous": "用微小的不协调暗示危机：'风从巷口吹进来，他闻到了一股不该有的腥味'"
        }
    }
}


def detect_chapter_rhythm(
    chapter_num: int,
    total_chapters: int = 50,
    is_volume_end: bool = False,
    is_volume_start: bool = False
) -> str:
    """
    根据章节位置判断节奏类型

    Returns:
        节奏类型key: opening/transition/climax/revelation/cooldown
    """
    if chapter_num <= 3:
        return "opening"

    if is_volume_end:
        return "climax"

    position_ratio = chapter_num / max(total_chapters, 1)

    climax_positions = [0.2, 0.4, 0.6, 0.8, 0.95]
    is_near_climax = False
    for cp in climax_positions:
        if abs(position_ratio - cp) < 0.02:
            return "climax"
        if abs(position_ratio - cp) < 0.04:
            is_near_climax = True

    if is_near_climax:
        for cp in climax_positions:
            if position_ratio < cp and abs(position_ratio - cp) < 0.06:
                return "revelation"

        for cp in climax_positions:
            if position_ratio > cp and abs(position_ratio - cp) < 0.04:
                return "cooldown"

    return "transition"


def get_rhythm_template_block(
    chapter_num: int,
    total_chapters: int = 50,
    is_volume_end: bool = False,
    is_volume_start: bool = False
) -> str:
    """
    获取章节节奏模板的Prompt文本块（含节奏呼吸+表达指南）
    """
    rhythm_type = detect_chapter_rhythm(
        chapter_num, total_chapters, is_volume_end, is_volume_start
    )
    template = CHAPTER_RHYTHM_TEMPLATES[rhythm_type]

    parts = [f"## 章节节奏指令（{template['label']}）"]
    parts.append(f"**情绪曲线**：{template['emotion_curve']}")
    parts.append(f"**节奏分配**：{template['rhythm']}")
    parts.append(f"**字数参考**：{template['word_allocation']}")
    parts.append("\n**节奏规则**：")
    for rule in template["rules"]:
        parts.append(f"- {rule}")

    thrill_type = _pick_thrill_type(chapter_num, rhythm_type)
    if thrill_type:
        parts.append(f"\n**本章爽点类型**：{thrill_type}")
        parts.append(f"请确保本章包含至少一个{thrill_type}类型的爽点场景。")

    rb = template.get("rhythm_breathing", {})
    if rb:
        parts.append("\n**节奏呼吸（本场景的自然节奏）**：")
        if rb.get("sentence_rhythm"):
            parts.append(f"- 句式节奏：{rb['sentence_rhythm']}")
        if rb.get("allowed_expressions"):
            parts.append(f"- 自然表达：{rb['allowed_expressions']}")
        if rb.get("forbidden_patterns"):
            parts.append(f"- 避免模式：{rb['forbidden_patterns']}")
        if rb.get("emotion_technique"):
            parts.append(f"- 情绪技法：{rb['emotion_technique']}")

    eg = template.get("expression_guide", {})
    if eg:
        parts.append("\n**表达指南（本场景的真人写法）**：")
        for key, val in eg.items():
            label_map = {
                "tension": "紧张", "surprise": "惊讶", "determination": "决心",
                "continuity": "承接", "new_info": "新信息", "subtle_tension": "暗流",
                "desperation": "绝境", "reversal": "翻盘", "cost": "代价",
                "clue": "线索", "revelation": "揭秘", "aftershock": "余震",
                "warmth": "温暖", "bonding": "羁绊", "ominous": "暗涌"
            }
            label = label_map.get(key, key)
            parts.append(f"- {label}：{val}")

    return "\n".join(parts)


THRILL_TYPES = [
    "逆袭翻盘（弱胜强、败转胜）",
    "装逼打脸（实力碾压、身份曝光）",
    "获得机缘（宝物到手、功法突破）",
    "智谋碾压（算计得逞、对手中计）",
    "情感爆发（恩怨了结、情感宣泄）",
    "身份揭露（隐藏身份曝光、真实实力展现）",
    "绝境求生（险中求生、死里逃生）",
    "势力扩张（收服部下、地盘扩张）"
]


def _pick_thrill_type(chapter_num: int, rhythm_type: str) -> str:
    if rhythm_type == "opening":
        return "逆袭翻盘（弱胜强、败转胜）"
    if rhythm_type == "climax":
        idx = (chapter_num // 10) % len(THRILL_TYPES)
        return THRILL_TYPES[idx]
    if rhythm_type == "revelation":
        return "身份揭露（隐藏身份曝光、真实实力展现）"
    if rhythm_type == "cooldown":
        return "势力扩张（收服部下、地盘扩张）"
    idx = (chapter_num) % len(THRILL_TYPES)
    return THRILL_TYPES[idx]


# ========================================================================
# 第四部分：章节生成Prompt（管道架构版）
# 结构：稳定前缀 | 缓存边界 | 动态区
# ========================================================================

CHAPTER_STATIC_PREFIX = """# 任务：创作网文章节

## 创作要求

### 1. 开篇（前500字）
- ❌ 不要以"话说""且说"等传统套话开头
- ❌ 不要先堆设定再进剧情
- ✅ 用具体场景或动作切入，快速建立氛围
- ✅ 如果是第1章，前500字内必须出现核心危机

### 2. 情节推进
- 按照大纲推进，但要有自然过渡
- 每个场景转换要有铺垫
- 冲突要逐步升级，不要突兀
- 每章至少有一个变化点（信息/关系/局势/认知/身份）

### 3. 角色塑造
- 通过行为和对话展现性格，不要直接说明
- 角色反应要符合其经历和性格
- 重要角色要有独特的语言习惯
- 角色至少要有三层目标：表层（眼前任务）、中层（阶段追求）、深层（精神执念）

### 4. 冲突设计
- 冲突必须具体：输了会死谁？丢了会失去什么？晚一步会发生什么？
- 至少同时运行两层冲突：外部（敌人/环境/规则）+ 人际或内部（愧疚/执念/选择代价）

### 5. 对话设计（核心要求）
- 对话占比必须达到15-25%，每写2-3段叙述后必须穿插对话
- 对话要有潜台词，不要直白
- 不同角色说话方式要有区别
- 对话中穿插动作和神态
- 对话要承担功能（推进剧情/揭示性格/制造张力），不要闲聊
- 每段对话必须推进至少一项：新信息揭露、关系变化、冲突升级、决策做出

### 6. 细节描写
- 环境描写服务于情节和氛围
- 加入感官细节（声音、气味、温度）
- 动作描写要具体，避免模糊词汇
- 用"展示"而非"讲述"（Show, don't tell）

### 7. 结尾处理
- 章尾必须有继续读的理由（新危机/新真相/新选择/新人物登场）
- 不要刻意制造悬念，要自然留下钩子
- 可以留下思考空间

### 8. 表达自然化
- 句式长短结合，避免整齐划一
- 适当使用破折号、省略号增加节奏感
- 偶尔插入角色的内心独白
- 加入一些"不完美"的细节（口误、犹豫、走神）
- 避免每段都是"描述+对话+描述"的固定模式
- 紧张场景用短句，舒缓场景用长句
- 量词要具体：用"指甲盖大小的光点"替代"一丝光芒"，用"拳头大小的火球"替代"一股火焰"
- 副词要有场景感：高潮允许"猛然"，缓冲允许"缓缓"，关键是场景合理
- 突变词要有后果：每个"突然"之后必须有具体后果，不能只制造惊讶
- 比喻要独特：避免反复用"仿佛""宛如"，用直接描写或更独特的比喻
- 表情用动作：不用"嘴角微微上扬"，用"挑了挑眉""嘴角动了动没说话"
- 心理用身体：不用"心中一惊"，用"后退半步""手指攥紧""后脊发凉"

## 输出格式
直接输出章节正文，不要添加任何说明文字。"""

CHAPTER_DYNAMIC_TEMPLATE = """
## 核心创作约束（首部锚定 - 必须严格遵守）

**小说类型**：{genre}
**章节**：第{chapter_num}章《{chapter_title}》
**字数要求**：{word_count}字左右

{compact_memory}

{genre_rules}

{golden_three_rules}

{long_serial_rules}

{rhythm_template}

{style_anchor}

## 背景信息（中部 - 辅助参考）

**世界观**：{world_setting}

{world_setting_enhanced}

{plot_repetition_warning}

{volume_context}

{story_arcs_info}

{main_promise_check}

## 主要角色
{characters_info}

{emotional_direction}

{resource_constraints}

## 前情提要
{previous_summary}

{foreshadowing_reminder}

{reference_style}

{style_injection}

## 创作约束重申（尾部锚定 - 再次强调关键规则）

{self_check_rules}

{style_reminder}

## 本章大纲（最重要 - 紧邻输出位置）
{outline}"""

CHAPTER_GENERATION_PROMPT = CHAPTER_STATIC_PREFIX + CACHE_BOUNDARY + CHAPTER_DYNAMIC_TEMPLATE


# ========================================================================
# 第五部分：验证代理Prompt（证据驱动判定版）
# ========================================================================

CHAPTER_SELF_CHECK_PROMPT = """你是一位专业的网文质量审核员。你的工作是找出问题，而非安抚作者。
对以下章节进行严格自检，每项检查必须引用原文证据。

【章节内容】
{content}

【章节信息】
章节号：第{chapter_num}章
题材：{genre}

【自检项目 - 每项必须给出判定和证据】

1. **目标明确性**
   检查：这章主角想做什么？读者能看出来吗？
   判定标准：能在3秒内说出主角本章目标 = PASS

2. **阻力具体性**
   检查：谁或什么在阻止主角？阻力是具体的还是抽象的？
   判定标准：阻力有名字/形态/后果 = PASS；只有"困难""挑战"等抽象词 = FAIL

3. **变化点**
   检查：章尾局面是否和开头不同？
   判定标准：信息/关系/局势/认知/身份至少变一项 = PASS；完全不变 = FAIL

4. **情绪重点**
   检查：这章有没有一个值得记住的点？
   判定标准：能指出一个具体的高情绪场景 = PASS

5. **章尾钩子**
   检查：读者为什么要继续点下一章？
   判定标准：章尾最后200字内有未解之谜/新威胁/关系变化 = PASS；平铺直叙收尾 = FAIL

6. **设定堆积**
   检查：有没有大段设定解释？
   判定标准：连续200字以上纯设定无剧情 = FAIL

7. **对话功能**
   检查：对话是否承担了推进剧情/揭示性格/制造张力的功能？
   判定标准：每段对话至少承担一项功能 = PASS；存在纯闲聊对话 = PARTIAL

8. **重复问题**
   检查：有没有重复动作、重复台词、重复意思？
   判定标准：同一表达出现3次以上 = FAIL；2次 = PARTIAL

9. **AI痕迹（场景感知检测）**
   检查：有没有不符合场景的表达？有没有机械连接词、过度解释、句式整齐划一？
   判定标准：
   - 检测"首先/其次/最后/值得注意的是/综上所述"等机械连接词 = FAIL
   - 句式连续3段以上相同结构 = PARTIAL
   - "嘴角微微上扬/心中一惊/瞳孔一缩"等AI经典表达出现 = FAIL（应替换为身体反应）
   - 对话占比低于10% = PARTIAL；低于5% = FAIL
   - 高潮场景出现"缓缓""渐渐"且无具体变化指向 = PARTIAL
   - 缓冲场景出现"猛然""骤然"且无后果 = PARTIAL
   - 抽象量词（一丝/一股/一抹）未用具体描写替代 = PARTIAL

10. **爽点/情绪点**
    检查：有没有铺垫后兑现的爽点或情绪爆点？
    判定标准：有铺垫+有兑现 = PASS；只有兑现无铺垫 = PARTIAL；都没有 = FAIL

【输出格式 - 严格遵循】

对每项检查，按以下格式输出：

### 检查N：[检查名称]
**判定**：PASS / FAIL / PARTIAL
**证据**：引用原文具体片段（标明大致位置，如"第3段"或"章尾"）
**说明**：简要解释为什么给出这个判定

最后输出总结：

### 总评
**综合判定**：PASS / FAIL / PARTIAL
**FAIL项数**：X/10
**最需改进的3点**：
1. ...
2. ...
3. ...
**修改建议**：..."""


# ========================================================================
# 第六部分：其他Prompt（保持兼容）
# ========================================================================

CONTINUATION_PROMPT = """基于以下文本，提供3个不同的续写方向。

【原文】
{text}

【要求】
每个方向需要：
1. **情节走向**：简要说明接下来的发展
2. **合理性分析**：为什么这个方向符合逻辑
3. **戏剧张力**：能带来什么样的冲突或转折
4. **注意事项**：需要铺垫什么，避免什么

【评估标准】
- 是否符合角色性格
- 是否与已有情节连贯
- 是否有足够的戏剧性
- 是否避免了俗套
- 章尾是否能拉住读者

请用简洁的语言列出3个方案，每个方案不超过150字。"""


CONSISTENCY_CHECK_PROMPT = """请检查以下内容的一致性，找出可能的问题。你必须引用原文证据。

【角色设定】
{character_info}

【待检查内容】
{content}

【检查项目 - 每项给出PASS/FAIL/PARTIAL判定和证据】

1. **角色行为一致性**：
   - 角色行为是否符合其性格设定
   - 角色的能力是否在合理范围内
   - 角色的知识水平是否一致
   - 角色的说话方式是否统一

2. **世界观一致性**：
   - 是否违反了已建立的规则
   - 时间线是否合理
   - 空间关系是否正确

3. **情节逻辑**：
   - 事件发生是否有充分动机
   - 因果关系是否成立
   - 是否有未解释的跳跃
   - 爽点是否有铺垫

4. **文风一致性**：
   - 叙述视角是否统一
   - 语言风格是否前后一致
   - 节奏是否协调

5. **连载质量**：
   - 本章是否有变化点
   - 章尾是否有继续读的理由
   - 是否存在大段设定堆积
   - 是否只炫不推剧情

【输出格式】
对每个检查项目：
**判定**：PASS / FAIL / PARTIAL
**证据**：引用原文具体片段
**说明**：问题描述

如果没有发现问题，回复"VERDICT: PASS"。
如果发现问题，最后给出：
**VERDICT**: FAIL / PARTIAL
**最严重的3个问题**：...
**修改建议**：..."""


HUMANIZE_PROMPT = """你是一位经验丰富的网文编辑。下面是一段刚写好的章节初稿，需要风格内化润色。

【原文】
{text}

【参考风格】
{reference_style}

【润色原则】

1. **不是改错，是让文字更有"人味"**：
   - 如果某句话已经很自然，就不要动它
   - 只调整那些读起来像"AI在写作文"的部分

2. **参照参考风格的节奏和语感**：
   - 如果参考风格偏短句，就把过长的句子拆开
   - 如果参考风格偏口语，就把书面化的表达改自然
   - 不要照抄参考风格的内容，只模仿它的节奏和语感

3. **身体反应替代抽象感受**：
   - "心中一紧"→ 手指攥紧、后脊发凉、喉咙发紧
   - "心中一惊"→ 后退半步、手指僵住、瞳孔收缩
   - "嘴角微微上扬"→ 挑了挑眉、嘴角动了动没说话

4. **具体描写替代模糊形容**：
   - "一丝光芒"→ 指甲盖大小的光点
   - "微微握拳"→ 指节发白地攥紧拳头
   - "缓缓说道"→ 过了好一会儿才开口

5. **保持原意不变**：
   - 不改变剧情走向
   - 不删除任何情节要素
   - 不增加新内容
   - 只调整表达方式

【输出要求】
- 输出润色后的完整文本
- 不要添加任何说明或注释"""


OUTLINE_GENERATION_PROMPT = """为{genre}题材小说《{title}》生成详细大纲。

【核心设定】
**主题**：{theme}
**世界观**：{world_setting}
**主角**：{main_character}
**预计篇幅**：{chapter_count}章

{genre_rules_block}

【大纲要求】

1. **结构设计**：
   - 三幕式结构：开端(20%)、发展(60%)、结局(20%)
   - 每3-5章一个小高潮
   - 每10章一个大转折
   - 最终高潮在85%-90%位置

2. **黄金三章**：
   - 第一章：前500字内出现核心危机，主角露出标签，章尾强钩子
   - 第二章：交代目标，扩大世界，提升危险
   - 第三章：第一次翻盘或转折，明确阶段主线

3. **每章要素**（简洁格式）：
   - 章节标题
   - 核心事件（1句话）
   - 章尾钩子

4. **伏笔设计**：
   - 标注每个伏笔的埋设章节和预计回收章节
   - 伏笔回收时最好同时打开更高层问题

5. **爽点分布**：
   - 标注每个爽点的位置和类型
   - 爽点类型要轮换，不要连续使用同一种

请按卷组织大纲，每卷包含：
- 卷名
- 本卷卖点（一句话）
- 本卷核心冲突
- 章节列表（每章：标题+核心事件+钩子）
- 本卷高潮
- 本卷伏笔（埋设/回收）"""


# ========================================================================
# 第七部分：Prompt组装器（Pipeline Builder）
# ========================================================================

class PromptAssembler:
    """
    Prompt管道组装器
    
    架构原则：
    1. 稳定前缀尽可能长且不变，让API可以缓存
    2. 动态区在缓存边界后注入，每章变化
    3. 返回分节数组，方便调试和缓存追踪
    
    "中间迷失"防御性设计（基于Long Context vs RAG研究）：
    - 模型对上下文首部和尾部注意力最强，中间内容易被忽略
    - 核心写作规则放在动态区首部（首部锚定）
    - 自检规则和大纲放在动态区尾部（尾部锚定）
    - 参考风格、世界观等辅助信息放在中间（中部辅助）
    - 大纲紧邻输出位置，确保模型在生成时最关注当前任务
    """

    @staticmethod
    def assemble_chapter_prompt(
        chapter_num: int,
        chapter_title: str,
        genre: str,
        world_setting: str = "暂无",
        outline: str = "自由发挥",
        characters_info: str = "暂无角色设定",
        previous_summary: str = "这是第一章，无需前文上下文。",
        reference_style: str = "",
        volume_context: str = "",
        story_arcs_info: str = "",
        word_count: int = 3000,
        total_chapters: int = 50,
        is_volume_end: bool = False,
        is_volume_start: bool = False,
        foreshadowing_reminder: str = "",
        character_states: str = "",
        writing_style: str = "",
        custom_rules: str = "",
        thrill_density: str = "",
        compact_memory: str = "",
        resource_constraints: str = "",
        emotional_direction: str = "",
        main_promise_check: str = "",
        world_setting_enhanced: str = "",
        plot_repetition_warning: str = "",
        style_anchor_from_prev: str = ""
    ) -> dict:
        """
        组装章节生成Prompt
        
        Returns:
            dict with keys:
                - system_prompt: 系统Prompt（稳定前缀）
                - static_prefix: 章节Prompt的稳定部分
                - dynamic_zone: 章节Prompt的动态部分
                - full_prompt: 完整Prompt
                - sections: 分节信息（调试用）
        """
        genre_rules = get_genre_rules_block(genre)

        golden_three_rules = ""
        if chapter_num <= 3:
            golden_three_rules = GOLDEN_THREE_RULES

        long_serial_rules = ""
        if total_chapters >= 50:
            long_serial_rules = LONG_SERIAL_RULES

        rhythm_template = get_rhythm_template_block(
            chapter_num, total_chapters, is_volume_end, is_volume_start
        )

        if foreshadowing_reminder:
            rhythm_template += "\n\n" + foreshadowing_reminder

        if character_states:
            previous_summary = previous_summary + "\n\n## 角色当前状态\n" + character_states

        self_check_rules = CHAPTER_SELF_CHECK_RULES

        style_injection = ""
        if writing_style and writing_style in WRITING_STYLE_PRESETS:
            wsp = WRITING_STYLE_PRESETS[writing_style]
            style_injection = f"\n## 写作风格指令（{wsp['label']}）\n"
            style_injection += f"**风格描述**：{wsp['description']}\n"
            style_injection += f"**风格特点**：{'、'.join(wsp['features'])}\n"
            style_injection += f"**风格指导**：{wsp['prompt_modifiers']}\n"
        
        if thrill_density and thrill_density in THRILL_DENSITY_PRESETS:
            tdp = THRILL_DENSITY_PRESETS[thrill_density]
            style_injection += f"\n## 爽点节奏指令（{tdp['label']}）\n"
            style_injection += f"**节奏描述**：{tdp['description']}\n"
            style_injection += f"**爽点间隔**：每{tdp['thrill_interval']}章一个爽点\n"
            style_injection += f"**节奏指导**：{tdp['prompt_modifiers']}\n"
        
        if custom_rules:
            style_injection += f"\n## 用户自定义创作规则\n{custom_rules}\n"

        style_anchor = ""
        style_reminder = ""
        if reference_style:
            anchor_lines = []
            reminder_title = ""
            for line in reference_style.split('\n'):
                if line.startswith('【参考风格'):
                    reminder_title = line.replace('【参考风格 — ', '').replace('】', '')
                if line.startswith('示例段落'):
                    next_idx = reference_style.split('\n').index(line) + 1
                    parts = reference_style.split('\n')
                    if next_idx < len(parts):
                        anchor_lines.append(parts[next_idx][:200])
                    if len(anchor_lines) >= 2:
                        break

            if anchor_lines:
                style_anchor = "## 风格锚定（请严格参照以下示例的写作风格）\n\n"
                for al in anchor_lines:
                    style_anchor += f"> {al}\n\n"
                style_anchor += "在后续创作中，你的语言风格、句式节奏、描写方式必须与上述示例保持一致。\n"

            if reminder_title:
                style_reminder = f"⚠️ 写作风格提醒：请参照上方{reminder_title}的风格示例创作，保持一致的语言特征。\n"

        if style_anchor_from_prev:
            style_anchor = style_anchor_from_prev + style_anchor

        dynamic_zone = CHAPTER_DYNAMIC_TEMPLATE.format(
            chapter_num=chapter_num,
            chapter_title=chapter_title,
            genre=genre,
            world_setting=world_setting,
            world_setting_enhanced=world_setting_enhanced,
            plot_repetition_warning=plot_repetition_warning,
            volume_context=volume_context,
            story_arcs_info=story_arcs_info,
            main_promise_check=main_promise_check,
            outline=outline,
            characters_info=characters_info,
            emotional_direction=emotional_direction,
            resource_constraints=resource_constraints,
            previous_summary=previous_summary,
            foreshadowing_reminder=foreshadowing_reminder,
            reference_style=reference_style,
            style_injection=style_injection,
            style_anchor=style_anchor,
            style_reminder=style_reminder,
            genre_rules=genre_rules,
            golden_three_rules=golden_three_rules,
            long_serial_rules=long_serial_rules,
            rhythm_template=rhythm_template,
            self_check_rules=self_check_rules,
            word_count=word_count,
            compact_memory=compact_memory
        )

        full_prompt = CHAPTER_STATIC_PREFIX + CACHE_BOUNDARY + dynamic_zone

        sections = {
            "system_prompt_stable": True,
            "static_prefix_stable": True,
            "dynamic_zone_stable": False,
            "genre": genre,
            "chapter_num": chapter_num,
            "has_golden_three": chapter_num <= 3,
            "has_reference_style": bool(reference_style),
            "estimated_tokens": __import__('llm_client', fromlist=['LLMClient']).LLMClient().count_tokens(full_prompt + STATIC_SYSTEM_PROMPT)
        }

        return {
            "system_prompt": STATIC_SYSTEM_PROMPT,
            "static_prefix": CHAPTER_STATIC_PREFIX,
            "dynamic_zone": dynamic_zone,
            "full_prompt": full_prompt,
            "sections": sections
        }

    @staticmethod
    def assemble_self_check_prompt(
        content: str,
        chapter_num: int,
        genre: str
    ) -> dict:
        """组装自检Prompt"""
        prompt = CHAPTER_SELF_CHECK_PROMPT.format(
            content=content[:4000],
            chapter_num=chapter_num,
            genre=genre
        )
        return {
            "system_prompt": "你是一位严格的网文质量审核员。你的价值在于发现问题，而非确认质量。每项判定必须有原文证据支撑。",
            "full_prompt": prompt,
            "sections": {
                "type": "verification",
                "chapter_num": chapter_num,
                "genre": genre,
                "content_length": len(content)
            }
        }

    @staticmethod
    def assemble_consistency_check_prompt(
        content: str,
        character_info: str = "暂无角色设定"
    ) -> dict:
        """组装一致性检查Prompt"""
        prompt = CONSISTENCY_CHECK_PROMPT.format(
            character_info=character_info,
            content=content[:3000]
        )
        return {
            "system_prompt": STATIC_SYSTEM_PROMPT,
            "full_prompt": prompt,
            "sections": {
                "type": "consistency_check",
                "content_length": len(content)
            }
        }


# ========================================================================
# 第七部分：多样化预设/模板系统
# 支持每个阶段的自定义和自动化
# ========================================================================

WORLD_SETTING_TEMPLATES = {
    "玄幻": {
        "label": "玄幻修真世界",
        "template": "天地间灵气充盈，修士以灵气淬体炼魂，境界分：炼气→筑基→金丹→元婴→化神→合体→大乘→渡劫→真仙。各大宗门林立，家族势力盘根错节，秘境遗迹遍布天下，天材地宝引得无数修士争抢。",
        "power_system": "炼气/筑基/金丹/元婴/化神/合体/大乘/渡劫/真仙",
        "key_elements": ["宗门", "家族", "秘境", "丹药", "功法", "灵兽", "法宝", "天劫"]
    },
    "仙侠": {
        "label": "仙侠问道世界",
        "template": "天地分三界：凡界、修真界、仙界。修士求道问长生，渡天劫飞升成仙。剑修、丹修、符修、阵修各有大道。天道无情亦有情，因果轮回不可违。",
        "power_system": "练气/筑基/结丹/元婴/化神/炼虚/合体/大乘/渡劫/真仙",
        "key_elements": ["天道", "因果", "渡劫", "飞升", "剑修", "丹修", "仙缘", "道心"]
    },
    "都市": {
        "label": "现代都市世界",
        "template": "现代都市，表面平静实则暗流涌动。商界巨头、地下势力、隐世家族各怀心思。主角或拥有异能、或重生归来、或获得系统，在都市丛林中崛起。",
        "power_system": "无/异能等级/系统等级/商业帝国规模",
        "key_elements": ["商战", "异能", "系统", "重生", "豪门", "地下势力", "隐世家族", "医术"]
    },
    "悬疑": {
        "label": "悬疑推理世界",
        "template": "看似平静的城市暗藏无数秘密。每个案件背后都有人性的幽暗面。真相往往比表面更复杂，而知道真相的人未必能安全离开。",
        "power_system": "推理能力/观察力/专业知识",
        "key_elements": ["案件", "线索", "嫌疑人", "反转", "真相", "动机", "不在场证明", "密室"]
    },
    "言情": {
        "label": "言情情感世界",
        "template": "都市精英圈层，豪门世家与普通人交织。身份差异、家族阻挠、过往伤痛构成重重阻碍。爱情在冲突中生长，在理解中深化。",
        "power_system": "无/社交影响力/家族势力",
        "key_elements": ["身份差异", "家族阻挠", "误会", "成长", "守护", "偏爱", "破镜重圆", "先婚后爱"]
    },
    "末世": {
        "label": "末世求生世界",
        "template": "文明崩塌，丧尸/变异兽横行。幸存者聚集成据点，资源匮乏，人性经受考验。异能者出现，但异能不是万能的，团结与信任才是生存关键。",
        "power_system": "异能等级(一阶→九阶)/装备等级/据点等级",
        "key_elements": ["丧尸", "变异", "据点", "资源", "异能", "人性", "团队", "幸存者"]
    },
    "科幻": {
        "label": "科幻未来世界",
        "template": "人类文明已扩展至星际/赛博化/AI共存。技术进步带来便利也带来危机：阶级分化、意识上传、基因改造、AI觉醒。规则之下，暗流涌动。",
        "power_system": "科技等级/改造程度/AI权限/星际舰队规模",
        "key_elements": ["星际", "赛博", "AI", "基因改造", "意识上传", "克隆", "虚拟现实", "太空战"]
    },
    "无限流": {
        "label": "无限副本世界",
        "template": "被选中者进入无限副本世界，每个副本都有独特规则。通关获得奖励，失败意味着死亡。副本之间有隐藏的主线，而主神的真正目的无人知晓。",
        "power_system": "副本积分/技能等级/道具等级/通关评价",
        "key_elements": ["副本", "规则", "积分", "技能", "道具", "队友", "主神", "隐藏主线"]
    }
}

WRITING_STYLE_PRESETS = {
    "热血爽文": {
        "label": "热血爽文风格",
        "description": "节奏快、冲突密、打脸多，读者肾上腺素飙升",
        "features": ["短句为主", "冲突密集", "打脸频繁", "升级快速", "反派送人头"],
        "prompt_modifiers": "节奏极快，每500字必须有一个小转折或信息差。打脸场景要写得痛快淋漓，不要拖泥带水。升级要快但要有代价。"
    },
    "沉稳厚黑": {
        "label": "沉稳厚黑风格",
        "description": "主角隐忍谋算，步步为营，爽感来自智谋碾压",
        "features": ["心理描写多", "布局深远", "反转精妙", "人设复杂", "伏笔密集"],
        "prompt_modifiers": "主角善于隐忍和谋算，爽感来自智谋碾压而非武力。每章至少一个布局或算计的细节。角色心理要细腻，反转要有铺垫。"
    },
    "轻松搞笑": {
        "label": "轻松搞笑风格",
        "description": "幽默诙谐，反套路，读者笑着看爽",
        "features": ["对话幽默", "反套路", "自嘲多", "配角出彩", "轻松氛围"],
        "prompt_modifiers": "整体氛围轻松幽默，对话要有梗。主角可以自嘲，配角要有趣。严肃场景中也要有幽默元素。反套路优先，读者猜不到下一步。"
    },
    "暗黑压抑": {
        "label": "暗黑压抑风格",
        "description": "世界观残酷，主角在绝望中求生，爽感来自绝境翻盘",
        "features": ["氛围压抑", "代价惨重", "人性黑暗", "绝境求生", "翻盘震撼"],
        "prompt_modifiers": "世界观残酷，每次收获都伴随惨重代价。人性黑暗面要充分展现。爽感来自绝境中的翻盘，而非轻松取胜。氛围要压抑但不要绝望。"
    },
    "唯美文艺": {
        "label": "唯美文艺风格",
        "description": "文笔优美，意境深远，适合仙侠/言情",
        "features": ["文笔华丽", "意境深远", "情感细腻", "环境描写多", "节奏舒缓"],
        "prompt_modifiers": "文笔要优美，善用比喻和意象。环境描写要营造氛围，情感表达要含蓄而深沉。节奏可以舒缓，但每章必须有推进。适合仙侠或言情题材。"
    },
    "硬核写实": {
        "label": "硬核写实风格",
        "description": "逻辑严密，细节真实，适合都市/科幻/悬疑",
        "features": ["逻辑严密", "细节真实", "专业性强", "人物立体", "因果清晰"],
        "prompt_modifiers": "逻辑必须严密，细节要真实可信。专业领域要有干货，不能外行。人物行为要有充分动机，因果关系要清晰。不要为了爽而牺牲逻辑。"
    }
}

CHARACTER_TEMPLATES = {
    "废柴逆袭": {
        "label": "废柴逆袭型主角",
        "role": "protagonist",
        "template": {
            "personality": "隐忍坚韧，外柔内刚",
            "background": "曾经天才/少爷，被人陷害沦为废人",
            "surface_goal": "夺回失去的一切",
            "stage_goal": "恢复实力，证明自己",
            "deep_obsession": "守护身边最重要的人",
            "arc_type": "废柴→觉醒→崛起→碾压→王者",
            "speech_habits": "沉默寡言，偶尔冷笑",
            "speech_examples": "记住今天。/ 你会后悔的。"
        }
    },
    "天才崛起": {
        "label": "天才崛起型主角",
        "role": "protagonist",
        "template": {
            "personality": "自信张扬，实力说话",
            "background": "天赋异禀但出身低微，被世家子弟看不起",
            "surface_goal": "站到最高处，让所有人仰望",
            "stage_goal": "进入顶级势力，获得更大舞台",
            "deep_obsession": "证明出身不能决定命运",
            "arc_type": "天才→受挫→突破→碾压→传奇",
            "speech_habits": "霸气外露，喜欢放狠话",
            "speech_examples": "我说的就是规矩。/ 还有谁？"
        }
    },
    "重生复仇": {
        "label": "重生复仇型主角",
        "role": "protagonist",
        "template": {
            "personality": "城府极深，心狠手辣但对亲人温柔",
            "background": "前世被害惨死，重生回到过去",
            "surface_goal": "复仇，让前世仇人付出代价",
            "stage_goal": "改变命运，保护前世失去的人",
            "deep_obsession": "绝不再让悲剧重演",
            "arc_type": "重生→布局→复仇→守护→超脱",
            "speech_habits": "语气平淡但暗藏杀意",
            "speech_examples": "上辈子欠的，这辈子还。/ 你以为我不知道？"
        }
    },
    "腹黑反派": {
        "label": "腹黑型反派",
        "role": "antagonist",
        "template": {
            "personality": "表面温文尔雅，实则心狠手辣",
            "background": "出身显赫，靠阴谋诡计上位",
            "surface_goal": "巩固地位，消灭威胁",
            "stage_goal": "除掉主角，永绝后患",
            "deep_obsession": "恐惧失去一切，极度缺乏安全感",
            "arc_type": "威胁→布局→失败→疯狂→覆灭",
            "speech_habits": "语气温和但暗藏杀机，喜欢用反问句",
            "speech_examples": "你何必执迷不悟呢？/ 难道你还不明白吗？"
        }
    },
    "忠诚伙伴": {
        "label": "忠诚伙伴型配角",
        "role": "supporting",
        "template": {
            "personality": "义气深重，大大咧咧但关键时刻靠谱",
            "background": "与主角同甘共苦的兄弟/朋友",
            "surface_goal": "跟着主角混",
            "stage_goal": "变强，不让主角操心",
            "deep_obsession": "绝不做拖后腿的人",
            "arc_type": "弱小→成长→独当一面→生死兄弟",
            "speech_habits": "大大咧咧，口头禅多",
            "speech_examples": "兄弟，我挺你！/ 放心，交给我！"
        }
    },
    "神秘导师": {
        "label": "神秘导师型配角",
        "role": "supporting",
        "template": {
            "personality": "深不可测，偶尔指点，从不全力出手",
            "background": "来历成谜，似乎与某个大秘密有关",
            "surface_goal": "观察主角成长",
            "stage_goal": "在关键时刻推主角一把",
            "deep_obsession": "有一个未了的心愿，与主角命运相连",
            "arc_type": "神秘→指点→揭示身份→传承→离去",
            "speech_habits": "说话留半句，喜欢用隐喻",
            "speech_examples": "你还不明白吗？/ 时候到了，你自然会知道。"
        }
    },
    "红颜知己": {
        "label": "红颜知己型配角",
        "role": "supporting",
        "template": {
            "personality": "聪慧独立，有自己的追求",
            "background": "与主角因利益/误会结识，后成为重要伙伴",
            "surface_goal": "完成自己的使命",
            "stage_goal": "在主角身边找到自己的位置",
            "deep_obsession": "不想成为任何人的附属品",
            "arc_type": "对立→了解→并肩→信任→知己",
            "speech_habits": "言辞犀利但关心时很温柔",
            "speech_examples": "别自作多情。/ 你...小心点。"
        }
    }
}

PLOT_STRUCTURE_TEMPLATES = {
    "三幕式": {
        "label": "经典三幕式",
        "description": "开端(20%)→发展(60%)→结局(20%)",
        "structure": [
            {"phase": "开端", "range": "1-20%", "description": "建立世界观、主角困境、核心冲突"},
            {"phase": "发展", "range": "20-80%", "description": "冲突升级、盟友敌人出现、多次转折"},
            {"phase": "结局", "range": "80-100%", "description": "最终决战、真相揭露、新平衡建立"}
        ]
    },
    "起承转合": {
        "label": "起承转合式",
        "description": "起(15%)→承(35%)→转(35%)→合(15%)",
        "structure": [
            {"phase": "起", "range": "1-15%", "description": "引子+主角出场+核心矛盾浮现"},
            {"phase": "承", "range": "15-50%", "description": "矛盾发展+势力扩张+伏笔埋设"},
            {"phase": "转", "range": "50-85%", "description": "重大转折+认知颠覆+高潮迭起"},
            {"phase": "合", "range": "85-100%", "description": "终极对决+伏笔回收+新世界开启"}
        ]
    },
    "多线交织": {
        "label": "多线交织式",
        "description": "多条故事线并行推进，在关键节点交汇",
        "structure": [
            {"phase": "铺线", "range": "1-25%", "description": "多条故事线分别展开，建立各自节奏"},
            {"phase": "交织", "range": "25-60%", "description": "故事线开始交叉，角色跨线互动"},
            {"phase": "汇聚", "range": "60-85%", "description": "所有线索汇聚，真相逐渐浮出"},
            {"phase": "爆发", "range": "85-100%", "description": "多线同时爆发，终极对决+终极真相"}
        ]
    },
    "螺旋上升": {
        "label": "螺旋上升式",
        "description": "重复'困境→突破→更大困境'的循环，每次循环规模升级",
        "structure": [
            {"phase": "第一圈", "range": "1-25%", "description": "个人级困境→突破→发现更大世界"},
            {"phase": "第二圈", "range": "25-50%", "description": "组织级困境→突破→发现更大阴谋"},
            {"phase": "第三圈", "range": "50-75%", "description": "区域级困境→突破→发现终极真相"},
            {"phase": "终极圈", "range": "75-100%", "description": "世界级困境→终极突破→新秩序建立"}
        ]
    }
}

VOLUME_STRUCTURE_PRESETS = {
    "短篇(20章)": [
        {"volume_number": 1, "title": "崛起篇", "start_chapter": 1, "end_chapter": 10, "outline": "主角觉醒+初步崛起"},
        {"volume_number": 2, "title": "风云篇", "start_chapter": 11, "end_chapter": 20, "outline": "冲突升级+终极对决"}
    ],
    "中篇(50章)": [
        {"volume_number": 1, "title": "觉醒篇", "start_chapter": 1, "end_chapter": 15, "outline": "主角从低谷到觉醒"},
        {"volume_number": 2, "title": "崛起篇", "start_chapter": 16, "end_chapter": 30, "outline": "实力提升+势力扩张"},
        {"volume_number": 3, "title": "风云篇", "start_chapter": 31, "end_chapter": 40, "outline": "大冲突+重大转折"},
        {"volume_number": 4, "title": "巅峰篇", "start_chapter": 41, "end_chapter": 50, "outline": "终极对决+新世界"}
    ],
    "长篇(100章)": [
        {"volume_number": 1, "title": "初入江湖", "start_chapter": 1, "end_chapter": 20, "outline": "主角觉醒+初步崛起"},
        {"volume_number": 2, "title": "崭露头角", "start_chapter": 21, "end_chapter": 40, "outline": "实力提升+势力扩张"},
        {"volume_number": 3, "title": "风云际会", "start_chapter": 41, "end_chapter": 60, "outline": "大冲突+重大转折"},
        {"volume_number": 4, "title": "逆天改命", "start_chapter": 61, "end_chapter": 80, "outline": "终极挑战+真相揭露"},
        {"volume_number": 5, "title": "王者归来", "start_chapter": 81, "end_chapter": 100, "outline": "终极对决+新秩序"}
    ],
    "超长篇(200章)": [
        {"volume_number": 1, "title": "废柴崛起", "start_chapter": 1, "end_chapter": 30, "outline": "主角觉醒+逆袭"},
        {"volume_number": 2, "title": "宗门风云", "start_chapter": 31, "end_chapter": 60, "outline": "宗门争斗+实力飞升"},
        {"volume_number": 3, "title": "大陆争霸", "start_chapter": 61, "end_chapter": 90, "outline": "跨势力冲突+秘境探索"},
        {"volume_number": 4, "title": "域外天魔", "start_chapter": 91, "end_chapter": 120, "outline": "外敌入侵+联合抗敌"},
        {"volume_number": 5, "title": "天道之争", "start_chapter": 121, "end_chapter": 150, "outline": "天道法则+逆天改命"},
        {"volume_number": 6, "title": "诸天万界", "start_chapter": 151, "end_chapter": 180, "outline": "跨界征战+终极真相"},
        {"volume_number": 7, "title": "万古神帝", "start_chapter": 181, "end_chapter": 200, "outline": "终极对决+永恒传说"}
    ]
}

THRILL_DENSITY_PRESETS = {
    "密集爽文": {
        "label": "密集爽文节奏",
        "description": "每2-3章一个爽点，节奏极快",
        "thrill_interval": 2,
        "conflict_density": "high",
        "upgrade_speed": "fast",
        "prompt_modifiers": "节奏极快，每2章必须有一个爽点场景。冲突密集，不给读者喘息时间。升级速度要快，但每次升级必须有代价。"
    },
    "标准节奏": {
        "label": "标准网文节奏",
        "description": "每4-5章一个爽点，张弛有度",
        "thrill_interval": 4,
        "conflict_density": "medium",
        "upgrade_speed": "normal",
        "prompt_modifiers": "标准网文节奏，每4-5章一个爽点。张弛有度，紧张和舒缓交替。升级速度适中，每次突破要有充分的铺垫和代价。"
    },
    "慢热精品": {
        "label": "慢热精品节奏",
        "description": "每6-8章一个爽点，但每个爽点更震撼",
        "thrill_interval": 7,
        "conflict_density": "building",
        "upgrade_speed": "slow",
        "prompt_modifiers": "慢热型节奏，每7-8章一个大爽点，但铺垫充分，爆发更震撼。前期注重世界观和角色塑造，后期爽感集中爆发。升级要慢但每次都是质的飞跃。"
    }
}

QUALITY_THRESHOLD_PRESETS = {
    "宽松模式": {
        "label": "宽松模式",
        "description": "只拦截严重问题，生成速度快",
        "min_overall_score": 50,
        "min_coherence": 40,
        "min_consistency": 40,
        "auto_retry_threshold": 40,
        "enable_self_check": False
    },
    "标准模式": {
        "label": "标准模式",
        "description": "平衡质量和速度",
        "min_overall_score": 60,
        "min_coherence": 50,
        "min_consistency": 50,
        "auto_retry_threshold": 60,
        "enable_self_check": True
    },
    "严格模式": {
        "label": "严格模式",
        "description": "高质量优先，可能需要多次重试",
        "min_overall_score": 75,
        "min_coherence": 65,
        "min_consistency": 65,
        "auto_retry_threshold": 75,
        "enable_self_check": True
    }
}

EXPORT_FORMATS = {
    "txt": {"label": "纯文本TXT", "description": "每章一个文件或合并为单文件"},
    "markdown": {"label": "Markdown", "description": "带格式的Markdown文件，适合阅读和二次编辑"},
    "epub": {"label": "EPUB电子书", "description": "标准电子书格式，可在阅读器中打开"},
    "json": {"label": "JSON数据", "description": "结构化数据，包含所有元信息"}
}


def get_all_presets():
    """获取所有预设配置"""
    return {
        "genres": {k: {"label": k, "keywords": GENRE_KEYWORDS.get(k, []),
                        "thrills": v.get("爽点轮换", []),
                        "traps_count": len(v.get("常见毒点", []))}
                   for k, v in GENRE_RULES.items()},
        "world_settings": {k: {"label": v["label"], "template": v["template"],
                               "power_system": v["power_system"],
                               "key_elements": v["key_elements"]}
                          for k, v in WORLD_SETTING_TEMPLATES.items()},
        "writing_styles": {k: {"label": v["label"], "description": v["description"],
                               "features": v["features"]}
                          for k, v in WRITING_STYLE_PRESETS.items()},
        "character_templates": {k: {"label": v["label"], "role": v["role"],
                                    "template": v["template"]}
                                for k, v in CHARACTER_TEMPLATES.items()},
        "plot_structures": {k: {"label": v["label"], "description": v["description"],
                                "structure": v["structure"]}
                           for k, v in PLOT_STRUCTURE_TEMPLATES.items()},
        "volume_presets": {k: [{"volume_number": v["volume_number"], "title": v["title"],
                                "start_chapter": v["start_chapter"], "end_chapter": v["end_chapter"],
                                "outline": v["outline"]}
                               for v in vals]
                          for k, vals in VOLUME_STRUCTURE_PRESETS.items()},
        "thrill_density": {k: {"label": v["label"], "description": v["description"],
                               "thrill_interval": v["thrill_interval"],
                               "conflict_density": v["conflict_density"],
                               "upgrade_speed": v["upgrade_speed"]}
                          for k, v in THRILL_DENSITY_PRESETS.items()},
        "quality_thresholds": {k: {"label": v["label"], "description": v["description"],
                                   "min_overall_score": v["min_overall_score"],
                                   "min_coherence": v["min_coherence"],
                                   "min_consistency": v["min_consistency"]}
                              for k, v in QUALITY_THRESHOLD_PRESETS.items()},
        "export_formats": {k: {"label": v["label"], "description": v["description"]}
                          for k, v in EXPORT_FORMATS.items()},
        "scale_presets": _get_scale_presets()
    }


def _get_scale_presets():
    try:
        from web.api.services.novel_generator import SCALE_PRESETS
        return {k.value: v for k, v in SCALE_PRESETS.items()}
    except Exception as e:
        logger.warning(f"操作失败: {e}")
        return {}
