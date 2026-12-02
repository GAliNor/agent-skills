---
name: perf-audit
description: Measure and improve performance across Vue, FastAPI, Postgres, Redis, Celery and the nginx/object-storage delivery path, including illustrations. Produces a report, staged low-risk fixes and a handover for Claude.
disable-model-invocation: true
---

# Performance audit

Read `~/.claude/audit/handover-format.md` before starting. It governs workspace ownership, local-only runtime testing, allowed fixes, staging, verification and the final handover. Load `vue-frontend-style` and `fastapi-backend-style` for the corresponding review or edits; read the affected modules' `agent/README.md` files.

Use this sequence: **measure → report → fix a small batch → remeasure → hand over**. Start from the current authorized checkout and preserve existing work. A separate measurement-only request leaves proposed batches for a later run; a normal audit already authorizes the contract's clear low-risk fixes. Auth, domain/data-model, dependencies and infrastructure changes remain proposals. Never commit or push.

## 1. Establish the project and baseline

Derive project facts at run time: frontend framework/build tool/version, package manager from its lockfile, entry/router/store/service structure, backend settings/routes, migrations, database, Redis/Celery uses, object storage and effective local proxy configuration. Follow business docs to choose real first-view and high-frequency journeys; do not assume an endpoint, user role or bucket name from another project.

Capture the contract's workspace baseline before editing. Use an ignored run directory, default `.scratch/perf-audit/<run-id>/`, outside build/content globs; call its absolute path `OUT`. `SCRIPTS` means this skill's `scripts/`. Keep reports and tools here rather than changing project dependencies. Existing package-manager and `uv` commands take precedence over the npm/Python examples in references.

Read [measurement recipes](references/measurements.md), then record:

- Production-build initial/total JS and CSS, biggest chunks, source attribution and asset inventory.
- Comparable desktop/mobile navigation runs for the chosen local routes where a browser is available; authenticated journeys must reach their intended page, not a login or error screen.
- Startup API requests and trigger locations, request/response bytes, query count/time per representative endpoint and dataset, plus relevant worker/cache timings.
- The local machine/container limits, versions, build mode, dataset size, cache/auth state, sampling and failed checks. Establish the effective local service targets before any requests.

This phase is done when every chosen journey has a usable baseline or an explicit measurement gap. A static pattern can identify a candidate; it does not establish runtime cost.

## 2. Investigate each layer

Read each applicable checklist and record coverage or a concrete not-applicable reason:

- [Frontend](references/frontend.md): first-view requests, bundle/loading, fonts, Vue rendering, network/cache, CSS, third parties and resilience.
- [Backend](references/backend.md): query counts, N+1, indexes and plans, payloads, caching/compression, blocking work, Redis and Celery.
- [Illustrations](references/illustrations.md): bundled and uploaded media, upload processing, responsive/cropped images, LCP/CLS, object-store/proxy headers, public/private URLs, PWA and generation masters.

Use the preserved helpers where relevant:

```text
initial_js.py       entry/static-import JS+CSS weight, excluding lazy chunks
lh_summary.py       small metric summaries and grouped startup API requests
unused_assets.py    used / possibly-used / unreferenced asset candidates
image_report.py     heavy raster/SVG inventory and supported header dimensions
convert_images.mjs  optional WebP conversion beside originals, using isolated sharp
```

Keep large JSON, bundles and raw logs out of context; query them with helpers or small extracts. Asset classification is a lead: dynamic paths, glob imports, stored URLs, CMS/database content, backend templates and generated files require manual checking. Asset removal and relocation remain proposals unless the user explicitly authorized that concrete list. Keep originals during conversion and verify visual quality and every reference.

This phase is done when each report finding has a demonstrated cost or a clearly labeled proof gap, `file:line` evidence, impact, counterevidence and a specific proposed correction. One repeated endpoint is not automatically a database N+1; trace the cause.

## 3. Report, then apply eligible batches

Write `OUT/REPORT.md` using [the report template](references/report-template.md). Rank confirmed findings by user/capacity impact and put plausible unmeasured candidates in the uncertainty section. Separate measured savings from estimates. Group independent fixes into small reviewable batches and identify the contract boundary for each.

Apply eligible low-risk batches without another permission cycle. Typical candidates are a mistakenly eager route, a late hidden-panel fetch or an unnecessary repeated computation when behavior remains demonstrably equivalent. A dependency replacement, new cache policy for private responses, composite endpoint contract, upload pipeline/schema or deployment setting belongs in proposals.

For each batch: make only owned changes, run the focused behavior checks and relevant existing lint/types/build/tests, stage the accepted owned paths/hunks, and verify the resulting staged behavior. When unstaged edits affect a check, use an isolated index snapshot as required by the shared contract. Remeasure the decisive metric under the baseline conditions, record before/after and correct or withdraw only owned changes on regression. If a static policy fix has no timing baseline, verify its deterministic behavior and retain the timing gap; do not invent a speed improvement.

This phase is done when every applied batch has recorded verification and before/after evidence or explicit gaps, and every deferred change has a concrete proposal. No report finding requires changing auth or business rules during this run.

## 4. Hand over

Finish `.scratch/handover/perf-audit-<date>.md` using the shared format, including ownership/fingerprints, report/artifact links, findings, changes/results, proposal backlog, reproduction and coverage gaps. Preserve same-day handovers with the contract's suffix convention. End with the actual handover path and Claude's `/audit-review <path>` command. Leave owned fixes staged and uncommitted.
