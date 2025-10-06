"""Tests for OllamaProvider with mock HTTP."""
import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
import httpx
from llm.provider import OllamaProvider
from llm.prompts import SummarizeStats, WindowStats


@pytest.fixture
def sample_stats():
    """Sample stats for testing."""
    return SummarizeStats(
        sku="TEST-001",
        window_days=90,
        current=WindowStats(start="2024-07-01", end="2024-09-30", units=150, revenue=1500.0),
        prior=WindowStats(start="2024-04-01", end="2024-06-30", units=100, revenue=1000.0),
        weekly=[],
        spikes=[]
    )


@pytest.fixture
def valid_ollama_response():
    """Valid JSON response from Ollama."""
    return {
        "bullets": [
            "Sales increased 50% in recent period vs prior",
            "Total: 150 units sold",
            "Strong upward trend detected"
        ],
        "claimed_pct_change_vs_prior": 50.0,
        "reason_tags": ["trend"],
        "action": "Consider increasing inventory"
    }


@pytest.mark.asyncio
async def test_ollama_successful_call(sample_stats, valid_ollama_response):
    """OllamaProvider successfully calls API and parses JSON."""
    provider = OllamaProvider()
    
    # Mock httpx client
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "response": json.dumps(valid_ollama_response)
    }
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock()
        mock_client_class.return_value = mock_client
        
        result = await provider.summarize(sample_stats)
    
    # Verify result
    assert result == valid_ollama_response
    assert result["claimed_pct_change_vs_prior"] == 50.0
    assert len(result["bullets"]) == 3


@pytest.mark.asyncio
async def test_ollama_handles_markdown_wrapped_json(sample_stats, valid_ollama_response):
    """OllamaProvider extracts JSON from markdown code blocks."""
    provider = OllamaProvider()
    
    # Mock response with markdown wrapping
    markdown_response = f"```json\n{json.dumps(valid_ollama_response, indent=2)}\n```"
    
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": markdown_response}
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock()
        mock_client_class.return_value = mock_client
        
        result = await provider.summarize(sample_stats)
    
    # Should successfully extract JSON
    assert result == valid_ollama_response


@pytest.mark.asyncio
async def test_ollama_handles_prose_with_json(sample_stats, valid_ollama_response):
    """OllamaProvider extracts JSON from response with surrounding text."""
    provider = OllamaProvider()
    
    # Mock response with prose before and after JSON
    prose_response = (
        f"Here is the analysis:\n\n"
        f"{json.dumps(valid_ollama_response)}\n\n"
        f"Hope this helps!"
    )
    
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": prose_response}
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock()
        mock_client_class.return_value = mock_client
        
        result = await provider.summarize(sample_stats)
    
    # Should extract JSON despite surrounding text
    assert result == valid_ollama_response


@pytest.mark.asyncio
async def test_ollama_retries_on_timeout(sample_stats, valid_ollama_response):
    """OllamaProvider retries on timeout."""
    provider = OllamaProvider()
    
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": json.dumps(valid_ollama_response)}
    mock_response.raise_for_status = MagicMock()
    
    call_count = 0
    
    async def mock_post(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise httpx.TimeoutException("Timeout")
        return mock_response
    
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post = mock_post
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock()
        mock_client_class.return_value = mock_client
        
        with patch("time.sleep"):  # Don't actually sleep in tests
            result = await provider.summarize(sample_stats)
    
    # Should succeed after retry
    assert result == valid_ollama_response
    assert call_count == 2  # Initial + 1 retry


@pytest.mark.asyncio
async def test_ollama_fails_after_max_retries(sample_stats):
    """OllamaProvider raises error after exhausting retries."""
    provider = OllamaProvider()
    
    # Create a proper async mock that raises
    async def mock_post_raises(*args, **kwargs):
        raise httpx.TimeoutException("Timeout")
    
    async def mock_aexit(*args):
        return False  # Don't suppress exceptions
    
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post = mock_post_raises
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = mock_aexit
        mock_client_class.return_value = mock_client
        
        with patch("time.sleep"):  # Don't actually sleep
            with pytest.raises(httpx.TimeoutException):
                await provider.summarize(sample_stats)


@pytest.mark.asyncio
async def test_ollama_handles_connection_error(sample_stats):
    """OllamaProvider raises ConnectionError when Ollama is unreachable."""
    provider = OllamaProvider()
    
    # Create a proper async mock that raises
    async def mock_post_raises(*args, **kwargs):
        raise httpx.ConnectError("Connection refused")
    
    async def mock_aexit(*args):
        return False  # Don't suppress exceptions
    
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post = mock_post_raises
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = mock_aexit
        mock_client_class.return_value = mock_client
        
        with pytest.raises(ConnectionError):
            await provider.summarize(sample_stats)


@pytest.mark.asyncio
async def test_ollama_retries_on_invalid_json(sample_stats, valid_ollama_response):
    """OllamaProvider retries when response is not valid JSON."""
    provider = OllamaProvider()
    
    call_count = 0
    
    async def mock_post(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        
        if call_count == 1:
            # First response: invalid (prose only)
            mock_response.json.return_value = {
                "response": "Sales are looking good but I can't format as JSON"
            }
        else:
            # Second response: valid JSON
            mock_response.json.return_value = {
                "response": json.dumps(valid_ollama_response)
            }
        
        return mock_response
    
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post = mock_post
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock()
        mock_client_class.return_value = mock_client
        
        with patch("time.sleep"):
            result = await provider.summarize(sample_stats)
    
    # Should succeed after retry
    assert result == valid_ollama_response
    assert call_count == 2


@pytest.mark.asyncio
async def test_ollama_provider_identifiers():
    """OllamaProvider returns correct identifiers."""
    provider = OllamaProvider()
    
    assert provider.provider_name() == "ollama"
    assert provider.model_name() == provider.model  # Should return configured model
