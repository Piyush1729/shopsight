"""LLM prompt templates and builders."""
from typing import TypedDict, List
from datetime import date


class WindowStats(TypedDict):
    """Stats for a time window."""
    start: str
    end: str
    units: int
    revenue: float


class WeeklyStats(TypedDict):
    """Weekly aggregated stats."""
    week: str  # YYYY-WW format
    units: int
    revenue: float


class SpikeEvent(TypedDict):
    """Notable spike or dip in sales."""
    date: str  # YYYY-MM-DD
    delta_units: int  # Positive for spike, negative for dip
    note: str


class SummarizeStats(TypedDict):
    """Compact statistics for LLM summarization."""
    sku: str
    window_days: int
    current: WindowStats
    prior: WindowStats
    weekly: List[WeeklyStats]
    spikes: List[SpikeEvent]


SYSTEM_MESSAGE = """You are ShopSight's retail analytics copilot. Be concise, factual, and output ONLY valid JSON."""


def build_summarize_prompt(stats: SummarizeStats, question: str = "") -> str:
    """
    Build a prompt for summarizing sales data into structured JSON.
    
    Args:
        stats: Compact statistics about the item's sales
        question: Natural language question for context
        
    Returns:
        Complete prompt string (system + user messages combined)
    """
    import json
    
    # Add question context if provided
    question_context = ""
    if question.strip():
        question_context = f"\n\nUser Question: \"{question.strip()}\"\nFocus your analysis on answering this specific question while providing general insights."
    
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
- claimed_pct_change_vs_prior: percent change in units vs prior period (negative for decline)
- reason_tags: 1-3 tags explaining the pattern
- action: one specific, actionable recommendation

Facts (do not invent beyond these):
{json.dumps(stats, indent=2)}

Return only the JSON object."""

    # Combine system and user prompts
    return f"{SYSTEM_MESSAGE}\n\n{user_prompt}"


# Legacy prompt template (kept for backwards compatibility)
INSIGHT_PROMPT_TEMPLATE = """
You are a retail analytics expert. Analyze the following sales data and provide actionable insights.

Product: {item_title}
Category: {category}
Time Window: {window_days} days

Sales Data (date, units, revenue):
{sales_data}

Provide a concise analysis covering:
1. Overall sales trend (growing, declining, stable)
2. Notable patterns or anomalies
3. Seasonality if detectable
4. Actionable recommendations

Keep your response under 150 words.
""".strip()


TREND_ANALYSIS_PROMPT = """
Analyze the following time series data and identify trends.

Data points: {data_points}

Identify:
- Direction (up, down, flat)
- Strength (strong, moderate, weak)
- Confidence level
""".strip()