# ShopSight Implementation Guide

## Service Architecture Overview

ShopSight follows a clean layered architecture with clear separation of concerns:

```
┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │
│   (React SPA)   │◄──►│   (FastAPI)     │
└─────────────────┘    └─────────────────┘
                              │
                       ┌─────────────────┐
                       │   Data Layer    │
                       │   (DuckDB)      │
                       └─────────────────┘
```

## Backend Services Walkthrough

### 1. Application Entry Point (`main.py`)

**Purpose**: FastAPI application setup, middleware configuration, and router registration.

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from routers import health, search, sales, insight, planner, ops, mcp, sql, feedback
from db.database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database connection on startup."""
    init_db()  # Create tables and views if not exist
    yield

app = FastAPI(
    title="ShopSight API",
    description="Search products, view sales history, and get LLM insights",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(health.router, tags=["health"])
app.include_router(search.router, prefix="/api", tags=["search"])
# ... other routers
```

**Key Features**:
- **Lifespan Events**: Database initialization on startup
- **CORS Configuration**: Enables frontend-backend communication
- **Router Organization**: Clean separation by domain
- **OpenAPI Integration**: Automatic documentation at `/docs`

### 2. Configuration Management (`config.py`)

**Purpose**: Environment-based configuration with Pydantic validation.

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

    database_path: str = "./data/shopsight.db"
    llm_provider: Literal["local", "hosted", "ollama", "composite"] = "local"
    
    # Hosted LLM providers
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    
    # Ollama settings
    ollama_model: str = "qwen2.5:7b-instruct"
    ollama_url: str = "http://localhost:11434"
    ollama_timeout: int = 30
    ollama_retries: int = 2

settings = Settings()
```

**Configuration Options**:
- **Database**: Path to DuckDB file
- **LLM Provider**: local/hosted/ollama/composite
- **API Keys**: Optional for hosted providers
- **Ollama**: Model, URL, timeout, retry settings

### 3. Database Layer (`db/database.py`)

**Purpose**: DuckDB connection management and schema initialization.

```python
import duckdb
from pathlib import Path
from config import settings

_connection = None

def get_connection() -> duckdb.DuckDBPyConnection:
    """Get or create the database connection (singleton pattern)."""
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
    
    # Create transactions table with foreign key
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
    
    # Create aggregated view for performance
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
```

**Design Patterns**:
- **Singleton Connection**: Single connection shared across requests
- **Schema Versioning**: `CREATE IF NOT EXISTS` for safe initialization
- **Performance Views**: Pre-aggregated `daily_sales` for fast queries
- **Foreign Keys**: Referential integrity enforcement

### 4. API Routers

#### Search Router (`routers/search.py`)

**Purpose**: Product search functionality with fuzzy matching.

```python
from fastapi import APIRouter, Query
from models import SearchResponse, SearchResultItem
from db.database import get_connection

router = APIRouter()

@router.get("/search", response_model=SearchResponse)
async def search_products(q: str = Query(..., min_length=1)) -> SearchResponse:
    """Search for products by query string using ILIKE pattern matching."""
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
            item_id=row[0], sku=row[1], title=row[2], 
            category=row[3], price=row[4]
        )
        for row in results
    ]

    return SearchResponse(query=q, results=items, count=len(items))
```

**Key Features**:
- **Fuzzy Search**: ILIKE pattern matching on title and SKU
- **Parameterized Queries**: SQL injection prevention
- **Result Limiting**: Maximum 10 results for performance
- **Pydantic Validation**: Automatic request/response validation

#### Sales Router (`routers/sales.py`)

**Purpose**: Historical sales data with date densification.

```python
from datetime import date, timedelta
from fastapi import APIRouter, Query, HTTPException, Response
from models import SalesResponse, DailySalesPoint
from db.database import get_connection

@router.get("/sales", response_model=SalesResponse)
async def get_sales_history(
    response: Response,
    item_id: str = Query(..., description="Product item ID"),
    window_days: int = Query(730, ge=1, le=1825, description="Days to look back"),
) -> SalesResponse:
    """Get daily sales history with densified time-series data."""
    import uuid
    trace_id = str(uuid.uuid4())[:8]
    response.headers["X-Trace-Id"] = trace_id
    
    conn = get_connection()

    # Verify item exists and get details
    item = conn.execute(
        "SELECT item_id, title, category, sku, price FROM items WHERE item_id = ?", 
        [item_id]
    ).fetchone()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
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

    # Densify: fill missing dates with zeros
    sales_map = {row[0]: (row[1], row[2]) for row in results}
    today = date.today()
    start_date = today - timedelta(days=window_days)
    
    data_points = []
    current_date = start_date
    while current_date < today:
        if current_date in sales_map:
            units, revenue = sales_map[current_date]
        else:
            units, revenue = 0, 0.0
        data_points.append(DailySalesPoint(
            date=current_date, units=units, revenue=revenue
        ))
        current_date += timedelta(days=1)

    return SalesResponse(
        item_id=item_id, title=item[1], category=item[2], 
        sku=item[3], price=item[4], window_days=window_days,
        data=data_points,
        total_units=sum(p.units for p in data_points),
        total_revenue=sum(p.revenue for p in data_points),
    )
```

**Key Features**:
- **Date Densification**: Fills missing dates with zeros for consistent charts
- **Trace Headers**: Request tracing for debugging
- **Input Validation**: Window days between 1-1825 (5 years max)
- **Performance**: Uses pre-aggregated `daily_sales` view

#### Insight Router (`routers/insight.py`)

**Purpose**: LLM-powered insight generation with comprehensive observability.

**Core Flow**:
```python
@router.post("/insight", response_model=InsightResponse)
async def generate_insight(request: InsightRequest) -> InsightResponse:
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    # 1. Fetch and validate data
    sales_data = fetch_sales_data(request.item_id, request.window_days)
    
    # 2. Compute compact statistics
    stats = _compute_stats(sku, sales_data, request.window_days)
    
    # 3. Generate reasoning trace
    reasoning_trace = []
    
    # 4. Call LLM with timeout protection
    try:
        result = await asyncio.wait_for(
            provider.summarize(stats, request.question),
            timeout=8.0
        )
    except asyncio.TimeoutError:
        result = await fallback_provider.summarize(stats, request.question)
    
    # 5. Validate accuracy
    claimed_pct = result.get("claimed_pct_change_vs_prior", 0.0)
    computed_pct = _compute_pct_change(stats)
    eval_result = InsightEval(
        pct_match=abs(claimed_pct - computed_pct) <= 2.0,
        delta_pp=abs(claimed_pct - computed_pct),
        computed_pct=computed_pct,
        claimed_pct=claimed_pct
    )
    
    # 6. Calculate confidence breakdown
    confidence_breakdown = _calculate_confidence_breakdown(
        sales_data, stats, eval_result, provider, result
    )
    
    return InsightResponse(...)
```

**Statistics Computation**:
```python
def _compute_stats(sku: str, sales_data: list, window_days: int) -> SummarizeStats:
    """Convert raw sales data into compact statistics for LLM consumption."""
    if not sales_data:
        return _empty_stats(sku, window_days)
    
    # Split into current and prior periods
    mid_point = len(sales_data) // 2
    prior_data = sales_data[:mid_point]
    current_data = sales_data[mid_point:]
    
    # Aggregate windows
    current = _aggregate_window(current_data)
    prior = _aggregate_window(prior_data)
    
    # Weekly aggregation for trend analysis
    weekly = _aggregate_weekly(sales_data)
    
    # Detect top-3 spikes/dips
    spikes = _detect_spikes(sales_data)
    
    return {
        "sku": sku,
        "window_days": window_days,
        "current": current,
        "prior": prior,
        "weekly": weekly,
        "spikes": spikes
    }
```

### 5. LLM Provider System (`llm/provider.py`)

**Architecture**: Abstract base class with multiple implementations.

```python
class LLMProvider(ABC):
    @abstractmethod
    async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
        pass

class OllamaProvider(LLMProvider):
    async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
        prompt = build_summarize_prompt(stats, question)
        
        for attempt in range(1, self.max_retries + 2):
            try:
                response = await self._call_ollama(prompt)
                result = self._parse_json_response(response)
                if result:
                    return result
                    
                # Retry with stricter instruction
                prompt += "\n\nIMPORTANT: Return ONLY the JSON object..."
                
            except httpx.TimeoutException:
                if attempt < self.max_retries + 1:
                    await self._exponential_backoff(attempt)
                else:
                    raise
        
        raise RuntimeError("Exhausted all retry attempts")
```

**Provider Selection Logic**:
```python
def get_llm_provider() -> LLMProvider:
    if settings.llm_provider == "local":
        return LocalFallbackProvider()
    elif settings.llm_provider == "hosted":
        return HostedProvider()
    elif settings.llm_provider == "ollama":
        return OllamaProvider()
    else:
        return CompositeProvider()  # Graceful degradation
```

### 6. Data Models (`models.py`)

**Purpose**: Pydantic models for request/response validation and documentation.

**Key Model Categories**:

1. **Search Models**:
```python
class SearchResultItem(BaseModel):
    item_id: str
    sku: str
    title: str
    category: str
    price: float

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResultItem]
    count: int
```

2. **Sales Models**:
```python
class DailySalesPoint(BaseModel):
    date: date
    units: int
    revenue: float

class SalesResponse(BaseModel):
    item_id: str
    title: str
    data: List[DailySalesPoint]
    total_units: int
    total_revenue: float
```

3. **Insight Models**:
```python
class InsightResponse(BaseModel):
    bullets: List[str] = Field(description="2-4 business insights")
    claimed_pct_change_vs_prior: float
    reason_tags: List[str]
    action: str
    reasoning_trace: List[ReasoningStep]
    confidence_breakdown: ConfidenceBreakdown | None
    eval: InsightEval | None
    meta: InsightMeta
```

## Frontend Implementation Walkthrough

### 1. Application Structure (`src/App.tsx`)

```typescript
import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import SearchPage from './pages/SearchPage'
import ItemPage from './pages/ItemPage'
import FeedbackDashboard from './pages/FeedbackDashboard'

function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<SearchPage />} />
        <Route path="/item/:itemId" element={<ItemPage />} />
        <Route path="/feedback-dashboard" element={<FeedbackDashboard />} />
      </Routes>
    </Layout>
  )
}
```

**Routing Strategy**:
- **Root (`/`)**: Product search interface
- **Item (`/item/:itemId`)**: Product details with charts and insights
- **Dashboard (`/feedback-dashboard`)**: Analytics and feedback overview

### 2. API Client (`src/api/client.ts`)

**Purpose**: Centralized API communication with TypeScript types.

```typescript
const API_BASE_URL = import.meta.env?.VITE_API_URL || 'http://localhost:8000'

export async function searchProducts(query: string): Promise<SearchResult> {
  const response = await fetch(`${API_BASE_URL}/api/search?q=${encodeURIComponent(query)}`)
  if (!response.ok) throw new Error('Search failed')
  return response.json()
}

export async function getSalesHistory(
  itemId: string,
  windowDays: number = 730
): Promise<SalesHistory> {
  const response = await fetch(
    `${API_BASE_URL}/api/sales?item_id=${itemId}&window_days=${windowDays}`
  )
  if (!response.ok) throw new Error('Failed to fetch sales history')
  return response.json()
}

export async function generateInsight(
  itemId: string, 
  windowDays: number = 730, 
  question: string = ""
): Promise<Insight> {
  const response = await fetch(`${API_BASE_URL}/api/insight`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ item_id: itemId, window_days: windowDays, question }),
  })
  if (!response.ok) throw new Error('Failed to generate insight')
  return response.json()
}
```

### 3. Key Components

#### Sales Chart (`src/components/SalesChart.tsx`)

**Purpose**: Interactive sales visualization with Recharts.

```typescript
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

export default function SalesChart({ data }: SalesChartProps) {
  const chartData = data.data.map((point) => ({
    date: point.date,
    units: point.units,
    revenue: point.revenue,
  }))

  return (
    <div className="space-y-6">
      {/* Units Chart */}
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={chartData}>
          <defs>
            <linearGradient id="colorUnits" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
              <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="date" tickFormatter={formatDate} />
          <YAxis />
          <Tooltip labelFormatter={formatFullDate} />
          <Area
            type="monotone"
            dataKey="units"
            stroke="#3b82f6"
            fill="url(#colorUnits)"
          />
        </AreaChart>
      </ResponsiveContainer>
      
      {/* Revenue Chart */}
      <ResponsiveContainer width="100%" height={200}>
        {/* Similar structure for revenue */}
      </ResponsiveContainer>
    </div>
  )
}
```

#### Insight Card (`src/components/InsightCard.tsx`)

**Purpose**: Display LLM insights with trust indicators and feedback.

```typescript
export default function InsightCard({ insight, loading, onGenerate }: InsightCardProps) {
  return (
    <div className="space-y-4">
      {/* Bullets */}
      {insight?.bullets?.map((bullet, idx) => (
        <div key={idx} className="flex items-start gap-2">
          <span className="text-primary-600 font-bold">•</span>
          <p className="text-gray-700">{bullet}</p>
        </div>
      ))}

      {/* Action Callout */}
      {insight?.action && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <p className="font-semibold text-blue-900">Recommended Action</p>
          <p className="text-blue-800">{insight.action}</p>
        </div>
      )}

      {/* Accuracy Badge */}
      {insight?.eval && (
        <div className={`inline-flex items-center gap-1 px-2 py-1 rounded text-xs ${
          insight.eval.pct_match ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
        }`}>
          {insight.eval.pct_match ? '✅' : '⚠️'}
          Claimed: {insight.eval.claimed_pct}% | Computed: {insight.eval.computed_pct}%
        </div>
      )}

      {/* Sub-components */}
      <SuggestedActions insight={insight} onActionClick={onGenerate} />
      <ConfidenceScore confidence={insight?.confidence_breakdown} />
      <ReasoningTrace steps={insight?.reasoning_trace || []} />
      <FeedbackButtons insight={insight} />
    </div>
  )
}
```

### 4. Real-time Updates Hook (`src/hooks/usePlanExecutor.ts`)

**Purpose**: Manage plan execution polling for real-time updates.

```typescript
export function usePlanExecutor() {
  const [plan, setPlan] = useState<Plan | null>(null)
  const [isPolling, setIsPolling] = useState(false)
  
  const startPolling = (traceId: string) => {
    setIsPolling(true)
    const interval = setInterval(async () => {
      try {
        const updatedPlan = await getPlanStatus(traceId)
        setPlan(updatedPlan)
        
        // Stop when all steps complete
        const allDone = updatedPlan.steps.every(
          step => step.status === 'completed' || step.status === 'failed'
        )
        if (allDone) {
          setIsPolling(false)
          clearInterval(interval)
        }
      } catch (error) {
        console.error('Polling error:', error)
        setIsPolling(false)
        clearInterval(interval)
      }
    }, 1000)
  }
  
  return { plan, isPolling, startPolling, stopPolling }
}
```

## Configuration & Environment

### Environment Variables

**Backend (`.env`)**:
```bash
# Database
DATABASE_PATH=./data/shopsight.db

# LLM Provider
LLM_PROVIDER=ollama  # local, hosted, ollama, composite
OLLAMA_MODEL=qwen2.5:7b-instruct
OLLAMA_URL=http://localhost:11434
OLLAMA_TIMEOUT=30
OLLAMA_RETRIES=2

# Optional: Hosted providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Server
API_HOST=0.0.0.0
API_PORT=8000
```

**Frontend (`.env`)**:
```bash
VITE_API_URL=http://localhost:8000
```

### Development Scripts

**Makefile**:
```makefile
dev: ## Run web + api in development mode
	@echo "On Windows: powershell -ExecutionPolicy Bypass -File dev.ps1"

api: ## Run API server only
	cd apps/api && python -m uvicorn main:app --reload --port 8000

web: ## Run web dev server only
	cd apps/web && npm run dev

seed: ## Generate sample data
	python scripts/etl_seed.py

test: ## Run all tests
	cd apps/api && pytest
	cd apps/web && npm run test
```

**PowerShell (`dev.ps1`)**:
```powershell
# Start API and Web servers concurrently
$apiJob = Start-Job -ScriptBlock {
    Set-Location "C:\shopsight\apps\api"
    python -m uvicorn main:app --reload --port 8000
}

$webJob = Start-Job -ScriptBlock {
    Set-Location "C:\shopsight\apps\web"  
    npm run dev
}

# Monitor both jobs and display output
while ($true) {
    $apiOutput = Receive-Job -Job $apiJob
    $webOutput = Receive-Job -Job $webJob
    
    if ($apiOutput) { Write-Host "[API] $apiOutput" -ForegroundColor Blue }
    if ($webOutput) { Write-Host "[WEB] $webOutput" -ForegroundColor Magenta }
    
    Start-Sleep -Milliseconds 500
}
```

## Extension Patterns

### Adding a New API Endpoint

1. **Define Models** (`models.py`):
```python
class NewFeatureRequest(BaseModel):
    param1: str
    param2: int = Field(ge=1, le=100)

class NewFeatureResponse(BaseModel):
    result: str
    metadata: dict
```

2. **Create Router** (`routers/new_feature.py`):
```python
from fastapi import APIRouter
from models import NewFeatureRequest, NewFeatureResponse

router = APIRouter()

@router.post("/new-feature", response_model=NewFeatureResponse)
async def new_feature_endpoint(request: NewFeatureRequest) -> NewFeatureResponse:
    # Implementation logic
    return NewFeatureResponse(result="success", metadata={})
```

3. **Register Router** (`main.py`):
```python
from routers import new_feature
app.include_router(new_feature.router, prefix="/api", tags=["new-feature"])
```

### Adding a New LLM Provider

1. **Implement Provider** (`llm/provider.py`):
```python
class CustomProvider(LLMProvider):
    async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
        # Custom implementation
        return {"bullets": [...], "action": "..."}
    
    def provider_name(self) -> str:
        return "custom"
    
    def model_name(self) -> str:
        return "custom-model-v1"
```

2. **Update Factory** (`llm/provider.py`):
```python
def get_llm_provider() -> LLMProvider:
    if settings.llm_provider == "custom":
        return CustomProvider()
    # ... existing providers
```

### Adding a New Chart Type

1. **Create Component** (`src/components/NewChart.tsx`):
```typescript
import { LineChart, Line, XAxis, YAxis } from 'recharts'

export default function NewChart({ data }: NewChartProps) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={data}>
        <XAxis dataKey="date" />
        <YAxis />
        <Line type="monotone" dataKey="value" stroke="#8884d8" />
      </LineChart>
    </ResponsiveContainer>
  )
}
```

2. **Add to Item Page** (`src/pages/ItemPage.tsx`):
```typescript
import NewChart from '../components/NewChart'

// In component render:
<NewChart data={processedData} />
```

## Performance Optimization

### Backend Optimizations

1. **Database Query Optimization**:
```python
# Use views for complex aggregations
CREATE VIEW monthly_sales AS
SELECT 
    DATE_TRUNC('month', tx_date) as month,
    item_id,
    SUM(qty) as total_units,
    SUM(revenue) as total_revenue
FROM transactions
GROUP BY DATE_TRUNC('month', tx_date), item_id;

# Index frequently queried columns
CREATE INDEX idx_transactions_item_date ON transactions(item_id, tx_date);
CREATE INDEX idx_items_title ON items(title);
```

2. **Response Caching**:
```python
from functools import lru_cache
import asyncio

@lru_cache(maxsize=128)
def get_cached_stats(item_id: str, window_days: int) -> SummarizeStats:
    # Cache expensive statistical computations
    return _compute_stats(item_id, window_days)

# Async cache with TTL
from cachetools import TTLCache
cache = TTLCache(maxsize=100, ttl=300)  # 5-minute TTL

async def get_cached_insight(item_id: str, question: str) -> dict:
    cache_key = f"{item_id}:{hash(question)}"
    if cache_key in cache:
        return cache[cache_key]
    
    result = await generate_insight_logic(item_id, question)
    cache[cache_key] = result
    return result
```

### Frontend Optimizations

1. **Component Memoization**:
```typescript
import { memo, useMemo } from 'react'

const SalesChart = memo(({ data }: SalesChartProps) => {
  const chartData = useMemo(() => 
    data.data.map(point => ({
      date: point.date,
      units: point.units,
      revenue: point.revenue
    })), [data.data]
  )
  
  return <AreaChart data={chartData} />
})
```

2. **API Request Optimization**:
```typescript
// Debounced search
const [query, setQuery] = useState('')
const [results, setResults] = useState(null)

useEffect(() => {
  if (query.length < 2) return
  
  const timer = setTimeout(async () => {
    const data = await searchProducts(query)
    setResults(data)
  }, 300) // 300ms debounce
  
  return () => clearTimeout(timer)
}, [query])
```

This implementation guide provides a comprehensive walkthrough of the ShopSight codebase, demonstrating clean architecture patterns, proper separation of concerns, and extensibility for future enhancements.
