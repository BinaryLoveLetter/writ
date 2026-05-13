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
