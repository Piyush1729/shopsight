"""Pytest configuration and fixtures."""
import pytest
import duckdb
from db import database


@pytest.fixture(autouse=True)
def test_db():
    """Setup test database connection for each test."""
    # Reset the global connection to use in-memory database for tests
    database._connection = None
    
    # Use in-memory database for tests
    test_conn = duckdb.connect(":memory:")
    database._connection = test_conn
    
    # Initialize schema
    test_conn.execute("""
        CREATE TABLE IF NOT EXISTS items (
            item_id VARCHAR PRIMARY KEY,
            sku VARCHAR NOT NULL,
            title VARCHAR NOT NULL,
            category VARCHAR NOT NULL,
            price DECIMAL(10, 2) NOT NULL
        )
    """)
    
    test_conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            tx_id INTEGER PRIMARY KEY,
            tx_date DATE NOT NULL,
            item_id VARCHAR NOT NULL,
            qty INTEGER NOT NULL,
            revenue DECIMAL(10, 2) NOT NULL,
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        )
    """)
    
    test_conn.execute("""
        CREATE OR REPLACE VIEW daily_sales AS
        SELECT
            tx_date AS date,
            item_id,
            SUM(qty) AS units,
            SUM(revenue) AS revenue
        FROM transactions
        GROUP BY tx_date, item_id
        ORDER BY tx_date, item_id
    """)
    
    test_conn.commit()
    
    yield test_conn
    
    # Cleanup after test
    test_conn.close()
    database._connection = None
