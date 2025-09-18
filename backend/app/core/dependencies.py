from fastapi import HTTPException, Header, WebSocket, Query
from typing import Annotated

async def get_user_id(x_user_id: Annotated[str, Header(alias="X-User-ID")]) -> str:
    """Extract and validate user ID from headers"""
    if not x_user_id:
        raise HTTPException(status_code=400, detail="User ID required")
    return x_user_id

async def get_user_id_from_websocket(user_id: str) -> str:
    """Extract and validate user ID from WebSocket path parameter"""
    if not user_id:
        raise HTTPException(status_code=400, detail="User ID required")
    return user_id

async def get_optional_user_id(x_user_id: Annotated[str, Header(alias="X-User-ID", default=None)]) -> str:
    """Extract user ID from headers (optional)"""
    return x_user_id