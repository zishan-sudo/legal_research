"""Agent orchestrator: main control loop coordinating all components."""

import json
from datetime import UTC, datetime
from pathlib import Path

from ..context.manager import ContextManager
from ..llm.client import OpenAIClient
from ..models.session import ResearchSession
from ..models.task import ResearchTask
from ..tools.registry import ToolRegistry
from ..utils.config import get_config
from ..utils.logger import get_logger
from .executor import Executor
from .planner import Planner
from .state import AgentPhase, AgentState
from .synthesizer import Synthesizer

logger = get_logger(__name__)


class AgentOrchestrator:
    """Main orchestrator coordinating planner, executor, synthesizer.

    Implements the single-agent multi-role pattern:
    Goal → Plan → Execute (breadth) → Replan → Execute (depth) → Synthesize
    """

    def __init__(
        self,
        llm_client: OpenAIClient,
        context_manager: ContextManager,
        tool_registry: ToolRegistry,
        max_replanning: int | None = None,
    ) -> None:
        config = get_config()
        self.llm = llm_client
        self.context = context_manager
        self.tools = tool_registry
        self.max_replanning = max_replanning or config.max_replanning_rounds

        # Initialize role handlers
        self.planner = Planner(llm_client, context_manager)
        self.executor = Executor(llm_client, context_manager, tool_registry)
        self.synthesizer = Synthesizer(llm_client, context_manager)

        # State
        self.session: ResearchSession | None = None
        self.agent_state = AgentState()

    def research(self, goal: str) -> dict:
        """Main research flow.

        Args:
            goal: High-level research goal.

        Returns:
            Dict with final_report, session data, transcript.
        """
        logger.info("research_started", goal=goal)

        # 1. Initialize session
        self.session = ResearchSession(goal=goal)
        self.context.set_goal(goal)
        self.context.set_session_id(self.session.langfuse_session_id)
        self.llm.set_session_id(self.session.langfuse_session_id)
        self.session.log_event("goal_received", goal=goal)

        try:
            # 2. Planning phase
            self.agent_state.update(
                phase=AgentPhase.PLANNING,
                role="planner",
                status_message="🗺️ PLANNER MODE: Decomposing goal into tasks...",
            )
            self._planning_phase(goal)

            # 3. Execution phase: breadth first
            self.agent_state.update(
                phase=AgentPhase.EXECUTING_BREADTH,
                role="worker",
                status_message="🔧 WORKER MODE: Executing breadth tasks...",
            )
            self._execution_phase("breadth")

            # 4. Replanning after breadth
            if self.session.replanning_count < self.max_replanning:
                self.agent_state.update(
                    phase=AgentPhase.REPLANNING,
                    role="planner",
                    status_message="🗺️ PLANNER MODE: Replanning based on findings...",
                )
                self._replanning_phase()

            # 5. Execution phase: depth
            self.agent_state.update(
                phase=AgentPhase.EXECUTING_DEPTH,
                role="worker",
                status_message="🔧 WORKER MODE: Executing depth tasks...",
            )
            self._execution_phase("depth")

            # 6. Optional second replanning
            if self.session.replanning_count < self.max_replanning:
                remaining = self.session.get_pending_tasks()
                if remaining:
                    self.agent_state.update(
                        phase=AgentPhase.REPLANNING,
                        role="planner",
                        status_message="🗺️ PLANNER MODE: Final replanning...",
                    )
                    self._replanning_phase()
                    self._execution_phase("any")

            # 7. Synthesis phase
            self.agent_state.update(
                phase=AgentPhase.SYNTHESIZING,
                role="synthesizer",
                status_message="📝 SYNTHESIZER MODE: Generating final report...",
            )
            final_report = self._synthesis_phase()

            # 8. Finalize
            self.session.completed_at = datetime.now(UTC)
            self.session.total_tokens_used = (
                self.llm.total_input_tokens + self.llm.total_output_tokens
            )
            self.session.context_compactions = self.context.compaction_count
            self.session.log_event("research_completed")

            self.agent_state.update(
                phase=AgentPhase.COMPLETED,
                status_message="✅ Research completed!",
            )

            # Flush LangFuse
            self.llm.flush()

            logger.info(
                "research_completed",
                session_id=self.session.session_id,
                tasks_completed=sum(1 for t in self.session.tasks if t.status == "completed"),
                total_findings=len(self.session.findings),
                total_tokens=self.session.total_tokens_used,
            )

            result = {
                "final_report": final_report,
                "session": self.session.to_dict(),
                "transcript": self._generate_transcript(final_report),
            }

            # Save outputs
            self._save_outputs(result)

            return result

        except Exception as e:
            logger.error("research_failed", error=str(e), goal=goal)
            self.agent_state.update(
                phase=AgentPhase.FAILED,
                status_message=f"❌ Research failed: {e}",
            )
            if self.session:
                self.session.log_event("research_failed", error=str(e))
            raise

    def _planning_phase(self, goal: str) -> list[ResearchTask]:
        """Phase 1: Decompose goal into tasks."""
        logger.info("phase_started", phase="planning")
        tasks = self.planner.plan(goal)

        for task in tasks:
            self.session.add_task(task)

        # Update context with plan
        plan_summary = "\n".join(
            [f"- {t.id} ({t.type}): {t.description}" for t in tasks]
        )
        self.context.set_task_plan(plan_summary)

        self.agent_state.update(total_tasks=len(tasks))
        self.session.log_event(
            "plan_generated",
            task_count=len(tasks),
            tasks=[t.to_dict() for t in tasks],
        )

        logger.info("phase_completed", phase="planning", tasks_generated=len(tasks))
        return tasks

    def _execution_phase(self, task_filter: str = "any") -> None:
        """Execute tasks matching the filter."""
        logger.info("phase_started", phase=f"execution_{task_filter}")

        pending = self.session.get_pending_tasks()

        if task_filter == "breadth":
            tasks_to_run = [t for t in pending if t.type == "breadth"]
        elif task_filter == "depth":
            tasks_to_run = [t for t in pending if t.type == "depth"]
        else:
            tasks_to_run = pending

        logger.info("tasks_selected", count=len(tasks_to_run), filter=task_filter)

        for i, task in enumerate(tasks_to_run, 1):
            self.agent_state.update(
                task_id=task.id,
                task_num=i,
                total_tasks=len(tasks_to_run),
                status_message=(
                    f"🔧 Executing task {i}/{len(tasks_to_run)}: "
                    f"{task.description[:60]}..."
                ),
            )

            self.session.log_event("task_started", task_id=task.id)

            try:
                findings = self.executor.execute(task)

                for finding in findings:
                    self.session.add_finding(finding)

                task.mark_completed()
                self.session.log_event(
                    "task_completed",
                    task_id=task.id,
                    findings_count=len(findings),
                )
                logger.info("task_completed", task_id=task.id, findings_count=len(findings))

            except Exception as e:
                logger.error("task_failed", task_id=task.id, error=str(e))
                task.mark_failed(str(e))
                self.session.log_event("task_failed", task_id=task.id, error=str(e))

        logger.info(
            "phase_completed",
            phase=f"execution_{task_filter}",
            completed=sum(1 for t in tasks_to_run if t.status == "completed"),
            failed=sum(1 for t in tasks_to_run if t.status == "failed"),
        )

    def _replanning_phase(self) -> list[ResearchTask]:
        """Dynamic replanning based on findings."""
        logger.info("phase_started", phase="replanning")

        completed_tasks = [t for t in self.session.tasks if t.status == "completed"]
        findings_summary = self._compress_findings()
        remaining_tasks = [t for t in self.session.tasks if t.status == "pending"]

        updated_tasks = self.planner.replan(
            goal=self.session.goal,
            completed_tasks=completed_tasks,
            findings=findings_summary,
            remaining_tasks=remaining_tasks,
        )

        # Replace pending tasks with updated plan
        self.session.tasks = [t for t in self.session.tasks if t.status != "pending"]
        for task in updated_tasks:
            if task.status == "pending":
                self.session.add_task(task)

        self.session.replanning_count += 1

        # Update context plan
        all_tasks = self.session.tasks
        plan_summary = "\n".join(
            [f"- {t.id} ({t.type}, {t.status}): {t.description}" for t in all_tasks]
        )
        self.context.set_task_plan(plan_summary)

        self.agent_state.update(
            total_tasks=len(self.session.tasks),
            status_message=f"Plan updated (round {self.session.replanning_count}): "
            f"{len(updated_tasks)} tasks in updated plan",
        )

        self.session.log_event(
            "plan_updated",
            replanning_count=self.session.replanning_count,
            new_tasks=[t.to_dict() for t in updated_tasks],
        )

        logger.info(
            "phase_completed",
            phase="replanning",
            new_tasks=len(updated_tasks),
            replanning_count=self.session.replanning_count,
        )

        return updated_tasks

    def _synthesis_phase(self) -> str:
        """Synthesize findings into final report."""
        logger.info("phase_started", phase="synthesis")

        findings_list = list(self.session.findings.values())
        report = self.synthesizer.synthesize(
            goal=self.session.goal,
            tasks=self.session.tasks,
            findings=findings_list,
        )

        self.session.log_event("synthesis_completed", report_length=len(report))
        logger.info("phase_completed", phase="synthesis", report_length=len(report))
        return report

    def _compress_findings(self) -> str:
        """Create compressed summary of findings for replanning."""
        findings = list(self.session.findings.values())
        if not findings:
            return "No findings yet."

        by_task: dict[str, list] = {}
        for finding in findings:
            by_task.setdefault(finding.task_id, []).append(finding)

        lines = []
        for task_id, task_findings in by_task.items():
            task = self.session.get_task_by_id(task_id)
            task_desc = task.description if task else task_id
            lines.append(f"Task: {task_desc}")
            for f in task_findings:
                lines.append(f"  - {f.claim}")

        return "\n".join(lines)

    def _generate_transcript(self, final_report: str) -> str:
        """Generate Markdown transcript of the session."""
        session = self.session
        lines = [
            "# Research Session Transcript",
            "",
            f"**Session ID:** {session.session_id}",
            f"**Date:** {session.started_at.isoformat()}",
            f"**Goal:** {session.goal}",
            "",
            "---",
            "",
            "## Task Plan",
            "",
        ]

        for task in session.tasks:
            status_icon = {
                "completed": "✅",
                "failed": "❌",
                "skipped": "⏭️",
                "pending": "⏳",
            }.get(task.status, "❓")
            lines.append(
                f"- {status_icon} **{task.id}** ({task.type}): {task.description}"
            )

        lines.extend(["", "## Findings", ""])

        for i, finding in enumerate(session.findings.values(), 1):
            lines.append(f"### Finding {i}")
            lines.append(f"- **Claim:** {finding.claim}")
            lines.append(f"- **Source:** {finding.source}")
            lines.append(f"- **Confidence:** {finding.confidence:.2f}")
            lines.append("")

        lines.extend([
            "---",
            "",
            "## Final Report",
            "",
            final_report,
            "",
            "---",
            "",
            "## Session Statistics",
            "",
            f"- **Total Tasks:** {len(session.tasks)}",
            f"- **Completed:** {sum(1 for t in session.tasks if t.status == 'completed')}",
            f"- **Failed:** {sum(1 for t in session.tasks if t.status == 'failed')}",
            f"- **Total Findings:** {len(session.findings)}",
            f"- **Replanning Rounds:** {session.replanning_count}",
            f"- **Context Compactions:** {session.context_compactions}",
            f"- **Total Tokens Used:** {session.total_tokens_used}",
        ])

        return "\n".join(lines)

    def _save_outputs(self, result: dict) -> None:
        """Save session JSON and transcript to output directory."""
        config = get_config()
        output_dir = Path(config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        prefix = f"{self.session.session_id[:8]}_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}"

        files = {
            f"session_{prefix}.json": json.dumps(
                result["session"], indent=2, default=str
            ),
            f"transcript_{prefix}.md": result["transcript"],
            f"report_{prefix}.md": result["final_report"],
        }
        for filename, content in files.items():
            path = output_dir / filename
            path.write_text(content)
            logger.info("output_saved", path=str(path))
