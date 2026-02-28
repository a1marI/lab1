from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader
from starlette.status import HTTP_403_FORBIDDEN

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Простая база данных API ключей (в реальном проекте использовать БД)
API_KEYS = {
    "task_user_123": {"user_id": 1, "name": "User 1"},
    "task_user_456": {"user_id": 2, "name": "User 2"},
}


def verify_api_key(api_key: str) -> Optional[dict]:
    """Проверка API ключа"""
    return API_KEYS.get(api_key)


async def get_current_user(api_key: str = Security(api_key_header)):
    """Получение текущего пользователя по API ключу"""
    if not api_key:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="API ключ не предоставлен"
        )

    user = verify_api_key(api_key)
    if not user:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="Недействительный API ключ"
        )

    return user