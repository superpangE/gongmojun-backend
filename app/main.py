from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

KST = timezone(timedelta(hours=9), name="KST")

app = FastAPI(
    title="gongmojun API",
    version="0.1.0",
    description="공공데이터 공모전 백엔드",
)

# 프론트 로컬 개발용. 배포 시 실제 도메인으로 좁힐 것.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/now")
def now() -> dict[str, str]:
    return {"now": datetime.now(KST).replace(microsecond=0).isoformat()}
