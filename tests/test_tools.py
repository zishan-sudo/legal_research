"""Tests for the tool system."""

import pytest

from src.tools.base import Tool
from src.tools.web_page_reader import WebPageReaderTool
from src.tools.registry import ToolRegistry


class DummyTool(Tool):
    """A dummy tool for testing."""

    def execute(self, input_data: str, **kwargs) -> dict:
        return {"result": f"processed: {input_data}"}

    def name(self) -> str:
        return "dummy"

    def description(self) -> str:
        return "A dummy tool for testing"


class TestToolRegistry:
    """Tests for tool registration and dispatch."""

    def test_register_and_get(self):
        registry = ToolRegistry.__new__(ToolRegistry)
        registry._tools = {}
        dummy = DummyTool()
        registry.register(dummy)
        assert registry.get("dummy") is dummy

    def test_get_nonexistent(self):
        registry = ToolRegistry.__new__(ToolRegistry)
        registry._tools = {}
        assert registry.get("nonexistent") is None

    def test_execute_tool(self):
        registry = ToolRegistry.__new__(ToolRegistry)
        registry._tools = {}
        registry.register(DummyTool())
        result = registry.execute("dummy", "test input")
        assert result["result"] == "processed: test input"

    def test_execute_missing_tool(self):
        registry = ToolRegistry.__new__(ToolRegistry)
        registry._tools = {}
        with pytest.raises(ValueError, match="not found"):
            registry.execute("missing", "input")

    def test_list_tools(self):
        registry = ToolRegistry.__new__(ToolRegistry)
        registry._tools = {}
        registry.register(DummyTool())
        assert "dummy" in registry.list_tools()


class TestWebPageReader:
    """Tests for the web page reader tool."""

    def test_empty_url(self):
        reader = WebPageReaderTool()
        result = reader.execute("")
        assert result.get("error")

    def test_name_and_description(self):
        reader = WebPageReaderTool()
        assert reader.name() == "read_webpage"
        assert "web page" in reader.description().lower()
