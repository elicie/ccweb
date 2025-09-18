from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
import logging

from app.services.setup_service import SetupService

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/setup/requirements")
async def get_system_requirements():
    """시스템 요구사항 확인"""
    try:
        result = await SetupService.check_system_requirements()
        return result
    except Exception as e:
        logger.error(f"Error getting system requirements: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/setup/installation/{model}")
async def get_installation_guide(model: str):
    """설치 가이드 반환"""
    try:
        if model not in ["claude", "codex"]:
            raise HTTPException(status_code=400, detail="Invalid model. Use 'claude' or 'codex'")

        # 모델별 설치 가이드 데이터
        guides = {
            "claude": {
                "model": "claude",
                "title": "Claude Code CLI 설치",
                "installation_methods": [
                    {
                        "method": "docker_claude",
                        "name": "Claude 전용 Docker 설치",
                        "description": "Claude CLI만 포함된 Docker 컨테이너를 생성합니다 (권장)",
                        "commands": [
                            "docker build -f Dockerfile.claude-automation -t claude-automation:latest .",
                            "docker run -it claude-automation:latest claude"
                        ],
                        "supported_os": ["macOS", "Linux", "Windows"]
                    },
                    {
                        "method": "npm",
                        "name": "npm 직접 설치",
                        "description": "npm을 통해 Claude CLI를 직접 설치합니다",
                        "commands": [
                            "npm install -g @anthropic-ai/claude-code"
                        ],
                        "supported_os": ["macOS", "Linux", "Windows"]
                    }
                ],
                "verification": {
                    "command": "claude --version",
                    "expected_output": "claude version x.x.x"
                },
                "requirements": [
                    "활성화된 Anthropic 계정",
                    "Pro/Max 구독 또는 Console 크레딧",
                    "인터넷 연결"
                ],
                "troubleshooting": [
                    {
                        "issue": "인증 실패",
                        "solution": "claude 명령어 실행 후 /login으로 이메일 인증을 완료하세요"
                    },
                    {
                        "issue": "설치 권한 오류",
                        "solution": "sudo 권한이 필요할 수 있습니다. Docker 사용을 권장합니다"
                    }
                ]
            },
            "codex": {
                "model": "codex",
                "title": "Codex CLI 설치",
                "installation_methods": [
                    {
                        "method": "docker_codex",
                        "name": "Codex 전용 Docker 설치",
                        "description": "Codex CLI만 포함된 Docker 컨테이너를 생성합니다 (권장)",
                        "commands": [
                            "docker build -f Dockerfile.codex-automation -t codex-automation:latest .",
                            "docker run -it codex-automation:latest codex"
                        ],
                        "supported_os": ["macOS", "Linux", "Windows"]
                    },
                    {
                        "method": "npm",
                        "name": "npm 직접 설치",
                        "description": "npm을 통해 Codex CLI를 직접 설치합니다",
                        "commands": [
                            "npm install -g @openai/codex"
                        ],
                        "supported_os": ["macOS", "Linux", "Windows"]
                    }
                ],
                "verification": {
                    "command": "codex --version",
                    "expected_output": "codex version x.x.x"
                },
                "requirements": [
                    "OpenAI/ChatGPT 계정",
                    "Node.js 16+ (npm/yarn 사용시)",
                    "인터넷 연결"
                ],
                "troubleshooting": [
                    {
                        "issue": "인증 실패",
                        "solution": "codex 명령어 실행 후 ChatGPT 계정으로 로그인하세요"
                    },
                    {
                        "issue": "npm 권한 오류",
                        "solution": "sudo npm install -g @openai/codex 또는 Docker 사용을 권장합니다"
                    }
                ]
            }
        }

        return guides[model]

    except Exception as e:
        logger.error(f"Error getting installation guide: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/setup/check/{model}")
async def check_installation_status(model: str):
    """설치 상태 확인"""
    try:
        if model not in ["claude", "codex"]:
            raise HTTPException(status_code=400, detail="Invalid model. Use 'claude' or 'codex'")

        # 개별 모델별 Docker 이미지 상태 확인
        if model == "claude":
            docker_status = await SetupService.check_claude_image_status()
            method = "docker_claude"
        else:
            docker_status = await SetupService.check_codex_image_status()
            method = "docker_codex"

        return {
            "model": model,
            "installed": docker_status["installed"],
            "status": docker_status["status"],
            "version": docker_status.get("version", "unknown"),
            "method": method,
            "image_id": docker_status.get("image_id")
        }

    except Exception as e:
        logger.error(f"Error checking installation status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/setup/install/{model}")
async def install_cli(model: str, request: Dict[str, Any]):
    """CLI 설치 실행"""
    try:
        if model not in ["claude", "codex"]:
            raise HTTPException(status_code=400, detail="Invalid model. Use 'claude' or 'codex'")

        method = request.get("method", "docker_claude" if model == "claude" else "docker_codex")

        # Docker 기반 설치만 지원
        if not method.startswith("docker_"):
            raise HTTPException(
                status_code=400,
                detail="현재 Docker 기반 설치만 지원됩니다"
            )

        # 설치 실행
        if model == "claude":
            result = await SetupService.install_claude_cli(method)
        else:
            result = await SetupService.install_codex_cli(method)

        return {
            "model": model,
            "method": method,
            "installation_result": result
        }

    except Exception as e:
        logger.error(f"Error installing {model} CLI: {e}")
        raise HTTPException(status_code=500, detail=str(e))