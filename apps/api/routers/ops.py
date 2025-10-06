"""Operations tracking endpoint for recent API calls."""
import logging
import time
from datetime import datetime
from typing import List, Dict, Any
from fastapi import APIRouter, Query
from models import OpEntry, OpsResponse

router = APIRouter()
logger = logging.getLogger(__name__)

# In-memory operations store (in production, use Redis or database)
_operations_store: List[OpEntry] = []


@router.get("/ops", response_model=OpsResponse)
async def get_recent_operations(limit: int = Query(10, ge=1, le=100)) -> OpsResponse:
    """
    Get recent operations for debugging and monitoring.
    
    Returns the last N operations with timing and provider information.
    """
    logger.info(f"Operations requested: limit={limit}")
    
    # Return last N operations, sorted by timestamp desc
    recent_ops = sorted(_operations_store, key=lambda x: x.ts, reverse=True)[:limit]
    
    return OpsResponse(operations=recent_ops, count=len(recent_ops))


def log_operation(
    tool: str,
    duration_ms: int,
    trace_id: str,
    provider: str = None,
    model: str = None
) -> None:
    """
    Log an operation to the operations store.
    
    Args:
        tool: Operation name (e.g., 'summarize_insight', 'query_sales')
        duration_ms: Operation duration in milliseconds
        trace_id: Request trace ID
        provider: LLM provider used (optional)
        model: Model name used (optional)
    """
    operation = OpEntry(
        id=trace_id,
        tool=tool,
        provider=provider,
        model=model,
        duration_ms=duration_ms,
        ts=datetime.now().isoformat()
    )
    
    _operations_store.append(operation)
    
    # Keep only last 100 operations to prevent memory growth
    if len(_operations_store) > 100:
        _operations_store.pop(0)
    
    logger.info(f"Logged operation: {tool} ({duration_ms}ms) - {trace_id}")
