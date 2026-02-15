"""Configuration loader combining YAML config and environment variables."""

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

_CONFIG_INSTANCE: "AppConfig | None" = None

CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config.yaml"


@dataclass
class AppConfig:
    """Application configuration."""

    # API Keys
    openai_api_key: str = ""
    tavily_api_key: str = ""

    # LangFuse
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    langfuse_enabled: bool = True

    # LLM
    llm_model: str = "gpt-5.2"
    llm_max_tokens: int = 4096
    llm_temperature: float = 0.7
    llm_max_context_tokens: int = 120_000

    # Agent
    max_replanning_rounds: int = 2
    max_tasks_per_plan: int = 8
    min_tasks_per_plan: int = 3

    # Context
    context_max_fill_rate: float = 0.70
    context_file_threshold_tokens: int = 1000
    context_keep_recent_tool_calls: int = 5
    context_keep_recent_messages: int = 10

    # Tools
    web_search_max_results: int = 5
    web_search_depth: str = "basic"
    web_search_timeout: int = 30
    doc_reader_timeout: int = 10
    doc_reader_max_length: int = 5000
    doc_reader_retry_count: int = 2

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"
    log_output_dir: str = ".logs"

    # Output
    output_dir: str = ".output"

    # UI
    ui_enable_traces: bool = True

    # Derived paths
    project_root: Path = field(
        default_factory=lambda: Path(__file__).resolve().parent.parent.parent
    )


def _load_yaml_config(path: Path) -> dict:
    """Load YAML configuration file."""
    if path.exists():
        with open(path) as f:
            return yaml.safe_load(f) or {}
    return {}


def get_config() -> AppConfig:
    """Get or create the singleton application config."""
    global _CONFIG_INSTANCE
    if _CONFIG_INSTANCE is not None:
        return _CONFIG_INSTANCE

    yaml_cfg = _load_yaml_config(CONFIG_PATH)

    llm_cfg = yaml_cfg.get("llm", {})
    agent_cfg = yaml_cfg.get("agent", {})
    ctx_cfg = yaml_cfg.get("context", {})
    tools_cfg = yaml_cfg.get("tools", {})
    ws_cfg = tools_cfg.get("web_search", {})
    dr_cfg = tools_cfg.get("web_page_reader", {})
    log_cfg = yaml_cfg.get("logging", {})
    out_cfg = yaml_cfg.get("output", {})
    lf_cfg = yaml_cfg.get("langfuse", {})
    app_cfg = yaml_cfg.get("app", {})

    _CONFIG_INSTANCE = AppConfig(
        # API keys from env only
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        tavily_api_key=os.getenv("TAVILY_API_KEY", ""),
        langfuse_public_key=os.getenv("LANGFUSE_PUBLIC_KEY", ""),
        langfuse_secret_key=os.getenv("LANGFUSE_SECRET_KEY", ""),
        langfuse_host=os.getenv("LANGFUSE_HOST", lf_cfg.get("host", "https://cloud.langfuse.com")),
        langfuse_enabled=lf_cfg.get("enabled", True),
        # LLM
        llm_model=os.getenv("LLM_MODEL", llm_cfg.get("model", "gpt-5.2")),
        llm_max_tokens=llm_cfg.get("max_tokens", 4096),
        llm_temperature=llm_cfg.get("temperature", 0.7),
        llm_max_context_tokens=llm_cfg.get("max_context_tokens", 120_000),
        # Agent
        max_replanning_rounds=int(
            os.getenv("MAX_REPLANNING", agent_cfg.get("max_replanning_rounds", 2))
        ),
        max_tasks_per_plan=agent_cfg.get("max_tasks_per_plan", 8),
        min_tasks_per_plan=agent_cfg.get("min_tasks_per_plan", 3),
        # Context
        context_max_fill_rate=ctx_cfg.get("max_fill_rate", 0.70),
        context_file_threshold_tokens=ctx_cfg.get("file_threshold_tokens", 1000),
        context_keep_recent_tool_calls=ctx_cfg.get("keep_recent_tool_calls", 5),
        context_keep_recent_messages=ctx_cfg.get("keep_recent_messages", 10),
        # Tools
        web_search_max_results=ws_cfg.get("max_results", 5),
        web_search_depth=ws_cfg.get("search_depth", "basic"),
        web_search_timeout=ws_cfg.get("timeout_seconds", 30),
        doc_reader_timeout=dr_cfg.get("timeout_seconds", 10),
        doc_reader_max_length=dr_cfg.get("max_content_length", 5000),
        doc_reader_retry_count=dr_cfg.get("retry_count", 2),
        # Logging
        log_level=os.getenv("LOG_LEVEL", app_cfg.get("log_level", "INFO")),
        log_format=log_cfg.get("format", "json"),
        log_output_dir=log_cfg.get("output_dir", ".logs"),
        # Output
        output_dir=out_cfg.get("dir", ".output"),
    )

    return _CONFIG_INSTANCE


def reset_config() -> None:
    """Reset config singleton (useful for testing)."""
    global _CONFIG_INSTANCE
    _CONFIG_INSTANCE = None
