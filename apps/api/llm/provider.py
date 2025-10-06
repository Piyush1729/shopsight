"""LLM provider interface and implementations."""
import json
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict
import httpx
from config import settings
from .prompts import SummarizeStats, build_summarize_prompt

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
        """
        Generate structured insight from sales statistics.
        
        Args:
            stats: Compact statistics about sales
            question: Natural language question for context
            
        Returns:
            Dict with keys: bullets, claimed_pct_change_vs_prior, reason_tags, action
        """
        pass

    @abstractmethod
    async def generate_sql(self, prompt: str, question: str) -> Dict[str, Any]:
        """
        Generate SQL query from natural language question.
        
        Args:
            prompt: Full prompt with schema and instructions
            question: Original natural language question
            
        Returns:
            Dict with keys: sql, explanation, confidence
        """
        pass

    @abstractmethod
    def provider_name(self) -> str:
        """Return provider identifier."""
        pass

    @abstractmethod
    def model_name(self) -> str:
        """Return model name or identifier."""
        pass


class OllamaProvider(LLMProvider):
    """Ollama local LLM provider with retries and timeout."""

    def __init__(self):
        """Initialize Ollama provider with settings."""
        self.model = settings.ollama_model
        self.base_url = settings.ollama_url
        self.timeout = settings.ollama_timeout
        self.max_retries = settings.ollama_retries
        
    async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
        """
        Call Ollama API to generate structured insight.
        
        Implements:
        - Timeout handling
        - Retry logic (up to 2 retries)
        - JSON parsing with fallback
        - Non-JSON response recovery
        """
        prompt = build_summarize_prompt(stats, question)
        
        for attempt in range(1, self.max_retries + 2):  # Initial + retries
            try:
                logger.info(
                    f"Ollama request (attempt {attempt}/{self.max_retries + 1}): "
                    f"model={self.model}, url={self.base_url}"
                )
                
                response = await self._call_ollama(prompt)
                
                if response is None:
                    raise ValueError("Ollama returned empty response")
                
                result = self._parse_json_response(response)
                
                if result:
                    logger.info("Ollama response parsed successfully")
                    return result
                    
                # Non-JSON response: retry with stricter instruction
                if attempt < self.max_retries + 1:
                    logger.warning(f"Non-JSON response on attempt {attempt}, retrying with stricter prompt")
                    prompt = prompt + "\n\nIMPORTANT: Return ONLY the JSON object, no markdown, no explanation."
                else:
                    logger.error("Failed to get valid JSON after all retries")
                    raise ValueError("LLM did not return valid JSON after retries")
                    
            except httpx.TimeoutException as e:
                if attempt < self.max_retries + 1:
                    logger.warning(f"Ollama timeout on attempt {attempt}, retrying...")
                    await self._exponential_backoff(attempt)
                else:
                    logger.error("Ollama timeout after all retries")
                    raise e
                    
            except httpx.ConnectError as e:
                logger.error(f"Cannot connect to Ollama at {self.base_url}: {e}")
                raise ConnectionError(f"Ollama not reachable at {self.base_url}")
                
            except ConnectionError:
                # Re-raise connection errors immediately (don't retry)
                raise
                
            except Exception as e:
                logger.error(f"Ollama request failed on attempt {attempt}: {e}")
                if attempt >= self.max_retries + 1:
                    raise
                await self._exponential_backoff(attempt)
        
        raise RuntimeError("Exhausted all retry attempts")
    
    async def generate_sql(self, prompt: str, question: str) -> Dict[str, Any]:
        """Generate SQL query using Ollama with retry logic."""
        for attempt in range(1, self.max_retries + 2):
            try:
                logger.info(f"Ollama SQL generation (attempt {attempt}): {question[:50]}...")
                
                response = await self._call_ollama(prompt)
                
                if response is None:
                    raise ValueError("Ollama returned empty response")
                
                result = self._parse_sql_response(response)
                
                if result:
                    logger.info("Ollama SQL response parsed successfully")
                    return result
                    
                # Non-JSON response: retry with stricter instruction
                if attempt < self.max_retries + 1:
                    logger.warning(f"Non-JSON SQL response on attempt {attempt}, retrying")
                    prompt = prompt + "\n\nIMPORTANT: Return ONLY the JSON object with sql, explanation, and confidence fields."
                else:
                    logger.error("Failed to get valid SQL JSON after all retries")
                    raise ValueError("LLM did not return valid SQL JSON after retries")
                    
            except httpx.TimeoutException as e:
                if attempt < self.max_retries + 1:
                    logger.warning(f"Ollama SQL timeout on attempt {attempt}, retrying...")
                    await self._exponential_backoff(attempt)
                else:
                    logger.error("Ollama SQL timeout after all retries")
                    raise e
                    
            except Exception as e:
                logger.error(f"Ollama SQL request failed on attempt {attempt}: {e}")
                if attempt >= self.max_retries + 1:
                    raise
                await self._exponential_backoff(attempt)
        
        raise RuntimeError("Exhausted all SQL retry attempts")
    
    def _parse_sql_response(self, text: str | None) -> Dict[str, Any] | None:
        """Parse SQL JSON response from LLM."""
        if not text:
            return None
            
        # Try direct parse first
        try:
            result = json.loads(text.strip())
            if self._validate_sql_schema(result):
                return result
        except json.JSONDecodeError:
            pass
        
        # Try extracting JSON from markdown code blocks
        if "```json" in text:
            try:
                json_start = text.index("```json") + 7
                json_end = text.index("```", json_start)
                json_text = text[json_start:json_end].strip()
                result = json.loads(json_text)
                if self._validate_sql_schema(result):
                    return result
            except (ValueError, json.JSONDecodeError):
                pass
        
        # Try finding JSON object boundaries
        try:
            start = text.index("{")
            end = text.rindex("}") + 1
            json_text = text[start:end]
            result = json.loads(json_text)
            if self._validate_sql_schema(result):
                return result
        except (ValueError, json.JSONDecodeError):
            pass
        
        return None
    
    def _validate_sql_schema(self, data: Dict[str, Any]) -> bool:
        """Validate that SQL response has required fields."""
        required_fields = ["sql", "explanation", "confidence"]
        return all(field in data for field in required_fields)
    
    async def _call_ollama(self, prompt: str) -> str:
        """Make HTTP request to Ollama API."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.2,  # Low temperature for factual output
                        "num_ctx": 2048,     # Context window
                    }
                }
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")
    
    def _parse_json_response(self, text: str | None) -> Dict[str, Any] | None:
        """
        Parse JSON from LLM response, handling common formatting issues.
        
        Returns:
            Parsed dict if valid JSON found, None otherwise
        """
        if not text:
            return None
            
        # Try direct parse first
        try:
            result = json.loads(text.strip())
            if self._validate_schema(result):
                return result
        except json.JSONDecodeError:
            pass
        
        # Try extracting JSON from markdown code blocks
        if "```json" in text:
            try:
                json_start = text.index("```json") + 7
                json_end = text.index("```", json_start)
                json_text = text[json_start:json_end].strip()
                result = json.loads(json_text)
                if self._validate_schema(result):
                    return result
            except (ValueError, json.JSONDecodeError):
                pass
        
        # Try finding JSON object boundaries
        try:
            start = text.index("{")
            end = text.rindex("}") + 1
            json_text = text[start:end]
            result = json.loads(json_text)
            if self._validate_schema(result):
                return result
        except (ValueError, json.JSONDecodeError):
            pass
        
        return None
    
    def _validate_schema(self, data: Dict[str, Any]) -> bool:
        """Validate that response has required fields."""
        required_fields = ["bullets", "claimed_pct_change_vs_prior", "reason_tags", "action"]
        return all(field in data for field in required_fields)
    
    async def _exponential_backoff(self, attempt: int):
        """Wait with exponential backoff."""
        wait_time = min(2 ** attempt, 8)  # Cap at 8 seconds
        logger.info(f"Backing off for {wait_time}s before retry")
        time.sleep(wait_time)
    
    def provider_name(self) -> str:
        return "ollama"
    
    def model_name(self) -> str:
        return self.model


class LocalFallbackProvider(LLMProvider):
    """Rule-based local fallback provider (no API calls) - returns JSON."""

    async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
        """Generate deterministic rule-based insight in JSON format."""
        current = stats["current"]
        prior = stats["prior"]
        weekly = stats["weekly"]
        spikes = stats["spikes"]
        
        # Compute percent change
        if prior["units"] > 0:
            pct_change = ((current["units"] - prior["units"]) / prior["units"]) * 100
        else:
            pct_change = 0.0
        
        # Generate bullets
        bullets = []
        reason_tags = []
        
        # Bullet 1: Trend
        if abs(pct_change) >= 20:
            direction = "increased" if pct_change > 0 else "decreased"
            bullets.append(
                f"Sales {direction} {abs(pct_change):.1f}% in recent {stats['window_days']//2} days vs prior period"
            )
            reason_tags.append("trend")
        elif abs(pct_change) >= 5:
            direction = "up" if pct_change > 0 else "down"
            bullets.append(f"Modest trend {direction} ({pct_change:+.1f}%) over the period")
            reason_tags.append("trend")
        else:
            bullets.append(f"Sales relatively stable (±{abs(pct_change):.1f}%) across the window")
            reason_tags.append("trend")
        
        # Bullet 2: Spikes
        if spikes and len(spikes) > 0:
            top_spike = spikes[0]
            if abs(top_spike["delta_units"]) > 10:  # Only mention significant spikes
                spike_type = "spike" if top_spike["delta_units"] > 0 else "dip"
                bullets.append(
                    f"Notable {spike_type} on {top_spike['date']}: "
                    f"{abs(top_spike['delta_units'])} units ({top_spike['note']})"
                )
                reason_tags.append("spike")
        
        # Bullet 3: Totals
        bullets.append(
            f"Total: {current['units']:,} units, ${current['revenue']:,.0f} revenue "
            f"in recent period"
        )
        
        # Generate action
        if pct_change > 15:
            action = f"Consider increasing inventory for SKU {stats['sku']} given strong positive momentum"
        elif pct_change < -15:
            action = f"Review pricing or promotion strategy to reverse declining trend for {stats['sku']}"
        elif len(spikes) > 0 and spikes[0]["delta_units"] > 0:
            action = f"Investigate cause of spike on {spikes[0]['date']} to potentially replicate success"
        else:
            action = f"Monitor {stats['sku']} for changes; current performance is stable"
        
        if not reason_tags:
            reason_tags = ["trend"]
        
        return {
            "bullets": bullets[:4],  # Max 4 bullets
            "claimed_pct_change_vs_prior": round(pct_change, 1),
            "reason_tags": reason_tags,
            "action": action
        }
    
    async def generate_sql(self, prompt: str, question: str) -> Dict[str, Any]:
        """Generate basic SQL using rule-based approach."""
        question_lower = question.lower()
        
        # Simple pattern matching for common queries
        if "declining" in question_lower or "decrease" in question_lower:
            sql = """
            SELECT i.title, i.sku, 
                   SUM(CASE WHEN ds.date >= CURRENT_DATE - INTERVAL '30 days' THEN ds.units ELSE 0 END) as recent_units,
                   SUM(CASE WHEN ds.date >= CURRENT_DATE - INTERVAL '60 days' AND ds.date < CURRENT_DATE - INTERVAL '30 days' THEN ds.units ELSE 0 END) as prior_units,
                   ROUND(
                       (SUM(CASE WHEN ds.date >= CURRENT_DATE - INTERVAL '30 days' THEN ds.units ELSE 0 END) - 
                        SUM(CASE WHEN ds.date >= CURRENT_DATE - INTERVAL '60 days' AND ds.date < CURRENT_DATE - INTERVAL '30 days' THEN ds.units ELSE 0 END)) * 100.0 /
                       NULLIF(SUM(CASE WHEN ds.date >= CURRENT_DATE - INTERVAL '60 days' AND ds.date < CURRENT_DATE - INTERVAL '30 days' THEN ds.units ELSE 0 END), 0), 2
                   ) as pct_change
            FROM items i
            JOIN daily_sales ds ON i.item_id = ds.item_id
            WHERE ds.date >= CURRENT_DATE - INTERVAL '60 days'
            GROUP BY i.item_id, i.title, i.sku
            HAVING pct_change < -5
            ORDER BY pct_change ASC
            LIMIT 10
            """.strip()
            explanation = "Shows products with declining sales (>5% decrease) comparing last 30 days vs prior 30 days"
            
        elif "top" in question_lower and ("product" in question_lower or "item" in question_lower):
            sql = """
            SELECT i.title, i.category, SUM(ds.units) as total_units, SUM(ds.revenue) as total_revenue
            FROM items i
            JOIN daily_sales ds ON i.item_id = ds.item_id
            WHERE ds.date >= CURRENT_DATE - INTERVAL '30 days'
            GROUP BY i.item_id, i.title, i.category
            ORDER BY total_revenue DESC
            LIMIT 10
            """.strip()
            explanation = "Shows top 10 products by revenue in the last 30 days"
            
        elif "revenue" in question_lower:
            sql = """
            SELECT i.category, 
                   SUM(ds.revenue) as total_revenue,
                   SUM(ds.units) as total_units,
                   ROUND(AVG(ds.revenue), 2) as avg_daily_revenue
            FROM items i
            JOIN daily_sales ds ON i.item_id = ds.item_id
            WHERE ds.date >= CURRENT_DATE - INTERVAL '30 days'
            GROUP BY i.category
            ORDER BY total_revenue DESC
            """.strip()
            explanation = "Shows revenue breakdown by product category for the last 30 days"
            
        else:
            # Default: recent sales summary
            sql = """
            SELECT i.title, i.category, i.price,
                   SUM(ds.units) as total_units,
                   SUM(ds.revenue) as total_revenue,
                   COUNT(DISTINCT ds.date) as days_with_sales
            FROM items i
            JOIN daily_sales ds ON i.item_id = ds.item_id
            WHERE ds.date >= CURRENT_DATE - INTERVAL '7 days'
            GROUP BY i.item_id, i.title, i.category, i.price
            ORDER BY total_revenue DESC
            LIMIT 20
            """.strip()
            explanation = "Shows recent sales activity for all products in the last 7 days"
        
        return {
            "sql": sql,
            "explanation": explanation,
            "confidence": 0.7  # Medium confidence for rule-based approach
        }
    
    def provider_name(self) -> str:
        return "local-fallback"
    
    def model_name(self) -> str:
        return "rule-based"


class HostedProvider(LLMProvider):
    """Hosted LLM provider (OpenAI/Anthropic) with JSON output."""
    
    def __init__(self):
        """Initialize hosted provider."""
        if not settings.openai_api_key and not settings.anthropic_api_key:
            raise ValueError(
                "No API key configured for hosted provider. "
                "Set OPENAI_API_KEY or ANTHROPIC_API_KEY environment variable."
            )
        
        self.provider_type = None
        self.client = None
        self._model_name = None
        
        # Initialize OpenAI client if key is available
        if settings.openai_api_key:
            try:
                from openai import AsyncOpenAI
                self.client = AsyncOpenAI(api_key=settings.openai_api_key)
                self.provider_type = "openai"
                self._model_name = "gpt-4o-mini"
            except ImportError:
                raise ValueError(
                    "OpenAI library not installed. Run: pip install openai"
                )
        # Otherwise try Anthropic
        elif settings.anthropic_api_key:
            try:
                from anthropic import AsyncAnthropic
                self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)
                self.provider_type = "anthropic"
                self._model_name = "claude-3-5-haiku-20241022"
            except ImportError:
                raise ValueError(
                    "Anthropic library not installed. Run: pip install anthropic"
                )

    async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
        """Generate structured insight using hosted LLM."""
        prompt = build_summarize_prompt(stats, question)
        
        try:
            if self.provider_type == "openai":
                response = await self.client.chat.completions.create(
                    model=self._model_name,
                    messages=[
                        {"role": "system", "content": "You are ShopSight's retail analytics copilot. Be concise, factual, and output ONLY valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.2,
                    max_tokens=1000
                )
                content = response.choices[0].message.content
            else:  # anthropic
                response = await self.client.messages.create(
                    model=self._model_name,
                    max_tokens=1000,
                    temperature=0.2,
                    system="You are ShopSight's retail analytics copilot. Be concise, factual, and output ONLY valid JSON.",
                    messages=[{"role": "user", "content": prompt}]
                )
                content = response.content[0].text
            
            # Parse JSON response
            return self._parse_json_response(content)
            
        except Exception as e:
            logger.error(f"Hosted provider error: {e}")
            raise ValueError(f"Hosted LLM failed: {e}")

    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """Parse JSON from LLM response, handling markdown and prose."""
        if not content:
            raise ValueError("Empty response from hosted LLM")
        
        # Clean up the response
        content = content.strip()
        
        # Try to extract JSON from markdown code blocks
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            if end != -1:
                content = content[start:end].strip()
        elif "```" in content:
            start = content.find("```") + 3
            end = content.find("```", start)
            if end != -1:
                content = content[start:end].strip()
        
        # Try to find JSON object in the text
        start_brace = content.find("{")
        end_brace = content.rfind("}")
        if start_brace != -1 and end_brace != -1 and end_brace > start_brace:
            content = content[start_brace:end_brace + 1]
        
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from hosted LLM: {content[:200]}...")
            raise ValueError(f"Invalid JSON from hosted LLM: {e}")

    async def generate_sql(self, prompt: str, question: str) -> Dict[str, Any]:
        """Generate SQL query using hosted LLM."""
        try:
            if self.provider_type == "openai":
                response = await self.client.chat.completions.create(
                    model=self._model_name,
                    messages=[
                        {"role": "system", "content": "You are a SQL expert. Generate accurate SQL queries and return ONLY valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.1,  # Lower temperature for SQL accuracy
                    max_tokens=800
                )
                content = response.choices[0].message.content
            else:  # anthropic
                response = await self.client.messages.create(
                    model=self._model_name,
                    max_tokens=800,
                    temperature=0.1,
                    system="You are a SQL expert. Generate accurate SQL queries and return ONLY valid JSON.",
                    messages=[{"role": "user", "content": prompt}]
                )
                content = response.content[0].text
            
            # Parse JSON response
            return self._parse_sql_response(content)
            
        except Exception as e:
            logger.error(f"Hosted provider SQL error: {e}")
            raise ValueError(f"Hosted LLM SQL failed: {e}")

    def _parse_sql_response(self, content: str) -> Dict[str, Any]:
        """Parse SQL JSON response from hosted LLM."""
        if not content:
            raise ValueError("Empty SQL response from hosted LLM")
        
        # Clean up the response
        content = content.strip()
        
        # Try to extract JSON from markdown code blocks
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            if end != -1:
                content = content[start:end].strip()
        elif "```" in content:
            start = content.find("```") + 3
            end = content.find("```", start)
            if end != -1:
                content = content[start:end].strip()
        
        # Try to find JSON object in the text
        start_brace = content.find("{")
        end_brace = content.rfind("}")
        if start_brace != -1 and end_brace != -1 and end_brace > start_brace:
            content = content[start_brace:end_brace + 1]
        
        try:
            result = json.loads(content)
            # Validate required fields
            if not all(field in result for field in ["sql", "explanation", "confidence"]):
                raise ValueError("Missing required fields in SQL response")
            return result
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse SQL JSON from hosted LLM: {content[:200]}...")
            raise ValueError(f"Invalid SQL JSON from hosted LLM: {e}")

    def provider_name(self) -> str:
        """Return provider identifier."""
        return f"hosted-{self.provider_type}"

    def model_name(self) -> str:
        """Return model name."""
        return self._model_name


class CompositeProvider(LLMProvider):
    """
    Composite provider that tries hosted first, then Ollama, falls back to LocalFallback.
    
    This provides a graceful degradation path through multiple providers.
    """
    
    def __init__(self):
        """Initialize all providers."""
        self.hosted_provider = None
        self.ollama = OllamaProvider()
        self.fallback = LocalFallbackProvider()
        self.active_provider: LLMProvider | None = None
        
        # Try to initialize hosted provider
        try:
            self.hosted_provider = HostedProvider()
        except ValueError as e:
            logger.info(f"Hosted provider not available: {e}")
    
    async def summarize(self, stats: SummarizeStats, question: str = "") -> Dict[str, Any]:
        """Try hosted first, fall back to local on any failure."""
        # Try hosted provider first
        if self.hosted_provider:
            try:
                result = await self.hosted_provider.summarize(stats, question)
                self.active_provider = self.hosted_provider
                logger.info("CompositeProvider: Used hosted provider successfully")
                return result
            except Exception as e:
                logger.warning(
                    f"CompositeProvider: Hosted provider failed ({type(e).__name__}: {e}), "
                    "falling back to local provider"
                )
        
        # Fall back to local provider
        result = await self.fallback.summarize(stats, question)
        self.active_provider = self.fallback
        logger.info("CompositeProvider: Used local fallback")
        return result

    async def generate_sql(self, prompt: str, question: str) -> Dict[str, Any]:
        """Try hosted first, fall back to local on any failure."""
        # Try hosted provider first
        if self.hosted_provider:
            try:
                result = await self.hosted_provider.generate_sql(prompt, question)
                self.active_provider = self.hosted_provider
                logger.info("CompositeProvider: Used hosted provider for SQL successfully")
                return result
            except Exception as e:
                logger.warning(
                    f"CompositeProvider: Hosted provider SQL failed ({type(e).__name__}: {e}), "
                    "falling back to local provider"
                )
        
        # Fall back to local provider
        result = await self.fallback.generate_sql(prompt, question)
        self.active_provider = self.fallback
        logger.info("CompositeProvider: Used local fallback for SQL")
        return result
    
    def provider_name(self) -> str:
        if self.active_provider:
            return self.active_provider.provider_name()
        return "composite"
    
    def model_name(self) -> str:
        if self.active_provider:
            return self.active_provider.model_name()
        return "unknown"


def get_llm_provider() -> LLMProvider:
    """Factory function to get configured LLM provider."""
    if settings.llm_provider == "local":
        return LocalFallbackProvider()
    elif settings.llm_provider == "hosted":
        return HostedProvider()
    elif settings.llm_provider == "composite":
        return CompositeProvider()
    else:
        # Default to composite (hosted + local fallback) for best reliability
        logger.info(f"Unknown LLM provider '{settings.llm_provider}', defaulting to composite")
        return CompositeProvider()