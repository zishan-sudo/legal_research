"""Tavily API web search tool."""

import time
from datetime import UTC, datetime
from typing import Any

import httpx

from ..utils.logger import get_logger
from .base import Tool

logger = get_logger(__name__)


class WebSearchTool(Tool):
    """Web search using Tavily API with retry logic."""

    BASE_URL = "https://api.tavily.com/search"

    def __init__(
        self,
        api_key: str,
        max_results: int = 5,
        search_depth: str = "basic",
        timeout: int = 30,
    ) -> None:
        if not api_key:
            raise ValueError("TAVILY_API_KEY is required for web search.")
        self.api_key = api_key
        self.max_results = max_results
        self.search_depth = search_depth
        self.timeout = timeout

    def execute(self, input_data: str, **kwargs: Any) -> dict[str, Any]:
        """Execute web search.

        Args:
            input_data: Search query string.

        Returns:
            Dict with results, query, timestamp.
        """
        query = input_data.strip()
        if not query:
            return {"results": [], "query": "", "timestamp": datetime.now(UTC).isoformat()}

        logger.info("web_search_started", query=query)

        max_retries = 3
        last_error: Exception | None = None

        for attempt in range(max_retries):
            try:
                payload = {
                    "api_key": self.api_key,
                    "query": query,
                    "max_results": self.max_results,
                    "search_depth": self.search_depth,
                }

                with httpx.Client(timeout=float(self.timeout)) as client:
                    response = client.post(self.BASE_URL, json=payload)
                    response.raise_for_status()
                    data = response.json()

                results = []
                for item in data.get("results", []):
                    results.append(
                        {
                            "title": item.get("title", ""),
                            "url": item.get("url", ""),
                            "content": item.get("content", ""),
                            "score": item.get("score", 0.0),
                            "published_date": item.get("published_date", ""),
                        }
                    )

                logger.info("web_search_completed", query=query, result_count=len(results))

                return {
                    "results": results,
                    "query": query,
                    "timestamp": datetime.now(UTC).isoformat(),
                }

            except (httpx.HTTPError, httpx.TimeoutException) as e:
                last_error = e
                wait = 2**attempt  # exponential backoff: 1s, 2s, 4s
                logger.warning(
                    "web_search_retry",
                    query=query,
                    attempt=attempt + 1,
                    error=str(e),
                    wait_seconds=wait,
                )
                time.sleep(wait)

        logger.error("web_search_failed", query=query, error=str(last_error))
        return {
            "results": [],
            "query": query,
            "error": str(last_error),
            "timestamp": datetime.now(UTC).isoformat(),
        }

    def name(self) -> str:
        return "web_search"

    def description(self) -> str:
        return "Search the web for current information using Tavily API"
