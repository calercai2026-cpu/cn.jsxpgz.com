#!/usr/bin/env python3
"""List every CSS class used by the generated pages, with a usage count."""
import collections
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')

counter = collections.Counter()
for dirpath, _dirs, names in os.walk(DOCS):
    for name in names:
        if not name.endswith('.html'):
            continue
        html = open(os.path.join(dirpath, name), encoding='utf-8').read()
        for m in re.finditer(r'class="([^"]+)"', html):
            for key in m.group(1).split():
                counter[key] += 1

for key, count in sorted(counter.items()):
    print('%-26s %d' % (key, count))
print('total classes:', len(counter))
