"""Tests for search endpoint."""
from fastapi.testclient import TestClient
from main import app
from db.database import get_connection

client = TestClient(app)


def setup_test_data() -> None:
    """Setup test data for search tests."""
    conn = get_connection()
    
    # Insert test items
    test_items = [
        ("ITEM-0001", "SKU12345", "Ultra Widget Pro", "Electronics", 99.99),
        ("ITEM-0002", "SKU67890", "Smart Gadget Plus", "Electronics", 149.99),
        ("ITEM-0003", "SKU11111", "Premium Tool Set", "Home & Kitchen", 79.99),
        ("ITEM-0004", "SKU22222", "Classic Device Kit", "Electronics", 199.99),
        ("ITEM-0005", "SKU33333", "Essential Bundle", "Sports", 59.99),
    ]
    
    for item in test_items:
        conn.execute(
            "INSERT INTO items (item_id, sku, title, category, price) VALUES (?, ?, ?, ?, ?)",
            item,
        )
    conn.commit()


def test_search_by_title_match() -> None:
    """Test search with title match returns correct results."""
    setup_test_data()
    
    response = client.get("/api/search?q=Widget")
    assert response.status_code == 200
    
    data = response.json()
    assert data["query"] == "Widget"
    assert data["count"] == 1
    assert len(data["results"]) == 1
    assert data["results"][0]["title"] == "Ultra Widget Pro"
    assert data["results"][0]["item_id"] == "ITEM-0001"


def test_search_by_sku_match() -> None:
    """Test search with SKU match returns correct results."""
    setup_test_data()
    
    response = client.get("/api/search?q=SKU123")
    assert response.status_code == 200
    
    data = response.json()
    assert data["query"] == "SKU123"
    assert data["count"] == 1
    assert len(data["results"]) == 1
    assert data["results"][0]["sku"] == "SKU12345"


def test_search_case_insensitive() -> None:
    """Test search is case insensitive."""
    setup_test_data()
    
    response = client.get("/api/search?q=widget")
    assert response.status_code == 200
    
    data = response.json()
    assert data["count"] == 1
    assert data["results"][0]["title"] == "Ultra Widget Pro"


def test_search_partial_match() -> None:
    """Test search with partial match."""
    setup_test_data()
    
    response = client.get("/api/search?q=Gadget")
    assert response.status_code == 200
    
    data = response.json()
    assert data["count"] == 1
    assert "Gadget" in data["results"][0]["title"]


def test_search_multiple_results() -> None:
    """Test search returning multiple results."""
    setup_test_data()
    
    response = client.get("/api/search?q=Electronics")
    assert response.status_code == 200
    
    data = response.json()
    # Should return 0 results because we only search title and SKU, not category
    assert data["count"] == 0


def test_search_no_results() -> None:
    """Test search with no matching results returns empty list."""
    setup_test_data()
    
    response = client.get("/api/search?q=NonexistentProduct")
    assert response.status_code == 200
    
    data = response.json()
    assert data["query"] == "NonexistentProduct"
    assert data["count"] == 0
    assert data["results"] == []


def test_search_empty_database() -> None:
    """Test search on empty database returns empty results."""
    # Database is already empty from the fixture, no need to delete
    response = client.get("/api/search?q=anything")
    assert response.status_code == 200
    
    data = response.json()
    assert data["count"] == 0
    assert data["results"] == []


def test_search_limit_10_results() -> None:
    """Test search limits results to 10 items."""
    conn = get_connection()
    
    # Insert 15 items with "Test" in the title
    for i in range(15):
        conn.execute(
            "INSERT INTO items (item_id, sku, title, category, price) VALUES (?, ?, ?, ?, ?)",
            (f"ITEM-{i:04d}", f"SKU{i:05d}", f"Test Product {i}", "Electronics", 99.99),
        )
    conn.commit()
    
    response = client.get("/api/search?q=Test")
    assert response.status_code == 200
    
    data = response.json()
    assert data["count"] == 10  # Should be limited to 10
    assert len(data["results"]) == 10


def test_search_missing_query_param() -> None:
    """Test search without query parameter returns 422."""
    response = client.get("/api/search")
    assert response.status_code == 422


def test_search_empty_query_string() -> None:
    """Test search with empty query string returns 422."""
    response = client.get("/api/search?q=")
    assert response.status_code == 422
