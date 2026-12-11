#!/usr/bin/env python3
"""清理内容里的图集：去掉缺图、网页截图碎片和二维码。

素材库里混着三类不该出现在产品图集中的东西：
  * 旧站网页头部的截图碎片（234x77 之类）
  * 400x400 的联系二维码
  * 源目录里根本没有的编号（改名后留下的空引用）

这里统一剔除，并把二维码挑出来留给联系页使用。
"""
import json
import os
import sys

from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
CONTENT = os.path.join(ROOT, 'src', 'content')

MIN_WIDTH = 700
MIN_RATIO = 0.55
MAX_RATIO = 2.10
MAX_SIDE = 2000


def measure(path):
    full = os.path.join(DOCS, path)
    if not os.path.exists(full):
        return None
    try:
        with Image.open(full) as image:
            return image.size
    except Exception:
        return None


def usable(path):
    size = measure(path)
    if not size:
        return False
    width, height = size
    if width < MIN_WIDTH or height < MIN_WIDTH * 0.5:
        return False
    ratio = width / float(height)
    if ratio < MIN_RATIO or ratio > MAX_RATIO:
        return False
    if max(width, height) > MAX_SIDE:
        return False
    return True


def is_qr(path):
    size = measure(path)
    return bool(size) and size[0] == size[1] and size[0] <= 600


qr_found = []
dropped = []

for name in ('cases', 'products', 'news'):
    path = os.path.join(CONTENT, name + '.json')
    data = json.load(open(path, encoding='utf-8'))
    for row in data['items']:
        gallery = row.get('gallery')
        if not gallery:
            continue
        kept = []
        for item in gallery:
            key = item[0] if isinstance(item, (list, tuple)) else item
            if is_qr(key):
                qr_found.append(key)
                dropped.append((row['slug'], key, '二维码'))
                continue
            if not usable(key):
                dropped.append((row['slug'], key, '缺图或尺寸不合格'))
                continue
            kept.append(item)
        row['gallery'] = kept
    with open(path, 'w', encoding='utf-8', newline='\n') as handle:
        json.dump(data, handle, ensure_ascii=False, indent=1)
        handle.write('\n')

print('== 从图集里剔除的条目 ==')
for slug, key, reason in dropped:
    print('  %-28s %-70s %s' % (slug, key, reason))
if not dropped:
    print('  （无）')

# 选一张二维码给联系页用
qr_best = None
for key in qr_found:
    size = measure(key)
    if size and (qr_best is None or size[0] > measure(qr_best)[0]):
        qr_best = key
print('\n二维码候选：', len(qr_found))
if qr_best:
    print('联系页选用：', qr_best, measure(qr_best))
    with open(os.path.join(CONTENT, 'site.json'), encoding='utf-8') as handle:
        site = json.load(handle)
    site.setdefault('contact', {})['qr_image'] = qr_best
    with open(os.path.join(CONTENT, 'site.json'), 'w', encoding='utf-8', newline='\n') as handle:
        json.dump(site, handle, ensure_ascii=False, indent=1)
        handle.write('\n')
