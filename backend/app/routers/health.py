from fastapi import APIRouter
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Claude Code FastAPI Backend",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }

@router.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check with service status"""
    try:
        # Check database connection
        from app.services.database import DatabaseService
        db_status = "unknown"
        try:
            # Try to ping Supabase
            DatabaseService.ensure_supabase()
            db_status = "connected"
        except Exception as e:
            db_status = f"error: {str(e)}"
            logger.warning(f"Database health check failed: {e}")

        # Check Docker connection
        docker_status = "unknown"
        try:
            import docker
            docker_client = docker.from_env()
            docker_client.ping()
            docker_status = "connected"
        except Exception as e:
            docker_status = f"error: {str(e)}"
            logger.warning(f"Docker health check failed: {e}")

        return {
            "status": "healthy",
            "service": "Claude Code FastAPI Backend",
            "version": "2.0.0",
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {
                "database": db_status,
                "docker": docker_status
            }
        }

    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "service": "Claude Code FastAPI Backend",
            "version": "2.0.0",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }