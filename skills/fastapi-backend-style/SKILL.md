---
name: fastapi-backend-style
description: Ali's FastAPI backend conventions: module-per-business layout, auto-discovered routes/models/tasks, the layer table (what each of routes/services/business/helpers/models/types/integrations may and never imports), refusal codes through RefusedError, file length, a per-module agent/README.md, typed+docstring functions, no comments, uv. Use whenever creating, editing, refactoring or reviewing Python/FastAPI backend code, or adding a module, endpoint, service, model, task, integration or dependency, or shaping what an endpoint returns for a screen.
---

# FastAPI Backend Style

Follow these rules for every backend change. Match the existing code in the repo before inventing anything.

## Fundamentals

Three goals decide every choice:

- **Readability.** The tree is the map: `core/` lists every setting, database, external system and auth dependency the app has, and `modules/` lists every business. Names explain themselves, files stay short, docstrings are the only prose. Each module explains its business to the next agent in `agent/README.md`.
- **Predictability.** Every module has the same layers, and a request always flows the same way: **route → service → business / helpers / models / integrations**. Every refusal leaves the same way: a service raises a coded error, one handler answers it.
- **Scalability.** Adding a file is enough: routers, models and tasks are discovered. Each layer has a fixed set of things it may import, enforced by a linter, so a module can grow without its layers bleeding into each other.

## Layout

```
core/                      shared infrastructure, one file per concern
  config.py                Settings (pydantic-settings) + get_settings() with lru_cache
  app_init.py              discovery (init_models, init_routers), setup_cors, setup_exception_handlers
  database.py              engine, SessionLocal, Base, get_db (the app's own DB)
  model_mixins.py          column mixins every model composes (ids, timestamps, audit, location…)
  security.py              auth dependencies (current user, role checks)
  exceptions.py            domain exceptions (RefusedError, AuthError, StorageError…)
  types.py / helpers.py    cross-module enums and pure helpers
  integrations/<name>/     one folder per external system (celery, rustfs, mail, sms…)
    <name>_client.py       client class + cached get_<name>_client() factory
    <name>_mappers.py      pure functions turning raw responses into app data
    <name>_payload_builders.py  pure functions building request payloads
modules/<business>/        one folder per business domain (snake_case)
  agent/README.md          the module explained for agents (required)
  routes/<name>_routes.py  APIRouter named `router`
  services/<name>_services.py
  business/                domain rules and business-specific queries
  helpers/                 mappers, payload builders
  tasks/<name>_tasks.py    Celery tasks
  models/<name>_models.py  SQLAlchemy models
  types/<name>_types.py    Pydantic schemas, StrEnum enums, constants
  constants/               static config
seeds/                     `python -m seeds <part>`: reference, demo, owner
tests/                     mirrors the tree: tests/core/…, tests/modules/<business>/test_<name>_<layer>.py
main.py                    create app, setup_cors, setup_exception_handlers, init_routers
```

- Every layer is a **folder**, never a single file, so a module can grow to several routers or services.
- Only create the sub-folders a module needs, except `agent/`.
- New infrastructure goes in `core/`: the app's own database in `core/database.py`, every external system in `core/integrations/<name>/`.
- An integration groups everything about one external system. Settings are prefixed `<NAME>_` in `core/config.py`. The client is built once by an `@lru_cache` `get_<name>_client()` and injected with `Depends`. It has no FastAPI imports and turns the library's errors into `core/exceptions.py` errors. **Only the integration imports the third-party package**; the rest of the code goes through its client.
- Business-specific queries live in the module's `business/` or `helpers/` and use the shared client.

### Between modules

- Business modules may import each other's `types`, `models`, `services`, `business` and `helpers`. A module's `routes` and `tasks` are entry points: only discovery imports them.
- A business concept used by several modules gets its own module (a Lot lives in `lot`, and others import it).
- When two modules need each other, the shared piece moves down: into a third module, or into `types` (the bottom layer) and `models` (which import only `types` and `core`). Fix a circular import by moving code, never by importing inside a function.
- `core/` never imports a business module. `core/app_init.py` and `core/integrations/celery/` reach modules only through discovery globs.

## The layers

| Layer | May | Never |
|---|---|---|
| **route** `routes/*_routes.py` | parse path, query and body into `types`; declare `response_model` and `status_code`; depend on a service factory and on `core/security` | query the DB, hold a business rule, catch a domain error, import `models` |
| **service** `services/*_services.py` | own the session and the transaction (the only layer that commits or rolls back); orchestrate a use case; call business, helpers, integration clients and other modules' services; raise `RefusedError` | build an HTTP response, raise `HTTPException`, import FastAPI beyond `Depends` in its factory |
| **business** `business/` | pure domain rules; business-specific queries and writes on a session or client it is handed | commit, import FastAPI, import a service |
| **helper** `helpers/` | stateless mapping, building, converting | hold state, touch the session |
| **task** `tasks/*_tasks.py` | take ids, open its own session, call one service; be idempotent | carry business logic, receive ORM objects |
| **model** `models/*_models.py` | SQLAlchemy columns, relations, `core/model_mixins`; enums from `types` | import services, business or helpers |
| **type** `types/*_types.py` | Pydantic schemas, `StrEnum` enums, constants: the bottom layer | import models, services, business or helpers |
| **integration** `core/integrations/<name>/` | wrap one external system | know a business module |

- The table is enforced with **import-linter** contracts in `pyproject.toml` (`[tool.importlinter]`), run by `uv run lint-imports`. A new row or cell gets its contract; an accepted exception gets an `ignore_imports` line with its reason. When the project has no contracts yet, propose adding them before relying on them.
- A service is a class `<Name>Service` receiving its deps in `__init__`, plus a factory `get_<name>_service(db: Session = Depends(get_db)) -> <Name>Service`. Its private steps are `_prefixed` methods.
- Settings always come from `settings = get_settings()`; `os.environ` is read only in `core/config.py`.

## Routing

- Route files end with `_routes.py` and expose `router = APIRouter(...)`. `init_routers` imports them and mounts each under `/api/<module-name-with-dashes>`.
- Set `tags` and shared `dependencies` (auth, roles) on the `APIRouter`.
- A route is thin: one service call, returning its result.

## Refusals

- A broken business rule is `raise RefusedError("<code>", status_code)` from a service or business function. The code is English snake_case (`tank_in_use`, `identifier_taken`); the front translates it. The status defaults to 409; pass 404, 403 or 422 when they fit better.
- Auth refusals raise `AuthError`, storage failures `StorageError`. `setup_exception_handlers` answers each with its status and a `{"code": ...}` body, so routes have no `try/except`.
- A new kind of refusal that needs a different body gets its exception in `core/exceptions.py` and its handler in `setup_exception_handlers`.
- List every code a module raises in its `agent/README.md`.

## Automation: adding a file is enough

- `modules/<m>/routes/*_routes.py` → mounted by `init_routers`.
- `modules/<m>/models/*_models.py` → registered on `Base.metadata` by `init_models` (Alembic and seeds call it).
- `modules/<m>/tasks/*_tasks.py` → included by `build_task_module_names` in the Celery app.
- Only things that need an order are wired explicitly: CORS, exception handlers, the seed parts.

## Sync or async

- A route, dependency or service that touches a sync DB session or any blocking call (sync SQLAlchemy, boto3, Pillow, password hashing) is a plain `def`. FastAPI runs it on its thread pool, so other requests keep going while it waits.
- `async def` only when **everything** it waits on is awaited (async driver, async HTTP client). A blocking call inside `async def` freezes the event loop and every request with it.
- Slow or failure-prone work the user doesn't need to wait for (image processing, notifications, exports, calls to slow third parties) goes to a Celery task published after the transaction commits.

## Requests and performance

The front has a budget of 2 requests per screen on entry; the backend makes that possible and keeps each answer cheap:

- **Shape reads for screens.** A list answer carries what the screen shows beside each id (`client_id` and `client_name`), and derived figures the backend computes (balances, totals), so the front never sends a second request to fill a row. A screen that would need three or more reads on entry gets one **composite endpoint** returning its parts together.
- **Many sites in one request.** Collections filter by a repeatable `site_id` query; leaving it out means every site the caller holds.
- **No N+1.** Every relation a response reads is loaded in the same query: `selectinload` for collections, `joinedload` for many-to-one. Route tests run the query with `raiseload("*")` where a list returns related rows, so a lazy load fails loudly.
- **Page every list that grows**: `offset` and `limit` (default 25, max 100) answered `{items, total}`, ordered by a unique key (`…, id`). A history that grows without bound pages by a keyset cursor instead.
- **Aggregate in SQL**, not in Python loops: sums, counts and group-bys run in the query.
- **HTTP caching** is in `core/http_cache.py`: every API GET gets an `ETag` and `private, no-cache` (304 when unchanged), answers above 1 KB are gzipped. A reference endpoint sets `response.headers["Cache-Control"] = REFERENCE_CACHE_CONTROL` (one day).
- **Idempotent writes**: a creation is keyed by the client-minted record id (a replay answers the stored record), an action by its Audit Event id (a replay answers the current state).

## Naming

- Files, functions, variables, modules: `snake_case`. Classes: `PascalCase`. Constants and settings: `UPPER_SNAKE_CASE`.
- Functions start with a verb: `get_`, `list_`, `create_`, `update_`, `delete_`, `build_`, `map_`, `convert_`, `validate_`, `send_`, `record_`, `store_`.
- Booleans read as questions: `is_`, `has_`, `should_`.
- Names are explicit and unabbreviated (`company_config`, not `cc`), with units in the name (`_in_seconds`, `_in_minutes`).
- Schemas carry their direction: `<Name>In` for a request body (`StaffUserCreateIn`, `StatusIn`), `<Name>Out` for a response (`StaffUserOut`). A schema used only inside the backend has a plain noun name (`IssuedTokens`, `ValueUpdate`).
- Enum values are English (`StrEnum`); French and Arabic exist only as front labels.

## File length

Count non-blank lines, docstrings included:
- **Aim for 200 lines.**
- **Flag at 300.** A review asks whether the file should split.
- **Split before 400.** Split a service by use case into a sibling service (`invitation_services.py` beside `auth_services.py`), or move its pure steps (`_check_*`, `_build_*`) into `business/` or `helpers/`. Split a route file by sub-resource.

Exempt: migrations, seed fixtures, tests and `types/` files.

## Functions

- Every function, method and route is fully typed (params and return).
- Every function has a docstring: one or two sentences of purpose, then `Args:` and `Returns:` (and `Raises:` when relevant).

```python
def get_logo_path(self, code: str) -> Optional[str]:
    """
    Resolve the logo file of a company from its config folder.

    Args:
        code (str): Company code.

    Returns:
        Optional[str]: Absolute logo path, or None if missing.
    """
```

## No comments

- Code explains itself through names. When a line needs explaining, extract a well-named function or variable.
- Docstrings are the only prose. Delete dead code instead of commenting it out.

## Module agent folder

Every business module has `agent/README.md`, written for the next agent and kept current. Read it before touching the module, create it when you first touch a module that lacks one, and update it whenever the module's surface changes. Link terms to the repo's root `GLOSSARY.md`.

```markdown
# <Module name>

## Business
What this module is for, in two or three sentences, using GLOSSARY.md terms (linked).

## Exposes
- Endpoints: `POST /api/<module>/…`: what it does, who may call it.
- Services: `<Name>Service.<method>`: the use cases other modules call.
- Tasks: `<name>_tasks.<task>`: what it does, who publishes it.

## Refusal codes
- `<code>` (<status>): when it is raised.

## Rules and gotchas
Business rules the code enforces, and anything surprising.
```

## Dependencies — uv

- Manage deps only with uv: `uv add <pkg>`, `uv add --group dev <pkg>`, `uv remove <pkg>`, `uv sync`, `uv run ...`. Never `pip install`, Poetry, or hand-edit `requirements.txt`.
- `pyproject.toml` uses PEP 621 `[project]` and `[dependency-groups]`; commit `uv.lock` alongside it.
- Pin exact versions as the existing `pyproject.toml` does: add with `uv add --bounds exact <pkg>`.
- Docker images copy the uv binary (`COPY --from=ghcr.io/astral-sh/uv:<version> /uv /uvx /bin/`) and install with `uv sync --frozen` (`--no-dev` in deploy images) into a venv outside the bind-mounted app folder (`UV_PROJECT_ENVIRONMENT=/opt/venv`).
