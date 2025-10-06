# ShopSight Agent Design

## Agent Architecture Overview

ShopSight implements a multi-layered agent system that orchestrates data retrieval, analysis, and insight generation with comprehensive observability and trust mechanisms. The system uses a plan-execute-validate pattern with real-time tracing.

## Agent Orchestration Flow

```mermaid
sequenceDiagram
    participant U as User
    participant UI as Web UI
    participant API as FastAPI
    participant P as Planner
    participant E as Executor
    participant LLM as LLM Provider
    participant DB as DuckDB
    participant V as Validator

    U->>UI: Ask question: "Why did sales dip?"
    UI->>API: POST /api/insight/execute-plan
    API->>P: Create execution plan
    P->>P: Determine flow type (analysis vs forecast)
    P-->>API: Return plan with steps
    
    loop For each step
        API->>E: Execute step
        E->>DB: Query sales data
        DB-->>E: Return data
        E->>E: Compute statistics
        E->>LLM: Generate insights
        LLM-->>E: Return structured JSON
        E->>V: Validate accuracy
        V-->>E: Accuracy check results
        E-->>API: Step completed with trace
    end
    
    API-->>UI: Final insight with metadata
    UI-->>U: Display insight + confidence + trace
```

## Agent Components

### 1. Plan Generator (`planner.py`)

**Purpose**: Converts natural language questions into structured execution plans.

**Flow Detection Logic**:
```python
def _create_plan(question: str, item_id: str, trace_id: str) -> Plan:
    question_lower = question.lower()
    
    # Forecast flow keywords
    is_forecast_flow = any(keyword in question_lower for keyword in [
        'forecast', 'predict', 'next', 'future', 'will', 'expect', 'projection'
    ])
    
    flow_type = 'forecast' if is_forecast_flow else 'analysis'
```

**Plan Types**:

1. **Analysis Flow** (Historical):
   - `query_sales`: Fetch historical data
   - `compare_periods`: Current vs prior comparison
   - `summarize_insight`: Generate analysis

2. **Forecast Flow** (Predictive):
   - `query_sales`: Fetch historical data  
   - `baseline_forecast`: Generate predictions
   - `summarize_insight`: Generate forecast insights

**Step Structure**:
```json
{
  "id": "plan_1728234567_abc123_step_1",
  "name": "query_sales",
  "description": "Fetch historical sales data for the product",
  "status": "pending",
  "trace": {
    "args_summary": "item_id=ITEM-0001, window_days=730",
    "start_time": null,
    "end_time": null,
    "duration_ms": null,
    "output_summary": null,
    "error": null
  }
}
```

### 2. Step Executor (`insight.py`)

**Purpose**: Executes individual plan steps with instrumentation and error handling.

**Execution Pattern**:
```python
async def execute_plan(request: PlannerRequest) -> InsightResponse:
    trace_id = str(uuid.uuid4())[:8]
    plan = _create_plan(request.question, request.item_id, trace_id)
    
    step_results = {}
    for step in plan.steps:
        step_start = time.time()
        step.trace.start_time = datetime.now().isoformat()
        step.status = "in_progress"
        
        try:
            if step.name == "query_sales":
                result = await _execute_query_sales(request.item_id, 730)
                step_results["sales_data"] = result
                
            elif step.name == "compare_periods":
                result = _execute_compare_periods(step_results["sales_data"])
                step_results["comparison"] = result
                
            # ... other steps
            
            step.status = "completed"
            step.trace.duration_ms = int((time.time() - step_start) * 1000)
            
        except Exception as e:
            step.status = "failed"
            step.trace.error = str(e)
```

**Step Implementations**:

1. **query_sales**: Raw data retrieval from DuckDB
2. **compare_periods**: Statistical comparison logic
3. **baseline_forecast**: Simple moving average prediction
4. **summarize_insight**: LLM-powered insight generation

### 3. LLM Provider System (`provider.py`)

**Purpose**: Abstracts LLM interactions with fallback mechanisms and structured output.

**Provider Hierarchy**:
```mermaid
classDiagram
    class LLMProvider {
        <<abstract>>
        +summarize(stats, question) Dict
        +generate_sql(prompt, question) Dict
        +provider_name() str
        +model_name() str
    }
    
    class OllamaProvider {
        +model: str
        +base_url: str
        +timeout: int
        +max_retries: int
        +summarize(stats, question)
        +_call_ollama(prompt)
        +_parse_json_response(text)
        +_exponential_backoff(attempt)
    }
    
    class HostedProvider {
        +provider_type: str
        +client: AsyncClient
        +summarize(stats, question)
        +_parse_json_response(content)
    }
    
    class LocalFallbackProvider {
        +summarize(stats, question)
        +generate_sql(prompt, question)
    }
    
    class CompositeProvider {
        +hosted_provider: HostedProvider
        +ollama: OllamaProvider
        +fallback: LocalFallbackProvider
        +summarize(stats, question)
    }
    
    LLMProvider <|-- OllamaProvider
    LLMProvider <|-- HostedProvider
    LLMProvider <|-- LocalFallbackProvider
    LLMProvider <|-- CompositeProvider
    
    CompositeProvider --> HostedProvider
    CompositeProvider --> OllamaProvider
    CompositeProvider --> LocalFallbackProvider
```

**Retry Logic (Ollama)**:
```python
async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
    for attempt in range(1, self.max_retries + 2):  # Initial + retries
        try:
            response = await self._call_ollama(prompt)
            result = self._parse_json_response(response)
            
            if result:
                return result
                
            # Non-JSON response: retry with stricter instruction
            if attempt < self.max_retries + 1:
                prompt = prompt + "\n\nIMPORTANT: Return ONLY the JSON object..."
                
        except httpx.TimeoutException as e:
            if attempt < self.max_retries + 1:
                await self._exponential_backoff(attempt)
            else:
                raise e
```

### 4. Statistics Computer (`insight.py`)

**Purpose**: Converts raw sales data into compact statistics for LLM consumption.

**Data Processing Pipeline**:
```mermaid
flowchart LR
    Raw[Raw Sales Data<br/>730 daily records] --> Split[Period Split<br/>Current vs Prior]
    Split --> Aggregate[Window Aggregation<br/>Units, Revenue, Dates]
    Aggregate --> Weekly[Weekly Buckets<br/>ISO week format]
    Weekly --> Spikes[Spike Detection<br/>Day-over-day deltas]
    Spikes --> Compact[Compact Stats<br/>~50 numbers max]
    
    style Raw fill:#e3f2fd
    style Compact fill:#e8f5e8
```

**Statistics Structure**:
```python
class SummarizeStats(TypedDict):
    sku: str
    window_days: int
    current: WindowStats      # Recent period aggregation
    prior: WindowStats        # Prior period aggregation  
    weekly: List[WeeklyStats] # Weekly trend buckets
    spikes: List[SpikeEvent]  # Top-3 anomalies

class WindowStats(TypedDict):
    start: str    # Start date
    end: str      # End date
    units: int    # Total units sold
    revenue: float # Total revenue

class SpikeEvent(TypedDict):
    date: str         # YYYY-MM-DD
    delta_units: int  # Change from previous day
    note: str         # "spike" or "dip"
```

**Spike Detection Algorithm**:
```python
def _detect_spikes(data: list, top_n: int = 3) -> list[SpikeEvent]:
    deltas = []
    for i in range(1, len(data)):
        prev_units = data[i-1][1]
        curr_units = data[i][1]
        delta = curr_units - prev_units
        
        if abs(delta) > 5:  # Only track meaningful changes
            deltas.append({
                "date": str(data[i][0]),
                "delta_units": int(delta),
                "note": "spike" if delta > 0 else "dip"
            })
    
    # Sort by absolute magnitude and take top N
    deltas.sort(key=lambda x: abs(x["delta_units"]), reverse=True)
    return deltas[:top_n]
```

## Prompt Engineering

### Insight Generation Prompt

**Template Structure** (`prompts.py`):
```python
def build_summarize_prompt(stats: SummarizeStats, question: str = "") -> str:
    question_context = ""
    if question.strip():
        question_context = f"""
User Question: "{question.strip()}"
Focus your analysis on answering this specific question while providing general insights."""
    
    user_prompt = f"""Summarize the sales for SKU = {stats['sku']} over the last {stats['window_days']} days using the provided statistics.{question_context}

Return EXACTLY this JSON schema (no markdown, no prose):
{{
  "bullets": ["...", "..."],
  "claimed_pct_change_vs_prior": 0.0,
  "reason_tags": ["trend|seasonality|spike|promo|price|supply|unknown"],
  "action": "one actionable recommendation"
}}

Rules:
- bullets: 2-4 business insights (trend %, spikes, seasonality)
- claimed_pct_change_vs_prior: percent change in units vs prior period
- reason_tags: 1-3 tags explaining the pattern
- action: one specific, actionable recommendation

Facts (do not invent beyond these):
{json.dumps(stats, indent=2)}

Return only the JSON object."""
```

**Key Prompt Features**:
- **Structured Output**: Enforces JSON schema compliance
- **Fact Grounding**: Only provided statistics, no hallucination
- **Context Injection**: User question influences analysis focus
- **Token Efficiency**: Compact stats (~300-500 tokens vs raw data)
- **Retry Handling**: Stricter instructions on non-JSON responses

### Example Prompt/Response

**Input Stats**:
```json
{
  "sku": "SKU12345",
  "window_days": 730,
  "current": {"start": "2024-04-01", "end": "2024-10-01", "units": 1250, "revenue": 62500.0},
  "prior": {"start": "2023-10-01", "end": "2024-04-01", "units": 1100, "revenue": 55000.0},
  "weekly": [
    {"week": "2024-39", "units": 45, "revenue": 2250.0},
    {"week": "2024-40", "units": 52, "revenue": 2600.0}
  ],
  "spikes": [
    {"date": "2024-09-15", "delta_units": 25, "note": "spike"},
    {"date": "2024-08-03", "delta_units": -18, "note": "dip"}
  ]
}
```

**Expected Response**:
```json
{
  "bullets": [
    "Sales increased 13.6% in recent 365 days vs prior period (1,250 vs 1,100 units)",
    "Notable spike on 2024-09-15: 25 units above normal daily average",
    "Revenue grew proportionally to $62,500 total, maintaining consistent pricing",
    "Recent weeks show stable performance around 45-52 units weekly"
  ],
  "claimed_pct_change_vs_prior": 13.6,
  "reason_tags": ["trend", "spike"],
  "action": "Investigate cause of September 15th spike to potentially replicate success"
}
```

## Validation & Trust Mechanisms

### 1. Accuracy Validation

**Server-Side Computation**:
```python
def _compute_pct_change(stats: SummarizeStats) -> float:
    prior_units = stats["prior"]["units"]
    current_units = stats["current"]["units"]
    
    if prior_units == 0:
        return 0.0
    
    return ((current_units - prior_units) / prior_units) * 100

# Validation
claimed_pct = result.get("claimed_pct_change_vs_prior", 0.0)
computed_pct = _compute_pct_change(stats)
delta_pp = abs(claimed_pct - computed_pct)
pct_match = delta_pp <= 2.0  # ±2 percentage point tolerance
```

**Evaluation Response**:
```json
{
  "eval": {
    "pct_match": true,
    "delta_pp": 0.3,
    "computed_pct": 13.6,
    "claimed_pct": 13.3
  }
}
```

### 2. Multi-Dimensional Confidence Scoring

**Confidence Dimensions**:
```python
class ConfidenceBreakdown(BaseModel):
    overall: float = Field(ge=0.0, le=1.0)
    data_quality: ConfidenceDimension     # 40% weight
    pattern_strength: ConfidenceDimension # 30% weight  
    model_certainty: ConfidenceDimension  # 30% weight
    weights: dict = {"data_quality": 0.4, "pattern_strength": 0.3, "model_certainty": 0.3}
```

**Scoring Algorithm**:
```python
def _calculate_confidence_breakdown(...) -> ConfidenceBreakdown:
    # Data Quality (0.0-1.0)
    data_score = 0.7  # Base score
    completeness = actual_days / expected_days
    if completeness >= 0.95:
        data_score += 0.2
    
    # Pattern Strength (0.0-1.0)  
    pattern_score = 0.6  # Base score
    pct_change = abs((current_units - prior_units) / prior_units * 100)
    if pct_change >= 20:
        pattern_score += 0.3  # Strong trend
    
    # Model Certainty (0.0-1.0)
    model_score = 0.5  # Base score
    if eval_result.pct_match:
        model_score += 0.4  # Accurate prediction
    
    # Weighted overall
    overall = (data_score * 0.4 + pattern_score * 0.3 + model_score * 0.3)
    
    return ConfidenceBreakdown(overall=overall, ...)
```

### 3. Reasoning Trace

**Step-by-Step Audit Trail**:
```python
class ReasoningStep(BaseModel):
    step_num: int
    action: str           # What was performed
    details: str          # Detailed description with numbers
    duration_ms: int      # Step timing
    confidence: str       # high, medium, low
    status: str          # success, warning, error
    data_summary: str    # Summary of data processed
```

**Example Reasoning Trace**:
```json
{
  "reasoning_trace": [
    {
      "step_num": 1,
      "action": "Data Retrieval",
      "details": "Fetched 730 daily sales records for ITEM-0001",
      "duration_ms": 45,
      "confidence": "high",
      "status": "success",
      "data_summary": "Date range: 2023-10-01 to 2024-10-01"
    },
    {
      "step_num": 2,
      "action": "Period Split", 
      "details": "Divided 730 days into two 365-day periods",
      "duration_ms": 12,
      "confidence": "high",
      "status": "success",
      "data_summary": "Prior period: 1,100 units, Current period: 1,250 units"
    },
    {
      "step_num": 3,
      "action": "Trend Calculation",
      "details": "Computed % change: +13.6% using formula: (current-prior)/prior * 100",
      "duration_ms": 8,
      "confidence": "high", 
      "status": "success",
      "data_summary": "Formula: (1,250 - 1,100) / 1,100 * 100 = +13.6%"
    },
    {
      "step_num": 4,
      "action": "LLM Generation",
      "details": "Generated insight using ollama (qwen2.5:7b-instruct)",
      "duration_ms": 2341,
      "confidence": "high",
      "status": "success", 
      "data_summary": "Generated 4 bullets, timeout=no"
    },
    {
      "step_num": 5,
      "action": "Accuracy Evaluation",
      "details": "Verified LLM claimed 13.3% vs computed 13.6% (Δ0.3pp)",
      "duration_ms": 5,
      "confidence": "high",
      "status": "success",
      "data_summary": "Match: ✅, Tolerance: ±2.0pp, Actual delta: 0.3pp"
    }
  ]
}
```

## Error Handling & Resilience

### 1. Timeout Protection

**Hard Timeout Implementation**:
```python
async def generate_insight(request: InsightRequest) -> InsightResponse:
    try:
        # Hard timeout of 8 seconds for LLM calls
        result = await asyncio.wait_for(
            provider.summarize(stats, request.question),
            timeout=8.0
        )
    except asyncio.TimeoutError:
        logger.warning(f"LLM timed out after 8s, using fallback")
        result = await fallback_provider.summarize(stats, request.question)
        # Add timeout banner to response
        legacy_insight = "⏱️ LLM timed out; showing local summary.\n\n" + legacy_insight
```

### 2. Graceful Degradation

**Provider Fallback Chain**:
1. **Primary**: Ollama (local LLM)
2. **Secondary**: Hosted (OpenAI/Anthropic)  
3. **Tertiary**: Local Fallback (rule-based)

**Composite Provider Logic**:
```python
async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
    # Try hosted provider first
    if self.hosted_provider:
        try:
            result = await self.hosted_provider.summarize(stats, question)
            self.active_provider = self.hosted_provider
            return result
        except Exception as e:
            logger.warning(f"Hosted provider failed, falling back to local")
    
    # Fall back to local provider
    result = await self.fallback.summarize(stats, question)
    self.active_provider = self.fallback
    return result
```

### 3. Retry Logic

**Exponential Backoff**:
```python
async def _exponential_backoff(self, attempt: int):
    wait_time = min(2 ** attempt, 8)  # Cap at 8 seconds
    logger.info(f"Backing off for {wait_time}s before retry")
    time.sleep(wait_time)
```

## Real-Time Updates

### 1. Plan Execution Polling

**Frontend Hook** (`usePlanExecutor.ts`):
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
        
        // Stop polling when all steps complete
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
    }, 1000) // Poll every second
  }
  
  return { plan, isPolling, startPolling, stopPolling }
}
```

### 2. Server-Sent Events (SSE)

**Event Stream** (`planner.py`):
```python
async def _event_generator(trace_id: str):
    yield f"event: started\ndata: {json.dumps({'traceId': trace_id})}\n\n"
    
    while elapsed < max_wait:
        if trace_id in _plan_store:
            plan = _plan_store[trace_id]
            
            for idx, step in enumerate(plan.steps):
                step_data = {
                    "traceId": trace_id,
                    "index": idx,
                    "name": step.name,
                    "status": step.status,
                    "duration_ms": step.trace.duration_ms
                }
                yield f"event: step\ndata: {json.dumps(step_data)}\n\n"
```

## Suggested Actions System

### Context-Aware Recommendations

**Suggestion Generation Logic**:
```python
def _generate_contextual_suggestions(
    bullets: list,
    reason_tags: list, 
    pct_change: float,
    item_id: str
) -> list[SuggestedAction]:
    suggestions = []
    
    # Trend-based suggestions
    if abs(pct_change) > 5:
        if pct_change > 0:
            suggestions.append(SuggestedAction(
                text="What caused this sales increase?",
                type="analysis",
                estimated_time="~45s",
                icon="🔍"
            ))
        else:
            suggestions.append(SuggestedAction(
                text="Why are sales declining?", 
                type="analysis",
                estimated_time="~45s",
                icon="📉"
            ))
    
    # Always include forecast option
    if not any(s.type == "forecast" for s in suggestions):
        suggestions.append(SuggestedAction(
            text="Predict next week's sales",
            type="forecast", 
            estimated_time="~30s",
            icon="🔮"
        ))
    
    return suggestions[:4]  # Limit to 4 suggestions
```

This agent design demonstrates production-ready patterns for AI orchestration with comprehensive observability, trust mechanisms, and graceful error handling while maintaining simplicity for prototype evaluation.
