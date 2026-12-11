#!/usr/bin/env python3
"""把站点实际引用的图片按内容哈希去重，拼成编号看图板。

用途：alt 必须与照片内容一致，同一张照片在多个物料目录下是同一文件，
先按哈希合并，才能对每个"独立画面"只写一次准确描述。

用法： python tools/unique_sheet.py
输出： .shots/unique-sheet-<part>.png 、 .shots/unique-map.json
"""
import hashlib
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONT = os.path.join(ROOT, 'src', 'content')
DOCS = os.path.join(ROOT, 'docs')
OUT = os.path.join(ROOT, '.shots')

CELL_W = 620
COLS = 3
PAD = 10
LABEL_H = 30
PER_SHEET = 12


def collect_refs():
    refs = []

    def walk(node):
        if isinstance(node, str):
            if 'assets/img/' in node:
                refs.append(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for name in ('site.json', 'cases.json', 'products.json', 'pages.json', 'news.json'):
        path = os.path.join(CONT, name)
        if os.path.exists(path):
            walk(json.load(open(path, encoding='utf-8')))
    return sorted(set(refs))


def main():
    refs = collect_refs()
    groups = {}
    for ref in refs:
        full = os.path.join(DOCS, ref.replace('/', os.sep))
        if not os.path.exists(full):
            print('缺少文件:', ref)
            continue
        digest = hashlib.md5(open(full, 'rb').read()).hexdigest()
        groups.setdefault(digest, []).append(ref)

    keys = sorted(groups, key=lambda d: groups[d][0])
    mapping = {}
    for index, digest in enumerate(keys):
        mapping[str(index)] = groups[digest]

    os.makedirs(OUT, exist_ok=True)
    json.dump(mapping, open(os.path.join(OUT, 'unique-map.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    try:
        font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 17)
    except OSError:
        font = ImageFont.load_default()

    for part in range((len(keys) + PER_SHEET - 1) // PER_SHEET):
        chunk = keys[part * PER_SHEET:(part + 1) * PER_SHEET]
        cells = []
        for digest in chunk:
            index = keys.index(digest)
            full = os.path.join(DOCS, groups[digest][0].replace('/', os.sep))
            with Image.open(full) as image:
                image = image.convert('RGB')
                ratio = CELL_W / image.width
                thumb = image.resize((CELL_W, max(1, int(image.height * ratio))), Image.LANCZOS)
            cells.append((index, thumb))

        row_heights = []
        for row in range((len(cells) + COLS - 1) // COLS):
            line = cells[row * COLS:(row + 1) * COLS]
            row_heights.append(max(c[1].height for c in line))

        width = COLS * (CELL_W + PAD) + PAD
        height = sum(h + LABEL_H + PAD for h in row_heights) + PAD
        sheet = Image.new('RGB', (width, height), (245, 247, 251))
        draw = ImageDraw.Draw(sheet)

        y = PAD
        for row, row_h in enumerate(row_heights):
            for col in range(COLS):
                position = row * COLS + col
                if position >= len(cells):
                    break
                index, thumb = cells[position]
                x = PAD + col * (CELL_W + PAD)
                draw.rectangle([x, y, x + CELL_W, y + thumb.height], fill=(255, 255, 255))
                sheet.paste(thumb, (x, y))
                draw.rectangle([x, y + thumb.height, x + CELL_W,
                                y + thumb.height + LABEL_H], fill=(20, 40, 80))
                draw.text((x + 8, y + thumb.height + 6), 'U%d' % index,
                          fill=(255, 255, 255), font=font)
            y += row_h + LABEL_H + PAD

        target = os.path.join(OUT, 'unique-sheet-%d.png' % part)
        sheet.save(target)
        print('第 %d 页：U%d-U%d -> %s' % (part + 1, part * PER_SHEET,
                                          part * PER_SHEET + len(chunk) - 1, target))

    print('独立画面 %d 个（原引用 %d 张）' % (len(keys), len(refs)))
    for index, digest in enumerate(keys):
        print('U%-3d %s' % (index, ' | '.join(groups[digest])))


if __name__ == '__main__':
    main()
