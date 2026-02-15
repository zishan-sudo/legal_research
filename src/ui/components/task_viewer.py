"""Task list display component."""

import streamlit as st

from ...models.task import ResearchTask


def display_tasks(tasks: list[ResearchTask]) -> None:
    """Display task list with status indicators.

    Args:
        tasks: List of research tasks.
    """
    if not tasks:
        st.info("No tasks generated yet.")
        return

    for i, task in enumerate(tasks, 1):
        icon = _status_icon(task.status)

        with st.expander(
            f"{icon} Task {i}: {task.description}",
            expanded=(task.status == "in_progress"),
        ):
            col1, col2 = st.columns([1, 3])

            with col1:
                st.markdown(f"**Type:** `{task.type}`")
                st.markdown(f"**Priority:** `{task.priority}`")
                st.markdown(f"**Status:** `{task.status}`")

            with col2:
                if task.depends_on:
                    st.markdown(f"**Depends on:** {', '.join(task.depends_on)}")

                if task.findings:
                    st.markdown(f"**Findings:** {len(task.findings)}")

                if task.tool_calls:
                    st.markdown(f"**Tool calls:** {len(task.tool_calls)}")

                if task.error:
                    st.error(f"Error: {task.error}")


def _status_icon(status: str) -> str:
    """Map task status to icon."""
    return {
        "completed": "✅",
        "in_progress": "🔄",
        "failed": "❌",
        "skipped": "⏭️",
        "pending": "⏳",
    }.get(status, "❓")
