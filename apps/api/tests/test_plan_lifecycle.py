"""Tests for plan lifecycle (start, status, events)."""
import pytest
import asyncio
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_plan_start_returns_202():
    """Test that POST /plan/start returns 202 Accepted."""
    response = client.post(
        "/api/plan/start",
        json={"question": "Why did sales dip?", "item_id": "item_001"}
    )
    
    assert response.status_code == 202
    data = response.json()
    
    assert "plan" in data
    plan = data["plan"]
    assert "trace_id" in plan
    assert "flow_type" in plan
    assert "steps" in plan
    assert len(plan["steps"]) > 0


def test_plan_creates_analysis_flow():
    """Test that analysis keywords create analysis flow."""
    response = client.post(
        "/api/plan/start",
        json={"question": "Why did sales dip last quarter?", "item_id": "item_001"}
    )
    
    assert response.status_code == 202
    plan = response.json()["plan"]
    
    assert plan["flow_type"] == "analysis"
    step_names = [step["name"] for step in plan["steps"]]
    assert "query_sales" in step_names
    assert "compare_periods" in step_names
    assert "summarize_insight" in step_names


def test_plan_creates_forecast_flow():
    """Test that forecast keywords create forecast flow."""
    response = client.post(
        "/api/plan/start",
        json={"question": "Forecast next week sales", "item_id": "item_001"}
    )
    
    assert response.status_code == 202
    plan = response.json()["plan"]
    
    assert plan["flow_type"] == "forecast"
    step_names = [step["name"] for step in plan["steps"]]
    assert "query_sales" in step_names
    assert "baseline_forecast" in step_names
    assert "summarize_insight" in step_names


def test_plan_status_returns_plan():
    """Test that GET /plan/status returns plan state."""
    # First create a plan
    create_response = client.post(
        "/api/plan/start",
        json={"question": "Analyze sales", "item_id": "item_001"}
    )
    trace_id = create_response.json()["plan"]["trace_id"]
    
    # Then check status
    status_response = client.get(f"/api/plan/status?traceId={trace_id}")
    
    assert status_response.status_code == 200
    data = status_response.json()
    assert "plan" in data
    assert data["plan"]["trace_id"] == trace_id


def test_plan_status_404_for_unknown_trace():
    """Test that /plan/status returns 404 for unknown traceId."""
    response = client.get("/api/plan/status?traceId=unknown_trace_id")
    
    assert response.status_code == 404


def test_plan_steps_have_trace_info():
    """Test that plan steps include trace information."""
    response = client.post(
        "/api/plan/start",
        json={"question": "Why did sales change?", "item_id": "item_001"}
    )
    
    assert response.status_code == 202
    plan = response.json()["plan"]
    
    for step in plan["steps"]:
        assert "name" in step
        assert "description" in step
        assert "status" in step
        assert "trace" in step
        
        # Initial trace should have args_summary
        if step["trace"]:
            assert "args_summary" in step["trace"]


def test_plan_events_endpoint_exists():
    """Test that /plan/events endpoint is available (SSE)."""
    # Create a plan first
    create_response = client.post(
        "/api/plan/start",
        json={"question": "Test", "item_id": "item_001"}
    )
    trace_id = create_response.json()["plan"]["trace_id"]
    
    # Try to connect to events endpoint
    # Note: TestClient doesn't fully support SSE streaming, so we just check it returns
    response = client.get(f"/api/plan/events?traceId={trace_id}", stream=True)
    
    # Should not be 404 or 500
    assert response.status_code in [200, 202]
