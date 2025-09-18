import logging
import asyncio
import subprocess
import platform
import os
import docker
from typing import Dict, List, Tuple, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Docker client
docker_client = docker.from_env()

class SetupService:
    """Handle Docker-based CLI installation and setup processes"""

    @staticmethod
    async def install_claude_cli(method: str = "docker_claude") -> Dict:
        """Build Docker image with Claude CLI only"""
        return await SetupService._build_claude_cli_image()

    @staticmethod
    async def install_codex_cli(method: str = "docker_codex") -> Dict:
        """Build Docker image with Codex CLI only"""
        return await SetupService._build_codex_cli_image()

    @staticmethod
    async def _build_claude_cli_image() -> Dict:
        """Build Docker image with Claude CLI only"""
        try:
            logger.info("🔨 Building Claude CLI Docker image...")

            # Check if image already exists
            try:
                image = docker_client.images.get('claude-automation:latest')
                logger.info("✅ Claude Docker image 'claude-automation:latest' already exists")
                return {
                    "success": True,
                    "method": "docker_claude",
                    "message": "Claude CLI Docker 이미지가 이미 존재합니다",
                    "image_id": image.id
                }
            except docker.errors.ImageNotFound:
                pass

            # Build the Claude-specific image
            dockerfile_path = Path(__file__).parent.parent.parent / "docker"
            logger.info(f"📦 Building Claude image from {dockerfile_path}")

            # Build image using executor to avoid blocking
            loop = asyncio.get_event_loop()
            image, build_logs = await loop.run_in_executor(
                None,
                lambda: docker_client.images.build(
                    path=str(dockerfile_path),
                    dockerfile="Dockerfile.claude-automation",
                    tag="claude-automation:latest",
                    rm=True,
                    forcerm=True
                )
            )

            logger.info(f"✅ Successfully built Claude Docker image: {image.id}")

            return {
                "success": True,
                "method": "docker_claude",
                "message": "Claude CLI Docker 이미지가 생성되었습니다",
                "image_id": image.id,
                "build_logs": [log for log in build_logs]
            }

        except Exception as e:
            logger.error(f"❌ Failed to build Claude Docker image: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Claude CLI Docker 이미지 빌드에 실패했습니다"
            }

    @staticmethod
    async def _build_codex_cli_image() -> Dict:
        """Build Docker image with Codex CLI only"""
        try:
            logger.info("🔨 Building Codex CLI Docker image...")

            # Check if image already exists
            try:
                image = docker_client.images.get('codex-automation:latest')
                logger.info("✅ Codex Docker image 'codex-automation:latest' already exists")
                return {
                    "success": True,
                    "method": "docker_codex",
                    "message": "Codex CLI Docker 이미지가 이미 존재합니다",
                    "image_id": image.id
                }
            except docker.errors.ImageNotFound:
                pass

            # Build the Codex-specific image
            dockerfile_path = Path(__file__).parent.parent.parent / "docker"
            logger.info(f"📦 Building Codex image from {dockerfile_path}")

            # Build image using executor to avoid blocking
            loop = asyncio.get_event_loop()
            image, build_logs = await loop.run_in_executor(
                None,
                lambda: docker_client.images.build(
                    path=str(dockerfile_path),
                    dockerfile="Dockerfile.codex-automation",
                    tag="codex-automation:latest",
                    rm=True,
                    forcerm=True
                )
            )

            logger.info(f"✅ Successfully built Codex Docker image: {image.id}")

            return {
                "success": True,
                "method": "docker_codex",
                "message": "Codex CLI Docker 이미지가 생성되었습니다",
                "image_id": image.id,
                "build_logs": [log for log in build_logs]
            }

        except Exception as e:
            logger.error(f"❌ Failed to build Codex Docker image: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Codex CLI Docker 이미지 빌드에 실패했습니다"
            }

    @staticmethod
    async def _build_ai_cli_image(cli_type: str = "both") -> Dict:
        """Build unified Docker image with AI CLI tools"""
        try:
            logger.info(f"🔨 Building Docker image with {cli_type} CLI...")

            # Check if image already exists
            try:
                image = docker_client.images.get('ai-cli-tools:latest')
                logger.info(f"✅ Docker image 'ai-cli-tools:latest' already exists")
                return {
                    "success": True,
                    "method": "docker",
                    "message": f"{cli_type} CLI가 포함된 Docker 이미지가 이미 존재합니다",
                    "image_id": image.id
                }
            except docker.errors.ImageNotFound:
                pass

            # Build the image
            dockerfile_path = Path(__file__).parent.parent.parent / "docker"

            logger.info(f"📦 Building image from {dockerfile_path}")

            # Build image using executor to avoid blocking
            loop = asyncio.get_event_loop()
            image, build_logs = await loop.run_in_executor(
                None,
                lambda: docker_client.images.build(
                    path=str(dockerfile_path),
                    dockerfile="ai-cli.Dockerfile",
                    tag="ai-cli-tools:latest",
                    rm=True,
                    forcerm=True
                )
            )

            logger.info(f"✅ Successfully built Docker image: {image.id}")

            return {
                "success": True,
                "method": "docker",
                "message": f"{cli_type} CLI가 포함된 Docker 이미지가 생성되었습니다",
                "image_id": image.id,
                "build_logs": [log for log in build_logs]
            }

        except Exception as e:
            logger.error(f"❌ Failed to build Docker image: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"{cli_type} CLI Docker 이미지 빌드에 실패했습니다"
            }

    @staticmethod
    async def check_claude_image_status() -> Dict:
        """Check if Claude CLI Docker image is available"""
        try:
            image = docker_client.images.get('claude-automation:latest')

            # Test the image by running a quick command
            container = docker_client.containers.run(
                'claude-automation:latest',
                command=['echo', 'test'],
                detach=True,
                remove=True
            )

            return {
                "installed": True,
                "image_id": image.id,
                "status": "Claude CLI Docker 이미지가 정상적으로 사용 가능합니다",
                "version": "latest"
            }

        except docker.errors.ImageNotFound:
            return {
                "installed": False,
                "status": "Claude CLI Docker 이미지가 없습니다. 먼저 이미지를 빌드해주세요.",
                "error": "Image not found"
            }
        except Exception as e:
            return {
                "installed": False,
                "status": f"Claude Docker 이미지 확인 중 오류 발생: {str(e)}",
                "error": str(e)
            }

    @staticmethod
    async def check_codex_image_status() -> Dict:
        """Check if Codex CLI Docker image is available"""
        try:
            image = docker_client.images.get('codex-automation:latest')

            # Test the image by running a quick command
            container = docker_client.containers.run(
                'codex-automation:latest',
                command=['echo', 'test'],
                detach=True,
                remove=True
            )

            return {
                "installed": True,
                "image_id": image.id,
                "status": "Codex CLI Docker 이미지가 정상적으로 사용 가능합니다",
                "version": "latest"
            }

        except docker.errors.ImageNotFound:
            return {
                "installed": False,
                "status": "Codex CLI Docker 이미지가 없습니다. 먼저 이미지를 빌드해주세요.",
                "error": "Image not found"
            }
        except Exception as e:
            return {
                "installed": False,
                "status": f"Codex Docker 이미지 확인 중 오류 발생: {str(e)}",
                "error": str(e)
            }

    @staticmethod
    async def check_docker_image_status() -> Dict:
        """Check if AI CLI Docker image is available"""
        try:
            image = docker_client.images.get('ai-cli-tools:latest')

            # Test the image by running a quick command
            container = docker_client.containers.run(
                'ai-cli-tools:latest',
                command=['echo', 'test'],
                detach=True,
                remove=True
            )

            return {
                "installed": True,
                "image_id": image.id,
                "status": "AI CLI Docker 이미지가 정상적으로 사용 가능합니다",
                "version": "latest"
            }

        except docker.errors.ImageNotFound:
            return {
                "installed": False,
                "status": "AI CLI Docker 이미지가 없습니다. 먼저 이미지를 빌드해주세요.",
                "error": "Image not found"
            }
        except Exception as e:
            return {
                "installed": False,
                "status": f"Docker 이미지 확인 중 오류 발생: {str(e)}",
                "error": str(e)
            }

    @staticmethod
    async def check_system_requirements() -> Dict:
        """Check system requirements for Docker-based CLI installation"""
        try:
            requirements = {
                "os": {
                    "type": platform.system(),
                    "version": platform.version(),
                    "machine": platform.machine(),
                    "supported": True  # Docker supports all major platforms
                },
                "tools": {}
            }

            # Check Docker availability
            try:
                docker_version = docker_client.version()
                requirements["tools"]["docker"] = {
                    "installed": True,
                    "version": docker_version["Version"]
                }
            except Exception as e:
                requirements["tools"]["docker"] = {
                    "installed": False,
                    "error": str(e)
                }

            return {
                "success": True,
                "requirements": requirements,
                "recommendations": SetupService._get_docker_recommendations(requirements)
            }

        except Exception as e:
            logger.error(f"Error checking system requirements: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    def _get_docker_recommendations(requirements: Dict) -> Dict:
        """Get Docker-based installation recommendations"""
        recommendations = {
            "claude": [],
            "codex": []
        }

        docker_available = requirements["tools"].get("docker", {}).get("installed", False)

        if docker_available:
            for model in ["claude", "codex"]:
                recommendations[model].append({
                    "method": "docker",
                    "priority": 1,
                    "reason": "Docker 기반 통합 설치 (권장)"
                })
        else:
            for model in ["claude", "codex"]:
                recommendations[model].append({
                    "method": "docker",
                    "priority": 1,
                    "reason": "Docker를 먼저 설치해주세요",
                    "requirement": "Docker Desktop 또는 Docker Engine 필요"
                })

        return recommendations

    # Legacy functions - keeping for backward compatibility but deprecated
    @staticmethod
    async def _install_claude_curl() -> Dict:
        """Install Claude CLI using curl script"""
        try:
            cmd = ["curl", "-fsSL", "https://claude.ai/install.sh"]

            # First, download the script to check it
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                return {
                    "success": False,
                    "error": f"Failed to download installation script: {stderr.decode()}"
                }

            # Run the installation script
            install_process = await asyncio.create_subprocess_exec(
                "sh", "-c", stdout.decode(),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            install_stdout, install_stderr = await install_process.communicate()

            if install_process.returncode == 0:
                return {
                    "success": True,
                    "method": "curl_script",
                    "output": install_stdout.decode(),
                    "message": "Claude CLI가 성공적으로 설치되었습니다"
                }
            else:
                return {
                    "success": False,
                    "error": install_stderr.decode(),
                    "message": "Claude CLI 설치 중 오류가 발생했습니다"
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def _install_claude_homebrew() -> Dict:
        """Install Claude CLI using Homebrew"""
        try:
            # Check if Homebrew is installed
            brew_check = await asyncio.create_subprocess_exec(
                "brew", "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await brew_check.communicate()

            if brew_check.returncode != 0:
                return {
                    "success": False,
                    "error": "Homebrew가 설치되지 않았습니다. https://brew.sh에서 Homebrew를 먼저 설치해주세요."
                }

            # Install Claude CLI
            process = await asyncio.create_subprocess_exec(
                "brew", "install", "anthropics/claude/claude",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                return {
                    "success": True,
                    "method": "homebrew",
                    "output": stdout.decode(),
                    "message": "Claude CLI가 성공적으로 설치되었습니다"
                }
            else:
                return {
                    "success": False,
                    "error": stderr.decode(),
                    "message": "Claude CLI 설치 중 오류가 발생했습니다"
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def _install_claude_npm() -> Dict:
        """Install Claude CLI using npm"""
        try:
            # Check if npm is installed
            npm_check = await asyncio.create_subprocess_exec(
                "npm", "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await npm_check.communicate()

            if npm_check.returncode != 0:
                return {
                    "success": False,
                    "error": "npm이 설치되지 않았습니다. https://nodejs.org에서 Node.js를 먼저 설치해주세요."
                }

            # Install Claude CLI
            process = await asyncio.create_subprocess_exec(
                "npm", "install", "-g", "@anthropics/claude",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                return {
                    "success": True,
                    "method": "npm",
                    "output": stdout.decode(),
                    "message": "Claude CLI가 성공적으로 설치되었습니다"
                }
            else:
                return {
                    "success": False,
                    "error": stderr.decode(),
                    "message": "Claude CLI 설치 중 오류가 발생했습니다"
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def _install_codex_npm() -> Dict:
        """Install Codex CLI using npm"""
        try:
            # Check if npm is installed
            npm_check = await asyncio.create_subprocess_exec(
                "npm", "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await npm_check.communicate()

            if npm_check.returncode != 0:
                return {
                    "success": False,
                    "error": "npm이 설치되지 않았습니다. https://nodejs.org에서 Node.js를 먼저 설치해주세요."
                }

            # Install Codex CLI
            process = await asyncio.create_subprocess_exec(
                "npm", "install", "-g", "@openai/codex",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                return {
                    "success": True,
                    "method": "npm",
                    "output": stdout.decode(),
                    "message": "Codex CLI가 성공적으로 설치되었습니다"
                }
            else:
                return {
                    "success": False,
                    "error": stderr.decode(),
                    "message": "Codex CLI 설치 중 오류가 발생했습니다"
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def _install_codex_yarn() -> Dict:
        """Install Codex CLI using Yarn"""
        try:
            # Check if yarn is installed
            yarn_check = await asyncio.create_subprocess_exec(
                "yarn", "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await yarn_check.communicate()

            if yarn_check.returncode != 0:
                return {
                    "success": False,
                    "error": "Yarn이 설치되지 않았습니다. npm install -g yarn으로 먼저 설치해주세요."
                }

            # Install Codex CLI
            process = await asyncio.create_subprocess_exec(
                "yarn", "global", "add", "@openai/codex",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                return {
                    "success": True,
                    "method": "yarn",
                    "output": stdout.decode(),
                    "message": "Codex CLI가 성공적으로 설치되었습니다"
                }
            else:
                return {
                    "success": False,
                    "error": stderr.decode(),
                    "message": "Codex CLI 설치 중 오류가 발생했습니다"
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def _install_codex_pip() -> Dict:
        """Install Codex CLI using pip"""
        try:
            # Check if pip is installed
            pip_check = await asyncio.create_subprocess_exec(
                "pip", "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await pip_check.communicate()

            if pip_check.returncode != 0:
                return {
                    "success": False,
                    "error": "pip이 설치되지 않았습니다. Python을 먼저 설치해주세요."
                }

            # Install Codex CLI
            process = await asyncio.create_subprocess_exec(
                "pip", "install", "openai-codex-cli",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                return {
                    "success": True,
                    "method": "pip",
                    "output": stdout.decode(),
                    "message": "Codex CLI가 성공적으로 설치되었습니다"
                }
            else:
                return {
                    "success": False,
                    "error": stderr.decode(),
                    "message": "Codex CLI 설치 중 오류가 발생했습니다"
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    async def check_system_requirements() -> Dict:
        """Check system requirements for CLI installation"""
        try:
            os_info = platform.system()
            os_version = platform.version()
            machine = platform.machine()

            requirements = {
                "os": {
                    "type": os_info,
                    "version": os_version,
                    "machine": machine,
                    "supported": os_info.lower() in ["darwin", "linux", "windows"]
                },
                "tools": {}
            }

            # Check for package managers
            tools_to_check = [
                ("node", ["node", "--version"]),
                ("npm", ["npm", "--version"]),
                ("yarn", ["yarn", "--version"]),
                ("pip", ["pip", "--version"]),
                ("brew", ["brew", "--version"]),
                ("curl", ["curl", "--version"])
            ]

            for tool_name, cmd in tools_to_check:
                try:
                    process = await asyncio.create_subprocess_exec(
                        *cmd,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    stdout, stderr = await process.communicate()

                    if process.returncode == 0:
                        version = stdout.decode().strip().split('\n')[0]
                        requirements["tools"][tool_name] = {
                            "installed": True,
                            "version": version
                        }
                    else:
                        requirements["tools"][tool_name] = {
                            "installed": False,
                            "error": stderr.decode().strip()
                        }
                except:
                    requirements["tools"][tool_name] = {
                        "installed": False,
                        "error": "Command not found"
                    }

            return {
                "success": True,
                "requirements": requirements,
                "recommendations": SetupService._get_installation_recommendations(requirements)
            }

        except Exception as e:
            logger.error(f"Error checking system requirements: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    @staticmethod
    def _get_installation_recommendations(requirements: Dict) -> Dict:
        """Get installation method recommendations based on system"""
        recommendations = {
            "claude": [],
            "codex": []
        }

        os_type = requirements["os"]["type"].lower()
        tools = requirements["tools"]

        # Claude recommendations
        if tools.get("curl", {}).get("installed") and os_type in ["darwin", "linux"]:
            recommendations["claude"].append({
                "method": "curl_script",
                "priority": 1,
                "reason": "공식 설치 스크립트 (권장)"
            })

        if tools.get("brew", {}).get("installed") and os_type in ["darwin", "linux"]:
            recommendations["claude"].append({
                "method": "homebrew",
                "priority": 2,
                "reason": "Homebrew를 통한 안정적인 설치"
            })

        if tools.get("npm", {}).get("installed"):
            recommendations["claude"].append({
                "method": "npm",
                "priority": 3,
                "reason": "Node.js 환경에서 설치"
            })

        # Codex recommendations
        if tools.get("npm", {}).get("installed"):
            recommendations["codex"].append({
                "method": "npm",
                "priority": 1,
                "reason": "공식 npm 패키지 (권장)"
            })

        if tools.get("yarn", {}).get("installed"):
            recommendations["codex"].append({
                "method": "yarn",
                "priority": 2,
                "reason": "Yarn 패키지 매니저"
            })

        if tools.get("pip", {}).get("installed"):
            recommendations["codex"].append({
                "method": "pip",
                "priority": 3,
                "reason": "Python 환경에서 설치"
            })

        return recommendations