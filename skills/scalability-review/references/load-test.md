# Bounded local k6 run

Read before preparing or executing a load test. The bundled template is a GET-only starting point, not a project-specific benchmark.

## Preflight and fixtures

1. Verify Docker points at the local engine: inspect `docker context show` and its endpoint plus relevant `DOCKER_HOST`/`DOCKER_CONTEXT` overrides without printing secrets. A remote engine or SSH/TCP context fails this preflight. Resolve published loopback ports to the intended local containers. Review local nginx upstreams, backend database/Redis/storage settings and redirects for remote targets.
2. Use a distinct disposable compose project and disposable data volumes when setup is needed. Exclude cloudflared from startup. Replace SMTP/SMS/payment and other outbound integrations with fakes or disable delivery. Do not run an unreviewed production compose or `down -v` against an existing project. Keep setup/cleanup scoped to resources created for this run.
3. Use deploy-like entrypoints without `--reload`, with explicit CPU/RAM limits matching the intended host budget; record the differences. Cap the generator too and account for competition if it shares the host. Test through local nginx when proxy/cache behavior is part of the conclusion.
4. Seed representative history and at least one correctly scoped test actor per Site. Create accounts through the project's safe local fixtures; never extract real credentials from env files or a user database. Store the adapted config containing local dummy credentials in an ignored mode-0600 file. Redact it in the report.
5. Define at most a few main journeys with representative response assertions, a realistic read mix and positive permissions. The supplied script uses Bearer auth; adapt `setup()` from the repository's auth contract if it uses cookies or another token shape, preserving one login per actor and redirect restrictions.

## Configure the template

Copy `assets/journeys.js` and `assets/config.example.json` to the ignored run directory. Replace route placeholders, local account bodies, Site IDs, `login.path` and `tokenField` from the actual app. Every journey step is a relative GET path; only `setup()` performs login POSTs. Optional `jsonKey` asserts a top-level JSON key so a login/error HTML page returning 200 is not a false pass. Add a narrow project-specific assertion when a key alone is inadequate.

The script rotates actors across VUs and iterations, so a low-concurrency run can still visit multiple Sites. This is sampled coverage, not a guarantee that every actor/journey combination ran; record observed coverage and use a separate small correctness matrix when that guarantee matters.

`baseArrivalRate` is journeys started per second. Derive it explicitly: for example, an assumed 50 active users completing one journey every five seconds gives 10 starts/s; 10× headroom gives 100 starts/s. This is an assumption to disclose, not evidence that each VU equals a person. HTTP requests/s also depends on calls per journey. The script uses constant-arrival-rate scenarios, not a closed user loop, with sequential 1×, up-to-3× and target phases.

Defaults are HTTP-request p95 < 500 ms (`p95Milliseconds`), complete-journey p95 < 2,000 ms (`journeyP95Milliseconds`), HTTP/journey errors < 1%, no dropped iterations, 60-second phases and a hard generator VU cap. A journey includes its sequential GET steps and response checks, so choose its objective separately from the per-request objective. `journeyP95Milliseconds` defaults to 2,000 when omitted and accepts 1–60,000; record or adjust both latency objectives to the user's actual requirement. Pre-allocated/max VUs provision the generator; they are not the business concurrency target. The script limits phase duration, actor/step counts and timeouts; review bounds again after any adaptation.

The full test must fit inside each token's actual lifetime, including setup and phase gaps. Set `tokenTtlSeconds` from the app's settings; the template also rejects a shorter advertised `expires_in`. A token-expiry failure is not a server capacity result. A separate login-capacity test, if needed, requires its own conservative auth workload rather than logging in during every journey.

## Run and observe

Choose and record a pinned installed/available k6 Docker image tag or digest; do not silently pull a different tool version between before/after runs. The following shell variables refer only to this run's files:

```bash
audit_run_dir=/absolute/path/to/ignored/run
k6_image=grafana/k6:REPLACE_WITH_RECORDED_VERSION
docker run --rm --network host --cpus=1 --memory=512m \
  --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$audit_run_dir,dst=/work" \
  -e CONFIG_PATH=/work/config.private.json \
  -e SUMMARY_PATH=/work/summary.json \
  -e LOCAL_TEST_CONFIRMED=yes \
  "$k6_image" run /work/journeys.js
```

This uses Docker Engine's Linux host networking so loopback reaches host-published local ports. If that networking mode is unavailable, adapt to an isolated local Docker network and explicitly validate the service-name allowlist before changing the template's loopback guard. Do not replace the guard with unrestricted URLs.

First use a copied config with a low `baseArrivalRate`, `headroomMultiplier: 1` and `phaseSeconds: 10` for the smoke check. Then run the planned rates with the final config. Preserve each summary under a unique name. Keep the config, stdin and logs out of shell tracing; do not put credentials in command arguments.

Alongside k6, record scoped `docker stats`, API error/pool-wait/slow-route observations, Postgres active connections/waits/top queries and Celery queue age/depth. Use read-only introspection; enable extra instrumentation only on the disposable stack through a throwaway override and document it. Do not reset shared counters or flush Redis. Exact compose service names and DB access commands must be derived locally.

Threshold failure is an unsuccessful test (k6 normally exits 99); preserve the actual exit status rather than losing it to a shell pipeline. The summary's threshold objects identify failures. `dropped_iterations > 0` means the offered load was not fully generated: distinguish a cap/resource-limited generator from server latency consuming the VU budget. Escalate only while both the generator and the server remain inside the recorded guards.

## Interpret and reproduce

For each scenario record offered/achieved journey rate, HTTP throughput, p50/p95/p99, request/journey errors, dropped iterations and resource peaks. `summaryTrendStats` explicitly requests `p(50)`, `p(95)` and `p(99)` for trend values. Per-scenario thresholds create phase-tagged `http_req_duration` and `journey_duration` distributions in the JSON summary, with separate request and journey latency objectives. Fail-fast thresholds can end the run before headroom; mark later phases untested, not failed or passed.

Compare before/after with the same dataset, actor permissions, config/tool version, build/proxy path, resource limits, cache state and duration. A short local read-only run does not prove production capacity, write-race behavior, seasonal growth, external integrations or the Cloudflare hop. State those limits and propose the next bounded test. Record fixture and override cleanup; preserve ignored evidence until review.

## k6 references

- [Test lifecycle/setup](https://grafana.com/docs/k6/latest/using-k6/test-lifecycle/), [open and closed models](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/open-vs-closed/), [constant arrival rate](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/constant-arrival-rate/)
- [Thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/), [custom summary](https://grafana.com/docs/k6/latest/results-output/end-of-test/custom-summary/), [Docker networking](https://docs.docker.com/engine/network/drivers/host/)
