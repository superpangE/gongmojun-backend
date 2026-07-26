// NAS 안의 Jenkins 가 GitHub 을 폴링한다.
// webhook 이 아니라 폴링인 이유: NAS 에 인바운드 포트를 열지 않기 위해서다.
pipeline {
    agent any

    triggers {
        // 5분마다 main 브랜치에 새 커밋이 있는지 확인
        pollSCM('H/5 * * * *')
    }

    options {
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    stages {
        stage('Test') {
            steps {
                // 테스트는 컨테이너 안에서 돌린다. NAS 에 파이썬을 깔 필요가 없다.
                sh '''
                    docker run --rm -v "$PWD":/src -w /src python:3.12-slim sh -c "
                        pip install --no-cache-dir -q -r requirements.txt &&
                        pytest -q &&
                        python scripts/export_openapi.py --check
                    "
                '''
            }
        }

        stage('Build') {
            steps {
                sh 'docker build -t gongmojun-backend:latest .'
            }
        }

        stage('Deploy') {
            steps {
                // compose 파일이 백엔드 레포에 있으므로 여기서 두 서비스를 함께 올린다.
                // 프론트 이미지가 아직 없으면 그 서비스만 실패하므로 백엔드만 지정한다.
                sh 'docker compose up -d --no-deps backend'
            }
        }
    }

    post {
        success {
            // 배포 후 실제로 살아있는지 확인. 컨테이너가 떠도 앱이 죽을 수 있다.
            sh '''
                for i in $(seq 1 10); do
                    if curl -fsS http://localhost:8000/health; then
                        echo "\nhealth check ok"
                        exit 0
                    fi
                    sleep 3
                done
                echo "health check 실패 - 롤백이 필요할 수 있음"
                exit 1
            '''
        }
        failure {
            sh 'docker compose logs --tail=50 backend || true'
        }
    }
}
