"""Subprocess wrapper around the flagsmith CLI binary."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Optional

from verdict_lib.out import EXIT_FLAGSMITH
from verdict_lib.redact import redact_text

DEFAULT_TIMEOUT = 60
WAIT_RE = re.compile(r"Expected available in (\d+) seconds", re.IGNORECASE)


class FlagsmithError(Exception):
    """Typed error mapped from a non-zero flagsmith CLI invocation."""

    def __init__(self, code: str, hint: str, exit_code: int = EXIT_FLAGSMITH) -> None:
        super().__init__(f"{code}: {hint}")
        self.code = code
        self.hint = redact_text(hint)
        self.exit_code = exit_code


def cli_bin() -> str:
    return os.environ.get("VERDICT_FLAGSMITH_BIN", "flagsmith")


def _map_error(stderr: str, stdout: str, rc: int) -> FlagsmithError:
    combined = redact_text(f"{stderr}\n{stdout}".strip())
    low = combined.lower()
    if "401" in low or "unauthorized" in low or "token expired" in low or "not authenticated" in low:
        return FlagsmithError("auth_error", "Flagsmith auth missing or expired; run flagsmith login or source session.sh")
    if "409" in low or "already exists" in low:
        return FlagsmithError("experiment_exists", "An active experiment already exists for this feature")
    wait_match = WAIT_RE.search(combined)
    if wait_match or "429" in low or "requested recently" in low:
        secs = wait_match.group(1) if wait_match else "300"
        return FlagsmithError("throttled", f"Refresh throttled; retry in {secs}s")
    if "before the experiment starts" in low:
        return FlagsmithError("not_started", "Experiment has not started yet; run launch first")
    if "already completed" in low or "already been completed" in low or "cannot complete" in low:
        return FlagsmithError("already_completed", "Experiment is already completed; check status or run refs/pr-body")
    if "404" in low or "not found" in low:
        return FlagsmithError("not_found", f"Flagsmith resource not found: {combined[:120]}")
    return FlagsmithError("cli_error", f"flagsmith exited {rc}: {combined[:140]}")


def _build_cmd(args: list[str], jq: Optional[str], expect_json: bool) -> list[str]:
    cmd = [cli_bin(), *args]
    is_api = bool(args) and args[0] == "api"
    is_version = "--version" in args
    if expect_json and not is_api and not is_version and "--json" not in cmd:
        cmd.append("--json")
    if jq is not None and "--jq" not in cmd:
        cmd.extend(["--jq", jq])
    return cmd


def run(
    args: list[str],
    jq: Optional[str] = None,
    stdin: Any = None,
    expect_json: bool = True,
    cwd: Optional[Path] = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> Any:
    """Invoke the flagsmith CLI safely using list arguments only."""
    cmd = _build_cmd(args, jq, expect_json)
    stdin_text = json.dumps(stdin) if isinstance(stdin, (dict, list)) else (stdin if isinstance(stdin, str) else "")
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            input=stdin_text,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise FlagsmithError("timeout", f"flagsmith timed out after {timeout}s") from exc
    except FileNotFoundError as exc:
        raise FlagsmithError("cli_missing", f"flagsmith binary not found: {cli_bin()}") from exc

    if proc.returncode != 0:
        raise _map_error(proc.stderr, proc.stdout, proc.returncode)

    raw = proc.stdout.strip()
    if not expect_json:
        return redact_text(raw)
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return redact_text(raw)


def resolve_env_key(root: Path, ids: dict[str, Any]) -> str:
    """Resolve the active Flagsmith environment key without storing it in state.json."""
    if ids.get("environment_key"):
        return str(ids["environment_key"])
    cfg = run(["config"], cwd=root)
    key = str((cfg.get("environment") or {}).get("value") or "")
    if not key:
        raise FlagsmithError("no_environment", "Run flagsmith init or set FLAGSMITH_ENVIRONMENT")
    return key
