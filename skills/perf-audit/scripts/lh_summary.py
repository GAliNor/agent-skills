#!/usr/bin/env python3
"""Summarize Lighthouse JSON reports (median over runs) without reading the huge files.

    python3 lh_summary.py run1.json run2.json run3.json [--api 'https?://[^/]+/api/'] [--collapse '/amanahs/[^/]+' ...] [--list]

Prints the median of each metric across the given runs, the worst run, and, with --api, the
API requests fired during the load (last run's network-requests audit), grouped by endpoint:
UUIDs and numeric ids collapse to {id}, and each --collapse regex collapses project-specific
ids (slugs). Repeated endpoints are the N+1 / fan-out pattern. --list prints every request too.
Lighthouse navigation mode cannot measure INP: TBT is the lab stand-in for it.
"""
import argparse
import json
import re
import signal
import statistics

signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # piping into head must not crash

METRICS = [
    ('Performance score', lambda r: r['categories']['performance']['score'] * 100, '{:.0f}'),
    ('FCP (ms)', lambda r: r['audits']['first-contentful-paint']['numericValue'], '{:.0f}'),
    ('LCP (ms)', lambda r: r['audits']['largest-contentful-paint']['numericValue'], '{:.0f}'),
    ('TBT (ms)', lambda r: r['audits']['total-blocking-time']['numericValue'], '{:.0f}'),
    ('CLS', lambda r: r['audits']['cumulative-layout-shift']['numericValue'], '{:.3f}'),
    ('Speed Index (ms)', lambda r: r['audits']['speed-index']['numericValue'], '{:.0f}'),
    ('Transfer (KB)', lambda r: r['audits']['total-byte-weight']['numericValue'] / 1024, '{:.0f}'),
    ('Requests', lambda r: len(r['audits']['network-requests']['details']['items']), '{:.0f}'),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('reports', nargs='+')
    ap.add_argument('--api', help='regex matching API request URLs')
    ap.add_argument('--collapse', nargs='*', default=[], help='extra regexes whose match becomes {id}')
    ap.add_argument('--list', action='store_true', help='also list every API request in start order')
    a = ap.parse_args()
    runs = [json.load(open(p)) for p in a.reports]
    final = {r.get('finalDisplayedUrl') or r.get('finalUrl') for r in runs}
    print(f'runs: {len(runs)}   final URL: {", ".join(sorted(final))}')
    if any(re.search(r'/(login|auth|realms|signin|sign-in)\b', u or '') for u in final):
        print('WARNING: the run ended on a sign-in page; these numbers describe the login screen, not the app.')
    print(f'{"metric":<20}{"median":>10}{"min":>10}{"max":>10}')
    for name, get, fmt in METRICS:
        try:
            vals = [get(r) for r in runs]
        except (KeyError, TypeError):
            print(f'{name:<20}{"n/a":>10}')
            continue
        print(f'{name:<20}' + ''.join(f'{fmt.format(v):>10}' for v in (statistics.median(vals), min(vals), max(vals))))
    if a.api:
        rx = re.compile(a.api)
        items = [i for i in runs[-1]['audits']['network-requests']['details']['items'] if rx.search(i.get('url', ''))]
        pre = [i for i in items if i.get('resourceType') == 'Preflight']
        calls = [i for i in items if i.get('resourceType') != 'Preflight']
        print(f'\nAPI requests on load (last run): {len(calls)} calls + {len(pre)} CORS preflights')
        groups = {}
        for i in calls:
            u = re.sub(r'\?.*', '', rx.split(i['url'], 1)[-1])
            u = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', '{id}', u)
            u = re.sub(r'/\d+(?=/|$)', '/{id}', u)
            for c in a.collapse:
                u = re.sub(c, lambda m: re.sub(r'[^/]+$', '{id}', m.group(0)), u)
            g = groups.setdefault(u, [0, 0, 1e9, 0])
            start = i.get('networkRequestTime', 0)
            g[0] += 1
            g[1] += i.get('transferSize', 0)
            g[2] = min(g[2], start)
            g[3] = max(g[3], i.get('networkEndTime', 0))
        print(f'{"calls":>5} {"KB":>7} {"first":>7} {"last end":>9}  endpoint')
        for u, (n, b, first, last) in sorted(groups.items(), key=lambda kv: (-kv[1][0], kv[1][2])):
            print(f'{n:>5} {b / 1024:7.1f} {first:6.0f}ms {last:7.0f}ms  {u}')
        if a.list:
            for i in sorted(calls, key=lambda i: i.get('networkRequestTime', 0)):
                start, end = i.get('networkRequestTime', 0), i.get('networkEndTime', 0)
                print(f'{start:8.0f} ms  {end - start:6.0f} ms  {i.get("transferSize", 0) / 1024:7.1f} KB  {i["url"]}')


if __name__ == '__main__':
    main()
