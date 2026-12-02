# Evidence, closure and severity

## Confirmation gate

A reportable security defect connects all of the following:

1. A lower-trust principal and an input/action that principal actually controls.
2. An intended restriction established by business rules or the relevant trust boundary.
3. The entry point, transformations, effective controls and sensitive decision/sink, cited at `file:line` for the reviewed snapshot.
4. A concrete outcome affecting a protected resource, another principal or a shared service.
5. The necessary preconditions and a bounded reproduction, or a complete static proof establishing the attacker's reachable path and the effective controls along that path.

Re-read the trace as an opponent of the claim: router dependencies, service guards, query scope, database constraints, serialization, sanitizer, proxy and browser behavior can each stop it. Record the strongest counterevidence and why it does or does not apply. Different routes exposing the same invariant failure share a root-cause key; list affected surfaces under that finding.

**Incomplete composition is a proof gap.** When an unavailable upstream/downstream implementation or an unresolved effective control could prevent the claimed outcome, use `needs_validation` with no severity. Establish route mounting, the actor's successful authentication/authorization path, and relevant session/model/database behavior before declaring a complete static proof. A missing local guard is a source observation; it does not by itself establish an exploitable boundary violation. For example, an unscoped `db.get` cannot confirm cross-Site disclosure when auth is a denying stub and the actual route composition, session scoping or row-level security is unknown. Name the missing facts and the check that would resolve them. If an available control actually disproves the attack, use `rejected` instead.

An isolated harness can establish the behavior of the component it supplies, but invented mounting, permissive auth substitutes or an unscoped test session do not establish the application's real exposure. Keep that evidence at its demonstrated scope. A conditional-impact statement, lower confidence, or a severity qualified with “if no other control” never upgrades a proof gap to `confirmed`.

Use these closure states in the shared handover:

| State | Required evidence | Treatment |
| --- | --- | --- |
| `confirmed` | Reachable complete trace with effective controls established, violated restriction, actual or statically established consequence, preconditions and counterevidence | Assign severity and confidence with reasons; propose the narrowest correction to the violated invariant |
| `needs_validation` | Credible source trace plus one or more exact missing facts and a practical validation plan | No severity. Use for genuine proof gaps such as unavailable local fixtures or an absent deployment setting, not for ungrounded guesses |
| `rejected` | The candidate trace and the specific effective control or contradictory observation, with a citation | No severity or remediation for the rejected attack; retain a short record so Claude sees what was checked |

When using Strix terminology, `ruled_out` maps to rejected and `open_proof_gap` to needs validation. A hardening note names a useful extra protection without claiming a demonstrated bypass. Keep it separate from confirmed vulnerabilities.

## Severity anchors

Rate **impact** and **likelihood** separately, with a reason for each. The overall rating cannot exceed demonstrated impact; uncommon conditions and limited attacker reach can lower it. Confidence describes evidence certainty and never substitutes for impact.

| Rating | Outcome anchor |
| --- | --- |
| Critical | An external unauthenticated actor can take over arbitrary accounts, execute server code, or obtain broad control over the datastore |
| High | A substantial intended control fails: unauthorized cross-Site data access/modification, a practical authentication bypass, code execution with some access prerequisite, victim-executed stored script, or loss of a shared service through a demonstrated remote path |
| Medium | A proven trust-boundary violation has a constrained affected set, consequence, or demanding preconditions |
| Low | The established consequence is small, such as limited non-secret information exposure or little attacker gain despite sustained effort |
| Informational | A verified observation provides context or a possible prerequisite with negligible standalone consequence |

Use the consequence actually established. A crash does not prove code execution; public information does not become secret because it arrived from another endpoint; an actor changing their own allowed data is not privilege escalation. An internal location changes reachability, while an effective authorization control can reject the claim entirely.

## Boundaries for common false positives

- An absent header, rate limiter, MFA prompt or browser storage preference is not automatically a demonstrated vulnerability. Show the protected operation and effective exploit conditions, or report hardening.
- Endpoint status codes alone do not prove isolation: a 200 may contain only permitted rows, a 403 may still cause a mutation, and a 404 may hide existence deliberately. Inspect returned data and effects.
- A signed object URL may intentionally work for anyone holding it until expiry. The security decision is who can obtain it, what it grants, and whether that matches the file's policy.
- Do not infer Cloudflare settings, VM ports/firewalls or real deployment secrets from development defaults. Absence of checked-in proof is an explicit validation gap.
- An advisory/version match is an investigation lead until the affected functionality and its prerequisites fit the application. State static exposure without claiming an exploit you did not establish.

## Fix proposal

Name the invariant the trusted code must enforce, the narrowest responsible layer, the behavior a regression test must prove and any compatibility or rollout risk. The shared contract decides whether Codex can make that fix. Confirmation never authorizes changing authentication, domain/data-model, dependencies or infrastructure automatically.

## Method provenance

This is original guidance informed by [Cloudflare security-audit-skill](https://github.com/cloudflare/security-audit-skill) (MIT) and [Strix skill methods](https://github.com/usestrix/strix/tree/main/strix/skills) (Apache-2.0). It adapts their evidence-first investigation and closure ideas to this local-only workflow; no upstream code, harness, validator or checklist text is bundled. Read their current primary material if a future change needs details beyond this reference.
