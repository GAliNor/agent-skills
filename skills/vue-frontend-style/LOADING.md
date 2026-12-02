# Loading and requests: details

The rules in SKILL.md « Loading and requests » are the core; this file holds what only some changes need.

## Time-to-live

`LOAD_TTL_MS` in `global/composables/cached-load.ts`:

| Kind | TTL | Examples |
|---|---|---|
| reference | once per session | provinces, varieties, categories |
| configuration | 10 min | a site's prices and equipment |
| records | 60 s | clients, lots, payments, expenses |
| live | 15 s | an operator's live board (queues, boxes) |

A load past its TTL asks again on its next call; nothing reloads on a timer except a live board.

## Freshness across devices

- A view calls `useFreshView(load, { pollMs })` (`global/composables/use-fresh-view.ts`): it loads on entry, again when the user comes back to the tab and when the network returns. Since `load` goes through `cachedLoad`, only stale keys reach the server.
- `pollMs` only on live boards where another device's write matters within seconds; polling pauses while the page is hidden.
- Server-sent events and websockets wait until polling is shown to fall short.
- Switching site or season calls `invalidateLoads('<store>:')` for the stores that depend on it.

## Cancellation

- A search, filter or page change aborts the previous request: pass an `AbortController` signal through the service call config.
- A response for a site or season that is no longer current is dropped before it reaches state.

## HTTP caching

The backend fingerprints every GET with an `ETag` and answers 304 when unchanged; reference endpoints are cacheable for a day. The browser handles this on its own: never add cache-busting query parameters.

## The inventory

The requests-by-view document has one table per module:

| View | Request | When | Cache |
|---|---|---|---|
| `clients` list | `GET /api/client/clients?siteId=` | entry | `clients:<siteIds>` · records |
| client detail | `GET /api/client/clients/{id}/account` | lazy: opening a client | `client-account:<id>` · records |
| client form | `POST /api/client/clients` | write | — |

**When** is `entry`, `lazy: <trigger>`, `write` or `poll`. A view over its budget is flagged in the table with the composite endpoint it needs.

## Measuring

In development, count requests per view with DevTools (Network → Fetch/XHR, « Slow 4G »): open the view, come back to it, switch site. Compare with the inventory; a duplicate request or an entry request missing from the table is a bug.
