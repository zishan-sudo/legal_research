"""Tests for the planner and data models."""

import pytest

from src.models.finding import Finding
from src.models.session import ResearchSession
from src.models.task import ResearchTask
from src.utils.validators import validate_goal


class TestResearchTask:
    """Tests for the ResearchTask model."""

    def test_create_task(self):
        task = ResearchTask(
            id="task1",
            description="Search for GDPR overview",
            type="breadth",
        )
        assert task.status == "pending"
        assert task.started_at is None

    def test_mark_started(self):
        task = ResearchTask(id="t1", description="test", type="breadth")
        task.mark_started()
        assert task.status == "in_progress"
        assert task.started_at is not None

    def test_mark_completed(self):
        task = ResearchTask(id="t1", description="test", type="breadth")
        task.mark_completed()
        assert task.status == "completed"
        assert task.completed_at is not None

    def test_mark_failed(self):
        task = ResearchTask(id="t1", description="test", type="breadth")
        task.mark_failed("API error")
        assert task.status == "failed"
        assert task.error == "API error"

    def test_to_dict(self):
        task = ResearchTask(id="t1", description="test", type="breadth", priority="high")
        d = task.to_dict()
        assert d["id"] == "t1"
        assert d["type"] == "breadth"
        assert d["priority"] == "high"


class TestFinding:
    """Tests for the Finding model."""

    def test_create_finding(self):
        finding = Finding(
            id="f1",
            task_id="t1",
            claim="GDPR Article 22 covers automated decisions",
            evidence="Article 22(1) states...",
            source="https://eur-lex.europa.eu",
            confidence=0.9,
        )
        assert finding.confidence == 0.9

    def test_to_compressed_str(self):
        finding = Finding(
            id="f1",
            task_id="t1",
            claim="Test claim",
            evidence="Test evidence",
            source="https://example.com",
            confidence=0.8,
        )
        compressed = finding.to_compressed_str()
        assert "f1" in compressed
        assert "Test claim" in compressed

    def test_to_citation(self):
        finding = Finding(
            id="f1",
            task_id="t1",
            claim="Test",
            evidence="Test",
            source="https://example.com",
            confidence=0.8,
        )
        citation = finding.to_citation(1)
        assert citation == "[1] https://example.com"


class TestResearchSession:
    """Tests for the ResearchSession model."""

    def test_create_session(self):
        session = ResearchSession(goal="Test goal")
        assert session.goal == "Test goal"
        assert len(session.tasks) == 0

    def test_add_task(self):
        session = ResearchSession(goal="Test")
        task = ResearchTask(id="t1", description="test", type="breadth")
        session.add_task(task)
        assert len(session.tasks) == 1

    def test_add_finding(self):
        session = ResearchSession(goal="Test")
        task = ResearchTask(id="t1", description="test", type="breadth")
        session.add_task(task)

        finding = Finding(
            id="f1", task_id="t1", claim="c", evidence="e",
            source="s", confidence=0.5,
        )
        session.add_finding(finding)
        assert len(session.findings) == 1
        assert "f1" in session.tasks[0].findings

    def test_get_pending_tasks(self):
        session = ResearchSession(goal="Test")
        t1 = ResearchTask(id="t1", description="first", type="breadth")
        t2 = ResearchTask(id="t2", description="second", type="depth", depends_on=["t1"])
        session.add_task(t1)
        session.add_task(t2)

        pending = session.get_pending_tasks()
        assert len(pending) == 1
        assert pending[0].id == "t1"

        t1.mark_completed()
        pending = session.get_pending_tasks()
        assert len(pending) == 1
        assert pending[0].id == "t2"

    def test_to_dict(self):
        session = ResearchSession(goal="Test")
        d = session.to_dict()
        assert "session_id" in d
        assert d["goal"] == "Test"
        assert "stats" in d


class TestValidators:
    """Tests for input validation."""

    def test_validate_goal_valid(self):
        result = validate_goal("Research GDPR requirements for AI systems")
        assert "GDPR" in result

    def test_validate_goal_empty(self):
        with pytest.raises(ValueError, match="empty"):
            validate_goal("")

    def test_validate_goal_too_short(self):
        with pytest.raises(ValueError, match="too short"):
            validate_goal("hi")

    def test_validate_goal_too_long(self):
        with pytest.raises(ValueError, match="too long"):
            validate_goal("x" * 2001)

    def test_validate_goal_strips_whitespace(self):
        result = validate_goal("  Research GDPR  ")
        assert result == "Research GDPR"
