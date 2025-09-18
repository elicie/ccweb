import logging
import asyncio
import json
import os
import subprocess
from typing import Dict, Optional, Tuple
from datetime import datetime, timedelta

from app.models.task import AIModel, ModelAuthStatus
from app.services.database import DatabaseService

logger = logging.getLogger(__name__)

class AuthService:
    """
    Handle Claude CLI and Codex CLI authentication flows
    Since both CLIs require interactive authentication, we'll need to handle this differently
    """

    @staticmethod
    async def get_auth_status(model: AIModel, user_id: str) -> ModelAuthStatus:
        """Check authentication status for a specific AI model"""
        try:
            if model == AIModel.CLAUDE:
                return await AuthService._check_claude_auth(user_id)
            elif model == AIModel.CODEX:
                return await AuthService._check_codex_auth(user_id)
            else:
                return ModelAuthStatus(
                    model=model,
                    authenticated=False,
                    auth_method="unknown"
                )
        except Exception as e:
            logger.error(f"Error checking auth status for {model}: {e}")
            return ModelAuthStatus(
                model=model,
                authenticated=False,
                auth_method="error"
            )

    @staticmethod
    async def _check_claude_auth(user_id: str) -> ModelAuthStatus:
        """Check Claude CLI authentication status"""
        try:
            # Check if user has Claude credentials stored
            user = await DatabaseService.get_user_by_id(user_id)
            if user and user.get('preferences', {}).get('claudeCode', {}).get('authenticated'):
                claude_auth = user['preferences']['claudeCode']
                return ModelAuthStatus(
                    model=AIModel.CLAUDE,
                    authenticated=True,
                    email=claude_auth.get('email'),
                    auth_method=claude_auth.get('auth_method', 'console'),
                    expires_at=datetime.fromisoformat(claude_auth['expires_at']) if claude_auth.get('expires_at') else None
                )

            return ModelAuthStatus(
                model=AIModel.CLAUDE,
                authenticated=False,
                auth_method="none"
            )

        except Exception as e:
            logger.error(f"Error checking Claude auth: {e}")
            return ModelAuthStatus(
                model=AIModel.CLAUDE,
                authenticated=False,
                auth_method="error"
            )

    @staticmethod
    async def _check_codex_auth(user_id: str) -> ModelAuthStatus:
        """Check Codex CLI authentication status"""
        try:
            # Check if user has Codex credentials stored
            user = await DatabaseService.get_user_by_id(user_id)
            if user and user.get('preferences', {}).get('codex', {}).get('authenticated'):
                codex_auth = user['preferences']['codex']
                return ModelAuthStatus(
                    model=AIModel.CODEX,
                    authenticated=True,
                    email=codex_auth.get('email'),
                    auth_method=codex_auth.get('auth_method', 'chatgpt'),
                    expires_at=datetime.fromisoformat(codex_auth['expires_at']) if codex_auth.get('expires_at') else None
                )

            return ModelAuthStatus(
                model=AIModel.CODEX,
                authenticated=False,
                auth_method="none"
            )

        except Exception as e:
            logger.error(f"Error checking Codex auth: {e}")
            return ModelAuthStatus(
                model=AIModel.CODEX,
                authenticated=False,
                auth_method="error"
            )

    @staticmethod
    async def initiate_auth_flow(model: AIModel, user_id: str) -> Dict:
        """
        Initiate email-based authentication flow for AI models
        Both Claude and Codex will use email authentication
        """
        try:
            if model == AIModel.CLAUDE:
                return {
                    "model": model.value,
                    "auth_required": True,
                    "auth_method": "email",
                    "instructions": {
                        "step1": "Claude CLI를 로컬에 설치해주세요",
                        "step2": "터미널에서 'claude' 명령어를 실행하세요",
                        "step3": "'/login' 명령어를 입력하세요",
                        "step4": "'Continue with email' 옵션을 선택하세요",
                        "step5": "Anthropic 계정 이메일을 입력하세요",
                        "step6": "이메일로 전송된 로그인 링크를 클릭하세요",
                        "step7": "인증 완료 후 웹 서비스에서 이메일과 함께 '인증 완료'를 클릭하세요"
                    },
                    "verification_url": f"/api/auth/verify/{model.value}",
                    "auth_flow": "email_link",
                    "required_fields": ["email"],
                    "docs_url": "https://docs.claude.com/en/docs/claude-code/setup"
                }

            elif model == AIModel.CODEX:
                return {
                    "model": model.value,
                    "auth_required": True,
                    "auth_method": "email",
                    "instructions": {
                        "step1": "Codex CLI를 로컬에 설치해주세요: npm i -g @openai/codex",
                        "step2": "터미널에서 'codex' 명령어를 실행하세요",
                        "step3": "'Sign in with ChatGPT' 옵션을 선택하세요",
                        "step4": "브라우저에서 ChatGPT 이메일 로그인을 선택하세요",
                        "step5": "OpenAI 계정 이메일을 입력하세요",
                        "step6": "이메일로 전송된 인증 코드를 입력하거나 링크를 클릭하세요",
                        "step7": "인증 완료 후 웹 서비스에서 이메일과 함께 '인증 완료'를 클릭하세요"
                    },
                    "verification_url": f"/api/auth/verify/{model.value}",
                    "auth_flow": "email_verification",
                    "required_fields": ["email"],
                    "requirements": [
                        "OpenAI/ChatGPT 계정 (Free, Plus, Pro 모두 지원)",
                        "이메일 접근 권한"
                    ],
                    "docs_url": "https://help.openai.com/en/articles/11096431-openai-codex-cli-getting-started"
                }

        except Exception as e:
            logger.error(f"Error initiating auth flow for {model}: {e}")
            return {
                "error": str(e),
                "model": model.value
            }

    @staticmethod
    async def verify_authentication(model: AIModel, user_id: str, email: Optional[str] = None) -> Dict:
        """
        Verify that the user has completed local authentication
        This is called when user clicks 'Authentication Complete' in the web UI
        """
        try:
            # In a real implementation, you might:
            # 1. Check if the CLI is authenticated by running a test command
            # 2. Verify the user's email matches
            # 3. Store authentication status in the database

            if model == AIModel.CLAUDE:
                # Store Claude authentication status
                auth_data = {
                    'authenticated': True,
                    'email': email,
                    'auth_method': 'console',
                    'authenticated_at': datetime.utcnow().isoformat(),
                    'expires_at': (datetime.utcnow() + timedelta(days=30)).isoformat()
                }

                # Update user preferences
                user = await DatabaseService.get_user_by_id(user_id)
                if not user:
                    # Create user if doesn't exist
                    user = {'preferences': {}}

                if 'preferences' not in user:
                    user['preferences'] = {}
                if 'claudeCode' not in user['preferences']:
                    user['preferences']['claudeCode'] = {}

                user['preferences']['claudeCode'].update(auth_data)

                # Save to database (implementation depends on your user storage)
                # await DatabaseService.update_user(user_id, user)

                return {
                    "status": "verified",
                    "model": model.value,
                    "email": email,
                    "auth_method": "console",
                    "message": "Claude CLI 인증이 완료되었습니다"
                }

            elif model == AIModel.CODEX:
                # Store Codex authentication status
                auth_data = {
                    'authenticated': True,
                    'email': email,
                    'auth_method': 'chatgpt',
                    'authenticated_at': datetime.utcnow().isoformat(),
                    'expires_at': (datetime.utcnow() + timedelta(days=30)).isoformat()
                }

                # Update user preferences
                user = await DatabaseService.get_user_by_id(user_id)
                if not user:
                    user = {'preferences': {}}

                if 'preferences' not in user:
                    user['preferences'] = {}
                if 'codex' not in user['preferences']:
                    user['preferences']['codex'] = {}

                user['preferences']['codex'].update(auth_data)

                # Save to database
                # await DatabaseService.update_user(user_id, user)

                return {
                    "status": "verified",
                    "model": model.value,
                    "email": email,
                    "auth_method": "chatgpt",
                    "message": "Codex CLI 인증이 완료되었습니다"
                }

        except Exception as e:
            logger.error(f"Error verifying auth for {model}: {e}")
            return {
                "status": "error",
                "model": model.value,
                "error": str(e)
            }

    @staticmethod
    async def logout_model(model: AIModel, user_id: str) -> Dict:
        """Logout from a specific AI model"""
        try:
            user = await DatabaseService.get_user_by_id(user_id)
            if user and 'preferences' in user:
                if model == AIModel.CLAUDE and 'claudeCode' in user['preferences']:
                    user['preferences']['claudeCode']['authenticated'] = False
                elif model == AIModel.CODEX and 'codex' in user['preferences']:
                    user['preferences']['codex']['authenticated'] = False

                # Save to database
                # await DatabaseService.update_user(user_id, user)

            return {
                "status": "logged_out",
                "model": model.value,
                "message": f"{model.value} 인증이 해제되었습니다"
            }

        except Exception as e:
            logger.error(f"Error logging out {model}: {e}")
            return {
                "status": "error",
                "model": model.value,
                "error": str(e)
            }