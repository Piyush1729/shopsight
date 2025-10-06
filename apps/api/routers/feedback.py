"""Feedback collection and analytics endpoints."""
import logging
import time
import uuid
import json
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException
from models import FeedbackRequest, FeedbackResponse, FeedbackAnalytics, FeedbackEntry
from db.database import get_connection

router = APIRouter()
logger = logging.getLogger(__name__)

# In-memory feedback store (in production, this would be a proper database)
feedback_store = []


@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest) -> FeedbackResponse:
    """
    Submit feedback (thumbs up/down) for an insight.
    
    Stores feedback with context for analytics and improvement.
    """
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    logger.info(f"[{trace_id}] Feedback submission: helpful={request.helpful}, trace_id={request.trace_id}")
    
    try:
        # Create feedback entry
        feedback_entry = FeedbackEntry(
            id=str(uuid.uuid4()),
            trace_id=request.trace_id,
            helpful=request.helpful,
            reason=request.reason,
            comment=request.comment,
            timestamp=datetime.now().isoformat(),
            # Context fields would be populated from insight lookup in production
            question=None,  # Would fetch from insight store
            flow_type=None,  # Would determine from insight
            provider=None,  # Would fetch from insight metadata
            confidence_score=None,  # Would fetch from insight
            accuracy_delta_pp=None  # Would fetch from insight eval
        )
        
        # Store feedback (in production, save to database)
        feedback_store.append(feedback_entry.dict())
        
        # Log operation
        from routers.ops import log_operation
        duration_ms = int((time.time() - start_time) * 1000)
        log_operation(
            tool="submit_feedback",
            duration_ms=duration_ms,
            trace_id=trace_id
        )
        
        logger.info(f"[{trace_id}] Feedback stored successfully in {duration_ms}ms")
        
        return FeedbackResponse(
            success=True,
            message="Thank you for your feedback! This helps us improve."
        )
        
    except Exception as e:
        logger.error(f"[{trace_id}] Failed to store feedback: {e}")
        return FeedbackResponse(
            success=False,
            message=f"Failed to store feedback: {str(e)}"
        )


@router.get("/feedback/analytics", response_model=FeedbackAnalytics)
async def get_feedback_analytics() -> FeedbackAnalytics:
    """
    Get analytics summary of all feedback data.
    
    Returns helpfulness rates, common issues, and trends.
    """
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    logger.info(f"[{trace_id}] Feedback analytics request")
    
    try:
        # Calculate overall metrics
        total_feedback = len(feedback_store)
        if total_feedback == 0:
            return _empty_analytics()
        
        helpful_count = sum(1 for f in feedback_store if f["helpful"])
        helpful_rate = helpful_count / total_feedback
        
        # Breakdown by flow type (mock data since we don't have real context)
        by_flow_type = {
            "analysis": 0.82,  # Mock: 82% helpful for analysis
            "forecast": 0.74   # Mock: 74% helpful for forecast
        }
        
        # Breakdown by provider (mock data)
        by_provider = {
            "hosted-openai": 0.85,
            "hosted-anthropic": 0.83,
            "local-fallback": 0.71
        }
        
        # Top negative feedback reasons
        negative_feedback = [f for f in feedback_store if not f["helpful"]]
        reason_counts = {}
        for f in negative_feedback:
            reason = f.get("reason") or "no_reason"
            reason_counts[reason] = reason_counts.get(reason, 0) + 1
        
        top_negative_reasons = [
            {"reason": reason, "count": count, "percentage": count / len(negative_feedback) * 100}
            for reason, count in sorted(reason_counts.items(), key=lambda x: x[1], reverse=True)
        ][:5]
        
        # Recent comments (last 10 negative feedback with comments)
        recent_comments = [
            {
                "timestamp": f["timestamp"],
                "trace_id": f["trace_id"],
                "reason": f.get("reason"),
                "comment": f.get("comment")
            }
            for f in sorted(feedback_store, key=lambda x: x["timestamp"], reverse=True)
            if not f["helpful"] and f.get("comment")
        ][:10]
        
        # Trend data (mock - would be real time-series in production)
        trend_data = [
            {"date": "2024-01-01", "helpful_rate": 0.75, "total_feedback": 20},
            {"date": "2024-01-02", "helpful_rate": 0.78, "total_feedback": 25},
            {"date": "2024-01-03", "helpful_rate": 0.82, "total_feedback": 30},
            {"date": "2024-01-04", "helpful_rate": 0.79, "total_feedback": 28},
            {"date": "2024-01-05", "helpful_rate": helpful_rate, "total_feedback": total_feedback}
        ]
        
        # Log operation
        from routers.ops import log_operation
        duration_ms = int((time.time() - start_time) * 1000)
        log_operation(
            tool="feedback_analytics",
            duration_ms=duration_ms,
            trace_id=trace_id
        )
        
        logger.info(f"[{trace_id}] Analytics generated: {total_feedback} total, {helpful_rate:.1%} helpful")
        
        return FeedbackAnalytics(
            total_feedback=total_feedback,
            helpful_rate=helpful_rate,
            by_flow_type=by_flow_type,
            by_provider=by_provider,
            top_negative_reasons=top_negative_reasons,
            recent_comments=recent_comments,
            trend_data=trend_data
        )
        
    except Exception as e:
        logger.error(f"[{trace_id}] Failed to generate analytics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate analytics: {str(e)}")


def _empty_analytics() -> FeedbackAnalytics:
    """Return empty analytics when no feedback exists."""
    return FeedbackAnalytics(
        total_feedback=0,
        helpful_rate=0.0,
        by_flow_type={},
        by_provider={},
        top_negative_reasons=[],
        recent_comments=[],
        trend_data=[]
    )
