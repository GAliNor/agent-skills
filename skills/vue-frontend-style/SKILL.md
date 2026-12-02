---
name: vue-frontend-style
description: Ali's Vue 3 frontend conventions. Covers the fundamentals (which kind of component to make and when to wrap, where data lives and how it flows, the component → store → service flow, naming such as handleX and the Computed suffix, file length, a per-module agent/README.md) and the Vue rules: Vite + TypeScript + Tailwind + Pinia, a module-per-business layout with a global module, auto-registered plugins/directives/locales/routes, a light main.ts, isolated lib/ folders, and the SFC order template → script setup → style with sectioned script comments. Use whenever creating, editing, refactoring or reviewing Vue/TS frontend code, or when deciding how to split a component, where state should live or how data should reach a component. Also use when adding a module, view, component, store, service, plugin, directive, lib, icon or locale key, or deciding when a view fetches and how many requests it sends.
---

# Vue Frontend Style

Follow these rules for every frontend change. Match the existing code in the repo before inventing anything. The **Fundamentals** are the same in Ali's React skill. When you edit them here, edit them there too.

Stack: **Vue 3 (`<script setup lang="ts">`) + Vite + TypeScript + Tailwind v4 + Pinia**, with vue-router, vue-i18n and axios.

## Fundamentals

Three goals decide every choice:

- **Readability.** The folder tree shows at a glance every plugin the app installs, every custom lib and every business module. Each file keeps markup, logic and style apart, always in that order. Names explain themselves, files stay short, and the only comments are the necessary ones. Each module explains its business to the next agent.
- **Predictability.** Every module has the same structure. Every component follows the same section order and naming. Data always flows the same way: **component → store → service → backend**.
- **Scalability.** Nothing is registered by hand: plugins, directives, routes and locales are discovered. `main.ts` stays light. Reusable behaviour becomes a directive or a global composable, and reusable look becomes a ui component or a css class. Business components are built from those pieces.

### Kinds of building block

| Kind | Lives in | May | Never |
|---|---|---|---|
| **css class** | the front's global stylesheet (`styles/<topic>.css`) | style a repeated look that needs no props and no JS (`am-btn-primary`, `heading-one`, `skeleton`) | live in a module, or hold logic |
| **ui component** | `global/components/ui-*.vue` | take props, emit events or `v-model`, expose slots, use global composables and global locale keys | read a store, call a service, import a business module, know which data it shows |
| **business component** | `<module>/components/` | build on ui components, group them, wrap ui logic, read its module's store or another module's public components | call a service, or fetch anything except through a store |
| **standalone business component** | `<module>/components/`, lazy-loaded with `defineAsyncComponent` | fetch its own data through its store, so any view can drop it in | wait for a parent to hand it its data |
| **view** | `<module>/views/` | be routed, fetch the page's data through stores and pass it down | hold reusable markup; split that into components |
| **app shell** | `global/components/` (layout, nav) | assemble the app: the only global piece that may import business modules | hold business logic |

**The item / collection pattern.** Whenever something repeats, make two pieces:
- an **item** component that lays out one thing (for example horizontally);
- a **collection** component that owns the layout (for example vertical) and the empty and loading states. It receives the items either as a prop it loops over, or as slotted children.

Then a business component uses the collection and knows which data it shows: it receives that data from its view, or reads it from its module's store when it is a standalone. `ui-list-item` + `ui-list` is one example. The same pattern applies to cards in a grid, rows in a table, tags in a group, and so on. A trivial repeat (dropdown options, skeleton rows) stays an inline `v-for`. A repeat whose item has its own markup block or logic gets an item component.

### When to make a component

Make a component when **any** of these is true:

1. the markup appears a second time;
2. it has its own state or logic;
3. it is one item of a repeated set (see item / collection);
4. it fetches its own data (a standalone business component);
5. leaving it inline would push the parent past the file-length limit.

Splitting is worth it even for a component used only once. Otherwise keep the markup inline. If only the look repeats, make a css class instead of a component.

### Where data lives

| Data | Home |
|---|---|
| UI-local and short-lived: open/closed, hover, current tab, a form draft | component state |
| Server data, and anything read by two components that aren't parent and child | the module's store |
| The signed-in session | the `auth` module's store |
| Locale, theme, toasts, anything the app shell reads | a store in `global/stores/` |
| Filters, page number, selected id: anything a reload or a shared link must restore | the URL (query or params) |
| A draft that only matters in this tab, the return path after sign-in | sessionStorage |
| Small, non-sensitive preferences that survive a restart (theme, basemap, a pinned rail) | localStorage, with a versioned key |
| Large or offline structured data | IndexedDB, only when really needed |
| Anything that authenticates | an `HttpOnly; Secure; SameSite` cookie set by the server, which JS never touches. If the backend can't do that yet, the OIDC library keeps its user in **sessionStorage**, never localStorage |

- Front JS never writes cookies. No browser store ever holds secrets, PII, or credentials beyond what the OIDC library manages.
- All web storage goes through one helper, `global/composables/storage.ts`. It wraps every call in try/catch and parses safely. Callers pass the key, which lives in the caller's `constants/` (`THEME_STORAGE_KEY = 'app.theme.v1'`).
- A preference that has a store reads it in the store's initial state, and the store's action writes it back through the helper. Nothing else touches `localStorage` or `sessionStorage` directly.
- When a key is renamed (for example to add a version), the helper reads the old key once, moves its value to the new key and deletes the old one.

### How data flows

- **Down one level, up one level.** Props go from a parent to its direct child, and events go back up to the parent. Never pass a prop through a component that doesn't use it. If a grandchild needs it, the grandchild reads the store. If the grandchild is a ui component, which can't read a store, its business parent reads the store and passes the value one level down.
- **provide/inject is avoided**, because it hides where data comes from. It is allowed in two cases only:
  - a library instance reached through `use<Lib>()`;
  - one compound component family that lives together (a rail and its items, tabs and a tab, a form and its fields).

  A business component never injects a shell context. Each injection key lives next to its owner: inside the lib, or in the family's `constants/`.
- **The flow is always component → store → service → backend.**
  - A view fetches the page's data and passes it down.
  - A standalone business component fetches its own.
  - A ui component never reaches the backend, a store or a service.
- **The parent owns actions that unmount the child.** The child emits the intent and the parent runs it, because Vue drops events from an unmounted component.

### Naming

- Event handlers (functions bound to `@click`, `@submit`, `@update:…` or added as DOM listeners) are `handle` + PascalCase: `handleSubmit`, `handleClickOutside`. Handlers stay thin: they read the event, then call methods or store actions. A one-line state flip (`isOpen.value = !isOpen.value`) may stay in the handler.
- Other functions are verbs that say what they do: `signIn`, `fetchUsers`, `buildQuery`. A predicate that returns a boolean reads as a question: `isOrderStatus`, `hasAccess`.
- Every `computed()` in a component or composable carries the **`Computed` suffix**, booleans included: `totalPriceComputed`, `isOpenComputed`. Store getters are exempt (`store.isDark` already reads as state).
- Variables are camelCase. Booleans, and boolean props, read as questions: `isLoading`, `hasError`, `isCompact`.
- Constants are `UPPER_SNAKE_CASE`. A constant used by one file stays in that file. A shared one goes in `constants/`.
- Interfaces carry an `I` prefix (`IAPICallConfig`). Status values are string unions (`'idle' | 'reading' | 'denied'`), not enums.
- Files and folders are kebab-case, except names fixed by convention (`App.vue`, `README.md`, `env.d.ts`).

### File length

One scale for `.vue` and `.ts` files, not counting blank lines or comments:
- **Aim for 200 lines.**
- **Flag at 300.** A review asks whether the file should split.
- **Split before 400.** Use the wrap rules above, or move logic into a composable.

Exempt: data constants, generated files, locales, types, tests and the CSS topic files.

### Comments

Only section markers, plus a one-line JSDoc where the name can't say **why** (a non-obvious prop, or a workaround). Never a comment that repeats the code. Section markers belong to component scripts. Plain `.ts` files (stores, services, router, plugins) have none.

### Module agent folder

Every business module has `agent/README.md`, written for the next agent and kept current. `global/` has one too, listing its ui components, composables and stores. Read it before touching the module, and update it whenever the module's surface changes.

The template below is the minimum: add a heading when the module needs one (business components, events). Link terms to the repo's root `GLOSSARY.md` when it exists. Otherwise define them in the Business section.

```markdown
# <Module name>

## Business
What this module is for, in two or three sentences, using GLOSSARY.md terms (linked).

## Exposes
- Views: `<route>` → `views/entry.vue`: what the page does.
- Standalone components: `<name>.vue`: when to drop it in, what it fetches.
- Store: `use<Name>Store`: state it owns, main actions.

## How to reuse
Short examples of using the module from elsewhere.

## Rules and gotchas
Business rules the code enforces, and anything surprising.
```

## Layout

```
src/
  main.ts                  light bootstrap: globs plugins + directives, then the router, then mount
  App.vue                  <router-view /> only
  style.css                entry: `@import 'tailwindcss'`, then styles/*.css in order, plus custom variants
  styles/<topic>.css       one file per topic: tokens (@theme + semantic vars), base, typography, buttons…
  router/index.ts          globs every modules/*/routes/index.ts, splits layouts, runs the auth guard
  plugins/<name>.ts        one file per library, each exports `install(app)`; README.md lists them all
  directives/<name>.ts     one file per directive, `export const <name>: Directive`
  assets/                  images, fonts, static files
  lib/<name>/              self-contained, app-agnostic library (e.g. map): index.ts, plugin.ts, README.md…
  modules/
    global/                non-business shared code
      components/          ui-*.vue primitives, states, app shell (layout, nav)
      composables/         shared logic: use-x.ts (reactive) and plain helpers (storage.ts, view-transition.ts)
      icons/<name>.icon.vue custom SVGs only (see Icons)
      services/base.ts     BaseService every service extends
      stores/              global stores (theme, session…)
      locales/<lang>.json  shared texts (app name, nav, toasts…)
      types/  constants/
    <business>/            one folder per business domain (kebab-case)
      agent/README.md      the module explained for agents (required)
      views/               routed pages (entry.vue = the module's main page)
      components/          business components (flat: no ui/ or business/ sub-folders)
      routes/index.ts      default export: RouteRecordRaw[]
      stores/<name>.ts     Pinia store
      services/<name>.ts   API calls, a class extending BaseService
      composables/         module logic
      locales/<lang>.json  this module's texts, one file per language, auto-loaded
      types/  constants/
```

- Create only the sub-folders a module needs, except `agent/`. A module is a business unit, not a page: it can have no `routes/` at all.
- Business modules may import each other. A business concept used by several modules gets its own module (a Lot lives in `lot`, and `reception` imports it).
- `global/` holds only non-business code. It never imports business modules, except in the app shell. `router/` and `plugins/` are wiring, so they may import business modules too (route names for a redirect, config for a lib).
- `plugins/` is the map of the project: reading it tells a dev every library the app installs.
- **A dev-only module** returns `[]` from its routes unless `import.meta.env.DEV`, and stays out of the i18n glob (its view merges its own locales), so production tree-shakes it.
- **A placeholder route** for a module with no UI yet points at a shared `global/components/page-placeholder.vue` with `props: { titleKey }`.

### lib/

`lib/<name>/` holds a library that doesn't depend on the app and could be published as a package. Choose `lib/` over `modules/` when the code would make sense in a project that isn't this one.

- It knows nothing of business modules, `global/`, i18n, Pinia, the router or env vars.
- **One public entry**, `index.ts`, plus optional sub-entries such as `adapters/<engine>/`. A README documents its API and its rules.
- **A plugin factory**, `create<Name>Plugin(options): Plugin`. Host config comes in only as options, and the host installs it from `plugins/<name>.ts`. Its injection keys live inside the lib, reached through its own `use<Name>()`.
- **Third-party engines** are imported only in its adapter folder.
- **Imports inside it are relative**, the one exception to the alias rule. Everything else imports it through its alias, with **two** tsconfig entries: `"<name>": ["src/lib/<name>/index.ts"]` and `"<name>/*"`.
- **No Tailwind and no palette classes.** Styles are scoped CSS, so it works in any host.
- **A guard script** (`scripts/check-lib-<name>.sh`, run by `npm run lint`) fails on any import that breaks these rules.

## Automation: never register by hand

- **main.ts** stays light. It globs `./plugins/*.ts` and calls each `install(app)`, then globs `./directives/*.ts` and registers each export as a directive. Never add `app.use(...)` or `app.directive(...)` there. Only things that need an order (the router, Sentry after the router) are wired explicitly.
- **Plugins**: `plugins/<lib>.ts` configures the library and exports `export const install = (app: App): void => { app.use(...) }`.
  - **One plugin per runtime library, and only it imports the package.** Every `dependencies` entry has its `plugins/<lib>.ts`, and scoped packages are named after the scope (`@dicebear/*` → `dicebear.ts`). The exceptions are `vue` itself and `vue-router`, which `router/index.ts` owns.
  - A plugin is a **facade**: it exports a configured, app-typed instance (`http`, `httpStatus`, `oidc: IOidcClient`), so the rest of the code never imports the package.
  - A plugin that only owns a package exports an empty `install`.
  - Components reach a library through a `use<Lib>()` composable. Other code imports the instance (`import { http } from '~/plugins/axios'`).
  - `import type` is fine anywhere. Framework packages whose API *is* the idiom (vue, pinia, vue-router, vue-i18n) and the project's icon library are imported directly.
  - Each exception goes in the check script's owner table (`scripts/check-plugins.mjs`, run by `npm run lint`) with a reason, and in `plugins/README.md`.
  - A plugin may import a business module to configure a lib. That's wiring, like the shell.
- **Directives**: the export name is the directive name (`export const clickOutside` → `v-click-outside`). Each directive is app-agnostic, so it can be copied into another project.
- **Locales**: adding `modules/<module>/locales/<lang>.json` is enough. `plugins/i18n.ts` globs them, groups them by language (the file name) and nests each under its module name in camelCase (`daily-price` → `dailyPrice`). A file holds the module's keys directly, with no wrapper. Never create an app-wide `src/locales/`. The plugin also:
  - sets `lang` and `dir` on `<html>`;
  - starts from the language saved through `storage.ts`, falling back to the default;
  - saves the user's choice when it changes.
- **Routes**: adding `modules/<business>/routes/index.ts` is enough, because the router globs it.
  - Routes lazy-load views (`component: () => import('<business>/views/entry.vue')`).
  - Routes set `meta`, typed by augmenting `RouteMeta` in `global/types/router.d.ts`: `public` skips the auth guard, and `layout: 'bare'` renders outside the main layout.
  - `router/index.ts` owns the guard (it asks the auth store) and the `/` redirect.
  - Route params are checked in the route's `beforeEnter`, not in the view. Query values (filters, page) can change without re-entering the route, so a module composable (`use-<x>-filters.ts`) reads, validates and defaults them, and writes them back with `router.replace`.
- **New module or lib**: add its alias to **both** `vite.config` (`resolve.alias`) and `tsconfig.json` (`paths`). Module: `<business>/` → `src/modules/<business>/`. Lib: the two entries above.

## Imports

- Always import through aliases (`global/…`, `auth/…`, `~/…`, `map`), never long relative paths (`../../`). The only exception is inside `lib/<name>/`.
- Use three groups, in this order, separated by one empty line:
  1. libraries, plugins and libs (`vue`, `vue-i18n`, `pinia`, `~/plugins/axios`, `map`);
  2. app code, business or global (stores, services, composables, types, constants);
  3. components and icons, including `defineAsyncComponent(() => import(...))` declarations, placed right after the static component imports.
- A `import type` line goes in the group of what it imports from. App wiring (`~/router`) goes in group 2. Side-effect imports (`import '~/style.css'`) close group 1.

```ts
// imports
import { ref, computed, onMounted } from 'vue';
import { useI18n } from 'vue-i18n';

import { useAuthStore } from 'auth/stores/auth';
import type { IUiOption } from 'global/types/ui';

import UiModal from 'global/components/ui-modal.vue';
import CloseFillIcon from 'global/icons/close-fill.icon.vue';
```

## Components (SFC)

- Block order is always **`<template>` → `<script setup lang="ts">` → `<style scoped>`**.
- Inside `<script setup>`, lowercase section comments come in this order. Leave out the empty ones:

```ts
// imports
// props
// emits
// stores
// variables
// computed
// watchers
// methods
// event handlers
// lifecycle
```

- `// props`: `defineProps<{...}>()`, typed, wrapped in `withDefaults(…, {...})` when optional props have defaults. `defineSlots<{...}>()` goes here too.
- `// emits`: `defineEmits<{ (event: 'x'): void }>()` and `defineModel<T>()`, the component's outgoing contract.
- `// stores`: `useXStore()`, `useI18n()`, `useRouter()`/`useRoute()`, and the rare `inject(...)`.
- `// variables`: `ref`/`reactive` state, local constants, and composables that return state (`useMediaQuery()`, `useMap()`).
- `// computed`: every `computed()`, each named `…Computed`.
- An `{ immediate: true }` watcher that calls a method goes right after that method. It's the one exception to the order: it runs during setup, and a `const` function doesn't exist before its line.
- Always type the returns of named functions: `(): Promise<void> =>`. Inline callbacks (`.map((order) => …)`) may rely on inference.
- A standalone component is lazy-loaded with a fallback: `defineAsyncComponent({ loader: () => import(...), loadingComponent: SkeletonBlocks, errorComponent: EmptyState })`.
- ui components are keyboard-accessible (focusable controls, Escape closes, arrows move in lists) and carry the right ARIA roles.
- In dev, a component may warn about misuse (`if (import.meta.env.DEV) console.warn(...)`), for example a nested card.

## Styling

- Tailwind utilities in the template come first. Break long class lists over several lines inside `class="…"`.
- A repeated look is a **css class** in `src/styles/<topic>.css`, under `@layer components` with `@apply`. Use it instead of re-styling an element or creating a styled wrapper component, and add the class the second time the look appears.
- Tailwind v4 is configured in CSS. Tokens live in `@theme` in `src/styles/tokens.css`, and there is no `tailwind.config.js`.
  - Colors come only from tokens. The default palette is cleared (`--color-*: initial`).
  - No raw hex and no arbitrary color values (`bg-[#…]`).
- Paint with **semantic** tokens (`text-fg-*`, `bg-*`, `border-*`). Dark mode redefines only those. It switches through a class on `<html>`, set by the global theme store, which defaults to `prefers-color-scheme` and saves the user's choice. A primitive (`primary-600`) is for what must look the same in both themes.
- Use logical classes (`ms-`, `pe-`, `start-`, `end-`) so RTL works.
- An SFC `<style>` that uses tokens or `@apply` starts with `@reference "~/style.css";`.
- Use `<style scoped>` only for what Tailwind can't express (keyframes, component-specific animations). Leave it out when empty.

## Icons

- **One icon source.** If the project has an icon library (for example `@hugeicons/vue`), import it directly where it's used and list it in the plugin exceptions. Otherwise, and for custom or brand marks, each icon is an SVG component in `global/icons/<what>-<line|fill>.icon.vue`, imported as `<Name>Icon`.
- An icon file's template is only the `<svg>`, with `currentColor` and no fixed size. Size and color come from classes at the call site.
- Never paste raw `<svg>` into a view or component.
- Directional icons (arrows, chevrons, send, logout) carry `rtl:-scale-x-100`.

## i18n

- No hard-coded user-facing text: use `$t('…')` in templates and `t('…')` from `useI18n()` in scripts.
- Keys are nested by module, then by component or feature, in camelCase (`auth.signIn.identifierPlaceholder`, stored in `modules/auth/locales/<lang>.json` as `signIn.…`).
- Add every key to every language file of that module. Shared text goes in `global/locales/`.
- Numbers, dates and currency are formatted with `Intl` through one global composable (`global/composables/format.ts`), using the current locale.

## Stores (Pinia)

- Use the options API: `export const use<Name>Store = defineStore('<name>', { state: (): I<Name>Store => ({...}), getters, actions })`. The store id is the file name. The state type lives in the module's `types/`.
- **Stores own API orchestration.** They call the service, fill state, and report errors (to Sentry when it is installed). Components call store actions, never services.
- Instantiate the service once, at the top of each store file: `const userService = new UserService();`.
- A store that calls services carries a loading flag and an error **per independent fetch** (`isLoading` and `error` when there is one, `isSummaryLoading` and `summaryError` beside them when there are two). Every action that calls a service runs through the shared `withStatus` helper (`global/composables/with-status.ts`). It:
  - raises the flag and clears the error;
  - logs and returns `null` on failure;
  - drops a response that arrives after a newer call of the same action, so the last request wins.

  Actions don't write their own `try/catch/finally`.
- Stores never import the HTTP library. A plugin helper (`httpStatus(error)`) reads status codes for them.
- A record the client creates gets its id when the user starts the intent (when the form or draft opens, and again after each success), never inside the store action. That way a retry after a lost response sends the same idempotency key, as an `Idempotency-Key` header.

## Loading and requests

Every request is a cost on a phone on a weak network. A view sends the fewest requests its first screen needs:

- **The view loads, in parallel.** A view starts its loads on entry (`Promise.all` for independent ones); the components inside it read the store. A standalone business component loads only what no view above it loads.
- **Budget: 2 requests on entry** per view, beyond the app shell's start-up. Three or more independent reads on entry ask the backend for one composite endpoint shaped for the screen.
- **Lazy by default**: a tab loads when opened, a detail when it opens, the next page on demand, history and audit when asked.
- **Every store load goes through `cachedLoad(key, ttl, task)`** (`global/composables/cached-load.ts`): concurrent callers share one request, a fresh key is skipped, `invalidateLoads(prefix)` marks keys stale. The key names the store and everything the data depends on (`lots:<siteIds>:<seasonId>`).
- **A write never refetches its list**: the store puts the write's response in place, and marks other affected keys stale rather than reloading them.
- **Keep the inventory current**: every view's requests are listed in the project's requests-by-view document, updated in the same change.

Time-to-live values, freshness across devices (focus, reconnect, polling), cancellation and the inventory's format: [LOADING.md](LOADING.md). Read it when adding a store load, a polling screen or a search.

## Services

- One class per resource, `export default class <Name>Service extends BaseService`.
- `BaseService` reads `import.meta.env.VITE_APP_API_BASE_URL` once, as `protected _API_BASE_URL`. A subclass composes `private _BASE_API_URL = \`${this._API_BASE_URL}/<resource>\``.
- Each method builds its request with `this.getConfig({ method, url, data, params, headers })`, which adds `Accept-Language`, and calls the shared `http` from `plugins/axios.ts`, never `axios` directly.
- Name methods after the action: `getAll`, `getOne`, `create`, `update`, `delete`. Other reads are `get<Thing>` (`getMe`, `getSummary`).
- Env vars are read only through `import.meta.env.VITE_*`, inside services and plugins, never in components. Type them in `env.d.ts`.

## Types and composables

- Types and interfaces live in `<module>/types/`.
- A composable that holds reactive logic is `use-x.ts` exporting `useX`. A plain helper gets a descriptive name (`storage.ts`, `return-path.ts`) and verb functions.
