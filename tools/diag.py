#!/usr/bin/env python3
"""One-off diagnostic: verify every <img src> in docs/ resolves to a real file
and report its true pixel size, plus compare against media.json."""
import json
import os
import re
import sys
from urllib.parse import unquote

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')

try:
    from PIL import Image
except ImportError:
    Image = None

IMG_RE = re.compile(r'<img\b[^>]*?\bsrc="([^"]+)"[^>]*>', re.S)
DIM_RE = re.compile(r'\bwidth="(\d+)"\s+height="(\d+)"')

media = json.load(open(os.path.join(ROOT, 'src', 'content', 'media.json'), encoding='utf-8'))

missing = []
wrongsize = []
ok = 0
no_dim = 0
sizes = {}

for dirpath, _dirs, names in os.walk(DOCS):
    for name in names:
        if not name.endswith('.html'):
            continue
        full = os.path.join(dirpath, name)
        html = open(full, encoding='utf-8').read()
        rel_page = os.path.relpath(full, DOCS).replace(os.sep, '/')
        page_dir = os.path.dirname(rel_page)
        for m in IMG_RE.finditer(html):
            src = unquote(m.group(1))
            if src.startswith(('http://', 'https://', '//', 'data:')):
                continue
            target = os.path.normpath(os.path.join(DOCS, page_dir, src))
            if not os.path.exists(target):
                missing.append((rel_page, src))
                continue
            ok += 1
            if Image is not None:
                with Image.open(target) as im:
                    w, h = im.size
                sizes.setdefault((w, h), 0)
                sizes[(w, h)] += 1
            dm = DIM_RE.search(m.group(0))
            if not dm:
                no_dim += 1
            elif Image is not None and (int(dm.group(1)), int(dm.group(2))) != (w, h):
                wrongsize.append((rel_page, src, dm.groups(), (w, h)))

print('img tags resolved:', ok)
print('missing files    :', len(missing))
for row in missing[:15]:
    print('   MISSING', row[0], '->', row[1])
print('no width/height  :', no_dim)
print('wrong w/h        :', len(wrongsize))
for row in wrongsize[:15]:
    print('   WRONGSIZE', row[0], row[1], 'html=', row[2], 'real=', row[3])
if sizes:
    print('\nreal size histogram (top 12):')
    for (w, h), c in sorted(sizes.items(), key=lambda kv: -kv[1])[:12]:
        print('   %dx%d  x%d' % (w, h, c))

# media.json sanity
print('\nmedia.json entries:', len(media))
bad_card = [k for k, v in media.items() if 'card' in v and not os.path.exists(
    os.path.join(DOCS, v['card']))]
print('media card targets missing on disk:', len(bad_card))
for k in bad_card[:8]:
    print('   ', k, '->', media[k]['card'])
