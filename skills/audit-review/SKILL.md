---
name: audit-review
description: Review a Codex security-audit, perf-audit or scalability-review handover against the staged diff, verify its findings, finish accepted low-risk fixes and record the remaining proposals. Use when asked to review or resume one of these audit handovers.
---

# Review an audit handover

Read the named handover and the shared contract at `~/.claude/audit/handover-format.md`. If no handover was named, list `.scratch/handover/` and use the one the user identifies. This workflow reviews an uncommitted index; it does not use a committed-range comparison from `code-review`.

The requested review authorizes independent verification and clear low-risk corrections within the contract. Higher-risk proposals remain a backlog until the user authorizes their implementation. Leave the reviewed changes staged, without committing or pushing.

## Establish the review boundary

1. Read the repository instructions, the handover's scope and relevant business/module docs. Load `vue-frontend-style` for Vue/TypeScript review and `fastapi-backend-style` for Python/FastAPI review. Read the linked evidence needed to judge each claim.
2. Inspect `git status --short`, `git rev-parse HEAD`, `git diff --cached --stat`, and `git diff --cached --binary --no-ext-diff --no-textconv`. Inspect unstaged differences on relevant paths too. Compare HEAD, patch fingerprint and baseline artifacts with the handover before changing anything. Keep secrets out of quoted output.
3. Identify the audit-owned hunks by comparing with the saved baseline staged patch. Retain pre-existing staged, unstaged and untracked work. A missing baseline, changed HEAD or changed fingerprint requires reconciliation: inspect the actual differences and record their ownership and effect on the evidence. If ownership cannot be established, leave the affected hunks untouched, mark the review partial, and ask only for the information needed to resolve that gap. Continue independent review of proven-owned changes.

This phase is done when every audit hunk being reviewed is identifiable and the report's source snapshot is established; an unresolved path stays explicitly outside the mutation boundary.

## Judge the findings and the staged fixes

For each finding, inspect the cited code and effective controls independently. Reproduce the decisive behavior when feasible under the contract's local-only testing rules. Check business correctness, authorization/Site isolation, cache privacy and the applicable stack conventions. Treat measured evidence and estimates separately.

Assign each finding `accepted`, `rejected`, or `needs_validation`, with a brief reason and evidence. A finding can be accepted while its staged fix is rejected. Inspect every audit-owned hunk, including new files and migrations, and map it to a finding; flag unsupported or out-of-scope changes. Rejected candidates in the handover are context, not defects to implement.

For each staged fix choose `retain`, `correct`, `withdraw`, or `defer`. Explain whether it solves the finding and qualifies as low risk. An already correct staged fix is already applied: retain it rather than applying it again. Keep auth logic, data-model and infrastructure proposals in the backlog under the contract's boundaries.

This phase is done when every reviewed finding has a disposition and every audit-owned hunk has a decision. Record proof gaps even if the proposed correction looks plausible.

## Execute and verify

- Retain correct staged changes. Implement accepted low-risk corrections and finish low-risk proposals only when the evidence is sufficient and they are within the user's review scope. If a correction would cross the contract's proposal boundary, defer it.
- Withdraw only proven audit-owned rejected changes, preserving surrounding user work and both index/working-tree versions. Use targeted hunks. Avoid resets, stashes, broad staging and overwriting whole dirty files. If an overlapping hunk cannot be separated safely, leave it unchanged and record the required action.
- Stage only the accepted owned paths/hunks, then inspect the cached diff and verify the baseline user changes are still present. Run the relevant checks against that final staged behavior. If unstaged edits would affect a check, use an isolated temporary copy of the index's files and necessary local fixtures. Preserve file modes and symlinks, keep secrets out of artifacts, and use the same safe local dependencies. Do not replace the working tree. If staged-snapshot validation is unavailable, record it as pending and do not call the staged change verified.
- For performance or scale corrections, repeat the decisive measurement under comparable recorded conditions. Record actual failures and limits. After any further correction, stage its owned hunks and rerun the affected checks before recording the final fingerprint.

This phase is done when each accepted change is staged with a recorded verification result, or explicitly marked deferred/blocked. A failing correction is corrected or withdrawn at owned hunks, rather than silently retained as verified.

## Record the review and backlog

Append to the handover's `Claude review` section; keep its original audit record. Include:

- Review timestamp/timezone, source-identity reconciliation, and ownership limits.
- Finding dispositions and hunk decisions with reasons; corrections actually executed, checks/results and remaining gaps.
- Final staged-patch SHA-256 using the contract's exact command, plus a statement that pre-existing work was preserved.
- A backlog entry or link for every remaining accepted proposal: problem/evidence, next concrete change, acceptance check, risk and any approval prerequisite. Use the repository's implementation tracker convention when present; otherwise keep the entries in this section. Do not open or resolve Wayfinder decision tickets as implementation tasks.

End with accepted/rejected/unvalidated counts, the staged work ready for review, and outstanding proposals or blocked verification. The review is complete only when the staged diff and the appended record agree; no commit or push is part of completion.
