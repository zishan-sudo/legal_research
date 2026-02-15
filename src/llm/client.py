"""OpenAI LLM client with LangFuse tracing."""

from typing import Any

from langfuse import Langfuse, propagate_attributes
from openai import OpenAI

from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger(__name__)


class OpenAIClient:
    """Wrapper for OpenAI API with LangFuse observability."""

    DEFAULT_MODEL = "gpt-5.2"
    DEFAULT_MAX_TOKENS = 4096
    DEFAULT_TEMPERATURE = 0.7

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        config = get_config()

        self.api_key = api_key or config.openai_api_key
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is required. Set it in .env or environment.")

        self.model = model or config.llm_model or self.DEFAULT_MODEL

        # Initialize OpenAI client
        self.client = OpenAI(api_key=self.api_key)

        # Initialize LangFuse (optional)
        self.langfuse: Langfuse | None = None
        if config.langfuse_enabled and config.langfuse_public_key and config.langfuse_secret_key:
            try:
                self.langfuse = Langfuse(
                    public_key=config.langfuse_public_key,
                    secret_key=config.langfuse_secret_key,
                    host=config.langfuse_host,
                )
                logger.info("langfuse_initialized")
            except Exception as e:
                logger.warning("langfuse_init_failed", error=str(e))
                self.langfuse = None

        self.current_session_id: str | None = None
        self.current_trace_id: str | None = None

        # Token usage tracking
        self.total_input_tokens = 0
        self.total_output_tokens = 0

        logger.info("openai_client_initialized", model=self.model)

    def set_session_id(self, session_id: str) -> None:
        """Set LangFuse session ID for proper session grouping."""
        self.current_session_id = session_id
        # Don't create trace here - let propagate_attributes handle session grouping
        logger.debug("langfuse_session_set", session_id=session_id)

    def generate(
        self,
        messages: list[dict[str, str]],
        system_prompt: str,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        temperature: float = DEFAULT_TEMPERATURE,
        response_format: str | None = None,
        reasoning_effort: str | None = None,
        tools: list[dict] | None = None,
        tool_choice: str | dict | None = None,
        trace_name: str = "llm_call",
        metadata: dict[str, Any] | None = None,
    ) -> str | dict:
        """Generate completion from OpenAI with LangFuse tracing.

        Args:
            messages: List of message dicts with role and content.
            system_prompt: System prompt.
            max_tokens: Max tokens to generate.
            temperature: Sampling temperature.
            response_format: "json" to force JSON output, or None.
            reasoning_effort: Reasoning depth for GPT-5.2 ("none", "low", "medium", "high").
            tools: OpenAI function calling tool definitions.
            tool_choice: "auto", "none", or specific tool dict.
            trace_name: Name for LangFuse trace.
            metadata: Additional metadata for tracing.

        Returns:
            Generated text, or dict with tool_calls if function calling used.
        """
        # Prepend system prompt
        full_messages = [{"role": "system", "content": system_prompt}] + messages
        
        # Note: response_format={"type": "json_object"} is set in api_kwargs below
        # No need to add redundant JSON instructions to the prompt

        # Build API kwargs (GPT-5.2 uses max_completion_tokens, no custom temperature)
        api_kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": full_messages,
            "max_completion_tokens": max_tokens,
        }
        # GPT-5.2 only supports temperature=1; skip for reasoning models
        if "gpt-5" not in self.model:
            api_kwargs["temperature"] = temperature
        if response_format == "json":
            api_kwargs["response_format"] = {"type": "json_object"}
        if reasoning_effort is not None and "gpt-5" in self.model:
            api_kwargs["reasoning_effort"] = reasoning_effort
        if tools:
            api_kwargs["tools"] = tools
        if tool_choice:
            api_kwargs["tool_choice"] = tool_choice

        # Execute LLM call (with optional LangFuse tracing)
        if self.langfuse and self.current_session_id:
            try:
                # Use propagate_attributes to ensure sessionId is top-level
                with propagate_attributes(session_id=self.current_session_id):
                    # Create a generation observation - sessionId will be auto-propagated
                    generation = self.langfuse.start_generation(
                        name=trace_name,
                        model=self.model,
                        input=full_messages,
                        metadata={
                            "temperature": temperature,
                            "max_tokens": max_tokens,
                            "response_format": response_format,
                            "reasoning_effort": reasoning_effort,
                            **(metadata or {}),
                        },
                    )

                    text, usage_info = self._call_and_track(api_kwargs, trace_name)

                    # Update generation with output and usage
                    generation.update(
                        output=text,
                        usage=usage_info,
                    )
                    generation.end()
                    return text

            except Exception as e:
                logger.error("llm_call_failed", error=str(e), trace_name=trace_name)
                try:
                    generation.update(
                        status_message=str(e),
                        level="ERROR",
                    )
                    generation.end()
                except Exception:
                    pass
                raise
        else:
            text, _ = self._call_and_track(api_kwargs, trace_name)
            return text

    def _call_and_track(
        self, api_kwargs: dict[str, Any], trace_name: str
    ) -> tuple[str | dict, dict[str, int]]:
        """Execute OpenAI API call and track token usage.

        Returns:
            Tuple of (generated text or tool_calls dict, usage details dict).
        """
        response = self.client.chat.completions.create(**api_kwargs)
        message = response.choices[0].message
        
        # Extract usage info
        usage = response.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        reasoning_tokens = (
            usage.completion_tokens_details.reasoning_tokens
            if usage and usage.completion_tokens_details
            else 0
        )
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens

        usage_info = {
            "input": input_tokens,
            "output": output_tokens,
            "reasoning": reasoning_tokens,
        }

        # Handle function calling response
        if message.tool_calls:
            logger.info(
                "llm_call_completed",
                trace_name=trace_name,
                model=self.model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                reasoning_tokens=reasoning_tokens,
                tool_calls=len(message.tool_calls),
            )
            return {
                "tool_calls": [
                    {
                        "id": tc.id,
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    }
                    for tc in message.tool_calls
                ]
            }, usage_info
        
        text = message.content or ""

        logger.info(
            "llm_call_completed",
            trace_name=trace_name,
            model=self.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            reasoning_tokens=reasoning_tokens,
        )

        return text, usage_info

    def flush(self) -> None:
        """Flush LangFuse events."""
        if self.langfuse:
            try:
                self.langfuse.flush()
            except Exception:
                pass
