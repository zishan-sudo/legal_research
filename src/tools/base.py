"""Abstract base class for tools."""

from abc import ABC, abstractmethod
from typing import Any


class Tool(ABC):
    """Abstract base class for all research tools."""

    @abstractmethod
    def execute(self, input_data: str, **kwargs: Any) -> dict[str, Any]:
        """Execute the tool with given input.

        Args:
            input_data: Primary input (query, URL, file_id, etc.).
            **kwargs: Additional parameters.

        Returns:
            Structured result dictionary.
        """
        ...

    @abstractmethod
    def name(self) -> str:
        """Return the tool name."""
        ...

    @abstractmethod
    def description(self) -> str:
        """Return a human-readable description of the tool."""
        ...
