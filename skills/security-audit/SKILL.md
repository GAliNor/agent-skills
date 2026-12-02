---
name: security-audit
description: Audit a Vue and FastAPI application, including Postgres, Redis, Celery, object storage and nginx/Cloudflare deployment configuration. Review source first, test only a verified local Docker stack, stage narrow low-risk fixes, and hand findings to Claude for review.
disable-model-invocation: true
---

# Security audit

Read `~/.claude/audit/handover-format.md` before beginning. That shared contract controls workspace ownership, allowed fixes, local-only runtime testing, verification, staging and the final handover. Use the current repository as the source of project facts; this skill does not assume Oleoziza paths, roles or endpoints.

## 1. Establish the scope and baseline

Read the repository instructions, business rules and glossary, then the affected modules' `agent/README.md` files. Load `vue-frontend-style` for Vue/TypeScript and `fastapi-backend-style` for Python/FastAPI review or edits. Record the contract's initial workspace state before changing code.

Build a short stack and trust-boundary inventory:

- Human/service principals, roles, Site memberships, authorization rules and sensitive data.
- Public entry points: registered routes, hidden routes and mounts, file paths, webhooks, browser sinks and Celery publishers/tasks/results.
- Authentication/session lifecycle, database filters, cache/storage namespaces, and the nginx → application → worker/storage boundaries.
- Development versus deployment topology, exposed ports, proxy trust, and settings whose actual deployed values are unavailable.

Place detailed evidence under an ignored, private directory, normally `.scratch/security-audit/<run-id>/`. Read earlier security handovers for leads; re-check all carried findings against current source. A previous run never establishes current coverage.

Done when the reviewed source snapshot, relevant surfaces, principals, exclusions and output paths are recorded. If the requested scope is too large, mark the completed scope and outstanding surfaces explicitly.

## 2. Review source before running probes

Read [the static checklist](references/static-review.md). Follow each reachable input through its transformations to the decision or side effect, including the strongest effective control. Search with `rg`; inspect the surrounding code and callers before inferring behavior.

Maintain a coverage table: `surface / attack class / reviewed paths / result / evidence or gap`. Results are `reviewed`, `candidate`, `blocked` or `not applicable`, with a reason. Include every applicable checklist class; a flag found by search is a lead rather than proof.

For each candidate, read [the evidence and severity rules](references/evidence.md). Try to disprove it before rating it. Keep a stable `SEC-###` ID and a source-derived root-cause key, such as `resource:get_one:unscoped_lookup`, so one root cause across several routes is not inflated into several findings.

Done when every in-scope surface has a coverage entry and each surviving candidate has a trace, intended control, impact hypothesis and a decisive next check. Static confirmation requires the evidence reference's complete reachability/control proof; missing composition or an unresolved preventing control means `needs_validation`, without severity. Label inferred and observed effects separately.

## 3. Validate on the local Docker stack

Read [local dynamic validation](references/local-validation.md) only after the source pass. Verify the target stack, disposable fixtures and integration fakes before sending requests. Use `curl`, the project's existing test client, or Python `httpx` if already available; Strix and external scanners are not dependencies.

Build the actor × action × Site matrix from the actual authorization model and route inventory. Test ordinary allowed behavior first, then one changed principal/input at a time. Compare response data and persisted state, not just HTTP status. Record the baseline and proving request with sanitized results.

Use small targeted checks at the minimum effect needed to establish or refute a claim. No load testing, broad fuzzing, password cracking or availability attacks belong in this audit. If Docker, local identity, test accounts or safe integration substitutes are unavailable, finish the static review and record exact runtime proof gaps.

Done when every candidate is `confirmed`, `needs_validation` or `rejected`, with the evidence and closure required by the evidence reference. Missing deployment settings remain explicit proof gaps; never probe the VM or Cloudflare URL to fill them.

## 4. Fix, verify and hand over

Apply the shared contract's narrow low-risk fixes on proven-owned paths/hunks only. Authentication/authorization logic, data-model changes, dependency upgrades and infrastructure changes are proposals even when a candidate is confirmed. A security header change must preserve the app's legitimate behavior; an auth/private-cache policy change is a proposal.

Stage accepted owned changes, then verify the staged behavior with relevant existing checks and a focused regression where needed. If unstaged changes affect those checks, test an isolated staged snapshot or mark its verification pending. Re-run the decisive probe after a fix and retain the original evidence. Never commit or push.

Write `.scratch/handover/security-audit-<date>.md` using the shared contract, including coverage, zero-finding outcomes, failed commands and remaining proof gaps. Link larger evidence instead of duplicating it. End with the confirmed findings, exact staged work, limits and `/audit-review <actual-handover-path>` for Claude.

Done when the handover agrees with the final index, every staged change has a finding/reason and verification outcome, and every uncompleted check has a concrete next action.
