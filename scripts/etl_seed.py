"""
ETL seed script for ShopSight database.

Generates deterministic sample data for development and testing.
"""
import duckdb
import random
from datetime import date, timedelta
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "apps" / "api"))

from config import settings


def seed() -> None:
    """Generate and load sample data into DuckDB."""
    db_path = Path(settings.database_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = duckdb.connect(str(db_path))
    print(f"Connected to database: {db_path}")

    # Initialize schema
    print("Initializing schema...")
    init_schema(conn)

    # Generate sample data
    print("Generating sample items...")
    items = generate_sample_items()
    load_items(conn, items)

    print("Generating sample transactions...")
    transactions = generate_sample_transactions(items)
    load_transactions(conn, transactions)

    # Verify
    item_count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    tx_count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    sales_count = conn.execute("SELECT COUNT(*) FROM daily_sales").fetchone()[0]

    print(f"\n[SUCCESS] Seeding complete!")
    print(f"  Items: {item_count}")
    print(f"  Transactions: {tx_count}")
    print(f"  Daily sales records: {sales_count}")

    conn.close()


def init_schema(conn: duckdb.DuckDBPyConnection) -> None:
    """Initialize database schema."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS items (
            item_id VARCHAR PRIMARY KEY,
            sku VARCHAR NOT NULL,
            title VARCHAR NOT NULL,
            category VARCHAR NOT NULL,
            price DECIMAL(10, 2) NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            tx_id INTEGER PRIMARY KEY,
            tx_date DATE NOT NULL,
            item_id VARCHAR NOT NULL,
            qty INTEGER NOT NULL,
            revenue DECIMAL(10, 2) NOT NULL
        )
    """)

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

    # Clear existing data
    conn.execute("DELETE FROM transactions")
    conn.execute("DELETE FROM items")
    conn.commit()


def generate_sample_items() -> list:
    """Generate sample product items."""
    random.seed(42)  # Deterministic

    categories = ["Electronics", "Home & Kitchen", "Sports", "Books", "Clothing"]
    prefixes = ["Ultra", "Pro", "Smart", "Deluxe", "Premium", "Essential", "Classic"]
    products = [
        "Widget", "Gadget", "Tool", "Device", "Set", "Kit", "Bundle", "System"
    ]

    items = []
    for i in range(50):
        item_id = f"ITEM-{i+1:04d}"
        sku = f"SKU{random.randint(10000, 99999)}"
        prefix = random.choice(prefixes)
        product = random.choice(products)
        title = f"{prefix} {product} #{i+1}"
        category = random.choice(categories)
        price = round(random.uniform(9.99, 299.99), 2)

        items.append({
            "item_id": item_id,
            "sku": sku,
            "title": title,
            "category": category,
            "price": price,
        })

    return items


def load_items(conn: duckdb.DuckDBPyConnection, items: list) -> None:
    """Load items into database."""
    for item in items:
        conn.execute(
            """
            INSERT INTO items (item_id, sku, title, category, price)
            VALUES (?, ?, ?, ?, ?)
            """,
            [item["item_id"], item["sku"], item["title"], item["category"], item["price"]],
        )
    conn.commit()


def generate_sample_transactions(items: list) -> list:
    """Generate sample transaction history."""
    random.seed(42)  # Deterministic

    transactions = []
    tx_id = 1
    end_date = date.today()
    start_date = end_date - timedelta(days=730)  # 2 years

    for item in items:
        # Each item has different sales patterns
        popularity = random.uniform(0.1, 1.0)
        trend = random.choice(["growing", "stable", "declining"])

        current_date = start_date
        while current_date <= end_date:
            # Simulate varying daily sales
            if trend == "growing":
                days_elapsed = (current_date - start_date).days
                trend_factor = 0.5 + (days_elapsed / 730) * 1.5
            elif trend == "declining":
                days_elapsed = (current_date - start_date).days
                trend_factor = 1.5 - (days_elapsed / 730) * 1.0
            else:
                trend_factor = 1.0

            # Add weekly seasonality (weekends are busier)
            day_of_week = current_date.weekday()
            seasonality = 1.5 if day_of_week >= 5 else 1.0

            # Random daily variation
            daily_mean = popularity * trend_factor * seasonality * 5
            qty = max(0, int(random.gauss(daily_mean, daily_mean * 0.3)))

            if qty > 0:
                revenue = round(qty * item["price"], 2)
                transactions.append({
                    "tx_id": tx_id,
                    "tx_date": current_date,
                    "item_id": item["item_id"],
                    "qty": qty,
                    "revenue": revenue,
                })
                tx_id += 1

            current_date += timedelta(days=1)

    return transactions


def load_transactions(conn: duckdb.DuckDBPyConnection, transactions: list) -> None:
    """Load transactions into database."""
    # Batch insert for performance
    if transactions:
        conn.executemany(
            """
            INSERT INTO transactions (tx_id, tx_date, item_id, qty, revenue)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (tx["tx_id"], tx["tx_date"], tx["item_id"], tx["qty"], tx["revenue"])
                for tx in transactions
            ],
        )
        conn.commit()


if __name__ == "__main__":
    seed()
