# Local dynamic validation

Run this phase after the source review. The shared contract's target and data boundaries apply throughout. All examples are templates to adapt to discovered local routes and safe fixture IDs, never commands to run against an arbitrary URL.

## Establish the target and fixtures

1. Inspect `docker context show` and `docker context inspect` for the selected context/daemon endpoint. Check `DOCKER_HOST` overrides without dumping other environment values. A remote daemon, SSH context or forwarded port fails the local boundary until replaced with the intended local stack.
2. Read the development Compose files and inspect the current project's services and port mappings. Confirm the service behind each test URL and the test database identity. Avoid `docker compose config` output that expands secrets; select non-sensitive fields or inspect templates. Do not use the deployment Compose file to start services.
3. Confirm the DB is disposable/seeded and the tests' touched records can be removed or restored. Use project seed/test helpers. Never reset an existing database, volume or user-owned data to make a probe easier. If its disposability is uncertain, run read-only safe checks and mark mutation probes blocked.
4. Create test actors using the documented local path: administrator, a basic actor holding only Site A, another holding only Site B, and a read-only actor if the app has that capability. Establish record IDs on both Sites with known harmless content. Use no real users or credentials found in env/config/history.
5. Replace outgoing mail, SMS, payments, callbacks and similar integrations with local fakes. Confirm workers/storage use the same disposable stack. Disable tools' implicit HTTP proxies for direct local requests, and inspect redirects without following them. A test URL on loopback does not make its downstream dependencies local.

Record identities as labels, never tokens. Store any temporary auth-header/cookie files with mode 0600 inside the private ignored evidence directory. Keep them out of commands copied to the report, source control, screenshots and full request logs. Record deletion/expiry cleanup after testing.

## Actor × action × Site matrix

Inventory routes from both registered source and local OpenAPI; schema-hidden routes and mounts require source review. Group equivalent routes only when their complete authorization/query path is shared, and record every grouped member.

| Actor | Own Site records | Other Site records | Unheld Site selector | Privileged action |
| --- | --- | --- | --- | --- |
| No credentials | Per explicitly public contract only | Same public contract | No private data/effects | Refused |
| Basic actor A | Documented reads/writes | No data/effects | Refused or safely filtered according to contract | Refused |
| Basic actor B | B's equivalent behavior | No A data/effects | Same boundary | Refused |
| Read-only actor, if present | Reads allowed; mutations refused | No additional access | Same boundary | Refused |
| Administrator | Only the scope the business rules grant | Per documented admin scope | Per documented admin scope | Authorized cases only |

Cross this table with actual actions: list/detail/search/count/export, create/update/delete, bulk and nested operations, file signing/download, task enqueue and task results. Test an omitted Site selector, an explicit foreign Site, an unknown ID and a mixed bulk array with one foreign ID in the middle. Use a fresh disposable object for each mutating case. Compare returned fields, counts, files, changed rows and emitted jobs against the allowed baseline.

For bulk actions, inspect both the response and every affected record/job after rejection; an error response can conceal partial unauthorized effects. For nested resources, swap child IDs independently of the parent. For multi-Site users, separately confirm the intended union of held Sites.

## Bounded request template

Adapt this only after the target gate. `AUDIT_BASE_URL`, `AUDIT_EVIDENCE` and `AUDIT_AUTH_HEADERS` are task variables you set to verified local values; the header file contains the temporary fixture identity. Replace `<local-route>` before running.

```bash
curl --noproxy '*' --connect-timeout 3 --max-time 10 --max-redirs 0 \
  --max-filesize 1048576 --silent --show-error \
  --header @"$AUDIT_AUTH_HEADERS" \
  --dump-header "$AUDIT_EVIDENCE/response-headers.txt" \
  --output "$AUDIT_EVIDENCE/response-body.json" \
  --write-out '%{http_code}\n' "$AUDIT_BASE_URL/<local-route>"
```

Use a fresh per-request evidence directory so the baseline and proving responses cannot overwrite each other. For an anonymous case, omit the auth-header argument. Do not add `--location`, verbose request logging or tokens in the URL. Response artifacts may contain fixture cookies/tokens; keep them private and sanitize quoted evidence. Record the command, actor label, route/fixture IDs, exit status, HTTP status and meaningful state differences. A blocked/oversized/timed-out response is not a successful security assertion.

## Targeted probes from a source-supported hypothesis

| Class | Minimal local comparison | Stop condition and interpretation |
| --- | --- | --- |
| JWT/session | A valid test token versus one edited claim retaining its old signature, unsigned token, expired token, and wrong token type; test logout/refresh reuse only against the documented lifecycle | Stop after acceptance/rejection is established. Never recover keys or brute-force signing secrets. Observe the privileged response/effect before confirming bypass |
| Role/schema binding | Replay an authorized baseline as a basic actor; add one protected field such as role, Site, owner or status to a fixture create/update | Re-read persisted state and related effects. Ignored/rejected fields refute mass assignment; a writable business field may be intentional |
| CORS/CSRF | Compare the legitimate local origin with `https://audit.invalid` and `null`, including preflight. For ambient cookies, construct the actual browser-permitted cross-site request shape | Treat CORS headers as evidence of policy only; demonstrate browser credential/read behavior with a local page when needed. Do not send a request to the named Origin |
| Proxy/Host trust | Compare normal request with one chosen `Host`, `X-Forwarded-Host`, `X-Forwarded-Proto` or client-IP value through local nginx | Inspect generated URLs, redirect Location, auth decisions or limit-key changes. Do not follow an off-stack redirect |
| Login controls | Inspect the configured limit first; use at most five failed attempts against one disposable account, with a fixed and then spoofed client-IP header only if source suggests trust confusion | Stop on the first established control or evidence. If the threshold exceeds this small probe, leave runtime validation pending; no escalating burst, lockout attack or credential guessing |
| Files/storage | Upload tiny inert/plain fixtures and one harmless format/extension mismatch; use a traversal-looking filename whose output can only touch the disposable test namespace; download as intended and foreign actors | Check key, ownership, type, disposition, nosniff and cache behavior. Use a local non-exfiltrating browser marker only for a source-supported active-content claim. Never deploy a webshell or a large/decompression-bomb fixture |
| SQL injection | Compare a normal filter/sort with a small boolean or identifier mutation in a read-only fixture query, keeping data and other inputs equal | Require semantic differences consistent with source interpolation. Generic 500s are not proof. Avoid sleep, write, filesystem or out-of-band payloads |
| Business state/race | Test one skip/replay/reorder on disposable records. Only when a concurrency invariant is plausibly unprotected, send two synchronized requests once, inspecting resulting rows/jobs | Stop after the smallest reproducible duplicate effect. If more than five concurrent operations or sustained traffic is needed, defer; load belongs to `scalability-review` |
| SSRF | Use a local canary service with a unique harmless marker, plus a local redirect that stays inside the verified test network | Observe the canary request and exposed result if relevant. Never contact cloud metadata, real internal administration, external callbacks or arbitrary hosts |
| Paths/disclosure | Check known local nginx locations and a few source-supported traversal variants. Test exact sensitive-file URLs with small response caps | Record only redacted signatures. Do not print recovered secrets or download unrelated private files; stop at minimal proof |
| Worker authorization/replay | In the disposable stack, enqueue fixture work, apply a documented rights change before execution when execution-time authority is required, and inspect result access/idempotency | Use a fixture queue/job only. Do not change or drain existing user queues; record cleanup and any pending job |

## Closure and cleanup

Pair every proving request with its permitted baseline and the source control it challenges. Re-check rejected cases against the named effective control. A source-only candidate can remain unvalidated when a local dependency is missing; record the missing fixture, endpoint or deployment fact and its next check.

Remove only test-owned records/objects/jobs and temporary credential files through the known project path. Leave user containers, volumes and work intact. Record cleanup actually performed and any remaining fixture work. Do not turn this phase into a local load test or an audit of production.
