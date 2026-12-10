"""《持刃观生》观察录 210 篇案例结构预设。"""

from __future__ import annotations

from typing import Any
from uuid import uuid4


OBSERVATION_CASE_VOLUME_META: list[dict[str, Any]] = [
    {"volume_number": 1, "volume_title": "稚隅", "age_range": "6-12岁", "stage": "行为初形期", "core_mood": "本能、占有、模仿、排斥"},
    {"volume_number": 2, "volume_title": "青碎", "age_range": "13-18岁", "stage": "情感初裂期", "core_mood": "纯真、投入、误判、破裂"},
    {"volume_number": 3, "volume_title": "歧路", "age_range": "18-22岁", "stage": "分流期", "core_mood": "选择、分层、现实觉醒"},
    {"volume_number": 4, "volume_title": "入浊", "age_range": "22-26岁", "stage": "现实接入期", "core_mood": "交换、规则、现实反馈"},
    {"volume_number": 5, "volume_title": "偿荒", "age_range": "26-35岁", "stage": "补偿期", "core_mood": "反弹、弥补、极化"},
    {"volume_number": 6, "volume_title": "钝锋", "age_range": "35-60岁", "stage": "稳定收敛期", "core_mood": "收缩、稳定、代价显现"},
    {"volume_number": 7, "volume_title": "归寂", "age_range": "60岁以上", "stage": "终局期", "core_mood": "回望、清算、空性"},
]


OBSERVATION_CASE_TITLES: dict[int, list[str]] = {
    1: [
        "抢走橡皮的那一刻没人觉得自己错了",
        "被排除在小圈子之外的那个下午",
        "老师说“你要懂事一点”",
        "他说她很烦，其实只是不会说话",
        "第一次被比较：谁更乖",
        "偷拿零食的人没有道歉",
        "被冤枉之后没有解释的孩子",
        "“我不跟你玩了”的真正杀伤力",
        "被偏爱的那个永远不觉得是偏爱",
        "家长会之后性格开始改变",
        "谁先哭谁赢",
        "安静孩子被遗忘的方式",
        "打架之后没人记得原因",
        "分享其实是一种训练",
        "被老师记住的坏孩子",
        "小团体形成的隐形规则",
        "谁先被夸谁更重要",
        "第一次意识到“我不重要”",
        "表现好只是为了被留下",
        "不合群不是选择",
        "被误会成懂事的孩子",
        "偷偷羡慕别人家庭",
        "谁更听话谁更安全",
        "没有解释权的童年",
        "被忽视比被骂更长久",
        "第一次说谎不是恶意",
        "输掉游戏后的沉默",
        "被选择留下的那个瞬间",
        "争夺注意力是一种本能",
        "童年没有平等竞争",
    ],
    2: [
        "她以为那是爱情",
        "他没说分手，只是消失了",
        "第一次认真喜欢一个人",
        "被忽视的聊天记录",
        "三天没回消息之后",
        "以为会一直在一起",
        "“我只是忙”这句话的含义",
        "写过最认真的一封信",
        "她哭的时候他在打游戏",
        "他以为她不会走",
        "误把温柔当承诺",
        "第一次删好友",
        "那年夏天没有告别",
        "说好一起努力的人走散了",
        "她后来再也不主动了",
        "他第一次后悔但没用",
        "喜欢变成沉默的过程",
        "谁先认真谁输",
        "被敷衍的生日",
        "一句“随便你”结束所有",
        "不敢再发第二条消息",
        "误会没有解释",
        "青春里的冷处理",
        "她记得所有细节",
        "他忘得很快",
        "最后一次见面没有说话",
        "朋友圈成为唯一联系",
        "朋友说“你太认真了”",
        "爱过但没被承认",
        "青春结束得很安静",
    ],
    3: [
        "同学之间开始变陌生",
        "有人开始赚钱有人开始迷茫",
        "第一次意识到差距",
        "关系变得有目的性",
        "谁开始规划未来谁还在玩",
        "被现实筛掉的人",
        "朋友变成联系人",
        "她开始看条件",
        "他开始看机会",
        "不再谈理想",
        "谁先清醒谁先改变",
        "学校之外的世界",
        "有人开始沉默",
        "有人开始加速",
        "第一次觉得努力不够",
        "选择比努力更重要的时刻",
        "群体开始分裂",
        "不再一起回家",
        "话题变了",
        "人变了但没说",
        "有人提前进入社会",
        "有人还没毕业",
        "谁开始算账谁开始吃亏",
        "关系自然结束",
        "不再解释自己",
        "各自走各自的路",
        "未来不再重合",
        "同一个班不同世界",
        "没有告别的分开",
        "青年期正式结束",
    ],
    4: [
        "第一份工作决定了很多事",
        "有人开始谈条件",
        "有人开始谈未来",
        "感情变成成本",
        "谁更主动谁更吃亏",
        "工资决定态度",
        "没有时间浪漫",
        "选择开始现实化",
        "谁先妥协谁留下",
        "被筛选的过程",
        "她开始拒绝低价值关系",
        "他开始权衡投入",
        "工作压过一切",
        "没人再听解释",
        "真心不再重要",
        "合适比喜欢更重要",
        "分手变得很简单",
        "城市改变人",
        "房租比爱情重要",
        "谁更稳定谁更有价值",
        "社交变工具化",
        "关系进入计算模式",
        "没有纯粹选择",
        "情绪变成负担",
        "人开始现实",
        "以前的人消失",
        "新规则出现",
        "没有人再等待",
        "成年世界开启",
        "幻想结束",
    ],
    5: [
        "有钱之后开始改变生活方式",
        "他开始补偿过去",
        "她不再将就",
        "选择变多之后",
        "旧关系被清理",
        "情绪消费开始出现",
        "不再忍耐",
        "价值感重新排序",
        "年轻时缺的东西都在补",
        "感情变得快速",
        "安全感成为核心",
        "有人开始挑剔",
        "有人开始放纵",
        "关系重新定义",
        "谁更主动谁更被动",
        "过去影响现在",
        "补偿不一定健康",
        "选择权扩大之后",
        "人变复杂",
        "情绪更极端",
        "信任变贵",
        "快乐变短",
        "欲望上升",
        "空虚开始出现",
        "关系开始筛选",
        "成功并不稳定",
        "人开始回看过去",
        "有人后悔",
        "有人加速",
        "平衡被打破",
    ],
    6: [
        "他开始不再解释自己为什么累",
        "婚姻里最先消失的是语气",
        "孩子长大以后家里忽然安静",
        "中年人的朋友变成偶尔点赞",
        "体检报告改变了一家人的说话方式",
        "她终于承认自己也会羡慕",
        "房贷还完那天没有想象中轻松",
        "他把年轻时的话收了回去",
        "夫妻之间只剩下安排",
        "被孩子嫌弃的那个晚上",
        "升不上去之后人开始变钝",
        "谁先认命谁先稳定",
        "旧同学聚会变成成绩单",
        "他不再相信重新开始",
        "她学会把委屈说得很短",
        "父母老去之后身份反过来了",
        "中年人的沉默不是成熟",
        "那些没选的路开始回头看人",
        "热烈的人也会变得省电",
        "家庭责任把锋利磨平",
        "他开始害怕被需要",
        "她开始害怕不被需要",
        "真正的孤独出现在热闹之后",
        "谁都没有赢只是都在撑",
        "钱够用以后问题没有消失",
        "身体开始替人生提醒",
        "旧爱出现时已经没有力气",
        "稳定也是一种慢性代价",
        "人到中年开始减少愿望",
        "锋利的东西终于钝了",
    ],
    7: [
        "他终于不再想证明什么",
        "老人反复讲同一个下午",
        "孩子们都很忙",
        "病房里的话越来越少",
        "她把旧照片放回抽屉",
        "一生最在意的事没人再问",
        "成功的人也开始失重",
        "失败的人也不再解释",
        "老屋卖掉以后记忆没有地方放",
        "他开始忘记自己恨过谁",
        "她最后一次提起那个名字",
        "饭桌上少了一个位置",
        "晚年最怕的不是穷",
        "被照顾的人开始学会客气",
        "有些道歉来得太晚",
        "他终于承认自己也孤单",
        "她把遗憾说成没事",
        "儿女孝顺但不懂",
        "老人院里的体面",
        "一生算计最后算不清",
        "年轻时的选择坐在床边",
        "他开始和自己和解",
        "她没有等来答案",
        "最后的朋友越来越少",
        "死亡先从日常里出现",
        "没人继承的秘密",
        "他走之前还在找钥匙",
        "她把灯留到天亮",
        "人间最后只剩小事",
        "万物归寂",
    ],
}


def build_observation_case_outline_preset() -> list[dict[str, Any]]:
    """构建可直接写入 chapter_outlines 的 210 篇结构。"""
    outlines: list[dict[str, Any]] = []
    for meta in OBSERVATION_CASE_VOLUME_META:
        volume_number = int(meta["volume_number"])
        titles = OBSERVATION_CASE_TITLES[volume_number]
        for index, title in enumerate(titles, start=1):
            chapter_number = (volume_number - 1) * 30 + index
            outlines.append(
                {
                    "chapter_number": chapter_number,
                    "title": title,
                    "outline": _outline_text(meta, index, title),
                    "volume_number": volume_number,
                    "volume_title": meta["volume_title"],
                    "case_number_in_volume": index,
                    "age_range": meta["age_range"],
                    "stage": meta["stage"],
                    "core_mood": meta["core_mood"],
                    "word_count_target": 3000,
                }
            )
    return outlines


def observation_case_outline_markdown() -> str:
    """返回 Markdown 版目录，便于复制、存档或人工校对。"""
    lines = ["# 《持刃观生》观察录 210 篇案例目录", ""]
    for meta in OBSERVATION_CASE_VOLUME_META:
        volume_number = int(meta["volume_number"])
        lines.extend(
            [
                f"## 卷{volume_number}｜{meta['volume_title']}（{meta['age_range']}）{meta['stage']}",
                f"核心气质：{meta['core_mood']}",
                "",
            ]
        )
        for index, title in enumerate(OBSERVATION_CASE_TITLES[volume_number], start=1):
            chapter_number = (volume_number - 1) * 30 + index
            lines.append(f"{chapter_number}. {title}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


async def apply_observation_case_outlines_to_novel(
    novel_id: str,
    *,
    replace_existing: bool = False,
) -> dict[str, Any]:
    """把 210 篇观察录结构写入现有小说的 chapter_outlines。"""
    from web.database import async_execute_query, async_fetch_one

    novel = await async_fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    inserted = 0
    updated = 0
    skipped = 0
    for item in build_observation_case_outline_preset():
        existing = await async_fetch_one(
            "SELECT id FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
            (novel_id, item["chapter_number"]),
        )
        if existing and replace_existing:
            await async_execute_query(
                "UPDATE chapter_outlines SET title = ?, outline = ?, word_count_target = ? WHERE id = ?",
                (item["title"], item["outline"], item["word_count_target"], existing["id"]),
            )
            updated += 1
        elif existing:
            skipped += 1
        else:
            await async_execute_query(
                """INSERT INTO chapter_outlines
                   (id, novel_id, chapter_number, title, outline, word_count_target)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    str(uuid4()),
                    novel_id,
                    item["chapter_number"],
                    item["title"],
                    item["outline"],
                    item["word_count_target"],
                ),
            )
            inserted += 1

    return {
        "novel_id": novel_id,
        "total": 210,
        "inserted": inserted,
        "updated": updated,
        "skipped": skipped,
        "replace_existing": replace_existing,
    }


def _outline_text(meta: dict[str, Any], case_number: int, title: str) -> str:
    return (
        f"卷名：{meta['volume_title']}；年龄段：{meta['age_range']}；阶段：{meta['stage']}。\n"
        f"本篇标题：{title}。\n"
        f"观察方向：围绕“{title}”写一个普通人现实质感案例，呈现{meta['core_mood']}中的一个细小切面。\n"
        "写法要求：生活化白描，先场景后判断；用动作、物件、对话、沉默承载观察；不说教，不编真实来源，不把合成案例宣称为可核验真事。\n"
        f"结构建议：场景切入→关系或处境浮现→关键细节显形→人物没有说出口的部分→克制留白。卷内序号：{case_number}/30。"
    )
