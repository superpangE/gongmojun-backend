"""로그인 여부 판별용 FastAPI 의존성 2종.

- get_current_user: 로그인 필수. 토큰이 없거나 유효하지 않으면 401.
- get_current_user_optional: 로그인 선택. 토큰이 없으면 None.
  단, 토큰이 있는데 유효하지 않으면 조용히 None 으로 넘기지 않고 401.
"""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import auth, db

_bearer_scheme = HTTPBearer(auto_error=False)


def _resolve_user(token: str) -> dict:
    try:
        payload = auth.decode_access_token(token)
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="유효하지 않은 토큰입니다."
        )

    user = db.get_user_by_id(payload["user_id"])
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="사용자를 찾을 수 없습니다."
        )
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="인증이 필요합니다."
        )
    return _resolve_user(credentials.credentials)


def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict | None:
    if credentials is None:
        return None
    return _resolve_user(credentials.credentials)
