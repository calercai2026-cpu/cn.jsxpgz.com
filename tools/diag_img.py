#!/usr/bin/env python3
"""Check every image under docs/assets/img: exists, decodes, real pixel size,
and whether the file looks like a valid WebP."""
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, 'docs', 'assets', 'img')

from PIL import Image

bad = []
rows = []
for dirpath, _dirs, names in os.walk(IMG):
    for name in sorted(names):
        full = os.path.join(dirpath, name)
        size = os.path.getsize(full)
        rel = os.path.relpath(full, IMG).replace(os.sep, '/')
        try:
            with Image.open(full) as im:
                im.load()
                w, h = im.size
            fmt = im.format
        except Exception as exc:
            bad.append((rel, size, repr(exc)))
            continue
        rows.append((rel, size, w, h, fmt))

print('total files:', len(rows) + len(bad))
print('undecodable:', len(bad))
for r in bad:
    print('   BAD', r)
small = [r for r in rows if r[2] < 400 or r[3] < 400]
print('\nsmaller than 400px on a side:', len(small))
for r in small[:40]:
    print('   SMALL %-72s %8d B  %dx%d %s' % (r[0], r[1], r[2], r[3], r[4]))

byfmt = {}
for r in rows:
    byfmt[r[4]] = byfmt.get(r[4], 0) + 1
print('\nformats:', byfmt)
tot = sum(r[1] for r in rows)
print('total bytes: %.2f MB' % (tot / 1048576))
