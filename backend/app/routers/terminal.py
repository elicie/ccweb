from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import json
import logging
from typing import Dict, Optional

from app.core.dependencies import get_user_id
from app.services.terminal_service import TerminalService

class CreateTerminalRequest(BaseModel):
    cli_type: Optional[str] = "claude"

class ExecuteCommandRequest(BaseModel):
    command: str

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/terminal/create", response_model=dict)
async def create_terminal_session(
    request: CreateTerminalRequest,
    user_id: str = Depends(get_user_id)
):
    """Create a new terminal session for CLI authentication"""
    try:
        result = await TerminalService.create_terminal_session(user_id, request.cli_type)
        return result

    except Exception as e:
        logger.error(f"Error creating terminal session: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/terminal/{session_id}/execute", response_model=dict)
async def execute_terminal_command(
    session_id: str,
    request: ExecuteCommandRequest,
    user_id: str = Depends(get_user_id)
):
    """Execute a command in terminal session"""
    try:
        result = await TerminalService.execute_command(session_id, request.command)
        return result

    except Exception as e:
        logger.error(f"Error executing terminal command: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/terminal/{session_id}", response_model=dict)
async def close_terminal_session(
    session_id: str,
    user_id: str = Depends(get_user_id)
):
    """Close terminal session"""
    try:
        result = await TerminalService.close_terminal_session(session_id)
        return result

    except Exception as e:
        logger.error(f"Error closing terminal session: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/terminal/{session_id}/info", response_model=dict)
async def get_terminal_session_info(
    session_id: str,
    user_id: str = Depends(get_user_id)
):
    """Get terminal session information"""
    try:
        info = TerminalService.get_session_info(session_id)
        if not info:
            raise HTTPException(status_code=404, detail="Terminal session not found")

        return info

    except Exception as e:
        logger.error(f"Error getting terminal session info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/terminal/sessions", response_model=dict)
async def list_terminal_sessions(user_id: str = Depends(get_user_id)):
    """List all active terminal sessions for user"""
    try:
        sessions = TerminalService.list_user_sessions(user_id)
        return {
            'sessions': sessions,
            'count': len(sessions)
        }

    except Exception as e:
        logger.error(f"Error listing terminal sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.websocket("/terminal/{session_id}/stream")
async def terminal_websocket(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for terminal I/O streaming"""
    await websocket.accept()
    logger.info(f"🔗 WebSocket connected for terminal session {session_id}")

    try:
        # Start terminal streaming
        await TerminalService.stream_terminal_io(session_id, websocket)

    except WebSocketDisconnect:
        logger.info(f"🔌 WebSocket disconnected for terminal session {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error for terminal session {session_id}: {e}")
        try:
            await websocket.send_text(json.dumps({
                'type': 'error',
                'message': str(e)
            }))
        except:
            pass
    finally:
        try:
            await websocket.close()
        except:
            pass