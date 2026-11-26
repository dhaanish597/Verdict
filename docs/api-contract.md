# Flagsmith API & CLI Contract (Phase 0 Spike)

Recorded on 26 Nov 2026 against local self-hosted Flagsmith `2.295.2` (`http://localhost:8800`) using `flagsmith` CLI `v2.0.0` and Python SDK `flagsmith` `6.7.0`. All raw, sanitised responses live in `tests/fixtures/api/`.

## 1. CLI & Auth

| Step | Command | Status | Key fields | Fixture |
| --- | --- | --- | --- | --- |
| 1a | `flagsmith --version` | 0 | `flagsmith version v2.0.0` | `01-cli-version.json` |
| 1b | `flagsmith auth status --json` | 0 | `apiUrl`, `credentialSource`, `kind`, `organisations[].{id,name,role}` | `02-auth-status.json` |
| 1c | `flagsmith config --json` | 0 | `configPath`, `project.{source,value}`, `environment.{name,source,value}`, `apiUrl.value`, `sdkApiUrl.value` | `03-config.json` |
| 2a | `flagsmith api api/v1/environments/<key>/warehouse-connections/` | 0 | Array of `{id, name, status, warehouse_type, config.source, total_events_received}` | `04-warehouse-connections.json` |
| 2b | `flagsmith api api/v1/environments/<key>/warehouse-connections/<id>/events/` | 0 | `{events: [...], is_truncated: bool}` | `05-warehouse-events.json` |
| 3 | `flagsmith api version/` | 0 | `{image_tag, experimentation_enabled, is_enterprise, is_saas, package_versions}` | `06-server-version-api.json` |

## 2. Features, Variants & Environments

| Step | Command | Status | Key fields | Fixture |
| --- | --- | --- | --- | --- |
| 4a | `flagsmith feature create <f> --value control --enabled --json` | 0 | `{id, name, type, default_value, enabled}` | `07-feature-create.json` |
| 4b | `flagsmith feature variant add <f> --value <v> --key <k> --weight 0 --json` | 0 | Empty `{}` on stdout | `08-variant-add.json` |
| 4c | `flagsmith feature get <f> --json` | 0 | `{id, name, type, default_value, enabled, variants: [{id, key, value, weight}]}` | `09-feature-get.json` |
| 11a | `flagsmith environment get <dev_key> --json` | 0 | `{id, uuid, name, project, minimum_change_request_approvals}` | `23-environment-dev.json` |
| 11b | `flagsmith environment get <prod_key> --json` | 0 | `{id, uuid, name, project, minimum_change_request_approvals}` | `24-environment-prod.json` |
| 14a | `flagsmith feature update <f> --archive --json` | 0 | `{id, name, type, default_value, enabled, variants}` | `33-feature-archive.json` |
| 14b | `flagsmith feature list --json` | 0 | Archived feature is omitted from the list | `35-feature-list-after-archive.json` |

## 3. Experiment Lifecycle & Errors

All paths sit under `api/v1/environments/<env_key>/` via `flagsmith api <path> [-X POST] [--input -]`.

| Step | Endpoint / Command | Status | Key fields / Error detail | Fixture |
| --- | --- | --- | --- | --- |
| 5a | `POST experiment-metrics/` | 0 | `{id, name, aggregation, direction, definition: {version, event}}` | `10-metric-create.json` |
| 5b | `POST experiments/` | 0 | `{id, feature, name, hypothesis, status: "created", metrics}` | `11-experiment-create.json` |
| 5c | Duplicate `POST experiments/` | 1 (409) | `{"detail":"An active experiment already exists for this feature."}` | `12-experiment-duplicate-409.err.json` |
| 6 | `POST experiments/<id>/results/refresh/` before start | 1 (400) | `{"detail":"Cannot refresh results before the experiment starts."}` | `13-results-refresh-before-start.err.json` |
| 7a | `POST experiments/<id>/start/` | 0 | `{id, status: "running", started_at}` | `14-experiment-start.json` |
| 7b | `flagsmith flag update <f> --value x --yes --json` while running | 0 | Updates environment default (`segment_overrides: 1` stays active for experiment) | `15-flag-update-while-running.json` |
| 9a | `POST experiments/<id>/exposures/refresh/` | 0 | Empty body (HTTP 202) | `17-exposures-refresh.json` |
| 9b | `POST experiments/<id>/results/refresh/` | 0 | Empty body (HTTP 202) | `18-results-refresh.json` |
| 9c | `GET experiments/<id>/exposures/` | 0 | `exposures.{as_of, is_final, last_error_at, payload.{excluded_identities, timeseries.points[].new_identities}}` | `19-exposures-get.json` |
| 9d | `GET experiments/<id>/results/` | 0 | `results.{as_of, is_final, last_error_at, payload.{srm_p_value, metrics[].{metric_id, variants.<k>.{n,sum,sum_squares}, inference.<k>.{chance_to_win,lift,ci_low,ci_high}}}}` | `20-results-get.json` |
| 9e | Immediate second `POST .../results/refresh/` | 1 (429) | `{"detail":"A refresh was requested recently. Try again later. Expected available in <N> seconds."}` | `21-results-refresh-throttled.err.json` |
| 10 | `flagsmith eval <f> --identity <id> --json` while running | 0 | `{name, enabled, value, reason: "TARGETING_MATCH; segment=experiment-<id>-rollout", variant}` | `22-eval-running.json` |
| 12a | `POST experiments/<id>/complete/` (`variant`) | 0 | `{status: "completed", rollout_decision: "variant", rollout_variant: <id>}` | `25-experiment-complete-variant.json` |
| 12b | `flagsmith flag get <f> --json` after complete | 0 | `segment_overrides: 0`, winning variant has `weight: 100` | `27-flag-get-after-complete.json` |
| 12c | `flagsmith eval <f> --identity verdict-probe-<1..5> --json` | 0 | All 5 probes return `value: "trial"`, `reason: "STATIC"` | `28-eval-probes-after-complete.json` |
| 13a | `POST experiments/<id>/complete/` (`control`) + `eval` | 0 | `status: "completed"`, `eval` returns `value: "control"`, `reason: "STATIC"` | `29-experiment-complete-control.json`, `30-eval-after-abort.json` |
| 13b | `POST experiments/<id>/pause/` + `eval` | 0 | `status: "paused"`, `eval` still matches segment override (`TARGETING_MATCH; segment=experiment-<id>-rollout`) | `31-experiment-pause.json`, `32-eval-while-paused.json` |

## 4. Python SDK (`flagsmith` 6.7.0)

Verified from `inspect.signature` (`tests/fixtures/api/16-python-sdk-signatures.json`):

- `EventProcessorConfig(events_api_url: str = ..., max_buffer_items: int = 1000, flush_interval_seconds: float = 10.0)`
- `Flagsmith(environment_key, api_url, enable_events=True, event_processor_config=...)`
- `get_experiment_flag(feature_name: str, identifier: str, traits=None)`
- `track_event(event: str, identifier: Optional[str] = None, value=None, traits=None, metadata=None)`
- `flush_events() -> None`
- `close(timeout_seconds: float = 5) -> None`

## 5. Differences from PLAN section 4

1. **Server version:** `flagsmith api version/` works directly and returns `image_tag` (`"2.295.2"`) and `experimentation_enabled` (`true`).
2. **Warehouse events endpoint:** `GET warehouse-connections/<id>/events/` returns HTTP 200 `{events, is_truncated}` on the `flagsmith_database` warehouse (does not return 400).
3. **Interactive CLI prompts:** `flagsmith flag update` blocks waiting for confirmation on stdin unless `--yes` is passed. Always pass `--yes` or close stdin (`input=""`) in non-interactive subprocess calls.
4. **Flag update while running:** `flagsmith flag update --value x --yes` succeeds (rc=0) on the environment default while the experiment's segment override remains active (`segment_overrides: 1`).
5. **Change-request field:** Confirmed on `flagsmith environment get <key> --json` as `minimum_change_request_approvals` (`null` when disabled; integer when enabled).
6. **Archive verification:** `flagsmith feature get <f> --json` does not include an `is_archived` field; archival is confirmed by absence from `flagsmith feature list --json` (or via `api/v1/projects/<pid>/features/<fid>/`).
7. **SRM p-value at 300 identities:** `results.payload.srm_p_value` was `null` at 300 total identities (141 vs 159). Readout gates must treat `srm_p_value is None` as no SRM warning.
