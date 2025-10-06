"""Tests for LocalFallbackProvider - deterministic JSON output."""
import pytest
from llm.provider import LocalFallbackProvider
from llm.prompts import SummarizeStats, WindowStats, WeeklyStats, SpikeEvent


@pytest.mark.asyncio
async def test_fallback_returns_json_schema():
    """LocalFallbackProvider returns valid JSON with required fields."""
    provider = LocalFallbackProvider()
    
    stats = SummarizeStats(
        sku="TEST-001",
        window_days=90,
        current=WindowStats(start="2024-07-01", end="2024-09-30", units=150, revenue=1500.0),
        prior=WindowStats(start="2024-04-01", end="2024-06-30", units=100, revenue=1000.0),
        weekly=[
            WeeklyStats(week="2024-14", units=25, revenue=250.0),
            WeeklyStats(week="2024-15", units=30, revenue=300.0),
        ],
        spikes=[
            SpikeEvent(date="2024-07-15", delta_units=20, note="spike"),
        ]
    )
    
    result = await provider.summarize(stats)
    
    # Verify schema
    assert "bullets" in result
    assert "claimed_pct_change_vs_prior" in result
    assert "reason_tags" in result
    assert "action" in result
    
    # Verify types
    assert isinstance(result["bullets"], list)
    assert isinstance(result["claimed_pct_change_vs_prior"], (int, float))
    assert isinstance(result["reason_tags"], list)
    assert isinstance(result["action"], str)
    
    # Verify content
    assert len(result["bullets"]) >= 2
    assert len(result["bullets"]) <= 4
    assert len(result["reason_tags"]) >= 1
    assert len(result["action"]) > 0


@pytest.mark.asyncio
async def test_fallback_computes_correct_pct_change():
    """Fallback provider computes accurate percent change."""
    provider = LocalFallbackProvider()
    
    # 50% increase: 100 -> 150 units
    stats = SummarizeStats(
        sku="TEST-002",
        window_days=60,
        current=WindowStats(start="2024-08-01", end="2024-09-30", units=150, revenue=1500.0),
        prior=WindowStats(start="2024-06-01", end="2024-07-31", units=100, revenue=1000.0),
        weekly=[],
        spikes=[]
    )
    
    result = await provider.summarize(stats)
    
    # Should claim 50% increase
    assert result["claimed_pct_change_vs_prior"] == pytest.approx(50.0, abs=0.1)


@pytest.mark.asyncio
async def test_fallback_handles_decline():
    """Fallback provider handles declining sales."""
    provider = LocalFallbackProvider()
    
    # 40% decline: 100 -> 60 units
    stats = SummarizeStats(
        sku="TEST-003",
        window_days=60,
        current=WindowStats(start="2024-08-01", end="2024-09-30", units=60, revenue=600.0),
        prior=WindowStats(start="2024-06-01", end="2024-07-31", units=100, revenue=1000.0),
        weekly=[],
        spikes=[]
    )
    
    result = await provider.summarize(stats)
    
    # Should claim -40% change
    assert result["claimed_pct_change_vs_prior"] == pytest.approx(-40.0, abs=0.1)
    assert "trend" in result["reason_tags"]


@pytest.mark.asyncio
async def test_fallback_mentions_spikes():
    """Fallback provider includes spike information."""
    provider = LocalFallbackProvider()
    
    stats = SummarizeStats(
        sku="TEST-004",
        window_days=90,
        current=WindowStats(start="2024-07-01", end="2024-09-30", units=150, revenue=1500.0),
        prior=WindowStats(start="2024-04-01", end="2024-06-30", units=140, revenue=1400.0),
        weekly=[],
        spikes=[
            SpikeEvent(date="2024-07-15", delta_units=50, note="spike"),
        ]
    )
    
    result = await provider.summarize(stats)
    
    # Should mention spike
    assert "spike" in result["reason_tags"]
    bullets_text = " ".join(result["bullets"])
    assert "2024-07-15" in bullets_text or "spike" in bullets_text.lower()


@pytest.mark.asyncio
async def test_fallback_is_deterministic():
    """Same input produces same output (deterministic)."""
    provider = LocalFallbackProvider()
    
    stats = SummarizeStats(
        sku="TEST-005",
        window_days=90,
        current=WindowStats(start="2024-07-01", end="2024-09-30", units=120, revenue=1200.0),
        prior=WindowStats(start="2024-04-01", end="2024-06-30", units=100, revenue=1000.0),
        weekly=[],
        spikes=[]
    )
    
    result1 = await provider.summarize(stats)
    result2 = await provider.summarize(stats)
    
    # Should be identical
    assert result1 == result2


@pytest.mark.asyncio
async def test_fallback_provider_name():
    """LocalFallbackProvider returns correct identifiers."""
    provider = LocalFallbackProvider()
    
    assert provider.provider_name() == "local-fallback"
    assert provider.model_name() == "rule-based"


@pytest.mark.asyncio
async def test_fallback_handles_zero_prior():
    """Fallback handles edge case of zero prior units."""
    provider = LocalFallbackProvider()
    
    stats = SummarizeStats(
        sku="TEST-006",
        window_days=60,
        current=WindowStats(start="2024-08-01", end="2024-09-30", units=50, revenue=500.0),
        prior=WindowStats(start="2024-06-01", end="2024-07-31", units=0, revenue=0.0),
        weekly=[],
        spikes=[]
    )
    
    result = await provider.summarize(stats)
    
    # Should handle gracefully (0% when prior is zero)
    assert result["claimed_pct_change_vs_prior"] == 0.0
    assert len(result["bullets"]) >= 2
