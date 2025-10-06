"""Tests for insight fallback consistency and metrics."""
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_insight_fallback_pct_match():
    """Test that local fallback provider has pct_match = true (consistent)."""
    # This test assumes local fallback is being used
    # If you have a hosted LLM configured, this may fail
    
    response = client.post(
        "/api/insight",
        json={"item_id": "item_001", "window_days": 730}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Check that eval exists
    assert "eval" in data
    eval_data = data["eval"]
    
    # Check all eval fields are present
    assert "pct_match" in eval_data
    assert "delta_pp" in eval_data
    assert "computed_pct" in eval_data
    assert "claimed_pct" in eval_data
    
    # For local fallback, claimed should match computed exactly
    if data["meta"]["provider"] == "local-fallback":
        assert eval_data["pct_match"] is True
        assert eval_data["delta_pp"] <= 2.0  # Within tolerance


def test_insight_returns_bullets_and_action():
    """Test that insight endpoint returns bullets and action."""
    response = client.post(
        "/api/insight",
        json={"item_id": "item_001", "window_days": 730}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should have bullets (2-4)
    assert "bullets" in data
    assert isinstance(data["bullets"], list)
    assert 2 <= len(data["bullets"]) <= 4
    
    # Should have action
    assert "action" in data
    assert isinstance(data["action"], str)
    assert len(data["action"]) > 0


def test_insight_returns_metadata():
    """Test that insight includes provider metadata."""
    response = client.post(
        "/api/insight",
        json={"item_id": "item_001", "window_days": 730}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Check meta fields
    assert "meta" in data
    meta = data["meta"]
    
    assert "provider" in meta
    assert "model" in meta
    assert "duration_ms" in meta
    assert "trace_id" in meta
    
    # Provider should be one of known types
    assert meta["provider"] in ["local-fallback", "ollama", "openai", "anthropic"]
    
    # Duration should be positive
    assert meta["duration_ms"] > 0


def test_insight_with_question_context():
    """Test that insight endpoint accepts question parameter."""
    response = client.post(
        "/api/insight",
        json={
            "item_id": "item_001",
            "window_days": 730,
            "question": "Why did sales increase last month?"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should still return valid structure
    assert "bullets" in data
    assert "action" in data
    assert "meta" in data


def test_insight_handles_no_data():
    """Test that insight handles items with no sales data gracefully."""
    # Use a non-existent item ID
    response = client.post(
        "/api/insight",
        json={"item_id": "nonexistent_item", "window_days": 730}
    )
    
    # Should return 404 for non-existent item
    assert response.status_code == 404


def test_insight_accuracy_check_tolerance():
    """Test that accuracy check uses ±2pp tolerance."""
    response = client.post(
        "/api/insight",
        json={"item_id": "item_001", "window_days": 730}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    eval_data = data["eval"]
    delta_pp = eval_data["delta_pp"]
    pct_match = eval_data["pct_match"]
    
    # If delta is <= 2.0, should match; otherwise should not match
    if delta_pp <= 2.0:
        assert pct_match is True
    else:
        assert pct_match is False
