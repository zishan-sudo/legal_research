"""Input validation utilities."""

import re


def validate_goal(goal: str) -> str:
    """Validate and sanitize a research goal input.

    Args:
        goal: Raw user input string.

    Returns:
        Sanitized goal string.

    Raises:
        ValueError: If goal is empty or too short.
    """
    if not goal or not goal.strip():
        raise ValueError("Research goal cannot be empty.")

    goal = goal.strip()

    if len(goal) < 10:
        raise ValueError("Research goal is too short. Please provide more detail.")

    if len(goal) > 2000:
        raise ValueError("Research goal is too long (max 2000 characters).")

    # Basic sanitization: remove control characters
    goal = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", goal)

    return goal


def validate_url(url: str) -> bool:
    """Check if a string looks like a valid HTTP(S) URL."""
    pattern = re.compile(
        r"^https?://"
        r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+"
        r"[a-zA-Z]{2,}"
        r"(?:/[^\s]*)?$"
    )
    return bool(pattern.match(url))
