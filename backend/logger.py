"""
日志模块
提供统一的日志记录功能
"""

import logging
import sys
import os
from datetime import datetime
from typing import Optional

from config import settings, get_log_file_path


class ColoredFormatter(logging.Formatter):
    """带颜色的日志格式化器"""
    
    # ANSI颜色代码
    COLORS = {
        'DEBUG': '\033[36m',      # 青色
        'INFO': '\033[32m',       # 绿色
        'WARNING': '\033[33m',    # 黄色
        'ERROR': '\033[31m',      # 红色
        'CRITICAL': '\033[35m',   # 紫色
        'RESET': '\033[0m'        # 重置
    }
    
    def format(self, record):
        # 保存原始levelname
        original_levelname = record.levelname
        
        # 添加颜色
        if sys.platform != 'win32' or 'ANSICON' in os.environ:
            color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
            record.levelname = f"{color}{record.levelname}{self.COLORS['RESET']}"
        
        result = super().format(record)
        
        # 恢复原始levelname
        record.levelname = original_levelname
        return result


def setup_logger(
    name: str = "legal_ai",
    level: Optional[str] = None,
    log_file: Optional[str] = None
) -> logging.Logger:
    """
    设置日志记录器
    
    Args:
        name: 日志记录器名称
        level: 日志级别
        log_file: 日志文件路径
    
    Returns:
        配置好的日志记录器
    """
    logger = logging.getLogger(name)
    
    # 避免重复配置
    if logger.handlers:
        return logger
    
    # 设置日志级别
    log_level = level or settings.LOG_LEVEL
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # 创建格式化器
    formatter = ColoredFormatter(settings.LOG_FORMAT)
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器
    file_path = log_file or get_log_file_path()
    if file_path:
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        file_handler = logging.FileHandler(file_path, encoding='utf-8')
        file_handler.setFormatter(logging.Formatter(settings.LOG_FORMAT))
        logger.addHandler(file_handler)
    
    return logger


# 全局日志记录器
logger = setup_logger()


# 便捷函数
def get_logger(name: str = None) -> logging.Logger:
    """获取日志记录器"""
    if name:
        return logging.getLogger(f"legal_ai.{name}")
    return logger


class RequestLogger:
    """请求日志记录器"""
    
    def __init__(self):
        self.logger = get_logger("request")
    
    def log_request(self, method: str, path: str, client_ip: str, duration_ms: float, status_code: int):
        """记录请求信息"""
        self.logger.info(
            f"[{method}] {path} - {status_code} - {client_ip} - {duration_ms:.2f}ms"
        )
    
    def log_error(self, method: str, path: str, client_ip: str, error: str):
        """记录错误请求"""
        self.logger.error(
            f"[{method}] {path} - ERROR - {client_ip} - {error}"
        )


# 请求日志记录器实例
request_logger = RequestLogger()
