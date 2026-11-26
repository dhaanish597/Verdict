"""Redaction helpers: mask Flagsmith keys, tokens, secrets, and emails."""

from __future__ import annotations

import os
import re
from typing import Any

SER_KEY_RE = re.compile(r"ser\.[A-Za-z0-9_-]{8,}")
AUTH_HEADER_RE = re.compile(r"\b(Token|Bearer)\s+[A-Za-z0-9_.-]{6,}", re.IGNORECASE)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ENV_PATH_KEY_RE = re.compile(r"(api/v1/environments/)([A-Za-z0-9_-]{16,})(/)")
LONG_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_/-])[A-Za-z0-9_-]{30,}(?![A-Za-z0-9_/-])")
SENSITIVE_FIELDS = frozenset({"api_key", "environment_key", "token", "secret", "password", "authorization"})


def _env_secret_values() -> list[str]:
    vals: list[str] = []
    for key, val in os.environ.items():
        upper = key.upper()
        if any(tok in upper for tok in ("KEY", "TOKEN", "SECRET", "PASS")) and len(val) >= 12:
            vals.append(val)
    return sorted(vals, key=len, reverse=True)


def redact_text(text: str) -> str:
    """Mask keys, tokens, env secrets, and emails in arbitrary text."""
    out = text
    for secret in _env_secret_values():
        out = out.replace(secret, "[REDACTED]")
    out = SER_KEY_RE.sub("ser.[REDACTED]", out)
    out = AUTH_HEADER_RE.sub(r"\1 [REDACTED]", out)
    out = ENV_PATH_KEY_RE.sub(r"\1[ENV_KEY]\3", out)
    out = EMAIL_RE.sub("[EMAIL]", out)
    out = LONG_TOKEN_RE.sub("[TOKEN]", out)
    return out


def redact_obj(obj: Any) -> Any:
    """Recursively redact sensitive strings and dictionary fields."""
    if isinstance(obj, str):
        return redact_text(obj)
    if isinstance(obj, list):
        return [redact_obj(item) for item in obj]
    if isinstance(obj, dict):
        cleaned = {}
        for k, v in obj.items():
            if str(k).lower() in SENSITIVE_FIELDS and isinstance(v, str) and len(v) >= 8:
                cleaned[k] = "[REDACTED]"
            else:
                cleaned[k] = redact_obj(v)
        return cleaned
    return obj
