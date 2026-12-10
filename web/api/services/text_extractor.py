"""
多格式小说文本提取器

支持格式：txt, epub, pdf, mobi, azw3, html, htm
知乎短文等网页格式也通过html解析支持。

编码检测策略：
1. 优先使用chardet自动检测编码
2. 对中文文本，始终对比UTF-8和GBK解码质量
3. 使用中文标点和常见词频校验解码正确性
4. 选择中文质量最高的编码结果

MOBI解析策略：
1. 实现标准PalmDOC LZ77解压缩
2. 从解压数据中提取HTML内容
3. 对HTML内容进行智能编码检测
"""

import logging
import os
import re
import struct
import zipfile
import io
from pathlib import Path
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {
    ".txt", ".epub", ".pdf", ".mobi", ".azw3",
    ".html", ".htm", ".shtml",
    ".zip",
}

IGNORED_EXTENSIONS = {
    ".xltd", ".part", ".tmp", ".temp", ".bak",
    ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv",
    ".iso", ".dmg", ".exe", ".msi",
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg",
    ".mp3", ".wav", ".flac", ".aac", ".ogg",
    ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz",
    ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx",
    ".json", ".csv", ".xml", ".yaml", ".yml",
    ".py", ".js", ".css", ".html.bak",
}

EXTENSION_NAMES = {
    ".txt": "纯文本",
    ".epub": "EPUB电子书",
    ".pdf": "PDF文档",
    ".mobi": "Kindle MOBI",
    ".azw3": "Kindle AZW3",
    ".html": "网页HTML",
    ".htm": "网页HTML",
    ".shtml": "网页HTML",
    ".zip": "ZIP压缩包",
}

_CJK_RANGES = [
    (0x4E00, 0x9FFF),
    (0x3400, 0x4DBF),
    (0x20000, 0x2A6DF),
    (0x2A700, 0x2B73F),
    (0xF900, 0xFAFF),
    (0x2F800, 0x2FA1F),
]

_COMMON_CN_PUNCTUATION = set('，。！？：；、""''（）【】《》—……·')
_COMMON_CN_WORDS = [
    '的', '了', '是', '在', '我', '有', '和', '就', '不', '人',
    '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去',
    '你', '会', '着', '没有', '看', '好', '自己', '这', '他', '她',
    '它', '们', '那', '被', '从', '把', '让', '给', '对', '而',
    '又', '与', '但', '却', '只', '还', '已', '已经', '过', '来',
    '下', '里', '中', '后', '前', '之', '所以', '因为', '如果', '虽然',
]


def _cjk_ratio(text: str) -> float:
    """计算文本中CJK字符占比"""
    if not text:
        return 0.0
    total = len(text)
    if total == 0:
        return 0.0
    cjk_count = 0
    for ch in text:
        cp = ord(ch)
        for start, end in _CJK_RANGES:
            if start <= cp <= end:
                cjk_count += 1
                break
    return cjk_count / total


def _chinese_quality_score(text: str, sample_size: int = 5000) -> float:
    """评估文本的中文质量分数

    综合考量：
    1. 中文标点出现频率（正确解码的中文文本一定有标点）
    2. 常见中文词出现次数
    3. CJK字符占比
    4. 是否包含乱码特征字符
    """
    sample = text[:sample_size]
    if not sample:
        return 0.0

    punct_count = sum(1 for ch in sample if ch in _COMMON_CN_PUNCTUATION)
    punct_score = min(punct_count / max(len(sample) * 0.02, 1), 1.0)

    word_count = sum(sample.count(w) for w in _COMMON_CN_WORDS)
    word_score = min(word_count / max(len(sample) * 0.01, 1), 1.0)

    cjk_score = _cjk_ratio(sample)

    garbled_penalty = 0.0
    for ch in sample[:2000]:
        cp = ord(ch)
        if 0xE000 <= cp <= 0xF8FF:
            garbled_penalty += 0.5
        if cp == 0xFFFD:
            garbled_penalty += 1.0
    garbled_penalty = min(garbled_penalty / max(len(sample[:2000]) * 0.01, 1), 1.0)

    score = (punct_score * 0.35 + word_score * 0.35 + cjk_score * 0.3) * (1 - garbled_penalty)
    return score


def _detect_encoding(data: bytes) -> str:
    """使用chardet检测字节流的编码"""
    try:
        import chardet
        result = chardet.detect(data[:50000])
        encoding = result.get('encoding', '')
        confidence = result.get('confidence', 0)
        if encoding and confidence > 0.7:
            encoding = encoding.upper().replace('GB2312', 'GBK')
            if encoding == 'UTF-8-SIG':
                encoding = 'UTF-8'
            return encoding
    except ImportError:
        pass
    return ""


def _try_decode(data: bytes, prefer_encodings: list = None) -> str:
    """智能解码字节流，自动选择最佳编码

    核心策略：对每个候选编码进行解码，然后用中文质量评分选择最优结果。
    这解决了chardet误判（如把GBK误判为UTF-8）的问题。
    """
    if not data:
        return ""

    if prefer_encodings is None:
        prefer_encodings = ['utf-8', 'gbk', 'gb18030', 'big5', 'latin-1']

    detected = _detect_encoding(data)
    if detected and detected not in prefer_encodings:
        prefer_encodings = [detected] + [e for e in prefer_encodings if e != detected]

    candidates = []
    for enc in prefer_encodings:
        try:
            text = data.decode(enc, errors='strict')
            score = _chinese_quality_score(text)
            candidates.append((text, enc, score))
        except (UnicodeDecodeError, ValueError):
            try:
                text = data.decode(enc, errors='ignore')
                if len(text.strip()) > 0:
                    score = _chinese_quality_score(text)
                    candidates.append((text, enc, score))
            except Exception as e:
                logger.debug(f"跳过: {e}")
                continue

    if candidates:
        candidates.sort(key=lambda x: x[2], reverse=True)
        best = candidates[0]
        if best[2] > 0:
            return best[0]
        return candidates[0][0]

    for enc in prefer_encodings:
        try:
            return data.decode(enc, errors='replace')
        except Exception as e:
            logger.debug(f"跳过: {e}")
            continue

    return data.decode('utf-8', errors='replace')


def extract_text(file_path: str = None, file_content: bytes = None,
                 filename: str = None) -> Tuple[str, str]:
    """从多种格式文件中提取纯文本"""
    ext = _get_extension(filename or file_path or "")

    if ext == ".txt":
        return _extract_txt(file_path, file_content), EXTENSION_NAMES[ext]

    elif ext == ".epub":
        return _extract_epub(file_path, file_content), EXTENSION_NAMES[ext]

    elif ext == ".pdf":
        return _extract_pdf(file_path, file_content), EXTENSION_NAMES[ext]

    elif ext in (".mobi", ".azw3"):
        return _extract_kindle(file_path, file_content, ext), EXTENSION_NAMES.get(ext, "Kindle格式")

    elif ext in (".html", ".htm", ".shtml"):
        return _extract_html(file_path, file_content), EXTENSION_NAMES[ext]

    elif ext == ".zip":
        return _extract_zip(file_path, file_content), "ZIP压缩包"

    else:
        if file_content:
            text = _try_decode(file_content)
            return text, "未知格式"
        elif file_path:
            data = Path(file_path).read_bytes()
            text = _try_decode(data)
            return text, "未知格式"
        return "", "无法识别"


def _get_extension(filename: str) -> str:
    """获取文件扩展名（小写）"""
    return Path(filename).suffix.lower() if filename else ""


def _extract_txt(file_path: str = None, file_content: bytes = None) -> str:
    """提取TXT文本，智能编码检测"""
    if file_content:
        return _try_decode(file_content)

    if file_path:
        data = Path(file_path).read_bytes()
        return _try_decode(data)

    return ""


def _extract_epub(file_path: str = None, file_content: bytes = None) -> str:
    """提取EPUB文本（EPUB本质是ZIP包+HTML文件）"""
    try:
        from ebooklib import epub
    except ImportError:
        return _extract_epub_fallback(file_path, file_content)

    try:
        if file_path:
            book = epub.read_epub(file_path)
        elif file_content:
            book = epub.read_epub(io.BytesIO(file_content))
        else:
            return ""

        texts = []
        for item in book.get_items_of_type(9):
            raw = item.get_content()
            content = _try_decode(raw, prefer_encodings=['utf-8', 'gbk', 'gb18030'])
            text = _html_to_text(content)
            if text.strip():
                texts.append(text.strip())

        return "\n\n".join(texts)

    except Exception as e:
        logger.warning(f"ebooklib解析EPUB失败，尝试降级解析: {e}")
        return _extract_epub_fallback(file_path, file_content)


def _extract_epub_fallback(file_path: str = None, file_content: bytes = None) -> str:
    """EPUB降级解析：直接解压ZIP读取HTML"""
    try:
        if file_path:
            zf = zipfile.ZipFile(file_path)
        elif file_content:
            zf = zipfile.ZipFile(io.BytesIO(file_content))
        else:
            return ""

        texts = []
        for name in zf.namelist():
            if name.endswith(('.html', '.htm', '.xhtml')):
                raw = zf.read(name)
                content = _try_decode(raw, prefer_encodings=['utf-8', 'gbk', 'gb18030'])
                text = _html_to_text(content)
                if text.strip():
                    texts.append(text.strip())

        zf.close()
        return "\n\n".join(texts)

    except Exception as e:
        logger.error(f"EPUB降级解析也失败: {e}")
        return ""


def _extract_pdf(file_path: str = None, file_content: bytes = None) -> str:
    """提取PDF文本"""
    try:
        from pypdf import PdfReader
    except ImportError:
        logger.error("pypdf 未安装，无法解析 PDF")
        return ""

    try:
        if file_path:
            reader = PdfReader(file_path)
        elif file_content:
            reader = PdfReader(io.BytesIO(file_content))
        else:
            return ""

        texts = []
        for page in reader.pages:
            text = page.extract_text()
            if text and text.strip():
                texts.append(text.strip())

        return "\n\n".join(texts)

    except Exception as e:
        logger.error(f"PDF解析失败: {e}")
        return ""


def _extract_kindle(file_path: str = None, file_content: bytes = None,
                    ext: str = ".mobi") -> str:
    """提取MOBI/AZW3文本

    策略（按优先级）：
    1. 使用mobi库提取（最可靠，支持LZ77/HUFFCDIC等所有压缩格式）
    2. 自实现PalmDOC LZ77解压
    3. 从二进制中提取HTML
    4. 降级为二进制文本提取
    """
    try:
        if file_content is None and file_path:
            file_content = Path(file_path).read_bytes()

        if not file_content:
            return ""

        text = _extract_mobi_with_lib(file_path, file_content)
        if text and len(text.strip()) > 200:
            return text

        text = _extract_mobi_html(file_content)
        if text and len(text.strip()) > 200:
            return text

        text = _extract_html_from_binary(file_content)
        if text and len(text.strip()) > 200:
            return text

        text = _try_decode(file_content)
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
        if len(text.strip()) > 200:
            return text

        return ""

    except Exception as e:
        logger.error(f"Kindle格式解析失败: {e}")
        return ""


def _strip_toc_section(text: str) -> str:
    """去除MOBI提取文本中的目录部分

    目录通常出现在文本开头，包含大量短行（章节标题）。
    检测策略：
    1. 查找"目录"、"Contents"等关键词标记的段落
    2. 目录段落通常由大量短行组成，每行字数少
    3. 目录结束后正文段落明显变长
    """
    if not text or len(text) < 200:
        return text

    toc_keywords = ['目录', '目　录', 'Contents', 'CONTENTS', 'Table of Contents', '目 录']

    lines = text.split('\n')
    toc_start = -1
    toc_end = -1

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped in toc_keywords:
            toc_start = i
            break

    if toc_start == -1:
        return text

    short_line_count = 0
    total_lines = 0
    for i in range(toc_start + 1, min(toc_start + 200, len(lines))):
        stripped = lines[i].strip()
        if not stripped:
            continue
        total_lines += 1
        if len(stripped) < 30:
            short_line_count += 1
        else:
            if total_lines >= 5 and short_line_count / total_lines > 0.7:
                toc_end = i
                break
            short_line_count = 0
            total_lines = 0

    if toc_end > toc_start:
        result_lines = lines[:toc_start] + lines[toc_end + 1:]
        return '\n'.join(result_lines).strip()

    return text


def _extract_mobi_with_lib(file_path: str = None, file_content: bytes = None) -> str:
    """使用mobi库提取MOBI内容（最可靠的方式）

    优先使用KF8(mobi8)格式的XHTML文件，它们按章节分割且不含目录。
    如果没有KF8格式，则使用MOBI7格式的book.html。
    """
    try:
        import mobi
        import tempfile
        import shutil

        if file_path:
            mobi_path = str(file_path)
        elif file_content:
            tmp = tempfile.NamedTemporaryFile(suffix='.mobi', delete=False)
            tmp.write(file_content)
            tmp.close()
            mobi_path = tmp.name
        else:
            return ""

        tempdir, filepath = mobi.extract(mobi_path)

        try:
            base = Path(tempdir)

            xhtml_files = sorted(base.rglob('*.xhtml'))
            if xhtml_files:
                texts = []
                for xf in xhtml_files:
                    try:
                        content = xf.read_text(encoding='utf-8', errors='replace')
                        text = _html_to_text(content).strip()
                        if text and len(text) > 20:
                            texts.append(text)
                    except Exception as e:
                        logger.debug(f"跳过: {e}")
                        continue
                if texts:
                    combined = "\n\n".join(texts)
                    combined = _strip_toc_section(combined)
                    if len(combined) > 200:
                        return combined

            html_files = sorted(base.rglob('*.html'))
            if html_files:
                all_texts = []
                for hf in html_files:
                    try:
                        content = hf.read_text(encoding='utf-8', errors='replace')
                        text = _html_to_text(content).strip()
                        if text:
                            all_texts.append(text)
                    except Exception as e:
                        logger.debug(f"跳过: {e}")
                        continue
                if all_texts:
                    combined = "\n\n".join(all_texts)
                    combined = _strip_toc_section(combined)
                    if len(combined) > 200:
                        return combined

        finally:
            shutil.rmtree(tempdir, ignore_errors=True)
            if file_content:
                try:
                    os.unlink(mobi_path)
                except Exception as e:
                    logger.warning(f"操作失败: {e}")

        return ""

    except ImportError:
        return ""
    except Exception as e:
        logger.debug(f"mobi库解析失败: {e}")
        return ""


def _extract_mobi_html(data: bytes) -> str:
    """从MOBI文件中正确解压并提取HTML内容

    MOBI文件结构：
    1. PalmDB Header (78 bytes):
       - offset 76-77: number of records (2 bytes, big-endian)
    2. Record Info List (starts at offset 78):
       - Each entry is 8 bytes: 4 bytes offset + 1 byte attr + 3 bytes uniqueID
    3. Record 0 = PalmDOC Header (16 bytes):
       - offset 0-1: compression (1=none, 2=LZ77, 17480=HUFF/CDIC)
       - offset 4-7: text length
       - offset 8-9: text record count
       - offset 10-11: record size (usually 4096)
    4. Record 1 = MOBI Header (starts with 'MOBI' magic)
    5. Records 2..N = compressed HTML text records
    """
    try:
        if len(data) < 78:
            return ""

        num_records = struct.unpack_from('>H', data, 76)[0]
        if num_records < 2:
            return ""

        record_offsets = []
        for i in range(num_records):
            entry_pos = 78 + i * 8
            if entry_pos + 4 > len(data):
                break
            offset = struct.unpack_from('>I', data, entry_pos)[0]
            record_offsets.append(offset)

        if len(record_offsets) < 2:
            return ""

        rec0_start = record_offsets[0]
        rec0_end = record_offsets[1] if len(record_offsets) > 1 else min(rec0_start + 16, len(data))

        if rec0_end - rec0_start < 16:
            return ""

        palmdoc_header = data[rec0_start:rec0_end]
        compression = struct.unpack_from('>H', palmdoc_header, 0)[0]
        text_length = struct.unpack_from('>I', palmdoc_header, 4)[0]
        text_record_count = struct.unpack_from('>H', palmdoc_header, 8)[0]

        if text_record_count == 0:
            text_record_count = num_records - 1

        first_text_record = 1
        if len(record_offsets) > 1:
            rec1_start = record_offsets[1]
            if rec1_start + 4 <= len(data) and data[rec1_start:rec1_start + 4] == b'MOBI':
                first_text_record = 2

        decompressed_parts = []
        for i in range(first_text_record, min(first_text_record + text_record_count, len(record_offsets))):
            start = record_offsets[i]
            end = record_offsets[i + 1] if i + 1 < len(record_offsets) else min(start + 4096, len(data))

            if start >= len(data) or end > len(data) or start >= end:
                continue

            record_data = data[start:end]

            if len(record_data) > 0:
                trailing_flags = (record_data[-1] & 0x03) + 1
                if trailing_flags <= len(record_data):
                    record_data = record_data[:-trailing_flags]

            if compression == 2:
                try:
                    decompressed = _palmdoc_lz77_decompress(record_data)
                    decompressed_parts.append(decompressed)
                except Exception as e:
                    logger.debug(f"LZ77解压失败，使用原始数据: {e}")
                    decompressed_parts.append(record_data)
            elif compression == 1:
                decompressed_parts.append(record_data)
            else:
                decompressed_parts.append(record_data)

        if not decompressed_parts:
            return ""

        combined = b''.join(decompressed_parts)

        html_text = _try_decode(combined, prefer_encodings=['utf-8', 'gbk', 'gb18030', 'cp1252', 'latin-1'])

        if '<html' in html_text.lower() or '<body' in html_text.lower() or '<p>' in html_text.lower():
            return _html_to_text(html_text)

        return html_text

    except Exception as e:
        logger.debug(f"MOBI结构化解析失败: {e}")
        return ""


def _palmdoc_lz77_decompress(data: bytes) -> bytes:
    """PalmDOC LZ77解压缩算法

    MOBI/PalmDOC使用的自定义LZ77压缩格式：
    - 0x00: 输出0x00
    - 0x01-0x07: 输出对应数量的空格
    - 0x08-0x7F: 直接输出该字节
    - 0x80-0xBF: 距离-长度对（从已解压数据中回溯复制）
    - 0xC0-0xFF: 多字节字符映射
    """
    result = bytearray()
    i = 0
    length = len(data)

    while i < length:
        byte = data[i]
        i += 1

        if byte == 0x00:
            result.append(0x00)

        elif 0x01 <= byte <= 0x07:
            result.extend(b' ' * byte)

        elif 0x08 <= byte <= 0x7F:
            result.append(byte)

        elif 0x80 <= byte <= 0xBF:
            if i >= length:
                break
            next_byte = data[i]
            i += 1

            distance = ((byte << 8) | next_byte) >> 3 & 0x7FF
            length_copy = (next_byte & 0x07) + 3

            if distance == 0 or distance > len(result):
                continue

            for _ in range(length_copy):
                if distance <= len(result):
                    result.append(result[-distance])

        elif 0xC0 <= byte <= 0xFF:
            if i >= length:
                break
            next_byte = data[i]
            i += 1

            combined = ((byte << 8) | next_byte) & 0xFFFF
            char_index = ((combined >> 2) & 0x3F) * 2

            _MULTIBYTE_TABLE = (
                b'\xc2\xa0\xc2\xa1\xc2\xa2\xc2\xa3\xc2\xa4\xc2\xa5'
                b'\xc2\xa6\xc2\xa7\xc2\xa8\xc2\xa9\xc2\xaa\xc2xab'
                b'\xc2\xac\xc2\xad\xc2\xae\xc2\xaf\xc2\xb0\xc2\xb1'
                b'\xc2\xb2\xc2\xb3\xc2\xb4\xc2\xb5\xc2\xb6\xc2\xb7'
                b'\xc2\xb8\xc2\xb9\xc2\xba\xc2\xbb\xc2\xbc\xc2\xbd'
                b'\xc2\xbe\xc2\xbf\xc3\x80\xc3\x81\xc3\x82\xc3\x83'
            )

            if char_index + 1 < len(_MULTIBYTE_TABLE):
                result.append(_MULTIBYTE_TABLE[char_index])
                result.append(_MULTIBYTE_TABLE[char_index + 1])

    return bytes(result)


def _extract_html_from_binary(data: bytes) -> str:
    """从二进制数据中提取HTML内容（降级方案）"""
    try:
        html_markers = [b'<html', b'<HTML', b'<body', b'<BODY', b'<p>', b'<P>']
        for marker in html_markers:
            pos = data.find(marker)
            if pos >= 0:
                raw = data[pos:pos + 500000]
                html_chunk = _try_decode(raw, prefer_encodings=['utf-8', 'gbk', 'gb18030', 'latin-1'])
                end_pos = html_chunk.lower().find('</html>')
                if end_pos > 0:
                    html_chunk = html_chunk[:end_pos + 7]
                return _html_to_text(html_chunk)
        return ""
    except Exception as e:
        logger.warning(f"操作失败: {e}")
        return ""


def _extract_zip(file_path: str = None, file_content: bytes = None) -> str:
    """提取ZIP压缩包中的小说文本

    遍历ZIP中的所有文件，提取支持的格式的文本内容并合并。
    """
    import zipfile
    import io

    try:
        if file_path:
            zf = zipfile.ZipFile(file_path, 'r')
        elif file_content:
            zf = zipfile.ZipFile(io.BytesIO(file_content), 'r')
        else:
            return ""

        texts = []
        with zf:
            for name in sorted(zf.namelist()):
                ext = Path(name).suffix.lower()
                if ext not in {".txt", ".html", ".htm", ".shtml"}:
                    continue
                if name.startswith('__MACOSX') or name.startswith('.'):
                    continue
                try:
                    data = zf.read(name)
                    if ext == ".txt":
                        text = _try_decode(data)
                    else:
                        text = _html_to_text(data.decode('utf-8', errors='replace'))
                    if text and len(text.strip()) > 50:
                        texts.append(text.strip())
                except Exception as e:
                    logger.debug(f"跳过: {e}")
                    continue

        if not texts:
            return ""

        return "\n\n".join(texts)

    except Exception as e:
        logger.debug(f"ZIP提取失败: {e}")
        return ""


def _extract_html(file_path: str = None, file_content: bytes = None) -> str:
    """提取HTML文本（支持知乎短文等网页格式）"""
    if file_content:
        html = _try_decode(file_content, prefer_encodings=['utf-8', 'gbk', 'gb18030'])
    elif file_path:
        data = Path(file_path).read_bytes()
        html = _try_decode(data, prefer_encodings=['utf-8', 'gbk', 'gb18030'])
    else:
        return ""

    return _html_to_text(html)


def _html_to_text(html: str) -> str:
    """将HTML转换为纯文本，保留段落结构"""
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'lxml')

        for tag in soup.find_all(['script', 'style', 'nav', 'header', 'footer', 'aside']):
            tag.decompose()

        for tag in soup.find_all(['p', 'div', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li']):
            tag.insert_before('\n')
            if tag.name != 'br':
                tag.insert_after('\n')

        text = soup.get_text(separator='', strip=False)

        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = text.strip()

        return text

    except ImportError:
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<br\s*/?>', '\n', html, flags=re.IGNORECASE)
        html = re.sub(r'</p>', '\n', html, flags=re.IGNORECASE)
        html = re.sub(r'</div>', '\n', html, flags=re.IGNORECASE)
        html = re.sub(r'</h[1-6]>', '\n', html, flags=re.IGNORECASE)
        html = re.sub(r'</li>', '\n', html, flags=re.IGNORECASE)
        html = re.sub(r'<[^>]+>', '', html)
        html = re.sub(r'&nbsp;', ' ', html)
        html = re.sub(r'&amp;', '&', html)
        html = re.sub(r'&lt;', '<', html)
        html = re.sub(r'&gt;', '>', html)
        html = re.sub(r'\n{3,}', '\n\n', html)
        return html.strip()
