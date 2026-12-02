---
name: scalability-review
description: Review capacity and 10× headroom for Vue, FastAPI, Postgres, Redis and Celery behind nginx or Cloudflare Tunnel, using bounded local load tests and an evidence-based design-technique table.
disable-model-invocation: true
---

# Scalability review

Read `~/.claude/audit/handover-format.md` before starting. It owns workspace provenance, allowed changes, local-only testing, staging, verification and the handover format. Load `fastapi-backend-style` for backend review and `vue-frontend-style` when tracing frontend journeys. Read the repository and affected modules' instructions.

## Establish the workload

Use the user's stated target. Otherwise default to **10 Sites, about 50 concurrent users during the November–January harvest peak, with 10× headroom**. State those defaults and proceed. Ask once only when a missing fact materially prevents a valid or safe test; keep doing independent static work while it is unresolved.

Record the workload separately from the generator configuration: Sites, active users, journey mix and think time, season/history volume, read/write ratio, resource budget and response/error objectives. Concurrent users are not requests per second. Derive an arrival rate from observed journeys or an explicit think-time assumption and report that assumption. Ten times an assumed rate tests that rate, not a proven population of 500 users.

Read-only journeys are the default: representative lists/searches, detail views, dashboards, history and public illustrations, under the correct actor/Site permissions. Cover the expensive first load and repeated navigation. Trace a main screen from component → store → service → endpoint → SQL, including background work it schedules. Any write journey needs isolated seeded data, local fake side effects, a bounded write count and cleanup before it is enabled.

Completion: the workload, arrival-rate conversion, acceptance thresholds, dataset and test boundaries are explicit; unknowns have named proof gaps.

## Discover and inspect the actual stack

Read [references/capacity.md](references/capacity.md) for the runtime inventory, connection/memory budgets, query evidence and the twelve design techniques. Derive values from this repository's compose/deploy files, entrypoints, lockfiles and safe local runtime introspection. Research examples are hypotheses, not current project facts.

Create an evidence table with `component | configured/runtime value | file:line or command | capacity implication | unknown`. Inspect uvicorn/reload mode, sync/async routes and blocking calls, thread tokens, every SQLAlchemy pool across API/Celery processes, Postgres connections and slow queries, Redis role/memory/eviction, Celery queue growth and retries, nginx connections/timeouts, object storage/cache behavior and the Tunnel boundary. Record CPU/RAM limits and how the local deployment differs from production without connecting to production.

Completion: every process that can use DB or remote-call capacity is accounted for, and the leading bottleneck hypotheses have evidence and a falsifying measurement.

## Measure locally

Read [references/load-test.md](references/load-test.md) before running anything. Verify the Docker context and local service dependencies, use disposable fixtures, disable cloudflared and external integrations, and use a non-reload backend with recorded VM-comparable resource limits. A local nginx/deploy-like path is preferable when testing proxy compression/cache behavior; direct-backend results must say what they exclude.

Adapt [assets/journeys.js](assets/journeys.js) and [assets/config.example.json](assets/config.example.json) into the ignored run directory. The template authenticates each seeded actor once in `setup()`, runs GET journeys using an open arrival model at baseline → intermediate → headroom rates, disables redirects, and writes JSON via `handleSummary`. Its loopback-only URL guard supplements the local-stack preflight; it cannot prove where an upstream points.

Run a short smoke check first, then the bounded phases with latency/error thresholds, a generator VU cap and dropped-iteration checks. Capture command, exit status, summary and container/DB/queue observations. Stop escalation when thresholds or resource guards fail; report the highest sustained measured rate and the failed phase. If Docker, credentials, realistic fixtures or resource parity are unavailable, finish static analysis and write the exact pending command; do not invent a load-test result.

Completion: each attempted phase has its rate, duration, thresholds, p95/error/throughput results, generator saturation and server observations recorded, or an explicit blocker. Distinguish a generator limit from an application limit.

## Decide, fix and remeasure

Produce all twelve rows from the capacity reference: `technique | current implementation | needed now / at N× / never for this target | evidence | measurable trigger | proposed action`. A technique already satisfied may be marked `needed now — satisfied`; `never` is bounded to this workload and has a reassessment condition. Choose an N× trigger only when measurements support one; otherwise state the missing measurement.

Prioritize the demonstrated bottleneck. A narrow missing index is eligible for a staged migration definition after checking existing/leading indexes and a representative local query plan. Apply and test migrations only on the disposable local database. Pool/worker counts, Redis/Postgres/nginx settings, topology, auth and data-model changes remain proposals under the shared contract. Do not mechanically add every possible index or architectural component.

Stage only owned, verified low-risk changes, remeasure the same decisive workload and record before/after with comparable conditions. Preserve user work; never commit or push. Keep failed checks and unverified index behavior visible.

Completion: findings have confirmed evidence or named proof gaps, all twelve verdicts have reasons, and every applied change has a verification result.

## Hand over

Write `.scratch/handover/scalability-review-<date>.md` using the shared contract, with a same-day suffix when needed. Link the detailed report, adapted scripts/config without secrets, summaries and query plans. Include the measured ceiling, dataset/resource limits, model assumptions, untested write/background workloads, proposals and the twelve-row table. Finish with the actual handover path and `/audit-review <path>` for Claude.
