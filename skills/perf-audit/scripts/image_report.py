#!/usr/bin/env python3
"""List heavy images with format and pixel size; flag SVGs that embed bitmaps. No dependencies.

Run from the front-end project root:
    python3 image_report.py [--dirs DIR ...] [--min-kb 100] [--skip-unused unused.json]

--skip-unused takes the JSON written by unused_assets.py --json and leaves out its UNUSED files,
so the list holds only images the app may really load.
"""
import argparse
import json
import os
import re
import struct

SKIP_DIRS = {'node_modules', 'dist', 'build', '.output', '.nuxt', '.next', '.git', '_to_delete'}
DEFAULT_DIRS = ['public', 'static', 'src/assets', 'assets', 'resources/images', 'resources/assets']
RASTER = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.avif', '.bmp')


def dims(path):
    """Pixel size from the file header, or None. Supports PNG, GIF, JPEG, WebP."""
    with open(path, 'rb') as f:
        head = f.read(32)
        if head[:8] == b'\x89PNG\r\n\x1a\n':
            return struct.unpack('>II', head[16:24])
        if head[:6] in (b'GIF87a', b'GIF89a'):
            return struct.unpack('<HH', head[6:10])
        if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
            kind = head[12:16]
            if kind == b'VP8X':
                w = int.from_bytes(head[24:27], 'little') + 1
                f.seek(27)
                h = int.from_bytes(f.read(3), 'little') + 1
                return w, h
            if kind == b'VP8L':
                b = head[21:25]
                return 1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
            if kind == b'VP8 ':
                f.seek(26)
                w, h = struct.unpack('<HH', f.read(4))
                return w & 0x3FFF, h & 0x3FFF
        if head[:2] == b'\xff\xd8':
            f.seek(2)
            while True:
                marker = f.read(2)
                if len(marker) < 2 or marker[0] != 0xFF:
                    return None
                if marker[1] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    f.read(3)
                    h, w = struct.unpack('>HH', f.read(4))
                    return w, h
                seg = f.read(2)
                if len(seg) < 2:
                    return None
                f.seek(struct.unpack('>H', seg)[0] - 2, 1)
    return None


def has_alpha_png(path):
    with open(path, 'rb') as f:
        head = f.read(26)
    return len(head) >= 26 and head[25] in (4, 6)  # colour type gray+alpha or RGBA


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dirs', nargs='*')
    ap.add_argument('--min-kb', type=float, default=100)
    ap.add_argument('--skip-unused')
    a = ap.parse_args()
    skip = set()
    if a.skip_unused:
        skip = {e['path'] for e in json.load(open(a.skip_unused)).get('unused', [])}

    rows, svgs = [], []
    for d in [d for d in (a.dirs or DEFAULT_DIRS) if os.path.isdir(d)]:
        for root, dirs, files in os.walk(d):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for fn in files:
                p = os.path.normpath(os.path.join(root, fn)).replace(os.sep, '/')
                if p in skip:
                    continue
                low = fn.lower()
                size = os.path.getsize(p)
                if low.endswith('.svg'):
                    txt = open(p, encoding='utf-8', errors='ignore').read()
                    b64 = len(re.findall(r'data:image/(?:png|jpe?g|webp|gif);base64', txt))
                    if size >= a.min_kb * 1024 or b64:
                        svgs.append((size, p, b64))
                elif low.endswith(RASTER) and size >= a.min_kb * 1024:
                    try:
                        wh = dims(p)
                    except (IndexError, OSError, struct.error):
                        wh = None
                    note = 'alpha' if low.endswith('.png') and has_alpha_png(p) else ''
                    rows.append((size, p, f'{wh[0]}x{wh[1]}' if wh else '?', note))

    print(f'== Raster images >= {a.min_kb:.0f} KB: {len(rows)} files, {sum(r[0] for r in rows) / 1024:.0f} KB')
    for s, p, wh, note in sorted(rows, reverse=True):
        print(f'{s / 1024:8.0f} KB  {wh:>11}  {p}' + (f'   [{note}]' if note else ''))
    print(f'\n== SVGs >= {a.min_kb:.0f} KB or embedding bitmaps: {len(svgs)}')
    for s, p, b64 in sorted(svgs, reverse=True):
        print(f'{s / 1024:8.0f} KB  {p}' + (f'   [{b64} embedded bitmap(s)]' if b64 else ''))


if __name__ == '__main__':
    main()
