"""应用层请求限流（P5）。

单进程部署（uvicorn --workers 1）下使用线程安全的内存滑动窗口日志：
  * 精确记录窗口内的请求时间戳，不会出现固定窗口边界双倍突发；
  * 无 Redis/数据库依赖，重启后清零（可接受：限流是流量保护而非计费事实）；
  * 只统计请求发起，不跟踪 SSE 长连接持续时间，不影响队列轮询与状态恢复。

客户端来源识别：
  * 默认使用 ASGI 连接的 peer 地址；
  * 只有 peer 是本机回环地址（部署中的 Caddy 反代场景）才信任
    X-Forwarded-For 的第一个地址，避免公网直连伪造请求头绕过限流。
"""

from __future__ import annotations

from collections import deque
from threading import Lock
from time import monotonic

from fastapi import Request

from app import config
from app.core.errors import RATE_LIMIT, AppError

_TRUSTED_PROXIES = {"127.0.0.1", "::1", "localhost", "testclient"}


class SlidingWindowLimiter:
    """按 key 隔离的滑动窗口限流器；容器实例挂在 app.state 上，便于测试隔离。"""

    def __init__(self) -> None:
        self._lock = Lock()
        self._hits: dict[str, deque[float]] = {}

    def check(
        self,
        key: str,
        limit: int,
        window_seconds: float,
        *,
        now: float | None = None,
    ) -> float | None:
        """检查并记录一次请求；允许返回 None，超限返回建议等待秒数（不记录本次）。"""
        if limit <= 0 or window_seconds <= 0:
            return None
        current = monotonic() if now is None else now
        cutoff = current - window_seconds
        with self._lock:
            queue = self._hits.get(key)
            if queue is None:
                queue = deque()
                self._hits[key] = queue
            while queue and queue[0] <= cutoff:
                queue.popleft()
            if len(queue) >= limit:
                wait = window_seconds - (current - queue[0])
                return max(0.001, wait)
            queue.append(current)
            # 防止长期运行 key 过多（过期 key 在再次访问时清理，这里做大扫除）
            if len(self._hits) > 10_000:
                self._prune(current - max(window_seconds, config.RATE_LIMIT_WINDOW_SECONDS))
        return None

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def _prune(self, cutoff: float) -> None:
        stale = [key for key, queue in self._hits.items() if not queue or queue[-1] <= cutoff]
        for key in stale:
            del self._hits[key]


def client_ip(request: Request) -> str:
    peer = request.client.host if request.client else "unknown"
    if peer in _TRUSTED_PROXIES:
        forwarded = request.headers.get("x-forwarded-for", "")
        first = forwarded.split(",", 1)[0].strip()
        if first:
            return first
        real_ip = request.headers.get("x-real-ip", "").strip()
        if real_ip:
            return real_ip
    return peer


def _limiter(request: Request) -> SlidingWindowLimiter:
    limiter = getattr(request.app.state, "rate_limiter", None)
    if limiter is None:
        limiter = SlidingWindowLimiter()
        request.app.state.rate_limiter = limiter
    return limiter


def enforce(
    request: Request,
    scope: str,
    *,
    limit: int,
    user_id: int | None = None,
    identity: str | None = None,
) -> None:
    """执行一次限流检查；超限抛 AppError(42901, HTTP 429)。"""
    window = float(config.RATE_LIMIT_WINDOW_SECONDS)
    if user_id is not None:
        subject = f"u:{user_id}"
    else:
        ip = client_ip(request)
        subject = f"ip:{ip}" + (f":{identity.lower()}" if identity else "")
    retry_after = _limiter(request).check(f"{scope}:{subject}", limit, window)
    if retry_after is not None:
        raise AppError(
            RATE_LIMIT,
            "请求过于频繁，请稍后再试",
            detail={"retry_after_s": max(1, int(retry_after + 0.999))},
            status=429,
        )
