# NAS 배포 (Jenkins)

## 왜 Jenkins 인가

NAS 에 인바운드 포트를 열지 않기로 했기 때문이다. GitHub Actions 가 NAS 로
배포하려면 외부에서 SSH 가 들어와야 하는데, Jenkins 는 NAS 안에서 GitHub 을
**보러 나가는** 방식(폴링)이라 포트를 열 필요가 없다.

```
GitHub (main 머지)
    ↑ 5분마다 확인            ← 아웃바운드만. 포트 개방 불필요
Jenkins (NAS 내부)
    → 테스트 → 이미지 빌드 → docker compose up -d
```

## NAS 준비

배포 디렉터리를 만들고 compose 파일을 둔다:

```bash
mkdir -p /volume1/docker/gongmojun
cd /volume1/docker/gongmojun
```

`docker-compose.yml` 을 이 경로에 복사하고, `.env.example` 을 참고해
`.env` 를 만든다:

```bash
cp .env.example .env
# PUBLIC_DATA_API_KEY, FRONTEND_ORIGIN 값 채우기
```

`.env` 는 커밋하지 않는다. NAS 에만 둔다.

## Jenkins 잡 생성 (두 개)

각 레포마다 하나씩, **Pipeline** 타입으로 만든다.

### 백엔드 잡

1. New Item → 이름 `gongmojun-backend` → **Pipeline** 선택
2. **Pipeline** 섹션:
   - Definition: `Pipeline script from SCM`
   - SCM: `Git`
   - Repository URL: `https://github.com/superpangE/gongmojun-backend.git`
   - Branch: `*/main`
   - Script Path: `Jenkinsfile`
3. **Build Triggers** → `Poll SCM` 체크
   (주기는 Jenkinsfile 의 `pollSCM` 이 관리하므로 칸은 비워도 된다)
4. 저장

### 프론트 잡

같은 방식으로 `gongmojun-frontend` 생성. Repository URL 만 바꾼다.

추가로 **환경변수** 하나가 필요하다 (compose 파일이 백엔드 레포에 있으므로):

- 잡 설정 → Environment variables →
  `BACKEND_DEPLOY_DIR` = `/volume1/docker/gongmojun`

## 자격증명

레포가 public 이므로 **GitHub 자격증명이 필요 없다.** URL 만으로 클론된다.
나중에 private 으로 바꾸면 그때 Jenkins Credentials 에 PAT 를 등록하고
잡 설정에서 선택하면 된다.

## Jenkins 가 docker 를 쓸 수 있어야 한다

Jenkins 가 컨테이너로 돌고 있다면 호스트의 docker 소켓이 마운트되어 있어야
`docker build` 가 동작한다. Jenkins 컨테이너 설정에 아래가 있는지 확인:

```
-v /var/run/docker.sock:/var/run/docker.sock
```

없으면 `docker: command not found` 또는 `permission denied` 가 뜬다.

## 첫 배포 확인

잡 페이지에서 **Build Now** 를 눌러 수동 실행한다. 이후로는 `main` 에
머지될 때마다 5분 내로 자동 실행된다.

성공하면:

- 백엔드: `http://<NAS주소>:8000/health` → `{"status":"ok"}`
- 백엔드 문서: `http://<NAS주소>:8000/docs`
- 프론트: `http://<NAS주소>:3000`

## 전체 흐름

```
이슈 작성 (ai-dev 라벨)
   → AI 개발 → PR
   → 페르소나 교차 리뷰 (GitHub Actions)
   → 사람이 머지          ← 유일한 수동 단계
   → Jenkins 가 감지 → 배포
```
