"""Session state management for the agent."""

from enum import StrEnum


class AgentPhase(StrEnum):
    """Current phase of the agent."""

    IDLE = "idle"
    PLANNING = "planning"
    EXECUTING_BREADTH = "executing_breadth"
    REPLANNING = "replanning"
    EXECUTING_DEPTH = "executing_depth"
    SYNTHESIZING = "synthesizing"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentState:
    """Tracks the current state of the agent for UI updates."""

    def __init__(self) -> None:
        self.phase: AgentPhase = AgentPhase.IDLE
        self.current_task_id: str | None = None
        self.current_task_num: int = 0
        self.total_tasks: int = 0
        self.status_message: str = ""
        self.role: str = ""  # "planner", "worker", "synthesizer"

        # Callbacks for UI updates
        self._callbacks: list = []

    def register_callback(self, callback: object) -> None:
        """Register a callback for state changes."""
        self._callbacks.append(callback)

    def update(
        self,
        phase: AgentPhase | None = None,
        task_id: str | None = None,
        task_num: int | None = None,
        total_tasks: int | None = None,
        status_message: str | None = None,
        role: str | None = None,
    ) -> None:
        """Update state and notify callbacks."""
        if phase is not None:
            self.phase = phase
        if task_id is not None:
            self.current_task_id = task_id
        if task_num is not None:
            self.current_task_num = task_num
        if total_tasks is not None:
            self.total_tasks = total_tasks
        if status_message is not None:
            self.status_message = status_message
        if role is not None:
            self.role = role

        for cb in self._callbacks:
            try:
                cb(self)
            except Exception:
                pass
