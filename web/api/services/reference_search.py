"""
统一参考小说搜索服务

提供参考小说的智能检索、评分排序、风格格式化等功能，
供 references.py 路由和 chapter_engine.py 共同使用。
"""

import json
import logging
from typing import List, Optional, Dict, Any
from web.database import fetch_all, fetch_one, async_fetch_one, async_fetch_all, async_execute_query
from web.api.services.reference_policy import (
    ReferenceMode,
    normalize_reference_ids,
    resolve_reference_mode,
)

METADATA_FIELDS = (
    "id, title, author, plot_types, tags, summary, key_plots, "
    "chapter_count, word_count, style_notes, analysis_status, "
    "rating, view_count, storage_path, storage_type, created_at"
)

logger = logging.getLogger(__name__)

GENRE_TAXONOMY = {
    "玄幻": {
        "subtypes": ["东方玄幻", "异界大陆", "洪荒封神", "异术超能"],
        "keywords": ["灵气", "修炼", "境界", "丹药", "法宝", "宗门", "大陆", "天赋", "灵石", "秘境"],
    },
    "修仙": {
        "subtypes": ["仙侠修真", "古典仙侠", "凡人修仙", "洪荒修仙"],
        "keywords": ["修仙", "元婴", "金丹", "筑基", "渡劫", "飞升", "灵根", "道友", "天劫", "仙界"],
    },
    "都市": {
        "subtypes": ["都市生活", "都市异能", "商战职场", "校园青春"],
        "keywords": ["公司", "总裁", "校园", "都市", "商业", "投资", "医院", "警察", "律师", "明星"],
    },
    "言情": {
        "subtypes": ["古代言情", "现代言情", "穿越重生", "宫斗宅斗"],
        "keywords": ["王妃", "公主", "将军", "皇帝", "府邸", "嫁", "宠爱", "嫡女", "庶女", "后宫"],
    },
    "科幻": {
        "subtypes": ["硬科幻", "软科幻", "末世废土", "星际文明"],
        "keywords": ["飞船", "星球", "人工智能", "基因", "量子", "虫洞", "外星", "机甲", "末日", "变异"],
    },
    "历史": {
        "subtypes": ["历史穿越", "历史架空", "军事战争", "争霸天下"],
        "keywords": ["朝代", "皇帝", "将军", "战争", "谋略", "变法", "科举", "边疆", "藩镇", "起义"],
    },
    "武侠": {
        "subtypes": ["传统武侠", "新派武侠", "江湖恩怨", "侠客行"],
        "keywords": ["武功", "江湖", "侠客", "门派", "剑法", "内力", "掌门", "比武", "恩怨", "义气"],
    },
    "恐怖": {
        "subtypes": ["灵异鬼怪", "悬疑推理", "惊悚恐怖", "克苏鲁"],
        "keywords": ["鬼", "灵异", "诅咒", "诡异", "阴森", "恐怖", "尸体", "凶杀", "谜团", "暗夜"],
    },
    "游戏": {
        "subtypes": ["网游竞技", "电竞职业", "虚拟现实", "无限流"],
        "keywords": ["游戏", "副本", "等级", "装备", "公会", "PK", "技能", "任务", "NPC", "升级"],
    },
}

GENRE_SYNONYMS = {}
for genre, info in GENRE_TAXONOMY.items():
    GENRE_SYNONYMS[genre] = info["subtypes"]


def infer_genre(text: str, title: str = "") -> tuple:
    """从文本和标题自动推断题材类型

    Args:
        text: 小说文本内容
        title: 小说标题

    Returns:
        (primary_genre, plot_types_str) 主题材和完整题材标签字符串
    """
    combined = f"{title} {text[:3000]}"
    combined_lower = combined.lower()

    genre_scores = {}
    for genre, info in GENRE_TAXONOMY.items():
        score = 0
        for kw in info["keywords"]:
            count = combined_lower.count(kw)
            score += count
        for sub in info["subtypes"]:
            if sub in combined:
                score += 3
        if genre in combined:
            score += 5
        genre_scores[genre] = score

    sorted_genres = sorted(genre_scores.items(), key=lambda x: x[1], reverse=True)

    if not sorted_genres or sorted_genres[0][1] == 0:
        return ("其他", "其他")

    primary = sorted_genres[0][0]
    subtypes = []
    for genre, score in sorted_genres[:3]:
        if score > 0:
            subtypes.append(genre)
            for sub in GENRE_TAXONOMY[genre]["subtypes"][:1]:
                if sub not in subtypes:
                    subtypes.append(sub)

    return (primary, ",".join(subtypes[:5]))


def calculate_relevance_score(
    query: str,
    ref: Dict[str, Any],
    plot_types: Optional[List[str]] = None,
    tags: Optional[List[str]] = None,
) -> float:
    """计算参考小说与查询的相关度评分

    Args:
        query: 搜索关键词
        ref: 参考小说记录（dict）
        plot_types: 用户指定的题材类型列表
        tags: 用户指定的标签列表

    Returns:
        相关度评分 (0.0 ~ 1.0)
    """
    score = 0.0
    query_lower = query.lower()

    keywords = _tokenize_query(query)

    title_lower = ref.get('title', '').lower()
    if query_lower in title_lower:
        score += 0.4
    elif any(kw in title_lower for kw in keywords):
        score += 0.25

    summary = (ref.get('summary') or '').lower()
    if query_lower in summary:
        score += 0.3
    elif any(kw in summary for kw in keywords):
        score += 0.2

    key_plots = (ref.get('key_plots') or '').lower()
    if query_lower in key_plots:
        score += 0.2
    elif any(kw in key_plots for kw in keywords):
        score += 0.12

    expanded_keywords = set(keywords)
    for kw in keywords:
        for genre_key, synonyms in GENRE_SYNONYMS.items():
            if kw in synonyms or kw == genre_key:
                expanded_keywords.add(genre_key)
                expanded_keywords.update(synonyms)
                break

    if plot_types and ref.get('plot_types'):
        ref_type_list = [t.strip() for t in ref['plot_types'].split(',') if t.strip()]
        matching_types = [t for t in plot_types if t.strip() in ref_type_list]
        score += len(matching_types) * 0.1
        expanded_matches = [t for t in expanded_keywords if t in ref_type_list]
        score += len(expanded_matches) * 0.05

    if tags and ref.get('tags'):
        ref_tag_list = [t.strip() for t in ref['tags'].split(',') if t.strip()]
        matching_tags = [t for t in tags if t.strip() in ref_tag_list]
        score += len(matching_tags) * 0.05

    return min(score, 1.0)


def smart_search_references(
    query: str = "",
    plot_types: Optional[List[str]] = None,
    tags: Optional[List[str]] = None,
    limit: int = 20,
    only_analyzed: bool = False,
) -> List[Dict[str, Any]]:
    """智能搜索参考小说

    Args:
        query: 搜索关键词
        plot_types: 题材类型列表
        tags: 标签列表
        limit: 返回数量上限
        only_analyzed: 是否只返回已完成深度分析的

    Returns:
        按相关度排序的参考小说列表
    """
    all_references = fetch_all(f'SELECT {METADATA_FIELDS} FROM "references"')
    if not all_references:
        return []

    if only_analyzed:
        all_references = [
            r for r in all_references
            if r.get('style_notes') and r['style_notes'].strip()
        ]

    if not query and not plot_types and not tags:
        results = all_references
        if only_analyzed:
            results.sort(key=lambda x: x.get('view_count', 0), reverse=True)
        else:
            results.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        return results[:limit]

    results = []
    for ref in all_references:
        score = calculate_relevance_score(query, ref, plot_types, tags)
        if score > 0:
            ref_copy = dict(ref)
            ref_copy['relevance_score'] = score
            results.append(ref_copy)

    results.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
    return results[:limit]


async def search_references_for_generation(
    genre: str = "",
    reference_ids: Optional[List[str]] = None,
    limit: int = 3,
    reference_mode: Optional[ReferenceMode] = None,
) -> List[Dict[str, Any]]:
    """为章节生成检索参考小说（语义检索 + 按需分析 + 风格冲突检测）

    3层架构：
    1. 语义检索：从向量数据库找到最相关的候选
    2. 质量筛选：按字数/完整度过滤
    3. 按需分析：未分析过的自动触发LLM风格分析

    Args:
        genre: 当前小说的题材
        reference_ids: 用户指定的参考小说ID列表
        limit: 返回数量上限
        reference_mode: 自动、仅选定作品或关闭；省略时兼容旧调用

    Returns:
        参考小说列表（已包含style_notes）
    """
    mode = resolve_reference_mode(reference_mode, reference_ids)
    if mode == "off" or limit <= 0:
        return []

    if mode == "manual":
        ids = normalize_reference_ids(reference_ids)[:limit]
        if not ids:
            return []
        placeholders = ','.join('?' * len(ids))
        rows = await async_fetch_all(f'SELECT {METADATA_FIELDS} FROM "references" WHERE id IN ({placeholders})', tuple(ids))
        by_id = {row["id"]: dict(row) for row in rows or []}
        refs = [by_id[reference_id] for reference_id in ids if reference_id in by_id]
        if not refs:
            return []
        refs = await _ensure_analyzed(refs)
        return _check_style_conflict(refs)

    candidates = _semantic_search_candidates(genre, n=50)
    if not candidates:
        results = smart_search_references(limit=limit, only_analyzed=True)
        return _check_style_conflict(results)

    filtered = _quality_filter(candidates, min_words=10000)
    top_refs = filtered[:limit * 3]

    ref_ids = [r["id"] for r in top_refs[:limit * 3]]
    if ref_ids:
        placeholders = ','.join('?' * len(ref_ids))
        rows = await async_fetch_all(f'SELECT {METADATA_FIELDS} FROM "references" WHERE id IN ({placeholders})', tuple(ref_ids))
        refs = [dict(r) for r in rows] if rows else []
    else:
        refs = []

    if not refs:
        results = smart_search_references(limit=limit, only_analyzed=True)
        return _check_style_conflict(results)

    refs = await _ensure_analyzed(refs)

    analyzed = [r for r in refs if r.get('style_notes') and r['style_notes'].strip()]
    if analyzed:
        refs = analyzed

    return _check_style_conflict(refs[:limit])


def _semantic_search_candidates(genre: str, n: int = 50) -> List[Dict]:
    try:
        from web.api.services.vector_search import semantic_search
        query = genre if genre else "热门小说"
        results = semantic_search(query=query, n_results=n)
        return results
    except Exception as e:
        logger.warning(f"语义检索失败，降级为关键词搜索: {e}")
        return []


def _quality_filter(candidates: List[Dict], min_words: int = 0) -> List[Dict]:
    filtered = []
    for c in candidates:
        wc = c.get("word_count", 0) or 0
        if min_words > 0 and wc < min_words:
            continue
        score = c.get("similarity", 0) * 0.6
        if wc > 50000:
            score += 0.2
        elif wc > 20000:
            score += 0.1
        if c.get("analysis_status") == "completed":
            score += 0.2
        c["quality_score"] = round(score, 4)
        filtered.append(c)

    filtered.sort(key=lambda x: x.get("quality_score", 0), reverse=True)
    return filtered


async def _ensure_analyzed(refs: List[Dict]) -> List[Dict]:
    import asyncio
    to_analyze = []
    for ref in refs:
        if ref.get('style_notes') and ref['style_notes'].strip():
            continue
        analysis_status = ref.get('analysis_status', '')
        if analysis_status and analysis_status not in ('pending', '', None):
            try:
                parsed = json.loads(analysis_status) if isinstance(analysis_status, str) and analysis_status.startswith('{') else None
                if parsed and parsed.get('language_style'):
                    continue
            except Exception as e:
                logger.warning(f"操作失败: {e}")
        to_analyze.append(ref)

    async def _analyze_one(ref):
        try:
            from web.api.routes.references import _do_deep_analyze
            await _do_deep_analyze(ref['id'])
            ref_updated = await async_fetch_one(f'SELECT {METADATA_FIELDS} FROM "references" WHERE id = ?', (ref['id'],))
            if ref_updated:
                ref.update(dict(ref_updated))
        except Exception as e:
            logger.warning(f"自动分析参考 {ref.get('title', '')} 失败: {e}")

    if to_analyze:
        await asyncio.gather(*[_analyze_one(ref) for ref in to_analyze])
    return refs


def _check_style_conflict(refs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """检测参考小说之间的风格冲突，支持风格互补判断

    如果多条参考的风格关键词重叠率过低，说明风格差异过大，
    混合使用会导致AI输出四不像，此时降级为只取最相关的1条。
    如果重叠率适中（20%-50%），说明风格互补，保留多条参考。

    Args:
        refs: 参考小说列表

    Returns:
        经过冲突检测后的参考小说列表
    """
    if len(refs) <= 1:
        return refs

    keywords_list = []
    for ref in refs:
        style_notes = ref.get('style_notes', '')
        if not style_notes:
            keywords_list.append(set())
            continue
        try:
            analysis = json.loads(style_notes)
            kw = analysis.get('style_keywords', [])
            keywords_list.append(set(kw) if isinstance(kw, list) else set())
        except (json.JSONDecodeError, TypeError):
            keywords_list.append(set())

    conflict_count = 0
    complement_count = 0
    total_pairs = 0
    for i in range(len(keywords_list)):
        for j in range(i + 1, len(keywords_list)):
            total_pairs += 1
            kw_i = keywords_list[i]
            kw_j = keywords_list[j]
            if not kw_i or not kw_j:
                continue
            overlap = len(kw_i & kw_j)
            union = len(kw_i | kw_j)
            if union > 0:
                overlap_ratio = overlap / union
                if overlap_ratio < 0.2:
                    conflict_count += 1
                elif 0.2 <= overlap_ratio <= 0.5:
                    complement_count += 1

    if total_pairs > 0 and conflict_count / total_pairs > 0.5:
        logger.info(f"检测到风格冲突 ({conflict_count}/{total_pairs} 对冲突)，降级为只取Top1参考")
        return refs[:1]

    if complement_count > 0:
        logger.info(f"检测到风格互补 ({complement_count}/{total_pairs} 对互补)，保留多条参考")

    return refs


def _tokenize_query(query: str) -> List[str]:
    """将搜索查询拆分为关键词列表

    支持空格分隔、逗号分隔、以及中文2-4字组合

    Args:
        query: 原始搜索字符串

    Returns:
        关键词列表
    """
    import re
    parts = re.split(r'[,，\s]+', query.strip())
    keywords = [p for p in parts if len(p) >= 2]
    if not keywords and len(query.strip()) >= 2:
        keywords = [query.strip()]
    return keywords


def format_reference_styles(refs: List[Dict[str, Any]], rhythm_type: str = "transition") -> str:
    """将参考小说列表格式化为可注入Prompt的风格文本（示例驱动版）

    优先从 reference_passages 表中获取匹配当前节奏类型的段落示例，
    无段落时降级为抽象描述模式。

    Args:
        refs: 参考小说列表
        rhythm_type: 当前章节的节奏类型（climax/transition/revelation/cooldown/opening）

    Returns:
        格式化后的风格文本
    """
    if not refs:
        return ""

    RHYTHM_TO_PASSAGE = {
        "opening": ["opening", "climax", "dialogue"],
        "transition": ["transition", "dialogue", "emotion"],
        "climax": ["climax", "action", "revelation"],
        "revelation": ["revelation", "emotion", "dialogue"],
        "cooldown": ["cooldown", "emotion", "transition"],
    }
    fallback_order = ["climax", "dialogue", "action", "emotion", "transition", "cooldown", "revelation"]

    ref_parts = []
    for r in refs:
        style_notes = r.get('style_notes', '')
        if not style_notes:
            continue

        try:
            analysis = json.loads(style_notes)
        except (json.JSONDecodeError, TypeError):
            if style_notes:
                ref_parts.append(f"《{r.get('title', '')}》：{style_notes[:500]}")
            continue

        preferred_types = RHYTHM_TO_PASSAGE.get(rhythm_type, fallback_order)
        search_types = preferred_types + [t for t in fallback_order if t not in preferred_types]

        passages = []
        for ptype in search_types:
            rows = fetch_all(
                "SELECT passage_text, style_tags, passage_type FROM reference_passages "
                "WHERE reference_id = ? AND passage_type = ? "
                "ORDER BY quality_score DESC LIMIT 2",
                (r['id'], ptype)
            )
            passages.extend(rows)
            if len(passages) >= 3:
                break

        if passages:
            ref_parts.append(f"【参考风格 — 《{r.get('title', '')}》】")
            ref_parts.append(f"风格概要：{analysis.get('language_style', '')}")
            ref_parts.append(f"模仿要点：{analysis.get('imitation_guide', '')}")
            fingerprint = analysis.get('style_fingerprint')
            if fingerprint:
                try:
                    from web.api.services.ref_storage import fingerprint_to_instructions
                    fp_instructions = fingerprint_to_instructions(fingerprint)
                    if fp_instructions:
                        ref_parts.append(f"量化风格指令：{fp_instructions}")
                except Exception as e:
                    logger.warning(f"操作失败: {e}")
            ref_parts.append("")
            for p in passages[:3]:
                ref_parts.append(f"示例段落（{p['passage_type']}）：")
                ref_parts.append(p['passage_text'])
                try:
                    tags = json.loads(p['style_tags']) if p['style_tags'] else []
                    if tags:
                        ref_parts.append(f"——技法标注：{'、'.join(tags[:3])}")
                except (json.JSONDecodeError, TypeError):
                    pass
                ref_parts.append("")
            ref_parts.append("【风格内化 — 请像这位作者一样写，而不是像AI一样写】")
            ref_parts.append("· 真人作者从不说'心中一紧'，而是让读者通过身体反应自己感受到紧张")
            ref_parts.append("· 真人作者从不说'嘴角微微上扬'，而是用'挑了挑眉''嘴角动了动没说话'")
            ref_parts.append("· 真人作者的'猛然'后面一定有具体后果，'缓缓'后面一定有具体变化")
            ref_parts.append("")
        else:
            ref_parts.append(f"【参考风格 — 《{r.get('title', '')}》({r.get('plot_types', '')})】")
            ref_parts.append(f"语言风格：{analysis.get('language_style', '')}")
            ref_parts.append(f"节奏特征：{analysis.get('rhythm', '')}")
            ref_parts.append(f"模仿建议：{analysis.get('imitation_guide', '')}")

    return "\n".join(ref_parts)


def _expand_genre(genre: str) -> List[str]:
    """扩展题材关键词（含同义词）

    Args:
        genre: 原始题材标签

    Returns:
        扩展后的题材列表
    """
    expanded = [genre]
    for key, synonyms in GENRE_SYNONYMS.items():
        if genre in synonyms or genre == key:
            expanded.append(key)
            expanded.extend(synonyms)
            break
    return list(set(expanded))
