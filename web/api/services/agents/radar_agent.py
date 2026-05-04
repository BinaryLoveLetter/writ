import logging
import json

logger = logging.getLogger(__name__)

RADAR_SYSTEM_PROMPT = """你是一个网文市场分析师（Radar Agent）。
你的任务是分析当前网文市场趋势，为小说创作提供市场洞察。

你需要分析：
1. 当前热门题材和趋势
2. 读者偏好关键词
3. 爽点类型热度排名
4. 避免的过时套路
5. 创新方向建议

输出JSON格式：
{
    "hot_genres": [{"genre": "题材", "heat": "高/中/低", "trend": "上升/稳定/下降"}],
    "reader_preferences": ["偏好1", "偏好2", ...],
    "cool_point_ranking": [{"type": "爽点类型", "popularity": 0-100}],
    "outdated_tropes": ["过时套路1", "过时套路2"],
    "innovation_suggestions": ["创新方向1", "创新方向2"],
    "market_summary": "一句话市场总结"
}"""


class RadarAgent:
    """Radar Agent — 市场趋势分析，让系统知道什么好卖"""

    def __init__(self, llm_client=None):
        self.llm = llm_client
        self.system_prompt = RADAR_SYSTEM_PROMPT
        self.temperature = 0.5

    async def analyze_market(self, genre: str = "", target_platform: str = "起点") -> dict:
        if not self.llm:
            return self._fallback_analysis(genre)

        prompt = f"""请分析当前{target_platform}平台的网文市场趋势。
{"重点关注题材：" + genre if genre else ""}

请提供市场洞察："""

        try:
            import asyncio
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self.llm.generate_json(
                    prompt=prompt,
                    system_prompt=self.system_prompt,
                    max_tokens=600,
                    temperature=self.temperature
                )
            )
            if isinstance(result, dict) and 'hot_genres' in result:
                return result
            if isinstance(result, str):
                try:
                    parsed = json.loads(result)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    pass
        except Exception as e:
            logger.warning(f"RadarAgent LLM调用失败: {e}")

        return self._fallback_analysis(genre)

    async def analyze_for_novel(self, novel_id: str) -> dict:
        from web.database import fetch_one, fetch_all

        novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
        if not novel:
            return self._fallback_analysis("")

        genre = novel.get('genre', '')
        chapters = fetch_all(
            "SELECT chapter_number, title, word_count FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
            (novel_id,)
        )

        market_data = await self.analyze_market(genre)

        market_data["novel_analysis"] = {
            "title": novel.get('title', ''),
            "genre": genre,
            "current_chapters": len(chapters),
            "total_words": sum(c.get('word_count', 0) for c in chapters)
        }

        return market_data

    def _fallback_analysis(self, genre: str) -> dict:
        hot_genres = [
            {"genre": "玄幻", "heat": "高", "trend": "稳定"},
            {"genre": "都市", "heat": "高", "trend": "上升"},
            {"genre": "系统流", "heat": "中", "trend": "上升"},
            {"genre": "重生", "heat": "中", "trend": "稳定"},
            {"genre": "无限流", "heat": "中", "trend": "上升"},
        ]
        if genre and not any(g["genre"] == genre for g in hot_genres):
            hot_genres.insert(0, {"genre": genre, "heat": "中", "trend": "稳定"})

        return {
            "hot_genres": hot_genres,
            "reader_preferences": ["节奏快", "爽点密集", "角色有深度", "伏笔回收及时"],
            "cool_point_ranking": [
                {"type": "逆袭翻盘", "popularity": 95},
                {"type": "装逼打脸", "popularity": 90},
                {"type": "身份揭露", "popularity": 85},
                {"type": "智谋碾压", "popularity": 80},
                {"type": "情感爆发", "popularity": 75},
            ],
            "outdated_tropes": ["纯废柴无逻辑逆袭", "无脑后宫", "设定堆积", "大段旁白"],
            "innovation_suggestions": ["反套路设定", "灰色角色", "多线叙事", "读者互动"],
            "market_summary": f"当前{genre or '网文'}市场以快节奏、高爽点为主流"
        }
