"""LangFuse trace link display component."""

import streamlit as st


def display_langfuse_link(session_id: str, host: str = "https://cloud.langfuse.com") -> None:
    """Display a link to the LangFuse session.

    Args:
        session_id: LangFuse session ID.
        host: LangFuse host URL.
    """
    if session_id:
        st.markdown(
            f"🔍 **LangFuse Session:** "
            f"[View traces in LangFuse]({host}/sessions/{session_id})"
        )
        st.caption(f"Session ID: `{session_id}`")


def display_token_usage(input_tokens: int, output_tokens: int) -> None:
    """Display token usage statistics.

    Args:
        input_tokens: Total input tokens used.
        output_tokens: Total output tokens used.
    """
    total = input_tokens + output_tokens
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Input Tokens", f"{input_tokens:,}")
    with col2:
        st.metric("Output Tokens", f"{output_tokens:,}")
    with col3:
        st.metric("Total Tokens", f"{total:,}")
