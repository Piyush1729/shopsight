"""SQL translation endpoint for natural language to SQL conversion."""
import logging
import time
import uuid
import re
from fastapi import APIRouter, HTTPException
from models import SqlTranslateRequest, SqlTranslateResponse, SqlExecuteRequest, SqlExecuteResponse
from llm.provider import get_llm_provider
from db.database import get_connection

router = APIRouter()
logger = logging.getLogger(__name__)

# Database schema for context
DATABASE_SCHEMA = {
    "tables": {
        "items": {
            "description": "Product catalog with basic item information",
            "columns": {
                "item_id": "TEXT PRIMARY KEY - Unique product identifier (e.g., ITEM-0001)",
                "sku": "TEXT - Stock keeping unit code",
                "title": "TEXT - Product name/title",
                "category": "TEXT - Product category",
                "price": "REAL - Product price in dollars"
            }
        },
        "transactions": {
            "description": "Individual sales transactions",
            "columns": {
                "transaction_id": "TEXT PRIMARY KEY - Unique transaction ID",
                "item_id": "TEXT - Foreign key to items.item_id",
                "date": "DATE - Transaction date (YYYY-MM-DD)",
                "units": "INTEGER - Quantity sold",
                "revenue": "REAL - Total revenue for this transaction"
            }
        },
        "daily_sales": {
            "description": "Pre-aggregated daily sales view (recommended for most queries)",
            "columns": {
                "item_id": "TEXT - Foreign key to items.item_id",
                "date": "DATE - Sales date (YYYY-MM-DD)",
                "units": "INTEGER - Total units sold on this date",
                "revenue": "REAL - Total revenue on this date"
            }
        }
    },
    "common_patterns": [
        "Use daily_sales for time series analysis (faster than transactions)",
        "Join items and daily_sales on item_id for product + sales data",
        "Use DATE functions: CURRENT_DATE, INTERVAL '30 days', strftime()",
        "Group by date/week/month for trend analysis",
        "Use SUM() for totals, AVG() for averages, COUNT() for counts"
    ]
}

UNSAFE_KEYWORDS = [
    "DROP", "DELETE", "UPDATE", "INSERT", "CREATE", "ALTER", "TRUNCATE", 
    "GRANT", "REVOKE", "EXEC", "EXECUTE", "CALL"
]


@router.post("/sql/translate", response_model=SqlTranslateResponse)
async def translate_to_sql(request: SqlTranslateRequest) -> SqlTranslateResponse:
    """
    Translate natural language question to SQL query.
    
    Process:
    1. Analyze the question for intent and entities
    2. Generate SQL using LLM with schema context
    3. Validate SQL syntax and safety
    4. Return query with explanation and confidence
    """
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    logger.info(f"[{trace_id}] SQL translation request: '{request.question}'")
    
    # Use provided schema or default
    schema = request.schema or DATABASE_SCHEMA
    
    # Create prompt for LLM
    prompt = _create_sql_prompt(request.question, schema)
    
    # Get LLM provider and generate SQL
    provider = get_llm_provider()
    
    try:
        # Call LLM with timeout
        import asyncio
        result = await asyncio.wait_for(
            provider.generate_sql(prompt, request.question),
            timeout=8.0
        )
    except asyncio.TimeoutError:
        logger.warning(f"[{trace_id}] SQL generation timed out")
        raise HTTPException(status_code=408, detail="SQL generation timed out")
    except Exception as e:
        logger.error(f"[{trace_id}] SQL generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"SQL generation failed: {str(e)}")
    
    # Extract SQL and explanation from LLM response
    sql_query = result.get("sql", "").strip()
    explanation = result.get("explanation", "")
    confidence = result.get("confidence", 0.5)
    
    # Validate SQL safety
    is_safe, warning = _validate_sql_safety(sql_query)
    
    # Basic syntax validation
    if not sql_query.upper().startswith("SELECT"):
        is_safe = False
        warning = "Only SELECT queries are allowed"
    
    # Log operation
    from routers.ops import log_operation
    duration_ms = int((time.time() - start_time) * 1000)
    log_operation(
        tool="sql_translate",
        duration_ms=duration_ms,
        trace_id=trace_id,
        provider=provider.provider_name(),
        model=provider.model_name()
    )
    
    logger.info(f"[{trace_id}] Generated SQL: {sql_query[:100]}... (safe={is_safe})")
    
    return SqlTranslateResponse(
        sql=sql_query,
        explanation=explanation,
        confidence=confidence,
        is_safe=is_safe,
        warning=warning
    )


@router.post("/sql/execute", response_model=SqlExecuteResponse)
async def execute_sql(request: SqlExecuteRequest) -> SqlExecuteResponse:
    """
    Execute a SQL query and return results.
    
    Safety checks:
    - Only SELECT queries allowed
    - No unsafe keywords
    - Row limit of 100 for performance
    """
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    logger.info(f"[{trace_id}] SQL execution request: {request.sql[:100]}...")
    
    # Validate SQL safety
    is_safe, warning = _validate_sql_safety(request.sql)
    if not is_safe:
        raise HTTPException(status_code=400, detail=f"Unsafe SQL query: {warning}")
    
    # Add LIMIT if not present (for performance)
    sql_with_limit = request.sql.strip()
    if not re.search(r'\bLIMIT\s+\d+', sql_with_limit, re.IGNORECASE):
        sql_with_limit += " LIMIT 100"
    
    conn = get_connection()
    
    try:
        # Execute query
        query_start = time.time()
        result = conn.execute(sql_with_limit).fetchall()
        execution_time_ms = int((time.time() - query_start) * 1000)
        
        # Get column names
        columns = [desc[0] for desc in conn.description] if conn.description else []
        
        # Convert rows to list of lists
        rows = [list(row) for row in result]
        
        # Log operation
        from routers.ops import log_operation
        total_duration_ms = int((time.time() - start_time) * 1000)
        log_operation(
            tool="sql_execute",
            duration_ms=total_duration_ms,
            trace_id=trace_id
        )
        
        logger.info(f"[{trace_id}] SQL executed successfully: {len(rows)} rows in {execution_time_ms}ms")
        
        return SqlExecuteResponse(
            columns=columns,
            rows=rows,
            row_count=len(rows),
            execution_time_ms=execution_time_ms
        )
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"[{trace_id}] SQL execution failed: {error_msg}")
        
        return SqlExecuteResponse(
            columns=[],
            rows=[],
            row_count=0,
            execution_time_ms=int((time.time() - start_time) * 1000),
            error=error_msg
        )


def _create_sql_prompt(question: str, schema: dict) -> str:
    """Create a prompt for SQL generation."""
    schema_text = ""
    for table_name, table_info in schema.get("tables", {}).items():
        schema_text += f"\n{table_name}: {table_info['description']}\n"
        for col_name, col_desc in table_info["columns"].items():
            schema_text += f"  - {col_name}: {col_desc}\n"
    
    patterns = "\n".join(f"- {pattern}" for pattern in schema.get("common_patterns", []))
    
    return f"""
You are a SQL expert. Convert this natural language question to a SQL query.

DATABASE SCHEMA:
{schema_text}

QUERY PATTERNS:
{patterns}

QUESTION: {question}

IMPORTANT RULES:
1. Only generate SELECT queries (no INSERT/UPDATE/DELETE)
2. Use proper table joins when needed
3. Include appropriate WHERE clauses for filtering
4. Use aggregate functions (SUM, COUNT, AVG) when appropriate
5. Add ORDER BY and LIMIT for better results
6. Use date functions for time-based queries
7. Be specific about column names and table aliases

Return your response as JSON with these fields:
- sql: The SQL query (string)
- explanation: Plain English explanation of what the query does (string)
- confidence: Your confidence in the query correctness (0.0-1.0)

Example:
{{"sql": "SELECT title, SUM(units) as total_units FROM items i JOIN daily_sales ds ON i.item_id = ds.item_id WHERE ds.date >= CURRENT_DATE - INTERVAL '30 days' GROUP BY title ORDER BY total_units DESC LIMIT 10", "explanation": "This query finds the top 10 products by total units sold in the last 30 days by joining the items and daily_sales tables.", "confidence": 0.9}}
"""


def _validate_sql_safety(sql: str) -> tuple[bool, str | None]:
    """
    Validate SQL query for safety.
    
    Returns:
        (is_safe, warning_message)
    """
    if not sql or not sql.strip():
        return False, "Empty SQL query"
    
    sql_upper = sql.upper().strip()
    
    # Must start with SELECT
    if not sql_upper.startswith("SELECT"):
        return False, "Only SELECT queries are allowed"
    
    # Check for unsafe keywords
    for keyword in UNSAFE_KEYWORDS:
        if re.search(rf'\b{keyword}\b', sql_upper):
            return False, f"Unsafe keyword detected: {keyword}"
    
    # Check for semicolon (potential SQL injection)
    if ";" in sql and not sql.rstrip().endswith(";"):
        return False, "Multiple statements not allowed"
    
    return True, None
