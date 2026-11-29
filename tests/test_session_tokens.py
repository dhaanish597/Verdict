"""Tests for evals/session_tokens.py: token totals from one interactive Claude Code transcript."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "evals" / "session_tokens.py"


def _assistant(msg_id: str, model: str, inp: int, out: int, read: int, create: int) -> dict:
    return {
        "type": "assistant",
        "message": {
            "id": msg_id,
            "model": model,
            "usage": {
                "input_tokens": inp,
                "output_tokens": out,
                "cache_read_input_tokens": read,
                "cache_creation_input_tokens": create,
            },
        },
    }


def test_sums_each_message_once_and_counts_user_prompts(tmp_path: Path) -> None:
    lines = [
        {"type": "user", "message": {"role": "user", "content": "Use the skill to test X"}},
        _assistant("m1", "claude-sonnet-5-5", 3, 10, 100, 50),
        # The same message id appears again when a reply has several content blocks.
        _assistant("m1", "claude-sonnet-5-5", 3, 10, 100, 50),
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result"}]}},
        _assistant("m2", "claude-sonnet-5-5", 2, 20, 200, 0),
        {"type": "user", "message": {"role": "user", "content": "Approved."}},
    ]
    path = tmp_path / "session.jsonl"
    path.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(path), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    assert data["input_tokens"] == 5
    assert data["output_tokens"] == 30
    assert data["cache_read_input_tokens"] == 300
    assert data["cache_creation_input_tokens"] == 50
    assert data["total_tokens"] == 385
    assert data["assistant_messages"] == 2
    assert data["user_prompts"] == 2
    assert data["models"] == ["claude-sonnet-5-5"]
