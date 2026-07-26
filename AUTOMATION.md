# 자동화 설정

## 흐름

```
이슈 작성 + 'ai-dev' 라벨
        ↓
  AI가 구현 → PR 생성          ← BOT_PAT 필요 (아래 참고)
        ↓
  ┌─────┴─────┬──────────────┐
계약 검사   자기 페르소나   상대 페르소나
(기계)      리뷰            리뷰
```

## 필요한 시크릿 2개

두 레포 **모두**에 넣어야 한다.

### 1. CLAUDE_CODE_OAUTH_TOKEN — API 키 대신 구독으로

Claude Pro/Max 구독이 있으면 별도 API 키 없이 구독 quota를 쓴다.
로컬에서 한 줄이면 발급된다 (유효기간 1년):

```bash
claude setup-token
```

출력된 토큰을 등록:

```bash
gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo superpangE/gongmojun-backend
gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo superpangE/gongmojun-frontend
```

> 구독이 없다면 대신 API 키를 쓸 수 있다. 그 경우
> 워크플로우의 `claude_code_oauth_token:` 을 `anthropic_api_key:` 로 바꾸고
> `ANTHROPIC_API_KEY` 시크릿을 등록하면 된다 (종량제 과금).

### 2. BOT_PAT — 이게 없으면 리뷰가 안 돈다

GitHub 공식 문서:

> Events triggered by the `GITHUB_TOKEN` will not create a new workflow run

기본 토큰으로 PR을 만들면 `pull_request` 이벤트가 발생해도 리뷰 워크플로우가
실행되지 않는다. 무한루프 방지 장치라 우회가 아니라 정석대로 PAT를 써야 한다.

https://github.com/settings/tokens?type=beta 에서 **Fine-grained token** 발급:

- Repository access: `gongmojun-backend`, `gongmojun-frontend` **둘 다** 선택
  (교차 리뷰에서 상대 레포를 읽어야 한다)
- Permissions:
  - Contents: **Read and write**
  - Pull requests: **Read and write**
  - Issues: **Read and write**
- Expiration: 공모전 종료일 이후로

```bash
gh secret set BOT_PAT --repo superpangE/gongmojun-backend
gh secret set BOT_PAT --repo superpangE/gongmojun-frontend
```

## 동작 확인

```bash
gh issue create --repo superpangE/gongmojun-backend \
  --label ai-dev \
  --title "[feat] 서버 시간 조회 API" \
  --body "GET /now 로 현재 서버 시간을 ISO8601 로 반환. 완료 조건: 200과 {\"now\": \"...\"} 형식 응답, 테스트 통과."
```

확인할 것:

1. Actions 탭에 "Issue → PR" 실행됨
2. 몇 분 뒤 PR 생성됨
3. **PR에 리뷰 워크플로우가 자동으로 붙는지** ← 여기가 핵심.
   안 붙으면 BOT_PAT 설정이 잘못된 것이다.

## 비용 감각

PR 하나당 리뷰 job이 2개 돈다 (자기 + 상대 페르소나). 이슈→PR까지 합치면
작업 하나에 호출이 3회.

OAuth 토큰을 쓰면 **추가 요금은 없고 구독 quota를 쓴다.** 대신 quota를
다 쓰면 로컬에서 Claude Code 쓰는 것도 같이 막히니, 초반엔 `ai-dev`
라벨을 아껴 쓰다가 감이 잡히면 늘리는 걸 권한다.

레포가 public이라 GitHub Actions 실행 시간은 무료다.

리뷰가 시끄러우면 워크플로우의 prompt에서 "아래만 본다" 목록을 줄여라.
페르소나가 넓게 볼수록 노이즈가 늘고, 노이즈가 늘면 안 읽게 된다.
