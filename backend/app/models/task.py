from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class AIModel(str, Enum):
    CLAUDE = "claude"
    CODEX = "codex"

class ChatMessage(BaseModel):
    role: str = Field(..., description="Role of the message sender (user/assistant)")
    content: str = Field(..., description="Content of the message")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class TaskCreate(BaseModel):
    prompt: str = Field(..., description="The prompt for the AI model")
    repo_url: str = Field(..., description="GitHub repository URL")
    branch: str = Field(default="main", description="Target branch")
    model: AIModel = Field(default=AIModel.CLAUDE, description="AI model to use")
    project_id: Optional[int] = Field(None, description="Optional project association")

class TaskUpdate(BaseModel):
    status: Optional[TaskStatus] = None
    error: Optional[str] = None
    commit_hash: Optional[str] = None
    git_diff: Optional[str] = None
    git_patch: Optional[str] = None
    changed_files: Optional[List[str]] = None
    execution_metadata: Optional[Dict[str, Any]] = None

class TaskResponse(BaseModel):
    id: int
    user_id: str
    project_id: Optional[int]
    repo_url: str
    target_branch: str
    agent: AIModel
    status: TaskStatus
    chat_messages: List[ChatMessage]
    commit_hash: Optional[str] = None
    changed_files: List[str] = []
    error: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    pr_branch: Optional[str] = None
    pr_number: Optional[int] = None
    pr_url: Optional[str] = None

class PRCreate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None

# Remove GitHub token validation - will be handled differently
class ModelAuthRequest(BaseModel):
    model: AIModel = Field(..., description="AI model to authenticate")
    email: Optional[str] = Field(None, description="Email for authentication (if required)")

class ModelAuthStatus(BaseModel):
    model: AIModel
    authenticated: bool
    email: Optional[str] = None
    auth_method: str  # "email", "token", "local"
    expires_at: Optional[datetime] = None