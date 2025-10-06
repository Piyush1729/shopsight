"""Pydantic models for API request/response contracts."""
from pydantic import BaseModel, Field
from datetime import date
from typing import List


# Search models
class SearchResultItem(BaseModel):
    """Single item in search results."""

    item_id: str
    sku: str
    title: str
    category: str
    price: float


class SearchResponse(BaseModel):
    """Response for product search."""

    query: str
    results: List[SearchResultItem]
    count: int


# Sales models
class DailySalesPoint(BaseModel):
    """Single data point in sales time series."""

    date: date
    units: int
    revenue: float


class SalesResponse(BaseModel):
    """Response for sales history."""

    item_id: str
    title: str
    category: str
    sku: str
    price: float
    window_days: int
    data: List[DailySalesPoint]
    total_units: int
    total_revenue: float


# Confidence scoring models
class ConfidenceDimension(BaseModel):
    """A single dimension of confidence scoring."""
    
    score: float = Field(description="Score from 0.0 to 1.0", ge=0.0, le=1.0)
    explanation: str = Field(description="Explanation of how this score was calculated")
    factors: List[str] = Field(description="Key factors that influenced this score")


class ConfidenceBreakdown(BaseModel):
    """Multi-dimensional confidence breakdown."""
    
    overall: float = Field(description="Overall confidence score 0.0-1.0", ge=0.0, le=1.0)
    data_quality: ConfidenceDimension = Field(description="Data completeness and consistency")
    pattern_strength: ConfidenceDimension = Field(description="Clarity and reliability of detected patterns")
    model_certainty: ConfidenceDimension = Field(description="LLM output quality and accuracy")
    
    # Weights used for overall calculation
    weights: dict = Field(default={"data_quality": 0.4, "pattern_strength": 0.3, "model_certainty": 0.3})


# Reasoning trace models
class ReasoningStep(BaseModel):
    """A single step in the reasoning trace."""
    
    step_num: int = Field(description="Step number (1-based)")
    action: str = Field(description="What action was performed")
    details: str = Field(description="Detailed description with key numbers")
    duration_ms: int = Field(description="Step duration in milliseconds")
    confidence: str = Field(description="Step confidence: high, medium, low")
    status: str = Field(description="Step status: success, warning, error")
    data_summary: str | None = Field(default=None, description="Summary of data processed")


# Insight models
class InsightRequest(BaseModel):
    """Request body for generating insights."""

    item_id: str
    window_days: int = Field(default=730, ge=1, le=1825)
    question: str = Field(default="", description="Natural language question for context")


class InsightEval(BaseModel):
    """Evaluation of LLM claimed metrics vs computed."""
    
    pct_match: bool = Field(description="Whether claimed % is within tolerance")
    delta_pp: float = Field(description="Difference in percentage points")
    computed_pct: float = Field(description="Actual computed % change")
    claimed_pct: float = Field(description="LLM claimed % change")


class InsightMeta(BaseModel):
    """Metadata about insight generation."""
    
    provider: str = Field(description="Provider used: ollama, local-fallback, etc.")
    model: str = Field(description="Model name or identifier")
    duration_ms: int = Field(description="Generation time in milliseconds")
    trace_id: str = Field(description="Request trace ID for debugging")


class InsightResponse(BaseModel):
    """Response containing LLM-generated insight."""

    item_id: str
    window_days: int
    insight: str = Field(description="Legacy text format for backwards compatibility")
    
    # New structured JSON fields
    bullets: List[str] = Field(default_factory=list, description="2-4 business insights")
    claimed_pct_change_vs_prior: float = Field(default=0.0, description="LLM claimed % change")
    reason_tags: List[str] = Field(default_factory=list, description="Reason tags")
    action: str = Field(default="", description="Actionable recommendation")
    
    # Reasoning trace
    reasoning_trace: List[ReasoningStep] = Field(default_factory=list, description="Step-by-step reasoning trace")
    
    # Confidence scoring
    confidence_breakdown: ConfidenceBreakdown | None = Field(default=None, description="Multi-dimensional confidence analysis")
    
    # Evaluation and metadata
    eval: InsightEval | None = Field(default=None, description="Eval check results")
    meta: InsightMeta = Field(description="Provider metadata")
    
    # Legacy fields
    confidence: str = Field(
        default="medium",
        description="Confidence level: high, medium, low, or mock"
    )
    model: str = Field(default="unknown", description="LLM model used or 'local-fallback'")


# Planner models
class PlanStepTrace(BaseModel):
    """Trace information for a plan step."""
    
    start_time: str | None = Field(default=None, description="Step start time (ISO format)")
    end_time: str | None = Field(default=None, description="Step end time (ISO format)")
    duration_ms: int | None = Field(default=None, description="Step duration in milliseconds")
    args_summary: str | None = Field(default=None, description="Summary of step arguments")
    output_summary: str | None = Field(default=None, description="Summary of step output")
    error: str | None = Field(default=None, description="Error message if step failed")


class PlanStep(BaseModel):
    """A single step in an execution plan."""
    
    id: str = Field(description="Unique step identifier")
    name: str = Field(description="Step name (e.g., 'query_sales', 'compare_periods')")
    description: str = Field(description="Human-readable step description")
    status: str = Field(description="Step status: pending, in_progress, completed, failed")
    trace: PlanStepTrace | None = Field(default=None, description="Step execution trace")


class Plan(BaseModel):
    """Execution plan for a natural language question."""
    
    id: str = Field(description="Unique plan identifier")
    question: str = Field(description="Original natural language question")
    flow_type: str = Field(description="Plan flow type: analysis or forecast")
    steps: list[PlanStep] = Field(description="List of execution steps")
    created_at: str = Field(description="Plan creation timestamp (ISO format)")
    trace_id: str = Field(description="Plan trace ID for debugging")


class PlannerRequest(BaseModel):
    """Request for generating an execution plan."""
    
    question: str = Field(description="Natural language question to plan for")
    item_id: str = Field(description="Product item ID to analyze")


class PlannerResponse(BaseModel):
    """Response containing the execution plan."""
    
    plan: Plan = Field(description="Generated execution plan")


# Operations models
class OpEntry(BaseModel):
    """Single operation entry."""
    
    id: str = Field(description="Operation ID (usually trace_id)")
    tool: str = Field(description="Tool/operation name")
    provider: str | None = Field(default=None, description="LLM provider used")
    model: str | None = Field(default=None, description="Model name used")
    duration_ms: int = Field(description="Operation duration in milliseconds")
    ts: str = Field(description="Timestamp (ISO format)")


class OpsResponse(BaseModel):
    """Response for recent operations."""
    
    operations: List[OpEntry] = Field(description="List of recent operations")
    count: int = Field(description="Number of operations returned")


# Suggested Actions models
class SuggestedAction(BaseModel):
    """A suggested follow-up action."""
    
    text: str = Field(description="Suggested question or action text")
    type: str = Field(description="Action type: analysis, forecast, compare, explore")
    estimated_time: str = Field(description="Estimated time to complete (e.g., '~30s')")
    icon: str = Field(description="Emoji icon for the action")


class SuggestionsRequest(BaseModel):
    """Request for generating suggested next actions."""
    
    insight: dict = Field(description="Current insight data")
    item_id: str = Field(description="Product item ID")
    context: dict | None = Field(default=None, description="Additional context")


class SuggestionsResponse(BaseModel):
    """Response containing suggested next actions."""
    
    suggestions: List[SuggestedAction] = Field(description="List of suggested actions")
    count: int = Field(description="Number of suggestions")


# SQL Translation models
class SqlTranslateRequest(BaseModel):
    """Request for natural language to SQL translation."""
    
    question: str = Field(description="Natural language question about the data")
    schema: dict | None = Field(default=None, description="Optional database schema context")


class SqlTranslateResponse(BaseModel):
    """Response for SQL translation."""
    
    sql: str = Field(description="Generated SQL query")
    explanation: str = Field(description="Plain English explanation of the query")
    confidence: float = Field(description="Confidence score 0.0-1.0")
    is_safe: bool = Field(description="Whether the query is safe to execute")
    warning: str | None = Field(default=None, description="Warning message if query is unsafe")


class SqlExecuteRequest(BaseModel):
    """Request to execute a SQL query."""
    
    sql: str = Field(description="SQL query to execute")


class SqlExecuteResponse(BaseModel):
    """Response from SQL query execution."""
    
    columns: List[str] = Field(description="Column names")
    rows: List[List] = Field(description="Query result rows")
    row_count: int = Field(description="Number of rows returned")
    execution_time_ms: int = Field(description="Query execution time in milliseconds")
    error: str | None = Field(default=None, description="Error message if query failed")


# Feedback models
class FeedbackRequest(BaseModel):
    """Request to submit feedback on an insight."""
    
    trace_id: str = Field(description="Trace ID of the insight being rated")
    helpful: bool = Field(description="True for thumbs up, False for thumbs down")
    reason: str | None = Field(default=None, description="Reason for negative feedback")
    comment: str | None = Field(default=None, description="Optional free text comment")


class FeedbackEntry(BaseModel):
    """A stored feedback entry."""
    
    id: str = Field(description="Unique feedback ID")
    trace_id: str = Field(description="Trace ID of the insight")
    helpful: bool = Field(description="True for thumbs up, False for thumbs down")
    reason: str | None = Field(default=None, description="Reason for negative feedback")
    comment: str | None = Field(default=None, description="Free text comment")
    timestamp: str = Field(description="ISO timestamp when feedback was submitted")
    
    # Context for analysis
    question: str | None = Field(default=None, description="Original question asked")
    flow_type: str | None = Field(default=None, description="analysis or forecast")
    provider: str | None = Field(default=None, description="LLM provider used")
    confidence_score: float | None = Field(default=None, description="Overall confidence score")
    accuracy_delta_pp: float | None = Field(default=None, description="Accuracy delta in percentage points")


class FeedbackResponse(BaseModel):
    """Response after submitting feedback."""
    
    success: bool = Field(description="Whether feedback was stored successfully")
    message: str = Field(description="Success or error message")


class FeedbackAnalytics(BaseModel):
    """Analytics summary of feedback data."""
    
    total_feedback: int = Field(description="Total number of feedback entries")
    helpful_rate: float = Field(description="Percentage of helpful feedback (0.0-1.0)")
    
    # Breakdown by category
    by_flow_type: dict = Field(description="Helpfulness rate by flow type")
    by_provider: dict = Field(description="Helpfulness rate by provider")
    
    # Common issues
    top_negative_reasons: List[dict] = Field(description="Most common negative feedback reasons")
    recent_comments: List[dict] = Field(description="Recent negative feedback with comments")
    
    # Trends
    trend_data: List[dict] = Field(description="Helpfulness trend over time")


# Health models
class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    database: str
    llm_provider: str
