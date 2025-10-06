# ShopSight Data Model

## Data Sources & Architecture

### Primary Data Source
ShopSight uses **synthetic sample data** generated deterministically for development and demonstration purposes. The data simulates a realistic e-commerce dataset with varying sales patterns, seasonality, and product categories.

**Generation Script**: `scripts/etl_seed.py`
- **Deterministic**: Uses `random.seed(42)` for reproducible datasets
- **Scale**: 50 products × 730 days = ~36,500 transaction records
- **Patterns**: Growing, stable, and declining trends with weekly seasonality

### External Dataset Reference
The system is designed to work with real e-commerce datasets. The README mentions `s3://kumo-public-datasets/hm_with_images/` as an example external source, though the current implementation uses local synthetic data.

## Database Schema

### Technology: DuckDB
- **Type**: Embedded analytical database
- **File**: `./data/shopsight.db` (single file)
- **Benefits**: SQL-compliant, fast analytics, version-controllable
- **Size**: ~2MB for sample dataset

### Core Tables

#### 1. Items Table
```sql
CREATE TABLE items (
    item_id VARCHAR PRIMARY KEY,    -- Unique identifier (ITEM-0001, ITEM-0002, ...)
    sku VARCHAR NOT NULL,           -- Stock keeping unit (SKU12345, SKU67890, ...)
    title VARCHAR NOT NULL,         -- Product name (Ultra Widget #1, Pro Gadget #2, ...)
    category VARCHAR NOT NULL,      -- Product category (Electronics, Home & Kitchen, Sports, Books, Clothing)
    price DECIMAL(10, 2) NOT NULL   -- Unit price ($9.99 to $299.99)
);
```

**Sample Data**:
```sql
INSERT INTO items VALUES 
('ITEM-0001', 'SKU12345', 'Ultra Widget #1', 'Electronics', 99.99),
('ITEM-0002', 'SKU67890', 'Pro Gadget #2', 'Home & Kitchen', 149.99),
('ITEM-0003', 'SKU54321', 'Smart Tool #3', 'Sports', 79.99);
```

**Characteristics**:
- **50 products** across 5 categories
- **Price range**: $9.99 - $299.99
- **Naming pattern**: `[Prefix] [Product] #[Number]`
- **Categories**: Electronics (20%), Home & Kitchen (20%), Sports (20%), Books (20%), Clothing (20%)

#### 2. Transactions Table
```sql
CREATE TABLE transactions (
    tx_id INTEGER PRIMARY KEY,        -- Auto-incrementing transaction ID
    tx_date DATE NOT NULL,            -- Transaction date (2023-10-01 to 2024-10-01)
    item_id VARCHAR NOT NULL,         -- Foreign key to items.item_id
    qty INTEGER NOT NULL,             -- Quantity sold (0-50 units per day)
    revenue DECIMAL(10, 2) NOT NULL,  -- Revenue (qty × price)
    FOREIGN KEY (item_id) REFERENCES items(item_id)
);
```

**Sample Data**:
```sql
INSERT INTO transactions VALUES 
(1, '2024-10-01', 'ITEM-0001', 5, 499.95),
(2, '2024-10-01', 'ITEM-0002', 3, 449.97),
(3, '2024-09-30', 'ITEM-0001', 8, 799.92);
```

**Data Generation Logic**:
```python
def generate_sample_transactions(items: list) -> list:
    for item in items:
        popularity = random.uniform(0.1, 1.0)  # Item popularity factor
        trend = random.choice(["growing", "stable", "declining"])
        
        for current_date in date_range:
            # Trend factor
            if trend == "growing":
                trend_factor = 0.5 + (days_elapsed / 730) * 1.5
            elif trend == "declining":
                trend_factor = 1.5 - (days_elapsed / 730) * 1.0
            else:
                trend_factor = 1.0
            
            # Weekly seasonality (weekends busier)
            seasonality = 1.5 if current_date.weekday() >= 5 else 1.0
            
            # Daily quantity with Gaussian noise
            daily_mean = popularity * trend_factor * seasonality * 5
            qty = max(0, int(random.gauss(daily_mean, daily_mean * 0.3)))
```

**Characteristics**:
- **730 days** of history (2 years)
- **~36,500 transactions** total
- **Patterns**: 
  - Growing trend: 33% of products
  - Stable trend: 33% of products  
  - Declining trend: 33% of products
- **Seasonality**: Weekend sales 1.5× higher
- **Noise**: 30% coefficient of variation

#### 3. Daily Sales View (Aggregated)
```sql
CREATE OR REPLACE VIEW daily_sales AS
SELECT
    tx_date AS date,
    item_id,
    SUM(qty) AS units,
    SUM(revenue) AS revenue
FROM transactions
GROUP BY tx_date, item_id
ORDER BY tx_date, item_id;
```

**Purpose**: Pre-aggregated daily totals for fast chart rendering
**Performance**: ~730 rows per product vs ~36,500 raw transactions
**Usage**: Primary data source for sales charts and analytics

## Entity Relationship Diagram

```mermaid
erDiagram
    ITEMS {
        varchar item_id PK
        varchar sku
        varchar title
        varchar category
        decimal price
    }
    
    TRANSACTIONS {
        integer tx_id PK
        date tx_date
        varchar item_id FK
        integer qty
        decimal revenue
    }
    
    DAILY_SALES {
        date date
        varchar item_id FK
        integer units
        decimal revenue
    }
    
    ITEMS ||--o{ TRANSACTIONS : "has many"
    TRANSACTIONS ||--o{ DAILY_SALES : "aggregates to"
    ITEMS ||--o{ DAILY_SALES : "summarized by"
```

## Data Lineage & Transformations

### ETL Pipeline

```mermaid
flowchart LR
    subgraph Generation[🏭 Data Generation]
        Seed[etl_seed.py<br/>Deterministic Generator]
        Items[Generate 50 Items<br/>5 Categories]
        Patterns[Apply Sales Patterns<br/>Growing/Stable/Declining]
        Seasonality[Add Weekly Seasonality<br/>Weekend Boost]
        Noise[Gaussian Noise<br/>30% CV]
    end
    
    subgraph Storage[💾 Storage Layer]
        ItemsTable[(Items Table<br/>50 records)]
        TxTable[(Transactions Table<br/>~36,500 records)]
        DailySalesView[(Daily Sales View<br/>~18,250 records)]
    end
    
    subgraph Analytics[📊 Analytics Layer]
        Search[Product Search<br/>ILIKE queries]
        Charts[Sales Charts<br/>730-day series]
        Stats[Statistics Computation<br/>Current vs Prior]
        Insights[LLM Insights<br/>Structured JSON]
    end
    
    Seed --> Items
    Items --> Patterns
    Patterns --> Seasonality
    Seasonality --> Noise
    Noise --> ItemsTable
    Noise --> TxTable
    TxTable --> DailySalesView
    
    ItemsTable --> Search
    DailySalesView --> Charts
    DailySalesView --> Stats
    Stats --> Insights
    
    style Generation fill:#e3f2fd
    style Storage fill:#fff3e0
    style Analytics fill:#e8f5e8
```

### Data Transformations

#### 1. Raw to Daily Aggregation
```sql
-- Transformation logic in daily_sales view
SELECT
    tx_date AS date,
    item_id,
    SUM(qty) AS units,        -- Sum all transactions per day
    SUM(revenue) AS revenue   -- Sum all revenue per day
FROM transactions
GROUP BY tx_date, item_id
```

#### 2. Daily to Statistical Summaries
```python
def _compute_stats(sku: str, sales_data: list, window_days: int) -> SummarizeStats:
    # Split into current and prior periods
    mid_point = len(sales_data) // 2
    prior_data = sales_data[:mid_point]
    current_data = sales_data[mid_point:]
    
    # Aggregate windows
    current = _aggregate_window(current_data)   # Sum units/revenue
    prior = _aggregate_window(prior_data)       # Sum units/revenue
    
    # Weekly aggregation
    weekly = _aggregate_weekly(sales_data)      # ISO week buckets
    
    # Spike detection
    spikes = _detect_spikes(sales_data)         # Top-3 day-over-day changes
```

#### 3. Statistical to LLM Input
```python
# Compact representation for LLM (token-efficient)
stats = {
    "sku": "SKU12345",
    "window_days": 730,
    "current": {"start": "2024-04-01", "end": "2024-10-01", "units": 1250, "revenue": 62500.0},
    "prior": {"start": "2023-10-01", "end": "2024-04-01", "units": 1100, "revenue": 55000.0},
    "weekly": [
        {"week": "2024-39", "units": 45, "revenue": 2250.0},
        {"week": "2024-40", "units": 52, "revenue": 2600.0}
    ],
    "spikes": [
        {"date": "2024-09-15", "delta_units": 25, "note": "spike"}
    ]
}
```

## Data Quality & Validation

### 1. Schema Validation
- **Primary Keys**: Enforced uniqueness constraints
- **Foreign Keys**: Referential integrity between items and transactions
- **Data Types**: Strict typing (VARCHAR, INTEGER, DECIMAL, DATE)
- **NOT NULL**: Required fields enforced at database level

### 2. Business Logic Validation
```python
# Revenue consistency check
def validate_revenue_consistency(conn):
    """Ensure revenue = qty × price for all transactions."""
    query = """
    SELECT COUNT(*) as inconsistent_records
    FROM transactions t
    JOIN items i ON t.item_id = i.item_id
    WHERE ABS(t.revenue - (t.qty * i.price)) > 0.01
    """
    result = conn.execute(query).fetchone()[0]
    assert result == 0, f"Found {result} revenue inconsistencies"

# Date range validation  
def validate_date_ranges(conn):
    """Ensure all dates are within expected range."""
    query = """
    SELECT MIN(tx_date) as min_date, MAX(tx_date) as max_date
    FROM transactions
    """
    min_date, max_date = conn.execute(query).fetchone()
    assert min_date >= date(2023, 10, 1)
    assert max_date <= date.today()
```

### 3. Data Completeness Checks
```python
def validate_data_completeness():
    """Check for expected data volumes and coverage."""
    conn = get_connection()
    
    # Item count
    item_count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    assert item_count == 50, f"Expected 50 items, found {item_count}"
    
    # Category distribution
    category_counts = conn.execute("""
        SELECT category, COUNT(*) as count
        FROM items
        GROUP BY category
    """).fetchall()
    
    for category, count in category_counts:
        assert count >= 8, f"Category {category} has only {count} items"
    
    # Transaction coverage (each item should have some sales)
    items_with_sales = conn.execute("""
        SELECT COUNT(DISTINCT item_id) FROM transactions
    """).fetchone()[0]
    
    assert items_with_sales >= 45, f"Only {items_with_sales}/50 items have sales data"
```

## Performance Characteristics

### Query Performance
```sql
-- Fast queries (< 50ms)
SELECT * FROM items WHERE LOWER(title) LIKE '%widget%';  -- Product search
SELECT COUNT(*) FROM daily_sales WHERE item_id = 'ITEM-0001';  -- Sales count

-- Medium queries (50-200ms)  
SELECT date, units, revenue FROM daily_sales 
WHERE item_id = 'ITEM-0001' AND date >= '2023-10-01'
ORDER BY date;  -- 730-day chart data

-- Complex queries (200ms-1s)
SELECT i.category, SUM(ds.revenue) as total_revenue
FROM items i
JOIN daily_sales ds ON i.item_id = ds.item_id
WHERE ds.date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY i.category
ORDER BY total_revenue DESC;  -- Category analysis
```

### Storage Efficiency
- **Items**: 50 records × ~100 bytes = ~5KB
- **Transactions**: 36,500 records × ~50 bytes = ~1.8MB  
- **Daily Sales**: 18,250 records × ~40 bytes = ~730KB
- **Total Database**: ~2.5MB (including indexes and metadata)

### Scalability Limits
- **DuckDB**: Efficient up to ~10M rows (current: 36K)
- **Memory**: ~100MB for full dataset in memory
- **Chart Rendering**: 730 data points render in <1.5s
- **Search**: Sub-second response for 50 products

## Data Security & Privacy

### 1. Synthetic Data Benefits
- **No PII**: All data is artificially generated
- **No Compliance Issues**: No GDPR, CCPA, or other privacy regulations
- **Safe for Development**: Can be shared, versioned, and distributed freely
- **Deterministic**: Reproducible across environments

### 2. SQL Injection Prevention
```python
# Parameterized queries only
query = """
    SELECT date, units, revenue
    FROM daily_sales
    WHERE item_id = ?
      AND date >= CURRENT_DATE - INTERVAL (?) DAY
"""
results = conn.execute(query, [item_id, window_days]).fetchall()

# Never use string formatting for SQL
# BAD: f"SELECT * FROM items WHERE item_id = '{item_id}'"
# GOOD: conn.execute("SELECT * FROM items WHERE item_id = ?", [item_id])
```

### 3. Access Control
- **Local Only**: Database file is local to the application
- **No Network Access**: DuckDB doesn't expose network ports
- **File Permissions**: Standard OS file permissions apply
- **Development Only**: Not designed for production multi-user access

## Future Data Enhancements

### 1. Real Data Integration
```python
# Example integration with external datasets
def load_hm_dataset():
    """Load H&M dataset from S3 for realistic testing."""
    import pandas as pd
    
    # Load from S3 (example)
    articles = pd.read_csv('s3://kumo-public-datasets/hm_with_images/articles.csv')
    transactions = pd.read_csv('s3://kumo-public-datasets/hm_with_images/transactions_train.csv')
    
    # Transform to ShopSight schema
    items_df = articles[['article_id', 'prod_name', 'product_group_name', 'price']].rename(columns={
        'article_id': 'item_id',
        'prod_name': 'title', 
        'product_group_name': 'category'
    })
    
    # Load into DuckDB
    conn.execute("INSERT INTO items SELECT * FROM items_df")
```

### 2. Advanced Analytics Tables
```sql
-- Customer segmentation (future)
CREATE TABLE customer_segments (
    segment_id VARCHAR PRIMARY KEY,
    segment_name VARCHAR NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Product recommendations (future)
CREATE TABLE product_recommendations (
    item_id VARCHAR,
    recommended_item_id VARCHAR,
    score DECIMAL(3,2),
    reason VARCHAR,
    FOREIGN KEY (item_id) REFERENCES items(item_id),
    FOREIGN KEY (recommended_item_id) REFERENCES items(item_id)
);

-- Forecasting results (future)
CREATE TABLE forecasts (
    forecast_id VARCHAR PRIMARY KEY,
    item_id VARCHAR,
    forecast_date DATE,
    predicted_units INTEGER,
    confidence_interval_lower INTEGER,
    confidence_interval_upper INTEGER,
    model_used VARCHAR,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (item_id) REFERENCES items(item_id)
);
```

### 3. Data Quality Monitoring
```python
# Automated data quality checks
def run_data_quality_suite():
    checks = [
        validate_revenue_consistency,
        validate_date_ranges, 
        validate_data_completeness,
        check_for_duplicates,
        validate_price_ranges,
        check_category_distribution
    ]
    
    results = []
    for check in checks:
        try:
            check()
            results.append({"check": check.__name__, "status": "PASS"})
        except AssertionError as e:
            results.append({"check": check.__name__, "status": "FAIL", "error": str(e)})
    
    return results
```

This data model provides a solid foundation for retail analytics while maintaining simplicity and demonstrating realistic e-commerce patterns. The synthetic data approach enables safe development and testing while the schema design supports future integration with real datasets.
