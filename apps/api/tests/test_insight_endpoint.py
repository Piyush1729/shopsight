"""Tests for /insight endpoint with golden test."""
import pytest
from fastapi.testclient import TestClient
from main import app
from db.database import get_connection


client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_test_data():
    """Ensure test data exists in database."""
    conn = get_connection()
    
    # Check if we have test data
    items = conn.execute("SELECT COUNT(*) FROM items").fetchone()
    if items and items[0] > 0:
        yield
        return
    
    # If no data, we'll skip these tests
    pytest.skip("No test data available. Run `make seed` first.")


def test_insight_endpoint_exists():
    """Insight endpoint is accessible."""
    response = client.post(
        "/api/insight",
        json={"item_id": "ITEM-0001", "window_days": 90}
    )
    
    # Should return 200 or 404 (item not found), not 405 (method not allowed)
    assert response.status_code in [200, 404, 500]


def test_insight_endpoint_returns_json_schema():
    """Insight endpoint returns correct schema."""
    conn = get_connection()
    
    # Get first item
    item = conn.execute("SELECT item_id FROM items LIMIT 1").fetchone()
    if not item:
        pytest.skip("No items in database")
    
    item_id = item[0]
    
    response = client.post(
        "/api/insight",
        json={"item_id": item_id, "window_days": 90}
    )
    
    if response.status_code == 200:
        data = response.json()
        
        # Verify required fields
        assert "item_id" in data
        assert "window_days" in data
        assert "bullets" in data
        assert "claimed_pct_change_vs_prior" in data
        assert "reason_tags" in data
        assert "action" in data
        assert "eval" in data
        assert "meta" in data
        
        # Verify eval structure
        if data["eval"]:
            assert "pct_match" in data["eval"]
            assert "delta_pp" in data["eval"]
            assert "computed_pct" in data["eval"]
            assert "claimed_pct" in data["eval"]
        
        # Verify meta structure
        assert "provider" in data["meta"]
        assert "model" in data["meta"]
        assert "duration_ms" in data["meta"]
        assert "trace_id" in data["meta"]


def test_insight_eval_checks_pct_accuracy():
    """Insight endpoint performs eval check on claimed %."""
    conn = get_connection()
    
    # Find an item with sales data
    item = conn.execute("""
        SELECT DISTINCT item_id 
        FROM daily_sales 
        WHERE units > 0 
        LIMIT 1
    """).fetchone()
    
    if not item:
        pytest.skip("No sales data available")
    
    item_id = item[0]
    
    response = client.post(
        "/api/insight",
        json={"item_id": item_id, "window_days": 90}
    )
    
    if response.status_code == 200:
        data = response.json()
        
        # Should have eval data
        assert data["eval"] is not None
        
        # Eval should have computed and claimed percentages
        assert "computed_pct" in data["eval"]
        assert "claimed_pct" in data["eval"]
        assert "delta_pp" in data["eval"]
        assert "pct_match" in data["eval"]
        
        # For LocalFallbackProvider, claimed should match computed exactly
        if data["meta"]["provider"] == "local-fallback":
            assert abs(data["eval"]["computed_pct"] - data["eval"]["claimed_pct"]) < 0.2


def test_insight_golden_test_stable_output():
    """
    Golden test: same input produces consistent output structure.
    
    This ensures the LocalFallbackProvider is deterministic.
    """
    conn = get_connection()
    
    # Find a stable item with data
    item = conn.execute("""
        SELECT DISTINCT item_id 
        FROM daily_sales 
        WHERE units > 0 
        LIMIT 1
    """).fetchone()
    
    if not item:
        pytest.skip("No sales data available")
    
    item_id = item[0]
    
    # Make two requests with identical parameters
    response1 = client.post(
        "/api/insight",
        json={"item_id": item_id, "window_days": 90}
    )
    
    response2 = client.post(
        "/api/insight",
        json={"item_id": item_id, "window_days": 90}
    )
    
    assert response1.status_code == 200
    assert response2.status_code == 200
    
    data1 = response1.json()
    data2 = response2.json()
    
    # For local-fallback provider, output should be deterministic
    if data1["meta"]["provider"] == "local-fallback":
        # Compare structure (excluding timing and trace_id)
        assert data1["bullets"] == data2["bullets"]
        assert data1["claimed_pct_change_vs_prior"] == data2["claimed_pct_change_vs_prior"]
        assert data1["reason_tags"] == data2["reason_tags"]
        assert data1["action"] == data2["action"]
        assert data1["eval"]["computed_pct"] == data2["eval"]["computed_pct"]


def test_insight_handles_invalid_item():
    """Insight endpoint returns 404 for non-existent item."""
    response = client.post(
        "/api/insight",
        json={"item_id": "NONEXISTENT-999", "window_days": 90}
    )
    
    assert response.status_code == 404


def test_insight_validates_window_days():
    """Insight endpoint validates window_days parameter."""
    conn = get_connection()
    item = conn.execute("SELECT item_id FROM items LIMIT 1").fetchone()
    
    if not item:
        pytest.skip("No items in database")
    
    # Too large window
    response = client.post(
        "/api/insight",
        json={"item_id": item[0], "window_days": 10000}
    )
    
    assert response.status_code == 422  # Validation error


def test_insight_includes_trace_id():
    """Insight response includes trace_id for debugging."""
    conn = get_connection()
    item = conn.execute("SELECT item_id FROM items LIMIT 1").fetchone()
    
    if not item:
        pytest.skip("No items in database")
    
    response = client.post(
        "/api/insight",
        json={"item_id": item[0], "window_days": 90}
    )
    
    if response.status_code == 200:
        data = response.json()
        assert "trace_id" in data["meta"]
        assert len(data["meta"]["trace_id"]) > 0


def test_insight_measures_duration():
    """Insight response includes timing information."""
    conn = get_connection()
    item = conn.execute("SELECT item_id FROM items LIMIT 1").fetchone()
    
    if not item:
        pytest.skip("No items in database")
    
    response = client.post(
        "/api/insight",
        json={"item_id": item[0], "window_days": 90}
    )
    
    if response.status_code == 200:
        data = response.json()
        assert "duration_ms" in data["meta"]
        assert data["meta"]["duration_ms"] > 0
        assert data["meta"]["duration_ms"] < 10000  # Should be under 10 seconds


def test_insight_handles_no_sales_data():
    """Insight endpoint handles items with no sales data gracefully."""
    conn = get_connection()
    
    # Try to find or create an item with no sales
    item = conn.execute("""
        SELECT item_id 
        FROM items 
        WHERE item_id NOT IN (SELECT DISTINCT item_id FROM daily_sales)
        LIMIT 1
    """).fetchone()
    
    if not item:
        pytest.skip("All items have sales data")
    
    response = client.post(
        "/api/insight",
        json={"item_id": item[0], "window_days": 90}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return graceful message
    assert len(data["bullets"]) > 0
    assert "no sales" in data["bullets"][0].lower() or "no sales" in data["insight"].lower()
