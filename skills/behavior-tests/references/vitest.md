# vitest + Testing Library reference

Patterns for applying the behavior-tests workflow in TypeScript, for React (`@testing-library/react`) and Vue (`@testing-library/vue`). Always prefer what the repo already uses: its setup file, render helpers, providers, fixtures folder and spec location.

## Pure logic first

Business rules in helpers, stores or services are tested directly, without rendering:

```ts
describe('priorityFor (BR-PRI-002)', () => {
  it.each([
    [79, 'normal', 'just below threshold is normal'],
    [80, 'high', 'at threshold is high'],
    [81, 'high', 'above threshold is high'],
  ])('score %i → %s (%s)', (score, expected) => {
    expect(priorityFor(score)).toBe(expected);
  });
});
```

## Components: test what the user sees and does

Query by role, label and text, the way a user finds things. Interact with `@testing-library/user-event`, not by calling handlers or setting state.

```tsx
it('hides the approve action from viewers', async () => {
  renderWithProviders(<InterventionPanel intervention={makeIntervention()} />, { role: 'viewer' });

  expect(screen.queryByRole('button', { name: /approve/i })).not.toBeInTheDocument();
});

it('submits the review with the chosen outcome', async () => {
  const user = userEvent.setup();
  const onSubmit = vi.fn();
  render(<ReviewForm onSubmit={onSubmit} />);

  await user.click(screen.getByRole('radio', { name: /resolved/i }));
  await user.click(screen.getByRole('button', { name: /submit/i }));

  expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({ outcome: 'resolved' }));
});
```

A callback prop is the component's output boundary, so asserting it was called with the meaningful arguments is asserting behavior.

Don't assert component internals: hook return values, store internals, class names chosen for styling, child component props. Don't use `container.querySelector` when a role or label query exists. Avoid snapshot tests; they approve whatever renders.

Vue: the same rules apply with `render` from `@testing-library/vue`. Assert emitted events through what `emitted()` returns only when the emit is the component's contract to its parent.

## Minimal data with factories

```ts
const makeIntervention = (overrides: Partial<Intervention> = {}): Intervention => ({
  id: 'int-1', status: 'draft', hotspotId: 'hs-1', ...overrides,
});
```

Put shared factories where the repo keeps fixtures (e.g. `<module>/tests/` or `global/tests/`). Override only what the case is about.

## Boundaries only

- **HTTP**: mock at the network or API-client seam (`msw` if the repo uses it, otherwise `vi.mock` of the module that wraps axios/fetch). Don't mock the module's own hooks, stores or helpers.
- **Server state** (TanStack Query, Pinia with API calls): render with a fresh real client/store per test and mock the HTTP underneath, so caching and loading states behave as they do in the app.
- **Clock**: `vi.useFakeTimers()` + `vi.setSystemTime(...)`, restored in `afterEach`.
- **Auth / user role**: through the repo's provider or store, set up the way the app sets it.
- **Browser APIs the test env lacks** (WebGL, canvas, map libraries): these usually mean the behavior belongs in E2E, not a unit test. Report it rather than mocking the whole library to execute lines.

## Known failures (discrepancies)

```ts
// BR-GEO-003: point on boundary should be accepted; code uses < not <=
it.fails('accepts a report exactly on the boundary', () => {
  expect(isInsideBoundary(onBoundaryPoint, boundary)).toBe(true);
});
```

`it.fails` passes while the assertion fails, and fails once the bug is fixed, forcing someone to turn it into a normal `it`.

## Async

Use `findBy*` / `waitFor` for things that appear after a promise. Never use fixed `setTimeout` sleeps.

## Mutation check

```bash
cp src/path/module.ts "$SCRATCH/module.ts.orig"
# edit the guarded condition
npx vitest run src/path/tests/module.spec.ts -t "on the boundary"   # must FAIL
cp "$SCRATCH/module.ts.orig" src/path/module.ts
cmp "$SCRATCH/module.ts.orig" src/path/module.ts && echo restored
```

Never restore with `git checkout` / `git restore` / `git stash`: they discard the user's uncommitted work in that file.
