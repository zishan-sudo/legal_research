"""Planner: decomposes goals into structured task plans."""

import json
from uuid import uuid4

from ..context.manager import ContextManager
from ..llm.client import OpenAIClient
from ..llm.prompts import PLANNER_SYSTEM_PROMPT, PLANNER_USER_PROMPT, REPLAN_PROMPT
from ..models.task import ResearchTask
from ..utils.logger import get_logger

logger = get_logger(__name__)


class Planner:
    """Decomposes goals into structured task plans using LLM."""

    def __init__(self, llm_client: OpenAIClient, context_manager: ContextManager) -> None:
        self.llm = llm_client
        self.context = context_manager

    def plan(self, goal: str) -> list[ResearchTask]:
        """Decompose goal into 3-8 structured tasks.

        Args:
            goal: Research goal string.

        Returns:
            List of ResearchTask objects.

        Raises:
            ValueError: If plan parsing fails.
        """
        logger.info("planning_started", goal=goal)

        messages = [{"role": "user", "content": PLANNER_USER_PROMPT.format(goal=goal)}]

        response = self.llm.generate(
            messages=messages,
            system_prompt=PLANNER_SYSTEM_PROMPT,
            response_format="json",
            max_tokens=2000,
            temperature=0.7,
            reasoning_effort="medium",
            trace_name="planning",
            metadata={"role": "planner", "goal": goal},
        )

        try:
            task_data = json.loads(response)
            tasks = self._parse_task_json(task_data)
        except json.JSONDecodeError as e:
            logger.error("plan_parse_failed", error=str(e), response=response[:500])
            raise ValueError(f"Failed to parse plan JSON: {e}") from e

        self._validate_plan(tasks)

        logger.info("planning_completed", task_count=len(tasks))
        return tasks

    def replan(
        self,
        goal: str,
        completed_tasks: list[ResearchTask],
        findings: str,
        remaining_tasks: list[ResearchTask],
    ) -> list[ResearchTask]:
        """Update plan based on intermediate findings.

        Args:
            goal: Original research goal.
            completed_tasks: Tasks already completed.
            findings: Compressed findings summary.
            remaining_tasks: Tasks still pending.

        Returns:
            Updated list of pending tasks.
        """
        logger.info("replanning_started")

        completed_str = "\n".join(
            [f"- {t.description} ({t.status})" for t in completed_tasks]
        )
        remaining_str = "\n".join(
            [f"- {t.description}" for t in remaining_tasks]
        ) or "None"

        messages = [
            {
                "role": "user",
                "content": REPLAN_PROMPT.format(
                    goal=goal,
                    completed_tasks=completed_str,
                    findings=findings,
                    remaining_tasks=remaining_str,
                ),
            }
        ]

        response = self.llm.generate(
            messages=messages,
            system_prompt=PLANNER_SYSTEM_PROMPT,
            response_format="json",
            max_tokens=2000,
            temperature=0.7,
            reasoning_effort="medium",
            trace_name="replanning",
            metadata={"role": "planner", "phase": "replan"},
        )

        try:
            task_data = json.loads(response)
            new_tasks = self._parse_task_json(task_data)
        except json.JSONDecodeError as e:
            logger.error("replan_parse_failed", error=str(e))
            return remaining_tasks  # fallback: keep existing plan

        logger.info(
            "replanning_completed",
            new_task_count=len(new_tasks),
        )
        return new_tasks

    def _parse_task_json(self, data: dict) -> list[ResearchTask]:
        """Parse JSON into ResearchTask objects."""
        tasks = []
        for task_dict in data.get("tasks", []):
            task = ResearchTask(
                id=task_dict.get("id", f"task_{uuid4().hex[:8]}"),
                description=task_dict["description"],
                type=task_dict.get("type", "breadth"),
                depends_on=task_dict.get("depends_on", []),
                priority=task_dict.get("priority", "medium"),
                status="pending",
            )
            tasks.append(task)
        return tasks

    def _validate_plan(self, tasks: list[ResearchTask]) -> None:
        """Validate task plan for structural correctness."""
        if len(tasks) < 1:
            raise ValueError("Plan must contain at least 1 task.")

        if len(tasks) < 3:
            logger.warning("task_count_low", count=len(tasks))
        if len(tasks) > 8:
            logger.warning("task_count_high", count=len(tasks))

        # Check dependencies reference valid task IDs
        task_ids = {t.id for t in tasks}
        for task in tasks:
            for dep in task.depends_on:
                if dep not in task_ids:
                    logger.warning(
                        "invalid_dependency",
                        task_id=task.id,
                        missing_dep=dep,
                    )
                    task.depends_on.remove(dep)

        # Check at least one breadth task
        has_breadth = any(t.type == "breadth" for t in tasks)
        if not has_breadth:
            logger.warning("no_breadth_tasks")
