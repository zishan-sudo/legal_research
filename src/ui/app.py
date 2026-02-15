"""Main Streamlit application."""

import streamlit as st

from ..agent.orchestrator import AgentOrchestrator
from ..context.manager import ContextManager
from ..llm.client import OpenAIClient
from ..tools.registry import ToolRegistry
from ..utils.config import get_config
from ..utils.logger import get_logger
from ..utils.validators import validate_goal
from .components.progress import display_stats
from .components.report_viewer import display_downloads, display_report
from .components.task_viewer import display_tasks
from .components.trace_viewer import display_langfuse_link, display_token_usage
from .styles import CUSTOM_CSS

logger = get_logger(__name__)


def initialize_agent(model: str = "gpt-4o", max_replanning: int = 2) -> AgentOrchestrator:
    """Initialize agent components.

    Args:
        model: LLM model name.
        max_replanning: Max replanning rounds.

    Returns:
        Configured AgentOrchestrator.
    """
    llm_client = OpenAIClient(model=model)
    context_manager = ContextManager()
    tool_registry = ToolRegistry()

    orchestrator = AgentOrchestrator(
        llm_client=llm_client,
        context_manager=context_manager,
        tool_registry=tool_registry,
        max_replanning=max_replanning,
    )

    return orchestrator


def main() -> None:
    """Main Streamlit app entry point."""

    # Page config
    st.set_page_config(
        page_title="Legal Research Agent",
        page_icon="⚖️",
        layout="wide",
    )

    # Custom CSS
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    # Header
    st.markdown('<p class="main-header">⚖️ Legal Research Assistant</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">'
        "AI-powered deep research agent with real-time progress tracking and LangFuse observability"
        "</p>",
        unsafe_allow_html=True,
    )

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")

        model = st.selectbox(
            "LLM Model",
            ["gpt-5.2"],
            index=0,
        )

        max_replanning = st.slider(
            "Max Replanning Rounds",
            min_value=0,
            max_value=3,
            value=2,
        )

        st.divider()

        st.header("ℹ️ About")
        st.info(
            "This agent:\n"
            "- Decomposes goals into structured tasks\n"
            "- Executes research using real tools (Tavily)\n"
            "- Manages context efficiently (<70% fill)\n"
            "- Synthesizes findings with citations\n"
            "- Traces all LLM calls in LangFuse"
        )

        # Show context fill rate if session active
        if "context_fill_rate" in st.session_state:
            st.divider()
            st.header("📊 Context")
            fill = st.session_state.context_fill_rate
            st.progress(min(fill, 1.0), text=f"Fill Rate: {fill:.1%}")

    # Main input
    goal = st.text_area(
        "🔍 Enter Research Goal",
        placeholder="Example: Research GDPR requirements for AI systems in healthcare",
        height=100,
    )

    col1, col2 = st.columns([1, 4])

    with col1:
        start_button = st.button("🚀 Start Research", type="primary", use_container_width=True)

    # Show previous results if available
    if "final_report" in st.session_state and not start_button:
        with col2:
            display_downloads(
                report=st.session_state.final_report,
                session_data=st.session_state.get("session_data"),
                transcript=st.session_state.get("transcript"),
            )

    # Research execution
    if start_button and goal:
        # Validate goal
        try:
            validated_goal = validate_goal(goal)
        except ValueError as e:
            st.error(str(e))
            return

        st.divider()

        # Initialize agent
        with st.spinner("Initializing agent..."):
            try:
                orchestrator = initialize_agent(model=model, max_replanning=max_replanning)
            except ValueError as e:
                st.error(f"❌ Initialization failed: {e}")
                return

        # Progress containers
        status_container = st.empty()
        progress_container = st.empty()

        status_container.info("🗺️ **PLANNER MODE:** Decomposing goal into tasks...")

        try:
            # Execute research
            result = orchestrator.research(validated_goal)

            # Clear progress
            status_container.empty()
            progress_container.empty()

            # Success
            st.success("✅ Research completed successfully!")

            # Store in session state
            st.session_state.final_report = result["final_report"]
            st.session_state.session_data = result["session"]
            st.session_state.transcript = result.get("transcript", "")
            st.session_state.context_fill_rate = orchestrator.context.get_fill_rate()

            # Session stats
            stats = result["session"]["stats"]
            display_stats(stats)

            # Token usage
            st.divider()
            st.subheader("📊 Token Usage")
            display_token_usage(
                orchestrator.llm.total_input_tokens,
                orchestrator.llm.total_output_tokens,
            )

            # LangFuse link
            config = get_config()
            display_langfuse_link(
                result["session"]["langfuse_session_id"],
                host=config.langfuse_host,
            )

            # Task details
            st.divider()
            st.subheader("📋 Task Details")
            if orchestrator.session:
                display_tasks(orchestrator.session.tasks)

            # Report
            st.divider()
            st.subheader("📄 Research Report")
            display_report(result["final_report"])

            # Downloads
            st.divider()
            display_downloads(
                report=result["final_report"],
                session_data=result["session"],
                transcript=result.get("transcript"),
            )

        except Exception as e:
            status_container.empty()
            st.error(f"❌ Research failed: {e}")
            logger.error("research_failed_ui", error=str(e))

    elif start_button and not goal:
        st.warning("Please enter a research goal.")
