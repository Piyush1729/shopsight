# ShopSight Architecture Decision Records (ADRs)

## Decision Summary

This document captures key architectural and design decisions made during ShopSight development, following the ADR (Architecture Decision Record) format. Each decision includes context, options considered, chosen solution, and rationale.

## ADR-001: Database Technology Selection

**Status**: ✅ Accepted  
**Date**: 2024-10-01  
**Deciders**: Development Team  

### Context
Need an embedded database for prototype that supports analytical queries, is easy to deploy, and can handle time-series data efficiently.

### Options Considered
1. **SQLite**: Lightweight, embedded, but limited analytical capabilities
2. **PostgreSQL**: Full-featured, but requires separate server setup
3. **DuckDB**: Embedded analytical database, optimized for OLAP queries
4. **In-memory data structures**: Fast but not persistent

### Decision
**Chosen**: DuckDB

### Rationale
- **Embedded**: Single file, no server setup required
- **Analytical**: Optimized for aggregation queries and time-series analysis
- **SQL Compliant**: Standard SQL syntax, easy migration path
- **Performance**: Fast analytical queries on medium datasets
- **Development Friendly**: Easy to version control and distribute

### Consequences
- **Positive**: Fast development, easy deployment, good query performance
- **Negative**: Limited to single-node, not suitable for high-concurrency production
- **Mitigation**: Document migration path to PostgreSQL for production scaling

---

## ADR-002: LLM Provider Architecture

**Status**: ✅ Accepted  
**Date**: 2024-10-02  
**Deciders**: Development Team  

### Context
Need flexible LLM integration that supports local inference (cost-free), hosted APIs (high quality), and graceful degradation for reliability.

### Options Considered
1. **Single Provider**: Use only OpenAI API
2. **Local Only**: Use only rule-based fallback
3. **Provider Pattern**: Abstract interface with multiple implementations
4. **Composite Pattern**: Automatic fallback chain

### Decision
**Chosen**: Provider Pattern with Composite fallback

### Rationale
- **Flexibility**: Support multiple LLM providers (Ollama, OpenAI, Anthropic)
- **Cost Control**: Local fallback prevents API costs during development
- **Reliability**: Graceful degradation when providers fail
- **Testability**: Easy to mock providers for testing
- **Future-Proof**: Easy to add new providers

### Implementation
```python
class LLMProvider(ABC):
    @abstractmethod
    async def summarize(self, stats: SummarizeStats, question: str) -> Dict[str, Any]:
        pass

class CompositeProvider(LLMProvider):
    async def summarize(self, stats, question):
        # Try hosted → ollama → local fallback
```

### Consequences
- **Positive**: Flexible, reliable, cost-controlled
- **Negative**: Added complexity, more code to maintain
- **Mitigation**: Comprehensive testing of fallback scenarios

---

## ADR-003: Frontend Framework Selection

**Status**: ✅ Accepted  
**Date**: 2024-10-03  
**Deciders**: Development Team  

### Context
Need modern frontend framework for interactive data visualization with charts, real-time updates, and responsive design.

### Options Considered
1. **Vanilla JavaScript**: Lightweight but high development overhead
2. **Vue.js**: Progressive framework, good for small projects
3. **React**: Large ecosystem, excellent for data visualization
4. **Svelte**: Compile-time optimization, smaller bundles

### Decision
**Chosen**: React 18 with TypeScript

### Rationale
- **Ecosystem**: Rich ecosystem for data visualization (Recharts, D3)
- **TypeScript**: Type safety for complex data structures
- **Developer Experience**: Excellent tooling and debugging
- **Community**: Large community, extensive documentation
- **Performance**: React 18 concurrent features for smooth UX

### Technology Stack
- **Build Tool**: Vite (fast dev server, HMR)
- **Styling**: Tailwind CSS (utility-first, consistent design)
- **Charts**: Recharts (React-native, composable API)
- **Routing**: React Router DOM (client-side routing)

### Consequences
- **Positive**: Fast development, rich ecosystem, type safety
- **Negative**: Larger bundle size than alternatives
- **Mitigation**: Code splitting, tree shaking, lazy loading

---

## ADR-004: API Design Pattern

**Status**: ✅ Accepted  
**Date**: 2024-10-04  
**Deciders**: Development Team  

### Context
Need consistent API design that supports validation, documentation, error handling, and future extensibility.

### Options Considered
1. **REST with Flask**: Simple but limited validation
2. **GraphQL**: Flexible queries but added complexity
3. **FastAPI**: Modern Python framework with automatic docs
4. **Django REST**: Full-featured but heavyweight for prototype

### Decision
**Chosen**: FastAPI with Pydantic validation

### Rationale
- **Automatic Documentation**: OpenAPI/Swagger docs generated automatically
- **Type Safety**: Pydantic models provide runtime validation
- **Performance**: Async support, fast request handling
- **Developer Experience**: Excellent error messages, IDE support
- **Standards Compliant**: OpenAPI 3.0, JSON Schema

### API Design Principles
```python
# Request/Response models
class InsightRequest(BaseModel):
    item_id: str
    window_days: int = Field(default=730, ge=1, le=1825)
    question: str = Field(default="", description="Natural language question")

# Consistent error responses
class ErrorResponse(BaseModel):
    error: str
    detail: str
    trace_id: str
```

### Consequences
- **Positive**: Self-documenting, type-safe, excellent DX
- **Negative**: Learning curve for team unfamiliar with FastAPI
- **Mitigation**: Comprehensive examples and documentation

---

## ADR-005: Real-time Updates Strategy

**Status**: ✅ Accepted  
**Date**: 2024-10-05  
**Deciders**: Development Team  

### Context
Need real-time updates for plan execution progress without complex infrastructure requirements.

### Options Considered
1. **WebSockets**: Full duplex, but requires connection management
2. **Server-Sent Events (SSE)**: Simple, but limited browser support
3. **Polling**: Simple, reliable, but higher latency
4. **Hybrid**: SSE with polling fallback

### Decision
**Chosen**: Polling with SSE preparation

### Rationale
- **Simplicity**: Polling is simple to implement and debug
- **Reliability**: Works in all environments, no connection issues
- **Performance**: Acceptable for prototype (1-second intervals)
- **Future Path**: Easy to upgrade to SSE when needed

### Implementation
```typescript
const startPolling = (traceId: string) => {
  const interval = setInterval(async () => {
    const plan = await getPlanStatus(traceId)
    setPlan(plan)
    
    if (allStepsComplete(plan)) {
      clearInterval(interval)
    }
  }, 1000)
}
```

### Consequences
- **Positive**: Simple, reliable, works everywhere
- **Negative**: Higher server load, slight latency
- **Mitigation**: Efficient polling intervals, automatic cleanup

---

## ADR-006: Data Validation Strategy

**Status**: ✅ Accepted  
**Date**: 2024-10-06  
**Deciders**: Development Team  

### Context
Need comprehensive data validation for user inputs, API responses, and LLM outputs to ensure system reliability.

### Options Considered
1. **Manual Validation**: Custom validation functions
2. **JSON Schema**: Standard validation, but verbose
3. **Pydantic**: Python-native, excellent error messages
4. **Zod**: TypeScript-first validation

### Decision
**Chosen**: Pydantic for backend, TypeScript interfaces for frontend

### Rationale
- **Type Safety**: Runtime validation matches static types
- **Error Messages**: Clear, actionable validation errors
- **Documentation**: Validation rules serve as documentation
- **Performance**: Fast validation with caching
- **Ecosystem**: Integrates well with FastAPI

### Validation Layers
```python
# Input validation
class InsightRequest(BaseModel):
    item_id: str = Field(regex=r'^ITEM-\d{4}$')
    window_days: int = Field(ge=1, le=1825)

# Output validation  
class InsightResponse(BaseModel):
    bullets: List[str] = Field(min_items=1, max_items=4)
    claimed_pct_change_vs_prior: float = Field(ge=-100, le=1000)
```

### Consequences
- **Positive**: Robust validation, clear errors, self-documenting
- **Negative**: Additional model definitions to maintain
- **Mitigation**: Code generation, shared schemas

---

## ADR-007: Error Handling Philosophy

**Status**: ✅ Accepted  
**Date**: 2024-10-07  
**Deciders**: Development Team  

### Context
Need consistent error handling that provides useful information for debugging while maintaining security and user experience.

### Options Considered
1. **Fail Fast**: Crash on any error
2. **Silent Failures**: Log errors but continue
3. **Graceful Degradation**: Fallback to simpler functionality
4. **User-Friendly Errors**: Translate technical errors to user language

### Decision
**Chosen**: Graceful degradation with detailed logging

### Rationale
- **User Experience**: System remains functional even with partial failures
- **Debugging**: Detailed logs for developers, simple messages for users
- **Reliability**: Multiple fallback layers prevent complete system failure
- **Security**: No sensitive information leaked in user-facing errors

### Error Handling Layers
```python
# 1. Provider-level fallback
try:
    result = await ollama_provider.summarize(stats)
except Exception:
    result = await local_fallback.summarize(stats)

# 2. Timeout protection
try:
    result = await asyncio.wait_for(llm_call(), timeout=8.0)
except asyncio.TimeoutError:
    result = await fallback_provider.summarize(stats)

# 3. User-friendly error messages
except Exception as e:
    logger.error(f"Insight generation failed: {e}", extra={"trace_id": trace_id})
    return {"error": "Unable to generate insight. Please try again."}
```

### Consequences
- **Positive**: Robust system, good user experience, debuggable
- **Negative**: More complex error handling code
- **Mitigation**: Comprehensive testing of error scenarios

---

## ADR-008: Observability and Trust Strategy

**Status**: ✅ Accepted  
**Date**: 2024-10-08  
**Deciders**: Development Team  

### Context
Need comprehensive observability for AI system to build trust, enable debugging, and demonstrate production readiness.

### Options Considered
1. **Basic Logging**: Simple log statements
2. **Metrics Only**: Quantitative measurements
3. **Comprehensive Observability**: Logs, metrics, traces, and trust indicators
4. **External APM**: Third-party monitoring service

### Decision
**Chosen**: Comprehensive observability with built-in trust mechanisms

### Rationale
- **Trust Building**: Users need to understand and trust AI decisions
- **Debugging**: Complex AI systems require detailed observability
- **Production Readiness**: Demonstrates enterprise-grade patterns
- **Self-Contained**: No external dependencies for prototype

### Observability Components
```python
# 1. Request tracing
trace_id = str(uuid.uuid4())[:8]
response.headers["X-Trace-Id"] = trace_id

# 2. Reasoning traces
reasoning_trace = [
    ReasoningStep(
        step_num=1,
        action="Data Retrieval",
        details="Fetched 730 daily sales records",
        duration_ms=45,
        confidence="high",
        status="success"
    )
]

# 3. Accuracy validation
eval_result = InsightEval(
    pct_match=abs(claimed_pct - computed_pct) <= 2.0,
    delta_pp=abs(claimed_pct - computed_pct),
    computed_pct=computed_pct,
    claimed_pct=claimed_pct
)

# 4. Multi-dimensional confidence
confidence_breakdown = ConfidenceBreakdown(
    overall=0.85,
    data_quality=ConfidenceDimension(score=0.9, explanation="..."),
    pattern_strength=ConfidenceDimension(score=0.8, explanation="..."),
    model_certainty=ConfidenceDimension(score=0.8, explanation="...")
)
```

### Consequences
- **Positive**: High trust, excellent debugging, production-ready patterns
- **Negative**: Additional complexity, more code to maintain
- **Mitigation**: Automated testing of observability features

---

## ADR-009: Prompt Engineering Approach

**Status**: ✅ Accepted  
**Date**: 2024-10-09  
**Deciders**: Development Team  

### Context
Need effective prompt engineering strategy that produces consistent, structured outputs while minimizing token usage and hallucination.

### Options Considered
1. **Simple Prompts**: Basic instructions, free-form output
2. **Few-Shot Learning**: Examples in prompts
3. **Structured Output**: JSON schema enforcement
4. **Chain of Thought**: Step-by-step reasoning

### Decision
**Chosen**: Structured output with compact data input

### Rationale
- **Consistency**: JSON schema ensures predictable output format
- **Token Efficiency**: Send compact statistics, not raw data
- **Validation**: Can validate LLM output against expected schema
- **Cost Control**: Minimize token usage for hosted providers

### Prompt Strategy
```python
def build_summarize_prompt(stats: SummarizeStats, question: str = "") -> str:
    return f"""Summarize sales for SKU = {stats['sku']} using provided statistics.

Return EXACTLY this JSON schema:
{{
  "bullets": ["...", "..."],
  "claimed_pct_change_vs_prior": 0.0,
  "reason_tags": ["trend", "spike", "seasonality"],
  "action": "one actionable recommendation"
}}

Facts (do not invent beyond these):
{json.dumps(stats, indent=2)}

Return only the JSON object."""
```

### Token Budget
- **Input**: ~300-500 tokens (compact stats only)
- **Output**: ~150-250 tokens (structured JSON)
- **Total**: ~450-750 tokens per insight (~$0.001-0.003 cost)

### Consequences
- **Positive**: Consistent output, cost-controlled, validatable
- **Negative**: Less creative/flexible than free-form prompts
- **Mitigation**: Allow question context to guide analysis focus

---

## ADR-010: Testing Strategy

**Status**: ✅ Accepted  
**Date**: 2024-10-10  
**Deciders**: Development Team  

### Context
Need comprehensive testing strategy that covers API endpoints, LLM integration, frontend components, and end-to-end workflows.

### Options Considered
1. **Unit Tests Only**: Fast but limited coverage
2. **Integration Tests Only**: Realistic but slow
3. **Pyramid Strategy**: Unit → Integration → E2E
4. **Contract Testing**: API contract validation

### Decision
**Chosen**: Testing pyramid with LLM provider mocking

### Rationale
- **Speed**: Unit tests provide fast feedback
- **Confidence**: Integration tests catch real issues
- **Reliability**: Mock LLM providers for consistent testing
- **Coverage**: Multiple test levels ensure comprehensive coverage

### Test Structure
```python
# Unit tests - Fast, isolated
def test_compute_pct_change():
    stats = {"current": {"units": 120}, "prior": {"units": 100}}
    assert _compute_pct_change(stats) == 20.0

# Integration tests - Real API calls
def test_insight_endpoint():
    response = client.post("/api/insight", json={"item_id": "ITEM-0001"})
    assert response.status_code == 200
    assert "bullets" in response.json()

# LLM provider tests - Mock external calls
@patch('httpx.AsyncClient.post')
def test_ollama_provider_fallback(mock_post):
    mock_post.side_effect = httpx.TimeoutException()
    # Should fall back to local provider
```

### Test Categories
- **Unit Tests**: 70% (functions, utilities, calculations)
- **Integration Tests**: 20% (API endpoints, database queries)
- **E2E Tests**: 10% (full user workflows, smoke tests)

### Consequences
- **Positive**: Fast feedback, high confidence, good coverage
- **Negative**: More test code to maintain
- **Mitigation**: Test utilities, shared fixtures, automated CI

---

## Future Decisions

### Pending Decisions

**ADR-011: Production Database Migration**
- **Context**: Need to migrate from DuckDB to production database
- **Options**: PostgreSQL, ClickHouse, BigQuery
- **Timeline**: When scaling beyond prototype

**ADR-012: Authentication Strategy**
- **Context**: Need user authentication for production deployment
- **Options**: JWT, OAuth2, SAML
- **Timeline**: Production readiness phase

**ADR-013: Caching Strategy**
- **Context**: Need caching for improved performance
- **Options**: Redis, in-memory, CDN
- **Timeline**: Performance optimization phase

### Decision Principles

1. **Prototype First**: Prioritize speed and reviewability over production features
2. **Migration Path**: Ensure decisions don't block future production deployment
3. **Cost Conscious**: Minimize operational costs during development
4. **Observability**: Always include monitoring and debugging capabilities
5. **User Experience**: Prioritize fast, reliable user interactions
6. **Trust Building**: Include mechanisms to validate and explain AI decisions

## Decision Impact Summary

| Decision | Impact on Development | Impact on Operations | Impact on Users |
|----------|----------------------|---------------------|-----------------|
| DuckDB | ✅ Fast development | ⚠️ Single-node limit | ✅ Fast queries |
| LLM Providers | ✅ Flexible integration | ✅ Cost controlled | ✅ Reliable insights |
| React + TypeScript | ✅ Rich ecosystem | ✅ Static builds | ✅ Responsive UI |
| FastAPI | ✅ Auto documentation | ✅ Easy deployment | ✅ Fast API |
| Polling Updates | ✅ Simple implementation | ✅ Reliable | ⚠️ Slight latency |
| Pydantic Validation | ✅ Type safety | ✅ Clear errors | ✅ Reliable system |
| Graceful Degradation | ⚠️ Complex error handling | ✅ High availability | ✅ Always functional |
| Comprehensive Observability | ⚠️ More code | ✅ Easy debugging | ✅ Trust building |
| Structured Prompts | ✅ Consistent output | ✅ Cost controlled | ✅ Reliable insights |
| Testing Pyramid | ⚠️ More test code | ✅ Confident deployments | ✅ Stable system |

These architectural decisions collectively create a system that balances prototype requirements (fast development, easy review) with production-ready patterns (observability, reliability, extensibility).
