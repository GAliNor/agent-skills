import http from 'k6/http';
import { check, fail } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const config = JSON.parse(open(__ENV.CONFIG_PATH || '/work/config.private.json'));

function requireCondition(condition, message) {
  if (!condition) throw new Error(message);
}

function boundedInteger(value, minimum, maximum, label) {
  requireCondition(Number.isInteger(value) && value >= minimum && value <= maximum,
    `${label} must be an integer between ${minimum} and ${maximum}`);
  return value;
}

function requirePath(path) {
  requireCondition(typeof path === 'string' && /^\/(?!\/)/.test(path)
    && !/[\\\r\n]/.test(path) && !path.includes('REPLACE_'),
  'Use a configured relative local path without redirects or placeholders');
}

requireCondition(__ENV.LOCAL_TEST_CONFIRMED === 'yes', 'Complete the local-stack preflight first');
requireCondition(typeof config.baseUrl === 'string'
  && /^https?:\/\/(127\.0\.0\.1|localhost|\[::1\]):([0-9]{1,5})$/.test(config.baseUrl),
'baseUrl must be an explicit loopback origin with a port');
const port = Number(config.baseUrl.match(/:([0-9]+)$/)[1]);
requireCondition(port >= 1 && port <= 65535, 'Invalid loopback port');
const baseRate = boundedInteger(config.baseArrivalRate, 1, 100, 'baseArrivalRate');
const headroom = boundedInteger(config.headroomMultiplier, 1, 20, 'headroomMultiplier');
const phaseSeconds = boundedInteger(config.phaseSeconds, 10, 120, 'phaseSeconds');
const maxVUs = boundedInteger(config.maxVUs, 1, 1000, 'maxVUs');
const preVUs = boundedInteger(config.preAllocatedVUs, 1, maxVUs, 'preAllocatedVUs');
const p95 = boundedInteger(config.p95Milliseconds, 1, 10000, 'p95Milliseconds');
const journeyP95 = boundedInteger(config.journeyP95Milliseconds ?? 2000,
  1, 60000, 'journeyP95Milliseconds');
requireCondition(Array.isArray(config.accounts) && config.accounts.length >= 1
  && config.accounts.length <= 50, 'Provide 1–50 seeded local accounts');
requireCondition(Array.isArray(config.journeys) && config.journeys.length >= 1
  && config.journeys.length <= 20, 'Provide 1–20 GET journeys');
requireCondition(config.login && ['json', 'form'].includes(config.login.encoding)
  && typeof config.login.tokenField === 'string' && config.login.tokenField.length > 0,
'Configure the local login encoding and JSON tokenField');
requirePath(config.login.path);
requireCondition(!JSON.stringify(config.accounts).includes('REPLACE_'), 'Replace account placeholders');
for (const account of config.accounts) {
  requireCondition(typeof account.siteId === 'string' && account.siteId.length > 0
    && account.body && typeof account.body === 'object' && !Array.isArray(account.body),
  'Each local actor needs siteId and a login body');
}
for (const journey of config.journeys) {
  requireCondition(typeof journey.name === 'string' && /^[a-z0-9-]{1,64}$/.test(journey.name),
    'Use a short static journey name for metric tags');
  boundedInteger(journey.weight, 1, 100, 'journey weight');
  requireCondition(Array.isArray(journey.steps) && journey.steps.length >= 1
    && journey.steps.length <= 10, 'Each journey needs 1–10 GET steps');
  for (const step of journey.steps) {
    requirePath(step.path);
    boundedInteger(step.status, 200, 299, 'expected GET status');
    requireCondition(step.jsonKey === undefined || typeof step.jsonKey === 'string',
      'jsonKey must be a top-level response key');
  }
}

const multipliers = [...new Set([1, Math.min(3, headroom), headroom])];
const plannedSeconds = multipliers.length * (phaseSeconds + 10);
const tokenTtl = boundedInteger(config.tokenTtlSeconds, 1, 86400, 'tokenTtlSeconds');
requireCondition(tokenTtl > plannedSeconds + 120, 'Token lifetime does not cover setup and phases');
const scenarios = {};
const thresholds = {
  dropped_iterations: [{ threshold: 'count==0', abortOnFail: true, delayAbortEval: '15s' }],
};
for (let i = 0; i < multipliers.length; i += 1) {
  const multiplier = multipliers[i];
  const name = `load_${multiplier}x`;
  scenarios[name] = {
    executor: 'constant-arrival-rate', exec: 'journey', rate: baseRate * multiplier,
    timeUnit: '1s', duration: `${phaseSeconds}s`, startTime: `${i * (phaseSeconds + 10)}s`,
    preAllocatedVUs: Math.min(preVUs * multiplier, maxVUs), maxVUs,
    gracefulStop: '5s', tags: { load: `${multiplier}x` },
  };
  thresholds[`http_req_duration{scenario:${name}}`] = [
    { threshold: `p(95)<${p95}`, abortOnFail: true, delayAbortEval: '15s' },
  ];
  thresholds[`http_req_failed{scenario:${name}}`] = [
    { threshold: 'rate<0.01', abortOnFail: true, delayAbortEval: '15s' },
  ];
  thresholds[`journey_failed{scenario:${name}}`] = [
    { threshold: 'rate<0.01', abortOnFail: true, delayAbortEval: '15s' },
  ];
  thresholds[`journey_duration{scenario:${name}}`] = [
    { threshold: `p(95)<${journeyP95}`, abortOnFail: true, delayAbortEval: '15s' },
  ];
}

export const options = {
  scenarios, thresholds, setupTimeout: '60s', maxRedirects: 0,
  summaryTrendStats: ['avg', 'min', 'p(50)', 'p(95)', 'p(99)', 'max'],
};
const journeyFailed = new Rate('journey_failed');
const journeyDuration = new Trend('journey_duration', true);

export function setup() {
  return config.accounts.map((account) => {
    const isJson = config.login.encoding === 'json';
    const response = http.post(config.baseUrl + config.login.path,
      isJson ? JSON.stringify(account.body) : account.body,
      { redirects: 0, timeout: '5s', tags: { name: 'local-fixture-login' },
        headers: isJson ? { 'Content-Type': 'application/json' } : {} });
    if (response.status !== 200) fail('Local fixture login failed; stop without retrying');
    let body;
    try { body = response.json(); } catch (_) { fail('Login did not return JSON'); }
    const token = config.login.tokenField.split('.').reduce((value, key) => value?.[key], body);
    if (typeof token !== 'string' || !token) fail('Login JSON is missing a Bearer token');
    if (typeof body.expires_in === 'number' && body.expires_in <= plannedSeconds + 120) {
      fail('Advertised token lifetime is shorter than the planned run');
    }
    return { siteId: account.siteId, token };
  });
}

export function journey(actors) {
  const actor = actors[(__VU + __ITER - 1) % actors.length];
  const totalWeight = config.journeys.reduce((sum, item) => sum + item.weight, 0);
  let selection = Math.random() * totalWeight;
  const selected = config.journeys.find((item) => (selection -= item.weight) < 0)
    || config.journeys[config.journeys.length - 1];
  const startedAt = Date.now();
  let isFailed = false;
  for (let i = 0; i < selected.steps.length; i += 1) {
    const step = selected.steps[i];
    const path = step.path.replaceAll('{siteId}', encodeURIComponent(actor.siteId));
    const response = http.get(config.baseUrl + path, {
      redirects: 0, timeout: '5s', headers: { Authorization: `Bearer ${actor.token}` },
      tags: { name: `${selected.name}:${i + 1}` },
    });
    let isValid = response.status === step.status;
    if (isValid && step.jsonKey !== undefined) {
      try {
        const body = response.json();
        isValid = body !== null && typeof body === 'object'
          && Object.prototype.hasOwnProperty.call(body, step.jsonKey);
      } catch (_) { isValid = false; }
    }
    check(isValid, { 'expected GET status and response': (value) => value });
    if (!isValid) { isFailed = true; break; }
  }
  journeyFailed.add(isFailed);
  journeyDuration.add(Date.now() - startedAt);
}

export function handleSummary(data) {
  const failed = Object.entries(data.metrics || {}).flatMap(([metric, value]) =>
    Object.entries(value.thresholds || {}).filter(([, result]) => !result.ok)
      .map(([threshold]) => `${metric}: ${threshold}`));
  return {
    [__ENV.SUMMARY_PATH || '/out/summary.json']: JSON.stringify(data, null, 2),
    stdout: JSON.stringify({ failedThresholds: failed, scenarios: Object.keys(scenarios) }) + '\n',
  };
}
