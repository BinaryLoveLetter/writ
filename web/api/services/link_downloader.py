"""
链接下载导入服务

支持：
- thunder:// 迅雷链接（Base64解码后获取真实链接）
- HTTP/HTTPS 直链下载
- 磁力链接/ed2k链接（提示用户手动下载）

不支持直接下载P2P链接（magnet/ed2k），
这些需要迅雷/qBittorrent等客户端处理。
"""

import base64
import io
import logging
import re
import zipfile
import tempfile
from pathlib import Path
from typing import Optional, Tuple, List
from urllib.parse import urlparse

import httpx

from web.api.services.text_extractor import extract_text, SUPPORTED_EXTENSIONS
from web.database import fetch_one

logger = logging.getLogger(__name__)

DOWNLOAD_TIMEOUT = 120
MAX_DOWNLOAD_SIZE = 200 * 1024 * 1024  # 200MB


def decode_thunder_link(thunder_url: str) -> str:
    """解码迅雷链接，获取真实下载地址

    thunder://链接格式：thunder:// + Base64("AA" + 真实URL + "ZZ")

    Args:
        thunder_url: thunder://开头的迅雷链接

    Returns:
        解码后的真实URL
    """
    if not thunder_url.startswith("thunder://"):
        return thunder_url

    encoded = thunder_url[len("thunder://"):]
    try:
        decoded = base64.b64decode(encoded).decode('utf-8', errors='ignore')
        if decoded.startswith("AA") and decoded.endswith("ZZ"):
            real_url = decoded[2:-2]
            return real_url
        return decoded
    except Exception as e:
        logger.error(f"迅雷链接解码失败: {e}")
        return ""


def classify_link(url: str) -> str:
    """判断链接类型

    Returns:
        "http" | "magnet" | "ed2k" | "thunder" | "unknown"
    """
    url = url.strip()
    if url.startswith("thunder://"):
        real_url = decode_thunder_link(url)
        if real_url:
            return classify_link(real_url)
        return "thunder"
    elif url.startswith("magnet:"):
        return "magnet"
    elif url.startswith("ed2k://"):
        return "ed2k"
    elif url.startswith(("http://", "https://")):
        return "http"
    else:
        return "unknown"


async def download_and_import(url: str) -> dict:
    """从链接下载文件并导入为参考小说

    Args:
        url: 下载链接（支持thunder://和HTTP直链）

    Returns:
        导入结果字典
    """
    link_type = classify_link(url)

    if link_type in ("magnet", "ed2k"):
        return {
            "success": False,
            "link_type": link_type,
            "message": f"磁力/ed2k链接无法直接下载，请用迅雷下载到本地后使用目录导入功能",
            "hint": "下载完成后，在参考小说页面使用「目录导入」功能"
        }

    if link_type == "unknown":
        return {
            "success": False,
            "link_type": "unknown",
            "message": "无法识别的链接格式"
        }

    real_url = url
    if url.startswith("thunder://"):
        real_url = decode_thunder_link(url)
        if not real_url:
            return {"success": False, "link_type": "thunder", "message": "迅雷链接解码失败"}

    try:
        filename, file_content = await _download_file(real_url)
    except Exception as e:
        return {
            "success": False,
            "link_type": "http",
            "message": f"下载失败: {str(e)[:200]}"
        }

    if not filename or not file_content:
        return {"success": False, "link_type": "http", "message": "下载内容为空"}

    ext = Path(filename).suffix.lower() if filename else ""

    if ext in ('.zip', '.rar', '.7z'):
        return await _process_archive(file_content, filename, ext)

    if ext not in SUPPORTED_EXTENSIONS:
        return {
            "success": False,
            "link_type": "http",
            "message": f"不支持的文件格式{ext}，支持: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        }

    text, format_info = extract_text(file_content=file_content, filename=filename)

    if not text or len(text.strip()) < 50:
        return {"success": False, "link_type": "http", "message": f"无法从{format_info}文件中提取有效文本"}

    return {
        "success": True,
        "link_type": "http",
        "text": text,
        "filename": filename,
        "format_info": format_info,
        "word_count": len(text)
    }


async def _download_file(url: str) -> Tuple[Optional[str], Optional[bytes]]:
    """下载文件，返回(文件名, 文件内容)

    Args:
        url: HTTP/HTTPS下载链接

    Returns:
        (filename, file_bytes)
    """
    filename = None

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(DOWNLOAD_TIMEOUT, connect=30),
        follow_redirects=True,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    ) as client:
        async with client.stream("GET", url) as response:
            if response.status_code != 200:
                raise Exception(f"HTTP {response.status_code}")

            content_disposition = response.headers.get("content-disposition", "")
            if "filename=" in content_disposition:
                match = re.search(r'filename[*]?=["\']?([^"\';\s]+)', content_disposition)
                if match:
                    filename = match.group(1)
                    if filename.startswith("UTF-8''"):
                        from urllib.parse import unquote
                        filename = unquote(filename[7:])

            if not filename:
                parsed = urlparse(str(response.url))
                path = parsed.path
                if path and '/' in path:
                    filename = path.rsplit('/', 1)[-1]
                if not filename:
                    filename = "downloaded_file.txt"

            chunks = []
            total_size = 0
            async for chunk in response.aiter_bytes(chunk_size=1024 * 64):
                total_size += len(chunk)
                if total_size > MAX_DOWNLOAD_SIZE:
                    raise Exception(f"文件超过{MAX_DOWNLOAD_SIZE // 1024 // 1024}MB限制")
                chunks.append(chunk)

    return filename, b''.join(chunks)


async def _process_archive(file_content: bytes, filename: str, ext: str) -> dict:
    """处理压缩包，提取其中的小说文件

    Args:
        file_content: 压缩包二进制内容
        filename: 压缩包文件名
        ext: 压缩包扩展名

    Returns:
        处理结果
    """
    if ext == ".zip":
        try:
            zf = zipfile.ZipFile(io.BytesIO(file_content))
            novel_files = [
                name for name in zf.namelist()
                if Path(name).suffix.lower() in SUPPORTED_EXTENSIONS
                and not name.startswith('__MACOSX')
                and not Path(name).name.startswith('.')
            ]

            if not novel_files:
                return {"success": False, "message": "压缩包中未找到支持格式的文件"}

            results = []
            for name in novel_files[:100]:
                try:
                    content = zf.read(name)
                    text, format_info = extract_text(file_content=content, filename=name)
                    if text and len(text.strip()) >= 50:
                        results.append({
                            "filename": name,
                            "text": text,
                            "format_info": format_info,
                            "word_count": len(text)
                        })
                except Exception as e:
                    logger.warning(f"解压文件 {name} 失败: {e}")

            zf.close()

            if not results:
                return {"success": False, "message": "压缩包中的文件无法提取有效文本"}

            return {
                "success": True,
                "is_archive": True,
                "archive_name": filename,
                "files": results,
                "total_files": len(results)
            }

        except Exception as e:
            return {"success": False, "message": f"ZIP解压失败: {str(e)[:200]}"}

    else:
        return {
            "success": False,
            "message": f"暂不支持{ext}格式压缩包，请先解压后使用目录导入"
        }
