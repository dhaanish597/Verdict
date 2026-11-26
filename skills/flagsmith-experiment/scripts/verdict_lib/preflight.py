"""Preflight checks: CLI v2+, auth, config, environment class, warehouse, server version."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from verdict_lib import cli, guard

VER_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def _parse_cli_version(raw: str) -> str:
    match = VER_RE.search(raw)
    if not match:
        raise cli.FlagsmithError("cli_version", f"Could not parse flagsmith CLI version: {raw}")
    major = int(match.group(1))
    if major < 2:
        raise cli.FlagsmithError("cli_version", f"Flagsmith CLI v2+ required, found {match.group(0)}")
    return match.group(0)


def run_preflight(root: Path) -> dict[str, Any]:
    """Run all preflight checks and return a summary dict."""
    ver_raw = cli.run(["--version"], expect_json=False, cwd=root)
    cli_ver = _parse_cli_version(str(ver_raw))
    cli.run(["auth", "status"], cwd=root)
    cfg = cli.run(["config"], cwd=root)
    env_cfg = cfg.get("environment") or {}
    env_key = env_cfg.get("value")
    env_name = env_cfg.get("name") or ""
    if not env_key:
        raise cli.FlagsmithError("no_environment", "Run flagsmith init or set FLAGSMITH_ENVIRONMENT")

    env_obj = cli.run(["environment", "get", str(env_key)], cwd=root)
    resolved_name = str(env_obj.get("name") or env_name or "unknown")
    eclass = guard.env_class(resolved_name, root)
    cr_approvals = env_obj.get("minimum_change_request_approvals")

    wh_list = cli.run(["api", f"api/v1/environments/{env_key}/warehouse-connections/"], cwd=root)
    connected = isinstance(wh_list, list) and any(
        str(w.get("status", "")).lower() == "connected" for w in wh_list
    )
    if not connected:
        raise cli.FlagsmithError("no_warehouse", "No connected warehouse found for this environment")

    srv = cli.run(["api", "version/"], cwd=root)
    if not srv.get("experimentation_enabled"):
        raise cli.FlagsmithError("experimentation_off", "EXPERIMENTATION_ENABLED is false on server")
    server_ver = str(srv.get("image_tag") or srv.get("package_versions", {}).get(".", "unknown"))

    return {
        "cli": cli_ver,
        "server": server_ver,
        "env": resolved_name,
        "class": eclass,
        "warehouse": "connected",
        "change_requests": "on" if cr_approvals is not None else "off",
        "git": "ok" if shutil.which("git") else "missing",
        "gh": "ok" if shutil.which("gh") else "missing",
    }
