# SDK Wiring Reference

Instrument every experiment with four guarantees: events enabled, stable persisted identity, exact flag and metric event names, and explicit flush before exit.

## Minimum SDK Versions

| SDK | Minimum | Exposure Call | Conversion Call | Flush / Close |
| --- | --- | --- | --- | --- |
| JS / React (`@flagsmith/flagsmith`) | `12.4.0` | `useExperiment(flag)` / `getExperimentFlag(flag)` | `trackEvent(name)` | `await flushEvents()` |
| Python (`flagsmith`) | `6.3.0` | `get_experiment_flag(flag, identifier=id)` | `track_event(name, identifier=id)` | `flush_events()` + `close()` |
| Node.js (`@flagsmith/nodejs`) | `9.1.0` | `getExperimentFlag(flag, id)` | `trackEvent(name, id)` | `await close()` |
| Java / Go / Flutter | `8.2.0` / `v5.3.0` / `6.2.0` | `getExperimentFlag` | `trackEvent` | `close()` / `FlushEvents(ctx)` / `await flushEvents()` |

## React / Vite (`@flagsmith/flagsmith` 12.4.0+)

On self-hosted Flagsmith, pass the events URL inside `eventProcessorConfig.eventsApiUrl`. A top-level `eventsApiUrl` is ignored and sends events to Flagsmith Cloud.

```tsx
import flagsmith from '@flagsmith/flagsmith'
import { FlagsmithProvider, useExperiment, useFlagsmith } from '@flagsmith/flagsmith/react'

const visitorId = getPersistedVisitorId() // stored in localStorage, never randomUUID() per render

window.addEventListener('pagehide', () => {
  void flagsmith.flushEvents()
})

<FlagsmithProvider
  flagsmith={flagsmith}
  options={{
    environmentID: import.meta.env.VITE_FLAGSMITH_ENVIRONMENT_KEY,
    api: import.meta.env.VITE_FLAGSMITH_API_URL,
    identity: visitorId,
    enableEvents: true,
    eventProcessorConfig: {
      eventsApiUrl: import.meta.env.VITE_FLAGSMITH_EVENTS_URL,
    },
  }}
>
  <App />
</FlagsmithProvider>
```

Inside the component:

```tsx
const fs = useFlagsmith()
const exp = useExperiment('checkout_cta')
const label = exp?.value === 'trial' ? 'Start 14-day free trial' : 'Start free'

function handleClick() {
  fs.trackEvent('checkout_started')
}
```

## Python (`flagsmith` 6.3.0+)

Never set `max_buffer_items=1` — high throughput drops buffered events. Use the default buffer size (`1000`), flush periodically, and always call `close()`.

```python
from flagsmith import Flagsmith
from flagsmith.analytics import EventProcessorConfig

fs = Flagsmith(
    environment_key=os.environ["FLAGSMITH_ENVIRONMENT_KEY"],
    api_url=os.environ["FLAGSMITH_API_URL"],
    enable_events=True,
    event_processor_config=EventProcessorConfig(
        events_api_url=os.environ["FLAGSMITH_EVENTS_URL"],
        max_buffer_items=1000,
        flush_interval_seconds=1.0,
    ),
)
flag = fs.get_experiment_flag("checkout_cta", identifier=user_id)
fs.track_event("checkout_started", identifier=user_id)
fs.flush_events()
fs.close()
```

## Node.js (`@flagsmith/nodejs` 9.1.0+)

```ts
const fs = new Flagsmith({
  environmentKey: process.env.FLAGSMITH_ENVIRONMENT_KEY!,
  apiUrl: process.env.FLAGSMITH_API_URL,
  enableEvents: true,
})
const flag = await fs.getExperimentFlag('checkout_cta', userId)
fs.trackEvent('checkout_started', userId)
await fs.close()
```

## Static Lint Checks (`verdict.py lint`)

1. SDK version in `package.json` or `requirements.txt` meets the minimum.
2. `enableEvents: true` or `enable_events=True` is present.
3. Exact experiment flag name is passed to `useExperiment` / `getExperimentFlag` / `get_experiment_flag`.
4. Exact case-sensitive metric event name is passed to `trackEvent` / `track_event`.
5. `identify` / `identifier=` does not receive an inline `randomUUID` / `uuid4` / `Math.random`.
6. `flushEvents`, `flush_events`, or `close` is called.
7. No hardcoded `ser.*` or literal environment keys exist in source files.
