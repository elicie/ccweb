# Docker 이미지 설정 가이드

## 개요
이 프로젝트는 Claude Code와 Codex CLI를 위한 별도의 Docker 이미지를 사용합니다. 각 이미지는 사용자별 인증 데이터 지속성을 위한 볼륨 마운트를 지원합니다.

## 필수 이미지 빌드

### 1. Claude Code 이미지 빌드
```bash
cd backend/docker
docker build -f Dockerfile.claude-automation -t claude-automation:latest .
```

### 2. Codex 이미지 빌드
```bash
cd backend/docker
docker build -f Dockerfile.codex-automation -t codex-automation:latest .
```

## 이미지 확인
빌드가 완료되면 다음 명령어로 이미지를 확인할 수 있습니다:

```bash
docker images | grep automation
```

예상 출력:
```
claude-automation    latest    <image_id>    <time>    <size>
codex-automation     latest    <image_id>    <time>    <size>
```

## 수동 테스트 (선택사항)

### Claude 컨테이너 테스트
```bash
docker run -it --rm claude-automation:latest bash
# 컨테이너 내에서 Claude 설치 확인
claude --version
```

### Codex 컨테이너 테스트
```bash
docker run -it --rm codex-automation:latest bash
# 컨테이너 내에서 Codex 설치 확인
codex --version
```

## 볼륨 마운트 구조

각 이미지는 사용자별 데이터 지속성을 위해 다음 볼륨을 마운트합니다:

### Claude 이미지
- `/root/.claude` - Claude CLI 인증 데이터
- `/workspace` - 사용자 작업 공간

### Codex 이미지
- `/root/.openai` - OpenAI 인증 데이터
- `/root/.config/openai` - OpenAI 설정 파일
- `/workspace` - 사용자 작업 공간

## 주의사항

1. **이미지 빌드 순서**: 두 이미지 모두 빌드해야 웹 서비스가 정상 작동합니다.
2. **네트워크 접근**: 컨테이너는 외부 API 접근이 필요하므로 네트워크 연결을 확인하세요.
3. **권한 설정**: Docker 데몬이 실행 중이고 사용자에게 Docker 권한이 있는지 확인하세요.
4. **디스크 공간**: 각 이미지는 약 1-2GB 크기이므로 충분한 디스크 공간을 확보하세요.

## 문제 해결

### 이미지 빌드 실패
```bash
# Docker 캐시 클리어 후 재빌드
docker system prune -f
docker build --no-cache -f Dockerfile.claude-automation -t claude-automation:latest .
```

### 컨테이너 실행 오류
```bash
# 실행 중인 컨테이너 확인
docker ps -a

# 로그 확인
docker logs <container_id>
```

### 이미지 삭제 (필요시)
```bash
# 특정 이미지 삭제
docker rmi claude-automation:latest
docker rmi codex-automation:latest

# 사용하지 않는 이미지 전체 삭제
docker image prune -a
```