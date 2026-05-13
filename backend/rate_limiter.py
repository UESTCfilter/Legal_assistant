"""
请求限流模块
基于滑动窗口算法实现API限流
"""

import time
from typing import Dict, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
import threading

from config import settings
from logger import get_logger

logger = get_logger("rate_limiter")


@dataclass
class RateLimitEntry:
    """限流条目"""
    requests: list = field(default_factory=list)  # 请求时间戳列表
    blocked_until: float = 0.0  # 封禁截止时间
    violation_count: int = 0  # 违规次数


class RateLimiter:
    """
    滑动窗口限流器
    
    基于客户端IP进行限流，支持：
    1. 滑动窗口限流
    2. 违规次数统计
    3. 临时封禁
    """
    
    def __init__(
        self,
        requests_per_window: int = None,
        window_seconds: int = None,
        block_duration_seconds: int = 300  # 封禁5分钟
    ):
        self.requests_per_window = requests_per_window or settings.RATE_LIMIT_REQUESTS
        self.window_seconds = window_seconds or settings.RATE_LIMIT_WINDOW
        self.block_duration = block_duration_seconds
        
        # 存储每个客户端的请求历史
        self._storage: Dict[str, RateLimitEntry] = defaultdict(RateLimitEntry)
        self._lock = threading.RLock()
        
        logger.info(
            f"限流器初始化: {self.requests_per_window}请求/{self.window_seconds}秒"
        )
    
    def is_allowed(self, client_id: str) -> Tuple[bool, Dict]:
        """
        检查请求是否允许
        
        Args:
            client_id: 客户端标识（通常是IP地址）
        
        Returns:
            (是否允许, 限流信息字典)
        """
        if not settings.RATE_LIMIT_ENABLED:
            return True, {"enabled": False}
        
        with self._lock:
            now = time.time()
            entry = self._storage[client_id]
            
            # 检查是否被封禁
            if now < entry.blocked_until:
                remaining_block = int(entry.blocked_until - now)
                return False, {
                    "allowed": False,
                    "blocked": True,
                    "remaining_block_seconds": remaining_block,
                    "reason": "请求过于频繁，请稍后再试"
                }
            
            # 清理过期请求
            cutoff = now - self.window_seconds
            entry.requests = [t for t in entry.requests if t > cutoff]
            
            # 检查是否超过限制
            if len(entry.requests) >= self.requests_per_window:
                # 增加违规次数
                entry.violation_count += 1
                
                # 如果违规次数过多，临时封禁
                if entry.violation_count >= 3:
                    entry.blocked_until = now + self.block_duration
                    entry.violation_count = 0
                    logger.warning(f"客户端 {client_id} 因频繁违规被封禁 {self.block_duration} 秒")
                    return False, {
                        "allowed": False,
                        "blocked": True,
                        "remaining_block_seconds": self.block_duration,
                        "reason": "请求过于频繁，已被临时封禁"
                    }
                
                # 计算重置时间
                oldest_request = entry.requests[0] if entry.requests else now
                reset_in = int(self.window_seconds - (now - oldest_request)) + 1
                
                return False, {
                    "allowed": False,
                    "blocked": False,
                    "limit": self.requests_per_window,
                    "remaining": 0,
                    "reset_in_seconds": reset_in,
                    "reason": f"请求过于频繁，请等待 {reset_in} 秒后重试"
                }
            
            # 允许请求
            entry.requests.append(now)
            remaining = self.requests_per_window - len(entry.requests)
            
            return True, {
                "allowed": True,
                "limit": self.requests_per_window,
                "remaining": remaining,
                "reset_in_seconds": self.window_seconds
            }
    
    def get_status(self, client_id: str) -> Dict:
        """获取客户端的限流状态"""
        with self._lock:
            now = time.time()
            entry = self._storage.get(client_id)
            
            if not entry:
                return {
                    "limit": self.requests_per_window,
                    "remaining": self.requests_per_window,
                    "reset_in_seconds": 0,
                    "blocked": False
                }
            
            # 清理过期请求
            cutoff = now - self.window_seconds
            valid_requests = [t for t in entry.requests if t > cutoff]
            
            remaining = self.requests_per_window - len(valid_requests)
            
            return {
                "limit": self.requests_per_window,
                "remaining": max(0, remaining),
                "reset_in_seconds": self.window_seconds if valid_requests else 0,
                "blocked": now < entry.blocked_until,
                "blocked_until": entry.blocked_until if now < entry.blocked_until else None,
                "violation_count": entry.violation_count
            }
    
    def reset(self, client_id: str):
        """重置客户端的限流状态"""
        with self._lock:
            if client_id in self._storage:
                del self._storage[client_id]
                logger.info(f"重置客户端 {client_id} 的限流状态")
    
    def cleanup(self, max_idle_seconds: int = 3600):
        """清理长时间无请求的客户端数据"""
        with self._lock:
            now = time.time()
            to_remove = []
            
            for client_id, entry in self._storage.items():
                # 检查最近请求时间
                if entry.requests:
                    last_request = max(entry.requests)
                    if now - last_request > max_idle_seconds:
                        to_remove.append(client_id)
                elif now > entry.blocked_until:
                    # 没有请求且不在封禁期
                    to_remove.append(client_id)
            
            for client_id in to_remove:
                del self._storage[client_id]
            
            if to_remove:
                logger.debug(f"清理了 {len(to_remove)} 个过期客户端")


# 全局限流器实例
rate_limiter = RateLimiter()


# FastAPI依赖函数
async def check_rate_limit(request) -> Tuple[bool, Dict]:
    """
    FastAPI依赖：检查请求限流
    
    用法:
        @app.get("/some-endpoint")
        async def endpoint(request: Request, rate_limit: Tuple[bool, Dict] = Depends(check_rate_limit)):
            allowed, info = rate_limit
            if not allowed:
                raise HTTPException(status_code=429, detail=info["reason"])
            return {"message": "success"}
    """
    # 获取客户端IP
    client_ip = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        client_ip = forwarded.split(",")[0].strip()
    
    return rate_limiter.is_allowed(client_ip)


def get_rate_limit_headers(info: Dict) -> Dict[str, str]:
    """生成限流相关的响应头"""
    headers = {}
    if info.get("enabled", True):
        headers["X-RateLimit-Limit"] = str(info.get("limit", 0))
        headers["X-RateLimit-Remaining"] = str(info.get("remaining", 0))
        headers["X-RateLimit-Reset"] = str(info.get("reset_in_seconds", 0))
        if info.get("blocked"):
            headers["Retry-After"] = str(info.get("reset_in_seconds", 60))
    return headers
