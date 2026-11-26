"""Hash-bound soft and hard TTY approvals in .verdict/<flag>/approvals.jsonl."""

from __future__ import annotations

import getpass
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, TextIO

from verdict_lib.out import EXIT_REFUSED
from verdict_lib.redact import redact_text
from verdict_lib.state import flag_dir


class ApprovalError(Exception):
    """Raised when an approval is missing, mismatched, or lacks a TTY."""

    def __init__(self, code: str, hint: str, exit_code: int = EXIT_REFUSED) -> None:
        super().__init__(f"{code}: {hint}")
        self.code = code
        self.hint = hint
        self.exit_code = exit_code


def approvals_path(root: Path, flag: str) -> Path:
    return flag_dir(root, flag) / "approvals.jsonl"


def hash_json(obj: Any) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def hash_worktree(root: Path) -> str:
    """Hash git diff HEAD plus untracked non-ignored files."""
    diff_proc = subprocess.run(
        ["git", "diff", "HEAD"],
        cwd=str(root),
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )
    untracked_proc = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        cwd=str(root),
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )
    hasher = hashlib.sha256()
    hasher.update(diff_proc.stdout.encode("utf-8"))
    for rel in sorted(line.strip() for line in untracked_proc.stdout.splitlines() if line.strip()):
        if rel.startswith(".verdict/"):
            continue
        fp = root / rel
        if fp.is_file():
            hasher.update(f"\nFILE:{rel}\n".encode("utf-8"))
            hasher.update(fp.read_bytes())
    return hasher.hexdigest()


def hash_ship_decision(experiment_id: int, decision: str, readout_id: str) -> str:
    return hash_json(
        {"experiment_id": experiment_id, "decision": decision, "readout_id": readout_id}
    )


def _write_approval(root: Path, flag: str, record: dict[str, Any]) -> dict[str, Any]:
    path = approvals_path(root, flag)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def record_soft(
    root: Path,
    flag: str,
    gate: str,
    sha: str,
    quote: str,
    extra: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    if not quote or not quote.strip():
        raise ApprovalError("missing_quote", "Soft approval requires --quote with the user's words")
    rec: dict[str, Any] = {
        "gate": gate,
        "sha": sha,
        "level": "soft",
        "actor": getpass.getuser(),
        "quote": redact_text(quote.strip()),
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if extra:
        rec.update(extra)
    return _write_approval(root, flag, rec)


def record_hard(
    root: Path,
    flag: str,
    gate: str,
    sha: str,
    env_name: str,
    stdin: Optional[TextIO] = None,
    stdout: Optional[TextIO] = None,
    extra: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    inp = stdin if stdin is not None else sys.stdin
    out_stream = stdout if stdout is not None else sys.stdout
    if not (inp.isatty() and out_stream.isatty()):
        raise ApprovalError(
            "tty_required",
            f"Hard approval for {env_name} requires a real terminal; run verdict.py approve {gate} --flag {flag} --hard in your own terminal",
        )
    out_stream.write(f"Hard approval: gate={gate} flag={flag} env={env_name} sha={sha[:12]}\n")
    out_stream.write(f"Type exact environment name ({env_name}) to confirm: ")
    out_stream.flush()
    typed = inp.readline().strip()
    if typed != env_name:
        raise ApprovalError("env_mismatch", f"Expected '{env_name}', got '{typed}'")
    rec: dict[str, Any] = {
        "gate": gate,
        "sha": sha,
        "level": "hard",
        "actor": getpass.getuser(),
        "env": env_name,
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if extra:
        rec.update(extra)
    return _write_approval(root, flag, rec)


def read_approvals(root: Path, flag: str) -> list[dict[str, Any]]:
    path = approvals_path(root, flag)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def has_approval(
    root: Path,
    flag: str,
    gate: str,
    sha: str,
    required_level: str,
) -> bool:
    for entry in reversed(read_approvals(root, flag)):
        if entry.get("gate") != gate:
            continue
        if sha and entry.get("sha") != sha:
            continue
        level = entry.get("level")
        if required_level == "soft" and level in ("soft", "hard"):
            return True
        if required_level == "hard" and level == "hard":
            return True
    return False
