#!/usr/bin/env python3
"""Sum token usage from one Claude Code session transcript (~/.claude/projects/<dir>/<id>.jsonl).

Used for the demo run's token count on the submission form. Each assistant message id is
counted once, because a reply with several content blocks is written as several lines.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Optional

USAGE_KEYS = (
    "input_tokens",
    "output_tokens",
    "cache_read_input_tokens",
    "cache_creation_input_tokens",
)


def _is_user_prompt(entry: dict[str, Any]) -> bool:
    """A typed user prompt has string content; tool results arrive as a list of blocks."""
    if entry.get("type") != "user":
        return False
    content = (entry.get("message") or {}).get("content")
    return isinstance(content, str) and bool(content.strip())


def summarize(path: Path) -> dict[str, Any]:
    totals = {key: 0 for key in USAGE_KEYS}
    seen: set[str] = set()
    models: set[str] = set()
    prompts = 0
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        entry = json.loads(raw)
        if _is_user_prompt(entry):
            prompts += 1
            continue
        if entry.get("type") != "assistant":
            continue
        message = entry.get("message") or {}
        msg_id = str(message.get("id") or "")
        if not msg_id or msg_id in seen:
            continue
        seen.add(msg_id)
        if message.get("model"):
            models.add(str(message["model"]))
        usage = message.get("usage") or {}
        for key in USAGE_KEYS:
            totals[key] += int(usage.get(key) or 0)
    return {
        **totals,
        "total_tokens": sum(totals.values()),
        "assistant_messages": len(seen),
        "user_prompts": prompts,
        "models": sorted(models),
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Sum token usage from a Claude Code transcript.")
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--json", action="store_true", help="Print JSON instead of key: value lines.")
    args = parser.parse_args(argv)
    data = summarize(args.transcript)
    if args.json:
        print(json.dumps(data, indent=2))
        return 0
    for key, value in data.items():
        print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
