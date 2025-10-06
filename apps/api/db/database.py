"""DuckDB database connection and schema management."""
import duckdb
from pathlib import Path
from config import settings

_connection = None


def get_connection() -> duckdb.DuckDBPyConnection:
    """Get or create the database connection."""
    global _connection
    if _connection is None:
        db_path = Path(settings.database_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        _connection = duckdb.connect(str(db_path))
    return _connection


def init_db() -> None:
    """Initialize database schema if not exists."""
    conn = get_connection()

    # Create items table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS items (
            item_id VARCHAR PRIMARY KEY,
            sku VARCHAR NOT NULL,
            title VARCHAR NOT NULL,
            category VARCHAR NOT NULL,
            price DECIMAL(10, 2) NOT NULL
        )
    """)

    # Create transactions table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            tx_id INTEGER PRIMARY KEY,
            tx_date DATE NOT NULL,
            item_id VARCHAR NOT NULL,
            qty INTEGER NOT NULL,
            revenue DECIMAL(10, 2) NOT NULL,
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        )
    """)

    # Create daily_sales view
    conn.execute("""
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

    conn.commit()


def close_connection() -> None:
    """Close the database connection."""
    global _connection
    if _connection is not None:
        _connection.close()
        _connection = None
