"""Web page reader tool for extracting text from web pages."""

import time
from datetime import UTC, datetime
from typing import Any

import httpx
from bs4 import BeautifulSoup

from ..utils.logger import get_logger
from .base import Tool

logger = get_logger(__name__)


class WebPageReaderTool(Tool):
    """Extract text content from web pages using BeautifulSoup."""

    def __init__(
        self,
        timeout: int = 10,
        max_content_length: int = 5000,
        retry_count: int = 2,
    ) -> None:
        self.timeout = timeout
        self.max_content_length = max_content_length
        self.retry_count = retry_count

    def execute(self, input_data: str, **kwargs: Any) -> dict[str, Any]:
        """Read and extract text from a URL.

        Args:
            input_data: URL to read.

        Returns:
            Dict with url, title, content, metadata.
        """
        url = input_data.strip()
        if not url:
            return {"url": "", "title": "", "content": "", "error": "Empty URL"}

        logger.info("webpage_read_started", url=url)

        last_error: Exception | None = None

        for attempt in range(self.retry_count + 1):
            try:
                headers = {
                    "User-Agent": (
                        "Mozilla/5.0 (compatible; LegalResearchBot/2.0; "
                        "+https://github.com/legal-research-agent)"
                    )
                }

                with httpx.Client(timeout=float(self.timeout), follow_redirects=True) as client:
                    response = client.get(url, headers=headers)
                    response.raise_for_status()

                soup = BeautifulSoup(response.text, "lxml")

                # Extract title
                title = ""
                if soup.title and soup.title.string:
                    title = soup.title.string.strip()

                # Remove script and style elements
                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()

                # Extract text
                text = soup.get_text(separator="\n", strip=True)

                # Clean up whitespace
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                text = "\n".join(lines)

                # Truncate if needed
                if len(text) > self.max_content_length:
                    text = text[: self.max_content_length] + "\n\n[Content truncated]"

                word_count = len(text.split())

                logger.info(
                    "webpage_read_completed",
                    url=url,
                    title=title[:80],
                    word_count=word_count,
                )

                return {
                    "url": url,
                    "title": title,
                    "content": text,
                    "metadata": {
                        "word_count": word_count,
                        "extracted_at": datetime.now(UTC).isoformat(),
                        "truncated": len(text) >= self.max_content_length,
                    },
                }

            except (httpx.HTTPError, httpx.TimeoutException) as e:
                last_error = e
                if attempt < self.retry_count:
                    wait = 2**attempt
                    logger.warning(
                        "webpage_read_retry",
                        url=url,
                        attempt=attempt + 1,
                        error=str(e),
                    )
                    time.sleep(wait)

            except Exception as e:
                last_error = e
                logger.error("webpage_read_parse_error", url=url, error=str(e))
                break

        logger.error("webpage_read_failed", url=url, error=str(last_error))
        return {
            "url": url,
            "title": "",
            "content": "",
            "error": str(last_error),
            "metadata": {"extracted_at": datetime.now(UTC).isoformat()},
        }

    def name(self) -> str:
        return "read_webpage"

    def description(self) -> str:
        return "Read and extract text from a web page"
