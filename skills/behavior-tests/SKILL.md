---
name: behavior-tests
description: Write unit tests that protect intended business behavior from regression, not tests that chase coverage or lock in what the code happens to do today. Works out what the code should do from business sources (rules, ADRs, specs, tickets, the user) before reading what it actually does, flags discrepancies as suspected bugs instead of asserting them, mocks only process boundaries with minimal data, and proves key tests can fail. Use whenever the user asks to write, add, improve or review unit tests for a function, module, file, diff or PR, asks for a regression test while fixing a bug, or wants to raise coverage, in Python/pytest or TypeScript/vitest (React or Vue with Testing Library), even if they only say "add tests" or "cover this".
---

# Behavior Tests

A test is worth writing when it fails because the business would be hurt and passes because the business is served. Coverage is a side effect of testing behavior well, never the goal. A test that asserts what the code does today, without knowing whether that is right, is worse than no test: it turns a bug into a requirement and makes the fix look like a regression.

So the order of work is fixed: **intended behavior first, actual behavior second, judgment third, tests last.** You will glance at the code early to learn its shape (entry points, signatures); the order is about *judging*: form the intent from sources before you decide whether what the code does is right.

Vocabulary used below:

- **Intended behavior**: what the business needs this code to do, with a source.
- **Actual behavior**: what the code does now, read from the code.
- **Discrepancy**: where the two differ. It is a suspected bug until the user says otherwise.
- **Business case**: one rule or outcome the business cares about.
- **Technical case**: one clause of the code's contract that isn't a business rule (missing param, `None`, empty list, wrong type at a boundary). Worth testing, but labelled as technical so it doesn't pass for business coverage.

## When this applies

1. **Tests for a target**: a function, module, file, diff or PR.
2. **Bug fix**: the regression test comes first and must fail on the unfixed code, for the reason the bug describes. A regression test that never failed proves nothing.
3. **Coverage request**: treat it as "test the behavior of the uncovered code". See [Coverage](#coverage).

## Workflow

### 1. Scope the target

Pin down exactly what is under test and its public entry points (exported functions, the endpoint, the component as a user sees it). Tests go through those entry points, not through private helpers, so that a refactor which keeps behavior keeps the tests green. If the user named a private helper, test it through the public entry point that uses it and say so.

When several entry points share one piece of logic (three components drawing the same badge), test each case once through the main entry point, and add one case that checks the entry points agree.

A module that is pure data (a palette, a constants map) has no behavior of its own: don't write tests that restate its values. Test the rules it encodes through the code that uses it.

Read the repo's own testing conventions before writing anything: test layout, fixtures and factories, `conftest.py` / setup files, naming, best-practice docs (`AGENTS.md`, `CLAUDE.md`, `docs/best-practices/`). Match them.

### 2. Find the intended behavior

Look for sources in this order and stop gathering once the behavior is unambiguous:

1. Business rules and specs (e.g. `docs/business/`, a rules catalogue with IDs, product docs).
2. ADRs, feature docs, architecture docs.
3. Decision records and planning notes: resolved tickets, wayfinder maps, `.scratch/` decision notes.
4. The ticket, PR or commit description that introduced the code.
5. Product conventions the repo writes down (language and RTL support, accessibility, formatting): the source for cross-cutting behavior no business rule mentions.
6. Contracts owned by another layer: the producer's schema or enum when the target consumes an API, the consumer's expectations when the target produces one. Strong evidence for *which inputs can reach the target*, weaker for what it should do with them.
7. Names, docstrings, comments, types written alongside the target: weak evidence, because they were written by the same hand as the code.
8. **The user.**

The current code is never evidence of intent. If intent for a case only exists in the code itself, ask the user before testing it. A short question ("`apply_discount` caps at 50%: is that the rule, or a leftover?") costs seconds; asserting a bug costs a release.

Don't stop at the docs the user named. Before you stop gathering, search the docs for the target's file name, function names and domain terms (e.g. "rank", "priority"): the decisive rule is often in a doc nobody thought to mention.

When sources disagree with each other (a doc says one thing, a newer ADR another), that is a **conflict**: say so and ask; don't pick one silently.

Write each intended behavior as a plain business sentence with its source, e.g. *"A report outside the municipality boundary is rejected (BR-GEO-003)."*

### 3. Read the actual behavior

Now read the code, its callers, and its existing tests. For each intended behavior, work out what the code really does, including the edges: limits on both sides, empty or missing input, invalid input, role or permission differences, ordering, time zones, rounding.

Callers include consumers in other layers and languages: the UI that renders an API response is where a backend bug becomes visible to a user, so follow the data there.

Trace which inputs can reach the target only as far as the nearest boundary that validates them (a schema parse, a mapper that normalizes unknowns). If a path reaches the target unvalidated, the invalid inputs on that path are technical cases worth a row.

Also look for behavior the code has that no source mentions. That is either an undocumented rule (ask) or accidental (report, don't test it into permanence).

Existing tests can be wrong in two ways, and both go in the inventory:

- **Locking in a bug**: a test asserts actual behavior where it differs from intended.
- **Unable to fail**: a test claims to guard a rule but would stay green if that rule broke (e.g. a ranking test whose cases never differ on the key it claims to check). Ask "would this test fail if I removed the rule?" of existing tests, not just new ones.

### 4. Present the behavior inventory and wait

Before writing any test, show the user this table and wait for approval:

```
| # | Case (business sentence)                     | Kind      | Intended (source)        | Actual                  | Verdict      | Planned test                              |
|---|----------------------------------------------|-----------|--------------------------|-------------------------|--------------|-------------------------------------------|
| 1 | Report outside boundary is rejected          | business  | rejected (BR-GEO-003)    | rejected                | OK           | test_report_outside_boundary_is_rejected   |
| 2 | Report exactly on the boundary is accepted   | business  | accepted (BR-GEO-003)    | rejected (`<` not `<=`) | DISCREPANCY  | same, strict xfail                         |
| 3 | Missing coordinates raise a validation error | technical | contract (type hints)    | KeyError                | DISCREPANCY  | ask: ValidationError or KeyError?          |
| 4 | Duplicate reports within 24h are merged      | business  | unknown, code only       | merged                  | UNKNOWN      | ask before testing                         |
```

Verdicts:

- **OK**: actual matches intended.
- **DISCREPANCY**: actual differs from intended. A suspected bug.
- **CONFLICT**: the sources disagree with each other, so intent isn't settled.
- **UNKNOWN**: no source states the intent; only the code does.
- **ELSEWHERE**: the behavior is real but lives outside the target (another layer, a caller). Name where, and whether it is tested there.

Kind is **business** (a rule or product convention a user would notice) or **technical** (a contract clause no user would name). The planned test column can also say `existing: keep`, `existing: rewrite (see below)`, or `none: <why>` (styling, enforced by the type checker, SQL for integration tests).

Below the table, list each discrepancy, conflict and unknown as a direct question. Also list existing tests that lock in a bug, can't fail, or mix several behaviors in one test, and propose how to rewrite them; never delete or rewrite them silently. Discrepancies found in callers outside the target go in a separate short list marked as outside the target: report them, don't test them in this run.

The user's answers can flip verdicts. Update the table and carry on.

### 5. Write the tests

**Pick the cases.** One test per business case, plus the edges *that matter to the business* for that rule. Add combinations only when the rule genuinely depends on them. Add the technical cases from the inventory. No test exists only to execute a line.

**Name them as business sentences.** `test_report_on_boundary_is_accepted`, `it('hides the approve button from viewers')`. Put the rule ID in the name or docstring when the repo has one, so a failing test tells the reader which rule broke. Keep names short; a longer source note (which doc, which decision) goes in a docstring or a one-line comment above the test, unless the repo's style bans comments.

**Assert observable outcomes only:**

- return values, raised errors and their meaning,
- persisted or returned state,
- what the user sees and can do (rendered text, roles, enabled/disabled, navigation),
- effects that leave the process, at the boundary.

Don't assert private calls, internal state, intermediate variables, or snapshots of large structures. They break on refactors that keep behavior, which teaches people to update tests blindly, which is how regressions get in. Asserting that a mock was called is fine only when the call *is* the business behavior ("a notification is sent to the inspector"), and then assert the meaningful arguments, not every argument.

**Mock only what crosses a process boundary:** network and HTTP clients, external APIs and LLMs, the clock, randomness, filesystem, message queues. Run real domain objects, real pure helpers and real in-module collaborators. Mocking your own code tests the mock, and hides the bugs that live in the seams between functions.

Database access is a boundary. A fake of the data-access layer (a repository stub that returns rows, with no SQL) is a fine way to test the logic above it. But don't mock SQL to "unit test" a query: a mocked query proves nothing about the query, and neither does asserting on the compiled SQL string. Keep pure logic in unit tests and send SQL to the repo's integration tests if it has them; if it doesn't, tell the user the query is untested rather than faking it.

**Build only the data the behavior reads.** Use small factories with sensible defaults and override, per test, only the fields that case is about, so the reader sees at a glance what makes this case different. A 200-line fixture hides which field matters and breaks on unrelated schema changes.

**One behavior per test**, in arrange / act / assert shape. Several asserts are fine when they describe one outcome.

### 6. Handle discrepancies

For a confirmed discrepancy (the user agrees intended behavior is the right one):

- Write the test for the **intended** behavior.
- Mark it as a known failure: `pytest.mark.xfail(strict=True, reason=...)` or vitest `it.fails(...)`. The reason names the source and the gap: `"BR-GEO-003: boundary point should be accepted; code uses < instead of <="`.
- Strict matters: when someone fixes the bug, the test flips to failing, forcing them to remove the marker and turn it into a real guard.
- Confirm it fails for the stated reason (`pytest --runxfail`, or temporarily drop `.fails`): a strict xfail that fails on an import error or a broken fixture hides nothing and guards nothing.
- If an existing test half locks in the bug, split it: the correct asserts stay a normal test, the intended behavior becomes the strict xfail. Don't mark the whole test, or the correct part stops guarding.
- For a parametrized case, run every input unmarked first and mark only the inputs that actually fail today; an input that already passes is a normal test.
- Prove the marker flips: temporarily apply the obvious fix (same safe copy-and-restore as the mutation check in step 8), confirm the known failures now fail, restore.
- Don't change production code unless the user asked for a fix. The point of this skill is to make the bug visible, and the fix is the user's call.

If the user says the actual behavior is right after all, the source is stale: test the actual behavior and tell the user which doc needs updating.

### 7. Bug-fix mode

1. Write the regression test for the intended behavior.
2. Run it on the unfixed code. It must fail, and the failure message must match the bug. A failure for some other reason (import error, wrong fixture) doesn't count.
3. Apply the fix (only if the user asked for it), run again, see it pass.
4. Run the module's other tests to see nothing else moved.

### 8. Run, then prove the key tests can fail

Run the new tests and the module's existing tests. If the documented test command fails for environment reasons (broken tool version, missing service), find the repo's working way to run tests (a container, a Makefile target, CI config) before giving up, and say in the report which one you used.

Then run a **mutation check** on the 2–3 most important business cases: break the exact condition the test guards (`<=` → `<`, drop a filter, flip a role check, return early), run the test, confirm it fails, restore.

Restore safely: the working tree may hold the user's uncommitted changes, so never use `git checkout`, `git restore` or `git stash` to undo a mutation. Instead copy the file to a scratch location before mutating, copy it back after, and confirm with `cmp` (or `diff`) that the file is byte-identical to the copy. A test that survives its mutation isn't guarding the rule. Fix the test, not the mutation.

When several entry points share logic and you wrote an agreement case, mutate just one entry point: that is what proves the agreement case can fail.

Include the existing tests you suspected in step 3 of being unable to fail: the mutation turns that suspicion into proof.

Some mutations change nothing for any input that can actually reach the code (e.g. treating a zero score as missing when validation guarantees a score always exists alongside a band). That is an equivalent mutation, not a weak test: report it with the reason, and don't write a test with impossible data to kill it.

### 9. Report

End with:

- **Cases tested**: business and technical, each with its source.
- **Discrepancies**: each with its strict-xfail test and the question or fix it needs.
- **Not tested and why**: unknown intent awaiting the user, SQL needing integration tests, UI needing E2E.
- **Mutation check**: which rules were mutated and that each test caught it.
- **Existing tests flagged**: tests that lock in a bug, can't fail, or mix behaviors, with what was rewritten.
- **Report only**: discrepancies in callers outside the target, stale or conflicting docs, dead code noticed on the way. No tests or changes for these in this run.
- **Files changed**: `git diff --stat` limited to the files you touched (the user's tree may hold unrelated uncommitted work that would bury yours), plus any unexpected changes you noticed in the tree but didn't make.
- Coverage numbers only if they were run, and only as a by-product.

## Coverage

When asked to raise coverage, find what behavior the uncovered code implements and test that behavior through the public entry point. If uncovered code implements no behavior anyone can name (dead branches, defensive code that can't be reached, glue with no logic), say so and propose deleting it or excluding it from coverage, rather than writing a test that executes it to move a number. If a coverage threshold then blocks CI, report the gap honestly; don't pad it.

## Stack references

Read the one that matches the target:

- Python / pytest (FastAPI, plain Python): [references/pytest.md](references/pytest.md)
- TypeScript / vitest with Testing Library (React or Vue): [references/vitest.md](references/vitest.md)
