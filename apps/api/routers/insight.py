"""LLM insight generation endpoint with stats computation and eval."""
import logging
import time
import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException
from models import InsightRequest, InsightResponse, InsightEval, InsightMeta, PlannerRequest, ReasoningStep, ConfidenceBreakdown, ConfidenceDimension, SuggestionsRequest, SuggestionsResponse, SuggestedAction
from llm.provider import get_llm_provider
from llm.prompts import SummarizeStats, WindowStats, WeeklyStats, SpikeEvent
from db.database import get_connection

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/insight", response_model=InsightResponse)
async def generate_insight(request: InsightRequest) -> InsightResponse:
    """
    Generate LLM insight for product sales trends with eval.
    
    Process:
    1. Fetch daily sales data
    2. Compute compact stats (current, prior, weekly, spikes)
    3. Call LLM provider (with fallback)
    4. Evaluate claimed % vs computed %
    5. Return structured JSON with metadata
    """
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    logger.info(f"[{trace_id}] Insight request: item_id={request.item_id}, window_days={request.window_days}")
    
    conn = get_connection()

    # Verify item exists
    item = conn.execute(
        "SELECT item_id, title, category, sku FROM items WHERE item_id = $1",
        [request.item_id],
    ).fetchone()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    item_id, item_title, item_category, item_sku = item

    # Fetch sales data
    query = f"""
        SELECT date, units, revenue
        FROM daily_sales
        WHERE item_id = $1
          AND date >= CURRENT_DATE - INTERVAL '{request.window_days} days'
        ORDER BY date ASC
    """
    sales_data = conn.execute(query, [request.item_id]).fetchall()

    if not sales_data:
        # Return empty state for items with no sales
        logger.warning(f"[{trace_id}] No sales data found for item {request.item_id}")
        return InsightResponse(
            item_id=request.item_id,
            window_days=request.window_days,
            insight="No sales data available in the specified window.",
            bullets=["No sales activity recorded in the specified period"],
            action="Consider investigating why this product has no sales data",
            reason_tags=["unknown"],
            meta=InsightMeta(
                provider="none",
                model="none",
                duration_ms=int((time.time() - start_time) * 1000),
                trace_id=trace_id
            )
        )

    # Initialize reasoning trace
    reasoning_trace = []
    
    # Step 1: Data Retrieval
    step_start = time.time()
    reasoning_trace.append(ReasoningStep(
        step_num=1,
        action="Data Retrieval",
        details=f"Fetched {len(sales_data)} daily sales records for {item_id}",
        duration_ms=0,  # Will be updated
        confidence="high",
        status="success",
        data_summary=f"Date range: {sales_data[0][0] if sales_data else 'N/A'} to {sales_data[-1][0] if sales_data else 'N/A'}"
    ))
    
    # Compute compact statistics
    stats_start = time.time()
    stats = _compute_stats(
        sku=item_sku,
        sales_data=sales_data,
        window_days=request.window_days
    )
    
    # Update step 1 duration
    reasoning_trace[0].duration_ms = int((stats_start - step_start) * 1000)
    
    # Step 2: Period Split & Analysis
    step2_start = time.time()
    current_units = stats['current']['units']
    prior_units = stats['prior']['units']
    
    reasoning_trace.append(ReasoningStep(
        step_num=2,
        action="Period Split",
        details=f"Divided {request.window_days} days into two {request.window_days//2}-day periods",
        duration_ms=int((time.time() - step2_start) * 1000),
        confidence="high",
        status="success",
        data_summary=f"Prior period: {prior_units:,} units, Current period: {current_units:,} units"
    ))
    
    logger.info(f"[{trace_id}] Computed stats: current={current_units} units, prior={prior_units} units")

    # Step 3: Trend Calculation
    step3_start = time.time()
    computed_pct = _compute_pct_change(stats)
    
    reasoning_trace.append(ReasoningStep(
        step_num=3,
        action="Trend Calculation",
        details=f"Computed % change: {computed_pct:+.1f}% using formula: (current-prior)/prior * 100",
        duration_ms=int((time.time() - step3_start) * 1000),
        confidence="high" if prior_units > 0 else "low",
        status="success" if prior_units > 0 else "warning",
        data_summary=f"Formula: ({current_units:,} - {prior_units:,}) / {prior_units:,} * 100 = {computed_pct:+.1f}%"
    ))

    # Get LLM provider and generate insight with timeout
    import asyncio
    from llm.provider import LocalFallbackProvider
    
    provider = get_llm_provider()
    fallback_provider = LocalFallbackProvider()
    
    # Step 4: LLM Generation
    llm_start = time.time()
    timed_out = False
    try:
        # Hard timeout of 8 seconds for LLM calls
        result = await asyncio.wait_for(
            provider.summarize(stats, request.question),
            timeout=8.0
        )
        llm_status = "success"
        llm_confidence = "high" if provider.provider_name() != "local-fallback" else "medium"
    except asyncio.TimeoutError:
        logger.warning(f"[{trace_id}] LLM timed out after 8s, using fallback")
        timed_out = True
        result = await fallback_provider.summarize(stats, request.question)
        provider = fallback_provider
        llm_status = "warning"
        llm_confidence = "low"
    except Exception as e:
        logger.error(f"[{trace_id}] LLM generation failed: {e}, using fallback")
        timed_out = True
        result = await fallback_provider.summarize(stats, request.question)
        provider = fallback_provider
        llm_status = "warning"
        llm_confidence = "low"
    
    llm_duration_ms = int((time.time() - llm_start) * 1000)
    
    reasoning_trace.append(ReasoningStep(
        step_num=4,
        action="LLM Generation",
        details=f"Generated insight using {provider.provider_name()} ({provider.model_name()})",
        duration_ms=llm_duration_ms,
        confidence=llm_confidence,
        status=llm_status,
        data_summary=f"Generated {len(result.get('bullets', []))} bullets, timeout={'yes' if timed_out else 'no'}"
    ))
    
    logger.info(f"[{trace_id}] LLM response: provider={provider.provider_name()}, "
                f"model={provider.model_name()}, duration={llm_duration_ms}ms")
    
    # Log the operation
    from routers.ops import log_operation
    log_operation(
        tool="summarize_insight",
        duration_ms=llm_duration_ms,
        trace_id=trace_id,
        provider=provider.provider_name(),
        model=provider.model_name()
    )

    # Step 5: Accuracy Evaluation
    eval_start = time.time()
    claimed_pct = result.get("claimed_pct_change_vs_prior", 0.0)
    delta_pp = abs(claimed_pct - computed_pct)
    pct_match = delta_pp <= 2.0  # Tolerance: ±2 percentage points
    
    eval_result = InsightEval(
        pct_match=pct_match,
        delta_pp=round(delta_pp, 2),
        computed_pct=round(computed_pct, 1),
        claimed_pct=round(claimed_pct, 1)
    )
    
    reasoning_trace.append(ReasoningStep(
        step_num=5,
        action="Accuracy Evaluation",
        details=f"Verified LLM claimed {claimed_pct:.1f}% vs computed {computed_pct:.1f}% (Δ{delta_pp:.2f}pp)",
        duration_ms=int((time.time() - eval_start) * 1000),
        confidence="high",
        status="success" if pct_match else "warning",
        data_summary=f"Match: {'✅' if pct_match else '❌'}, Tolerance: ±2.0pp, Actual delta: {delta_pp:.2f}pp"
    ))
    
    logger.info(f"[{trace_id}] Eval: computed={computed_pct:.1f}%, claimed={claimed_pct:.1f}%, "
                f"match={pct_match}, delta={delta_pp:.2f}pp")

    # Step 6: Confidence Scoring
    confidence_start = time.time()
    confidence_breakdown = _calculate_confidence_breakdown(
        sales_data=sales_data,
        stats=stats,
        eval_result=eval_result,
        provider=provider,
        result=result
    )
    
    reasoning_trace.append(ReasoningStep(
        step_num=6,
        action="Confidence Scoring",
        details=f"Calculated multi-dimensional confidence: {confidence_breakdown.overall:.1%} overall",
        duration_ms=int((time.time() - confidence_start) * 1000),
        confidence="high",
        status="success",
        data_summary=f"Data: {confidence_breakdown.data_quality.score:.1%}, Pattern: {confidence_breakdown.pattern_strength.score:.1%}, Model: {confidence_breakdown.model_certainty.score:.1%}"
    ))

    # Build response
    total_duration_ms = int((time.time() - start_time) * 1000)
    
    # Create legacy insight text from bullets for backwards compatibility
    bullets = result.get("bullets", [])
    action = result.get("action", "")
    legacy_insight = "\n".join(f"• {b}" for b in bullets)
    
    # Add timeout banner if applicable
    if timed_out:
        legacy_insight = "⏱️ LLM timed out; showing local summary.\n\n" + legacy_insight
    
    if action:
        legacy_insight += f"\n\n📋 Action: {action}"
    
    return InsightResponse(
        item_id=request.item_id,
        window_days=request.window_days,
        insight=legacy_insight,
        bullets=bullets,
        claimed_pct_change_vs_prior=claimed_pct,
        reason_tags=result.get("reason_tags", []),
        action=action,
        reasoning_trace=reasoning_trace,
        confidence_breakdown=confidence_breakdown,
        eval=eval_result,
        meta=InsightMeta(
            provider=provider.provider_name(),
            model=provider.model_name(),
            duration_ms=total_duration_ms,
            trace_id=trace_id
        ),
        confidence="high" if confidence_breakdown.overall >= 0.8 else "medium" if confidence_breakdown.overall >= 0.5 else "low",
        model=provider.model_name()
    )


@router.post("/insight/execute-plan", response_model=InsightResponse)
async def execute_plan(request: PlannerRequest) -> InsightResponse:
    """
    Execute a plan for a natural language question with step-by-step tracing.
    
    This endpoint:
    1. Creates a plan based on the question
    2. Executes each step with instrumentation
    3. Returns the final insight with step traces
    """
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    logger.info(f"[{trace_id}] Execute plan request: question='{request.question}', item_id={request.item_id}")
    
    # Create plan
    from routers.planner import _create_plan, _plan_store
    plan = _create_plan(request.question, request.item_id, trace_id)
    
    # Store plan for status polling
    _plan_store[trace_id] = plan
    
    # Execute steps
    step_results = {}
    for step in plan.steps:
        step_start = time.time()
        step.trace.start_time = datetime.now().isoformat()
        step.status = "in_progress"
        
        # Update plan store with current status
        _plan_store[trace_id] = plan
        
        try:
            if step.name == "query_sales":
                result = await _execute_query_sales(request.item_id, 730)
                step_results["sales_data"] = result
                step.trace.output_summary = f"Fetched {len(result)} sales records"
                
            elif step.name == "compare_periods":
                sales_data = step_results.get("sales_data", [])
                result = _execute_compare_periods(sales_data)
                step_results["comparison"] = result
                step.trace.output_summary = f"Compared periods: current={result.get('current_units', 0)} vs prior={result.get('prior_units', 0)}"
                
            elif step.name == "baseline_forecast":
                sales_data = step_results.get("sales_data", [])
                result = _execute_baseline_forecast(sales_data)
                step_results["forecast"] = result
                step.trace.output_summary = f"Generated forecast: {result.get('forecast_units', 0)} units next week"
                
            elif step.name == "summarize_insight":
                # Enhance question with forecast context if available
                enhanced_question = request.question
                if "forecast" in step_results:
                    forecast_data = step_results["forecast"]
                    forecast_units = forecast_data.get("forecast_units", 0)
                    # Make it VERY explicit this is a forecast request
                    enhanced_question = f"FORECAST REQUEST: {request.question}\n\nIMPORTANT: Generate forward-looking predictions, not historical analysis.\n\nForecast data: The baseline model predicts {forecast_units} units for next week based on recent patterns. Focus your insights on what will happen in the future, expected trends, and recommendations based on the forecast."
                
                # Use existing insight generation logic
                insight_result = await generate_insight(InsightRequest(
                    item_id=request.item_id,
                    window_days=730,
                    question=enhanced_question
                ))
                step_results["insight"] = insight_result
                step.trace.output_summary = f"Generated insight with {len(insight_result.bullets)} bullets"
                
            step.status = "completed"
            step.trace.end_time = datetime.now().isoformat()
            step.trace.duration_ms = int((time.time() - step_start) * 1000)
            
        except Exception as e:
            step.status = "failed"
            step.trace.error = str(e)
            step.trace.end_time = datetime.now().isoformat()
            step.trace.duration_ms = int((time.time() - step_start) * 1000)
            logger.error(f"[{trace_id}] Step {step.name} failed: {e}")
        
        # Update plan store with step completion
        _plan_store[trace_id] = plan
    
    # Return the final insight result
    final_insight = step_results.get("insight")
    if not final_insight:
        raise HTTPException(status_code=500, detail="Failed to generate final insight")
    
    # Add plan information to the response
    final_insight.meta.trace_id = trace_id
    final_insight.meta.duration_ms = int((time.time() - start_time) * 1000)
    
    return final_insight


@router.post("/insight/suggestions", response_model=SuggestionsResponse)
async def generate_suggestions(request: SuggestionsRequest) -> SuggestionsResponse:
    """
    Generate suggested next actions based on current insight.
    
    Analyzes the insight content and suggests 2-4 relevant follow-up questions
    that would provide additional value to the user.
    """
    trace_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    logger.info(f"[{trace_id}] Suggestions request for item {request.item_id}")
    
    # Extract key information from insight
    insight_data = request.insight
    bullets = insight_data.get("bullets", [])
    reason_tags = insight_data.get("reason_tags", [])
    claimed_pct_change = insight_data.get("claimed_pct_change_vs_prior", 0.0)
    
    # Generate contextual suggestions
    suggestions = _generate_contextual_suggestions(
        bullets=bullets,
        reason_tags=reason_tags,
        pct_change=claimed_pct_change,
        item_id=request.item_id
    )
    
    # Log operation
    from routers.ops import log_operation
    duration_ms = int((time.time() - start_time) * 1000)
    log_operation(
        tool="generate_suggestions",
        duration_ms=duration_ms,
        trace_id=trace_id
    )
    
    logger.info(f"[{trace_id}] Generated {len(suggestions)} suggestions in {duration_ms}ms")
    
    return SuggestionsResponse(
        suggestions=suggestions,
        count=len(suggestions)
    )


async def _execute_query_sales(item_id: str, window_days: int):
    """Execute the query_sales step."""
    conn = get_connection()
    query = """
        SELECT date, units, revenue
        FROM daily_sales
        WHERE item_id = $1
          AND date >= CURRENT_DATE - INTERVAL '%s days'
        ORDER BY date ASC
    """ % window_days
    return conn.execute(query, [item_id]).fetchall()


def _execute_compare_periods(sales_data):
    """Execute the compare_periods step."""
    if not sales_data:
        return {"current_units": 0, "prior_units": 0, "change_pct": 0}
    
    mid_point = len(sales_data) // 2
    prior_data = sales_data[:mid_point]
    current_data = sales_data[mid_point:]
    
    prior_units = sum(row[1] for row in prior_data)
    current_units = sum(row[1] for row in current_data)
    
    change_pct = ((current_units - prior_units) / prior_units * 100) if prior_units > 0 else 0
    
    return {
        "current_units": current_units,
        "prior_units": prior_units,
        "change_pct": change_pct
    }


def _execute_baseline_forecast(sales_data):
    """Execute the baseline_forecast step."""
    if not sales_data:
        return {"forecast_units": 0, "confidence": "low"}
    
    # Simple baseline: average of last 7 days
    recent_data = sales_data[-7:] if len(sales_data) >= 7 else sales_data
    avg_units = sum(row[1] for row in recent_data) / len(recent_data)
    
    return {
        "forecast_units": int(avg_units),
        "confidence": "medium"
    }


def _compute_stats(sku: str, sales_data: list, window_days: int) -> SummarizeStats:
    """
    Compute compact statistics from raw sales data.
    
    Includes:
    - Current vs prior window comparison
    - Weekly aggregations
    - Top-3 spikes/dips
    """
    if not sales_data:
        return _empty_stats(sku, window_days)
    
    # Split into current and prior periods
    mid_point = len(sales_data) // 2
    prior_data = sales_data[:mid_point]
    current_data = sales_data[mid_point:]
    
    # Aggregate windows
    current = _aggregate_window(current_data)
    prior = _aggregate_window(prior_data)
    
    # Aggregate by week
    weekly = _aggregate_weekly(sales_data)
    
    # Detect spikes
    spikes = _detect_spikes(sales_data)
    
    return {
        "sku": sku,
        "window_days": window_days,
        "current": current,
        "prior": prior,
        "weekly": weekly,
        "spikes": spikes
    }


def _aggregate_window(data: list) -> WindowStats:
    """Aggregate sales data for a window."""
    if not data:
        return {"start": "", "end": "", "units": 0, "revenue": 0.0}
    
    dates = [row[0] for row in data]
    units = sum(row[1] for row in data)
    revenue = sum(row[2] for row in data)
    
    return {
        "start": str(min(dates)) if dates else "",
        "end": str(max(dates)) if dates else "",
        "units": int(units),
        "revenue": float(revenue)
    }


def _aggregate_weekly(data: list) -> list[WeeklyStats]:
    """Aggregate daily data into weekly buckets."""
    from collections import defaultdict
    
    weekly_buckets = defaultdict(lambda: {"units": 0, "revenue": 0.0})
    
    for row in data:
        date_str = str(row[0])
        try:
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            # ISO week format: YYYY-WW
            week_key = date_obj.strftime("%Y-%W")
            weekly_buckets[week_key]["units"] += int(row[1])
            weekly_buckets[week_key]["revenue"] += float(row[2])
        except ValueError:
            continue
    
    weekly_list = [
        {"week": week, "units": int(stats["units"]), "revenue": float(stats["revenue"])}
        for week, stats in sorted(weekly_buckets.items())
    ]
    
    return weekly_list


def _detect_spikes(data: list, top_n: int = 3) -> list[SpikeEvent]:
    """
    Detect top-N spikes (largest day-over-day changes).
    
    Returns both positive spikes and negative dips.
    """
    if len(data) < 2:
        return []
    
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
    
    return [
        {"date": d["date"], "delta_units": d["delta_units"], "note": d["note"]}
        for d in deltas[:top_n]
    ]


def _compute_pct_change(stats: SummarizeStats) -> float:
    """Compute percent change in units: current vs prior."""
    prior_units = stats["prior"]["units"]
    current_units = stats["current"]["units"]
    
    if prior_units == 0:
        return 0.0
    
    return ((current_units - prior_units) / prior_units) * 100


def _empty_stats(sku: str, window_days: int) -> SummarizeStats:
    """Return empty stats structure."""
    return {
        "sku": sku,
        "window_days": window_days,
        "current": {"start": "", "end": "", "units": 0, "revenue": 0.0},
        "prior": {"start": "", "end": "", "units": 0, "revenue": 0.0},
        "weekly": [],
        "spikes": []
    }


def _calculate_confidence_breakdown(
    sales_data: list,
    stats: SummarizeStats,
    eval_result: InsightEval,
    provider,
    result: dict
) -> ConfidenceBreakdown:
    """
    Calculate multi-dimensional confidence breakdown.
    
    Dimensions:
    1. Data Quality (40% weight): Completeness, consistency, recency
    2. Pattern Strength (30% weight): Trend clarity, volatility, seasonality  
    3. Model Certainty (30% weight): Accuracy check, output structure, action quality
    """
    
    # 1. Data Quality (0.0-1.0)
    data_factors = []
    data_score = 0.7  # Base score
    
    # Missing data penalty
    expected_days = stats["window_days"]
    actual_days = len(sales_data)
    completeness = actual_days / expected_days if expected_days > 0 else 0
    if completeness >= 0.95:
        data_score += 0.2
        data_factors.append("Complete data (>95%)")
    elif completeness >= 0.85:
        data_score += 0.1
        data_factors.append("Mostly complete data (>85%)")
    else:
        data_score -= 0.1 * (0.85 - completeness) / 0.85
        data_factors.append(f"Missing data ({completeness:.1%} complete)")
    
    # Outlier detection (simple: >3 standard deviations)
    if sales_data:
        units = [row[1] for row in sales_data]
        if len(units) > 1:
            import statistics
            mean_units = statistics.mean(units)
            stdev_units = statistics.stdev(units) if len(units) > 1 else 0
            outliers = sum(1 for u in units if abs(u - mean_units) > 3 * stdev_units) if stdev_units > 0 else 0
            outlier_rate = outliers / len(units)
            
            if outlier_rate <= 0.05:
                data_factors.append("Low outlier rate (<5%)")
            else:
                data_score -= 0.1
                data_factors.append(f"High outlier rate ({outlier_rate:.1%})")
    
    # Recency bonus
    if sales_data:
        from datetime import datetime, timedelta
        latest_date = datetime.strptime(str(sales_data[-1][0]), "%Y-%m-%d")
        days_old = (datetime.now() - latest_date).days
        if days_old <= 7:
            data_score += 0.1
            data_factors.append("Recent data (within 7 days)")
        elif days_old > 30:
            data_score -= 0.05
            data_factors.append(f"Older data ({days_old} days)")
    
    data_score = max(0.0, min(1.0, data_score))
    
    # 2. Pattern Strength (0.0-1.0)
    pattern_factors = []
    pattern_score = 0.6  # Base score
    
    # Trend clarity (R² approximation using simple correlation)
    current_units = stats["current"]["units"]
    prior_units = stats["prior"]["units"]
    
    if prior_units > 0:
        pct_change = abs((current_units - prior_units) / prior_units * 100)
        if pct_change >= 20:
            pattern_score += 0.3
            pattern_factors.append("Strong trend detected (>20% change)")
        elif pct_change >= 5:
            pattern_score += 0.2
            pattern_factors.append("Moderate trend detected (5-20% change)")
        else:
            pattern_score += 0.1
            pattern_factors.append("Stable pattern (<5% change)")
    
    # Volatility assessment
    if sales_data and len(sales_data) > 7:
        units = [row[1] for row in sales_data]
        if len(units) > 1:
            import statistics
            mean_units = statistics.mean(units)
            stdev_units = statistics.stdev(units)
            cv = stdev_units / mean_units if mean_units > 0 else 0  # Coefficient of variation
            
            if cv <= 0.3:
                pattern_score += 0.1
                pattern_factors.append("Low volatility (CV ≤ 30%)")
            elif cv > 0.5:
                pattern_score -= 0.2
                pattern_factors.append(f"High volatility (CV = {cv:.1%})")
    
    # Seasonality/pattern detection
    weekly_data = stats.get("weekly", [])
    if len(weekly_data) >= 4:
        pattern_score += 0.1
        pattern_factors.append("Sufficient data for pattern analysis")
    
    pattern_score = max(0.0, min(1.0, pattern_score))
    
    # 3. Model Certainty (0.0-1.0)
    model_factors = []
    model_score = 0.5  # Base score
    
    # Accuracy check
    if eval_result.pct_match:
        model_score += 0.4
        model_factors.append(f"Accurate prediction (Δ{eval_result.delta_pp:.1f}pp)")
    else:
        penalty = min(0.3, eval_result.delta_pp / 10)
        model_score -= penalty
        model_factors.append(f"Prediction error (Δ{eval_result.delta_pp:.1f}pp)")
    
    # Output structure quality
    bullets = result.get("bullets", [])
    if len(bullets) >= 2:
        model_score += 0.2
        model_factors.append(f"Well-structured output ({len(bullets)} bullets)")
    else:
        model_score -= 0.1
        model_factors.append("Limited output structure")
    
    # Action quality
    action = result.get("action", "")
    if action and len(action) > 20:
        model_score += 0.2
        model_factors.append("Specific actionable recommendation")
    elif action:
        model_score += 0.1
        model_factors.append("Basic recommendation provided")
    else:
        model_score -= 0.1
        model_factors.append("No actionable recommendation")
    
    # Provider quality
    if provider.provider_name() == "local-fallback":
        model_score -= 0.1
        model_factors.append("Using fallback provider")
    else:
        model_factors.append(f"Using {provider.provider_name()} provider")
    
    model_score = max(0.0, min(1.0, model_score))
    
    # Calculate overall weighted score
    weights = {"data_quality": 0.4, "pattern_strength": 0.3, "model_certainty": 0.3}
    overall = (
        data_score * weights["data_quality"] +
        pattern_score * weights["pattern_strength"] +
        model_score * weights["model_certainty"]
    )
    
    return ConfidenceBreakdown(
        overall=overall,
        data_quality=ConfidenceDimension(
            score=data_score,
            explanation=f"Data completeness: {completeness:.1%}, quality checks passed",
            factors=data_factors
        ),
        pattern_strength=ConfidenceDimension(
            score=pattern_score,
            explanation=f"Trend clarity and pattern consistency analysis",
            factors=pattern_factors
        ),
        model_certainty=ConfidenceDimension(
            score=model_score,
            explanation=f"LLM output accuracy and structure quality",
            factors=model_factors
        ),
        weights=weights
    )


def _generate_contextual_suggestions(
    bullets: list,
    reason_tags: list,
    pct_change: float,
    item_id: str
) -> list[SuggestedAction]:
    """
    Generate contextual suggestions based on insight content.
    
    Logic:
    - For trend insights: suggest root cause analysis, forecasting, comparisons
    - For spike insights: suggest event analysis, pattern investigation
    - For stable insights: suggest optimization, competitive analysis
    - Always include at least one forecast and one comparison option
    """
    suggestions = []
    
    # Determine primary insight type
    has_trend = "trend" in reason_tags
    has_spike = "spike" in reason_tags
    is_increasing = pct_change > 5
    is_decreasing = pct_change < -5
    is_stable = abs(pct_change) <= 5
    
    # Trend-based suggestions
    if has_trend or abs(pct_change) > 5:
        if is_increasing:
            suggestions.extend([
                SuggestedAction(
                    text="What caused this sales increase?",
                    type="analysis",
                    estimated_time="~45s",
                    icon="🔍"
                ),
                SuggestedAction(
                    text="Will this growth trend continue?",
                    type="forecast", 
                    estimated_time="~30s",
                    icon="🔮"
                )
            ])
        elif is_decreasing:
            suggestions.extend([
                SuggestedAction(
                    text="Why are sales declining?",
                    type="analysis",
                    estimated_time="~45s", 
                    icon="📉"
                ),
                SuggestedAction(
                    text="How can we reverse this decline?",
                    type="analysis",
                    estimated_time="~40s",
                    icon="🔧"
                )
            ])
    
    # Spike-based suggestions
    if has_spike:
        suggestions.append(
            SuggestedAction(
                text="What events caused the sales spike?",
                type="analysis",
                estimated_time="~35s",
                icon="⚡"
            )
        )
    
    # Stable pattern suggestions
    if is_stable:
        suggestions.extend([
            SuggestedAction(
                text="How can we optimize this stable performance?",
                type="analysis",
                estimated_time="~40s",
                icon="⚙️"
            ),
            SuggestedAction(
                text="Forecast next month's performance",
                type="forecast",
                estimated_time="~30s",
                icon="📊"
            )
        ])
    
    # Always include comparison options
    if len(suggestions) < 3:
        suggestions.append(
            SuggestedAction(
                text="Compare with similar products",
                type="compare",
                estimated_time="~50s",
                icon="📈"
            )
        )
    
    # Add category/seasonal analysis if space
    if len(suggestions) < 4:
        suggestions.append(
            SuggestedAction(
                text="Analyze seasonal patterns",
                type="explore",
                estimated_time="~45s",
                icon="📅"
            )
        )
    
    # Ensure we have forecast option if missing
    has_forecast = any(s.type == "forecast" for s in suggestions)
    if not has_forecast and len(suggestions) < 4:
        suggestions.append(
            SuggestedAction(
                text="Predict next week's sales",
                type="forecast",
                estimated_time="~30s",
                icon="🔮"
            )
        )
    
    # Limit to 4 suggestions max
    return suggestions[:4]