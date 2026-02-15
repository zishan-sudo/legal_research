"""Research task model."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal

TaskType = Literal["breadth", "depth", "synthesis"]
TaskStatus = Literal["pending", "in_progress", "completed", "failed", "skipped"]
TaskPriority = Literal["high", "medium", "low"]


@dataclass
class ResearchTask:
    """Represents a single research task in the plan."""

    id: str
    description: str
    type: TaskType
    depends_on: list[str] = field(default_factory=list)
    priority: TaskPriority = "medium"
    status: TaskStatus = "pending"

    # Execution metadata
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None

    # Results
    tool_calls: list[dict] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)

    # LangFuse trace IDs
    trace_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "id": self.id,
            "description": self.description,
            "type": self.type,
            "depends_on": self.depends_on,
            "priority": self.priority,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error": self.error,
            "tool_calls_count": len(self.tool_calls),
            "findings_count": len(self.findings),
            "trace_ids": self.trace_ids,
        }

    def mark_started(self) -> None:
        """Mark task as started."""
        self.status = "in_progress"
        self.started_at = datetime.now(UTC)

    def mark_completed(self) -> None:
        """Mark task as completed."""
        self.status = "completed"
        self.completed_at = datetime.now(UTC)

    def mark_failed(self, error: str) -> None:
        """Mark task as failed with error message."""
        self.status = "failed"
        self.error = error
        self.completed_at = datetime.now(UTC)
