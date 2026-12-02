# Static security coverage

Derive the concrete paths and invariants from the repository. Each row needs a coverage result even when no finding survives. Extra classes become relevant only if the inventory reveals their surface.

## Authentication and authorization

| Surface | Inspect | Evidence needed for a defect |
| --- | --- | --- |
| FastAPI routes, router dependencies and mounted apps | Effective auth after route discovery, overrides, public exceptions, role/scope dependencies, docs and administration mounts | An identified actor reaches a protected operation without its required control; an absent decorator alone is insufficient if another dependency enforces it |
| JWT or other bearer tokens | Signature verification and explicit algorithm policy; required expiry and other claims actually used by the app; token type separation; issuer/audience and key selection where relevant | A token accepted outside its stated trust/validity scope; decoding claims without verification is a defect only when those claims reach a trusted decision |
| Login, refresh, reset and logout | Password hashing, token rotation/replay, reset identity binding, expiry, session invalidation and user suspension semantics | A bypass or reusable capability contrary to the application's stated lifecycle; access-token survival until expiry may be intentional |
| Site/owner scoping | Detail, collection, search, count, aggregate, create, update, delete, bulk, export and file endpoints; omitted Site filters; nested parent/child IDs | A user gains data or effects beyond held Sites/rights; a frontend filter or a Site column is not server authorization |
| Schema binding | Pydantic input schemas, nested and union branches, explicit writable fields, unknown-field handling and ORM assignments | Client control of a privileged field survives validation and changes protected state; `extra` policy alone does not establish mass assignment |

Follow the same operation through its service and business query, not only the route. Check that a user holding multiple Sites may access the documented union without crossing into unheld Sites. Treat role names as project-specific.

## Data, files and browser execution

| Surface | Inspect | Evidence needed for a defect |
| --- | --- | --- |
| SQL and other interpreters | SQLAlchemy queries; raw `text`/`execute`, interpolated fragments, dynamic sort/table/column selection; shell commands; template rendering; deserialization | Untrusted input changes command structure or accesses an unintended object; normal bound values or a strict identifier allowlist may reject the candidate |
| User-controlled URL fetching | Scheme/host parsing, DNS/IP checks, redirect revalidation, proxy configuration, URL credentials and output exposure | Attacker-controlled fetch reaches a forbidden destination or leaks its response; validate only against a controlled local canary |
| Upload processing | Actual type validation, path/key creation, extension handling, byte/pixel/archive limits, image decoder behavior, temp-file cleanup | A meaningful stored execution, traversal, unauthorized overwrite/read or bounded resource amplification path; client MIME values alone are untrusted |
| Object storage | Public/private bucket intent, server-chosen keys, object ownership checks before signing, expiration, download headers and caching | Protected material is available to another principal or anonymously contrary to its intended policy; a deliberately public banner is not a leak, and a presigned URL is a temporary bearer capability |
| Vue and browser sinks | `v-html`, `innerHTML`, dynamic URL/style bindings, unsafe parsing, navigation/return URLs, content from uploads or API data | An attacker can supply content that executes or navigates a victim outside intended policy; trace input provenance and sanitizer/parser behavior |
| Browser state and caches | Credentials in storage, service-worker caches, offline queues, query/store keys, logout and Site switching | A realistic reader or identity/cache confusion exposes another user's data/capability; token location or a source map alone is a hardening observation |
| Cookies, CORS and CSRF | Credential mode, exact origin matching, origin reflection, allowed headers/methods, ambient-cookie mutations, SameSite/Secure/HttpOnly and CSRF controls | A real unwanted action/read with the browser's accepted request shape. A non-ambient bearer-only endpoint is not cookie CSRF; a reflected header alone is not a proven credentialed cross-origin read |

## Workers, shared state and business operations

- **Celery:** trace who may enqueue each task and choose its identifiers. Inspect authorization semantics at execution, trusted command versus user intent, revoked rights, idempotency/redelivery, commit/publication ordering and failure handling. Re-checking current rights is required when the domain promises that behavior; record any intentional durable grant instead of treating every job as a new request. Inspect task/result access and broker isolation; do not inject messages into a real broker.
- **Redis:** identify sessions, cache, broker and result-backend uses separately. Inspect key namespace for user/Site/locale/permissions, invalidation, value sensitivity, authentication, network exposure and resource bounds. Demonstrate cross-principal data or effects before rating cache-key omissions as vulnerabilities.
- **Workflow integrity:** write the permitted state transitions and quantity/balance/uniqueness invariants. Inspect repeated/skipped/reordered actions, concurrent writes, transaction/locking/unique-constraint enforcement and idempotency-key scope. Distinguish visible duplicate effects from a harmless duplicate HTTP response.
- **Availability:** inspect pre-auth expensive work, input/body/image limits, growing pagination, CPU/blocking calls, background retries and queue starvation. Prove only with tiny fixtures or source bounds; capacity/load work goes to `scalability-review`.

## Edge, deployment, secrets and supply chain

- Read the checked-in nginx, Docker/Compose, Tunnel and application settings side by side. Check production exposure of database, Redis, object-store management, worker/monitoring and debug endpoints; build context, container privilege and development overlay drift. Separate a configured exposure from its unknown VM/firewall/dashboard realization.
- Trace incoming `Host`, scheme and client-IP headers through trusted hops. Check spoofable forwarding headers, allowed proxy networks, rate-limit key selection, absolute-link generation, nginx location/alias mapping and request/body limits. A correct edge control can refute an application-only concern.
- Check response/error handling, public versus private cache policy, downloads, CORS and security headers where they protect an actual feature. Debug details, versions and missing hardening are rated by their demonstrated exposure, not their names.
- Inspect source/config templates and versioned filenames for accidental credentials or sensitive artifacts. Prefer secret scanners that redact values; never print `.env`, private keys, production credentials or tokens. Record a secret's type/location and trust impact using a safe fingerprint or redacted sample; do not test it against its provider. Rotation/revocation is a proposal requiring its owner.
- Derive dependency versions from lockfiles, including transitive runtime packages and deployed image tags/digests. Use a lockfile-aware scanner when available and current primary advisories for a matching version. Establish reachable functionality and environmental prerequisites before turning an advisory match into a confirmed exploitable finding. Record scanner/date/advisory/version; if lookup is unavailable, record the gap. Tool installation stays outside project dependencies, and dependency changes remain proposals.
- Check exposed `.git`, env files, backup archives, built source maps, debug docs, metrics and public `VITE_*` output without reproducing secrets. Build-time browser variables are public; decide sensitivity from the value's intended role.

## Evidence handoff

For every row, record the reviewed source and strongest visible control. For a suspected deployed configuration issue whose decisive setting is absent, name that setting and the local or owner-observed verification step. An audit can finish with zero confirmed findings while retaining specific validation gaps.
