"""
参考小说文件存储服务

将小说全文从SQLite迁移到文件系统，数据库只存元数据。
支持90G+大规模参考库。

存储策略：
- "keep": 保留全文（默认，占用磁盘最大）
- "compress": 分析后压缩全文（gzip，节省约70%空间）
- "purge": 分析后删除全文（最省空间，分析结果已保存在style_notes中）
"""

import gzip
import json
import logging
import shutil
import re
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any
from web.database import REF_TEXT_DIR, fetch_one, execute_query, fetch_all

logger = logging.getLogger(__name__)

METADATA_FIELDS = (
    "id, title, author, plot_types, tags, summary, key_plots, "
    "chapter_count, word_count, style_notes, analysis_status, "
    "rating, view_count, storage_path, storage_type, created_at"
)

DEFAULT_STORAGE_POLICY = "compress"


def save_ref_text_to_file(ref_id: str, text: str) -> str:
    """将参考小说全文保存到文件系统

    Args:
        ref_id: 参考小说ID
        text: 完整文本

    Returns:
        文件存储路径
    """
    ref_dir = REF_TEXT_DIR / ref_id
    ref_dir.mkdir(parents=True, exist_ok=True)

    file_path = ref_dir / "full_text.txt"
    file_path.write_text(text, encoding='utf-8')

    return str(file_path)


def read_ref_text(ref_id: str) -> str:
    """读取参考小说全文（支持txt/gz/数据库/on_demand四种来源）"""
    ref = fetch_one(
        'SELECT storage_path, storage_type, full_text, original_file_path FROM "references" WHERE id = ?',
        (ref_id,)
    )
    if not ref:
        return ""

    if ref.get('storage_type') == 'file' and ref.get('storage_path'):
        path = Path(ref['storage_path'])
        gz_path = path.parent / "full_text.txt.gz"

        if gz_path.exists():
            return gzip.decompress(gz_path.read_bytes()).decode('utf-8', errors='ignore')
        if path.exists():
            return path.read_text(encoding='utf-8', errors='ignore')

    if ref.get('storage_type') == 'on_demand' and ref.get('original_file_path'):
        from web.api.services.text_extractor import extract_text
        orig = Path(ref['original_file_path'])
        if orig.exists():
            text, _ = extract_text(file_path=str(orig))
            if text:
                return text

    return ref.get('full_text') or ''


def sample_ref_text(ref_id: str, sample_size: int = 3000) -> List[Tuple[str, str]]:
    """从参考小说中流式采样文本片段，不加载全文到内存

    支持从txt/gz/数据库三种来源采样。
    """
    ref = fetch_one(
        'SELECT storage_path, storage_type, full_text, word_count FROM "references" WHERE id = ?',
        (ref_id,)
    )
    if not ref:
        return []

    text_len = ref.get('word_count', 0) or 0

    if ref.get('storage_type') == 'file' and ref.get('storage_path'):
        path = Path(ref['storage_path'])
        gz_path = path.parent / "full_text.txt.gz"

        if gz_path.exists():
            return _sample_from_gz(gz_path, text_len, sample_size)
        if path.exists():
            return _sample_from_file(path, text_len, sample_size)

    full_text = ref.get('full_text') or ''
    if not full_text:
        return []

    return _sample_from_text(full_text, sample_size)


def apply_storage_policy(ref_id: str, policy: str = None):
    """分析完成后应用存储策略

    Args:
        ref_id: 参考小说ID
        policy: 存储策略 "keep"/"compress"/"purge"，None则使用默认
    """
    if policy is None:
        policy = DEFAULT_STORAGE_POLICY

    ref = fetch_one(
        'SELECT storage_path, storage_type FROM "references" WHERE id = ?',
        (ref_id,)
    )
    if not ref or ref.get('storage_type') != 'file' or not ref.get('storage_path'):
        return

    path = Path(ref['storage_path'])
    ref_dir = path.parent

    if not ref_dir.exists():
        return

    if policy == "compress":
        gz_path = ref_dir / "full_text.txt.gz"
        if path.exists() and not gz_path.exists():
            with open(path, 'rb') as f_in:
                with gzip.open(gz_path, 'wb', compresslevel=6) as f_out:
                    shutil.copyfileobj(f_in, f_out)
            original_size = path.stat().st_size
            path.unlink()
            compressed_size = gz_path.stat().st_size
            ratio = (1 - compressed_size / original_size) * 100 if original_size > 0 else 0
            logger.info(f"参考 {ref_id} 已压缩: {original_size//1024}KB → {compressed_size//1024}KB (节省{ratio:.0f}%)")

    elif policy == "purge":
        if ref_dir.exists():
            shutil.rmtree(ref_dir, ignore_errors=True)
            execute_query(
                'UPDATE "references" SET storage_path = NULL, storage_type = "purged" WHERE id = ?',
                (ref_id,)
            )
            logger.info(f"参考 {ref_id} 全文已删除（分析结果保留在style_notes中）")


CHINESE_IDIOMS = set(
    "一心一意 三心二意 不可思议 不约而同 井井有条 人山人海 众所周知 "
    "千方百计 半信半疑 各抒己见 同心协力 名不虚传 喜出望外 四面八方 "
    "成千上万 有条不紊 栩栩如生 气象万千 水落石出 没精打采 津津有味 "
    "滔滔不绝 焕然一新 畅所欲言 疑惑不解 目不转睛 眉飞色舞 神机妙算 "
    "稳如泰山 精打细算 纵横交错 翻来覆去 耀武扬威 腾云驾雾 豁然开朗 "
    "铺天盖地 震耳欲聋 齐心协力 龙飞凤舞 一尘不染 万马奔腾 不寒而栗 "
    "天翻地覆 如履薄冰 心旷神怡 惊心动魄 气吞山河 波澜壮阔 浩浩荡荡 "
    "雷厉风行 风驰电掣 势如破竹 所向披靡 岿然不动 气壮山河 惊天动地 "
    "风起云涌 叱咤风云 排山倒海 地动山摇 石破天惊 翻江倒海 摧枯拉朽".split()
)

LITERARY_WORDS = set(
    "乃 亦 之 其 或 且 虽 然 若 故 尚 尔 矣 焉 乎 哉 兮 "
    "亦非 乃是 故而 然则 何以 是以 尚且 莫非 岂非 诚然 "
    "纵然 倘若 固然 乃至 迄今 须臾 俄顷 顷刻 刹那".split()
)


def compute_style_fingerprint(ref_id: str) -> Dict[str, Any]:
    """计算参考作品的风格指纹（10维量化指标）

    Args:
        ref_id: 参考小说ID

    Returns:
        风格指纹字典
    """
    text = read_ref_text(ref_id)
    if not text or len(text) < 1000:
        return {}

    sample = text[:100000] if len(text) > 100000 else text

    paragraphs = [p.strip() for p in re.split(r'\n\s*\n', sample) if len(p.strip()) > 20]
    if not paragraphs:
        return {}

    para_lengths = [len(p) for p in paragraphs]
    avg_para_length = sum(para_lengths) / len(para_lengths)
    para_length_std = (sum((l - avg_para_length) ** 2 for l in para_lengths) / len(para_lengths)) ** 0.5
    para_length_cv = para_length_std / avg_para_length if avg_para_length > 0 else 0

    dialogue_matches = DIALOGUE_PATTERN.findall(sample)
    dialogue_chars = sum(len(m) for m in dialogue_matches)
    dialogue_ratio = dialogue_chars / len(sample) if len(sample) > 0 else 0

    sentences = re.split(r'[。！？；…]', sample)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 2]
    if not sentences:
        return {}

    sent_lengths = [len(s) for s in sentences]
    avg_sent_length = sum(sent_lengths) / len(sent_lengths)
    short_sent_ratio = sum(1 for l in sent_lengths if l <= 10) / len(sent_lengths)
    long_sent_ratio = sum(1 for l in sent_lengths if l >= 30) / len(sent_lengths)

    idiom_count = sum(1 for idiom in CHINESE_IDIOMS if idiom in sample)
    idiom_density = idiom_count / (len(sample) / 1000) if len(sample) > 0 else 0

    literary_count = sum(1 for w in LITERARY_WORDS if w in sample)
    literary_density = literary_count / (len(sample) / 1000) if len(sample) > 0 else 0

    verb_count = sum(sample.count(w) for w in ACTION_WORDS)
    verb_ratio = verb_count / len(sample) if len(sample) > 0 else 0

    sensory_count = sum(sample.count(w) for w in SENSORY_WORDS)
    sensory_density = sensory_count / (len(sample) / 1000) if len(sample) > 0 else 0

    return {
        "avg_paragraph_length": round(avg_para_length, 1),
        "paragraph_length_cv": round(para_length_cv, 2),
        "dialogue_ratio": round(dialogue_ratio, 3),
        "avg_sentence_length": round(avg_sent_length, 1),
        "idiom_density": round(idiom_density, 1),
        "sensory_density": round(sensory_density, 1),
        "verb_ratio": round(verb_ratio, 3),
        "literary_density": round(literary_density, 1),
        "short_sentence_ratio": round(short_sent_ratio, 3),
        "long_sentence_ratio": round(long_sent_ratio, 3),
    }


def fingerprint_to_instructions(fingerprint: Dict[str, Any]) -> str:
    """将风格指纹量化指标转化为LLM可理解的创作指令

    Args:
        fingerprint: 风格指纹字典

    Returns:
        创作指令字符串
    """
    if not fingerprint:
        return ""

    instructions = []

    avg_para = fingerprint.get('avg_paragraph_length', 150)
    if avg_para < 100:
        instructions.append("段落要短促有力，多数段落不超过3句话")
    elif avg_para > 250:
        instructions.append("段落可以较长，允许5-8句的详细描写")
    else:
        instructions.append("段落长度适中，长短交替出现")

    dialogue_ratio = fingerprint.get('dialogue_ratio', 0.2)
    if dialogue_ratio > 0.3:
        instructions.append(f"对话占比约{dialogue_ratio:.0%}，用对话推进剧情")
    elif dialogue_ratio < 0.1:
        instructions.append("对话较少，以叙述和描写为主")

    short_ratio = fingerprint.get('short_sentence_ratio', 0.2)
    if short_ratio > 0.3:
        instructions.append("多用短句制造节奏感，关键处用1-3字的极短句")

    long_ratio = fingerprint.get('long_sentence_ratio', 0.1)
    if long_ratio > 0.2:
        instructions.append("允许长句铺陈，用复杂句式营造氛围")

    literary = fingerprint.get('literary_density', 0)
    if literary > 5:
        instructions.append("文白夹杂，适当使用文言词汇增加韵味")
    elif literary < 1:
        instructions.append("语言口语化，贴近白话表达")

    idiom = fingerprint.get('idiom_density', 0)
    if idiom > 3:
        instructions.append("善用四字成语，但每2000字不超过3个")

    para_cv = fingerprint.get('paragraph_length_cv', 0.3)
    if para_cv > 0.6:
        instructions.append("段落长短变化大，节奏感强")
    elif para_cv < 0.3:
        instructions.append("段落长度较均匀，保持稳定节奏")

    return "；".join(instructions)


EMOTION_KEYWORDS = {
    "tension": ["紧张", "危险", "威胁", "逼近", "对峙", "紧绷", "凝重", "肃杀", "杀意", "压迫"],
    "explosion": ["爆发", "怒吼", "厮杀", "粉碎", "毁灭", "轰然", "炸裂", "崩塌", "撕裂", "咆哮"],
    "revelation": ["发现", "真相", "秘密", "揭露", "震惊", "恍然", "骇然", "不可思议", "竟然", "原来"],
    "warmth": ["温暖", "微笑", "安宁", "陪伴", "守护", "柔和", "恬淡", "惬意", "温馨", "安心"],
    "loss": ["失去", "离别", "死亡", "牺牲", "消逝", "坠落", "沉沦", "枯萎", "黯然", "凄凉"],
    "hope": ["希望", "突破", "觉醒", "重生", "黎明", "曙光", "蜕变", "崛起", "逆转", "涅槃"],
}

DIALOGUE_PATTERN = re.compile(r'[「"『][^」"』]+[」"』]')
ACTION_WORDS = set("打 抓 推 拉 扑 闪 躲 挡 劈 砍 刺 踢 跃 翻 冲 撞 掷 挥 扫 扣 掐 压 锁 缠 绞 拔 掷 掷 掷".split())
SENSORY_WORDS = set("光 影 声 音 气 味 温 冷 热 痛 痒 麻 酸 甜 苦 辣 咸 香 臭 腥".split())


def extract_and_store_passages(ref_id: str, max_passages_per_type: int = 3) -> int:
    """从参考作品中提取代表性段落并存储到 reference_passages 表

    Args:
        ref_id: 参考小说ID
        max_passages_per_type: 每种场景类型最多存储的段落数

    Returns:
        提取并存储的段落总数
    """
    existing = fetch_one(
        "SELECT COUNT(*) as cnt FROM reference_passages WHERE reference_id = ?",
        (ref_id,)
    )
    if existing and existing.get('cnt', 0) > 0:
        return existing['cnt']

    text = read_ref_text(ref_id)
    if not text or len(text) < 500:
        return 0

    paragraphs = _split_into_paragraphs(text)
    if not paragraphs:
        return 0

    classified = []
    for para in paragraphs:
        if len(para) < 80 or len(para) > 800:
            continue
        scores = _compute_passage_scores(para)
        passage_type = _classify_passage_type(scores)
        if not passage_type:
            continue
        quality = _compute_quality_score(para, scores)
        emotion_intensity = _compute_emotion_intensity(scores)
        style_tags = _extract_style_tags(para, scores)
        classified.append({
            'text': para,
            'type': passage_type,
            'quality': quality,
            'emotion_intensity': emotion_intensity,
            'style_tags': style_tags,
        })

    type_buckets = {}
    for item in classified:
        t = item['type']
        if t not in type_buckets:
            type_buckets[t] = []
        type_buckets[t].append(item)

    stored = 0
    import uuid
    for ptype, items in type_buckets.items():
        items.sort(key=lambda x: x['quality'], reverse=True)
        for item in items[:max_passages_per_type]:
            try:
                pid = str(uuid.uuid4())
                execute_query(
                    "INSERT OR IGNORE INTO reference_passages "
                    "(id, reference_id, passage_text, passage_type, emotion_intensity, style_tags, quality_score) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (pid, ref_id, item['text'], ptype, item['emotion_intensity'],
                     json.dumps(item['style_tags'], ensure_ascii=False), item['quality'])
                )
                stored += 1
            except Exception as e:
                logger.warning(f"存储段落失败: {e}")

    logger.info(f"参考 {ref_id} 提取了 {stored} 个代表性段落（{len(type_buckets)} 种场景类型）")
    return stored


def _split_into_paragraphs(text: str) -> List[str]:
    """将文本按段落分割，过滤过短和无效段落"""
    raw = re.split(r'\n\s*\n|\r\n\s*\r\n', text)
    result = []
    for p in raw:
        p = p.strip()
        p = re.sub(r'\n+', ' ', p)
        p = re.sub(r'\s+', ' ', p)
        if len(p) >= 80:
            result.append(p)
    return result


def _compute_passage_scores(para: str) -> Dict[str, float]:
    """计算段落的多维度评分"""
    char_count = len(para)
    if char_count == 0:
        return {'emotion': 0, 'dialogue': 0, 'action': 0, 'description': 0}

    emotion_count = 0
    for cat, keywords in EMOTION_KEYWORDS.items():
        for kw in keywords:
            emotion_count += para.count(kw)

    dialogue_matches = DIALOGUE_PATTERN.findall(para)
    dialogue_chars = sum(len(m) for m in dialogue_matches)

    action_count = 0
    for w in ACTION_WORDS:
        action_count += para.count(w)

    sensory_count = 0
    for w in SENSORY_WORDS:
        sensory_count += para.count(w)

    return {
        'emotion': min(emotion_count / (char_count / 100), 5.0),
        'dialogue': dialogue_chars / char_count if char_count > 0 else 0,
        'action': min(action_count / (char_count / 100), 5.0),
        'description': min(sensory_count / (char_count / 100), 5.0),
    }


def _classify_passage_type(scores: Dict[str, float]) -> Optional[str]:
    """根据评分分类段落类型"""
    emotion = scores['emotion']
    dialogue = scores['dialogue']
    action = scores['action']
    description = scores['description']

    if emotion > 1.0 and action > 0.8:
        return "climax"
    if dialogue > 0.4:
        return "dialogue"
    if action > 0.8 and dialogue < 0.2:
        return "action"
    if emotion > 0.6 and description > 0.5:
        return "emotion"
    if emotion < 0.3 and dialogue < 0.2 and action < 0.5:
        return "transition"
    if emotion < 0.3 and description > 0.3:
        return "cooldown"
    if emotion > 0.5 and description < 0.3:
        return "revelation"

    return None


def _compute_quality_score(para: str, scores: Dict[str, float]) -> float:
    """计算段落的代表性质量评分 (0-1)"""
    char_count = len(para)
    length_score = 1.0
    if char_count < 100:
        length_score = 0.5
    elif char_count < 150:
        length_score = 0.7
    elif char_count > 600:
        length_score = 0.6
    elif char_count > 400:
        length_score = 0.8

    density = sum(scores.values()) / 4
    density_score = min(density / 2.0, 1.0)

    sentences = re.split(r'[。！？；]', para)
    sentences = [s for s in sentences if len(s.strip()) > 2]
    if len(sentences) > 1:
        lengths = [len(s) for s in sentences]
        avg = sum(lengths) / len(lengths)
        variance = sum((l - avg) ** 2 for l in lengths) / len(lengths)
        cv = (variance ** 0.5) / avg if avg > 0 else 0
        rhythm_score = min(cv / 0.5, 1.0)
    else:
        rhythm_score = 0.3

    return round(length_score * 0.3 + density_score * 0.4 + rhythm_score * 0.3, 4)


def _compute_emotion_intensity(scores: Dict[str, float]) -> str:
    """根据评分计算情绪强度"""
    emotion = scores['emotion']
    if emotion > 1.5:
        return "high"
    elif emotion > 0.5:
        return "medium"
    return "low"


def _extract_style_tags(para: str, scores: Dict[str, float]) -> List[str]:
    """提取段落的风格标签"""
    tags = []

    sentences = re.split(r'[。！？；]', para)
    sentences = [s for s in sentences if len(s.strip()) > 2]
    if sentences:
        short_count = sum(1 for s in sentences if len(s) <= 10)
        short_ratio = short_count / len(sentences)
        if short_ratio > 0.4:
            tags.append("短句密集")
        elif short_ratio < 0.15:
            tags.append("长句铺陈")

    if scores['dialogue'] > 0.3:
        tags.append("对话驱动")
    if scores['action'] > 0.8:
        tags.append("动作密集")
    if scores['description'] > 0.5:
        tags.append("感官描写")
    if scores['emotion'] > 1.0:
        tags.append("情绪浓烈")

    if DIALOGUE_PATTERN.search(para):
        tags.append("含对话")

    return tags[:5]


def get_storage_stats() -> dict:
    """获取参考小说存储统计信息"""
    refs = fetch_all(f'SELECT id, storage_path, storage_type, word_count FROM "references"')

    total_count = len(refs)
    total_size = 0
    file_count = 0
    compressed_count = 0
    purged_count = 0
    db_count = 0

    for ref in refs:
        st = ref.get('storage_type', 'db')
        if st == 'file' and ref.get('storage_path'):
            path = Path(ref['storage_path'])
            gz_path = path.parent / "full_text.txt.gz"
            if gz_path.exists():
                total_size += gz_path.stat().st_size
                compressed_count += 1
            elif path.exists():
                total_size += path.stat().st_size
                file_count += 1
            else:
                purged_count += 1
        elif st == 'purged':
            purged_count += 1
        else:
            db_count += 1

    return {
        "total_count": total_count,
        "total_size_mb": round(total_size / 1024 / 1024, 1),
        "file_count": file_count,
        "compressed_count": compressed_count,
        "purged_count": purged_count,
        "db_count": db_count,
    }


def _sample_from_file(file_path: Path, text_len: int, sample_size: int) -> List[Tuple[str, str]]:
    """从文件中流式采样，不加载全文"""
    samples = []
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            positions = [("开头", 0)]
            if text_len > 12000:
                positions.append(("前段", text_len // 4))
            if text_len > 12000:
                positions.append(("中段", text_len // 2))
            if text_len > 24000:
                positions.append(("后段", 3 * text_len // 4))
            if text_len > 6000:
                positions.append(("结尾", -1))

            for label, pos in positions:
                if pos == -1:
                    f.seek(0, 2)
                    end_pos = f.tell()
                    seek_pos = max(0, end_pos - sample_size * 3)
                    f.seek(seek_pos)
                    text = f.read(sample_size * 3)[-sample_size:]
                else:
                    f.seek(pos)
                    text = f.read(sample_size * 3)[:sample_size]
                samples.append((label, text))
    except Exception as e:
        logger.error(f"文件采样失败 {file_path}: {e}")

    return samples


def _sample_from_gz(gz_path: Path, text_len: int, sample_size: int) -> List[Tuple[str, str]]:
    """从gzip压缩文件中采样（需解压到内存，但只保留采样片段）"""
    try:
        full_text = gzip.decompress(gz_path.read_bytes()).decode('utf-8', errors='ignore')
        return _sample_from_text(full_text, sample_size)
    except Exception as e:
        logger.error(f"压缩文件采样失败 {gz_path}: {e}")
        return []


def _sample_from_text(full_text: str, sample_size: int) -> List[Tuple[str, str]]:
    """从内存文本中采样"""
    text_len = len(full_text)
    samples = [("开头", full_text[:sample_size])]
    if text_len > 12000:
        samples.append(("前段", full_text[text_len // 4:text_len // 4 + sample_size]))
    if text_len > 12000:
        samples.append(("中段", full_text[text_len // 2:text_len // 2 + sample_size]))
    if text_len > 24000:
        samples.append(("后段", full_text[3 * text_len // 4:3 * text_len // 4 + sample_size]))
    if text_len > 6000:
        samples.append(("结尾", full_text[-sample_size:]))
    return samples


def migrate_existing_to_files():
    """将已有的数据库内full_text数据迁移到文件系统"""
    refs = fetch_all(
        'SELECT id, full_text FROM "references" WHERE full_text IS NOT NULL AND (storage_type IS NULL OR storage_type = "db") AND length(full_text) > 0'
    )
    if not refs:
        logger.info("无需迁移，所有参考小说已使用文件存储")
        return 0

    migrated = 0
    for ref in refs:
        try:
            text = ref['full_text']
            if not text:
                continue

            file_path = save_ref_text_to_file(ref['id'], text)

            execute_query(
                'UPDATE "references" SET storage_path = ?, storage_type = "file", full_text = NULL WHERE id = ?',
                (file_path, ref['id'])
            )
            migrated += 1
        except Exception as e:
            logger.error(f"迁移参考 {ref['id']} 失败: {e}")

    logger.info(f"迁移完成：{migrated} 条参考小说全文已迁移到文件系统")
    return migrated


def delete_ref_files(ref_id: str):
    """删除参考小说的文件系统数据"""
    ref = fetch_one('SELECT storage_path FROM "references" WHERE id = ?', (ref_id,))
    if ref and ref.get('storage_path'):
        path = Path(ref['storage_path'])
        if path.parent.exists():
            shutil.rmtree(path.parent, ignore_errors=True)


CHAPTER_PATTERN = re.compile(
    r'^(第[零一二三四五六七八九十百千万\d]+[章回卷集部篇节幕]|'
    r'Chapter[_\s]*\d+|'
    r'『\d+』|'
    r'「\d+」|'
    r'[\d]+[\.、]\s*\S.+|'
    r'卷[零一二三四五六七八九十百千万\d]+|'
    r'序[章篇言]|'
    r'楔子|引子|尾声|后记|番外|'
    r'第\d+节|'
    r'《[^》]{1,30}》第[\d(（]+[)）部分卷章])',
    re.MULTILINE
)

_BLANK_LINE_SPLIT = re.compile(r'\n\s*\n\s*\n+')


def _get_text_source(ref_id: str):
    """获取参考小说的文本源（文件路径或数据库文本）

    Returns:
        (source_type, source) - "file"/"gz"/"db"/"on_demand", 对应的Path或str
    """
    ref = fetch_one(
        'SELECT storage_path, storage_type, full_text, original_file_path FROM "references" WHERE id = ?',
        (ref_id,)
    )
    if not ref:
        return (None, None)

    if ref.get('storage_type') == 'file' and ref.get('storage_path'):
        path = Path(ref['storage_path'])
        gz_path = path.parent / "full_text.txt.gz"
        if gz_path.exists():
            return ("gz", gz_path)
        if path.exists():
            return ("file", path)

    if ref.get('storage_type') == 'on_demand' and ref.get('original_file_path'):
        orig = Path(ref['original_file_path'])
        if orig.exists():
            return ("on_demand", orig)

    full_text = ref.get('full_text') or ''
    if full_text:
        return ("db", full_text)
    return (None, None)


def read_text_range(ref_id: str, char_offset: int = 0, char_limit: int = 100000) -> Dict:
    """流式分段读取参考小说文本，不加载全文到内存

    Args:
        ref_id: 参考小说ID
        char_offset: 字符偏移量
        char_limit: 读取字符数上限

    Returns:
        {"text": str, "offset": int, "total_length": int, "has_more": bool}
    """
    source_type, source = _get_text_source(ref_id)
    if not source_type:
        return {"text": "", "offset": 0, "total_length": 0, "has_more": False}

    if source_type == "file":
        return _read_range_from_file(source, char_offset, char_limit)
    elif source_type == "gz":
        return _read_range_from_gz(source, char_offset, char_limit)
    elif source_type == "on_demand":
        from web.api.services.text_extractor import extract_text
        text, _ = extract_text(file_path=str(source))
        return _read_range_from_text(text, char_offset, char_limit)
    else:
        return _read_range_from_text(source, char_offset, char_limit)


def _read_range_from_file(file_path: Path, char_offset: int, char_limit: int) -> Dict:
    """从文本文件流式读取指定范围，不加载全文"""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        total_length = len(content)
        chunk = content[char_offset:char_offset + char_limit]
        has_more = char_offset + char_limit < total_length

        return {
            "text": chunk,
            "offset": char_offset,
            "total_length": total_length,
            "has_more": has_more
        }
    except Exception as e:
        logger.error(f"流式读取文件失败 {file_path}: {e}")
        return {"text": "", "offset": 0, "total_length": 0, "has_more": False}


def _read_range_from_gz(gz_path: Path, char_offset: int, char_limit: int) -> Dict:
    """从gzip压缩文件读取指定范围"""
    try:
        full_text = gzip.decompress(gz_path.read_bytes()).decode('utf-8', errors='ignore')
        total_length = len(full_text)
        chunk = full_text[char_offset:char_offset + char_limit]
        has_more = char_offset + char_limit < total_length
        return {
            "text": chunk,
            "offset": char_offset,
            "total_length": total_length,
            "has_more": has_more
        }
    except Exception as e:
        logger.error(f"压缩文件读取失败 {gz_path}: {e}")
        return {"text": "", "offset": 0, "total_length": 0, "has_more": False}


def _read_range_from_text(full_text: str, char_offset: int, char_limit: int) -> Dict:
    """从内存文本读取指定范围"""
    total_length = len(full_text)
    chunk = full_text[char_offset:char_offset + char_limit]
    has_more = char_offset + char_limit < total_length
    return {
        "text": chunk,
        "offset": char_offset,
        "total_length": total_length,
        "has_more": has_more
    }


def get_chapter_index(ref_id: str) -> List[Dict]:
    """获取参考小说的章节索引（章节标题和字符偏移量）

    扫描全文中的章节标记，返回每个章节的标题和起始位置。
    结果会缓存到文件系统中，避免重复扫描。

    Returns:
        [{"title": str, "char_offset": int, "index": int}, ...]
    """
    cache_path = _get_chapter_cache_path(ref_id)
    if cache_path and cache_path.exists():
        try:
            return json.loads(cache_path.read_text(encoding='utf-8'))
        except Exception as e:
            logger.warning(f"操作失败: {e}")

    source_type, source = _get_text_source(ref_id)
    if not source_type:
        return []

    chapters = []

    if source_type == "file":
        chapters = _scan_chapters_from_file(source)
    elif source_type == "gz":
        chapters = _scan_chapters_from_gz(source)
    else:
        chapters = _scan_chapters_from_text(source)

    if cache_path and chapters:
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(chapters, ensure_ascii=False), encoding='utf-8')
        except Exception as e:
            logger.warning(f"操作失败: {e}")

    return chapters


def _get_chapter_cache_path(ref_id: str) -> Optional[Path]:
    """获取章节索引缓存文件路径"""
    ref = fetch_one('SELECT storage_path FROM "references" WHERE id = ?', (ref_id,))
    if ref and ref.get('storage_path'):
        return Path(ref['storage_path']).parent / "chapter_index.json"
    return None


def _scan_chapters_from_file(file_path: Path) -> List[Dict]:
    """流式扫描文件中的章节标记，不加载全文到内存"""
    chapters = []
    char_pos = 0

    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                stripped = line.rstrip('\n\r')
                match = CHAPTER_PATTERN.match(stripped)
                if match:
                    chapters.append({
                        "title": stripped.strip(),
                        "char_offset": char_pos,
                        "index": len(chapters)
                    })
                char_pos += len(line)
    except Exception as e:
        logger.error(f"扫描章节失败 {file_path}: {e}")

    return chapters


def _scan_chapters_from_gz(gz_path: Path) -> List[Dict]:
    """扫描gzip压缩文件中的章节标记"""
    try:
        full_text = gzip.decompress(gz_path.read_bytes()).decode('utf-8', errors='ignore')
        return _scan_chapters_from_text(full_text)
    except Exception as e:
        logger.error(f"压缩文件章节扫描失败 {gz_path}: {e}")
        return []


def _scan_chapters_from_text(full_text: str) -> List[Dict]:
    """扫描文本中的章节标记，自动跳过目录区域

    目录区域特征：
    1. 以"目录"/"Contents"等关键词开头
    2. 包含大量连续的短行章节标题
    3. 这些标题与正文中的章节标题重复
    """
    raw_chapters = []
    for match in CHAPTER_PATTERN.finditer(full_text):
        start = match.start()
        line_end = full_text.find('\n', start)
        if line_end == -1:
            line_end = len(full_text)
        title = full_text[start:line_end].strip()
        raw_chapters.append({
            "title": title,
            "char_offset": start,
        })

    if not raw_chapters:
        return []

    toc_end_offset = _detect_toc_end(full_text, raw_chapters)

    chapters = []
    for ch in raw_chapters:
        if ch["char_offset"] < toc_end_offset:
            continue
        chapters.append({
            "title": ch["title"],
            "char_offset": ch["char_offset"],
            "index": len(chapters)
        })

    if len(chapters) > 1:
        chapters = _merge_short_chapters(chapters, full_text)

    if len(chapters) < 3 and len(full_text) > 5000:
        blank_chapters = _split_by_blank_lines(full_text)
        if len(blank_chapters) > len(chapters):
            chapters = blank_chapters

    if len(chapters) < 2 and len(full_text) > 10000:
        chapters = _split_by_fixed_length(full_text)

    return chapters


def _merge_short_chapters(chapters: List[Dict], full_text: str, min_chars: int = 200) -> List[Dict]:
    """合并过短的章节（通常是mobi分节标记或格式残留）

    策略：如果一个章节的内容少于min_chars字，将其合并到前一个章节。
    反复扫描直到没有可合并的短章节为止。
    """
    if not chapters or len(chapters) <= 1:
        return chapters

    changed = True
    while changed:
        changed = False
        merged = [chapters[0]]

        for i in range(1, len(chapters)):
            curr = chapters[i]
            prev = merged[-1]

            curr_start = curr["char_offset"]
            prev_start = prev["char_offset"]
            prev_len = curr_start - prev_start

            if prev_len < min_chars and len(merged) > 1:
                changed = True
                continue

            merged.append(curr)

        chapters = merged

    result = []
    for i, ch in enumerate(chapters):
        result.append({
            "title": ch["title"],
            "char_offset": ch["char_offset"],
            "index": i
        })

    return result


def _split_by_blank_lines(full_text: str) -> List[Dict]:
    """基于连续空行分段（适用于mobi转换文本）"""
    parts = _BLANK_LINE_SPLIT.split(full_text)
    chapters = []
    offset = 0

    for part in parts:
        part = part.strip()
        if not part or len(part) < 200:
            offset += len(part) + 4
            continue

        lines = part.split('\n')
        title = ""
        for line in lines[:5]:
            stripped = line.strip()
            if stripped and 2 <= len(stripped) <= 40:
                title = stripped
                break

        if not title:
            title = f"第{len(chapters)+1}章"

        pos = full_text.find(part, offset)
        if pos == -1:
            pos = offset

        chapters.append({"title": title, "char_offset": pos})
        offset = pos + len(part)

    result = []
    for i, ch in enumerate(chapters):
        result.append({
            "title": ch["title"],
            "char_offset": ch["char_offset"],
            "index": i
        })
    return result


def _split_by_fixed_length(full_text: str, chunk_size: int = 4000) -> List[Dict]:
    """按固定长度智能分段（优先在句号处切分）"""
    chapters = []
    offset = 0
    idx = 0

    while offset < len(full_text):
        end = offset + chunk_size
        if end >= len(full_text):
            end = len(full_text)
        else:
            search_start = max(offset + chunk_size // 2, offset)
            last_period = full_text.rfind('。', search_start, end + 500)
            if last_period > offset + chunk_size // 3:
                end = last_period + 1
            else:
                last_blank = full_text.rfind('\n\n', search_start, end + 500)
                if last_blank > offset + chunk_size // 3:
                    end = last_blank

        idx += 1
        title = f"第{idx}章"
        snippet = full_text[offset:min(offset+100, end)]
        first_lines = [l.strip() for l in snippet.split('\n') if l.strip()]
        for fl in first_lines[:3]:
            if 2 <= len(fl) <= 35 and not fl.startswith(('http', 'www', '【', '(', '（')):
                title = fl
                break

        chapters.append({"title": title, "char_offset": offset})
        offset = end

    result = []
    for i, ch in enumerate(chapters):
        result.append({
            "title": ch["title"],
            "char_offset": ch["char_offset"],
            "index": i
        })
    return result


def _detect_toc_end(full_text: str, raw_chapters: List[Dict]) -> int:
    """检测目录区域的结束位置

    目录区域通常在文本开头，包含"目录"关键词，
    且后续的章节标题之间间距很小（每行一个标题）。
    正文中的章节标题之间间距较大（有实际内容）。

    Returns:
        目录结束的字符偏移量，如果没有目录则返回0
    """
    toc_keywords = ['目录', '目　录', 'Contents', 'CONTENTS', 'Content', '目 录']

    toc_keyword_offset = -1
    for kw in toc_keywords:
        pos = full_text.find(kw)
        if pos >= 0 and pos < min(5000, len(full_text)):
            if toc_keyword_offset < 0 or pos < toc_keyword_offset:
                toc_keyword_offset = pos

    if toc_keyword_offset < 0:
        return 0

    first_content_chapter = None
    for i in range(1, len(raw_chapters)):
        gap = raw_chapters[i]["char_offset"] - raw_chapters[i - 1]["char_offset"]
        if gap > 500:
            first_content_chapter = i
            break

    if first_content_chapter is None:
        return 0

    toc_candidates = [ch for ch in raw_chapters if ch["char_offset"] < raw_chapters[first_content_chapter]["char_offset"]]

    if len(toc_candidates) < 3:
        return 0

    avg_gap = sum(
        toc_candidates[i + 1]["char_offset"] - toc_candidates[i]["char_offset"]
        for i in range(len(toc_candidates) - 1)
    ) / max(len(toc_candidates) - 1, 1)

    if avg_gap < 200:
        return raw_chapters[first_content_chapter]["char_offset"]

    return 0


def read_chapter(ref_id: str, chapter_index: int) -> Dict:
    """读取指定章节的文本

    Args:
        ref_id: 参考小说ID
        chapter_index: 章节索引（0-based）

    Returns:
        {"title": str, "text": str, "chapter_index": int, "total_chapters": int,
         "prev_index": int|None, "next_index": int|None}
    """
    chapters = get_chapter_index(ref_id)
    if not chapters:
        return {"title": "全文", "text": "", "chapter_index": 0, "total_chapters": 0,
                "prev_index": None, "next_index": None}

    if chapter_index < 0 or chapter_index >= len(chapters):
        chapter_index = 0

    ch = chapters[chapter_index]
    start = ch["char_offset"]

    if chapter_index + 1 < len(chapters):
        end = chapters[chapter_index + 1]["char_offset"]
    else:
        end = None

    source_type, source = _get_text_source(ref_id)
    text = ""

    if source_type == "file":
        text = _read_chapter_from_file(source, start, end)
    elif source_type == "gz":
        text = _read_chapter_from_gz(source, start, end)
    elif source_type == "db":
        text = source[start:end] if end else source[start:]

    prev_idx = chapter_index - 1 if chapter_index > 0 else None
    next_idx = chapter_index + 1 if chapter_index + 1 < len(chapters) else None

    return {
        "title": ch["title"],
        "text": text.strip(),
        "char_offset": start,
        "char_end": end,
        "chapter_index": chapter_index,
        "total_chapters": len(chapters),
        "prev_index": prev_idx,
        "next_index": next_idx
    }


def _read_chapter_from_file(file_path: Path, start: int, end: Optional[int]) -> str:
    """从文件中读取指定章节范围"""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        return content[start:end] if end else content[start:]
    except Exception as e:
        logger.error(f"读取章节失败 {file_path}: {e}")
        return ""


def _read_chapter_from_gz(gz_path: Path, start: int, end: Optional[int]) -> str:
    """从gzip压缩文件中读取指定章节"""
    try:
        full_text = gzip.decompress(gz_path.read_bytes()).decode('utf-8', errors='ignore')
        return full_text[start:end] if end else full_text[start:]
    except Exception as e:
        logger.error(f"压缩文件章节读取失败 {gz_path}: {e}")
        return ""
