"""Production environment detection and change-request guard."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from verdict_lib.out import EXIT_REFUSED

ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / "assets"
DEFAULT_PATTERN = r"(?i)(^|[^a-z])(prod|production|live)([^a-z]|$)"


class GuardError(Exception):
    """Raised when a production or change-request guard refuses a write."""

    def __init__(self, code: str, hint: str, exit_code: int = EXIT_REFUSED) -> None:
        super().__init__(f"{code}: {hint}")
        self.code = code
        self.hint = hint
        self.exit_code = exit_code


def load_config(root: Path) -> dict[str, Any]:
    local_cfg = root / ".verdict" / "config.json"
    if local_cfg.is_file():
        return json.loads(local_cfg.read_text(encoding="utf-8"))
    default_cfg = ASSETS_DIR / "config.default.json"
    if default_cfg.is_file():
        return json.loads(default_cfg.read_text(encoding="utf-8"))
    return {
        "protected_environments": ["Production", "Prod", "Live"],
        "production_name_pattern": DEFAULT_PATTERN,
        "probe_identity_prefix": "verdict-probe-",
    }


def is_production(env_name: str, root: Path) -> bool:
    cfg = load_config(root)
    protected = {str(e).lower() for e in cfg.get("protected_environments", [])}
    if env_name.lower() in protected:
        return True
    pattern = str(cfg.get("production_name_pattern", DEFAULT_PATTERN))
    return bool(re.search(pattern, env_name))


def env_class(env_name: str, root: Path) -> str:
    return "prod" if is_production(env_name, root) else "dev"


def check_change_requests(env_obj: dict[str, Any]) -> None:
    """Refuse direct writes if minimum_change_request_approvals is set."""
    min_approvals = env_obj.get("minimum_change_request_approvals")
    if min_approvals is not None:
        name = env_obj.get("name", "environment")
        raise GuardError(
            "change_requests_enabled",
            f"Environment {name} requires {min_approvals} change-request approval(s); use the Flagsmith dashboard",
        )


def required_gate_level(action: str, is_prod: bool) -> str:
    if action == "abort":
        return "soft"
    return "hard" if is_prod else "soft"
