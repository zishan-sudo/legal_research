"""Tests for context management."""


from src.context.manager import ContextItem, ContextManager
from src.context.memory import ExternalMemory
from src.context.pruner import ContextPruner
from src.context.token_counter import count_messages_tokens, count_tokens


class TestTokenCounter:
    """Tests for token counting utilities."""

    def test_count_tokens_empty(self):
        assert count_tokens("") == 0

    def test_count_tokens_simple(self):
        tokens = count_tokens("Hello world")
        assert tokens > 0
        assert tokens < 10

    def test_count_tokens_long_text(self):
        text = "This is a longer piece of text that should have more tokens. " * 10
        tokens = count_tokens(text)
        assert tokens > 50

    def test_count_messages_tokens(self):
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello!"},
        ]
        tokens = count_messages_tokens(messages)
        assert tokens > 10


class TestExternalMemory:
    """Tests for external memory store."""

    def test_store_and_retrieve(self):
        mem = ExternalMemory()
        key = mem.store(content="GDPR Article 22 covers automated decisions", task_id="task1")
        assert key.startswith("mem_")
        assert mem.size == 1

    def test_retrieve_by_keyword(self):
        mem = ExternalMemory()
        mem.store(content="GDPR Article 22 covers automated decisions", task_id="task1")
        mem.store(content="CCPA provides consumer privacy rights", task_id="task2")

        result = mem.retrieve("GDPR automated decisions")
        assert "GDPR" in result

    def test_retrieve_empty(self):
        mem = ExternalMemory()
        result = mem.retrieve("anything")
        assert result == ""

    def test_get_by_key(self):
        mem = ExternalMemory()
        key = mem.store(content="Full content here", task_id="task1")
        assert mem.get(key) == "Full content here"
        assert mem.get("nonexistent") is None


class TestContextPruner:
    """Tests for context pruning."""

    def _make_item(self, role: str = "tool", timestamp: float = 0.0) -> ContextItem:
        return ContextItem(
            content="test content",
            role=role,
            token_count=10,
            priority=50,
            timestamp=timestamp,
        )

    def test_remove_stale_tool_calls_keeps_recent(self):
        pruner = ContextPruner()
        items = [self._make_item(role="tool", timestamp=float(i)) for i in range(10)]
        result = pruner.remove_stale_tool_calls(items, keep_recent=5)
        assert len(result) == 5

    def test_remove_stale_preserves_non_tool(self):
        pruner = ContextPruner()
        items = [
            self._make_item(role="user", timestamp=0.0),
            self._make_item(role="tool", timestamp=1.0),
            self._make_item(role="tool", timestamp=2.0),
            self._make_item(role="assistant", timestamp=3.0),
        ]
        result = pruner.remove_stale_tool_calls(items, keep_recent=1)
        # Should keep: user, 1 tool (most recent), assistant = 3
        assert len(result) == 3

    def test_truncate_messages(self):
        pruner = ContextPruner()
        items = [self._make_item(timestamp=float(i)) for i in range(20)]
        result = pruner.truncate_messages(items, max_count=5)
        assert len(result) == 5


class TestContextManager:
    """Tests for the hybrid context manager."""

    def test_set_goal(self):
        mgr = ContextManager(max_tokens=10000)
        mgr.set_goal("Research GDPR")
        assert "goal" in mgr.pinned
        assert mgr.get_current_tokens() > 0

    def test_add_message(self):
        mgr = ContextManager(max_tokens=100000)
        mgr.add_message("user", "Hello")
        assert len(mgr.messages) == 1

    def test_fill_rate(self):
        mgr = ContextManager(max_tokens=10000)
        mgr.set_goal("Test goal")
        rate = mgr.get_fill_rate()
        assert 0.0 < rate < 1.0

    def test_get_context_for_llm(self):
        mgr = ContextManager(max_tokens=100000)
        mgr.set_goal("Research GDPR")
        mgr.set_current_task("Search for GDPR overview")
        mgr.add_message("user", "Execute task")
        context = mgr.get_context_for_llm()
        assert len(context) >= 3  # goal + current_task + message

    def test_large_output_converted_to_file(self):
        mgr = ContextManager(max_tokens=100000)
        mgr.file_threshold = 10  # Very low threshold for testing
        mgr.add_message("tool", "A" * 1000, metadata={"task_id": "t1"})
        assert len(mgr.context_files) == 1

    def test_compaction_triggers(self):
        mgr = ContextManager(max_tokens=500)  # Very small context
        mgr.set_goal("Test")
        for i in range(20):
            mgr.add_message("tool", f"Result {i} " * 20)
        assert mgr.compaction_count > 0
