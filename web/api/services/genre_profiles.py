GENRE_PROFILES = {
    "玄幻": {
        "name": "玄幻",
        "pacing_pattern": "3章一小爽，10章一大爽",
        "cool_point_types": ["突破", "碾压", "打脸", "夺宝", "越级挑战", "实力暴涨", "一剑斩杀"],
        "hook_types": ["新敌人", "神秘传承", "危机降临", "宝物现世", "势力冲突", "远古秘境"],
        "style_guide": "大气磅礴，侧重战斗与修炼细节描写，动作场面要有画面感",
        "vocabulary": ["灵气", "功法", "境界", "丹药", "法宝", "灵石", "宗门", "长老", "秘境", "传承", "天劫", "道心"],
        "taboo": ["避免现代科技词汇", "避免过于日常的对话", "避免西方奇幻元素"],
        "chapter_rhythm": {"small_climax": 3, "big_climax": 10, "rest_chapter": 2},
        "opening_template": "主角出身低微但暗藏天赋，通过意外获得传承/宝物开启修炼之路",
        "conflict_pattern": "个人恩怨→宗门之争→域界大战→天道对决"
    },
    "仙侠": {
        "name": "仙侠",
        "pacing_pattern": "5章一悟道，15章一渡劫",
        "cool_point_types": ["飞升", "悟道", "斩妖", "渡劫", "得道", "仙缘", "破境"],
        "hook_types": ["天劫将至", "仙缘降临", "妖魔现世", "道心考验", "前世因果"],
        "style_guide": "飘逸出尘，融入古风词汇，描写要有诗意和禅意",
        "vocabulary": ["道法", "飞剑", "仙器", "渡劫", "灵根", "仙缘", "道心", "天劫", "飞升", "元婴", "化神", "大乘"],
        "taboo": ["避免现代口语", "避免过于世俗的描写", "避免粗俗对话"],
        "chapter_rhythm": {"small_climax": 5, "big_climax": 15, "rest_chapter": 3},
        "opening_template": "主角机缘巧合踏入修仙之路，在求道中历经磨难",
        "conflict_pattern": "入门考验→宗门历练→域外天魔→飞升天劫"
    },
    "都市": {
        "name": "都市爽文",
        "pacing_pattern": "2章一打脸，5章一逆袭",
        "cool_point_types": ["打脸", "装逼", "暴富", "逆袭", "身份揭露", "实力碾压", "人脉碾压"],
        "hook_types": ["新对手挑衅", "身份即将暴露", "危机降临", "贵人出现", "真相大白"],
        "style_guide": "生活化词汇，夸张修辞，节奏明快，对话要有代入感",
        "vocabulary": ["公司", "总裁", "合同", "项目", "投资", "身价", "人脉", "背景", "势力", "关系"],
        "taboo": ["避免过于文艺的描写", "避免冗长的心理独白", "避免慢节奏"],
        "chapter_rhythm": {"small_climax": 2, "big_climax": 5, "rest_chapter": 1},
        "opening_template": "主角遭遇低谷/被轻视，通过重生/系统/金手指获得逆袭机会",
        "conflict_pattern": "个人羞辱→商业竞争→势力对抗→终极对决"
    },
    "穿越": {
        "name": "穿越",
        "pacing_pattern": "3章一先知优势，8章一大逆转",
        "cool_point_types": ["先知碾压", "科技碾压", "历史改写", "以少胜多", "预言成真"],
        "hook_types": ["历史转折点", "身份危机", "蝴蝶效应", "敌人阴谋", "新发现"],
        "style_guide": "轻松幽默或正经历史，要有现代思维与古代环境的碰撞感",
        "vocabulary": ["穿越", "金手指", "先知", "改写", "历史", "朝代", "皇帝", "大臣", "战争", "变革"],
        "taboo": ["避免过度现代口语破坏沉浸感", "避免历史常识错误"],
        "chapter_rhythm": {"small_climax": 3, "big_climax": 8, "rest_chapter": 2},
        "opening_template": "主角穿越到古代/异世界，利用现代知识或先知优势开创新局面",
        "conflict_pattern": "适应新身份→小试牛刀→改变历史→终极抉择"
    },
    "游戏": {
        "name": "游戏",
        "pacing_pattern": "2章一升级，7章一副本",
        "cool_point_types": ["爆装备", "首杀", "排行第一", "技能觉醒", "副本通关", "PK碾压"],
        "hook_types": ["新副本开启", "稀有怪物", "PK挑战", "排行榜变动", "隐藏任务"],
        "style_guide": "数据流或沉浸式，游戏机制描写要清晰，战斗要有策略感",
        "vocabulary": ["等级", "技能", "装备", "副本", "PK", "公会", "排行", "BOSS", "掉落", "经验值", "属性"],
        "taboo": ["避免数据过于枯燥", "避免脱离游戏逻辑", "避免NPC行为不合理"],
        "chapter_rhythm": {"small_climax": 2, "big_climax": 7, "rest_chapter": 1},
        "opening_template": "主角进入游戏世界，凭借独特天赋/隐藏职业/前世记忆开始征程",
        "conflict_pattern": "新手崛起→公会竞争→跨服大战→终极BOSS"
    },
    "科幻": {
        "name": "科幻",
        "pacing_pattern": "4章一发现，12章一突破",
        "cool_point_types": ["科技突破", "文明接触", "宇宙奇观", "基因进化", "AI觉醒"],
        "hook_types": ["未知信号", "异变发生", "文明危机", "科技瓶颈", "宇宙奥秘"],
        "style_guide": "硬核数据或宏大叙事，科技描写要有逻辑基础，世界观要自洽",
        "vocabulary": ["量子", "星舰", "AI", "基因", "虫洞", "暗物质", "超光速", "文明", "进化", "意识"],
        "taboo": ["避免科技设定自相矛盾", "避免魔法元素", "避免过度拟人化AI"],
        "chapter_rhythm": {"small_climax": 4, "big_climax": 12, "rest_chapter": 2},
        "opening_template": "主角在星际时代/末日世界/AI社会中，面对前所未有的挑战",
        "conflict_pattern": "个人发现→团队危机→文明冲突→宇宙真相"
    },
    "悬疑": {
        "name": "悬疑",
        "pacing_pattern": "每章一个线索，5章一反转",
        "cool_point_types": ["真相揭露", "反转", "推理成功", "陷阱识破", "伏笔回收"],
        "hook_types": ["新线索", "嫌疑人出现", "矛盾发现", "危险逼近", "真相碎片"],
        "style_guide": "严谨逻辑，伏笔密集，每句话都可能是线索，氛围要紧张",
        "vocabulary": ["线索", "嫌疑人", "证据", "真相", "推理", "动机", "不在场证明", "密室", "诡计"],
        "taboo": ["避免逻辑漏洞", "避免巧合过多", "避免主角开挂式推理"],
        "chapter_rhythm": {"small_climax": 1, "big_climax": 5, "rest_chapter": 0},
        "opening_template": "一个看似平常的事件背后隐藏着不为人知的秘密",
        "conflict_pattern": "发现异常→收集线索→推理假设→真相揭露"
    },
    "历史": {
        "name": "历史",
        "pacing_pattern": "3章一权谋，10章一战争",
        "cool_point_types": ["以少胜多", "逆转乾坤", "智谋碾压", "人心收服", "大势所趋"],
        "hook_types": ["朝堂暗流", "战争将至", "联盟破裂", "暗杀阴谋", "民心向背"],
        "style_guide": "考据严谨，古风语言，权谋描写要环环相扣",
        "vocabulary": ["朝堂", "权谋", "兵法", "民心", "天命", "圣旨", "将军", "谋士", "联盟", "叛乱"],
        "taboo": ["避免历史常识错误", "避免过于现代的思维", "避免轻浮的对话"],
        "chapter_rhythm": {"small_climax": 3, "big_climax": 10, "rest_chapter": 2},
        "opening_template": "乱世之中，主角凭借智谋和勇气在权力漩涡中崛起",
        "conflict_pattern": "入局→布局→破局→定天下"
    },
    "末世": {
        "name": "末世",
        "pacing_pattern": "2章一危机，6章一变异",
        "cool_point_types": ["变异进化", "基地建设", "资源争夺", "丧尸碾压", "幸存者救援"],
        "hook_types": ["新变异体", "资源告急", "幸存者求救", "势力冲突", "变异前兆"],
        "style_guide": "紧张压抑，生存感强烈，资源描写要具体，危机要紧迫",
        "vocabulary": ["变异", "丧尸", "基地", "物资", "幸存者", "进化", "感染", "避难所", "辐射", "异变"],
        "taboo": ["避免主角过于轻松", "避免资源无限", "避免危机感缺失"],
        "chapter_rhythm": {"small_climax": 2, "big_climax": 6, "rest_chapter": 1},
        "opening_template": "末日降临，主角在混乱中觉醒特殊能力，开始求生之路",
        "conflict_pattern": "个人求生→团队组建→基地建设→文明重建"
    },
    "系统流": {
        "name": "系统流",
        "pacing_pattern": "1章一任务，5章一大奖励",
        "cool_point_types": ["任务完成", "奖励领取", "技能解锁", "等级提升", "系统升级"],
        "hook_types": ["新任务发布", "限时挑战", "系统升级", "隐藏任务", "排行榜更新"],
        "style_guide": "节奏明快，系统提示要有格式感，奖励描写要有满足感",
        "vocabulary": ["系统", "任务", "奖励", "积分", "等级", "技能", "商城", "抽奖", "成就", "称号"],
        "taboo": ["避免系统逻辑矛盾", "避免奖励过于随意", "避免任务无意义"],
        "chapter_rhythm": {"small_climax": 1, "big_climax": 5, "rest_chapter": 1},
        "opening_template": "主角获得神秘系统，通过完成任务不断变强",
        "conflict_pattern": "新手任务→进阶挑战→系统对决→终极真相"
    },
    "纪实": {
        "name": "纪实",
        "pacing_pattern": "案例铺陈→冲突→留白，不按爽点轮换",
        "cool_point_types": ["共鸣点", "刺痛点", "留白点", "对照点", "闭环点"],
        "hook_types": ["人性暴露瞬间", "命运转折", "对照案例切入", "卷主旨回响", "混沌显形"],
        "style_guide": "百分百生活化真实案例，无滤镜不文艺不讲理只记录，上帝视角不评判",
        "vocabulary": ["市井", "日常", "选择", "代价", "人性", "混沌", "双刃", "众生", "留白", "闭环"],
        "taboo": ["避免文艺化修辞", "避免说教式结论", "避免AI痕迹词", "避免结尾未拟人暗喻", "避免案例同质化"],
        "chapter_rhythm": {"small_climax": 0, "big_climax": 0, "rest_chapter": 1},
        "opening_template": "一个普通人在某个普通时刻做出了一个普通选择，而这个选择暴露了人性的某个原型",
        "conflict_pattern": "案例铺陈→冲突浮现→人性显形→卷主旨回响→万物拟人暗喻结尾"
    }
}


def get_genre_profile(genre: str) -> dict:
    if genre in GENRE_PROFILES:
        return GENRE_PROFILES[genre]
    for key, profile in GENRE_PROFILES.items():
        if genre in key or key in genre:
            return profile
    return GENRE_PROFILES.get("玄幻", {})


def get_genre_cool_point_keywords(genre: str) -> list:
    profile = get_genre_profile(genre)
    return profile.get("cool_point_types", [])


def get_genre_hook_keywords(genre: str) -> list:
    profile = get_genre_profile(genre)
    return profile.get("hook_types", [])


def get_genre_style_guide(genre: str) -> str:
    profile = get_genre_profile(genre)
    return profile.get("style_guide", "")


def get_genre_vocabulary(genre: str) -> list:
    profile = get_genre_profile(genre)
    return profile.get("vocabulary", [])


def get_genre_rhythm(genre: str) -> dict:
    profile = get_genre_profile(genre)
    return profile.get("chapter_rhythm", {"small_climax": 3, "big_climax": 10, "rest_chapter": 2})
