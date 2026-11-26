"""Key=value output contract (<= 6 lines) and Verdict exit codes."""

from __future__ import annotations

import sys
from typing import Any, Optional, TextIO

from verdict_lib.redact import redact_text

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_REFUSED = 3
EXIT_FLAGSMITH = 4
EXIT_VERIFY = 5
MAX_LINES = 6


def _fmt_value(val: Any) -> str:
    text = redact_text(str(val))
    if any(ch.isspace() for ch in text) and not (text.startswith('"') and text.endswith('"')):
        escaped = text.replace('"', '\\"')
        return f'"{escaped}"'
    return text


def format_line(first: str, **pairs: Any) -> str:
    parts = [redact_text(first)]
    for key, val in pairs.items():
        if val is None:
            continue
        parts.append(f"{key}={_fmt_value(val)}")
    return " ".join(parts)


def emit(
    first: str,
    exit_code: int = EXIT_OK,
    stream: Optional[TextIO] = None,
    **pairs: Any,
) -> int:
    """Print a single formatted key=value line and return exit_code."""
    target = stream if stream is not None else sys.stdout
    target.write(format_line(first, **pairs) + "\n")
    return exit_code


def emit_lines(
    lines: list[str],
    exit_code: int = EXIT_OK,
    allow_more: bool = False,
    stream: Optional[TextIO] = None,
) -> int:
    """Print up to 6 redacted lines (unless allow_more=True for refs)."""
    target = stream if stream is not None else sys.stdout
    capped = lines if allow_more else lines[:MAX_LINES]
    for line in capped:
        target.write(redact_text(line) + "\n")
    return exit_code
