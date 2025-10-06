# ShopSight

> **Take-Home Exercise: Build a Prototype for ShopSight**  
> An agentic e-commerce analytics prototype with real LLM integration and comprehensive observability.

## 🎯 Assignment Scope

**Core User Journey** (fully functional end-to-end):
1. **Search** for products by name or SKU  
2. **Visualize** past sales trends with interactive charts
3. **Generate** AI-powered insights using LLM agents
4. **Act** on suggested next steps and forecasted demand

**Agentic Elements**: Multi-provider LLM orchestration, plan execution with real-time traces, accuracy validation, and contextual follow-up suggestions.

**Dataset**: Uses sample e-commerce data (50 products, 2 years sales history) with patterns similar to `s3://kumo-public-datasets/hm_with_images/`

## 🧠 Thought Process & Prioritization

### What I Prioritized (and Why)

**1. One Complete End-to-End Flow** 
- **Decision**: Focus on search → visualize → analyze rather than multiple incomplete features
- **Rationale**: Better to demonstrate one polished workflow than many broken pieces
- **Impact**: Users can experience the full value proposition in 60 seconds

**2. Production-Ready AI Patterns**
- **Decision**: Implement comprehensive observability, accuracy validation, and multi-provider fallbacks
- **Rationale**: Shows understanding of enterprise AI challenges (trust, reliability, cost control)
- **Impact**: Demonstrates technical sophistication beyond basic LLM integration

**3. Real Data Processing**
- **Decision**: Generate 730 days of realistic sales data with trends, seasonality, and anomalies
- **Rationale**: Charts with real patterns are more compelling than static mockups
- **Impact**: Enables meaningful LLM analysis and showcases data engineering skills

**4. Strategic Mocking**
- **Decision**: Mock advanced analytics (forecasting, segmentation) with clear upgrade paths
- **Rationale**: Time-box complex ML implementations while showing architectural planning
- **Impact**: Balances prototype speed with technical credibility

### Key Assumptions Made
- **Local Development**: Prototype runs locally without complex infrastructure dependencies
- **Data Privacy**: Synthetic data eliminates compliance concerns for demo purposes

## 🚀 Quick Start

```bash
# 1. Setup (5 minutes)
git clone https://github.com/Piyush1729/shopsight/tree/main
cd shopsight
make install && make seed

# 2. Start services (30 seconds)
make dev  # Unix/Mac
# OR
powershell -ExecutionPolicy Bypass -File dev.ps1  # Windows

# 3. Demo (60 seconds)
# → Open http://localhost:5173
# → Search "Pro" → Click first result  
# → Click "Generate Insight" → Watch real-time execution
```

**Services**:
- 🌐 **Web UI**: http://localhost:5173
- 🔌 **API**: http://localhost:8000  
- 📚 **API Docs**: http://localhost:8000/docs

## 🏗️ Architecture

```mermaid
flowchart LR
    User[👤 User] --> UI[🌐 React SPA]
    UI --> API[🚀 FastAPI]
    API --> DB[(🗄️ DuckDB)]
    API --> LLM[🤖 LLM Providers]
    
    subgraph LLM[🤖 LLM Providers]
        Ollama[Ollama Local]
        Hosted[OpenAI/Anthropic]  
        Fallback[Rule-based]
    end
```

**Tech Stack**: FastAPI + DuckDB + React + TypeScript + Multiple LLM providers

## ✅ What's Real vs Mocked

**Assignment Requirements Met**:

| Requirement | Status | Implementation |
|-------------|--------|----------------|
| **At least one core user journey functional end-to-end** | ✅ **Real** | Search → Chart → LLM Insight workflow fully implemented |
| **LLM/agentic flows** | ✅ **Real** | Multi-provider orchestration with plan execution and reasoning traces |
| **Leverage an LLM** | ✅ **Real** | Ollama (local), OpenAI/Anthropic (hosted), rule-based fallback |
| **Clear what's real vs mocked** | ✅ **Real** | Comprehensive status matrix in documentation |
| **Reasonable UX polish** | ✅ **Real** | React + TypeScript + Tailwind with interactive charts |

**Feature Implementation Status**:

| Feature | Status | Notes |
|---------|--------|-------|
| Product search | ✅ **Real** | DuckDB full-text search on sample dataset |
| Sales visualization | ✅ **Real** | Interactive Recharts with 730 days of realistic data |
| LLM insights | ✅ **Real** | Structured JSON output with accuracy validation |
| Agent orchestration | ✅ **Real** | Plan execution with step-by-step traces and timing |
| Forecasted demand | 🔄 **Mocked** | Simple moving average (vs Prophet/ARIMA models) |
| Customer segments | 🔄 **Mocked** | Static data (vs RFM analysis) |
| Buyer insights panel | 🔄 **Mocked** | Basic demographics (vs behavioral analysis) |

## 🔍 Implementation Gaps & Build Approach

### What's Mocked (and How to Build It Real)

**1. Demand Forecasting** 🔄
- **Current**: Simple 7-day moving average
- **Gap**: No seasonality, trend decomposition, or external factors
- **Build Approach**:
  ```python
  # Phase 1: Statistical Models (2-3 weeks)
  from prophet import Prophet
  def prophet_forecast(sales_data, horizon_days=30):
      df = pd.DataFrame(sales_data, columns=['ds', 'y'])
      model = Prophet(yearly_seasonality=True, weekly_seasonality=True)
      model.fit(df)
      future = model.make_future_dataframe(periods=horizon_days)
      return model.predict(future)
  
  # Phase 2: ML Models (4-6 weeks)  
  # LSTM, XGBoost with feature engineering (price changes, promotions, holidays)
  ```
- **Data Needed**: Historical promotions, pricing changes, external events
- **Complexity**: Medium (statistical) → High (ML with features)

**2. Customer Segmentation** 🔄
- **Current**: Static demographic data
- **Gap**: No RFM analysis, behavioral clustering, or lifecycle stages
- **Build Approach**:
  ```sql
  -- Phase 1: RFM Segmentation (1-2 weeks)
  WITH rfm AS (
    SELECT customer_id,
           DATEDIFF(CURRENT_DATE, MAX(order_date)) as recency,
           COUNT(*) as frequency, 
           SUM(total_amount) as monetary
    FROM orders GROUP BY customer_id
  )
  SELECT *, 
         CASE WHEN recency <= 30 AND frequency >= 5 THEN 'Champions'
              WHEN recency <= 60 AND monetary >= 1000 THEN 'Loyal'
              ELSE 'At Risk' END as segment
  FROM rfm;
  ```
- **Data Needed**: Customer table, transaction history, behavioral events
- **Complexity**: Medium (RFM) → High (ML clustering with behavioral features)

**3. Advanced Analytics** ❌
- **Missing**: Anomaly detection, comparative analysis, cohort analysis
- **Gap**: Basic spike detection only, no statistical significance testing
- **Build Approach**:
  ```python
  # Anomaly Detection (2-3 weeks)
  from sklearn.ensemble import IsolationForest
  def detect_anomalies(sales_data):
      model = IsolationForest(contamination=0.1)
      features = extract_features(sales_data)  # seasonality, trends, external
      anomalies = model.fit_predict(features)
      return anomalies
  
  # Comparative Analysis (1-2 weeks)
  def compare_products(product_ids, metrics=['revenue', 'units']):
      # YoY comparisons, category benchmarking, statistical significance
  ```

### What's Missing Entirely

**1. Customer Data Layer** ❌
- **Gap**: No customer table, demographics, or behavioral data
- **Impact**: Cannot do segmentation, lifetime value, or personalization
- **Build Approach**:
  ```sql
  CREATE TABLE customers (
    customer_id VARCHAR PRIMARY KEY,
    registration_date DATE,
    demographics JSONB,
    segment VARCHAR,
    lifetime_value DECIMAL
  );
  
  ALTER TABLE transactions ADD COLUMN customer_id VARCHAR;
  ```
- **Timeline**: 2-3 weeks for schema + data generation + analytics

**2. Real-Time Data Pipeline** ❌  
- **Gap**: Static dataset, no streaming updates or real-time alerts
- **Build Approach**: Kafka + streaming analytics for live dashboard updates
- **Timeline**: 4-6 weeks for full streaming infrastructure

**3. Production Infrastructure** ❌
- **Gap**: No authentication, monitoring, scaling, or deployment automation
- **Build Approach**: Docker + Kubernetes + monitoring stack + CI/CD
- **Timeline**: 6-8 weeks for production-ready deployment

## 🔧 Configuration

**Optional: Local LLM with Ollama**
```bash
# Install Ollama (see https://ollama.ai)
ollama pull qwen2.5:7b-instruct
ollama serve

# Configure in .env
LLM_PROVIDER=ollama
OLLAMA_MODEL=qwen2.5:7b-instruct
```

**Optional: Hosted LLM**
```bash
# Configure in .env  
LLM_PROVIDER=hosted
OPENAI_API_KEY=sk-...
# OR
ANTHROPIC_API_KEY=sk-ant-...
```

**Default: Local Fallback** (no setup required)
- Rule-based analysis with structured JSON output
- Perfect for demos and testing

## 🧪 Testing & Development

```bash
# Run tests
make test

# Check health
curl http://localhost:8000/healthz

# Smoke test all endpoints  
./scripts/smoke_api.sh  # Linux/Mac
.\scripts\smoke_api.ps1  # Windows

# View logs
tail -f shopsight-dev.log
```

## 📚 Technical Documentation

For detailed technical information, see the comprehensive documentation in [`tech-docs-generated/`](tech-docs-generated/):

- **[Architecture Overview](tech-docs-generated/ARCHITECTURE.md)** - System design, C4 diagrams, data flow
- **[Agent Design](tech-docs-generated/AGENT_DESIGN.md)** - LLM orchestration, prompts, trust mechanisms  
- **[Implementation Guide](tech-docs-generated/IMPLEMENTATION_GUIDE.md)** - Code walkthrough, extension patterns
- **[Operations Guide](tech-docs-generated/OPERATIONS.md)** - Deployment, monitoring, troubleshooting
- **[Status & Gaps](tech-docs-generated/MOCKS_AND_GAPS.md)** - What's implemented vs planned

## 🎬 Demo Script (60 seconds)

**Core User Journey Demonstration**:
1. **Start**: `make dev` → Open http://localhost:5173
2. **Search**: Type "Pro" → Click first result  
3. **Visualize**: Observe 730-day sales chart with trends
4. **Generate**: Click "Generate Insight" → Watch real-time plan execution
5. **Analyze**: View LLM insights with accuracy validation and reasoning traces
6. **Act**: Try suggested follow-up actions for forecasting and analysis

**Agentic Elements Shown**: Multi-step plan execution, LLM provider fallbacks, accuracy validation, confidence scoring, and contextual suggestions.

## 📋 Assignment Deliverables

✅ **Public GitHub repo** with complete source code  
✅ **README** explaining thought process, assumptions, and what's real vs mocked  
✅ **Demo instructions** with exact commands to run locally  
✅ **Few screenshots or video** showing the working prototype (see [Demo Screenshots](https://docs.google.com/document/d/18dJumDP5Fh68pBJTtttOKFdQJDtCu4riKlWbOcWgiNU/edit?usp=sharing))  

**Evaluation Focus**: 
- Clarity of thought in README and code organization
- Scope prioritization given time constraints  
- LLM/agentic pattern implementation
- Reasonable UX polish with navigable interface
- Creative approach to mocking missing pieces

---

## 📸 Demo Screenshots

**Live Demo Screenshots**: [View Screenshots & Demo Video](https://docs.google.com/document/d/18dJumDP5Fh68pBJTtttOKFdQJDtCu4riKlWbOcWgiNU/edit?usp=sharing)

**Screenshots Include**:
- Search interface and product results
- Interactive 730-day sales charts with real data
- Real-time LLM insight generation with plan execution
- Step-by-step reasoning traces and timing
- Accuracy validation (LLM claims vs computed metrics)
- Multi-dimensional confidence scoring breakdown
- Contextual suggested actions and follow-up workflows

---

**Built for fast, reviewable technical assessment** • [Technical Documentation](tech-docs-generated/) • [Demo Screenshots](https://docs.google.com/document/d/18dJumDP5Fh68pBJTtttOKFdQJDtCu4riKlWbOcWgiNU/edit?usp=sharing) • MIT License