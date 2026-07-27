"""FastAPI 앱에서 openapi.yaml 을 뽑아 레포 루트에 쓴다.

이 파일이 프론트와의 '계약'이다. CI가 매 PR마다 재생성해서
코드와 스펙이 어긋나면 실패시킨다.
"""

import os
import pathlib
import sys
import tempfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

# 스펙을 뽑는 데는 실제 시크릿이 필요 없다. 앱 import 만 통과하면 된다.
# 실제 값이 있으면 그대로 두고, 없을 때만 더미를 채운다 (CI 에는 시크릿이 없다).
os.environ.setdefault("JWT_SECRET", "dummy-for-openapi-export")
# app import 시 init_db() 가 도므로 임시 경로로 보낸다 (레포에 app.db 를 남기지 않는다).
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.gettempdir()}/openapi-export.db")

from app.main import app  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent.parent / "openapi.yaml"


def main() -> None:
    spec = yaml.safe_dump(app.openapi(), allow_unicode=True, sort_keys=False)
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != spec:
            print("openapi.yaml 이 코드와 다릅니다. 아래를 실행하세요:")
            print("  python scripts/export_openapi.py")
            sys.exit(1)
        print("openapi.yaml 최신 상태")
        return
    OUT.write_text(spec)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
