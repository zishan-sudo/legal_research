"""Hybrid context manager combining Anthropic, Cursor, and Windsurf patterns."""

import time
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from ..utils.config import get_config
from ..utils.logger import get_logger
from .memory import ExternalMemory
from .pruner import ContextPruner
from .token_counter import count_tokens

logger = get_logger(__name__)


@dataclass
class ContextItem:
    """Single item in context."""

    content: str
    role: str  # "system", "user", "assistant", "tool"
    metadata: dict[str, Any] = field(default_factory=dict)
    token_count: int = 0
    priority: int = 50
    timestamp: float = field(default_factory=time.time)


class ContextManager:
    """Hybrid context management combining best practices.

    - Pinned context (goal, current task) always included
    - File-based context for large tool outputs (Cursor pattern)
    - Proactive compaction at 70% fill (Anthropic pattern)
    - External memory for archived results
    """

    def __init__(self, max_tokens: int | None = None) -> None:
        config = get_config()
        self.max_tokens = max_tokens or config.llm_max_context_tokens
        self.max_fill_rate = config.context_max_fill_rate
        self.max_fill_tokens = int(self.max_tokens * self.max_fill_rate)
        self.file_threshold = config.context_file_threshold_tokens
        self.keep_recent_messages = config.context_keep_recent_messages
        self.keep_recent_tools = config.context_keep_recent_tool_calls

        # Storage
        self.pinned: dict[str, ContextItem] = {}
        self.messages: list[ContextItem] = []
        self.context_files: dict[str, str] = {}

        # External memory
        self.memory = ExternalMemory()

        # Pruning
        self.pruner = ContextPruner()

        # Stats
        self.compaction_count = 0

        # Session
        self._session_id: str | None = None

    def set_goal(self, goal: str) -> None:
        """Pin the research goal."""
        self.pinned["goal"] = ContextItem(
            content=f"RESEARCH GOAL: {goal}",
            role="system",
            metadata={"type": "goal"},
            token_count=count_tokens(f"RESEARCH GOAL: {goal}"),
            priority=100,
            timestamp=time.time(),
        )

    def set_current_task(self, task_description: str) -> None:
        """Update current task (pinned)."""
        content = f"CURRENT TASK: {task_description}"
        self.pinned["current_task"] = ContextItem(
            content=content,
            role="system",
            metadata={"type": "current_task"},
            token_count=count_tokens(content),
            priority=90,
            timestamp=time.time(),
        )

    def set_task_plan(self, plan_summary: str) -> None:
        """Pin the current task plan summary."""
        content = f"TASK PLAN:\n{plan_summary}"
        self.pinned["task_plan"] = ContextItem(
            content=content,
            role="system",
            metadata={"type": "task_plan"},
            token_count=count_tokens(content),
            priority=85,
            timestamp=time.time(),
        )

    def set_session_id(self, session_id: str) -> None:
        """Set the LangFuse session ID."""
        self._session_id = session_id

    @property
    def session_id(self) -> str | None:
        return self._session_id

    def add_message(
        self,
        role: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Add message to context, converting large outputs to file references."""
        token_count = count_tokens(content)
        meta = metadata or {}

        # Convert large tool outputs to file references (Cursor pattern)
        if token_count > self.file_threshold and role == "tool":
            file_id = self._convert_to_file(content, meta)
            summary = self._summarize_for_file(content)
            content = f"[Large output stored as {file_id}]: {summary}"
            token_count = count_tokens(content)

        item = ContextItem(
            content=content,
            role=role,
            metadata=meta,
            token_count=token_count,
            priority=self._compute_priority(role, meta),
            timestamp=time.time(),
        )

        self.messages.append(item)

        # Check if compaction needed
        if self.should_compact():
            self.compact()

    def compact(self) -> None:
        """Proactive context compaction."""
        before_tokens = self.get_current_tokens()
        logger.info(
            "context_compaction_started",
            current_tokens=before_tokens,
            fill_rate=f"{self.get_fill_rate():.1%}",
        )

        # 1. Remove stale tool calls
        self.messages = self.pruner.remove_stale_tool_calls(
            self.messages, keep_recent=self.keep_recent_tools
        )

        # 2. Archive low-priority items to external memory
        self.messages = self._archive_low_priority(self.messages)

        # 3. Truncate old messages
        self.messages = self.pruner.truncate_messages(
            self.messages, max_count=self.keep_recent_messages
        )

        after_tokens = self.get_current_tokens()
        saved = before_tokens - after_tokens
        self.compaction_count += 1

        logger.info(
            "context_compaction_completed",
            tokens_before=before_tokens,
            tokens_after=after_tokens,
            tokens_saved=saved,
            compaction_count=self.compaction_count,
        )

    def get_context_for_llm(self) -> list[dict[str, str]]:
        """Assemble final context for an LLM call.

        Order:
        1. Pinned items (goal, task plan, current task)
        2. Relevant memories
        3. Recent messages
        """
        context: list[dict[str, str]] = []

        # 1. Pinned items
        for key in ["goal", "task_plan", "current_task"]:
            if key in self.pinned:
                context.append(
                    {
                        "role": self.pinned[key].role,
                        "content": self.pinned[key].content,
                    }
                )

        # 2. Relevant memories
        if "current_task" in self.pinned:
            memories = self.memory.retrieve(
                query=self.pinned["current_task"].content, top_k=3
            )
            if memories:
                context.append(
                    {
                        "role": "system",
                        "content": f"RELEVANT CONTEXT FROM PREVIOUS TASKS:\n{memories}",
                    }
                )

        # 3. Recent messages
        recent = self.messages[-self.keep_recent_messages :]
        for item in recent:
            context.append({"role": item.role, "content": item.content})

        return context

    def should_compact(self) -> bool:
        """Check if compaction is needed."""
        return self.get_current_tokens() > self.max_fill_tokens

    def get_current_tokens(self) -> int:
        """Calculate current total token usage."""
        total = sum(item.token_count for item in self.pinned.values())
        total += sum(item.token_count for item in self.messages)
        return total

    def get_fill_rate(self) -> float:
        """Get context fill rate (0.0 - 1.0)."""
        return self.get_current_tokens() / self.max_tokens

    def read_context_file(self, file_id: str) -> str | None:
        """Read a context file by ID.

        Args:
            file_id: The file reference ID.

        Returns:
            Full content or None.
        """
        return self.context_files.get(file_id)

    # ── Private helpers ──────────────────────────────────────────

    def _convert_to_file(self, content: str, metadata: dict[str, Any]) -> str:
        """Convert large content to a file reference."""
        file_id = f"ctx_file_{uuid4().hex[:8]}"
        self.context_files[file_id] = content
        logger.info(
            "content_converted_to_file",
            file_id=file_id,
            original_tokens=count_tokens(content),
        )
        return file_id

    @staticmethod
    def _summarize_for_file(content: str, max_length: int = 200) -> str:
        """Generate a truncation-based summary for a file reference."""
        return content[:max_length] + "..." if len(content) > max_length else content

    @staticmethod
    def _compute_priority(role: str, metadata: dict[str, Any]) -> int:
        """Compute priority score for a context item."""
        if role == "system":
            return 80
        if role == "tool":
            return 50
        return 40

    def _archive_low_priority(self, messages: list[ContextItem]) -> list[ContextItem]:
        """Archive low-priority tool items to external memory."""
        kept: list[ContextItem] = []
        for item in messages:
            if item.priority < 40 and item.role == "tool":
                self.memory.store(
                    content=item.content,
                    task_id=item.metadata.get("task_id", ""),
                    metadata=item.metadata,
                    timestamp=item.timestamp,
                )
                logger.debug("item_archived", role=item.role)
            else:
                kept.append(item)
        return kept
