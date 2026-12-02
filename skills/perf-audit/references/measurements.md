# Measurement recipes

The commands below are templates: replace `OUT`, `SCRIPTS`, routes and filenames with the discovered absolute paths. Run frontend helpers from the frontend root unless stated otherwise. Capture exact executed commands, tool versions, exit statuses and source snapshots in the report. Tools run from existing project dependencies, a tools directory under `OUT`, or an isolated tool cache; installing them is not permission to edit the application manifest or lockfile.

## Build and initial bytes

For an installed Vite build, after confirming its CLI options:

```sh
npx vite build --sourcemap --manifest --outDir OUT/dist --emptyOutDir
python3 SCRIPTS/initial_js.py --dist OUT/dist --top 20
```

Resolve `OUT/dist` to an audit-owned path before using `--emptyOutDir`. Use the project's real build/config pipeline; do not replace required preparation steps with this example. Read Vite's installed version before proposing chunk configuration; derive options from its version's docs/help rather than assuming a bundler implementation.

The initial helper counts entry HTML references and the manifest's static imports recursively, excluding dynamic imports. Compare that with actual navigation requests: CSS, worker chunks and runtime imports may need extra accounting. For non-root base paths or several entry HTML files, check URL resolution against the build manifest/browser rather than treating a missing file as zero bytes. Gzip values are offline estimates, not proof the proxy compresses them. A framework-specific manifest may need a separate small extraction.

Attribute large chunks with source-map-explorer or an installed visualizer, writing its JSON to `OUT`. Suspect a sourcemap attribution error when a tiny source file appears to own most of a huge bundle; cross-check before claiming a dependency saving. Audit-only sourcemaps stay local.

## Local browser baseline

Serve the production build against the verified local API. Vite preview may need its own proxy/runtime setup; verify one known response before benchmarking. Start and stop only the owned server PID. A dev server or a page full of API errors is not a production-like baseline.

Run three comparable navigation samples for desktop and three for mobile per representative route; use the median and retain the range:

```sh
npx lighthouse http://127.0.0.1:4173/LOCAL_ROUTE --preset=desktop --output=json --output-path=OUT/lh-desktop-1.json --quiet --chrome-flags="--headless"
npx lighthouse http://127.0.0.1:4173/LOCAL_ROUTE --output=json --output-path=OUT/lh-mobile-1.json --quiet --chrome-flags="--headless"
python3 SCRIPTS/lh_summary.py OUT/lh-desktop-1.json OUT/lh-desktop-2.json OUT/lh-desktop-3.json --api 'https?://[^/]+/api/'
```

Use the installed Lighthouse version's mobile configuration; the second example uses its default mobile configuration. Ensure port/origin/redirects resolve to the safe local target and no page integration sends real messages. Record throttling and browser version. Missing Chrome or tool/network access is a gap; continue with static and other local measurements, never substitute a production audit.

For authenticated pages, create/use a disposable local account through the project's test setup. A Puppeteer/Lighthouse flow can sign in once, retain auth storage, clear only browser cache between cold navigations, and measure in-page interactions separately. Confirm final URL and rendered page; a login-screen score does not describe the application. Keep tokens out of HARs, copied URLs and logs. Read local tool APIs before writing a version-sensitive harness.

Navigation Lighthouse provides TBT, not an INP measurement. Report INP only from supplied field data or a suitable interaction measurement, naming its method. If untrusted programmatic clicks were used, describe which interaction metrics remain valid rather than reporting an invented INP. Guideposts for common pages are LCP under 2.5 s, CLS under 0.1 and TBT under 200 ms; a heavy app needs an explicit initial-byte budget rather than a universal pass/fail threshold.

Repeated requests in `lh_summary.py --api` are candidates for fan-out/deduplication; correlate each with its trigger. The helper groups the last run's calls and reports metric medians across runs, so inspect another run when counts differ. Preserve query semantics in the detailed evidence even though the helper groups query-free endpoint names. A CORS preflight is separate from the API call. HAR or browser-network exports may contain credentials and require sanitization.

## Assets and conversion

```sh
python3 SCRIPTS/unused_assets.py --json OUT/assets.json --extra ../backend/templates
python3 SCRIPTS/image_report.py --skip-unused OUT/assets.json --min-kb 100
```

Pass only folders that exist and relevant additional sources. Reconcile `UNUSED` against dynamic imports, other projects, DB/CMS references, manifests, mail templates and generated files before proposing removal. `image_report.py` reads supported file headers without a decoder; AVIF dimensions may be `?`. Obtain missing dimensions with an existing image decoder or file-inspection tool, not a guess. Uploaded objects require a separate inventory through local fixtures/API/storage metadata; repo-only helpers do not discover them.

When conversion is authorized and qualifies under the contract, install `sharp` under `OUT/tools` if unavailable and call:

```sh
node SCRIPTS/convert_images.mjs --tools OUT/tools --width 1600 --quality 78 INPUT.png
node SCRIPTS/convert_images.mjs --tools OUT/tools --lossless INPUT-logo.png
```

The helper produces WebP beside the input, preserves originals and skips existing destinations. Choose width/quality from the rendered crop and a visual comparison, not these illustrative defaults. It accepts PNG/JPEG/GIF/TIFF input; it does not build AVIF/srcset upload pipelines. Animated GIF conversion needs animation/fallback checks. New backend codecs, variants, dependencies or schema changes are proposals.

## Endpoint and query baseline

Use existing tests or a temporary harness attached only to the disposable local app/database to count SQL statements and elapsed query time per request. Measure list sizes such as 1, 10 and 100 rows; flush/expire sessions or use a fresh session to prevent identity-map caching from hiding N+1 behavior. Keep instrumentation out of application diffs unless it is itself an authorized change.

Capture method/route, local actor/Site fixture, payload bytes, status, wall time, query count and slow-query fingerprints without parameter secrets. Run a small fixed sample before/after; use a load-testing skill for capacity claims. For PostgreSQL plans, prefer read-only EXPLAIN; `EXPLAIN ANALYZE` executes the statement and belongs only on bounded local SELECT fixtures. Do not benchmark mutating statements against retained data or infer an absent index from SQL text alone.
