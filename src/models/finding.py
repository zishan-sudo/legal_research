"""Finding model for structured research results."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class Finding:
    """Structured finding extracted from tool results."""

    id: str
    task_id: str
    claim: str
    evidence: str
    source: str
    confidence: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "id": self.id,
            "task_id": self.task_id,
            "claim": self.claim,
            "evidence": self.evidence,
            "source": self.source,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }

    def to_compressed_str(self) -> str:
        """Compact string representation for context."""
        return (
            f"{self.id}: {self.claim} "
            f"(Source: {self.source}, Confidence: {self.confidence:.2f})"
        )

    def to_citation(self, index: int) -> str:
        """Format as citation for final report."""
        return f"[{index}] {self.source}"
