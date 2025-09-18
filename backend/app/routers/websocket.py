from fastapi import WebSocket, WebSocketDisconnect, Depends
from fastapi.routing import APIRouter
import json
import logging
from typing import Dict, List
import asyncio

from app.core.dependencies import get_user_id_from_websocket
from app.services.database import DatabaseService

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        # user_id -> List[WebSocket]
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # task_id -> List[user_id] (subscribers)
        self.task_subscribers: Dict[int, List[str]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        logger.info(f"🔗 WebSocket connected for user {user_id}")

    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active_connections:
            try:
                self.active_connections[user_id].remove(websocket)
                if not self.active_connections[user_id]:
                    del self.active_connections[user_id]
                logger.info(f"🔌 WebSocket disconnected for user {user_id}")
            except ValueError:
                pass

    async def send_personal_message(self, message: str, user_id: str):
        if user_id in self.active_connections:
            disconnected = []
            for websocket in self.active_connections[user_id]:
                try:
                    await websocket.send_text(message)
                except:
                    disconnected.append(websocket)

            # Clean up disconnected sockets
            for ws in disconnected:
                self.disconnect(ws, user_id)

    async def send_task_update(self, task_id: int, task_data: dict):
        """Send task update to all subscribers"""
        if task_id in self.task_subscribers:
            message = json.dumps({
                "type": "task_update",
                "task_id": task_id,
                "data": task_data
            })

            for user_id in self.task_subscribers[task_id]:
                await self.send_personal_message(message, user_id)

    def subscribe_to_task(self, task_id: int, user_id: str):
        """Subscribe user to task updates"""
        if task_id not in self.task_subscribers:
            self.task_subscribers[task_id] = []
        if user_id not in self.task_subscribers[task_id]:
            self.task_subscribers[task_id].append(user_id)
            logger.info(f"📡 User {user_id} subscribed to task {task_id}")

    def unsubscribe_from_task(self, task_id: int, user_id: str):
        """Unsubscribe user from task updates"""
        if task_id in self.task_subscribers and user_id in self.task_subscribers[task_id]:
            self.task_subscribers[task_id].remove(user_id)
            if not self.task_subscribers[task_id]:
                del self.task_subscribers[task_id]
            logger.info(f"📡 User {user_id} unsubscribed from task {task_id}")

manager = ConnectionManager()

router = APIRouter()

@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await manager.connect(websocket, user_id)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                await handle_websocket_message(message, user_id)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON format"
                }))
            except Exception as e:
                logger.error(f"Error handling WebSocket message: {e}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": str(e)
                }))

    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)

async def handle_websocket_message(message: dict, user_id: str):
    """Handle incoming WebSocket messages"""
    message_type = message.get("type")

    if message_type == "subscribe_task":
        task_id = message.get("task_id")
        if task_id:
            # Verify user has access to this task
            task = await DatabaseService.get_task_by_id(task_id, user_id)
            if task:
                manager.subscribe_to_task(task_id, user_id)
                await manager.send_personal_message(json.dumps({
                    "type": "subscribed",
                    "task_id": task_id
                }), user_id)
            else:
                await manager.send_personal_message(json.dumps({
                    "type": "error",
                    "message": "Task not found or access denied"
                }), user_id)

    elif message_type == "unsubscribe_task":
        task_id = message.get("task_id")
        if task_id:
            manager.unsubscribe_from_task(task_id, user_id)
            await manager.send_personal_message(json.dumps({
                "type": "unsubscribed",
                "task_id": task_id
            }), user_id)

    elif message_type == "ping":
        await manager.send_personal_message(json.dumps({
            "type": "pong"
        }), user_id)

# Function to be called from other services
async def broadcast_task_update(task_id: int, task_data: dict):
    """Broadcast task update to all connected clients"""
    await manager.send_task_update(task_id, task_data)