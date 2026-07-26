# gongmojun-backend

공공데이터 공모전 백엔드. FastAPI + Python 3.12.

## 로컬 실행

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
```

http://localhost:8000/docs 에서 API 문서 확인.

## API 계약

`openapi.yaml` 이 프론트엔드와의 계약이다. 엔드포인트를 바꿨다면:

```bash
python scripts/export_openapi.py
```

CI가 `--check` 로 코드와 스펙이 어긋나는지 검사하므로, 갱신하지 않으면 PR이 실패한다.

## 자동화

- 이슈에 `ai-dev` 라벨 → AI가 구현하고 PR 생성
- PR 생성 → 백엔드 페르소나(자기 리뷰) + 프론트 페르소나(계약 위반 검사)

설정은 [AUTOMATION.md](AUTOMATION.md) 참고.
