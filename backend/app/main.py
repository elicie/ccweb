from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.routers import tasks, projects, health, auth, websocket, terminal, setup
from app.services.terminal_service import TerminalService
from app.core.config import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Claude Code FastAPI server...")

    # Initialize services
    try:
        from app.services.database import init_supabase
        init_supabase()
        logger.info("Services initialized successfully")
    except Exception as e:
        logger.warning(f"Service initialization warning: {e}")

    # Start background cleanup loop for terminal containers
    stop_flag = {"stop": False}

    async def _cleanup_loop():
        try:
            while not stop_flag["stop"]:
                try:
                    await TerminalService.cleanup_expired_sessions()
                    await TerminalService.cleanup_dangling_containers()
                except Exception as ce:
                    logger.warning(f"Cleanup loop warning: {ce}")
                # Run every 5 minutes
                await asyncio.sleep(300)
        except Exception as e:
            logger.error(f"Cleanup loop crashed: {e}")

    import asyncio
    cleanup_task = asyncio.create_task(_cleanup_loop())

    try:
        yield
    finally:
        # Shutdown
        logger.info("Shutting down Claude Code FastAPI server...")
        stop_flag["stop"] = True
        try:
            cleanup_task.cancel()
        except Exception:
            pass

app = FastAPI(
    title="Claude Code API",
    description="FastAPI backend for Claude Code and Codex automation",
    version="2.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(tasks.router, prefix="/api", tags=["tasks"])
app.include_router(projects.router, prefix="/api", tags=["projects"])
app.include_router(auth.router, prefix="/api", tags=["authentication"])
app.include_router(websocket.router, prefix="/api", tags=["websocket"])
app.include_router(terminal.router, prefix="/api", tags=["terminal"])
app.include_router(setup.router, prefix="/api", tags=["setup"])

@app.get("/")
async def root():
    return {
        "message": "Claude Code FastAPI Backend",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/api/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.DEBUG
    )
