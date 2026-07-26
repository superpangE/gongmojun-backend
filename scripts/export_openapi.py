"""FastAPI 앱에서 openapi.yaml 을 뽑아 레포 루트에 쓴다.

이 파일이 프론트와의 '계약'이다. CI가 매 PR마다 재생성해서
코드와 스펙이 어긋나면 실패시킨다.
"""

import pathlib
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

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
