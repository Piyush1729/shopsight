"""Tests for sales data densification."""
import pytest
from datetime import date, timedelta
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_sales_densifies_missing_dates():
    """Test that /sales endpoint fills missing dates with zeros."""
    # This test assumes an item exists in the test database
    # Adjust item_id if needed based on your test data
    
    response = client.get("/api/sales?item_id=item_001&window_days=30")
    
    assert response.status_code == 200
    data = response.json()
    
    # Should have exactly 30 data points (one per day)
    assert len(data["data"]) == 30
    
    # Dates should be ascending
    dates = [point["date"] for point in data["data"]]
    assert dates == sorted(dates)
    
    # Should start window_days ago and end yesterday
    today = date.today()
    expected_start = today - timedelta(days=30)
    expected_end = today - timedelta(days=1)
    
    first_date = date.fromisoformat(data["data"][0]["date"])
    last_date = date.fromisoformat(data["data"][-1]["date"])
    
    assert first_date == expected_start
    assert last_date == expected_end


def test_sales_excludes_today():
    """Test that /sales excludes partial today data."""
    response = client.get("/api/sales?item_id=item_001&window_days=7")
    
    assert response.status_code == 200
    data = response.json()
    
    # Last date should be yesterday, not today
    last_date = date.fromisoformat(data["data"][-1]["date"])
    today = date.today()
    yesterday = today - timedelta(days=1)
    
    assert last_date == yesterday
    assert last_date < today


def test_sales_returns_trace_id_header():
    """Test that /sales returns X-Trace-Id header."""
    response = client.get("/api/sales?item_id=item_001&window_days=7")
    
    assert response.status_code == 200
    assert "x-trace-id" in response.headers or "X-Trace-Id" in response.headers


def test_sales_computes_totals():
    """Test that /sales computes total units and revenue correctly."""
    response = client.get("/api/sales?item_id=item_001&window_days=30")
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify totals match sum of data points
    expected_units = sum(point["units"] for point in data["data"])
    expected_revenue = sum(point["revenue"] for point in data["data"])
    
    assert data["total_units"] == expected_units
    assert abs(data["total_revenue"] - expected_revenue) < 0.01  # Float comparison
