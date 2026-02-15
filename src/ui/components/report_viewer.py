"""Report display and download component."""

import json

import streamlit as st


def display_report(report: str) -> None:
    """Display the final research report with Markdown rendering.

    Args:
        report: Markdown-formatted report string.
    """
    if not report:
        st.warning("No report generated.")
        return

    st.markdown(report)


def display_downloads(
    report: str,
    session_data: dict | None = None,
    transcript: str | None = None,
) -> None:
    """Display download buttons for report, session data, and transcript.

    Args:
        report: Markdown report string.
        session_data: Session data dictionary.
        transcript: Markdown transcript string.
    """
    cols = st.columns(3)

    with cols[0]:
        st.download_button(
            "📥 Download Report (MD)",
            data=report,
            file_name="research_report.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with cols[1]:
        st.download_button(
            "📥 Download Report (TXT)",
            data=report,
            file_name="research_report.txt",
            mime="text/plain",
            use_container_width=True,
        )

    if session_data:
        with cols[2]:
            st.download_button(
                "📥 Session JSON",
                data=json.dumps(session_data, indent=2, default=str),
                file_name="session_data.json",
                mime="application/json",
                use_container_width=True,
            )
