"""
示例数据生成器
功能：预置3部示例小说，包含角色、章节大纲等完整数据
"""
import uuid
import logging

logger = logging.getLogger(__name__)
from datetime import datetime


def generate_example_novels():
    """生成示例小说数据"""
    
    examples = [
        {
            "id": str(uuid.uuid4()),
            "title": "斗罗大陆之暗黑觉醒",
            "author": "AI助手",
            "genre": "玄幻",
            "description": "穿越到斗罗大陆，觉醒前所未有的暗黑武魂。当光明与黑暗交织，命运的齿轮开始转动...",
            "created_at": datetime.now().isoformat(),
            "characters": [
                {
                    "name": "林暗",
                    "role": "主角",
                    "description": "穿越者，觉醒暗黑蓝银皇武魂",
                    "personality": "冷静、果断、重情义",
                    "abilities": "暗黑蓝银皇、暗影吞噬"
                },
                {
                    "name": "小舞",
                    "role": "女主角",
                    "description": "十万年魂兽柔骨兔重修化人",
                    "personality": "活泼、善良、勇敢",
                    "abilities": "柔技、瞬移"
                },
                {
                    "name": "唐三",
                    "role": "重要角色",
                    "description": "史莱克七怪之一，海神继承人",
                    "personality": "智慧、坚韧、忠诚",
                    "abilities": "蓝银皇、昊天锤"
                }
            ],
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "穿越与觉醒",
                    "outline": "主角林暗穿越到斗罗大陆，在觉醒仪式上意外觉醒了变异的暗黑蓝银皇武魂，引起全场震惊。",
                    "word_count_target": 3000
                },
                {
                    "chapter_number": 2,
                    "title": "史莱克学院",
                    "outline": "林暗前往史莱克学院报名，遇到唐三和小舞，三人结成好友。",
                    "word_count_target": 3500
                },
                {
                    "chapter_number": 3,
                    "title": "第一次猎杀魂兽",
                    "outline": "林暗在大师的指导下，第一次猎杀魂兽获取魂环，暗黑武魂展现出恐怖的力量。",
                    "word_count_target": 4000
                }
            ]
        },
        {
            "id": str(uuid.uuid4()),
            "title": "都市暗影行者",
            "author": "AI助手",
            "genre": "都市",
            "description": "隐藏在都市霓虹下的暗影刺客，执行着一个个危险的任务。当真相逐渐浮出水面，他发现自己只是棋盘上的一枚棋子...",
            "created_at": datetime.now().isoformat(),
            "characters": [
                {
                    "name": "夜影",
                    "role": "主角",
                    "description": "顶级刺客组织'暗影'的王牌杀手",
                    "personality": "冷酷、神秘、内心孤独",
                    "abilities": "暗影步、瞬杀术"
                },
                {
                    "name": "苏雨",
                    "role": "女主角",
                    "description": "调查记者，正在追踪一系列神秘死亡事件",
                    "personality": "聪明、执着、正义感强",
                    "abilities": "调查技巧、格斗术"
                },
                {
                    "name": "老K",
                    "role": "反派",
                    "description": "暗影组织的幕后操控者",
                    "personality": "阴险、狡诈、野心勃勃",
                    "abilities": "智谋、权力网络"
                }
            ],
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "雨夜任务",
                    "outline": "夜影接到一个新任务，目标是某集团CEO。在执行过程中，他发现了任务背后的阴谋。",
                    "word_count_target": 3000
                },
                {
                    "chapter_number": 2,
                    "title": "意外的相遇",
                    "outline": "夜影在撤离时遇到正在调查的记者苏雨，两人产生交集。",
                    "word_count_target": 3500
                },
                {
                    "chapter_number": 3,
                    "title": "真相的碎片",
                    "outline": "夜影开始怀疑组织的真正目的，暗中调查过去的任务记录。",
                    "word_count_target": 4000
                }
            ]
        },
        {
            "id": str(uuid.uuid4()),
            "title": "悬疑：血色迷雾",
            "author": "AI助手",
            "genre": "悬疑",
            "description": "一座被迷雾笼罩的小镇，接连发生离奇命案。年轻的侦探抽丝剥茧，却发现每个线索都指向更深的黑暗...",
            "created_at": datetime.now().isoformat(),
            "characters": [
                {
                    "name": "陈默",
                    "role": "主角",
                    "description": "天才侦探，擅长从细节中发现真相",
                    "personality": "敏锐、理性、有些孤僻",
                    "abilities": "推理、观察力、心理学"
                },
                {
                    "name": "李娜",
                    "role": "搭档",
                    "description": "刑警队队长，行动力强",
                    "personality": "果断、勇敢、直率",
                    "abilities": "格斗、枪法、指挥"
                },
                {
                    "name": "神秘人X",
                    "role": "反派",
                    "description": "连环杀人案的幕后黑手",
                    "personality": "扭曲、聪明、享受游戏",
                    "abilities": "策划、伪装、心理操控"
                }
            ],
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "第一具尸体",
                    "outline": "小镇发现第一具尸体，死者死状诡异，现场留下神秘符号。陈默被邀请协助调查。",
                    "word_count_target": 3500
                },
                {
                    "chapter_number": 2,
                    "title": "第二个受害者",
                    "outline": "就在调查进行时，第二起命案发生。陈默发现两起案件的关联。",
                    "word_count_target": 4000
                },
                {
                    "chapter_number": 3,
                    "title": "迷雾中的线索",
                    "outline": "陈默通过细致观察，发现了一个被所有人忽略的关键线索。",
                    "word_count_target": 4500
                }
            ]
        }
    ]
    
    return examples


if __name__ == "__main__":
    import json
    
    examples = generate_example_novels()
    
    # 保存到JSON文件
    with open("data/example_novels.json", "w", encoding="utf-8") as f:
        json.dump(examples, f, ensure_ascii=False, indent=2)
    
    logger.info(f"已生成 {len(examples)} 部示例小说")
    logger.info(f"保存到: data/example_novels.json")
