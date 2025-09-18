import asyncio
import docker
import logging
import uuid
import json
import socket as sock_lib
import struct
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
from app.services.user_data_service import user_data_service

logger = logging.getLogger(__name__)

# Docker client
docker_client = docker.from_env()

class TerminalService:
    """Handle web-based terminal access to Docker containers"""

    # Store active terminal sessions
    active_sessions: Dict[str, Dict] = {}

    @staticmethod
    async def create_terminal_session(user_id: str, cli_type: str = "claude") -> Dict:
        """Create a new terminal session in AI CLI container"""
        try:
            session_id = str(uuid.uuid4())
            logger.info(f"Creating terminal session {session_id} for user {user_id}, CLI type: {cli_type}")

            # Initialize user directories
            init_result = user_data_service.initialize_user_directories(user_id)
            logger.info(f"User directories initialized: {init_result}")

            # Get volume mounts for user data
            volume_mounts_raw = user_data_service.get_volume_mounts(user_id)
            logger.info(f"Volume mounts raw: {volume_mounts_raw}")

            # Convert volume mounts to Docker format
            # Docker expects: {host_path: {'bind': container_path, 'mode': 'rw'}}
            volume_mounts = {}
            for host_path, container_path in volume_mounts_raw.items():
                volume_mounts[host_path] = {
                    'bind': container_path,
                    'mode': 'rw'
                }
            logger.info(f"Docker volume mounts: {volume_mounts}")

            # Choose Docker image based on CLI type
            if cli_type == "claude":
                image_name = 'claude-automation:latest'
            elif cli_type == "codex":
                image_name = 'codex-automation:latest'
            else:
                image_name = 'claude-automation:latest'  # Default to Claude

            logger.info(f"Using Docker image: {image_name}")

            # Create interactive container for terminal session
            logger.info("Creating Docker container...")
            # Attach lifecycle labels for cleanup/ownership
            labels = {
                'app': 'claude-code',
                'purpose': 'terminal',
                'owner': user_id,
                'session_id': session_id,
                'cli_type': cli_type,
                'created_at': datetime.utcnow().isoformat(),
                'ttl_minutes': '60'
            }
            container = docker_client.containers.run(
                image_name,
                command=['/bin/bash'],
                detach=True,
                tty=True,
                stdin_open=True,
                working_dir='/workspace',
                volumes=volume_mounts,
                environment={
                    'TERM': 'xterm-256color',
                    'USER_ID': user_id,
                    'CLI_TYPE': cli_type
                },
                labels=labels,
                name=f'terminal-session-{session_id}',
                remove=False  # Keep container for session
            )
            logger.info(f"Container created successfully: {container.id}")

            # Store session info
            TerminalService.active_sessions[session_id] = {
                'user_id': user_id,
                'container_id': container.id,
                'container': container,
                'created_at': datetime.now(),
                'last_activity': datetime.now()
            }

            logger.info(f"🖥️ Created terminal session {session_id} for user {user_id}")

            return {
                'session_id': session_id,
                'container_id': container.id,
                'status': 'created',
                'message': '터미널 세션이 생성되었습니다'
            }

        except Exception as e:
            logger.error(f"❌ Failed to create terminal session: {e}")
            return {
                'error': str(e),
                'status': 'failed'
            }

    @staticmethod
    async def execute_command(session_id: str, command: str) -> Dict:
        """Execute command in terminal session"""
        try:
            if session_id not in TerminalService.active_sessions:
                return {
                    'error': 'Session not found',
                    'status': 'error'
                }

            session = TerminalService.active_sessions[session_id]
            container = session['container']

            # Update last activity
            session['last_activity'] = datetime.now()

            # Execute command in container
            exec_result = container.exec_run(
                command,
                tty=True,
                stdin=True,
                stdout=True,
                stderr=True,
                detach=False
            )

            output = exec_result.output.decode('utf-8') if exec_result.output else ''

            logger.info(f"🔧 Executed command in session {session_id}: {command[:50]}...")

            return {
                'output': output,
                'exit_code': exec_result.exit_code,
                'status': 'executed'
            }

        except Exception as e:
            logger.error(f"❌ Failed to execute command: {e}")
            return {
                'error': str(e),
                'status': 'error'
            }

    @staticmethod
    async def stream_terminal_io(session_id: str, websocket):
        """Real interactive terminal using Docker attach socket with tmux"""
        try:
            if session_id not in TerminalService.active_sessions:
                await websocket.send_bytes(b'\x1b[31mTerminal session not found\x1b[0m\r\n')
                return

            session = TerminalService.active_sessions[session_id]
            container = session['container']
            user_id = session['user_id']

            logger.info(f"🔄 Started terminal streaming for session {session_id}")

            # Create tmux session name based on user_id
            tmux_session = f"user_{user_id}"

            # Create exec instance for tmux session
            # tmux new -A -s user_<uid> means:
            # new: create new session
            # -A: attach if session exists, otherwise create new
            # -s: session name
            exec_id = docker_client.api.exec_create(
                container.id,
                ['tmux', 'new', '-A', '-s', tmux_session],
                stdin=True,
                tty=True,
                stdout=True,
                stderr=True,
                environment={
                    'TERM': 'xterm-256color',
                    'USER_ID': user_id
                }
            )['Id']

            # Start exec with socket
            exec_socket = docker_client.api.exec_start(
                exec_id,
                socket=True,
                tty=True
            )

            # Set socket to non-blocking
            exec_socket.setblocking(0)

            async def read_from_docker():
                """Read raw PTY output from Docker and send to WebSocket"""
                while True:
                    try:
                        # Try to read from socket
                        data = exec_socket.recv(65536)  # Larger buffer for better performance
                        if data:
                            # Send raw binary data directly to WebSocket
                            # This is the raw PTY stream (binary)
                            await websocket.send_bytes(data)
                    except BlockingIOError:
                        # No data available, wait a bit
                        await asyncio.sleep(0.01)
                    except Exception as e:
                        logger.error(f"Error reading from Docker: {e}")
                        break

            # Start reading task
            read_task = asyncio.create_task(read_from_docker())

            try:
                # Handle input from WebSocket
                while True:
                    # Receive can be either text or bytes
                    message = await websocket.receive()

                    if 'text' in message:
                        # Handle JSON-wrapped input for compatibility
                        try:
                            data = json.loads(message['text'])
                            if data.get('type') == 'input':
                                input_data = data.get('data', '')
                                exec_socket.send(input_data.encode('utf-8'))
                        except json.JSONDecodeError:
                            # Raw text input
                            exec_socket.send(message['text'].encode('utf-8'))
                    elif 'bytes' in message:
                        # Raw binary input (preferred for PTY)
                        exec_socket.send(message['bytes'])

                    session['last_activity'] = datetime.now()

            except Exception as e:
                logger.error(f"WebSocket error in terminal session: {e}")
            finally:
                read_task.cancel()
                try:
                    exec_socket.close()
                except:
                    pass

        except Exception as e:
            logger.error(f"❌ Failed to stream terminal I/O: {e}")
            try:
                await websocket.send_bytes(f"\x1b[31mError: {str(e)}\x1b[0m\r\n".encode('utf-8'))
            except:
                pass

    @staticmethod
    async def close_terminal_session(session_id: str) -> Dict:
        """Close terminal session and cleanup container"""
        try:
            if session_id not in TerminalService.active_sessions:
                return {
                    'error': 'Session not found',
                    'status': 'error'
                }

            session = TerminalService.active_sessions[session_id]
            container = session['container']

            # Close socket if exists
            if 'socket' in session:
                session['socket'].close()

            # Stop and remove container
            container.stop()
            container.remove()

            # Remove session from active sessions
            del TerminalService.active_sessions[session_id]

            logger.info(f"🗑️ Closed terminal session {session_id}")

            return {
                'status': 'closed',
                'message': '터미널 세션이 종료되었습니다'
            }

        except Exception as e:
            logger.error(f"❌ Failed to close terminal session: {e}")
            return {
                'error': str(e),
                'status': 'error'
            }

    @staticmethod
    async def cleanup_expired_sessions():
        """Cleanup expired terminal sessions"""
        try:
            now = datetime.now()
            expired_sessions = []

            for session_id, session in TerminalService.active_sessions.items():
                # Remove sessions inactive for more than 1 hour
                if now - session['last_activity'] > timedelta(hours=1):
                    expired_sessions.append(session_id)

            for session_id in expired_sessions:
                await TerminalService.close_terminal_session(session_id)
                logger.info(f"🧹 Cleaned up expired session {session_id}")

            if expired_sessions:
                logger.info(f"🧹 Cleaned up {len(expired_sessions)} expired terminal sessions")

        except Exception as e:
            logger.error(f"❌ Failed to cleanup expired sessions: {e}")

    @staticmethod
    async def cleanup_dangling_containers(max_age_minutes: int = 120):
        """Clean up containers created by this service that linger beyond TTL.
        Uses Docker labels to find and remove orphaned containers even across restarts."""
        try:
            cutoff = datetime.utcnow() - timedelta(minutes=max_age_minutes)
            containers = docker_client.containers.list(all=True, filters={"label": "app=claude-code"})
            removed = 0
            for c in containers:
                labels = c.labels or {}
                purpose = labels.get('purpose')
                created_at = labels.get('created_at')
                ttl_min = labels.get('ttl_minutes')

                # Only manage terminal/auth related containers
                if purpose not in {"terminal", "auth"}:
                    continue

                try:
                    created_dt = datetime.fromisoformat(created_at) if created_at else None
                except Exception:
                    created_dt = None

                # If not in in-memory sessions or beyond TTL, remove
                session_id = labels.get('session_id')
                in_memory = session_id and session_id in TerminalService.active_sessions

                expired_by_ttl = False
                if created_dt:
                    ttl = int(ttl_min) if ttl_min and ttl_min.isdigit() else 60
                    expired_by_ttl = created_dt + timedelta(minutes=ttl) < datetime.utcnow()

                expired_by_age = (created_dt and created_dt < cutoff)

                if (not in_memory and (expired_by_ttl or expired_by_age)) or c.status in {"exited", "dead"}:
                    try:
                        if c.status == "running":
                            c.stop()
                        c.remove()
                        removed += 1
                    except Exception as re:
                        logger.warning(f"Failed removing container {c.id[:12]}: {re}")

            if removed:
                logger.info(f"🧽 Removed {removed} dangling containers (labels app=claude-code)")

        except Exception as e:
            logger.error(f"❌ Failed to cleanup dangling containers: {e}")

    @staticmethod
    def get_session_info(session_id: str) -> Optional[Dict]:
        """Get terminal session information"""
        if session_id in TerminalService.active_sessions:
            session = TerminalService.active_sessions[session_id]
            return {
                'session_id': session_id,
                'user_id': session['user_id'],
                'container_id': session['container_id'],
                'created_at': session['created_at'].isoformat(),
                'last_activity': session['last_activity'].isoformat(),
                'status': 'active'
            }
        return None

    @staticmethod
    def list_user_sessions(user_id: str) -> list:
        """List all active sessions for a user"""
        user_sessions = []
        for session_id, session in TerminalService.active_sessions.items():
            if session['user_id'] == user_id:
                user_sessions.append(TerminalService.get_session_info(session_id))
        return user_sessions