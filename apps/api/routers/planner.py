"""Planner endpoint for generating execution plans from natural language questions."""
import asyncio
import logging
import time
import uuid
from datetime import datetime
from typing import Dict
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from models import PlannerRequest, PlannerResponse, Plan, PlanStep, PlanStepTrace

router = APIRouter()
logger = logging.getLogger(__name__)

# In-memory plan store (in production, use Redis or database)
_plan_store: Dict[str, Plan] = {}


@router.get("/plan/status", response_model=PlannerResponse)
async def get_plan_status(traceId: str = Query(..., alias="traceId")) -> PlannerResponse:
    """
    Get the current status of a plan execution (polling fallback).
    
    This endpoint allows the frontend to poll for real-time updates
    on plan execution progress when SSE is not available.
    """
    logger.info(f"Plan status requested for traceId: {traceId}")
    
    if traceId not in _plan_store:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    plan = _plan_store[traceId]
    return PlannerResponse(plan=plan)


async def _event_generator(trace_id: str):
    """Generate SSE events for plan execution updates."""
    import json
    
    # Initial event
    yield f"event: started\ndata: {json.dumps({'traceId': trace_id})}\n\n"
    
    max_wait = 60  # Maximum wait time in seconds
    elapsed = 0
    poll_interval = 0.5
    
    while elapsed < max_wait:
        if trace_id in _plan_store:
            plan = _plan_store[trace_id]
            
            # Send step events
            for idx, step in enumerate(plan.steps):
                step_data = {
                    "traceId": trace_id,
                    "index": idx,
                    "name": step.name,
                    "status": step.status,
                    "started_at": step.trace.start_time if step.trace else None,
                    "ended_at": step.trace.end_time if step.trace else None,
                    "ms": step.trace.duration_ms if step.trace else None,
                    "args_summary": step.trace.args_summary if step.trace else None,
                    "output_summary": step.trace.output_summary if step.trace else None,
                }
                yield f"event: step\ndata: {json.dumps(step_data)}\n\n"
            
            # Check if all steps are completed or failed
            all_done = all(step.status in ["completed", "failed"] for step in plan.steps)
            if all_done:
                yield f"event: done\ndata: {json.dumps({'traceId': trace_id})}\n\n"
                break
        
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval
    
    # Timeout or completion
    yield f"event: close\ndata: {json.dumps({'traceId': trace_id})}\n\n"


@router.get("/plan/events")
async def get_plan_events(traceId: str = Query(..., alias="traceId")):
    """
    Get real-time plan execution events via Server-Sent Events (SSE).
    
    This endpoint streams step updates as they happen during plan execution.
    Falls back to polling if SSE is not supported by the client.
    """
    logger.info(f"SSE stream requested for traceId: {traceId}")
    
    if traceId not in _plan_store:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    return StreamingResponse(
        _event_generator(traceId),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.post("/plan/start", response_model=PlannerResponse, status_code=202)
async def start_plan(request: PlannerRequest) -> PlannerResponse:
    """
    Start an execution plan for a natural language question.
    
    Returns 202 Accepted with the plan structure and immediately starts
    background execution. Clients should poll /plan/status or subscribe
    to /plan/events (SSE) for real-time updates.
    
    Creates a step-by-step plan with instrumentation for:
    - query_sales: Fetch historical sales data
    - compare_periods: Compare current vs prior periods (analysis flow)
    - baseline_forecast: Generate baseline forecast (forecast flow)
    - summarize_insight: Generate final insights
    """
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    logger.info(f"[{trace_id}] Plan start request: question='{request.question}', item_id={request.item_id}")
    
    try:
        plan = _create_plan(request.question, request.item_id, trace_id)
        
        # Store plan for status polling/SSE
        _plan_store[trace_id] = plan
        
        duration_ms = int((time.time() - start_time) * 1000)
        logger.info(f"[{trace_id}] Plan created: {len(plan.steps)} steps, duration={duration_ms}ms")
        
        # Start background execution (fire-and-forget)
        asyncio.create_task(_execute_plan_background(trace_id, request.item_id))
        
        return PlannerResponse(plan=plan)
        
    except Exception as e:
        logger.error(f"[{trace_id}] Plan creation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Plan creation failed: {str(e)}")


async def _execute_plan_background(trace_id: str, item_id: str):
    """Execute plan steps in background (simplified stub for now)."""
    try:
        # This would normally execute the plan steps from insight.py
        # For now, just mark steps as completed to demonstrate the flow
        await asyncio.sleep(0.5)  # Simulate some work
        
        if trace_id in _plan_store:
            plan = _plan_store[trace_id]
            for step in plan.steps:
                step.status = "in_progress"
                step.trace.start_time = datetime.now().isoformat()
                await asyncio.sleep(0.3)  # Simulate step execution
                
                step.status = "completed"
                step.trace.end_time = datetime.now().isoformat()
                step.trace.duration_ms = 300
                
                if step.name == "query_sales":
                    step.trace.output_summary = "Fetched 730 daily sales records"
                elif step.name == "compare_periods":
                    step.trace.output_summary = "Current period: +15% vs prior"
                elif step.name == "baseline_forecast":
                    step.trace.output_summary = "7-day forecast: 150 units avg"
                elif step.name == "summarize_insight":
                    step.trace.output_summary = "Generated insight with 3 bullets"
            
            logger.info(f"[{trace_id}] Background execution completed")
    except Exception as e:
        logger.error(f"[{trace_id}] Background execution failed: {e}")


def _create_plan(question: str, item_id: str, trace_id: str) -> Plan:
    """Create an execution plan based on the question."""
    plan_id = f"plan_{int(time.time())}_{trace_id}"
    question_lower = question.lower()
    
    # Determine flow type based on keywords
    is_forecast_flow = any(keyword in question_lower for keyword in [
        'forecast', 'predict', 'next', 'future', 'will', 'expect', 'projection'
    ])
    
    flow_type = 'forecast' if is_forecast_flow else 'analysis'
    
    # Create steps based on flow type
    if flow_type == 'forecast':
        steps = [
            PlanStep(
                id=f"{plan_id}_step_1",
                name="query_sales",
                description="Fetch historical sales data for the product",
                status="pending",
                trace=PlanStepTrace(
                    args_summary=f"item_id={item_id}, window_days=730"
                )
            ),
            PlanStep(
                id=f"{plan_id}_step_2",
                name="baseline_forecast",
                description="Generate baseline forecast using historical patterns",
                status="pending",
                trace=PlanStepTrace(
                    args_summary="sales_data, forecast_horizon=7_days"
                )
            ),
            PlanStep(
                id=f"{plan_id}_step_3",
                name="summarize_insight",
                description="Summarize forecast insights and recommendations",
                status="pending",
                trace=PlanStepTrace(
                    args_summary="forecast_data, question_context"
                )
            )
        ]
    else:
        steps = [
            PlanStep(
                id=f"{plan_id}_step_1",
                name="query_sales",
                description="Fetch historical sales data for the product",
                status="pending",
                trace=PlanStepTrace(
                    args_summary=f"item_id={item_id}, window_days=730"
                )
            ),
            PlanStep(
                id=f"{plan_id}_step_2",
                name="compare_periods",
                description="Compare current vs prior periods to identify trends",
                status="pending",
                trace=PlanStepTrace(
                    args_summary="sales_data, period_comparison=current_vs_prior"
                )
            ),
            PlanStep(
                id=f"{plan_id}_step_3",
                name="summarize_insight",
                description="Summarize analysis insights and findings",
                status="pending",
                trace=PlanStepTrace(
                    args_summary="comparison_data, question_context"
                )
            )
        ]
    
    return Plan(
        id=plan_id,
        question=question,
        flow_type=flow_type,
        steps=steps,
        created_at=datetime.now().isoformat(),
        trace_id=trace_id
    )
