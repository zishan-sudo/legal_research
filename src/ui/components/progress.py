"""Progress indicators component."""

import streamlit as st


def display_progress(
    current_task: int,
    total_tasks: int,
    fill_rate: float,
    status_message: str = "",
    role: str = "",
) -> None:
    """Display progress indicators.

    Args:
        current_task: Current task number (1-indexed).
        total_tasks: Total number of tasks.
        fill_rate: Context fill rate (0.0 - 1.0).
        status_message: Current status message.
        role: Current agent role.
    """
    # Status message
    if status_message:
        st.info(status_message)

    # Task progress bar
    if total_tasks > 0:
        progress = current_task / total_tasks
        st.progress(progress, text=f"Task {current_task}/{total_tasks}")

    # Context fill rate
    col1, col2 = st.columns(2)
    with col1:
        fill_pct = fill_rate * 100
        st.metric("Context Fill Rate", f"{fill_pct:.1f}%")
    with col2:
        if role:
            role_display = {
                "planner": "🗺️ Planner",
                "worker": "🔧 Worker",
                "synthesizer": "📝 Synthesizer",
            }.get(role, role)
            st.metric("Current Role", role_display)


def display_stats(stats: dict) -> None:
    """Display session statistics.

    Args:
        stats: Session stats dictionary.
    """
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Tasks", stats.get("total_tasks", 0))
    with col2:
        st.metric("Completed", stats.get("completed_tasks", 0))
    with col3:
        st.metric("Findings", stats.get("total_findings", 0))
    with col4:
        st.metric("Replanning", stats.get("replanning_count", 0))
