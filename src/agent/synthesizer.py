"""Synthesizer: aggregates findings into a final research report."""

from ..context.manager import ContextManager
from ..llm.client import OpenAIClient
from ..llm.prompts import SYNTHESIZER_SYSTEM_PROMPT, SYNTHESIZER_USER_PROMPT
from ..models.finding import Finding
from ..models.task import ResearchTask
from ..utils.logger import get_logger

logger = get_logger(__name__)


class Synthesizer:
    """Synthesizes research findings into a comprehensive report."""

    def __init__(self, llm_client: OpenAIClient, context_manager: ContextManager) -> None:
        self.llm = llm_client
        self.context = context_manager

    def synthesize(
        self,
        goal: str,
        tasks: list[ResearchTask],
        findings: list[Finding],
    ) -> str:
        """Generate final research report from findings.

        Args:
            goal: Original research goal.
            tasks: All tasks (completed and failed).
            findings: All extracted findings.

        Returns:
            Markdown-formatted research report.
        """
        logger.info(
            "synthesis_started",
            goal=goal,
            task_count=len(tasks),
            finding_count=len(findings),
        )

        # Build findings summary
        findings_str = self._format_findings(findings)

        # Build tasks summary
        tasks_summary = self._format_tasks_summary(tasks)

        messages = [
            {
                "role": "user",
                "content": SYNTHESIZER_USER_PROMPT.format(
                    goal=goal,
                    findings=findings_str,
                    tasks_summary=tasks_summary,
                ),
            }
        ]

        report = self.llm.generate(
            messages=messages,
            system_prompt=SYNTHESIZER_SYSTEM_PROMPT,
            max_tokens=4096,
            temperature=0.7,
            reasoning_effort="medium",
            trace_name="synthesis",
            metadata={"role": "synthesizer", "finding_count": len(findings)},
        )

        logger.info("synthesis_completed", report_length=len(report))
        return report

    def _format_findings(self, findings: list[Finding]) -> str:
        """Format findings for the synthesis prompt."""
        if not findings:
            return "No findings were extracted during research."

        lines = []
        for i, finding in enumerate(findings, 1):
            lines.append(
                f"Finding {i}:\n"
                f"  Claim: {finding.claim}\n"
                f"  Evidence: {finding.evidence}\n"
                f"  Source: {finding.source}\n"
                f"  Confidence: {finding.confidence:.2f}\n"
                f"  Task: {finding.task_id}"
            )

        return "\n\n".join(lines)

    def _format_tasks_summary(self, tasks: list[ResearchTask]) -> str:
        """Format tasks summary for the synthesis prompt."""
        lines = []
        for task in tasks:
            status_icon = {
                "completed": "✅",
                "failed": "❌",
                "skipped": "⏭️",
                "pending": "⏳",
                "in_progress": "🔄",
            }.get(task.status, "❓")

            lines.append(
                f"{status_icon} {task.id}: {task.description} "
                f"[{task.type}] ({task.status})"
            )

        return "\n".join(lines)
