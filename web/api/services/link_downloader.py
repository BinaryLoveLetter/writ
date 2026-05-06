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
import socket
import zipfile
import tempfile
from ipaddress import ip_address, ip_network
from pathlib import Path
from typing import Optional, Tuple, List
from urllib.parse import urlparse

import httpx

from web.api.services.text_extractor import extract_text, SUPPORTED_EXTENSIONS
from web.database import fetch_one

logger = logging.getLogger(__name__)

DOWNLOAD_TIMEOUT = 120
MAX_DOWNLOAD_SIZE = 200 * 1024 * 1024

PRIVATE_NETWORKS = [
    ip_network("10.0.0.0/8"),
    ip_network("172.16.0.0/12"),
    ip_network("192.168.0.0/16"),
    ip_network("127.0.0.0/8"),
    ip_network("169.254.0.0/16"),
    ip_network("0.0.0.0/8"),
]


def _is_safe_url(url: str) -> Tuple[bool, str]:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, f"不支持的协议: {parsed.scheme}"
    hostname = parsed.hostname
    if not hostname:
        return False, "URL缺少主机名"
    try:
        ip_str = socket.gethostbyname(hostname)
        addr = ip_address(ip_str)
        for network in PRIVATE_NETWORKS:
            if addr in network:
                return False, f"禁止访问内网地址: {hostname}"
    except socket.gaierror:
        return False, f"无法解析主机名: {hostname}"
    except Exception as e:
        return False, f"URL校验失败: {str(e)[:100]}"
    return True, ""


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

    safe, reason = _is_safe_url(real_url)
    if not safe:
        return {"success": False, "link_type": "http", "message": f"URL安全校验失败: {reason}"}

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
        follow_redirects=False,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    ) as client:
        current_url = url
        for _ in range(6):
            safe, reason = _is_safe_url(current_url)
            if not safe:
                raise Exception(f"重定向目标安全校验失败: {reason}")
            response = await client.get(current_url)
            if response.status_code in (301, 302, 303, 307, 308):
                redirect_url = response.headers.get("location", "")
                if redirect_url:
                    from urllib.parse import urljoin
                    current_url = urljoin(current_url, redirect_url)
                    continue
                raise Exception("重定向缺少location头")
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

            if len(response.content) > MAX_DOWNLOAD_SIZE:
                raise Exception(f"文件超过{MAX_DOWNLOAD_SIZE // 1024 // 1024}MB限制")

            return filename, response.content

        raise Exception("重定向次数超过限制")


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
            with zipfile.ZipFile(io.BytesIO(file_content)) as zf:
                novel_files = [
                    name for name in zf.namelist()
                    if Path(name).suffix.lower() in SUPPORTED_EXTENSIONS
                    and not name.startswith('__MACOSX')
                    and not Path(name).name.startswith('.')
                    and '..' not in Path(name).parts
                    and not Path(name).is_absolute()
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
