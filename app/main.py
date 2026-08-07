import os
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app import auth, db, kakao
from app.deps import get_current_user, get_current_user_optional
from app.schemas import KakaoLoginIn, MeStatusOut, TokenOut, UserOut

KST = timezone(timedelta(hours=9), name="KST")

# JWT_SECRET 이 없으면 앱이 시작 시점에 명확한 에러로 죽는다 (조용히 기본값을 쓰지 않는다).
auth.get_jwt_secret()

# 앱 시작 시 users 테이블이 없으면 생성한다.
db.init_db()

app = FastAPI(
    title="gongmojun API",
    version="0.1.0",
    description="공공데이터 공모전 백엔드",
)

# 배포 환경에서는 FRONTEND_ORIGIN 으로 실제 도메인을 넣는다.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/now")
def now() -> dict[str, str]:
    return {"now": datetime.now(KST).replace(microsecond=0).isoformat()}


@app.post("/auth/kakao", response_model=TokenOut)
async def login_kakao(payload: KakaoLoginIn) -> dict:
    try:
        kakao_access_token = await kakao.exchange_code_for_token(payload.code)
        profile = await kakao.fetch_profile(kakao_access_token)
    except kakao.KakaoAuthRejected as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except kakao.KakaoUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    user = db.get_user_by_provider("kakao", profile["id"])
    if user is None:
        user = db.create_user(provider="kakao", provider_id=profile["id"], nickname=profile["nickname"])

    token = auth.create_access_token(user["id"])
    return {"access_token": token, "token_type": "bearer"}


@app.get("/me", response_model=UserOut)
def me(user: dict = Depends(get_current_user)) -> dict:
    return user


@app.get("/me/status", response_model=MeStatusOut, response_model_exclude_none=True)
def me_status(user: dict | None = Depends(get_current_user_optional)) -> dict:
    if user is None:
        return {"logged_in": False}
    return {"logged_in": True, "user": user}
