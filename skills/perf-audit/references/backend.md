# FastAPI, Postgres, Redis and Celery checklist

Read the actual sync/async/session and integration patterns first. Preserve route → service → business/helpers/models/integrations boundaries; performance work must preserve authorization, Site scoping and transaction semantics.

## Queries per request and N+1

- Count statements on representative list/detail/dashboard requests with increasing row counts and a fresh ORM session. Record query count, elapsed database time, request time and response bytes separately. Repeated HTTP calls and database N+1 are separate causes.
- Trace each serialized relationship and derived field back to its query. Compare baseline loading with `raiseload("*")` in an appropriate local query/route test to expose unexpected lazy relationship loads. Do not add it blindly to production queries or assume it catches every SQL operation (flushes/explicit queries need separate counts).
- Consider `selectinload` for collections and `joinedload` for many-to-one when the response actually needs those relationships. Avoid changing result multiplicity, pagination, filters, authorization or lock behavior; inspect SQL and the output contract.
- Check repeated per-row counts/sums/lookups and move proposed aggregates to bounded SQL queries. Prefer shaped screen responses over requests that hydrate every row separately, but endpoint/schema changes remain proposals.
- Verify pagination limits and deterministic unique ordering. A growing history may need a keyset design; changing public pagination semantics is a proposal. Do not remove Site filters to make a query faster.

## Indexes and query plans

- Inventory indexes, foreign keys and observed filter/join/order combinations. Check existing composite leading columns and duplicates before proposing another index. A foreign key declaration is not proof that its referencing columns are indexed.
- Capture representative local plans with actual dataset size/selectivity. A sequential scan on a tiny table can be correct; a missing index is confirmed only with query/workload evidence and an appropriate plan comparison.
- A narrow missing non-unique index can qualify under the shared contract: follow migration conventions, test only on disposable local data, record write/storage cost and reversibility, and stage its definition. Constraint, uniqueness, column or relationship changes remain data-model proposals. Production migration execution is outside this audit.
- Inspect sorts spilling to disk, repeated large scans, inefficient ORM projections and Python-side aggregation. New extensions, pool sizes, worker counts and database server settings are infrastructure proposals.

## Payloads, HTTP caching and compression

- Measure actual response bytes and fields consumed by the view. Check Pydantic/ORM serialization cost and whether eager-loaded relationships leak into unnecessary output. Preserve response/auth contracts; a slim/composite endpoint design belongs in proposals.
- Inspect effective gzip/Brotli support on suitable responses and `Vary: Accept-Encoding`; avoid double compression or compressing formats that gain nothing. Confirm decompressed content and content-type semantics remain correct.
- For GETs, inspect ETag/Last-Modified, conditional requests and 304 body behavior. A 304 can save transfer while still doing expensive database work, so measure server work too.
- Verify private/authenticated responses cannot enter public/CDN caches and validators/cache keys honor actor, permissions, Site, filters and locale. An arbitrary cache header change is not a performance quick fix. Public reference caching requires evidence its content and authorization are safe to share.
- Confirm middleware ordering, error responses and streaming do not bypass or break cache/compression semantics. Read the effective nginx path as well as the app middleware.

## Blocking work, integrations and Celery

- Sync SQLAlchemy, object-storage clients, image decoding or password hashing inside `async def` can block the event loop. Trace actual blocking calls before proposing an async/sync change; preserve the existing FastAPI execution model and session lifetime.
- Profile serialization/CPU work and object-storage round trips separately from SQL time. Use bounded local fakes for mail/SMS/remote calls. Check deadlines, retries and amplification when a downstream service fails.
- Compare enqueue latency, queue age, execution duration, retries and failures. Broker connectivity alone does not prove tasks are processed. Inspect task results/metrics through existing local tooling with parameter values redacted.
- Work the user need not wait for may fit Celery after transaction commit; changing side-effect timing, outbox publication, retry/idempotency semantics or task topology is a proposal. Tiny rare image work need not be queued merely because Celery exists; measure upload latency and expected frequency.
- Check task payloads carry IDs rather than large blobs/ORM objects, workers open their own sessions, and repeated work/retries do not duplicate side effects. Distinguish slow DB/object-store dependencies from a CPU-bound worker before recommending more concurrency.

## Redis

- Establish each use: broker, task results, application cache, sessions or rate limits. Measure existing hit/miss/latency/eviction/memory indicators using bounded commands; never scan the whole keyspace with `KEYS *` or dump values containing tokens/PII.
- Verify TTL, key cardinality, invalidation and actor/Site scoping before recommending caching. A local cache-hit improvement that serves another Site's data is a regression.
- Inspect oversized values, redundant round trips and unbounded result retention. Adding a cache, changing eviction/maxmemory, separating Redis roles or altering broker persistence remains a proposal.

## Completion evidence

For each finding, connect the slow request/task to a code path and measured cause. Keep estimates labeled. Record local fixture cardinality, cold/warm state, queries/request and latency distribution before/after; a small fixture or a developer laptop does not establish production capacity. Use `scalability-review` for the separate workload/headroom experiment.
