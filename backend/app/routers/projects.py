from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List, Dict
import logging
import re

from app.core.dependencies import get_user_id
from app.database import db

logger = logging.getLogger(__name__)
router = APIRouter()

def parse_repo_url(repo_url: str):
    """Parse GitHub or GitLab URL to extract platform, owner and repo name"""
    # Handle both https and git URLs for GitHub and GitLab
    patterns = [
        # GitHub patterns
        (r'https://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$', 'github'),
        (r'git@github\.com:([^/]+)/([^/]+?)(?:\.git)?$', 'github'),
        # GitLab patterns
        (r'https://gitlab\.com/([^/]+)/([^/]+?)(?:\.git)?/?$', 'gitlab'),
        (r'git@gitlab\.com:([^/]+)/([^/]+?)(?:\.git)?$', 'gitlab'),
    ]

    for pattern, platform in patterns:
        match = re.match(pattern, repo_url.strip())
        if match:
            owner, repo = match.groups()
            # Remove .git suffix if present
            if repo.endswith('.git'):
                repo = repo[:-4]
            return platform, owner, repo

    raise ValueError(f"Invalid repository URL format. Supported: GitHub, GitLab")

@router.get("/projects", response_model=dict)
async def get_projects(user_id: str = Depends(get_user_id)):
    """Get all projects for the authenticated user"""
    try:
        projects = db.get_user_projects(user_id)
        return {
            'status': 'success',
            'projects': projects
        }

    except Exception as e:
        logger.error(f"Error fetching projects: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/projects", response_model=dict)
async def create_project(
    project_data: dict,
    user_id: str = Depends(get_user_id)
):
    """Create a new project"""
    try:
        # Required fields
        name = project_data.get('name')
        project_type = project_data.get('project_type', 'new')

        if not name:
            raise HTTPException(status_code=400, detail='Project name is required')

        # Parse repository URL for existing projects
        repo_url = project_data.get('repo_url', '')
        platform = None
        repo_owner = None
        repo_name = None

        if project_type == 'existing' and repo_url:
            try:
                platform, repo_owner, repo_name = parse_repo_url(repo_url)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
        elif project_type == 'existing' and not repo_url:
            raise HTTPException(status_code=400, detail='Repository URL is required for existing projects')

        # Create project data
        project_data_dict = {
            'name': name,
            'description': project_data.get('description', ''),
            'repo_url': repo_url,
            'cli_type': project_data.get('cli_type', 'claude'),
            'project_type': project_type,
            'platform': platform,
            'repo_owner': repo_owner,
            'repo_name': repo_name,
            'settings': project_data.get('settings', {})
        }

        # Create project in database
        project = db.create_project(user_id, project_data_dict)

        logger.info(f"Created project '{name}' for user {user_id} (type: {project_type})")

        return {
            'status': 'success',
            'project': project
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}", response_model=dict)
async def get_project(
    project_id: str,  # Changed to str to handle UUIDs
    user_id: str = Depends(get_user_id)
):
    """Get a specific project"""
    try:
        project = db.get_project(project_id, user_id)
        if not project:
            raise HTTPException(status_code=404, detail='Project not found')

        return project  # Return project directly, not wrapped in dict

    except Exception as e:
        logger.error(f"Error fetching project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/projects/{project_id}", response_model=dict)
async def update_project(
    project_id: str,
    project_data: dict,
    user_id: str = Depends(get_user_id)
):
    """Update a project"""
    try:
        # If repo_url is being updated, parse it
        if 'repo_url' in project_data:
            try:
                platform, repo_owner, repo_name = parse_repo_url(project_data['repo_url'])
                project_data['platform'] = platform
                project_data['repo_owner'] = repo_owner
                project_data['repo_name'] = repo_name
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

        project = db.update_project(project_id, user_id, project_data)
        if not project:
            raise HTTPException(status_code=404, detail='Project not found')

        return {
            'status': 'success',
            'project': project
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/projects/{project_id}", response_model=dict)
async def delete_project(
    project_id: str,
    user_id: str = Depends(get_user_id)
):
    """Delete a project"""
    try:
        success = db.delete_project(project_id, user_id)
        if not success:
            raise HTTPException(status_code=404, detail='Project not found')

        return {
            'status': 'success',
            'message': 'Project deleted successfully'
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}/agents", response_model=dict)
async def get_project_agents(
    project_id: str,
    user_id: str = Depends(get_user_id)
):
    """Get all agents for a specific project"""
    try:
        # Verify project exists and belongs to user
        project = db.get_project(project_id, user_id)
        if not project:
            raise HTTPException(status_code=404, detail='Project not found')

        agents = db.get_project_agents(project_id, user_id)
        return {
            'status': 'success',
            'agents': agents
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching agents for project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/projects/{project_id}/agents", response_model=dict)
async def create_project_agent(
    project_id: str,
    agent_data: dict,
    user_id: str = Depends(get_user_id)
):
    """Create a new agent for a project"""
    try:
        # Verify project exists and belongs to user
        project = db.get_project(project_id, user_id)
        if not project:
            raise HTTPException(status_code=404, detail='Project not found')

        agent_type = agent_data.get('type', 'claude')
        if agent_type not in ['claude', 'codex']:
            raise HTTPException(status_code=400, detail='Invalid agent type')

        agent = db.create_agent(project_id, user_id, agent_type)

        return {
            'status': 'success',
            'agent': agent
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating agent for project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}/tasks", response_model=dict)
async def get_project_tasks(
    project_id: str,
    user_id: str = Depends(get_user_id)
):
    """Get all tasks for a specific project"""
    try:
        # Verify project exists and belongs to user
        project = db.get_project(project_id, user_id)
        if not project:
            raise HTTPException(status_code=404, detail='Project not found')

        # For now, return empty tasks list since we don't have task implementation
        tasks = []
        return {
            'status': 'success',
            'tasks': tasks
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching tasks for project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))