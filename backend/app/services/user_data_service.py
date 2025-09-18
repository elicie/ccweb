import os
import json
import logging
from pathlib import Path
from typing import Dict, Optional
import hashlib

logger = logging.getLogger(__name__)

class UserDataService:
    """사용자별 CLI 인증 데이터 관리 서비스"""

    def __init__(self, base_data_dir: str = None):
        if base_data_dir is None:
            # 백엔드 디렉토리 기준으로 user_data 디렉토리 설정
            self.base_data_dir = Path(__file__).parent.parent.parent / "user_data"
        else:
            self.base_data_dir = Path(base_data_dir)

        # 기본 디렉토리 생성
        self.base_data_dir.mkdir(exist_ok=True)
        logger.info(f"User data directory: {self.base_data_dir}")

    def get_user_data_dir(self, user_id: str) -> Path:
        """사용자별 데이터 디렉토리 경로 반환"""
        # 사용자 ID를 해시화해서 안전한 디렉토리명 생성
        safe_user_id = hashlib.sha256(user_id.encode()).hexdigest()[:16]
        user_dir = self.base_data_dir / f"user_{safe_user_id}"
        user_dir.mkdir(exist_ok=True)
        return user_dir

    def get_claude_data_dir(self, user_id: str) -> Path:
        """사용자별 Claude CLI 데이터 디렉토리"""
        user_dir = self.get_user_data_dir(user_id)
        claude_dir = user_dir / "claude"
        claude_dir.mkdir(exist_ok=True)
        return claude_dir

    def get_openai_data_dir(self, user_id: str) -> Path:
        """사용자별 OpenAI/Codex CLI 데이터 디렉토리"""
        user_dir = self.get_user_data_dir(user_id)
        openai_dir = user_dir / "openai"
        openai_dir.mkdir(exist_ok=True)

        # OpenAI config 서브디렉토리도 생성
        config_dir = openai_dir / "config"
        config_dir.mkdir(exist_ok=True)

        return openai_dir

    def get_workspace_dir(self, user_id: str) -> Path:
        """사용자별 작업 공간 디렉토리"""
        user_dir = self.get_user_data_dir(user_id)
        workspace_dir = user_dir / "workspace"
        workspace_dir.mkdir(exist_ok=True)
        return workspace_dir

    def initialize_user_directories(self, user_id: str) -> Dict[str, str]:
        """사용자의 모든 필요한 디렉토리 초기화"""
        try:
            claude_dir = self.get_claude_data_dir(user_id)
            openai_dir = self.get_openai_data_dir(user_id)
            workspace_dir = self.get_workspace_dir(user_id)

            # .gitkeep 파일 생성 (디렉토리 유지용)
            for directory in [claude_dir, openai_dir, workspace_dir]:
                gitkeep_file = directory / ".gitkeep"
                if not gitkeep_file.exists():
                    gitkeep_file.touch()

            logger.info(f"Initialized directories for user {user_id}")

            return {
                "claude_dir": str(claude_dir),
                "openai_dir": str(openai_dir),
                "workspace_dir": str(workspace_dir),
                "success": True
            }

        except Exception as e:
            logger.error(f"Failed to initialize directories for user {user_id}: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def get_volume_mounts(self, user_id: str) -> Dict[str, str]:
        """Docker 컨테이너용 볼륨 마운트 정보 반환"""
        claude_dir = self.get_claude_data_dir(user_id)
        openai_dir = self.get_openai_data_dir(user_id)
        workspace_dir = self.get_workspace_dir(user_id)

        return {
            # Claude CLI 데이터
            str(claude_dir): "/root/.claude",
            # OpenAI/Codex CLI 데이터
            str(openai_dir): "/root/.openai",
            str(openai_dir / "config"): "/root/.config/openai",
            # 작업 공간
            str(workspace_dir): "/workspace"
        }

    def save_user_metadata(self, user_id: str, metadata: Dict) -> bool:
        """사용자 메타데이터 저장 (설치 상태, 마지막 접근 등)"""
        try:
            user_dir = self.get_user_data_dir(user_id)
            metadata_file = user_dir / "metadata.json"

            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)

            return True

        except Exception as e:
            logger.error(f"Failed to save metadata for user {user_id}: {e}")
            return False

    def load_user_metadata(self, user_id: str) -> Optional[Dict]:
        """사용자 메타데이터 로드"""
        try:
            user_dir = self.get_user_data_dir(user_id)
            metadata_file = user_dir / "metadata.json"

            if not metadata_file.exists():
                return None

            with open(metadata_file, 'r', encoding='utf-8') as f:
                return json.load(f)

        except Exception as e:
            logger.error(f"Failed to load metadata for user {user_id}: {e}")
            return None

    def check_cli_authentication(self, user_id: str, cli_type: str) -> Dict:
        """CLI 인증 상태 확인"""
        try:
            if cli_type == "claude":
                data_dir = self.get_claude_data_dir(user_id)
                # Claude CLI 설정 파일 확인
                config_files = list(data_dir.glob("*"))
            elif cli_type == "codex":
                data_dir = self.get_openai_data_dir(user_id)
                # OpenAI 설정 파일 확인
                config_files = list(data_dir.glob("*"))
            else:
                return {"authenticated": False, "error": "Invalid CLI type"}

            # 설정 파일이 존재하고 비어있지 않으면 인증된 것으로 간주
            authenticated = any(f.is_file() and f.stat().st_size > 0 for f in config_files if not f.name.startswith('.'))

            return {
                "authenticated": authenticated,
                "data_dir": str(data_dir),
                "config_files": [str(f) for f in config_files if f.is_file()]
            }

        except Exception as e:
            logger.error(f"Failed to check {cli_type} authentication for user {user_id}: {e}")
            return {
                "authenticated": False,
                "error": str(e)
            }

    def cleanup_user_data(self, user_id: str, older_than_days: int = 30) -> bool:
        """사용자 데이터 정리 (선택적)"""
        try:
            user_dir = self.get_user_data_dir(user_id)

            # 메타데이터에서 마지막 접근 시간 확인 등의 로직 추가 가능
            # 현재는 단순히 빈 디렉토리만 정리

            for item in user_dir.iterdir():
                if item.is_dir() and not any(item.iterdir()):
                    item.rmdir()
                    logger.info(f"Cleaned up empty directory: {item}")

            return True

        except Exception as e:
            logger.error(f"Failed to cleanup data for user {user_id}: {e}")
            return False

# 전역 인스턴스
user_data_service = UserDataService()