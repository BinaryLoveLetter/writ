"""
日志配置模块
"""
import logging
from pathlib import Path
from config import config


def setup_logging(log_level: int = logging.INFO):
    """
    配置日志系统
    
    Args:
        log_level: 日志级别
    """
    # 确保日志目录存在
    config.logs_dir.mkdir(parents=True, exist_ok=True)
    
    # 日志格式
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    # 创建logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # 清除现有handlers
    root_logger.handlers.clear()
    
    # 文件handler
    file_handler = logging.FileHandler(
        config.logs_dir / "app.log",
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(logging.Formatter(log_format, date_format))
    root_logger.addHandler(file_handler)
    
    # 控制台handler（只显示WARNING及以上）
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(logging.Formatter(log_format, date_format))
    root_logger.addHandler(console_handler)
    
    # 抑制第三方库的过多日志
    logging.getLogger('litellm').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    获取logger实例
    
    Args:
        name: logger名称
    
    Returns:
        Logger实例
    """
    return logging.getLogger(name)
