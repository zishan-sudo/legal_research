"""Context pruning strategies."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..utils.logger import get_logger

if TYPE_CHECKING:
    from .manager import ContextItem

logger = get_logger(__name__)


class ContextPruner:
    """Implements context pruning strategies inspired by Anthropic patterns."""

    def remove_stale_tool_calls(
        self,
        messages: list[ContextItem],
        keep_recent: int = 5,
    ) -> list[ContextItem]:
        """Remove old tool call results, keeping only the most recent.

        Args:
            messages: List of context items.
            keep_recent: Number of recent tool outputs to keep.

        Returns:
            Pruned list of context items.
        """
        tool_items = [m for m in messages if m.role == "tool"]

        if len(tool_items) <= keep_recent:
            return messages

        # Sort by timestamp descending, keep recent
        tool_items.sort(key=lambda x: x.timestamp, reverse=True)
        kept_tools = tool_items[:keep_recent]
        removed_count = len(tool_items) - keep_recent

        logger.info(
            "stale_tool_calls_removed",
            removed=removed_count,
            kept=keep_recent,
        )

        # Reconstruct in original order
        kept_set = set(id(t) for t in kept_tools)
        result = []
        for m in messages:
            if m.role == "tool" and id(m) not in kept_set:
                continue
            result.append(m)

        return result

    def truncate_messages(
        self,
        messages: list[ContextItem],
        max_count: int = 10,
    ) -> list[ContextItem]:
        """Keep only the most recent N messages.

        Args:
            messages: List of context items.
            max_count: Maximum messages to keep.

        Returns:
            Truncated list.
        """
        if len(messages) <= max_count:
            return messages

        removed = len(messages) - max_count
        logger.info("messages_truncated", removed=removed, kept=max_count)
        return messages[-max_count:]
