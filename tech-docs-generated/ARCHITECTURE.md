# ShopSight Architecture

## System Overview

ShopSight is a retail analytics prototype that demonstrates an end-to-end AI-powered product analysis workflow. The system enables users to search for products, visualize sales history, and generate LLM-powered insights with comprehensive observability and trust mechanisms.

### Core Workflow

1. **Search** → User searches for products by name/SKU
2. **Visualize** → System displays interactive sales charts (730 days)
3. **Analyze** → AI generates insights with accuracy validation
4. **Act** → System suggests contextual follow-up actions

## C4 Architecture Diagrams

### Context Diagram

```mermaid
flowchart TB
    User[👤 Business User]
    ShopSight[🏪 ShopSight System]
    Ollama[🤖 Ollama Local LLM]
    HostedLLM[☁️ Hosted LLM<br/>OpenAI/Anthropic]
    
    User -->|Search products<br/>View insights| ShopSight
    ShopSight -->|Generate insights| Ollama
    ShopSight -.->|Fallback option| HostedLLM
    
    ShopSight -->|Analytics & recommendations| User
    
    style ShopSight fill:#e1f5fe
    style Ollama fill:#f3e5f5
    style HostedLLM fill:#fff3e0
```

### Container Diagram

```mermaid
flowchart TB
    subgraph Browser[🌐 Web Browser]
        WebApp[React SPA<br/>TypeScript + Tailwind]
    end
    
    subgraph Backend[🖥️ Backend Services]
        API[FastAPI Server<br/>Python 3.11+]
        LLMProvider[LLM Provider Layer<br/>Ollama/Hosted/Fallback]
    end
    
    subgraph Data[💾 Data Layer]
        DuckDB[(DuckDB<br/>Embedded Analytics)]
        SampleData[Sample Dataset<br/>50 products, 2 years]
    end
    
    subgraph External[🌍 External Services]
        Ollama[Ollama Server<br/>Local LLM]
        OpenAI[OpenAI API<br/>Optional]
        Anthropic[Anthropic API<br/>Optional]
    end
    
    WebApp <-->|REST API<br/>JSON| API
    API <--> DuckDB
    API --> SampleData
    LLMProvider --> Ollama
    LLMProvider -.-> OpenAI
    LLMProvider -.-> Anthropic
    API --> LLMProvider
    
    style WebApp fill:#e3f2fd
    style API fill:#e8f5e8
    style DuckDB fill:#fff3e0
    style Ollama fill:#f3e5f5
```

### Component Diagram - Backend API

```mermaid
flowchart TB
    subgraph FastAPI[🚀 FastAPI Application]
        Main[main.py<br/>App + CORS]
        
        subgraph Routers[📍 API Routers]
            Search[search.py<br/>Product Search]
            Sales[sales.py<br/>Sales History]
            Insight[insight.py<br/>LLM Insights]
            Planner[planner.py<br/>Plan Execution]
            SQL[sql.py<br/>SQL Translation]
            Feedback[feedback.py<br/>User Feedback]
            Health[health.py<br/>Health Checks]
        end
        
        subgraph Core[🔧 Core Components]
            Models[models.py<br/>Pydantic Schemas]
            Config[config.py<br/>Settings]
        end
        
        subgraph Database[🗄️ Database Layer]
            DBConn[database.py<br/>DuckDB Connection]
        end
        
        subgraph LLM[🤖 LLM Layer]
            Provider[provider.py<br/>Provider Interface]
            Prompts[prompts.py<br/>Prompt Templates]
        end
    end
    
    Main --> Routers
    Routers --> Models
    Routers --> DBConn
    Insight --> Provider
    Provider --> Prompts
    
    style Main fill:#e1f5fe
    style Routers fill:#e8f5e8
    style Core fill:#fff3e0
    style Database fill:#fce4ec
    style LLM fill:#f3e5f5
```

### Component Diagram - Frontend Web App

```mermaid
flowchart TB
    subgraph React[⚛️ React Application]
        App[App.tsx<br/>Router + Layout]
        
        subgraph Pages[📄 Pages]
            SearchPage[SearchPage.tsx<br/>Product Search]
            ItemPage[ItemPage.tsx<br/>Product Details]
            FeedbackPage[FeedbackDashboard.tsx<br/>Analytics]
        end
        
        subgraph Components[🧩 Components]
            SearchBox[SearchBox.tsx<br/>Search Input]
            SalesChart[SalesChart.tsx<br/>Recharts Visualization]
            InsightCard[InsightCard.tsx<br/>AI Insights Display]
            PlanTrace[PlanTracePanel.tsx<br/>Execution Trace]
            Confidence[ConfidenceScore.tsx<br/>Trust Metrics]
            Reasoning[ReasoningTrace.tsx<br/>Step-by-step Audit]
            Suggestions[SuggestedActions.tsx<br/>Follow-up Actions]
            Feedback[FeedbackButtons.tsx<br/>Thumbs Up/Down]
        end
        
        subgraph Utils[🛠️ Utilities]
            APIClient[client.ts<br/>API Calls]
            Types[types.ts<br/>TypeScript Definitions]
            Hooks[usePlanExecutor.ts<br/>Real-time Updates]
        end
    end
    
    App --> Pages
    Pages --> Components
    Components --> Utils
    
    style App fill:#e1f5fe
    style Pages fill:#e8f5e8
    style Components fill:#fff3e0
    style Utils fill:#fce4ec
```

## Data Flow Architecture

```mermaid
flowchart LR
    subgraph Input[📥 Input Layer]
        Search[Product Search]
        Question[Natural Language Question]
    end
    
    subgraph Processing[⚙️ Processing Layer]
        SearchDB[Search Database]
        FetchSales[Fetch Sales Data]
        ComputeStats[Compute Statistics]
        LLMCall[LLM Generation]
        Validate[Accuracy Check]
        Confidence[Confidence Scoring]
    end
    
    subgraph Storage[💾 Storage Layer]
        Items[(Items Table)]
        Transactions[(Transactions Table)]
        DailySales[(Daily Sales View)]
    end
    
    subgraph Output[📤 Output Layer]
        Chart[Interactive Charts]
        Insights[Structured Insights]
        Actions[Suggested Actions]
        Trace[Reasoning Trace]
    end
    
    Search --> SearchDB
    SearchDB --> Items
    Question --> FetchSales
    FetchSales --> Transactions
    FetchSales --> DailySales
    FetchSales --> ComputeStats
    ComputeStats --> LLMCall
    LLMCall --> Validate
    Validate --> Confidence
    Confidence --> Insights
    Insights --> Actions
    Insights --> Trace
    FetchSales --> Chart
    
    style Input fill:#e3f2fd
    style Processing fill:#e8f5e8
    style Storage fill:#fff3e0
    style Output fill:#fce4ec
```

## LLM Provider Architecture

```mermaid
flowchart TB
    subgraph Request[📨 Request Flow]
        UserQ[User Question]
        Stats[Computed Statistics]
    end
    
    subgraph ProviderLayer[🤖 LLM Provider Layer]
        Interface[LLMProvider Interface]
        
        subgraph Providers[Provider Implementations]
            Ollama[OllamaProvider<br/>Local LLM]
            Hosted[HostedProvider<br/>OpenAI/Anthropic]
            Fallback[LocalFallbackProvider<br/>Rule-based]
            Composite[CompositeProvider<br/>Graceful Degradation]
        end
    end
    
    subgraph Features[✨ Features]
        Retry[Retry Logic<br/>2 attempts + backoff]
        Timeout[Hard Timeout<br/>8 seconds]
        JSON[JSON Parsing<br/>Markdown handling]
        Eval[Accuracy Check<br/>±2pp tolerance]
    end
    
    subgraph Response[📤 Response]
        Bullets[Business Insights]
        Action[Actionable Recommendation]
        Meta[Provider Metadata]
        Confidence[Multi-dimensional Trust]
    end
    
    UserQ --> Interface
    Stats --> Interface
    Interface --> Providers
    Providers --> Features
    Features --> Response
    
    Ollama -.->|Fallback| Fallback
    Hosted -.->|Fallback| Fallback
    Composite --> Hosted
    Composite --> Ollama
    Composite --> Fallback
    
    style Request fill:#e3f2fd
    style ProviderLayer fill:#f3e5f5
    style Features fill:#e8f5e8
    style Response fill:#fff3e0
```

## Technology Stack

### Backend
- **Framework**: FastAPI 0.104+ (Python 3.11+)
- **Database**: DuckDB (embedded analytics)
- **Validation**: Pydantic v2 (request/response contracts)
- **LLM Integration**: 
  - Ollama (local inference)
  - OpenAI/Anthropic APIs (optional)
  - Rule-based fallback (deterministic)

### Frontend
- **Framework**: React 18 + TypeScript
- **Styling**: Tailwind CSS 3.3+
- **Charts**: Recharts 2.10+ (D3-based)
- **Build**: Vite 5.0+ (fast dev server)
- **Routing**: React Router DOM 6.20+

### Data & Infrastructure
- **Database**: DuckDB (single-file, SQL-compliant)
- **Sample Data**: 50 products, 730 days, 3 categories
- **Deployment**: Docker Compose (development)
- **Development**: Make + PowerShell scripts

### Observability
- **Tracing**: Request trace IDs, step-by-step execution
- **Logging**: Structured logs with timing
- **Monitoring**: Health checks, provider status
- **Feedback**: User ratings with analytics dashboard

## Key Design Patterns

### 1. Provider Pattern (LLM Abstraction)
- **Interface**: `LLMProvider` abstract base class
- **Implementations**: Ollama, Hosted, Local Fallback, Composite
- **Benefits**: Pluggable providers, graceful degradation, consistent API

### 2. Repository Pattern (Data Access)
- **Connection**: Singleton DuckDB connection
- **Queries**: SQL-based with parameter binding
- **Views**: `daily_sales` aggregation view for performance

### 3. Request/Response Pattern (API Contracts)
- **Validation**: Pydantic models for all endpoints
- **Consistency**: Structured JSON responses
- **Error Handling**: HTTP status codes + detailed messages

### 4. Observer Pattern (Real-time Updates)
- **Plan Execution**: Background tasks with status polling
- **SSE Support**: Server-sent events for real-time updates
- **Fallback**: Polling mechanism when SSE unavailable

### 5. Strategy Pattern (Confidence Scoring)
- **Multi-dimensional**: Data quality, pattern strength, model certainty
- **Weighted**: Configurable weights for different dimensions
- **Extensible**: Easy to add new confidence factors

## Performance Characteristics

### Latency Targets
- **Product Search**: <200ms (DuckDB ILIKE queries)
- **Sales Chart**: <1.5s (730 data points, densified)
- **LLM Insights**: 
  - Local fallback: ~100-300ms
  - Ollama: ~2-5s (model dependent)
  - Hosted: ~1-3s (network dependent)
- **Hard Timeout**: 8s (prevents runaway costs)

### Scalability Considerations
- **Database**: DuckDB suitable for <10M rows
- **Concurrency**: FastAPI async support
- **Memory**: ~8GB recommended for 7B models
- **Storage**: <100MB for sample dataset

### Cost Optimization
- **Token Budget**: ~300-500 input, ~150-250 output tokens
- **Cost per Insight**: ~$0.001-0.003 (GPT-4o-mini)
- **Local First**: Ollama + fallback = $0 operational cost
- **Timeout Protection**: Prevents runaway API costs

## Security & Trust

### Data Security
- **Local First**: No external data transmission by default
- **API Keys**: Optional, environment-based configuration
- **SQL Safety**: Parameterized queries, no dynamic SQL
- **CORS**: Configured for local development

### Trust Mechanisms
- **Accuracy Validation**: Server-computed vs LLM-claimed metrics
- **Confidence Scoring**: Multi-dimensional trust assessment
- **Reasoning Traces**: Step-by-step audit trail
- **Provider Transparency**: Clear indication of which provider used
- **Human Feedback**: Thumbs up/down with analytics

### Error Handling
- **Graceful Degradation**: Multiple fallback layers
- **Timeout Protection**: Hard limits prevent hanging
- **Retry Logic**: Exponential backoff for transient failures
- **User Feedback**: Clear error messages with troubleshooting steps

## Deployment Architecture

### Development
```
Local Machine
├── API Server (localhost:8000)
├── Web Server (localhost:5173)  
├── DuckDB (./data/shopsight.db)
└── Ollama (localhost:11434) [optional]
```

### Production (Docker Compose)
```
Docker Network
├── shopsight-api (port 8000)
├── shopsight-web (port 5173)
├── Shared Volume (/app/data)
└── External Ollama [optional]
```

### Monitoring Stack
- **Health Endpoints**: `/healthz` with DB + LLM status
- **Metrics**: Request timing, provider usage, error rates
- **Logs**: Structured JSON logs with trace IDs
- **Feedback Analytics**: User satisfaction dashboard

This architecture demonstrates production-ready patterns for AI-powered analytics systems while maintaining simplicity and reviewability for prototype evaluation.
