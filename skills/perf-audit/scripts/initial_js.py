#!/usr/bin/env python3
"""Measure what a built front-end loads on first view, and list the biggest chunks.

    python3 initial_js.py --dist dist [--top 20]

Initial set = the entry HTML's <script src>, <link rel=modulepreload> and <link rel=stylesheet>,
plus, when a Vite manifest exists (build.manifest: true -> dist/.vite/manifest.json), the static
`imports` of each entry, followed recursively. Lazy chunks (dynamic imports) are not counted.
Sizes are raw and gzip -9 (close to what a server sends; Brotli is ~15-20% smaller).
"""
import argparse
import gzip
import json
import os
import re

TAG = re.compile(r'<(script|link)\b[^>]*>', re.I)
ATTR = re.compile(r'([a-zA-Z-]+)\s*=\s*["\']([^"\']*)["\']')


def gz(path):
    with open(path, 'rb') as f:
        return len(gzip.compress(f.read(), 9))


def resolve(dist, url):
    if url.startswith(('http://', 'https://', '//', 'data:')):
        return None
    p = os.path.join(dist, url.split('?')[0].lstrip('/'))
    return p if os.path.isfile(p) else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dist', default='dist')
    ap.add_argument('--html', help='entry HTML (default <dist>/index.html)')
    ap.add_argument('--top', type=int, default=20)
    a = ap.parse_args()
    html = a.html or os.path.join(a.dist, 'index.html')

    initial, external = {}, []
    if os.path.isfile(html):
        for m in TAG.finditer(open(html, encoding='utf-8', errors='ignore').read()):
            attrs = {k.lower(): v for k, v in ATTR.findall(m.group(0))}
            url = attrs.get('src') if m.group(1).lower() == 'script' else attrs.get('href')
            rel = attrs.get('rel', '').lower()
            if not url or (m.group(1).lower() == 'link' and rel not in ('modulepreload', 'stylesheet', 'preload')):
                continue
            p = resolve(a.dist, url)
            if p:
                initial[os.path.normpath(p)] = 'html'
            elif url.startswith(('http', '//')):
                external.append(url)
    manifest = os.path.join(a.dist, '.vite', 'manifest.json')
    if os.path.isfile(manifest):
        man = json.load(open(manifest))
        visited = set()

        def follow(key):
            if key in visited:
                return
            visited.add(key)
            e = man.get(key, {})
            for f in [e.get('file')] + e.get('css', []):
                if f and os.path.isfile(os.path.join(a.dist, f)):
                    initial.setdefault(os.path.normpath(os.path.join(a.dist, f)), 'manifest')
            for k in e.get('imports', []):
                follow(k)
        for k, e in man.items():
            if e.get('isEntry'):
                follow(k)
    if not initial:
        print(f'No entry found ({html} missing and no Vite manifest). For Next.js read '
              '.next/build-manifest.json; for Laravel read public/build/manifest.json entries by hand.')

    def table(title, paths, mark=False):
        rows = sorted(((os.path.getsize(p), gz(p), p) for p in paths), reverse=True)
        print(f'\n== {title}')
        for raw, z, p in rows:
            star = '* ' if mark and os.path.normpath(p) in initial else '  '
            print(f'{raw / 1024:9.1f} KB {z / 1024:8.1f} KB gz {star}{os.path.relpath(p, a.dist)}')
        return rows

    rows = table('Initial load (entry HTML + static imports)', initial)
    js = [(r, z) for r, z, p in rows if p.endswith(('.js', '.mjs'))]
    css = [(r, z) for r, z, p in rows if p.endswith('.css')]
    print(f'\nInitial JS : {sum(r for r, _ in js) / 1024:.0f} KB raw, {sum(z for _, z in js) / 1024:.0f} KB gzip, {len(js)} files')
    print(f'Initial CSS: {sum(r for r, _ in css) / 1024:.0f} KB raw, {sum(z for _, z in css) / 1024:.0f} KB gzip, {len(css)} files')
    if external:
        print('External scripts/styles in entry HTML:\n  ' + '\n  '.join(external))

    all_chunks = [os.path.join(r, f) for r, _, fs in os.walk(a.dist) for f in fs
                  if f.endswith(('.js', '.mjs', '.css')) and not f.endswith('.map')]
    tot_raw = sum(os.path.getsize(p) for p in all_chunks)
    print(f'\nAll JS+CSS : {len(all_chunks)} files, {tot_raw / 1024:.0f} KB raw')
    big = sorted(all_chunks, key=os.path.getsize, reverse=True)[:a.top]
    table(f'Top {len(big)} chunks (* = initial)', big, mark=True)


if __name__ == '__main__':
    main()
