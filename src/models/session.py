"""Research session model."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from .finding import Finding
from .task import ResearchTask


@dataclass
class ResearchSession:
    """Represents a complete research session."""

    session_id: str = field(default_factory=lambda: str(uuid4()))
    goal: str = ""
    tasks: list[ResearchTask] = field(default_factory=list)
    findings: dict[str, Finding] = field(default_factory=dict)

    # Session metadata
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None

    # Context management
    context_compactions: int = 0
    total_tokens_used: int = 0

    # State
    current_task_index: int = 0
    replanning_count: int = 0

    # LangFuse session ID
    langfuse_session_id: str = field(default_factory=lambda: str(uuid4()))

    # Event log
    events: list[dict] = field(default_factory=list)

    def add_task(self, task: ResearchTask) -> None:
        """Add task to session."""
        self.tasks.append(task)

    def add_finding(self, finding: Finding) -> None:
        """Add finding to session."""
        self.findings[finding.id] = finding

        for task in self.tasks:
            if task.id == finding.task_id:
                task.findings.append(finding.id)
                break

    def get_task_by_id(self, task_id: str) -> ResearchTask | None:
        """Retrieve task by ID."""
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def get_pending_tasks(self) -> list[ResearchTask]:
        """Get all pending tasks respecting dependencies."""
        completed_ids = {t.id for t in self.tasks if t.status == "completed"}
        pending = []

        for task in self.tasks:
            if task.status == "pending":
                if all(dep in completed_ids for dep in task.depends_on):
                    pending.append(task)

        return pending

    def get_breadth_tasks(self) -> list[ResearchTask]:
        """Get all breadth tasks."""
        return [t for t in self.tasks if t.type == "breadth"]

    def get_depth_tasks(self) -> list[ResearchTask]:
        """Get all depth tasks."""
        return [t for t in self.tasks if t.type == "depth"]

    def log_event(self, event_type: str, **kwargs: object) -> None:
        """Log a session event."""
        self.events.append(
            {
                "type": event_type,
                "timestamp": datetime.now(UTC).isoformat(),
                **kwargs,
            }
        )

    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "session_id": self.session_id,
            "goal": self.goal,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "tasks": [t.to_dict() for t in self.tasks],
            "findings": {fid: f.to_dict() for fid, f in self.findings.items()},
            "events": self.events,
            "stats": {
                "total_tasks": len(self.tasks),
                "completed_tasks": sum(1 for t in self.tasks if t.status == "completed"),
                "failed_tasks": sum(1 for t in self.tasks if t.status == "failed"),
                "total_findings": len(self.findings),
                "context_compactions": self.context_compactions,
                "total_tokens_used": self.total_tokens_used,
                "replanning_count": self.replanning_count,
            },
            "langfuse_session_id": self.langfuse_session_id,
        }
