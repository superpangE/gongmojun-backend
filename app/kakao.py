"""카카오 OAuth 연동.

인가코드를 카카오 액세스 토큰으로 교환하고, 그 토큰으로 프로필을 조회한다.
카카오 액세스 토큰은 프로필 조회에만 쓰고 버린다 (DB에 저장하지 않는다).

_transport_override 는 테스트에서 실제 네트워크 호출 없이 httpx.MockTransport
로 카카오 서버 응답을 흉내내기 위한 것이다 (기본값 None 이면 실제 네트워크를 쓴다).
"""

import os

import httpx

TOKEN_URL = "https://kauth.kakao.com/oauth/token"
PROFILE_URL = "https://kapi.kakao.com/v2/user/me"

_transport_override: httpx.BaseTransport | None = None


class KakaoAuthRejected(Exception):
    """카카오가 인가코드/토큰을 거절했다 (401 로 매핑)."""


class KakaoUnavailable(Exception):
    """카카오 서버가 5xx 이거나 응답이 없다 (503 으로 매핑)."""


def _new_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=_transport_override)


async def exchange_code_for_token(code: str) -> str:
    data = {
        "grant_type": "authorization_code",
        "client_id": os.environ["KAKAO_CLIENT_ID"],
        "redirect_uri": os.environ["KAKAO_REDIRECT_URI"],
        "code": code,
    }
    # Client Secret 이 '사용함' 이 아닌 앱도 있으므로, 비어 있으면 아예 보내지 않는다.
    client_secret = os.getenv("KAKAO_CLIENT_SECRET")
    if client_secret:
        data["client_secret"] = client_secret

    try:
        async with _new_client() as client:
            response = await client.post(TOKEN_URL, data=data)
    except httpx.HTTPError as exc:
        raise KakaoUnavailable("카카오 인증 서버에 연결할 수 없습니다.") from exc

    if response.status_code >= 500:
        raise KakaoUnavailable("카카오 인증 서버 오류입니다.")
    if response.status_code >= 400:
        raise KakaoAuthRejected("카카오가 인가코드를 거절했습니다.")

    body = response.json()
    access_token = body.get("access_token")
    if not access_token:
        raise KakaoAuthRejected("카카오 토큰 응답에 access_token 이 없습니다.")
    return access_token


async def fetch_profile(kakao_access_token: str) -> dict:
    headers = {"Authorization": f"Bearer {kakao_access_token}"}
    try:
        async with _new_client() as client:
            response = await client.get(PROFILE_URL, headers=headers)
    except httpx.HTTPError as exc:
        raise KakaoUnavailable("카카오 프로필 조회에 실패했습니다.") from exc

    if response.status_code >= 500:
        raise KakaoUnavailable("카카오 프로필 조회 중 서버 오류입니다.")
    if response.status_code >= 400:
        raise KakaoAuthRejected("카카오가 프로필 조회를 거절했습니다.")

    body = response.json()
    kakao_id = body.get("id")
    if kakao_id is None:
        raise KakaoAuthRejected("카카오 프로필 응답에 id 가 없습니다.")

    account = body.get("kakao_account") or {}
    profile = account.get("profile") or {}
    properties = body.get("properties") or {}
    # 사용자가 닉네임 제공에 동의하지 않으면 카카오가 닉네임을 아예 내려주지 않는다.
    nickname = profile.get("nickname") or properties.get("nickname") or f"카카오사용자{kakao_id}"

    return {"id": str(kakao_id), "nickname": nickname}
