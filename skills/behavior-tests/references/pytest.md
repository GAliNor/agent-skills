# pytest reference

Patterns for applying the behavior-tests workflow in Python. Always prefer what the repo already uses (its factories, fixtures, `conftest.py`, async plugin, time library) over anything here.

## Minimal data with factories

A factory returns a valid object with defaults and takes overrides for the fields a case is about.

```python
def make_report(**overrides) -> Report:
    defaults = {"id": 1, "category": "waste", "lat": 24.71, "lng": 46.67, "created_at": NOW}
    return Report(**(defaults | overrides))


def test_report_outside_boundary_is_rejected():
    report = make_report(lat=0.0, lng=0.0)

    result = validate_report(report, boundary=RIYADH)

    assert result.rejected
    assert result.reason == "outside_boundary"
```

The test only mentions `lat`/`lng`, because location is what the case is about. Use `factory_boy` or `polyfactory` only if the repo already does.

## Edges with `parametrize`

Use `ids` that read as business statements so a failure names the case.

```python
@pytest.mark.parametrize(
    ("score", "expected_priority"),
    [(79, "normal"), (80, "high"), (81, "high")],
    ids=["just-below-threshold-is-normal", "at-threshold-is-high", "above-threshold-is-high"],
)
def test_priority_follows_severity_threshold_br_pri_002(score, expected_priority):
    assert priority_for(score) == expected_priority
```

Test both sides of a limit. Don't parametrize unrelated rules into one test just to save lines.

## Errors

Assert the meaning, not only the type:

```python
def test_missing_coordinates_raise_validation_error():  # technical case
    with pytest.raises(ValidationError, match="coordinates"):
        validate_report(make_report(lat=None))
```

## Known failures (discrepancies)

```python
@pytest.mark.xfail(strict=True, reason="BR-GEO-003: point on boundary should be accepted; code uses < not <=")
def test_report_on_boundary_is_accepted():
    ...
```

`strict=True` makes an unexpected pass fail the suite, so a fix forces someone to remove the marker.

## Boundaries only

- **HTTP / external clients / LLMs**: replace the client at its seam. Use the repo's dependency injection if it has any (`app.dependency_overrides[get_es_client] = lambda: fake`), otherwise `monkeypatch.setattr` on the factory that builds the client. Prefer a small fake class with the real method names over a `MagicMock`: a fake can't silently accept a call the real client doesn't have.
- **Clock**: inject `now` where the design allows; otherwise use whatever the repo uses (`freezegun`, `time-machine`, a monkeypatched `utcnow`).
- **Randomness / ids**: seed or inject.
- **Env and settings**: `monkeypatch.setenv` plus clearing any cached settings (`get_settings.cache_clear()`).
- **Database**: don't mock SQLAlchemy sessions or query chains to test a query. Pure logic goes in unit tests; queries go in the repo's integration tests (often behind an env flag). If there are none, report the query as untested.

Don't mock the module's own services, business functions, mappers or helpers. Running them for real is the point.

## FastAPI endpoints

For behavior a client sees (status codes, response shape, permission rules), go through `TestClient` and override only boundary dependencies (auth user, external clients):

```python
def test_viewer_cannot_approve_intervention(client, as_user):
    as_user(role="viewer")

    response = client.post(f"/interventions/{ID}/approve")

    assert response.status_code == 403
```

Business rules that live in a pure function are tested on that function directly. Don't push every rule through HTTP.

## Mutation check

```bash
cp path/to/module.py "$SCRATCH/module.py.orig"
# edit the guarded condition in path/to/module.py
pytest path/to/test_module.py -k on_boundary -x   # must FAIL
cp "$SCRATCH/module.py.orig" path/to/module.py
cmp "$SCRATCH/module.py.orig" path/to/module.py && echo restored
```

Never restore with `git checkout` / `git restore` / `git stash`: they discard the user's uncommitted work in that file.
