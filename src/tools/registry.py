"""Tool registration and dispatch system."""

from typing import Any

from ..utils.config import get_config
from ..utils.logger import get_logger
from .base import Tool
from .web_page_reader import WebPageReaderTool
from .web_search import WebSearchTool

logger = get_logger(__name__)


class ToolRegistry:
    """Registry for managing and dispatching tools."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}
        self._register_default_tools()

    def _register_default_tools(self) -> None:
        """Register the default set of tools from config."""
        config = get_config()

        # Web search (Tavily)
        if config.tavily_api_key:
            self.register(
                WebSearchTool(
                    api_key=config.tavily_api_key,
                    max_results=config.web_search_max_results,
                    search_depth=config.web_search_depth,
                    timeout=config.web_search_timeout,
                )
            )
        else:
            logger.warning("tavily_api_key_missing", msg="Web search tool not available")

        # Web page reader
        self.register(
            WebPageReaderTool(
                timeout=config.doc_reader_timeout,
                max_content_length=config.doc_reader_max_length,
                retry_count=config.doc_reader_retry_count,
            )
        )

    def register(self, tool: Tool) -> None:
        """Register a tool.

        Args:
            tool: Tool instance to register.
        """
        self._tools[tool.name()] = tool
        logger.info("tool_registered", tool_name=tool.name())

    def get(self, name: str) -> Tool | None:
        """Get a tool by name.

        Args:
            name: Tool name.

        Returns:
            Tool instance or None.
        """
        return self._tools.get(name)

    def execute(self, tool_name: str, input_data: str, **kwargs: Any) -> dict[str, Any]:
        """Execute a tool by name.

        Args:
            tool_name: Name of the tool.
            input_data: Primary input.
            **kwargs: Additional parameters.

        Returns:
            Tool result dict.

        Raises:
            ValueError: If tool not found.
        """
        tool = self._tools.get(tool_name)
        if tool is None:
            raise ValueError(f"Tool '{tool_name}' not found. Available: {list(self._tools.keys())}")

        logger.info("tool_executing", tool_name=tool_name, input=input_data[:100])

        try:
            result = tool.execute(input_data, **kwargs)
            logger.info("tool_executed", tool_name=tool_name)
            return result
        except Exception as e:
            logger.error("tool_execution_failed", tool_name=tool_name, error=str(e))
            return {"error": str(e), "tool": tool_name}

    def list_tools(self) -> list[str]:
        """List all registered tool names."""
        return list(self._tools.keys())

    def get_tools_description(self) -> str:
        """Get a formatted description of all available tools."""
        lines = []
        for name, tool in self._tools.items():
            lines.append(f"- {name}: {tool.description()}")
        return "\n".join(lines)

    def get_openai_tools(self) -> list[dict]:
        """Generate OpenAI function calling tool definitions.

        Returns:
            List of tool definitions in OpenAI function calling format.
        """
        tools = []
        for name, tool in self._tools.items():
            tools.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool.description(),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "input": {
                                "type": "string",
                                "description": "The input query, URL, or data for the tool",
                            }
                        },
                        "required": ["input"],
                    },
                },
            })
        return tools
