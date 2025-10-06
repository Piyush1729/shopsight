"""Sales data endpoint."""
from datetime import date, timedelta
from fastapi import APIRouter, Query, HTTPException, Response
from models import SalesResponse, DailySalesPoint
from db.database import get_connection

router = APIRouter()


@router.get("/sales", response_model=SalesResponse)
async def get_sales_history(
    response: Response,
    item_id: str = Query(..., description="Product item ID"),
    window_days: int = Query(730, ge=1, le=1825, description="Days to look back"),
) -> SalesResponse:
    """
    Get daily sales history for a product.

    Returns densified time-series data (missing dates filled with zeros)
    aggregated from the daily_sales view for the specified time window.
    Excludes partial today and returns ascending dates.
    """
    import uuid
    trace_id = str(uuid.uuid4())[:8]
    response.headers["X-Trace-Id"] = trace_id
    
    conn = get_connection()

    # Verify item exists and get item details
    item = conn.execute(
        "SELECT item_id, title, category, sku, price FROM items WHERE item_id = ?", [item_id]
    ).fetchone()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    item_id, title, category, sku, price = item

    # Query daily_sales view with date window (exclude today)
    query = """
        SELECT date, units, revenue
        FROM daily_sales
        WHERE item_id = ?
          AND date >= CURRENT_DATE - INTERVAL (?) DAY
          AND date < CURRENT_DATE
        ORDER BY date ASC
    """

    results = conn.execute(query, [item_id, window_days]).fetchall()

    # Build a map of existing sales data
    sales_map = {row[0]: (row[1], row[2]) for row in results}

    # Densify: fill missing dates with zeros
    today = date.today()
    start_date = today - timedelta(days=window_days)
    
    data_points = []
    current_date = start_date
    while current_date < today:
        if current_date in sales_map:
            units, revenue = sales_map[current_date]
            data_points.append(DailySalesPoint(date=current_date, units=units, revenue=revenue))
        else:
            data_points.append(DailySalesPoint(date=current_date, units=0, revenue=0.0))
        current_date += timedelta(days=1)

    total_units = sum(p.units for p in data_points)
    total_revenue = sum(p.revenue for p in data_points)

    return SalesResponse(
        item_id=item_id,
        title=title,
        category=category,
        sku=sku,
        price=price,
        window_days=window_days,
        data=data_points,
        total_units=total_units,
        total_revenue=total_revenue,
    )
