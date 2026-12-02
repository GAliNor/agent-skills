# Vue frontend checklist

For each applicable item, establish cost, frequency and the affected journey. Record evidence and a focused correction; framework patterns alone do not prove a performance defect. Preserve the component → store → service flow and the repository's module/plugin conventions.

## Startup API calls and data flow

- Locate the configured HTTP client and service imports first (`rg` for `axios.create`, `fetch`, plugin/service names), then trace store actions and their component/router triggers. Avoid a broad `.get(` search that mostly finds Map lookups.
- Map measured calls to `endpoint | trigger file:line | first-view need | proposed loading`. Check root layouts, router guards, plugin/store initialization and hidden tabs/modals with unconditional `onMounted` loads. Confirm static candidates against actual navigation evidence.
- Fetch hidden UI on first open; below-fold sections when visible; another route's data on that route. Deduplicate in-flight identical reads and keep freshness/cancellation behavior explicit. A prefetch should have a measured next-navigation benefit rather than loading every route on boot.
- Parallelize independent work while retaining section-specific failure handling (`Promise.allSettled` where appropriate). Retain real dependencies between calls. Keep polling scoped to the visible consumer and stop it on unmount.
- Use `AbortController` through the actual client wrapper for route/filter changes, plus an appropriate input debounce (often around 300 ms). Ignore intentional cancellation rather than showing a false error. Check stale responses cannot overwrite a newer result.
- Prefer server pagination/filtering for growing lists and viewport requests for large map datasets. A new response shape/composite endpoint or change to business filtering is a proposal, not a frontend-only quick fix.

## JS weight and loading

- Lazy-load route views and expensive panels with Vue dynamic imports/`defineAsyncComponent` when not needed initially; verify initial bytes actually drop. Preserve route guards, error handling and plugin ownership.
- Trace maps, charts, editors, PDF and WebGL code in the initial chunk. A map library is legitimate when the first view is the map; report its cost separately.
- Check imports that defeat tree shaking, whole icon/UI packs and duplicate package versions. Namespace imports are not automatically unshakable. Dependency changes, replacements, deduplication overrides and build-target changes remain proposals.
- Check unnecessary polyfills, dev mocks/source maps shipped to users, and compression at the effective proxy. Offline gzip estimates do not prove `Content-Encoding` on the wire.
- Chunk only around actual reuse/loading evidence and the installed Vite options. Avoid a single oversized vendor chunk or a burst of tiny serial chunks.
- Preload only critical images/fonts; preconnect only to required permitted origins. Module/deferred scripts should not block the initial shell unnecessarily. Keep tiny required runtime configuration ordered correctly.

## Fonts

- Inventory used families, weights and scripts against loaded files; prefer WOFF2 and an appropriate variable/subset plan. Keep Arabic, French accents, RTL needs and digits intact.
- Check `font-display`, fallback metrics (`size-adjust`/ascent overrides where supported), and visible layout shifts. Limit critical font preloads to those the first view actually uses.
- Evaluate self-hosting/license and icon-font replacement as proposals when new files or dependencies are required. Avoid dropping a font subset based only on one test page's language.

## Rendering, runtime and memory

- Profile long lists before virtualizing or paginating. DOM count, row cost and actual device timings matter more than a fixed row threshold. Preserve keyboard navigation, focus and variable-height/scroll restoration behavior; adding a virtualization library is a dependency proposal.
- Inspect large deeply reactive datasets and expensive `deep` watchers. `shallowRef`/`markRaw` can reduce proxy work when consumers rely on replacement or opaque library objects; verify nested mutation/update semantics before changing them.
- Use computed values for expensive repeated derivations where dependencies are stable. Measure hot components, unstable keys, repeatedly allocated props, and avoid index keys for changing lists.
- Throttle/debounce high-frequency scroll/resize/input handlers appropriately. Split heavy synchronous parsing, filtering or geometry work; propose a worker when justified by long tasks rather than adding infrastructure speculatively.
- Look for layout reads after writes in tight loops; prefer compositor-friendly transform/opacity animations. Check persistent heavy effects, canvas/WebGL frame costs and reduced-motion behavior.
- Verify listeners, intervals, observers, subscriptions, workers and map/WebGL resources are released on unmount. Compare repeated navigation memory behavior, not a single heap snapshot alone.

## HTTP, cache and resilience

- Check response size/field use, compression and conditional GET behavior with the backend checklist. Keep cache keys scoped to actor/Site/query and invalidate correctly after writes and logout.
- Reference-data TTL/store caching must preserve freshness requirements. Private/authenticated data stays private; shared-cache or auth-storage changes are proposals.
- Hashed immutable assets, HTML/runtime config and uploaded media have different invalidation needs. Inspect actual local proxy responses and nginx `add_header` inheritance; deployment changes remain proposals. Edge behavior needs supplied evidence, not a request to production.
- CSS: check initial/global bytes, duplicate framework styles, Tailwind content detection, serial `@import` chains and expensive repeated filters/backdrops/shadows. Consider `content-visibility` only with stable sizing and accessibility checks.
- List third-party scripts/embeds and prove first-view necessity. Defer or use facades where appropriate; preserve consent and required behavior. Audit runtime must not contact unauthorized external integrations.
- UI should acknowledge input promptly, expose loading/error/retry states and avoid infinite spinners/retries. Independent failures should not blank the whole page (`onErrorCaptured`/app handler where appropriate).
- Bound retries with backoff, time out requests, and prevent stale-chunk recovery loops (for example a guarded one-time reload through the existing Vite/router error path). Treat broad retry/transaction/idempotency changes as proposals.
