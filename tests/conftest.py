"""테스트 전용 환경 설정.

app.main 이 import 되는 순간 JWT_SECRET 을 검사하고 DB 파일을 여니,
그 전에 반드시 환경변수를 세팅해야 한다. conftest.py 는 같은 디렉터리의
테스트 모듈보다 먼저 로드되므로 여기서 처리한다.

실제 DB 파일(app.db)은 절대 건드리지 않고 임시 파일을 사용한다.
"""

import os
import tempfile

os.environ["JWT_SECRET"] = "test-only-secret-do-not-use-in-production"

_tmp_db_fd, _tmp_db_path = tempfile.mkstemp(prefix="gongmojun-test-", suffix=".db")
os.close(_tmp_db_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db_path}"

os.environ["KAKAO_CLIENT_ID"] = "test-kakao-client-id"
os.environ["KAKAO_REDIRECT_URI"] = "http://localhost:3000/auth/kakao"
# KAKAO_CLIENT_SECRET 은 일부러 세팅하지 않는다: 비어 있을 때
# client_secret 파라미터를 아예 안 보내는 경로도 기본 실행으로 커버하기 위함.
