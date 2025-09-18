# Claude Code Web

**Claude Code**와 **OpenAI Codex** 자동화 작업을 실행할 수 있는 모던 웹 인터페이스입니다. FastAPI 백엔드와 Next.js 15.5.3 프론트엔드로 구축되었습니다.

## 주요 기능

-   🤖 **듀얼 AI 지원**: Claude Code와 OpenAI Codex 중 선택 가능
-   🔗 **GitHub 통합**: 원활한 레포지토리 클론과 PR 생성
-   🐳 **컨테이너화된 실행**: 안전한 Docker 기반 코드 실행
-   🎨 **모던 UI**: Next.js 15.5.3 + TailwindCSS 4.1 + shadcn/ui
-   ⚡ **실시간 업데이트**: 라이브 작업 상태 모니터링
-   📊 **작업 관리**: 완전한 프로젝트 및 작업 조직화

## 아키텍처

```
claude-code-web/
├── backend/                 # FastAPI 백엔드
│   ├── app/
│   │   ├── main.py         # FastAPI 애플리케이션
│   │   ├── models/task.py  # Pydantic 모델
│   │   ├── routers/tasks.py# API 엔드포인트
│   │   ├── core/config.py  # 설정 관리
│   │   └── core/dependencies.py
│   ├── requirements.txt    # Python 의존성
│   ├── Dockerfile         # 백엔드 Docker 설정
│   └── .env.example       # 환경변수 예시
├── frontend/               # Next.js 15.5.3 프론트엔드
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx   # 메인 페이지
│   │   │   └── globals.css # TailwindCSS 4.1 + shadcn/ui
│   │   ├── components/ui/button.tsx # shadcn/ui 컴포넌트
│   │   └── lib/utils.ts   # 유틸리티
│   ├── package.json       # Node.js 의존성
│   ├── tailwind.config.ts # Tailwind 설정
│   ├── Dockerfile         # 프론트엔드 Docker 설정
│   └── .env.example       # 환경변수 예시
├── docker-compose.yml     # 전체 스택 실행
└── README.md             # 프로젝트 문서
```

## 기술 스택

### 백엔드

-   **FastAPI** - 모던 Python 웹 프레임워크
-   **Supabase** - 데이터베이스 및 실시간 구독
-   **Docker** - 컨테이너화된 AI 실행
-   **PyGithub** - GitHub API 통합

### 프론트엔드

-   **Next.js 15.5.3** - App Router를 사용한 React 프레임워크
-   **TailwindCSS 4.1** - 유틸리티 우선 CSS 프레임워크
-   **shadcn/ui** - 아름답고 접근 가능한 UI 컴포넌트
-   **Lucide React** - 모던 아이콘 라이브러리

## 빠른 시작

### 사전 요구사항

-   Python 3.8+
-   Node.js 18+
-   Docker
-   GitHub Personal Access Token
-   Supabase 프로젝트
-   Anthropic API Key (Claude 사용 시)
-   OpenAI API Key (Codex 사용 시)

### 백엔드 설정

1. **의존성 설치**:

    ```bash
    cd backend
    pip install -r requirements.txt
    ```

2. **환경 설정**:

    ```bash
    cp .env.example .env
    # .env 파일을 편집하여 실제 값 입력
    ```

3. **서버 실행**:
    ```bash
    uvicorn app.main:app --reload --port 8000
    ```

### 프론트엔드 설정

1. **의존성 설치**:

    ```bash
    cd frontend
    npm install
    ```

2. **개발 서버 시작**:

    ```bash
    npm run dev
    ```

3. **애플리케이션 접속**:
    - 프론트엔드: http://localhost:3000
    - 백엔드 API: http://localhost:8000
    - API 문서: http://localhost:8000/docs

## 환경 변수

### 백엔드 (.env)

```env
# 데이터베이스
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key

# AI 모델
ANTHROPIC_API_KEY=your_anthropic_key
OPENAI_API_KEY=your_openai_key

# Docker 이미지
CLAUDE_CONTAINER_IMAGE=claude-code-automation:latest
CODEX_CONTAINER_IMAGE=codex-automation:latest

# 서버
PORT=8000
DEBUG=true
```

### 프론트엔드

`frontend/.env.local` 파일 생성:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

## API 엔드포인트

### 작업 관리

-   `POST /api/tasks` - 새 자동화 작업 시작
-   `GET /api/tasks/{task_id}` - 작업 상태 조회
-   `GET /api/tasks` - 모든 작업 목록
-   `POST /api/tasks/{task_id}/pr` - 풀 리퀘스트 생성

### GitHub 통합

-   `POST /api/validate-token` - GitHub 토큰 유효성 검증

### 헬스체크

-   `GET /api/health` - 헬스체크

## Docker 설정

### 컨테이너 이미지 빌드

Claude Code용:

```bash
docker build -t claude-code-automation:latest -f docker/claude-automation/Dockerfile .
```

OpenAI Codex용:

```bash
docker build -t codex-automation:latest -f docker/codex-automation/Dockerfile .
```

### Docker Compose로 실행

```bash
docker-compose up -d
```

## AI CLI 사용

- 위치: `backend/cli/ai_cli.py`
- 환경변수:
  - `API_BASE` (기본 `http://localhost:8000/api`)
  - `USER_ID` (기본 `demo-user`)
- 예시:
  - 에이전트 목록: `python backend/cli/ai_cli.py agents`
  - 프로젝트 생성: `python backend/cli/ai_cli.py project-create --name myproj --project-type new --cli-type claude`
  - 작업 시작: `python backend/cli/ai_cli.py task-start --prompt "Add liveness check" --repo-url https://github.com/acme/repo.git --branch main --agent claude`
  - 터미널 세션 생성: `python backend/cli/ai_cli.py terminal-create --cli-type codex`

## 데이터베이스 스키마

애플리케이션은 다음과 같은 주요 테이블을 가진 Supabase를 사용합니다:

-   **users** - 사용자 프로필 및 환경설정
-   **projects** - GitHub 레포지토리 프로젝트
-   **tasks** - 자동화 작업 기록

## 기여하기

1. 레포지토리 포크
2. 기능 브랜치 생성: `git checkout -b feature/amazing-feature`
3. 변경사항 커밋: `git commit -m 'Add amazing feature'`
4. 브랜치에 푸시: `git push origin feature/amazing-feature`
5. Pull Request 열기

## 라이선스

이 프로젝트는 MIT 라이선스에 따라 라이선스가 부여됩니다. 자세한 내용은 [LICENSE](LICENSE) 파일을 참조하세요.

## 감사의 글

-   [Claude Code](https://github.com/anthropics/claude-code) - 원본 CLI 도구
-   [OpenAI Codex](https://openai.com/blog/openai-codex/) - AI 프로그래밍 어시스턴트
-   [shadcn/ui](https://ui.shadcn.com/) - 아름다운 UI 컴포넌트
