from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Header
from typing import Optional, List
import logging
from datetime import datetime

from app.models.task import (
    TaskCreate, TaskResponse, TaskUpdate, PRCreate,
    TaskStatus, AIModel
)
from app.services.database import DatabaseService
from app.services.ai_service import AIService
from app.services.github_service import GitHubService
from app.core.dependencies import get_user_id

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/tasks", response_model=dict)
async def start_task(
    task_data: TaskCreate,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_user_id)
):
    """Start a new Claude Code or Codex automation task"""
    try:
        # Validate model selection
        if task_data.model not in [AIModel.CLAUDE, AIModel.CODEX]:
            raise HTTPException(
                status_code=400,
                detail="model must be either 'claude' or 'codex'"
            )

        # Create initial chat message
        chat_messages = [{
            'role': 'user',
            'content': task_data.prompt.strip(),
            'timestamp': datetime.utcnow().isoformat()
        }]

        # Create task in database
        task = await DatabaseService.create_task(
            user_id=user_id,
            project_id=task_data.project_id,
            repo_url=task_data.repo_url,
            target_branch=task_data.branch,
            agent=task_data.model.value,
            chat_messages=chat_messages
        )

        if not task:
            raise HTTPException(status_code=500, detail="Failed to create task")

        # Start task in background
        background_tasks.add_task(
            AIService.run_ai_task,
            task['id'],
            user_id,
            task_data.github_token
        )

        return {
            'status': 'success',
            'task_id': task['id'],
            'message': 'Task started successfully'
        }

    except Exception as e:
        logger.error(f"Error starting task: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tasks/{task_id}", response_model=dict)
async def get_task_status(
    task_id: int,
    user_id: str = Depends(get_user_id)
):
    """Get the status of a specific task"""
    try:
        task = await DatabaseService.get_task_by_id(task_id, user_id)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        # Get the latest user prompt from chat messages
        prompt = ""
        if task.get('chat_messages'):
            for msg in task['chat_messages']:
                if msg.get('role') == 'user':
                    prompt = msg.get('content', '')
                    break

        return {
            'status': 'success',
            'task': {
                'id': task['id'],
                'status': task['status'],
                'prompt': prompt,
                'repo_url': task['repo_url'],
                'branch': task['target_branch'],
                'model': task.get('agent', 'claude'),
                'commit_hash': task.get('commit_hash'),
                'changed_files': task.get('changed_files', []),
                'error': task.get('error'),
                'created_at': task['created_at'],
                'project_id': task.get('project_id')
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching task status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tasks", response_model=dict)
async def list_tasks(
    project_id: Optional[int] = None,
    user_id: str = Depends(get_user_id)
):
    """List all tasks for the authenticated user"""
    try:
        tasks = await DatabaseService.get_user_tasks(user_id, project_id)

        # Format tasks for response
        formatted_tasks = {}
        for task in tasks:
            # Get the latest user prompt from chat messages
            prompt = ""
            if task.get('chat_messages'):
                for msg in task['chat_messages']:
                    if msg.get('role') == 'user':
                        prompt = msg.get('content', '')
                        break

            formatted_tasks[str(task['id'])] = {
                'id': task['id'],
                'status': task['status'],
                'created_at': task['created_at'],
                'prompt': prompt[:50] + '...' if len(prompt) > 50 else prompt,
                'has_patch': bool(task.get('git_patch')),
                'project_id': task.get('project_id'),
                'repo_url': task.get('repo_url'),
                'agent': task.get('agent', 'claude'),
                'chat_messages': task.get('chat_messages', [])
            }

        return {
            'status': 'success',
            'tasks': formatted_tasks,
            'total_tasks': len(tasks)
        }

    except Exception as e:
        logger.error(f"Error listing tasks: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tasks/{task_id}/details", response_model=dict)
async def get_task_details(
    task_id: int,
    user_id: str = Depends(get_user_id)
):
    """Get detailed information about a specific task"""
    try:
        task = await DatabaseService.get_task_by_id(task_id, user_id)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        return {
            'status': 'success',
            'task': task
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching task details: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/tasks/{task_id}/chat", response_model=dict)
async def add_chat_message(
    task_id: int,
    chat_data: dict,
    user_id: str = Depends(get_user_id)
):
    """Add a chat message to a task"""
    try:
        content = chat_data.get('content')
        role = chat_data.get('role', 'user')

        if not content:
            raise HTTPException(status_code=400, detail='content is required')

        if role not in ['user', 'assistant']:
            raise HTTPException(status_code=400, detail='role must be either "user" or "assistant"')

        task = await DatabaseService.add_chat_message(task_id, user_id, role, content)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        return {
            'status': 'success',
            'task': task
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding chat message: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/tasks/{task_id}/pr", response_model=dict)
async def create_pull_request(
    task_id: int,
    pr_data: PRCreate,
    user_id: str = Depends(get_user_id)
):
    """Create a pull request by applying the saved patch to a fresh repo clone"""
    try:
        task = await DatabaseService.get_task_by_id(task_id, user_id)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        if task['status'] != TaskStatus.COMPLETED.value:
            raise HTTPException(status_code=400, detail="Task not completed yet")

        if not task.get('git_patch'):
            raise HTTPException(status_code=400, detail="No patch data available for this task")

        # Create PR using GitHub service
        result = await GitHubService.create_pull_request(
            task=task,
            pr_data=pr_data.dict(),
            user_id=user_id
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating PR: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tasks/{task_id}/git-diff", response_model=dict)
async def get_git_diff(
    task_id: int,
    user_id: str = Depends(get_user_id)
):
    """Get git diff for a task (legacy endpoint for compatibility)"""
    try:
        task = await DatabaseService.get_task_by_id(task_id, user_id)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        return {
            'status': 'success',
            'git_diff': task.get('git_diff', ''),
            'task_id': task_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching git diff: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/validate-token", response_model=dict)
async def validate_github_token(token_data: dict):
    """Validate GitHub token and check permissions"""
    try:
        result = await GitHubService.validate_token(
            github_token=token_data.github_token,
            repo_url=token_data.repo_url
        )
        return result

    except Exception as e:
        logger.error(f"Token validation error: {str(e)}")
        raise HTTPException(
            status_code=401,
            detail=f"Token validation failed: {str(e)}"
        )