import os
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

KST = timezone(timedelta(hours=9), name="KST")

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
