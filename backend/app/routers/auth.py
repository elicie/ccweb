from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import logging

from app.models.task import AIModel, ModelAuthRequest, ModelAuthStatus
from app.services.auth_service import AuthService
from app.services.setup_service import SetupService
from app.core.dependencies import get_user_id

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/auth/status/{model}", response_model=ModelAuthStatus)
async def get_auth_status(
    model: AIModel,
    user_id: str = Depends(get_user_id)
):
    """Get authentication status for a specific AI model"""
    try:
        status = await AuthService.get_auth_status(model, user_id)
        return status

    except Exception as e:
        logger.error(f"Error getting auth status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/auth/initiate/{model}", response_model=dict)
async def initiate_auth(
    model: AIModel,
    user_id: str = Depends(get_user_id)
):
    """Initiate authentication flow for an AI model"""
    try:
        result = await AuthService.initiate_auth_flow(model, user_id)
        return result

    except Exception as e:
        logger.error(f"Error initiating auth: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/auth/verify/{model}", response_model=dict)
async def verify_auth(
    model: AIModel,
    auth_data: dict,
    user_id: str = Depends(get_user_id)
):
    """Verify that user has completed local CLI authentication"""
    try:
        email = auth_data.get('email')
        result = await AuthService.verify_authentication(model, user_id, email)
        return result

    except Exception as e:
        logger.error(f"Error verifying auth: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/auth/logout/{model}", response_model=dict)
async def logout_model(
    model: AIModel,
    user_id: str = Depends(get_user_id)
):
    """Logout from a specific AI model"""
    try:
        result = await AuthService.logout_model(model, user_id)
        return result

    except Exception as e:
        logger.error(f"Error logging out: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/setup/installation/{model}", response_model=dict)
async def get_installation_guide(model: AIModel):
    """Get installation guide for AI CLI tools"""
    try:
        if model == AIModel.CLAUDE:
            return {
                "model": "claude",
                "title": "Claude Code CLI 설치 가이드",
                "installation_methods": [
                    {
                        "method": "curl_script",
                        "name": "자동 설치 스크립트 (권장)",
                        "description": "공식 설치 스크립트를 사용하여 자동으로 설치",
                        "commands": [
                            "curl -fsSL https://claude.ai/install.sh | sh"
                        ],
                        "supported_os": ["macOS", "Linux", "WSL"]
                    },
                    {
                        "method": "homebrew",
                        "name": "Homebrew (macOS/Linux)",
                        "description": "Homebrew 패키지 매니저를 통한 설치",
                        "commands": [
                            "brew install anthropics/claude/claude"
                        ],
                        "supported_os": ["macOS", "Linux"]
                    },
                    {
                        "method": "npm",
                        "name": "npm 패키지",
                        "description": "Node.js npm을 통한 글로벌 설치",
                        "commands": [
                            "npm install -g @anthropics/claude"
                        ],
                        "supported_os": ["Windows", "macOS", "Linux"]
                    }
                ],
                "verification": {
                    "command": "claude --version",
                    "expected_output": "claude version x.x.x"
                },
                "requirements": [
                    "인터넷 연결",
                    "관리자 권한 (일부 설치 방법)",
                    "Node.js 16+ (npm 설치 시)"
                ],
                "troubleshooting": [
                    {
                        "issue": "Permission denied 오류",
                        "solution": "sudo 권한으로 실행하거나 사용자 권한으로 설치"
                    },
                    {
                        "issue": "Command not found",
                        "solution": "PATH 환경변수에 설치 경로 추가"
                    }
                ]
            }

        elif model == AIModel.CODEX:
            return {
                "model": "codex",
                "title": "OpenAI Codex CLI 설치 가이드",
                "installation_methods": [
                    {
                        "method": "npm",
                        "name": "npm 패키지 (권장)",
                        "description": "Node.js npm을 통한 글로벌 설치",
                        "commands": [
                            "npm install -g @openai/codex"
                        ],
                        "supported_os": ["Windows", "macOS", "Linux"]
                    },
                    {
                        "method": "yarn",
                        "name": "Yarn 패키지 매니저",
                        "description": "Yarn을 통한 글로벌 설치",
                        "commands": [
                            "yarn global add @openai/codex"
                        ],
                        "supported_os": ["Windows", "macOS", "Linux"]
                    },
                    {
                        "method": "pip",
                        "name": "Python pip (베타)",
                        "description": "Python 패키지 매니저를 통한 설치",
                        "commands": [
                            "pip install openai-codex-cli"
                        ],
                        "supported_os": ["Windows", "macOS", "Linux"]
                    }
                ],
                "verification": {
                    "command": "codex --version",
                    "expected_output": "codex version x.x.x"
                },
                "requirements": [
                    "Node.js 16+ (npm/yarn 설치 시)",
                    "Python 3.8+ (pip 설치 시)",
                    "인터넷 연결"
                ],
                "troubleshooting": [
                    {
                        "issue": "Node.js not found",
                        "solution": "https://nodejs.org에서 Node.js 최신 버전 설치"
                    },
                    {
                        "issue": "Permission denied",
                        "solution": "npx 명령어 사용 또는 관리자 권한으로 실행"
                    }
                ]
            }

        else:
            raise HTTPException(status_code=400, detail="Unsupported model")

    except Exception as e:
        logger.error(f"Error getting installation guide: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/setup/check/{model}", response_model=dict)
async def check_installation_status(model: AIModel):
    """Check if AI CLI Docker image is available"""
    try:
        # For Docker-based approach, both models use the same image
        docker_status = await SetupService.check_docker_image_status()

        return {
            "model": model.value,
            "installed": docker_status["installed"],
            "version": docker_status.get("version"),
            "status": docker_status["status"],
            "image_id": docker_status.get("image_id"),
            "error": docker_status.get("error")
        }

    except Exception as e:
        logger.error(f"Error checking Docker image status: {e}")
        return {
            "model": model.value,
            "installed": False,
            "error": str(e),
            "status": f"{model.value} CLI Docker 이미지 상태 확인 중 오류 발생"
        }

@router.post("/setup/install/{model}", response_model=dict)
async def install_cli_tool(
    model: AIModel,
    installation_data: dict
):
    """Install AI CLI tool using specified method"""
    try:
        method = installation_data.get("method", "auto")

        if model == AIModel.CLAUDE:
            result = await SetupService.install_claude_cli(method)
        elif model == AIModel.CODEX:
            result = await SetupService.install_codex_cli(method)
        else:
            raise HTTPException(status_code=400, detail="Unsupported model")

        return {
            "model": model.value,
            "installation_result": result
        }

    except Exception as e:
        logger.error(f"Error installing {model}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/setup/requirements", response_model=dict)
async def check_system_requirements():
    """Check system requirements and get installation recommendations"""
    try:
        result = await SetupService.check_system_requirements()
        return result

    except Exception as e:
        logger.error(f"Error checking system requirements: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/auth/instructions/{model}", response_model=dict)
async def get_auth_instructions(model: AIModel):
    """Get detailed authentication instructions for an AI model"""
    try:
        if model == AIModel.CLAUDE:
            return {
                "model": "claude",
                "title": "Claude CLI 이메일 인증 가이드",
                "overview": "Claude CLI는 이메일 기반 인증을 통해 Anthropic 계정과 연동됩니다.",
                "auth_method": "email_link",
                "detailed_steps": [
                    {
                        "step": 1,
                        "title": "Claude CLI 설치",
                        "description": "Claude CLI를 로컬 시스템에 설치합니다",
                        "action": "설치 스크립트 실행 또는 패키지 매니저 사용"
                    },
                    {
                        "step": 2,
                        "title": "CLI 실행",
                        "description": "터미널에서 claude 명령어를 실행합니다",
                        "action": "터미널에서 'claude' 입력"
                    },
                    {
                        "step": 3,
                        "title": "로그인 명령",
                        "description": "Claude CLI에서 로그인 프로세스를 시작합니다",
                        "action": "'/login' 명령어 입력"
                    },
                    {
                        "step": 4,
                        "title": "이메일 옵션 선택",
                        "description": "이메일 기반 인증 방법을 선택합니다",
                        "action": "'Continue with email' 선택"
                    },
                    {
                        "step": 5,
                        "title": "이메일 입력",
                        "description": "Anthropic 계정에 연결된 이메일 주소를 입력합니다",
                        "action": "유효한 Anthropic 계정 이메일 입력"
                    },
                    {
                        "step": 6,
                        "title": "이메일 인증",
                        "description": "이메일로 전송된 로그인 링크를 클릭하여 인증을 완료합니다",
                        "action": "이메일 확인 후 링크 클릭"
                    },
                    {
                        "step": 7,
                        "title": "웹 서비스 연동",
                        "description": "웹 서비스에서 인증 완료를 확인합니다",
                        "action": "웹 UI에서 이메일과 함께 '인증 완료' 클릭"
                    }
                ],
                "requirements": [
                    "활성화된 Anthropic 계정",
                    "이메일 접근 권한",
                    "Pro/Max 구독 또는 Console 크레딧"
                ],
                "email_flow": {
                    "description": "Anthropic에서 이메일로 로그인 링크를 발송합니다",
                    "expected_email": "from: noreply@anthropic.com",
                    "link_validity": "링크는 15분간 유효합니다"
                }
            }

        elif model == AIModel.CODEX:
            return {
                "model": "codex",
                "title": "Codex CLI 이메일 인증 가이드",
                "overview": "Codex CLI는 ChatGPT 계정의 이메일 인증을 통해 OpenAI와 연동됩니다.",
                "auth_method": "email_verification",
                "detailed_steps": [
                    {
                        "step": 1,
                        "title": "Codex CLI 설치",
                        "description": "npm을 통해 Codex CLI를 설치합니다",
                        "action": "npm i -g @openai/codex"
                    },
                    {
                        "step": 2,
                        "title": "CLI 실행",
                        "description": "터미널에서 codex 명령어를 실행합니다",
                        "action": "터미널에서 'codex' 입력"
                    },
                    {
                        "step": 3,
                        "title": "ChatGPT 로그인 선택",
                        "description": "ChatGPT 계정으로 로그인하는 옵션을 선택합니다",
                        "action": "'Sign in with ChatGPT' 선택"
                    },
                    {
                        "step": 4,
                        "title": "이메일 로그인",
                        "description": "브라우저에서 이메일 기반 로그인을 선택합니다",
                        "action": "ChatGPT 로그인 페이지에서 이메일 옵션 선택"
                    },
                    {
                        "step": 5,
                        "title": "이메일 입력",
                        "description": "OpenAI 계정에 연결된 이메일 주소를 입력합니다",
                        "action": "유효한 OpenAI/ChatGPT 계정 이메일 입력"
                    },
                    {
                        "step": 6,
                        "title": "이메일 인증",
                        "description": "이메일로 전송된 인증 코드 또는 링크로 인증을 완료합니다",
                        "action": "이메일 확인 후 코드 입력 또는 링크 클릭"
                    },
                    {
                        "step": 7,
                        "title": "웹 서비스 연동",
                        "description": "웹 서비스에서 인증 완료를 확인합니다",
                        "action": "웹 UI에서 이메일과 함께 '인증 완료' 클릭"
                    }
                ],
                "requirements": [
                    "OpenAI/ChatGPT 계정 (Free, Plus, Pro 모두 지원)",
                    "Node.js 및 npm 설치",
                    "이메일 접근 권한"
                ],
                "email_flow": {
                    "description": "OpenAI에서 이메일로 인증 코드 또는 로그인 링크를 발송합니다",
                    "expected_email": "from: noreply@openai.com",
                    "verification_type": "6자리 인증 코드 또는 원클릭 링크"
                },
                "benefits": [
                    "Plus 사용자: $5 API 크레딧 지급",
                    "Pro 사용자: $50 API 크레딧 지급",
                    "이메일 정보 자동 공유",
                    "계정 보안 강화"
                ]
            }

        else:
            raise HTTPException(status_code=400, detail="Unsupported model")

    except Exception as e:
        logger.error(f"Error getting auth instructions: {e}")
        raise HTTPException(status_code=500, detail=str(e))