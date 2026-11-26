# Flagsmith CLI & Experimentation API Reference

All Flagsmith writes go through `scripts/verdict.py`, which invokes the `flagsmith` CLI v2+ binary. Direct reads by the agent must use `--json --jq '<expr>'` to keep output small.

## Read Commands (Agent Direct Use)

| Command | Purpose |
| --- | --- |
| `flagsmith --version` | Verify CLI v2.0.0+ |
| `flagsmith auth status --json --jq '{kind,apiUrl}'` | Check active credentials |
| `flagsmith config --json --jq '{project,environment}'` | Check bound project and environment |
| `flagsmith feature list --json --jq '.[].name'` | Check for flag name clashes (omits archived flags) |
| `flagsmith feature get <f> --json --jq '{id,type,variants}'` | Inspect feature ID and keyed variations |
| `flagsmith eval <f> --identity <id> --json --jq '{value,variant,reason}'` | Spot-check live evaluation |
| `flagsmith api version/ --jq '{image_tag,experimentation_enabled}'` | Read server version and feature flag |

## Experiment Endpoints (Called by `verdict.py` via `flagsmith api`)

All paths sit under `api/v1/environments/<env_key>/` using `flagsmith api <path> [-X METHOD] [--input -]`.

| Method & Path | Payload / Notes |
| --- | --- |
| `GET warehouse-connections/` | Must list at least one `status: "connected"` connection |
| `GET warehouse-connections/<id>/events/` | Returns `{events, is_truncated}` |
| `POST experiment-metrics/` | `{"name", "aggregation": "occurrence\|count\|sum\|mean", "direction": "up\|down\|informational", "definition": {"version": 1, "event": "<name>"}}` |
| `POST experiments/` | `{"feature": <id>, "name", "hypothesis", "metrics": [...], "experiment_rollout": {"enabled": true, "rollout_percentage": 100, "feature_state_value": {"type": "string", "value": "control"}, "multivariate_feature_state_values": [{"multivariate_feature_option": <var_id>, "percentage_allocation": 50}]}}` |
| `POST experiments/<id>/start/` | Transitions experiment to `running` |
| `POST experiments/<id>/pause/` | Transitions experiment to `paused` |
| `POST experiments/<id>/complete/` | `{"rollout_decision": "variant\|control\|disable", "rollout_variant": <id>}` (Flagsmith 2.295.0+) |
| `POST experiments/<id>/exposures/refresh/` | Triggers async exposure refresh (HTTP 202; 5-minute cooldown) |
| `POST experiments/<id>/results/refresh/` | Triggers async results refresh (HTTP 202; 5-minute cooldown) |
| `GET experiments/<id>/exposures/` | Returns `exposures.payload.{excluded_identities, timeseries.points[].new_identities}` |
| `GET experiments/<id>/results/` | Returns `results.payload.{srm_p_value, metrics[].{metric_id, variants, inference}}` |

## Common Errors and Hints

| Code | HTTP / Cause | Action |
| --- | --- | --- |
| `auth_error` | 401 / missing token | Run `flagsmith login` (Cloud) or source self-hosted credentials |
| `experiment_exists` | 409 on `POST experiments/` | Only one non-completed experiment may exist per feature |
| `throttled` | 429 on `refresh/` | Wait for the remaining cooldown seconds (`refresh_in=...s`) |
| `not_started` | 400 on `results/refresh/` | Run `launch` before `readout` |
| `not_found` | 404 | Verify feature name, project, and environment binding |

## CLI Non-Interactive Notes

- Always pass `--yes` to `flagsmith flag update` in non-interactive shells.
- `flagsmith feature get` does not expose `is_archived`; archive verification checks that the feature no longer appears in `flagsmith feature list`.
- The Flagsmith MCP server omits write endpoints (`start`, `pause`, `complete`), so never substitute MCP for `verdict.py`.
