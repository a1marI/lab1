from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request, HTTPException
from typing import Callable
import time

limiter = Limiter(key_func=get_remote_address)


async def rate_limit_middleware(request: Request, call_next: Callable):
    """Middleware для rate limiting с кастомными заголовками"""
    response = await call_next(request)

    # Добавляем заголовки rate limiting
    if hasattr(request.state, "rate_limit"):
        response.headers["X-Limit-Remaining"] = str(request.state.rate_limit.remaining)
        response.headers["Retry-After"] = str(request.state.rate_limit.retry_after)

    return response