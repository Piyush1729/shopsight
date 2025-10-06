"""Tests for sales endpoint."""
from fastapi.testclient import TestClient
from datetime import date, timedelta
from main import app
from db.database import get_connection

client = TestClient(app)


def setup_test_data() -> None:
    """Setup test data for sales tests."""
    conn = get_connection()
    
    # Insert test items
    conn.execute(
        "INSERT INTO items (item_id, sku, title, category, price) VALUES (?, ?, ?, ?, ?)",
        ("ITEM-0001", "SKU12345", "Test Product", "Electronics", 99.99),
    )
    conn.execute(
        "INSERT INTO items (item_id, sku, title, category, price) VALUES (?, ?, ?, ?, ?)",
        ("ITEM-0002", "SKU67890", "Another Product", "Electronics", 149.99),
    )
    
    # Insert test transactions for ITEM-0001
    today = date.today()
    for i in range(30):
        tx_date = today - timedelta(days=i)
        conn.execute(
            "INSERT INTO transactions (tx_id, tx_date, item_id, qty, revenue) VALUES (?, ?, ?, ?, ?)",
            (i + 1, tx_date, "ITEM-0001", 5, 499.95),
        )
    
    # Insert older transactions (beyond 30 days)
    for i in range(10):
        tx_date = today - timedelta(days=100 + i)
        conn.execute(
            "INSERT INTO transactions (tx_id, tx_date, item_id, qty, revenue) VALUES (?, ?, ?, ?, ?)",
            (100 + i, tx_date, "ITEM-0001", 3, 299.97),
        )
    
    conn.commit()


def test_sales_happy_path() -> None:
    """Test sales endpoint returns correct aggregated data."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=ITEM-0001&window_days=30")
    assert response.status_code == 200
    
    data = response.json()
    assert data["item_id"] == "ITEM-0001"
    assert data["title"] == "Test Product"
    assert data["category"] == "Electronics"
    assert data["sku"] == "SKU12345"
    assert data["price"] == 99.99
    assert data["window_days"] == 30
    assert len(data["data"]) == 30  # 30 days of sales
    assert data["total_units"] == 150  # 5 units * 30 days
    assert abs(data["total_revenue"] - 14998.50) < 0.01  # 499.95 * 30


def test_sales_default_window() -> None:
    """Test sales endpoint uses default 730 day window."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=ITEM-0001")
    assert response.status_code == 200
    
    data = response.json()
    assert data["window_days"] == 730  # Default value
    assert data["total_units"] > 0


def test_sales_custom_window() -> None:
    """Test sales endpoint with custom window_days."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=ITEM-0001&window_days=10")
    assert response.status_code == 200
    
    data = response.json()
    assert data["window_days"] == 10
    # Should return days within the window (inclusive)
    assert len(data["data"]) >= 10
    assert data["total_units"] >= 50  # At least 5 units * 10 days


def test_sales_larger_window() -> None:
    """Test sales endpoint with larger window captures older data."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=ITEM-0001&window_days=120")
    assert response.status_code == 200
    
    data = response.json()
    assert data["window_days"] == 120
    # Should include the 30 recent days + 10 days from 100+ days ago
    assert len(data["data"]) == 40
    assert data["total_units"] == 180  # (5*30) + (3*10)


def test_sales_no_sales_data() -> None:
    """Test sales endpoint for item with no sales returns empty data."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=ITEM-0002&window_days=30")
    assert response.status_code == 200
    
    data = response.json()
    assert data["item_id"] == "ITEM-0002"
    assert data["data"] == []
    assert data["total_units"] == 0
    assert data["total_revenue"] == 0.0


def test_sales_item_not_found() -> None:
    """Test sales endpoint returns 404 for non-existent item."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=NONEXISTENT&window_days=30")
    assert response.status_code == 404
    
    data = response.json()
    assert data["detail"] == "Item not found"


def test_sales_empty_database() -> None:
    """Test sales endpoint on empty database returns 404."""
    # Database is already empty from the fixture
    response = client.get("/api/sales?item_id=ITEM-0001")
    assert response.status_code == 404


def test_sales_missing_item_id() -> None:
    """Test sales endpoint without item_id returns 422."""
    response = client.get("/api/sales?window_days=30")
    assert response.status_code == 422


def test_sales_data_ordered_by_date() -> None:
    """Test sales data is ordered by date ascending."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=ITEM-0001&window_days=30")
    assert response.status_code == 200
    
    data = response.json()
    dates = [point["date"] for point in data["data"]]
    assert dates == sorted(dates)  # Verify ascending order


def test_sales_window_days_validation_min() -> None:
    """Test sales endpoint validates minimum window_days."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=ITEM-0001&window_days=0")
    assert response.status_code == 422


def test_sales_window_days_validation_max() -> None:
    """Test sales endpoint validates maximum window_days."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=ITEM-0001&window_days=2000")
    assert response.status_code == 422


def test_sales_aggregation_accuracy() -> None:
    """Test sales aggregation totals are accurate."""
    setup_test_data()
    
    response = client.get("/api/sales?item_id=ITEM-0001&window_days=30")
    assert response.status_code == 200
    
    data = response.json()
    
    # Manually calculate totals from data points
    calculated_units = sum(point["units"] for point in data["data"])
    calculated_revenue = sum(point["revenue"] for point in data["data"])
    
    assert data["total_units"] == calculated_units
    assert abs(data["total_revenue"] - calculated_revenue) < 0.01
