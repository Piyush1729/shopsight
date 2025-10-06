"""Product search endpoint."""
from fastapi import APIRouter, Query
from models import SearchResponse, SearchResultItem
from db.database import get_connection

router = APIRouter()


@router.get("/search", response_model=SearchResponse)
async def search_products(q: str = Query(..., min_length=1)) -> SearchResponse:
    """
    Search for products by query string.

    Searches across SKU and title fields using ILIKE pattern matching.
    Returns up to 10 results.
    """
    conn = get_connection()

    query = """
        SELECT item_id, sku, title, category, price
        FROM items
        WHERE LOWER(title) LIKE LOWER(?)
           OR LOWER(sku) LIKE LOWER(?)
        LIMIT 10
    """

    pattern = f"%{q}%"
    results = conn.execute(query, [pattern, pattern]).fetchall()

    items = [
        SearchResultItem(
            item_id=row[0],
            sku=row[1],
            title=row[2],
            category=row[3],
            price=row[4],
        )
        for row in results
    ]

    return SearchResponse(query=q, results=items, count=len(items))
