# ShopSight Operations Guide

## Local Development Setup

### Prerequisites

**System Requirements**:
- **Python**: 3.11+ (for FastAPI backend)
- **Node.js**: 18+ (for React frontend)
- **Make**: Optional but recommended (Windows: `choco install make`)
- **Git**: For version control
- **Ollama**: Optional, for local LLM inference

**Hardware Recommendations**:
- **RAM**: 8GB+ (16GB recommended for Ollama 7B models)
- **Storage**: 2GB free space for dependencies + models
- **CPU**: Multi-core recommended for concurrent development

### Quick Start Commands

```bash
# 1. Clone and navigate
git clone <repository-url>
cd shopsight

# 2. Install all dependencies
make install

# 3. Generate sample data
make seed

# 4. Start development servers
make dev  # Unix/Mac
# OR
powershell -ExecutionPolicy Bypass -File dev.ps1  # Windows
```

**Expected Output**:
```
Services starting...
  API: http://localhost:8000
  Web: http://localhost:5173

[API] INFO:     Uvicorn running on http://0.0.0.0:8000
[WEB] Local:   http://localhost:5173/
[WEB] Network: use --host to expose
```

### Manual Setup (Alternative)

**Backend Setup**:
```bash
cd apps/api
pip install -r requirements.txt
python scripts/etl_seed.py  # Generate sample data
python -m uvicorn main:app --reload --port 8000
```

**Frontend Setup**:
```bash
cd apps/web
npm install
npm run dev
```

### Environment Configuration

**Backend (`.env` in project root)**:
```bash
# Database
DATABASE_PATH=./data/shopsight.db

# LLM Provider Selection
LLM_PROVIDER=ollama  # Options: local, hosted, ollama, composite

# Ollama Configuration (if using local LLM)
OLLAMA_MODEL=qwen2.5:7b-instruct
OLLAMA_URL=http://localhost:11434
OLLAMA_TIMEOUT=30
OLLAMA_RETRIES=2

# Hosted LLM (optional)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Server Configuration
API_HOST=0.0.0.0
API_PORT=8000
```

**Frontend (`.env` in `apps/web/`)**:
```bash
VITE_API_URL=http://localhost:8000
```

## Docker Deployment

### Development with Docker Compose

**Start Services**:
```bash
docker-compose up --build
```

**Service Configuration** (`docker-compose.yml`):
```yaml
version: '3.8'

services:
  api:
    build:
      context: ./apps/api
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - ENV=production
      - DUCKDB_PATH=/app/data/shopsight.db
      - LLM_PROVIDER=local
    volumes:
      - ./data:/app/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/healthz"]
      interval: 10s
      timeout: 5s
      retries: 3

  web:
    build:
      context: ./apps/web
      dockerfile: Dockerfile
    ports:
      - "5173:80"
    environment:
      - VITE_API_URL=http://localhost:8000
    depends_on:
      - api
```

**Health Checks**:
```bash
# Check service health
curl http://localhost:8000/healthz

# Expected response:
{
  "status": "healthy",
  "database": "connected",
  "llm_provider": "local-fallback"
}
```

### Production Docker Considerations

**Multi-stage Build** (API Dockerfile):
```dockerfile
FROM python:3.11-slim as builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Nginx Reverse Proxy** (production):
```nginx
server {
    listen 80;
    server_name shopsight.example.com;

    location /api/ {
        proxy_pass http://api:8000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location / {
        proxy_pass http://web:80/;
        proxy_set_header Host $host;
    }
}
```

## Testing Strategy

### Backend Testing

**Test Structure**:
```
apps/api/tests/
├── conftest.py              # Pytest fixtures
├── test_health.py           # Health endpoint tests
├── test_search.py           # Product search tests
├── test_sales.py            # Sales data tests
├── test_insight_endpoint.py # LLM insight tests
├── test_llm_fallback.py     # Provider fallback tests
└── test_plan_lifecycle.py   # Plan execution tests
```

**Run Tests**:
```bash
cd apps/api

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_sales.py -v

# Run tests matching pattern
pytest -k "test_sales" -v
```

**Key Test Categories**:

1. **Unit Tests**: Individual function testing
```python
def test_compute_pct_change():
    stats = {
        "current": {"units": 120},
        "prior": {"units": 100}
    }
    result = _compute_pct_change(stats)
    assert result == 20.0
```

2. **Integration Tests**: API endpoint testing
```python
def test_sales_endpoint():
    response = client.get("/api/sales?item_id=ITEM-0001&window_days=30")
    assert response.status_code == 200
    data = response.json()
    assert data["item_id"] == "ITEM-0001"
    assert len(data["data"]) == 30
```

3. **LLM Provider Tests**: Provider fallback and accuracy
```python
def test_ollama_fallback_on_timeout():
    # Mock Ollama timeout
    with patch('httpx.AsyncClient.post', side_effect=httpx.TimeoutException):
        provider = OllamaProvider()
        # Should fall back to local provider
        result = await provider.summarize(sample_stats)
        assert result["meta"]["provider"] == "local-fallback"
```

### Frontend Testing

**Test Setup** (`apps/web/`):
```bash
npm run test        # Run tests
npm run test:watch  # Watch mode
npm run test:coverage  # Coverage report
```

**Test Structure**:
```
apps/web/src/
├── components/__tests__/
│   ├── SalesChart.test.tsx
│   └── InsightCard.test.tsx
├── utils/__tests__/
│   └── planning.test.ts
└── api/__tests__/
    └── client.test.ts
```

**Example Component Test**:
```typescript
import { render, screen } from '@testing-library/react'
import SalesChart from '../SalesChart'

test('renders sales chart with data', () => {
  const mockData = {
    data: [
      { date: '2024-01-01', units: 10, revenue: 100 },
      { date: '2024-01-02', units: 15, revenue: 150 }
    ],
    window_days: 30
  }
  
  render(<SalesChart data={mockData} />)
  expect(screen.getByText('Sales History')).toBeInTheDocument()
  expect(screen.getByText('Units Sold')).toBeInTheDocument()
})
```

### End-to-End Testing

**Smoke Test Script** (`scripts/smoke_api.sh`):
```bash
#!/bin/bash
set -e

echo "🔍 Testing API endpoints..."

# Health check
curl -f http://localhost:8000/healthz || exit 1
echo "✅ Health check passed"

# Search
curl -f "http://localhost:8000/api/search?q=Pro" | jq '.count' || exit 1
echo "✅ Search endpoint working"

# Sales data
curl -f "http://localhost:8000/api/sales?item_id=ITEM-0001&window_days=30" | jq '.total_units' || exit 1
echo "✅ Sales endpoint working"

# Insight generation
curl -X POST -f "http://localhost:8000/api/insight" \
  -H "Content-Type: application/json" \
  -d '{"item_id":"ITEM-0001","window_days":90}' | jq '.bullets' || exit 1
echo "✅ Insight endpoint working"

echo "🎉 All smoke tests passed!"
```

**Manual Testing Checklist**:
- [ ] Search returns results for "Pro", "Widget", "Kit"
- [ ] Sales chart renders with 730 data points
- [ ] Insight generation completes within 10 seconds
- [ ] Accuracy check shows ✅ or ⚠️ badge
- [ ] Confidence score displays breakdown
- [ ] Reasoning trace shows 5-6 steps
- [ ] Suggested actions appear after insight
- [ ] Feedback buttons submit successfully

## Monitoring & Observability

### Health Monitoring

**Health Endpoint** (`/healthz`):
```python
@router.get("/healthz", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    # Database connectivity
    try:
        conn = get_connection()
        conn.execute("SELECT 1").fetchone()
        db_status = "connected"
    except Exception:
        db_status = "disconnected"
    
    # LLM provider status
    try:
        provider = get_llm_provider()
        llm_status = f"{provider.provider_name()}-ready"
    except Exception:
        llm_status = "unavailable"
    
    overall_status = "healthy" if db_status == "connected" else "unhealthy"
    
    return HealthResponse(
        status=overall_status,
        database=db_status,
        llm_provider=llm_status
    )
```

**Monitoring Checks**:
```bash
# Basic health
curl http://localhost:8000/healthz

# Database connectivity
curl http://localhost:8000/healthz | jq '.database'

# LLM provider status
curl http://localhost:8000/healthz | jq '.llm_provider'
```

### Logging Configuration

**Structured Logging** (Python):
```python
import logging
import json
from datetime import datetime

class StructuredFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add trace ID if available
        if hasattr(record, 'trace_id'):
            log_entry["trace_id"] = record.trace_id
            
        return json.dumps(log_entry)

# Configure logger
logging.basicConfig(
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("shopsight-api.log")
    ]
)
logger = logging.getLogger(__name__)
```

**Log Aggregation** (Development):
```powershell
# PowerShell log monitoring script
Get-Content -Path "shopsight-dev.log" -Wait | ForEach-Object {
    $timestamp = Get-Date -Format "HH:mm:ss"
    if ($_ -match "ERROR") {
        Write-Host "[$timestamp] $_" -ForegroundColor Red
    } elseif ($_ -match "WARNING") {
        Write-Host "[$timestamp] $_" -ForegroundColor Yellow
    } else {
        Write-Host "[$timestamp] $_" -ForegroundColor Green
    }
}
```

### Performance Monitoring

**Request Timing Middleware**:
```python
import time
from fastapi import Request, Response

@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    
    response.headers["X-Process-Time"] = str(process_time)
    
    # Log slow requests
    if process_time > 2.0:
        logger.warning(f"Slow request: {request.url} took {process_time:.2f}s")
    
    return response
```

**Metrics Collection**:
```python
from collections import defaultdict
import time

class MetricsCollector:
    def __init__(self):
        self.request_counts = defaultdict(int)
        self.response_times = defaultdict(list)
        self.error_counts = defaultdict(int)
    
    def record_request(self, endpoint: str, duration: float, status_code: int):
        self.request_counts[endpoint] += 1
        self.response_times[endpoint].append(duration)
        
        if status_code >= 400:
            self.error_counts[endpoint] += 1
    
    def get_stats(self) -> dict:
        stats = {}
        for endpoint in self.request_counts:
            times = self.response_times[endpoint]
            stats[endpoint] = {
                "count": self.request_counts[endpoint],
                "avg_time": sum(times) / len(times) if times else 0,
                "max_time": max(times) if times else 0,
                "error_rate": self.error_counts[endpoint] / self.request_counts[endpoint]
            }
        return stats

metrics = MetricsCollector()
```

### Error Tracking

**Error Handler Middleware**:
```python
from fastapi import HTTPException
from fastapi.responses import JSONResponse

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    trace_id = request.headers.get("X-Trace-Id", "unknown")
    
    logger.error(
        f"Unhandled exception: {str(exc)}",
        extra={"trace_id": trace_id, "url": str(request.url)},
        exc_info=True
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "trace_id": trace_id,
            "message": "An unexpected error occurred"
        }
    )
```

**Frontend Error Boundary**:
```typescript
import { Component, ErrorInfo, ReactNode } from 'react'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
  error?: Error
}

class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Error boundary caught an error:', error, errorInfo)
    
    // Send to error tracking service
    // trackError(error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-boundary">
          <h2>Something went wrong</h2>
          <p>Please refresh the page or contact support</p>
        </div>
      )
    }

    return this.props.children
  }
}
```

## Troubleshooting Guide

### Common Issues

#### 1. Database Connection Errors

**Symptoms**:
```
sqlite3.OperationalError: database is locked
```

**Solutions**:
```bash
# Check for zombie processes
ps aux | grep python | grep uvicorn
kill -9 <process_id>

# Remove lock files
rm data/shopsight.db-wal
rm data/shopsight.db-shm

# Regenerate database
python scripts/etl_seed.py
```

#### 2. Ollama Connection Issues

**Symptoms**:
```
ConnectionError: Ollama not reachable at http://localhost:11434
```

**Solutions**:
```bash
# Check Ollama status
make ollama-up

# Start Ollama service
ollama serve

# Pull required model
ollama pull qwen2.5:7b-instruct

# Test direct connection
curl http://localhost:11434/api/tags
```

#### 3. Frontend Build Errors

**Symptoms**:
```
Module not found: Can't resolve 'recharts'
```

**Solutions**:
```bash
cd apps/web

# Clear node modules and reinstall
rm -rf node_modules package-lock.json
npm install

# Clear Vite cache
rm -rf node_modules/.vite
npm run dev
```

#### 4. LLM Timeout Issues

**Symptoms**:
```
⏱️ LLM timed out; showing local summary
```

**Solutions**:
```bash
# Increase timeout in .env
OLLAMA_TIMEOUT=60

# Use smaller model
OLLAMA_MODEL=llama3.2:3b

# Check system resources
htop  # Linux/Mac
Get-Process | Sort-Object CPU -Descending  # Windows
```

### Performance Debugging

**Slow API Responses**:
```python
# Add timing to specific functions
import time
from functools import wraps

def timing_decorator(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start = time.time()
        result = await func(*args, **kwargs)
        duration = time.time() - start
        logger.info(f"{func.__name__} took {duration:.2f}s")
        return result
    return wrapper

@timing_decorator
async def generate_insight(request: InsightRequest):
    # Function implementation
```

**Memory Usage Monitoring**:
```python
import psutil
import os

def log_memory_usage():
    process = psutil.Process(os.getpid())
    memory_mb = process.memory_info().rss / 1024 / 1024
    logger.info(f"Memory usage: {memory_mb:.1f} MB")

# Call periodically or in endpoints
```

### Log Analysis

**Common Log Patterns**:
```bash
# Find errors in logs
grep "ERROR" shopsight-dev.log | tail -20

# Monitor LLM timeouts
grep "timeout" shopsight-dev.log | wc -l

# Track request patterns
grep "POST /api/insight" shopsight-dev.log | wc -l

# Find slow requests
grep "Process-Time" shopsight-dev.log | awk '$NF > 2.0'
```

**Log Rotation** (Production):
```bash
# Logrotate configuration
/var/log/shopsight/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 shopsight shopsight
    postrotate
        systemctl reload shopsight-api
    endscript
}
```

## Deployment Checklist

### Pre-deployment

- [ ] All tests passing (`make test`)
- [ ] Linting clean (`make lint`)
- [ ] Environment variables configured
- [ ] Database seeded with appropriate data
- [ ] Health checks responding correctly
- [ ] Performance benchmarks within acceptable ranges

### Production Deployment

- [ ] SSL/TLS certificates configured
- [ ] Reverse proxy (Nginx) configured
- [ ] Database backups scheduled
- [ ] Log rotation configured
- [ ] Monitoring alerts set up
- [ ] Error tracking service integrated
- [ ] Rate limiting enabled
- [ ] Security headers configured

### Post-deployment

- [ ] Smoke tests executed successfully
- [ ] Monitoring dashboards showing green
- [ ] Error rates within normal ranges
- [ ] Response times acceptable
- [ ] User acceptance testing completed

This operations guide provides comprehensive coverage of deployment, monitoring, and troubleshooting for the ShopSight system, enabling reliable operation in both development and production environments.
