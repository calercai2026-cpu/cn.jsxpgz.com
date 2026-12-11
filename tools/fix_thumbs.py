#!/usr/bin/env python3
"""检查所有内容里引用的图片：是否存在、尺寸是否够用、比例是否正常。

同时把每个案例的第一张合格实拍图写入 thumb 字段。
"""
import json
import os
import sys

from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')

MIN_WIDTH = 700          # 低于这个宽度，列表页与详情页都会发虚
MIN_RATIO = 0.55         # 宽高比下限
MAX_RATIO = 2.10         # 宽高比上限（网页截图碎片、竖条会被排除）
MAX_SIDE = 2000          # 超过这个边长不作为主图

problems = []
usable = {}


def check(path):
    """返回 (是否可用, 宽, 高) 。"""
    full = os.path.join(DOCS, path)
    if not os.path.exists(full):
        return False, 0, 0
    try:
        with Image.open(full) as image:
            width, height = image.size
    except Exception:
        return False, 0, 0
    if width < MIN_WIDTH or height < MIN_WIDTH * 0.5:
        return False, width, height
    ratio = width / float(height)
    if ratio < MIN_RATIO or ratio > MAX_RATIO:
        return False, width, height
    if max(width, height) > MAX_SIDE:
        return False, width, height
    return True, width, height


def gallery_keys(entry):
    if isinstance(entry, (list, tuple)):
        return entry[0]
    return entry


def scan(rows, field):
    for row in rows:
        for item in row.get(field, []):
            key = gallery_keys(item)
            ok, width, height = check(key)
            if not ok:
                problems.append((row.get('slug'), key, width, height))


content = {}
for name in ('cases', 'products', 'news'):
    path = os.path.join(ROOT, 'src', 'content', name + '.json')
    content[name] = json.load(open(path, encoding='utf-8'))
    scan(content[name]['items'], 'gallery')

site = json.load(open(os.path.join(ROOT, 'src', 'content', 'site.json'), encoding='utf-8'))
hero = site.get('hero', {})
for item in hero.get('slides', []):
    ok, width, height = check(item['image'])
    if not ok:
        problems.append(('hero-slide', item['image'], width, height))

print('== 不合格或缺失的图片 ==')
for slug, key, width, height in problems:
    print('  %-28s %-72s %sx%s' % (slug, key, width, height))
if not problems:
    print('  （无）')

# ---- 给每个案例挑一张缩略图
for row in content['cases']['items']:
    candidates = []
    for item in row.get('gallery', []):
        key = gallery_keys(item)
        ok, width, height = check(key)
        if ok:
            candidates.append((key, width))
    if not candidates:
        print('!! %s 没有可用缩略图' % row['slug'])
        continue
    # 取分辨率最高的一张做缩略图
    candidates.sort(key=lambda pair: pair[1])
    row['thumb'] = candidates[-1][0]
    print('thumb  %-28s -> %s' % (row['slug'], row['thumb']))

out = os.path.join(ROOT, 'src', 'content', 'cases.json')
with open(out, 'w', encoding='utf-8', newline='\n') as handle:
    json.dump(content['cases'], handle, ensure_ascii=False, indent=1)
    handle.write('\n')
print('已写入', out)
