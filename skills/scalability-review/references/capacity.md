# Capacity evidence and architectural decisions

Use this while discovering topology and writing the design-technique table. Verify installed-version behavior from lockfiles, local help or the linked primary docs when it matters. Values below are questions and formulas, not settings to apply automatically.

## Runtime inventory

| Layer | Read or inspect locally | Evidence to collect |
| --- | --- | --- |
| Workload/front | Requests-by-view docs, routes, stores and services | Requests per journey, payload bytes, fan-out, pagination, duplicate loads, offline replay behavior, actor/Site filters and image traffic |
| API | Deploy command, replicas, `--workers`, `--reload`, concurrency/backlog/timeouts; sync/async route and dependency behavior | Process count; CPU vs wall time; thread/event-loop stalls; request latency and 429/503/500 counts by route |
| SQLAlchemy | Engine creation and every process/fork initializer | Pool size, overflow, timeout, checked-out/waiting connections and independent pools; disposal of inherited pools in Celery children |
| Postgres | Server version/settings, indexes/migrations, representative SQL and plans | Connection use/waits, lock/transaction age, query calls/time/rows/buffers, data size, CPU/I/O and temp spills |
| Redis | Whether broker/results/cache share an instance; `INFO` and relevant `CONFIG GET` only | Memory limit/use, policy, eviction/errors, persistence, clients and measured queue depth; never dump key values or credentials |
| Celery | Concurrency/pool, queues, prefetch/acks, retries, time limits and result retention | Queue depth/oldest age, service time and retry/failure rate; idempotency and behavior when Redis or an integration is slow |
| nginx/Tunnel | Local proxy routes, limits/timeouts, trusted proxies, gzip/cache/public-object mappings | Keepalive/connections, status/latency, cache hit/revalidation behavior and request-path limits; note the untested edge/Tunnel hop |
| Storage/dependencies | Object storage client and any request-path remote calls | Timeouts/retries, thread and DB-session hold time, bytes/variants/cache headers and local fake dependency configuration |

Inspect configured values and runtime values separately. Defaults can vary by version. A one-process CPU ceiling is a hypothesis to test, not a reason to raise workers immediately. Async endpoints can still block when they call sync libraries directly.

## Explicit budgets

**Connections:** include every independently pooled API worker, Celery child, scheduler, migration/admin process and replica:

`sum(process_count × (pool_size + max_overflow)) + other_clients + operational_spare ≤ max_connections − reserved_connections`

Use the actual Postgres version's reservation settings, including any role-reserved slots. Overflow is a cap, not a free allowance. Report whether the formula is a pessimistic maximum or observed usage. A finite connection budget does not prove enough throughput; inspect waits, query duration and CPU/I/O. Increasing thread tokens can increase pool waiters without increasing useful work.

**Memory:** combine per-process Python/worker baseline, concurrent password hashing, DB shared memory plus per-operation/per-query `work_mem`, active connections, Redis/queue growth, object upload buffers and the load generator. Compare peaks with container and host limits; avoid summing only idle RSS. Keep broker data out of an evicting cache policy. A separate cache instance may be a proposal if measurements justify it.

**Backlog:** for each queue record ingress rate, service time/concurrency, oldest age and growth during and after load. A queue that never drains has moved the bottleneck. Do not treat a Redis `LLEN` for one queue as all Celery work; discover routing and reserved/scheduled tasks.

**Dependencies:** total request-path delay includes attempts, backoff and timeouts. Inspect whether a DB transaction stays open while waiting on storage/mail/HTTP. Bound local dependency fault tests and propose production changes; do not contact an actual integration to measure its failure mode.

## Query evidence and indexes

1. Use disposable seeded data representative of several Sites and a full busy Season plus history. Record cardinalities and query parameters; tiny tables conceal scan costs.
2. If available, collect `pg_stat_statements` or scoped SQL instrumentation before and after the run. Rank by total time and by mean/tail time, not just the slowest individual query. Enabling a preload extension, logging or metrics is a local throwaway override/proposal, never an automatic committed infrastructure edit. Do not reset shared statistics on a non-disposable database.
3. Capture top read plans with `EXPLAIN (ANALYZE, BUFFERS)` only after verifying they are safe SELECT statements against the local fixture. ANALYZE executes the query; avoid volatile side effects and never use this workflow for real writes. Record planning vs execution time, estimated/actual rows, loops, buffer reads, sorts and rows removed.
4. Match Site/Season filters, joins, sorting and pagination to leading index columns. Foreign keys do not automatically provide referencing indexes in Postgres. Check existing composite/partial/unique indexes before proposing another; a small-table sequential scan alone is not a defect. Record write/storage cost and migration locking concerns.
5. Validate a proposed narrow index against the same query/data before and after, following the repo's migration convention. Run migration upgrade/downgrade and relevant read tests locally when supported. Leave semantic constraints, column changes and uncertain migration behavior as proposals.

## Twelve design techniques

Fill every row. Keep the `needed now / at N× / never for this target` verdict separate from whether the current code already satisfies it. These prompts guide evidence; they are not the verdicts.

| Technique | Evidence and decision trigger |
| --- | --- |
| Cache | Inventory HTTP/ETag/client caches first. Consider a server cache when a measured repeatable read still dominates after query/index fixes. State key ownership, actor/Site scope, invalidation and memory/TTL; a broker is not a disposable cache. |
| Queue | Identify current side-effect queues, replay and backpressure. Queue expensive side effects when measured latency/availability needs it. Preserve synchronous business refusals and write semantics; queueing database writes is a product/data-model proposal. |
| Load balancer | Distinguish reverse proxy, API worker processes and multiple hosts. More workers are a proposal when a core saturates and DB/memory budgets permit; multi-host balancing needs measured capacity/availability requirements. Tunnel replicas are not automatically application load balancing. |
| Read replicas | Measure primary read saturation after query fixes. Include replica lag, read-after-write requirements, routing and operational cost; a replica on the same host shares resources. Availability replicas are a separate requirement. |
| Sharding | Require evidence that a single database cannot meet measured storage/write capacity after simpler options. Account for cross-Site transactions/reporting and migrations. Partitioning and sharding solve different problems. |
| Indexes | Find growing filter/join/sort patterns, query plans and existing leading indexes. A narrow demonstrated missing index may qualify for staging; broad mechanical indexing does not. |
| Object storage + CDN | Trace object URLs and upload variants, immutable vs overwritten keys, public vs private cache scope, signed URL behavior and transferred bytes. Keep private objects private; public illustration improvements may belong in `perf-audit`. |
| Retry with backoff | Inspect bounded retries, full jitter, timeouts and offline reconnect bursts. Distinguish transient failures from business refusals; prevent retries from multiplying load across layers. |
| Rate limiting | Measure expensive/abusable endpoints, password-hash cost and overload behavior. Choose keys and bursts with shared NAT users in mind; check 429 and retry policy. Auth/nginx/edge policy changes stay proposals. |
| Circuit breaker | Inventory synchronous dependencies and actual cascading failures. Compare bounded timeouts/retries/failures with breaker state/operational cost before proposing a library. |
| Idempotency keys | Trace one logical write/replay through client ID/key, transaction, unique constraint and task delivery. Inspect tests and race behavior statically; load-testing real writes is not required. Any semantic fix stays a proposal. |
| Logs / metrics / tracing | Check route/status/duration, query cost, pool waits, queue age and correlation. Recommend the smallest measurements that locate the bottleneck; distributed tracing needs a useful backend and cross-service question. Redact tokens and personal data. |

An unsupported multiplication is not an `at N×` answer. Prefer `at N× — threshold not measured; next test is …` to guessing. For `never for this target`, give the bounded reason and the signal that would reopen the decision.

## Primary references

- [Uvicorn settings](https://www.uvicorn.org/settings/), [Starlette thread pool](https://www.starlette.io/threadpool/), [FastAPI concurrency](https://fastapi.tiangolo.com/async/)
- [SQLAlchemy pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html), [Postgres connection settings](https://www.postgresql.org/docs/current/runtime-config-connection.html), [EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html), [pg_stat_statements](https://www.postgresql.org/docs/current/pgstatstatements.html)
- [Redis eviction](https://redis.io/docs/latest/develop/reference/eviction/), [Celery optimization](https://docs.celeryq.dev/en/stable/userguide/optimizing.html), [Celery Redis broker](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html)
- [nginx proxy](https://nginx.org/en/docs/http/ngx_http_proxy_module.html), [nginx rate limiting](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html), [Cloudflare cache behavior](https://developers.cloudflare.com/cache/concepts/default-cache-behavior/)
