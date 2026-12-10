# ========================================================================
# 第七部分：多样化预设/模板系统
# 支持每个阶段的自定义和自动化
# ========================================================================

from ._genres import GENRE_RULES, GENRE_KEYWORDS
from web.api.services.observation_case_outline import build_observation_case_outline_preset
from web.api.services.observation_concept_cards import DEFAULT_OBSERVATION_CONCEPT_CARDS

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
    },
    "纪实": {
        "label": "现实人间纪实",
        "template": "现实人间，无超自然力量。市井、家庭、职场、婚恋、校园，皆是人性道场。上帝视角俯瞰众生，不评判不结论，只记录。男女对半，千人千面，混沌无善恶，万物必有双刃。",
        "power_system": "无",
        "key_elements": ["市井", "家庭", "职场", "婚恋", "校园", "人性原型", "生命周期", "双刃"]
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
    },
    "纪实白描": {
        "label": "纪实白描文体（正文）",
        "description": "生活化现实质感案例，普通人处境，无滤镜不文艺不讲理只记录",
        "features": ["生活化白描", "现实质感", "无滤镜", "不文艺", "不讲理", "只记录", "上帝视角"],
        "prompt_modifiers": "正文必须保持生活化现实质感，写普通人的处境、动作、关系和沉默。无滤镜，不文艺化，不讲理不说教，只记录不结论。用白描手法，细节真实具体，对话生活化。上帝视角俯瞰，不评判任何人。禁止抒情议论，禁止道德结论。没有来源支撑时，不把现实原型合成案例宣称为可核验真事。"
    },
    "万物拟人暗喻": {
        "label": "万物拟人暗喻文体（结尾）",
        "description": "无一字写人，万物拟人，冷感留白，暗讽混沌，升维收尾",
        "features": ["无一字写人", "万物拟人", "冷感留白", "暗讽混沌", "升维收尾"],
        "prompt_modifiers": "结尾段落必须无一字写人，用万物拟人暗喻收束。冷感留白，不点破不解释。暗讽混沌无善恶，升维到生命哲学层面。例如：写一片落叶、一盏路灯、一阵风，暗喻人性。禁止直接写人物动作心理，禁止抒情议论。"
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
    },
    "守心者": {
        "label": "守心者（纪实·沈砚原型）",
        "role": "protagonist",
        "template": {
            "personality": "看透黑暗不堕落，知世故而自持，冷眼旁观却不冷漠",
            "background": "历经人性混沌，目睹众人沉沦，自身始终守着一条线",
            "surface_goal": "在浊世中清醒地活",
            "stage_goal": "不成为自己曾鄙视的人",
            "deep_obsession": "终身遗憾——曾错过一个纯粹的人",
            "arc_type": "旁观→动摇→坚守→遗憾→清醒",
            "speech_habits": "话少，点到为止，偶有冷幽默",
            "speech_examples": "看明白了，也就这样。/ 谁都不是坏人，谁也都不干净。"
        }
    },
    "纵欲者": {
        "label": "纵欲者（纪实·陆驰原型）",
        "role": "supporting",
        "template": {
            "personality": "年少贫瘠压抑，成年暴发补偿，外表光鲜内心空洞",
            "background": "出身寒微，靠手段翻身，得世俗繁华后疯狂补偿年少的缺失",
            "surface_goal": "把年少没得到的全部拿回来",
            "stage_goal": "用资源买断温柔、掌控感、新鲜感",
            "deep_obsession": "治愈或报复年少的自己——永远填不满",
            "arc_type": "贫瘠→暴发→纵欲→空洞→孤独",
            "speech_habits": "语气张扬，喜用命令式，酒后话多",
            "speech_examples": "我以前吃过的苦，现在十倍还回来。/ 钱能解决的事都不叫事。"
        }
    },
    "纯白献祭者": {
        "label": "纯白献祭者（纪实·薇薇原型）",
        "role": "supporting",
        "template": {
            "personality": "人间极致纯粹，全盘信任，易碎，被消耗后终身封心",
            "background": "少年时毫无保留地付出真心，被辜负后定格在那一刻",
            "surface_goal": "把真心交给值得的人",
            "stage_goal": "守住那份纯粹不染浊",
            "deep_obsession": "少年那份纯白——成了终身解不开的结",
            "arc_type": "纯粹→全盘信任→被消耗→封心→定格",
            "speech_habits": "话轻且少，曾爱笑后来不再笑",
            "speech_examples": "我那时候真的信。/ 后来就不信了。"
        }
    },
    "黑化现实者": {
        "label": "黑化现实者（纪实·苏敛原型）",
        "role": "supporting",
        "template": {
            "personality": "曾赤诚被伤透，后温柔有度、利己自保、通透寒凉",
            "background": "年少也曾真心，被辜负后学会算计，如今不再赌真心",
            "surface_goal": "体面地活着，不被任何人拖累",
            "stage_goal": "把感情的价码算清楚，不再吃亏",
            "deep_obsession": "绝不重蹈赤诚的覆辙——哪怕代价是孤独",
            "arc_type": "赤诚→被伤→觉醒→利己→寒凉",
            "speech_habits": "语气温柔但话里有话，从不说满",
            "speech_examples": "我对你好，是因为值得。/ 别误会，我只是习惯了。"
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
    },
    "七卷编年": {
        "label": "七卷编年式（纪实）",
        "description": "按人生全周期分七卷，每卷独立主题，上帝视角俯瞰众生",
        "structure": [
            {"phase": "卷一·稚隅", "range": "6-12岁", "description": "人性本源：自私攀比占有嫉妒排他的原型萌芽"},
            {"phase": "卷二·青碎", "range": "13-18岁", "description": "纯白崩塌期：最真诚最易碎最不可逆变形"},
            {"phase": "卷三·歧路", "range": "18-22岁", "description": "人性彻底分流：守纯良/学现实/走捷径"},
            {"phase": "卷四·入浊", "range": "22-26岁", "description": "入世见众生：天真死亡，看懂交易与价码"},
            {"phase": "卷五·偿荒", "range": "26-35岁", "description": "人生补偿期：年少贫瘠成年反噬式补偿"},
            {"phase": "卷六·钝锋", "range": "35-60岁", "description": "代价兑现期：所有选择的对价现世兑现"},
            {"phase": "卷七·归寂", "range": "60岁至终老", "description": "万物归零：众生皆刃众生皆憾"}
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
    ],
    "纪实七卷本": [
        {"volume_number": 1, "title": "稚隅", "start_chapter": 1, "end_chapter": 10, "outline": "6-12岁·人性本源",
         "core_positioning": "没有坏孩子，只有天生自私、攀比、占有、嫉妒、排他的人性原型。善恶未成型，混沌已扎根。",
         "story_types": "孩童攀比、小团体排挤、隐性心机；争抢、嫉妒、讨好型人格萌芽；童年缺爱/溺爱导致的性格底色定型",
         "volume_theme": "所有人性黑暗，从幼年早已预埋种子。"},
        {"volume_number": 2, "title": "青碎", "start_chapter": 11, "end_chapter": 20, "outline": "13-18岁·纯白崩塌期",
         "core_positioning": "人生最干净、最真诚、最无杂质的年纪，也是最容易被辜负、最容易碎、一生不可逆变形的年纪。",
         "story_types": "女生纯白付出、全盘信任、被消耗后终身封心；男生年少无知、肆意辜负、后知后觉终身愧疚；青春双向真心、双向遗憾、双向破碎；早熟利己少年掠夺青涩真心",
         "volume_theme": "少年赤诚最廉价，也最珍贵。青春的裂痕，会带一辈子。"},
        {"volume_number": 3, "title": "歧路", "start_chapter": 21, "end_chapter": 30, "outline": "18-22岁·人性彻底分流",
         "core_positioning": "大学、青年前期，人生第一次阶层、三观、人格彻底分叉。有人守纯良，有人学现实，有人开始走捷径。",
         "story_types": "男生：自卑、虚荣、浮躁、内卷、躺平、价值观偏移；女生：恋爱脑觉醒、开始慕利、开始自保、不再赌真心；同龄人之间的隐形阶层差距、心态差距",
         "volume_theme": "人生后半程的善恶与取舍，在这里悄悄定局。"},
        {"volume_number": 4, "title": "入浊", "start_chapter": 31, "end_chapter": 40, "outline": "22-26岁·入世见众生",
         "core_positioning": "踏入社会，天真彻底死亡。看懂交易、看懂资源、看懂温柔有价、看懂真心无用。",
         "story_types": "男性：有钱即选择权、青春掠夺、新鲜感利己；女性：受过伤不再共苦、温柔商业化、择优而栖；婚恋真相、阶层差距、青春买卖、世俗枷锁；老实人被辜负、利己者享红利",
         "volume_theme": "社会不教人变坏，只是让人露出本来的混沌。"},
        {"volume_number": 5, "title": "偿荒", "start_chapter": 41, "end_chapter": 50, "outline": "26-35岁·人生补偿期",
         "core_positioning": "全书最黑暗、最核心、最真实的一卷。年少所有贫瘠、自卑、缺爱、没钱、没选择权，成年全部反噬式补偿。",
         "story_types": "男性暴富补偿：奢靡、温柔买断、掌控欲爆发、内心空洞；女性成熟补偿：不再吃苦、极致现实、情绪利己、拒绝清贫；真心者终身遗憾、利己者短期圆满；完整人性闭环：受害者变加害者",
         "volume_theme": "人成年后的所有极端，都是在治愈或报复年少的自己。"},
        {"volume_number": 6, "title": "钝锋", "start_chapter": 51, "end_chapter": 60, "outline": "35-60岁·代价兑现期",
         "core_positioning": "人到中年，所有选择的对价全部现世兑现。利刃磨钝、欲望退烧、浮华见底、好坏终有报。",
         "story_types": "年少纵欲者：中年孤独、无真心、空有财富；年少算计者：一生权衡、从未热烈活过；年少真诚者：安稳但满是遗憾；男女晚年双向的空寂与悔恨",
         "volume_theme": "人生没有输赢，只有「得失对应」。"},
        {"volume_number": 7, "title": "归寂", "start_chapter": 61, "end_chapter": 70, "outline": "60岁至终老·万物归零",
         "core_positioning": "所有虚荣、欲望、算计、补偿、爱恨，尽数归尘。上帝视角终极回望：众生皆刃，众生皆憾。",
         "story_types": "各式老人晚年独白、一生复盘；平凡者、成功者、纵欲者、守心者、现实者的终局对照",
         "volume_theme": "人间无满分，万物皆双刃，众生尽混沌。"}
    ],
    "持刃观生观察录(210篇)": [
        {"volume_number": 1, "title": "稚隅", "start_chapter": 1, "end_chapter": 30, "outline": "6-12岁·行为初形期",
         "core_positioning": "本能、占有、模仿、排斥尚未被社会语言完全修饰，童年里最早显形的是注意力争夺和安全感排序。",
         "story_types": "孩童攀比、小团体排挤、偏爱与忽视、误会与解释权缺失、讨好和说谎的萌芽",
         "volume_theme": "童年不是平等竞争的乐园，而是人性原型第一次露出边缘。"},
        {"volume_number": 2, "title": "青碎", "start_chapter": 31, "end_chapter": 60, "outline": "13-18岁·情感初裂期",
         "core_positioning": "纯真、投入、误判、破裂集中发生，少年人的真心常常在还不会表达时就被消耗。",
         "story_types": "初恋误判、冷处理、消失式告别、被敷衍的纪念日、朋友规训认真者、爱过却未被承认",
         "volume_theme": "青春的裂痕经常没有戏剧化结尾，只是在某个下午安静形成。"},
        {"volume_number": 3, "title": "歧路", "start_chapter": 61, "end_chapter": 90, "outline": "18-22岁·分流期",
         "core_positioning": "学校与社会的边界打开，同龄人第一次明显分层，理想、人脉、条件和机会开始重排关系。",
         "story_types": "同学陌生化、赚钱与迷茫、未来规划差异、关系工具化萌芽、提前进入社会与仍未毕业的错位",
         "volume_theme": "青年期的分开通常没有告别，只是未来不再重合。"},
        {"volume_number": 4, "title": "入浊", "start_chapter": 91, "end_chapter": 120, "outline": "22-26岁·现实接入期",
         "core_positioning": "第一份工作、城市房租、工资、条件和稳定性进入关系内部，天真开始向现实缴税。",
         "story_types": "工作压过浪漫、感情成本化、择偶条件显形、低价值关系被拒绝、社交工具化、城市改变人",
         "volume_theme": "成年世界不是突然变坏，而是开始要求每个人为选择标价。"},
        {"volume_number": 5, "title": "偿荒", "start_chapter": 121, "end_chapter": 150, "outline": "26-35岁·补偿期",
         "core_positioning": "年少缺失在成年后反弹，金钱、选择权、安全感、欲望和空虚共同放大人的复杂性。",
         "story_types": "暴富补偿、成熟后拒绝将就、旧关系清理、情绪消费、信任变贵、快乐变短、成功后的不稳定",
         "volume_theme": "人成年后的很多极端，都是在治愈或报复年少的自己。"},
        {"volume_number": 6, "title": "钝锋", "start_chapter": 151, "end_chapter": 180, "outline": "35-60岁·稳定收敛期",
         "core_positioning": "锋利欲望逐渐变钝，家庭、身体、责任、财务和旧选择开始集中显现代价。",
         "story_types": "中年收缩、婚姻惯性、事业天花板、亲子投射、健康警讯、旧情回望、得失对应",
         "volume_theme": "中年不是答案出现，而是早年选择开始变成生活本身。"},
        {"volume_number": 7, "title": "归寂", "start_chapter": 181, "end_chapter": 210, "outline": "60岁以上·终局期",
         "core_positioning": "欲望、虚荣、爱恨和算计退潮，晚年的回望不负责给人生打分，只呈现清算后的空处。",
         "story_types": "老人独白、家庭疏离、旧物回声、成败失重、悔恨与释然、无人继承的秘密、临终前的沉默",
         "volume_theme": "人间无满分，万物皆双刃，最后留下的常常不是输赢。"}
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
    },
    "纪实舒缓": {
        "label": "纪实舒缓节奏",
        "description": "案例铺陈→冲突浮现→人性显形→留白，节奏舒缓",
        "thrill_interval": 0,
        "conflict_density": "building",
        "upgrade_speed": "slow",
        "prompt_modifiers": "纪实模式不按商业连载刺激点轮换，按案例铺陈→冲突浮现→人性显形→卷主旨回响→万物拟人暗喻结尾推进。节奏舒缓，案例之间留呼吸感。重点追求人性共鸣、观察余味与克制留白。"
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
    },
    "纪实严格": {
        "label": "纪实严格模式",
        "description": "纪实模式专用，重点拦截文艺化、说教、AI痕迹词、结尾未拟人暗喻",
        "min_overall_score": 70,
        "min_coherence": 60,
        "min_consistency": 60,
        "auto_retry_threshold": 70,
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
                                "outline": v["outline"],
                                "core_positioning": v.get("core_positioning", ""),
                                "story_types": v.get("story_types", ""),
                                "volume_theme": v.get("volume_theme", "")}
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
        "scale_presets": _get_scale_presets(),
        "observation_case_outlines": build_observation_case_outline_preset(),
        "observation_concept_cards": DEFAULT_OBSERVATION_CONCEPT_CARDS,
    }


def _get_scale_presets():
    try:
        from web.api.services.novel_generator import SCALE_PRESETS
        return {k.value: v for k, v in SCALE_PRESETS.items()}
    except Exception as e:
        logger.warning(f"操作失败: {e}")
        return {}
