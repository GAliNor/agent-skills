#!/usr/bin/env python3
"""Classify front-end asset files as USED, POSSIBLY USED or UNUSED.

Run from the front-end project root:
    python3 unused_assets.py [--assets DIR ...] [--src PATH ...] [--extra PATH ...] [--json OUT]

USED          the file name (plain or URL-encoded) or its public URL appears in a text file.
POSSIBLY USED matched by an import.meta.glob / require.context pattern, by the static prefix of a
              template string like `/flags/${code}.svg`, or by its stem alone (dynamic name).
UNUSED        no reference found. Still review before moving: backends, DB rows, CMS content and
              e-mails can point at public files too (pass their folders with --extra).
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import quote

ASSET_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.avif', '.ico', '.bmp',
             '.mp4', '.webm', '.mp3', '.ogg', '.wav',
             '.woff', '.woff2', '.ttf', '.otf', '.eot', '.json', '.pdf', '.csv', '.geojson', '.txt',
             '.html')  # stand-alone pages in public/ are assets too; nothing may link to them
TEXT_EXT = ('.js', '.mjs', '.cjs', '.ts', '.mts', '.cts', '.jsx', '.tsx', '.vue', '.svelte', '.astro',
            '.html', '.htm', '.css', '.scss', '.sass', '.less', '.styl', '.json', '.webmanifest',
            '.xml', '.md', '.mdx', '.php', '.twig', '.py', '.jinja', '.j2', '.yml', '.yaml', '.txt',
            '.conf', '.svg')
SKIP_DIRS = {'node_modules', 'dist', 'build', '.output', '.nuxt', '.next', '.svelte-kit', '.vite',
             '.git', 'coverage', '_to_delete', '.turbo', '.cache'}
DEFAULT_ASSET_DIRS = ['public', 'static', 'src/assets', 'assets', 'resources/images',
                      'resources/assets', 'resources/fonts']
DEFAULT_SRC = ['src', 'app', 'pages', 'components', 'layouts', 'resources', 'index.html']
CONFIG_RE = re.compile(r'^(vite|nuxt|next|webpack|webpack\.mix|tailwind|postcss|astro|svelte)'
                       r'\.config\.(js|mjs|cjs|ts|mts)$|^webpack\.mix\.js$')


def walk(path):
    if os.path.isfile(path):
        yield path
        return
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            yield os.path.join(root, f)


def norm(p):
    return os.path.normpath(p).replace(os.sep, '/')


def glob_to_regex(pattern):
    """Turn a bundler glob ('../flags/**/*.{svg,png}') into a regex over normalized paths."""
    out, i = '', 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith('**/', i):
            out += '(?:.*/)?'
            i += 3
            continue
        if pattern.startswith('**', i):
            out += '.*'
            i += 2
            continue
        if c == '*':
            out += '[^/]*'
        elif c == '?':
            out += '[^/]'
        elif c == '{':
            j = pattern.find('}', i)
            if j == -1:
                out += re.escape(c)
            else:
                out += '(?:' + '|'.join(re.escape(x) for x in pattern[i + 1:j].split(',')) + ')'
                i = j
        else:
            out += re.escape(c)
        i += 1
    return re.compile('^' + out + '$')


GLOB_CALL = re.compile(r'import\.meta\.glob(?:Eager)?\s*(?:<[^>]*>)?\s*\(\s*(\[[^\]]*\]|[\'"`][^\'"`]+[\'"`])')
STR = re.compile(r'[\'"`]([^\'"`]+)[\'"`]')
REQ_CTX = re.compile(r'require\.context\(\s*[\'"`]([^\'"`]+)[\'"`]\s*(?:,\s*(true|false))?\s*(?:,\s*/((?:\\/|[^/])+)/)?')
TEMPLATE = re.compile(r'`([^`$]*?)\$\{')


def dynamic_patterns(path, text, alias_roots):
    """Yield ('glob', regex) and ('prefix', str) patterns that may load assets dynamically."""
    base = os.path.dirname(path)
    for m in GLOB_CALL.finditer(text):
        for g in STR.findall(m.group(1)):
            neg = g.startswith('!')
            g = g.lstrip('!')
            if neg:
                continue
            if g.startswith('/'):
                g = '.' + g  # project-root relative in Vite
                full = norm(g)
            elif g.startswith('@/') and alias_roots:
                full = norm(os.path.join(alias_roots[0], g[2:]))
            else:
                full = norm(os.path.join(base, g))
            yield 'glob', glob_to_regex(full)
    for m in REQ_CTX.finditer(text):
        d = norm(os.path.join(base, m.group(1)))
        recursive = m.group(2) != 'false'
        rx = m.group(3) or r'^\./.*$'
        yield 'ctx', (d, recursive, re.compile(rx.replace('\\/', '/')))
    for m in TEMPLATE.finditer(text):
        lit = m.group(1)
        if '/' not in lit or '://' in lit or re.search(r'[\s<>(){};=]', lit):
            continue
        prefix = '/' + lit[:lit.rfind('/') + 1].lstrip('./')
        # Needs a real folder name: '/', '/api/' style prefixes are too wide to mean anything.
        if len(prefix.strip('/')) >= 3 and not re.match(r'^/(api|v\d+)/$', prefix):
            yield 'prefix', prefix


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--assets', nargs='*', help='asset folders to check (default: common ones that exist)')
    ap.add_argument('--src', nargs='*', help='source folders/files to read (default: common ones that exist)')
    ap.add_argument('--extra', nargs='*', default=[], help='more folders that may reference assets '
                    '(backend templates, seeders, e-mail templates, CMS exports)')
    ap.add_argument('--alias-root', default='src', help="folder the '@/' alias points to (default src)")
    ap.add_argument('--json', help='also write the result as JSON to this path')
    a = ap.parse_args()

    asset_dirs = [d for d in (a.assets or DEFAULT_ASSET_DIRS) if os.path.isdir(d)]
    src = [p for p in (a.src or DEFAULT_SRC) if os.path.exists(p)]
    src += [f for f in os.listdir('.') if CONFIG_RE.match(f)]
    # Text files that live among the assets (CSS, manifests, HTML) can reference other assets.
    src += asset_dirs + [p for p in a.extra if os.path.exists(p)]
    if not asset_dirs:
        sys.exit('No asset folder found; pass --assets.')

    texts, patterns, seen = [], [], set()
    alias_roots = [a.alias_root] if os.path.isdir(a.alias_root) else []
    for root in src:
        for p in walk(root):
            if p in seen or not p.lower().endswith(TEXT_EXT):
                continue
            seen.add(p)
            try:
                if os.path.getsize(p) > 5_000_000:
                    continue
                t = open(p, encoding='utf-8', errors='ignore').read()
            except OSError:
                continue
            texts.append((norm(p), t))
            if p.endswith(('.js', '.mjs', '.cjs', '.ts', '.mts', '.jsx', '.tsx', '.vue', '.svelte', '.astro')):
                patterns.extend(dynamic_patterns(p, t, alias_roots))

    used, maybe, unused = [], [], []
    for d in asset_dirs:
        for p in walk(d):
            f = os.path.basename(p)
            if not f.lower().endswith(ASSET_EXT):
                continue
            np_ = norm(p)
            size = os.path.getsize(p)
            stem = os.path.splitext(f)[0]
            needles = {f, quote(f), quote(f, safe='')}
            others = [t for path, t in texts if path != np_]
            if any(n in t for t in others for n in needles):
                used.append((size, np_, 'name'))
                continue
            reason = None
            for kind, pat in patterns:
                if kind == 'glob' and pat.match(np_):
                    reason = 'glob'
                elif kind == 'ctx':
                    cdir, rec, rx = pat
                    if np_.startswith(cdir + '/'):
                        rel = './' + np_[len(cdir) + 1:]
                        if (rec or '/' not in rel[2:]) and rx.search(rel):
                            reason = 'require.context'
                elif kind == 'prefix' and pat in '/' + np_:
                    reason = f'template {pat}'
                if reason:
                    break
            if not reason and len(stem) >= 4 and any(stem in t for t in others):
                reason = 'stem'
            (maybe if reason else unused).append((size, np_, reason or ''))

    def show(title, items):
        print(f'\n== {title}: {len(items)} files, {sum(s for s, _, _ in items) / 1024:.0f} KB')
        for s, p, r in sorted(items, reverse=True):
            print(f'{s / 1024:9.1f} KB  {p}' + (f'   [{r}]' if r else ''))

    print(f'asset dirs: {", ".join(asset_dirs)}\ntext files read: {len(texts)}   dynamic patterns: {len(patterns)}')
    print(f'USED: {len(used)} files, {sum(s for s, _, _ in used) / 1024:.0f} KB')
    show('POSSIBLY USED (dynamic or stem match, check by hand)', maybe)
    show('UNUSED (no reference found)', unused)
    if a.json:
        with open(a.json, 'w') as fh:
            json.dump({k: [{'path': p, 'bytes': s, 'reason': r} for s, p, r in v]
                       for k, v in (('used', used), ('possibly_used', maybe), ('unused', unused))}, fh, indent=1)


if __name__ == '__main__':
    main()
