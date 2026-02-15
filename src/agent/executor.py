"""Executor: runs individual tasks using tools and extracts findings."""

import json
from uuid import uuid4

from ..context.manager import ContextManager
from ..llm.client import OpenAIClient
from ..llm.prompts import (
    FINDING_EXTRACTION_PROMPT,
    WORKER_SYSTEM_PROMPT,
    WORKER_USER_PROMPT,
)
from ..models.finding import Finding
from ..models.task import ResearchTask
from ..tools.registry import ToolRegistry
from ..utils.logger import get_logger

logger = get_logger(__name__)


class Executor:
    """Executes individual research tasks using tools."""

    def __init__(
        self,
        llm_client: OpenAIClient,
        context_manager: ContextManager,
        tool_registry: ToolRegistry,
    ) -> None:
        self.llm = llm_client
        self.context = context_manager
        self.tools = tool_registry

    def execute(self, task: ResearchTask) -> list[Finding]:
        """Execute a single research task.

        Steps:
        1. Ask LLM (worker role) to select tool and formulate input
        2. Execute the selected tool
        3. Extract findings from tool results using LLM

        Args:
            task: The research task to execute.

        Returns:
            List of extracted findings.
        """
        task.mark_started()
        logger.info("executor_task_started", task_id=task.id, description=task.description)

        # Update context with current task
        self.context.set_current_task(task.description)

        # Step 1: Tool selection via LLM
        tool_decision = self._select_tool(task)

        tool_name = tool_decision.get("tool", "web_search")
        tool_input = tool_decision.get("input", task.description)
        reasoning = tool_decision.get("reasoning", "")

        logger.info(
            "tool_selected",
            task_id=task.id,
            tool=tool_name,
            input=tool_input[:100],
            reasoning=reasoning[:100],
        )

        # Step 2: Execute tool
        raw_result = self.tools.execute(tool_name, tool_input)

        # Record tool call
        task.tool_calls.append(
            {
                "tool": tool_name,
                "input": tool_input,
                "result_summary": self._summarize_result(raw_result),
            }
        )

        # Add tool result to context
        result_str = self._format_tool_result(tool_name, raw_result)
        self.context.add_message(
            role="tool",
            content=result_str,
            metadata={"task_id": task.id, "tool": tool_name},
        )

        # Step 3: Extract findings
        findings = self._extract_findings(task, tool_name, tool_input, raw_result)

        # Store findings in context memory
        for finding in findings:
            self.context.memory.store(
                content=finding.to_compressed_str(),
                summary=finding.claim,
                task_id=task.id,
            )

        return findings

    def _select_tool(self, task: ResearchTask) -> dict:
        """Use LLM with function calling to select the appropriate tool for a task."""
        # Build context from context manager
        context_messages = self.context.get_context_for_llm()
        context_str = "\n".join(
            [f"[{m['role']}] {m['content'][:200]}" for m in context_messages[-5:]]
        )

        messages = [
            {
                "role": "user",
                "content": f"""Task: {task.description}

Recent context:
{context_str}

Select the most appropriate tool to complete this task. Consider:
- Use web_search for finding information, articles, regulations, case law
- Use read_webpage when you have a specific URL to analyze in depth
""",
            }
        ]

        # Get OpenAI function definitions from tool registry
        tools = self.tools.get_openai_tools()

        response = self.llm.generate(
            messages=messages,
            system_prompt="You are a research assistant selecting the best tool for a legal research task.",
            tools=tools,
            tool_choice="required",
            max_tokens=500,
            temperature=0.2,
            reasoning_effort="low",
            trace_name="tool_selection",
            metadata={"role": "worker", "task_id": task.id},
        )

        # Handle function calling response
        if isinstance(response, dict) and "tool_calls" in response:
            tool_call = response["tool_calls"][0]
            try:
                args = json.loads(tool_call["arguments"])
                return {
                    "tool": tool_call["name"],
                    "input": args.get("input", task.description),
                    "reasoning": f"Selected via function calling: {tool_call['name']}",
                }
            except json.JSONDecodeError:
                logger.warning("tool_args_parse_failed", args=tool_call["arguments"])
        
        # Fallback
        logger.warning("tool_selection_fallback", response_type=type(response).__name__)
        return {
            "tool": "web_search",
            "input": task.description,
            "reasoning": "Fallback to web search",
        }

    def _extract_findings(
        self,
        task: ResearchTask,
        tool_name: str,
        tool_input: str,
        raw_result: dict,
    ) -> list[Finding]:
        """Extract structured findings from raw tool results."""
        result_str = self._format_tool_result(tool_name, raw_result)

        # Truncate if very long
        if len(result_str) > 3000:
            result_str = result_str[:3000] + "\n\n[Truncated for extraction]"

        messages = [
            {
                "role": "user",
                "content": FINDING_EXTRACTION_PROMPT.format(
                    task_description=task.description,
                    tool_name=tool_name,
                    tool_input=tool_input,
                    raw_results=result_str,
                ),
            }
        ]

        response = self.llm.generate(
            messages=messages,
            system_prompt="You are a research analyst extracting key findings from search results.",
            response_format="json",
            max_tokens=1500,
            temperature=0.2,
            reasoning_effort="low",
            trace_name="finding_extraction",
            metadata={"role": "worker", "task_id": task.id, "tool": tool_name},
        )

        try:
            data = json.loads(response)
            findings = []
            for i, f_data in enumerate(data.get("findings", [])):
                finding = Finding(
                    id=f"finding_{task.id}_{i + 1}_{uuid4().hex[:4]}",
                    task_id=task.id,
                    claim=f_data.get("claim", ""),
                    evidence=f_data.get("evidence", "")[:200],
                    source=f_data.get("source", ""),
                    confidence=min(max(float(f_data.get("confidence", 0.5)), 0.0), 1.0),
                )
                findings.append(finding)

            logger.info(
                "findings_extracted",
                task_id=task.id,
                count=len(findings),
            )
            return findings

        except (json.JSONDecodeError, KeyError, TypeError) as e:
            logger.error("finding_extraction_failed", task_id=task.id, error=str(e))
            return []

    def _format_tool_result(self, tool_name: str, result: dict) -> str:
        """Format raw tool result into a readable string."""
        if tool_name == "web_search":
            lines = [f"Web Search Results for: {result.get('query', '')}"]
            for r in result.get("results", []):
                lines.append(f"\n**{r.get('title', 'Untitled')}**")
                lines.append(f"URL: {r.get('url', '')}")
                lines.append(f"{r.get('content', '')[:500]}")
            if result.get("error"):
                lines.append(f"\nError: {result['error']}")
            return "\n".join(lines)

        elif tool_name == "read_webpage":
            title = result.get("title", "Untitled")
            content = result.get("content", "")
            url = result.get("url", "")
            if result.get("error"):
                return f"Web Page Read Error ({url}): {result['error']}"
            return f"Web Page: {title}\nURL: {url}\n\n{content[:2000]}"

        else:
            return json.dumps(result, indent=2, default=str)[:2000]

    @staticmethod
    def _summarize_result(result: dict) -> str:
        """Create a short summary of a tool result."""
        if "results" in result:
            count = len(result["results"])
            return f"{count} search results returned"
        if "content" in result:
            word_count = len(result.get("content", "").split())
            return f"Web page with {word_count} words"
        if "error" in result:
            return f"Error: {result['error']}"
        return "Result received"
