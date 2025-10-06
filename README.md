# ShopSight

> **Search product → Past sales chart → LLM insight**  
> A minimal, fast, and reviewable take-home prototype for product analytics.

## 🎯 Scope & Goals

ShopSight demonstrates one hero workflow:
1. **Search** for a product by name, SKU, or category
2. **Visualize** historical sales data with an interactive chart
3. **Generate** AI-powered insights about trends and patterns

### Core Principles
- **Local-first**: Everything runs on your machine with no external dependencies
- **Free by default**: LLM has a rule-based fallback; hosted providers are optional
- **Reviewable**: Clean architecture, typed APIs, clear separation of concerns
- **Fast to evaluate**: Setup in ~5 minutes, full demo in 60 seconds

## 🏗️ Architecture

```
shopsight/
├── apps/
│   ├── api/           # FastAPI backend (Python 3.11+)
│   │   ├── routers/   # API endpoints (health, search, sales, insight)
│   │   ├── db/        # DuckDB connection & schema
│   │   ├── llm/       # LLM provider interface (local + hosted)
│   │   └── models.py  # Pydantic request/response contracts
│   └── web/           # Vite + React + Tailwind frontend
│       └── src/
│           ├── pages/      # SearchPage, ItemPage
│           ├── components/ # UI components
│           └── api/        # API client
├── scripts/
│   ├── etl_seed.py    # Generate sample data
│   └── smoke_query.py # Validate database
├── data/              # DuckDB files (generated)
└── Makefile           # Development commands
```

### Tech Stack
- **Backend**: FastAPI, DuckDB, Pydantic
- **Frontend**: React 18, TypeScript, Tailwind CSS, Recharts
- **Data**: DuckDB (embedded SQL analytics)
- **LLM**: Pluggable provider (local fallback or hosted)

## 🚀 Run Locally

### Prerequisites
- Python 3.11+
- Node.js 18+
- Make (optional but recommended)

### Quick Start

```bash
# 1. Install dependencies
cd shopsight
make install

# 2. Seed the database with sample data
make seed

# 3. Start both API and Web (in parallel)
make dev
```

**Services will be available at:**
- 🌐 Web UI: http://localhost:5173
- 🔌 API: http://localhost:8000
- 📚 API Docs: http://localhost:8000/docs

### Alternative: Run services separately

```bash
# Terminal 1 - API
make api

# Terminal 2 - Web
make web
```

### 📝 Development with Logging

For debugging and monitoring, run services with comprehensive logging:

```powershell
# Windows: Run both servers with unified logging
.\dev-with-logs.ps1

# In a separate terminal, view logs in real-time
.\view-logs.ps1
```

This will:
- ✅ Log all output to `shopsight-dev.log` with timestamps
- ✅ Display color-coded output (API in blue, Web in magenta)
- ✅ Show errors, warnings, and info messages
- ✅ Include heartbeat messages for monitoring

**Individual server logging:**
```powershell
.\start-api-with-logs.ps1  # Logs to api-server.log
.\start-web-with-logs.ps1  # Logs to web-server.log
```

📖 **See [LOGGING.md](LOGGING.md) for complete logging guide**

### Using Docker Compose

```bash
docker-compose up --build
```

## 📊 Data Layer

### Schema

**`items` table**
```sql
CREATE TABLE items (
    item_id VARCHAR PRIMARY KEY,
    sku VARCHAR NOT NULL,
    title VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    price DECIMAL(10, 2) NOT NULL
);
```

**`transactions` table**
```sql
CREATE TABLE transactions (
    tx_id INTEGER PRIMARY KEY,
    tx_date DATE NOT NULL,
    item_id VARCHAR NOT NULL,
    qty INTEGER NOT NULL,
    revenue DECIMAL(10, 2) NOT NULL
);
```

**`daily_sales` view**
```sql
CREATE VIEW daily_sales AS
SELECT
    tx_date AS date,
    item_id,
    SUM(qty) AS units,
    SUM(revenue) AS revenue
FROM transactions
GROUP BY tx_date, item_id;
```

### Sample Data

The seed script generates:
- **50 products** across 5 categories (Electronics, Home & Kitchen, Sports, Books, Clothing)
- **~730 days** of transaction history (2 years)
- Varying sales patterns: growing, stable, declining trends
- Weekly seasonality (weekends have higher volume)

Run `python scripts/smoke_query.py` to validate the data.

## 🔌 API Endpoints

All endpoints are documented at http://localhost:8000/docs (Swagger UI).

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/healthz` | Health check with DB and LLM status |
| `GET` | `/api/search?q=<query>` | Search products (20 results max) |
| `GET` | `/api/sales?item_id=<id>&window_days=730` | Get daily sales time series |
| `POST` | `/api/insight` | Generate LLM insight for a product |
| `POST` | `/api/insight/suggestions` | Get suggested next actions for an insight |
| `POST` | `/api/sql/translate` | Convert natural language to SQL query |
| `POST` | `/api/sql/execute` | Execute SQL query safely |
| `POST` | `/api/feedback` | Submit thumbs up/down feedback |
| `GET` | `/api/feedback/analytics` | Get feedback analytics dashboard data |

### Example Request

```bash
# Search
curl "http://localhost:8000/api/search?q=Pro"

# Sales History
curl "http://localhost:8000/api/sales?item_id=ITEM-0001&window_days=365"

# Generate Insight
curl -X POST "http://localhost:8000/api/insight" \
  -H "Content-Type: application/json" \
  -d '{"item_id": "ITEM-0001", "window_days": 730}'

# SQL Translation
curl -X POST "http://localhost:8000/api/sql/translate" \
  -H "Content-Type: application/json" \
  -d '{"question": "Show me products with declining sales in the last 30 days"}'

# Submit Feedback
curl -X POST "http://localhost:8000/api/feedback" \
  -H "Content-Type: application/json" \
  -d '{"trace_id": "abc123", "helpful": true}'
```

## 🤖 LLM Provider

ShopSight uses a **pluggable LLM provider** system with three options:

### 1. Local LLM via Ollama (Recommended) ✨

Run powerful LLMs **completely offline** on your machine with [Ollama](https://ollama.ai/).

**Setup:**

```bash
# Install Ollama (see https://ollama.ai/download)

# Pull recommended models
ollama pull qwen2.5:7b-instruct  # Best balance (4.7GB, ~2-3s per insight)
ollama pull llama3.2:3b          # Faster, smaller (2.0GB, ~1-2s per insight)
ollama pull mistral:7b-instruct  # Alternative 7B model

# Start Ollama server (if not auto-started)
ollama serve
```

**Configure in `.env` (create from `.env.example`):**

```bash
LLM_PROVIDER=ollama
OLLAMA_MODEL=qwen2.5:7b-instruct
OLLAMA_URL=http://localhost:11434
```

**Verify Ollama:**

```bash
make ollama-up  # Check status and see available models
```

**Features:**
- ✅ **Structured JSON output** with 2-4 business bullets, claimed % vs prior, reason tags, and actionable recommendations
- ✅ **Automatic fallback** to local rule-based provider if Ollama is unavailable
- ✅ **Retry logic** with timeout handling (2 retries, 30s timeout)
- ✅ **JSON parsing** handles markdown-wrapped responses and prose
- ✅ **Eval check**: Server validates LLM's claimed % change against computed metrics (±2pp tolerance)
- ✅ **Tracing**: Each request includes trace ID, provider used, and timing

**Cost & Performance:**
- **Cost**: $0 (runs locally)
- **Latency**: 1-3s per insight (depends on model and hardware)
- **RAM**: 8GB+ recommended for 7B models, 4GB+ for 3B models
- **Token Budget**: ~2048 tokens context (compact stats only, not raw data)

**Troubleshooting:**

| Issue | Solution |
|-------|----------|
| `ConnectionError: Ollama not reachable` | Start Ollama: `ollama serve` |
| `Model not found` | Pull model: `ollama pull qwen2.5:7b-instruct` |
| Slow inference | Use smaller model (llama3.2:3b) or enable GPU |
| Non-JSON response | Provider auto-retries with stricter prompt |
| Ollama crashes | Check RAM usage (need 8GB+ for 7B models) |

**Switching Models:**

Edit `.env` and restart API:

```bash
OLLAMA_MODEL=llama3.2:3b  # Faster, smaller
# OR
OLLAMA_MODEL=mistral:7b-instruct  # Alternative
```

### 2. Local Fallback (Default)
- **No API keys or setup required**
- Rule-based analysis: calculates totals, averages, and trends deterministically
- Returns structured JSON with `provider: "local-fallback"`
- Perfect for demos and testing

**Configure:**

```bash
LLM_PROVIDER=local  # Default if Ollama not configured
```

### 3. Hosted Provider (Optional)
Set environment variables in `.env`:

```bash
LLM_PROVIDER=hosted
OPENAI_API_KEY=sk-...
# OR
ANTHROPIC_API_KEY=sk-ant-...
```

⚠️ **Note**: Hosted provider uses legacy text format. Ollama provider is recommended for structured JSON output.

## ✅ What's Real vs. Mocked

| Feature | Status | Notes |
|---------|--------|-------|
| Product search | ✅ Real | DuckDB full-text search |
| Sales charts | ✅ Real | Recharts visualization of actual data |
| Database schema | ✅ Real | DuckDB with proper relations |
| API contracts | ✅ Real | Full Pydantic validation |
| LLM insights (Ollama) | ✅ Real | Local LLM with structured JSON output |
| LLM insights (fallback) | ✅ Real | Deterministic rule-based with JSON |
| LLM insights (hosted) | ⚠️ Legacy | Text format (JSON mode not implemented) |
| Plan & Trace panel | ✅ Real | Shows operation traces with timing |
| Eval check | ✅ Real | Server-side validation of LLM claims |
| **SQL Translation** | ✅ Real | Natural language → SQL with safety validation |
| **Reasoning Traces** | ✅ Real | Step-by-step audit trail with timing |
| **Confidence Scoring** | ✅ Real | Multi-dimensional trust metrics |
| **Suggested Actions** | ✅ Real | Context-aware follow-up questions |
| **Feedback System** | ✅ Real | Thumbs up/down with analytics dashboard |

## 🧪 Development Workflow

```bash
# Run linters
make lint

# Run tests
make test

# Test Ollama integration
make ollama-up         # Check Ollama status
make insight-smoke     # Test insight endpoint

# Clean build artifacts
make clean

# Format code
cd apps/web && npm run format
```

### Testing Ollama Integration

```bash
# 1. Ensure Ollama is running
make ollama-up

# 2. Run API tests
cd apps/api && pytest tests/test_ollama_provider.py -v

# 3. Test fallback provider
cd apps/api && pytest tests/test_llm_fallback.py -v

# 4. Test full endpoint
cd apps/api && pytest tests/test_insight_endpoint.py -v

# 5. Smoke test via curl
make insight-smoke
```

**Expected Output:**

With Ollama running:
```json
{
  "bullets": ["Sales increased 45.2% vs prior period", ...],
  "claimed_pct_change_vs_prior": 45.2,
  "eval": {
    "pct_match": true,
    "delta_pp": 0.3,
    "computed_pct": 45.5,
    "claimed_pct": 45.2
  },
  "meta": {
    "provider": "ollama",
    "model": "qwen2.5:7b-instruct",
    "duration_ms": 2341,
    "trace_id": "a3f8c2d1"
  }
}
```

Without Ollama (automatic fallback):
```json
{
  "meta": {
    "provider": "local-fallback",
    "model": "rule-based",
    ...
  }
}
```

### Linter Configuration
- **Python**: Ruff (fast linter + formatter) + mypy (type checking)
- **JavaScript/TypeScript**: ESLint + Prettier

## 🎬 60-Second Demo Script

1. **Start services**: `make dev`
2. **Open browser**: Navigate to http://localhost:5173
3. **Search**: Type "Pro" in the search box → See filtered products
4. **View item**: Click on any product → View sales chart
5. **Generate insight**: Click "Generate Insight" → See AI analysis
6. **Explore API**: Visit http://localhost:8000/docs → Try endpoints

## 🏛️ Design Principles for Enterprise AI

This prototype demonstrates patterns critical for production agentic systems on RFM:

### 1. Observability First
**What:** Every operation logged, traced, and visualized
**How:** 
- Request tracing (X-Trace-Id headers)
- Plan & Trace panel (real-time step updates)
- Recent Operations log (last 10 calls)
- Reasoning traces (step-by-step audit trail)

**Why:** Enterprise teams need to debug agent behavior, identify bottlenecks, and audit decisions. Observability isn't optional.

### 2. Trust Through Verification
**What:** AI outputs validated against ground truth
**How:**
- Accuracy checks (claimed % vs computed %)
- Confidence scoring (multi-dimensional reliability)
- Human-in-the-loop feedback
- Reasoning traces for interpretability

**Why:** Business users won't adopt AI that feels like a black box. Verification builds trust.

### 3. Adaptive Workflows
**What:** System suggests next steps based on context
**How:**
- Suggested next actions after each insight
- Analysis vs Forecast flow routing
- Interactive what-if scenarios (future)

**Why:** Users don't know what questions to ask. Agents should guide exploration.

### 4. Cost & Latency Optimization
**What:** Production constraints baked in
**How:**
- 8-second LLM timeout (hard limit)
- Local fallback (zero API cost)
- Compact stats sent to LLM (not raw rows)
- Token usage tracking

**Why:** Uncontrolled LLM costs kill projects. Timeouts prevent bad UX.

### 5. Continuous Improvement
**What:** System learns from usage
**How:**
- Feedback collection on every insight
- Analytics dashboard tracking helpfulness
- A/B testing framework (future)

**Why:** Production ML requires iteration. Measure, learn, improve.

---

## 🎯 Mapping to Kumo RFM Use Cases

While ShopSight analyzes e-commerce data, the **patterns generalize to RFM**:

| ShopSight Pattern | RFM Equivalent |
|-------------------|----------------|
| Natural language → SQL queries | Business users query enterprise tables without SQL |
| Multi-step agent workflows | Orchestrate: feature engineering → model inference → explanation |
| Accuracy checks vs ground truth | Model monitoring, drift detection, continuous eval |
| Reasoning traces | Explain feature importance, join logic, aggregation steps |
| Confidence scoring | Prediction intervals, model uncertainty, data quality flags |
| Human feedback loops | Active learning, model retraining triggers |

**What I'd Add for RFM:**
- **Schema discovery**: Auto-detect tables, foreign keys, relationships
- **Multi-table reasoning**: Intelligently join tables based on question
- **Feature engineering**: Suggest derived features from raw columns
- **Enterprise integration**: Connect to data catalogs (Alation, Collibra)
- **RBAC**: Row-level security, column masking for sensitive data
- **Lineage tracking**: Where did this prediction come from? (data → model → output)

---

## 🔮 Next Steps

This prototype establishes the foundation. Future iterations could add:

### Data Layer
- [ ] Real data ingestion from S3/CSV sources
- [ ] Incremental ETL with change data capture
- [ ] Data quality checks and validation
- [ ] Multi-tenant support

### Analytics
- [ ] Advanced trend detection (seasonality, anomalies)
- [ ] Comparative analysis (YoY, product vs. category)
- [ ] Forecasting and predictive models
- [ ] A/B test impact analysis

### LLM Integration
- [x] Local LLM via Ollama with structured JSON output
- [x] Automatic fallback when Ollama unavailable
- [x] Server-side eval of LLM claims vs computed metrics
- [ ] Enhanced prompt engineering with few-shot examples
- [ ] Streaming responses for better UX
- [ ] RAG (Retrieval-Augmented Generation) for context
- [ ] JSON mode for hosted providers (OpenAI/Anthropic)

### Plan & Trace
- [x] LLM call trace with timing and provider info
- [x] Request trace IDs for debugging
- [ ] Query plan visualization
- [ ] SQL execution trace
- [ ] Token usage tracking
- [ ] Performance metrics and optimization suggestions

### Production Readiness
- [ ] Authentication and authorization
- [ ] Rate limiting and caching
- [ ] Comprehensive test coverage
- [ ] CI/CD pipeline
- [ ] Monitoring and observability
- [ ] Error tracking and alerting

## 📝 Technical Decisions

### Why DuckDB?
- Embedded (no separate server)
- Fast analytical queries
- SQL standard compliance
- Easy to version control (single file)

### Why FastAPI?
- Automatic OpenAPI docs
- Built-in Pydantic validation
- Async support for future LLM streaming
- Python 3.11+ type hints

### Why Vite + React?
- Fast dev server with HMR
- Modern build tooling
- TypeScript first-class support
- Small bundle size

### Why Recharts?
- React-native charting
- Composable API
- Good defaults for time-series data
- No D3 complexity

## 🤝 Contributing

This is a prototype for evaluation. For production use, consider:
- Adding comprehensive tests (pytest for API, vitest for Web)
- Implementing proper error boundaries
- Adding request/response logging
- Setting up CI/CD with GitHub Actions
- Containerizing for deployment

---

## 🎯 What's Real vs Mocked

| Feature | Implementation | Notes |
|---------|----------------|-------|
| **Product Search** | ✅ Real | DuckDB ILIKE queries on ~500 sample items |
| **Sales Data** | ✅ Real | 730-day historical transactions, densified (gaps filled with zeros) |
| **Sales Chart** | ✅ Real | Recharts rendering 730 data points, <1.5s load |
| **Plan & Trace** | ✅ Real | Background execution with SSE/polling updates |
| **LLM Insights** | 🔄 Hybrid | Local fallback (deterministic) OR hosted (OpenAI/Anthropic/Ollama) |
| **Accuracy Check** | ✅ Real | Server-computed % vs LLM-claimed %, ±2pp tolerance |
| **Recent Ops** | ✅ Real | Last 10 tool calls with timing, provider, trace IDs |
| **Demo Flows** | ✅ Real | Analysis & Forecast flows create real plans |
| **MCP Tools** | ⚙️ Stub | Endpoints exist with schemas; full routing TBD |

---

## ⏱️ Latency & Token Budgets

### Performance Targets
- **First product view → chart render**: <1.5s (measured on laptop)
- **Insight generation (local fallback)**: ~100-300ms
- **Insight generation (Ollama)**: ~2-5s (depends on model size)
- **Insight generation (OpenAI/Anthropic)**: ~1-3s
- **Timeout**: 8s hard limit → fallback to local summary with banner

### Token Usage (Hosted LLMs Only)
- **Input tokens**: ~300-500 (compact stats, NOT raw rows)
- **Output tokens**: ~150-250 (JSON with 2-4 bullets + action)
- **Total cost per insight**: ~$0.001-0.003 (gpt-4o-mini) or ~$0.01-0.03 (claude-3)

**Budget protection:**
- Never send raw transaction rows to hosted LLMs
- Send weekly aggregates + top-3 spikes only (~50 numbers max)
- Timeout ensures no runaway costs
- Local fallback is $0 and instant

---

## ✅ Trust & Eval (Accuracy Check)

ShopSight includes a simple **accuracy check** to build trust in LLM outputs:

**How It Works:**
1. Server computes % change: `(current_units - prior_units) / prior_units * 100`
2. LLM claims a % change in its insight
3. Compare: If `|claimed - computed| ≤ 2.0 pp`, show ✅; else ❌

**Why This Matters:**
- Catches hallucinations (LLMs sometimes make up numbers)
- Builds user trust (system checks itself)
- Debugging aid (delta shows how far off)
- Eval nibble (shows you care about correctness)

---

## 🤖 MCP (Model Context Protocol)

ShopSight exposes analytics functions as **MCP-compatible tools** for AI agents.

### Available Tools
1. **`query_sales(sku, window_days)`** - Fetch historical sales data
2. **`compare_periods(series, k)`** - Compare current vs prior periods
3. **`baseline_forecast(series, horizon)`** - Generate 7-day forecast
4. **`summarize_insight(stats, question)`** - Turn stats into bullets + action
5. **`search_products(query, limit)`** - Search by title/SKU

### Quick Start
```bash
# Discover available tools
curl http://localhost:8000/api/mcp/discover | jq

# Call a tool
curl -X POST http://localhost:8000/api/mcp/call \
  -H "Content-Type: application/json" \
  -d '{"tool": "query_sales", "arguments": {"sku": "SKU-001", "window_days": 30}}' | jq
```

See `mcp-config.sample.json` for client configuration.

**Note:** Current implementation is a stub with schemas. Full tool routing can be added by importing actual functions into `routers/mcp.py`.

---

## 🧪 Testing & Smoke Scripts

```bash
# Run tests
cd apps/api && pytest

# Smoke test all endpoints
./scripts/smoke_api.sh      # Linux/Mac
.\scripts\smoke_api.ps1     # Windows
```

**Key test files:**
- `test_sales_densify.py` - Date densification
- `test_plan_lifecycle.py` - Plan endpoints
- `test_insight_fallback_consistency.py` - Accuracy eval

---

## 🚀 60-Second Demo Script

```bash
# 1. Start system: make dev
# 2. Open http://localhost:5173
# 3. Search "laptop" → Click first result
# 4. Observe 730-day chart (<1.5s)
# 5. Click "Generate Insight"
#    - Plan & Trace shows steps (⏳ → ✅)
#    - AI Insight with 2-4 bullets + action
#    - Suggested Next Steps (clickable follow-ups)
#    - Confidence Score (expandable breakdown)
#    - Reasoning Trace (step-by-step audit)
#    - Thumbs up/down feedback
#    - Accuracy Check: "Claimed 15% | Computed 16% (Δ1pp)" ✅
# 6. Try SQL Explorer tab: "Show declining products"
# 7. Check Recent Ops (shows timing, provider)
# 8. Visit /feedback-dashboard for analytics
# Done!
```

---

## 📄 License

MIT (for prototype purposes)

---

**Built with ❤️ for fast, reviewable technical assessments**
