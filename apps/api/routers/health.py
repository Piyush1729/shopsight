"""Health check endpoint."""
from fastapi import APIRouter
from models import HealthResponse
from config import settings
from db.database import get_connection

router = APIRouter()


@router.get("/healthz", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check API health and database connectivity."""
    db_status = "disconnected"
    try:
        conn = get_connection()
        conn.execute("SELECT 1").fetchone()
        db_status = "connected"
    except Exception:
        pass

    return HealthResponse(
        status="ok",
        database=db_status,
        llm_provider=settings.llm_provider,
    )
