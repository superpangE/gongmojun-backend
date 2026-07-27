"""JWT 발급/검증.

시크릿은 반드시 JWT_SECRET 환경변수에서 읽는다. 하드코딩 금지.
"""

import os
from datetime import datetime, timedelta, timezone

import jwt

ALGORITHM = "HS256"
TOKEN_TTL = timedelta(days=7)


def get_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError(
            "JWT_SECRET 환경변수가 설정되지 않았습니다. .env 에 값을 채워주세요."
        )
    return secret


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {"user_id": user_id, "iat": now, "exp": now + TOKEN_TTL}
    return jwt.encode(payload, get_jwt_secret(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """서명이 틀렸거나 만료된 토큰이면 jwt.PyJWTError 를 던진다."""
    return jwt.decode(token, get_jwt_secret(), algorithms=[ALGORITHM])
