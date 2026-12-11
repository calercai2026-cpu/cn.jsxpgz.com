#!/usr/bin/env python3
"""把指定目录下尚未被站点引用的图片拼成编号看图板，用于确认口径后再决定是否补图。

用法： python tools/rest_sheet.py <目录名>
输出： .shots/rest-<目录名>.png
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONT = os.path.join(ROOT, 'src', 'content')
IMG_DIR = os.path.join(ROOT, 'docs', 'assets', 'img')
OUT_DIR = os.path.join(ROOT, '.shots')

CELL_W = 700
COLS = 3
PAD = 10
LABEL_H = 30


def referenced():
    found = set()

    def walk(node):
        if isinstance(node, str):
            if 'assets/img/' in node:
                found.add(node)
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
    return found


import json  # noqa: E402  （放在后面仅为可读性）


def main():
    name = sys.argv[1]
    used = referenced()
    folder = os.path.join(IMG_DIR, name)
    files = sorted(f for f in os.listdir(folder)
                   if f.endswith('.webp') and '-card' not in f)
    rest = [f for f in files if 'assets/img/%s/%s' % (name, f) not in used]
    if not rest:
        print('没有未引用图片')
        return

    cells = []
    for index, file in enumerate(rest):
        with Image.open(os.path.join(folder, file)) as image:
            image = image.convert('RGB')
            ratio = CELL_W / image.width
            thumb = image.resize((CELL_W, max(1, int(image.height * ratio))), Image.LANCZOS)
        cells.append((index, file, thumb))

    rows = (len(cells) + COLS - 1) // COLS
    row_heights = []
    for row in range(rows):
        line = cells[row * COLS:(row + 1) * COLS]
        row_heights.append(max(c[2].height for c in line))

    width = COLS * (CELL_W + PAD) + PAD
    height = sum(h + LABEL_H + PAD for h in row_heights) + PAD
    sheet = Image.new('RGB', (width, height), (245, 247, 251))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 18)
    except OSError:
        font = ImageFont.load_default()

    y = PAD
    for row, row_h in enumerate(row_heights):
        for col in range(COLS):
            position = row * COLS + col
            if position >= len(cells):
                break
            index, file, thumb = cells[position]
            x = PAD + col * (CELL_W + PAD)
            draw.rectangle([x, y, x + CELL_W, y + thumb.height], fill=(255, 255, 255))
            sheet.paste(thumb, (x, y))
            draw.rectangle([x, y + thumb.height, x + CELL_W,
                            y + thumb.height + LABEL_H], fill=(20, 40, 80))
            draw.text((x + 8, y + thumb.height + 6), file.replace(name + '/', ''),
                      fill=(255, 255, 255), font=font)
        y += row_h + LABEL_H + PAD

    os.makedirs(OUT_DIR, exist_ok=True)
    target = os.path.join(OUT_DIR, 'rest-%s.png' % name)
    sheet.save(target)
    print('%s 未引用 %d 张 -> %s' % (name, len(rest), target))
    for index, file, _ in cells:
        print('  %s' % file)


if __name__ == '__main__':
    main()
