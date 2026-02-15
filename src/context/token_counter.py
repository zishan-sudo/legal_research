"""Token counting utilities using tiktoken."""

import tiktoken

_ENCODER: tiktoken.Encoding | None = None


def _get_encoder() -> tiktoken.Encoding:
    """Get or create the tiktoken encoder singleton."""
    global _ENCODER
    if _ENCODER is None:
        _ENCODER = tiktoken.encoding_for_model("gpt-4o")
    return _ENCODER


def count_tokens(text: str) -> int:
    """Count the number of tokens in a string.

    Args:
        text: Input text.

    Returns:
        Token count.
    """
    if not text:
        return 0
    encoder = _get_encoder()
    return len(encoder.encode(text))


def count_messages_tokens(messages: list[dict[str, str]]) -> int:
    """Count tokens for a list of chat messages.

    Each message has overhead of ~4 tokens for role/formatting.

    Args:
        messages: List of message dicts with 'role' and 'content'.

    Returns:
        Total token count.
    """
    total = 0
    for msg in messages:
        total += 4  # message overhead
        total += count_tokens(msg.get("content", ""))
        total += count_tokens(msg.get("role", ""))
    total += 2  # reply priming
    return total
