import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
import asyncio
import json
from functools import wraps

try:
    from supabase import create_client, Client
except ImportError:
    # Fallback for development
    class Client:
        pass
    def create_client(*args, **kwargs):
        return None

from app.core.config import settings

logger = logging.getLogger(__name__)

# Initialize Supabase client
supabase: Optional[Client] = None

def init_supabase():
    """Initialize Supabase client"""
    global supabase

    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        logger.warning("Missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY environment variables")
        return None

    try:
        supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
        logger.info("Supabase client initialized successfully")
        return supabase
    except Exception as e:
        logger.error(f"Failed to initialize Supabase client: {e}")
        return None

def async_db_operation(func):
    """Decorator to make database operations async"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, func, *args, **kwargs)
    return wrapper

class DatabaseService:

    @staticmethod
    def ensure_supabase():
        """Ensure Supabase client is initialized"""
        global supabase
        if supabase is None:
            supabase = init_supabase()
        if supabase is None:
            raise Exception("Supabase client not available")
        return supabase

    # Project Operations
    @staticmethod
    @async_db_operation
    def _create_project_sync(user_id: str, name: str, description: str, repo_url: str,
                            repo_name: str, repo_owner: str, settings_data: Dict = None) -> Dict:
        """Create a new project (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()
            project_data = {
                'user_id': user_id,
                'name': name,
                'description': description,
                'repo_url': repo_url,
                'repo_name': repo_name,
                'repo_owner': repo_owner,
                'settings': settings_data or {},
                'is_active': True
            }

            result = client.table('projects').insert(project_data).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating project: {e}")
            raise

    @staticmethod
    async def create_project(user_id: str, name: str, description: str, repo_url: str,
                           repo_name: str, repo_owner: str, settings_data: Dict = None) -> Dict:
        """Create a new project"""
        return await DatabaseService._create_project_sync(
            user_id, name, description, repo_url, repo_name, repo_owner, settings_data
        )

    @staticmethod
    @async_db_operation
    def _get_user_projects_sync(user_id: str) -> List[Dict]:
        """Get all projects for a user (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()
            result = client.table('projects').select('*').eq('user_id', user_id).order('created_at', desc=True).execute()
            return result.data or []
        except Exception as e:
            logger.error(f"Error fetching user projects: {e}")
            raise

    @staticmethod
    async def get_user_projects(user_id: str) -> List[Dict]:
        """Get all projects for a user"""
        try:
            # For prototype, return empty list if no database connection
            if not supabase:
                logger.info(f"No database connection - returning empty projects for user {user_id}")
                return []
            return await DatabaseService._get_user_projects_sync(user_id)
        except Exception as e:
            logger.warning(f"Database error for user {user_id}: {e}")
            return []

    @staticmethod
    @async_db_operation
    def _get_project_by_id_sync(project_id: int, user_id: str) -> Optional[Dict]:
        """Get a specific project by ID for a user (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()
            result = client.table('projects').select('*').eq('id', project_id).eq('user_id', user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error fetching project {project_id}: {e}")
            raise

    @staticmethod
    async def get_project_by_id(project_id: int, user_id: str) -> Optional[Dict]:
        """Get a specific project by ID for a user"""
        return await DatabaseService._get_project_by_id_sync(project_id, user_id)

    @staticmethod
    @async_db_operation
    def _update_project_sync(project_id: int, user_id: str, updates: Dict) -> Optional[Dict]:
        """Update a project (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()
            updates['updated_at'] = datetime.utcnow().isoformat()
            result = client.table('projects').update(updates).eq('id', project_id).eq('user_id', user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating project {project_id}: {e}")
            raise

    @staticmethod
    async def update_project(project_id: int, user_id: str, updates: Dict) -> Optional[Dict]:
        """Update a project"""
        return await DatabaseService._update_project_sync(project_id, user_id, updates)

    @staticmethod
    @async_db_operation
    def _delete_project_sync(project_id: int, user_id: str) -> bool:
        """Delete a project (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()
            result = client.table('projects').delete().eq('id', project_id).eq('user_id', user_id).execute()
            return len(result.data) > 0
        except Exception as e:
            logger.error(f"Error deleting project {project_id}: {e}")
            raise

    @staticmethod
    async def delete_project(project_id: int, user_id: str) -> bool:
        """Delete a project"""
        return await DatabaseService._delete_project_sync(project_id, user_id)

    # Task Operations
    @staticmethod
    @async_db_operation
    def _create_task_sync(user_id: str, project_id: int = None, repo_url: str = None,
                         target_branch: str = 'main', agent: str = 'claude',
                         chat_messages: List[Dict] = None) -> Dict:
        """Create a new task (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()
            task_data = {
                'user_id': user_id,
                'project_id': project_id,
                'repo_url': repo_url,
                'target_branch': target_branch,
                'agent': agent,
                'status': 'pending',
                'chat_messages': chat_messages or [],
                'execution_metadata': {}
            }

            result = client.table('tasks').insert(task_data).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating task: {e}")
            raise

    @staticmethod
    async def create_task(user_id: str, project_id: int = None, repo_url: str = None,
                         target_branch: str = 'main', agent: str = 'claude',
                         chat_messages: List[Dict] = None) -> Dict:
        """Create a new task"""
        return await DatabaseService._create_task_sync(
            user_id, project_id, repo_url, target_branch, agent, chat_messages
        )

    @staticmethod
    @async_db_operation
    def _get_user_tasks_sync(user_id: str, project_id: int = None) -> List[Dict]:
        """Get all tasks for a user, optionally filtered by project (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()
            query = client.table('tasks').select('*').eq('user_id', user_id)
            if project_id:
                query = query.eq('project_id', project_id)
            result = query.order('created_at', desc=True).execute()
            return result.data or []
        except Exception as e:
            logger.error(f"Error fetching user tasks: {e}")
            raise

    @staticmethod
    async def get_user_tasks(user_id: str, project_id: int = None) -> List[Dict]:
        """Get all tasks for a user, optionally filtered by project"""
        return await DatabaseService._get_user_tasks_sync(user_id, project_id)

    @staticmethod
    @async_db_operation
    def _get_task_by_id_sync(task_id: int, user_id: str) -> Optional[Dict]:
        """Get a specific task by ID for a user (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()
            result = client.table('tasks').select('*').eq('id', task_id).eq('user_id', user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error fetching task {task_id}: {e}")
            raise

    @staticmethod
    async def get_task_by_id(task_id: int, user_id: str) -> Optional[Dict]:
        """Get a specific task by ID for a user"""
        return await DatabaseService._get_task_by_id_sync(task_id, user_id)

    @staticmethod
    @async_db_operation
    def _update_task_sync(task_id: int, user_id: str, updates: Dict) -> Optional[Dict]:
        """Update a task (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()

            # Handle timestamps
            if 'status' in updates:
                if updates['status'] == 'running' and 'started_at' not in updates:
                    updates['started_at'] = datetime.utcnow().isoformat()
                elif updates['status'] in ['completed', 'failed', 'cancelled'] and 'completed_at' not in updates:
                    updates['completed_at'] = datetime.utcnow().isoformat()

            updates['updated_at'] = datetime.utcnow().isoformat()
            result = client.table('tasks').update(updates).eq('id', task_id).eq('user_id', user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating task {task_id}: {e}")
            raise

    @staticmethod
    async def update_task(task_id: int, user_id: str, updates: Dict) -> Optional[Dict]:
        """Update a task"""
        return await DatabaseService._update_task_sync(task_id, user_id, updates)

    @staticmethod
    @async_db_operation
    def _add_chat_message_sync(task_id: int, user_id: str, role: str, content: str) -> Optional[Dict]:
        """Add a chat message to a task (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()

            # Get current task
            task = client.table('tasks').select('*').eq('id', task_id).eq('user_id', user_id).execute()
            if not task.data:
                return None

            task_data = task.data[0]

            # Add new message
            chat_messages = task_data.get('chat_messages', [])
            new_message = {
                'role': role,
                'content': content,
                'timestamp': datetime.utcnow().isoformat()
            }
            chat_messages.append(new_message)

            # Update task
            result = client.table('tasks').update({'chat_messages': chat_messages}).eq('id', task_id).eq('user_id', user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error adding chat message to task {task_id}: {e}")
            raise

    @staticmethod
    async def add_chat_message(task_id: int, user_id: str, role: str, content: str) -> Optional[Dict]:
        """Add a chat message to a task"""
        return await DatabaseService._add_chat_message_sync(task_id, user_id, role, content)

    # User Operations
    @staticmethod
    @async_db_operation
    def _get_user_by_id_sync(user_id: str) -> Optional[Dict]:
        """Get user by ID (sync version)"""
        try:
            client = DatabaseService.ensure_supabase()
            result = client.table('users').select('*').eq('id', user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting user: {e}")
            return None

    @staticmethod
    async def get_user_by_id(user_id: str) -> Optional[Dict]:
        """Get user by ID"""
        return await DatabaseService._get_user_by_id_sync(user_id)

# Initialize Supabase on module import
init_supabase()