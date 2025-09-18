import json
import os
import logging
import docker
import docker.types
import uuid
import time
import random
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
import fcntl

from app.services.database import DatabaseService
from app.core.config import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Docker client
docker_client = docker.from_env()

class AIService:

    @staticmethod
    async def cleanup_orphaned_containers():
        """Clean up orphaned AI code task containers aggressively"""
        try:
            # Get all containers with our naming pattern
            containers = docker_client.containers.list(all=True, filters={'name': 'ai-code-task-'})
            orphaned_count = 0
            current_time = time.time()

            for container in containers:
                try:
                    # Get container creation time
                    created_at = container.attrs['Created']
                    # Parse ISO format timestamp and convert to epoch time
                    created_time = datetime.fromisoformat(created_at.replace('Z', '+00:00')).timestamp()
                    age_hours = (current_time - created_time) / 3600

                    # Remove containers that are:
                    # 1. Not running (exited, dead, created)
                    # 2. OR older than 2 hours (stuck containers)
                    # 3. OR in error state
                    should_remove = (
                        container.status in ['exited', 'dead', 'created'] or
                        age_hours > 2 or
                        container.status == 'restarting'
                    )

                    if should_remove:
                        logger.info(f"🧹 Removing orphaned container {container.id[:12]} (status: {container.status}, age: {age_hours:.1f}h)")
                        container.remove(force=True)
                        orphaned_count += 1

                except Exception as e:
                    logger.warning(f"⚠️  Failed to cleanup container {container.id[:12]}: {e}")
                    # If we can't inspect it, try to force remove it anyway
                    try:
                        container.remove(force=True)
                        orphaned_count += 1
                        logger.info(f"🧹 Force removed problematic container: {container.id[:12]}")
                    except Exception as force_error:
                        logger.warning(f"⚠️  Could not force remove container {container.id[:12]}: {force_error}")

            if orphaned_count > 0:
                logger.info(f"🧹 Cleaned up {orphaned_count} orphaned containers")

        except Exception as e:
            logger.warning(f"⚠️  Failed to cleanup orphaned containers: {e}")

    @staticmethod
    async def run_ai_task(task_id: int, user_id: str, github_token: str):
        """Run AI Code automation (Claude or Codex) in a container - FastAPI version"""
        try:
            # Get task from database to check the model type
            task = await DatabaseService.get_task_by_id(task_id, user_id)
            if not task:
                logger.error(f"Task {task_id} not found in database")
                return

            model_cli = task.get('agent', 'claude')

            # With comprehensive sandboxing fixes, both Claude and Codex can now run in parallel
            logger.info(f"🚀 Running {model_cli.upper()} task {task_id} directly in parallel mode")
            await AIService._run_ai_task_internal(task_id, user_id, github_token)

        except Exception as e:
            logger.error(f"💥 Exception in run_ai_task: {str(e)}")
            try:
                await DatabaseService.update_task(task_id, user_id, {
                    'status': 'failed',
                    'error': str(e)
                })
            except:
                logger.error(f"Failed to update task {task_id} status after exception")

    @staticmethod
    async def _run_ai_task_internal(task_id: int, user_id: str, github_token: str):
        """Internal implementation of AI Code automation - async version"""
        try:
            # Clean up any orphaned containers before starting new task
            await AIService.cleanup_orphaned_containers()

            # Get task from database
            task = await DatabaseService.get_task_by_id(task_id, user_id)
            if not task:
                logger.error(f"Task {task_id} not found in database")
                return

            # Update task status to running
            await DatabaseService.update_task(task_id, user_id, {'status': 'running'})

            model_name = task.get('agent', 'claude').upper()
            logger.info(f"🚀 Starting {model_name} Code task {task_id}")

            # Get prompt from chat messages
            prompt = ""
            if task.get('chat_messages'):
                for msg in task['chat_messages']:
                    if msg.get('role') == 'user':
                        prompt = msg.get('content', '')
                        break

            if not prompt:
                error_msg = "No user prompt found in chat messages"
                logger.error(error_msg)
                await DatabaseService.update_task(task_id, user_id, {
                    'status': 'failed',
                    'error': error_msg
                })
                return

            logger.info(f"📋 Task details: prompt='{prompt[:50]}...', repo={task['repo_url']}, branch={task['target_branch']}, model={model_name}")

            # Run the Docker execution in executor to avoid blocking
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                AIService._execute_docker_task,
                task, prompt, github_token, user_id
            )

        except Exception as e:
            model_name = task.get('agent', 'claude').upper() if task else 'UNKNOWN'
            logger.error(f"💥 Unexpected exception in {model_name} task {task_id}: {str(e)}")

            try:
                await DatabaseService.update_task(task_id, user_id, {
                    'status': 'failed',
                    'error': str(e)
                })
            except:
                logger.error(f"Failed to update task {task_id} status after exception")

    @staticmethod
    def _execute_docker_task(task: Dict, prompt: str, github_token: str, user_id: str):
        """Execute the Docker task - runs in thread executor"""
        try:
            task_id = task['id']
            model_cli = task.get('agent', 'claude')

            # Escape special characters in prompt for shell safety
            escaped_prompt = prompt.replace('"', '\\"').replace('$', '\\$').replace('`', '\\`')

            # Create container environment variables
            env_vars = {
                'CI': 'true',
                'TERM': 'dumb',
                'NO_COLOR': '1',
                'FORCE_COLOR': '0',
                'NONINTERACTIVE': '1',
                'DEBIAN_FRONTEND': 'noninteractive',
            }

            # NOTE: No API keys needed - using local authentication via volume mounts
            # CLI tools will use mounted credential directories

            # Use unified AI CLI container image
            container_image = 'ai-cli-tools:latest'

            # Setup user authentication directories
            user_auth_volumes = AIService._setup_user_auth_directories(user_id)

            # Create the container command
            container_command = AIService._build_container_command(task, prompt, github_token, model_cli)

            # Configure Docker options with volume mounts
            container_kwargs = {
                'image': container_image,
                'command': ['bash', '-c', container_command],
                'environment': env_vars,
                'detach': True,
                'remove': False,
                'working_dir': '/workspace',
                'network_mode': 'bridge',
                'tty': False,
                'stdin_open': False,
                'name': f'ai-code-task-{task_id}-{int(time.time())}-{uuid.uuid4().hex[:8]}',
                'mem_limit': '2g',
                'cpu_shares': 1024,
                'ulimits': [docker.types.Ulimit(name='nofile', soft=1024, hard=2048)],
                'volumes': user_auth_volumes
            }

            # Add Codex-specific Docker privileges
            if model_cli == 'codex':
                logger.warning(f"⚠️  Running Codex with enhanced Docker privileges")
                container_kwargs.update({
                    'security_opt': [
                        'seccomp=unconfined',
                        'apparmor=unconfined',
                        'no-new-privileges=false'
                    ],
                    'cap_add': ['ALL'],
                    'privileged': True,
                    'pid_mode': 'host'
                })

            # Create and run container
            container = AIService._create_and_run_container(container_kwargs, task_id)
            if not container:
                return

            # Wait for completion and process results
            AIService._process_container_results(container, task, user_id)

        except Exception as e:
            logger.error(f"💥 Error in Docker execution: {str(e)}")

    @staticmethod
    def _build_container_command(task: Dict, prompt: str, github_token: str, model_cli: str) -> str:
        """Build the container command"""
        escaped_prompt = prompt.replace('"', '\\"').replace('$', '\\$').replace('`', '\\`')

        return f'''
set -e
echo "Setting up repository..."

# Clone repository with authentication
REPO_URL_WITH_TOKEN=$(echo "{task['repo_url']}" | sed "s|https://github.com/|https://{github_token}@github.com/|")
git clone -b {task['target_branch']} "$REPO_URL_WITH_TOKEN" /workspace/repo
cd /workspace/repo

# Configure git
git config user.email "claude-code@automation.com"
git config user.name "Claude Code Automation"

echo "Starting {model_cli.upper()} Code with prompt..."

# Create a temporary file with the prompt
cat << 'PROMPT_EOF' > /tmp/prompt.txt
{prompt}
PROMPT_EOF

# Execute based on model
if [ "{model_cli}" = "codex" ]; then
    echo "Using Codex CLI..."
    export CODEX_QUIET_MODE=1
    export CODEX_UNSAFE_ALLOW_NO_SANDBOX=1

    PROMPT_TEXT=$(cat /tmp/prompt.txt)

    if command -v codex >/dev/null 2>&1; then
        codex --approval-mode full-auto --quiet "$PROMPT_TEXT"
    else
        echo "ERROR: codex command not found"
        exit 1
    fi
else
    echo "Using Claude CLI..."

    if command -v claude >/dev/null 2>&1; then
        cat /tmp/prompt.txt | claude --print --allowedTools "Edit,Bash"
    else
        echo "ERROR: claude command not found"
        exit 1
    fi
fi

# Check for changes and create output
if git diff --quiet; then
    echo "ℹ️  No changes made by {model_cli.upper()}"
    echo "=== PATCH START ==="
    echo "No changes were made"
    echo "=== PATCH END ==="
    echo "=== GIT DIFF START ==="
    echo "No changes were made"
    echo "=== GIT DIFF END ==="
    echo "=== CHANGED FILES START ==="
    echo "No files were changed"
    echo "=== CHANGED FILES END ==="
    echo "COMMIT_HASH="
else
    # Commit changes
    git add .
    git commit -m "{model_cli.capitalize()}: {escaped_prompt[:100]}"

    COMMIT_HASH=$(git rev-parse HEAD)
    echo "COMMIT_HASH=$COMMIT_HASH"

    # Generate outputs
    git format-patch HEAD~1 --stdout > /tmp/changes.patch
    echo "=== PATCH START ==="
    cat /tmp/changes.patch
    echo "=== PATCH END ==="

    echo "=== GIT DIFF START ==="
    git diff HEAD~1 HEAD
    echo "=== GIT DIFF END ==="

    echo "=== CHANGED FILES START ==="
    git diff --name-only HEAD~1 HEAD
    echo "=== CHANGED FILES END ==="
fi

echo "Container work completed successfully"
exit 0
'''

    @staticmethod
    def _create_and_run_container(container_kwargs: Dict, task_id: int):
        """Create and run Docker container with retry logic"""
        container = None
        max_retries = 5

        for attempt in range(max_retries):
            try:
                logger.info(f"🔄 Container creation attempt {attempt + 1}/{max_retries}")
                container = docker_client.containers.run(**container_kwargs)
                logger.info(f"✅ Container created successfully: {container.id[:12]}")
                return container

            except docker.errors.APIError as e:
                error_msg = str(e)
                if "Conflict" in error_msg and "already in use" in error_msg:
                    logger.warning(f"🔄 Container name conflict, generating new name...")
                    new_name = f'ai-code-task-{task_id}-{int(time.time())}-{uuid.uuid4().hex[:8]}'
                    container_kwargs['name'] = new_name
                else:
                    logger.warning(f"⚠️  Docker API error: {e}")
                    if attempt == max_retries - 1:
                        raise Exception(f"Failed to create container after {max_retries} attempts: {e}")

                time.sleep(2 ** attempt)

            except Exception as e:
                logger.error(f"❌ Unexpected error creating container: {e}")
                if attempt == max_retries - 1:
                    raise
                time.sleep(2 ** attempt)

        return None

    @staticmethod
    def _process_container_results(container, task: Dict, user_id: str):
        """Process container execution results"""
        try:
            task_id = task['id']
            logger.info(f"⏳ Waiting for container to complete...")

            # Wait for container to finish
            result = container.wait(timeout=300)
            logger.info(f"🎯 Container exited with code: {result['StatusCode']}")

            # Get logs
            logs = container.logs().decode('utf-8')
            logger.info(f"📝 Retrieved {len(logs)} characters of logs")

            # Clean up container
            try:
                container.remove()
                logger.info(f"🧹 Successfully removed container {container.id[:12]}")
            except Exception as cleanup_error:
                logger.warning(f"⚠️  Failed to remove container: {cleanup_error}")

            # Process results
            if result['StatusCode'] == 0:
                AIService._parse_successful_execution(logs, task_id, user_id)
            else:
                logger.error(f"❌ Container exited with error code {result['StatusCode']}")
                # Use async-compatible database update
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(
                    DatabaseService.update_task(task_id, user_id, {
                        'status': 'failed',
                        'error': f"Container exited with code {result['StatusCode']}: {logs[:500]}"
                    })
                )
                loop.close()

        except Exception as e:
            logger.error(f"💥 Error processing container results: {str(e)}")

    @staticmethod
    def _parse_successful_execution(logs: str, task_id: int, user_id: str):
        """Parse successful execution logs and update database"""
        try:
            logger.info(f"✅ Container exited successfully - parsing results...")

            # Parse output sections
            lines = logs.split('\n')
            commit_hash = None
            git_diff = []
            git_patch = []
            changed_files = []

            capturing_diff = False
            capturing_patch = False
            capturing_files = False

            for line in lines:
                if line.startswith('COMMIT_HASH='):
                    commit_hash = line.split('=', 1)[1]
                    logger.info(f"🔑 Found commit hash: {commit_hash}")
                elif line == '=== PATCH START ===':
                    capturing_patch = True
                elif line == '=== PATCH END ===':
                    capturing_patch = False
                elif line == '=== GIT DIFF START ===':
                    capturing_diff = True
                elif line == '=== GIT DIFF END ===':
                    capturing_diff = False
                elif line == '=== CHANGED FILES START ===':
                    capturing_files = True
                elif line == '=== CHANGED FILES END ===':
                    capturing_files = False
                elif capturing_patch:
                    git_patch.append(line)
                elif capturing_diff:
                    git_diff.append(line)
                elif capturing_files:
                    if line.strip():
                        changed_files.append(line.strip())

            logger.info(f"🔄 Updating task status to COMPLETED...")

            # Update task in database using async
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(
                DatabaseService.update_task(task_id, user_id, {
                    'status': 'completed',
                    'commit_hash': commit_hash,
                    'git_diff': '\n'.join(git_diff),
                    'git_patch': '\n'.join(git_patch),
                    'changed_files': changed_files,
                    'execution_metadata': {
                        'completed_at': datetime.now().isoformat()
                    }
                })
            )
            loop.close()

            logger.info(f"🎉 Task {task_id} completed successfully! Commit: {commit_hash[:8] if commit_hash else 'N/A'}")

        except Exception as e:
            logger.error(f"💥 Error parsing execution results: {str(e)}")

    @staticmethod
    def _setup_user_auth_directories(user_id: str) -> Dict[str, Dict]:
        """Setup user-specific authentication directories for CLI tools"""
        try:
            # Create user-specific directories on host
            base_auth_dir = Path(f"/tmp/claude-code-auth/{user_id}")
            claude_dir = base_auth_dir / ".claude"
            openai_dir = base_auth_dir / ".openai"
            config_dir = base_auth_dir / ".config/openai"

            # Create directories
            claude_dir.mkdir(parents=True, exist_ok=True)
            openai_dir.mkdir(parents=True, exist_ok=True)
            config_dir.mkdir(parents=True, exist_ok=True)

            # Set permissions
            os.chmod(str(base_auth_dir), 0o755)
            os.chmod(str(claude_dir), 0o755)
            os.chmod(str(openai_dir), 0o755)
            os.chmod(str(config_dir), 0o755)

            logger.info(f"📁 Created auth directories for user {user_id}")

            # Return volume mappings for Docker
            return {
                str(claude_dir): {'bind': '/root/.claude', 'mode': 'rw'},
                str(openai_dir): {'bind': '/root/.openai', 'mode': 'rw'},
                str(config_dir): {'bind': '/root/.config/openai', 'mode': 'rw'}
            }

        except Exception as e:
            logger.error(f"❌ Failed to setup auth directories for user {user_id}: {e}")
            return {}

    @staticmethod
    def get_user_auth_status(user_id: str) -> Dict:
        """Check authentication status by examining mounted directories"""
        try:
            base_auth_dir = Path(f"/tmp/claude-code-auth/{user_id}")
            claude_dir = base_auth_dir / ".claude"
            openai_dir = base_auth_dir / ".openai"

            auth_status = {
                "claude": {
                    "authenticated": False,
                    "session_files": []
                },
                "codex": {
                    "authenticated": False,
                    "session_files": []
                }
            }

            # Check Claude authentication
            if claude_dir.exists():
                session_files = list(claude_dir.glob("*session*")) + list(claude_dir.glob("*auth*"))
                if session_files:
                    auth_status["claude"]["authenticated"] = True
                    auth_status["claude"]["session_files"] = [str(f.name) for f in session_files]

            # Check OpenAI/Codex authentication
            if openai_dir.exists():
                auth_files = list(openai_dir.glob("*")) + list((base_auth_dir / ".config/openai").glob("*"))
                if auth_files:
                    auth_status["codex"]["authenticated"] = True
                    auth_status["codex"]["session_files"] = [str(f.name) for f in auth_files]

            return auth_status

        except Exception as e:
            logger.error(f"❌ Failed to check auth status for user {user_id}: {e}")
            return {
                "claude": {"authenticated": False, "error": str(e)},
                "codex": {"authenticated": False, "error": str(e)}
            }