#!/usr/bin/env python3
"""把一个图片目录拼成带编号的看图板，方便一次性核对每张照片的内容。

用法： python tools/contact_sheet.py <目录名>
输出： .shots/sheet-<目录名>.png
"""
import os
import sys

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, 'docs', 'assets', 'img')
OUT_DIR = os.path.join(ROOT, '.shots')

CELL_W = 360
COLS = 4
PAD = 8
LABEL_H = 26


def main():
    name = sys.argv[1]
    folder = os.path.join(IMG_DIR, name)
    files = sorted(f for f in os.listdir(folder) if f.endswith('.webp') and '-card' not in f)
    if not files:
        print('没有图片')
        return

    cells = []
    for index, file in enumerate(files):
        with Image.open(os.path.join(folder, file)) as image:
            image = image.convert('RGB')
            ratio = CELL_W / image.width
            thumb = image.resize((CELL_W, max(1, int(image.height * ratio))), Image.LANCZOS)
        cells.append((index, file, thumb))

    row_heights = []
    for row in range((len(cells) + COLS - 1) // COLS):
        chunk = cells[row * COLS:(row + 1) * COLS]
        row_heights.append(max(cell[2].height for cell in chunk))

    width = COLS * (CELL_W + PAD) + PAD
    height = sum(h + LABEL_H + PAD for h in row_heights) + PAD
    sheet = Image.new('RGB', (width, height), (245, 247, 251))
    draw = ImageDraw.Draw(sheet)

    y = PAD
    for row in range(len(row_heights)):
        for col in range(COLS):
            position = row * COLS + col
            if position >= len(cells):
                break
            index, file, thumb = cells[position]
            x = PAD + col * (CELL_W + PAD)
            draw.rectangle([x, y, x + CELL_W, y + thumb.height], fill=(255, 255, 255))
            sheet.paste(thumb, (x, y))
            label = '#%d' % index
            draw.rectangle([x, y + thumb.height, x + CELL_W, y + thumb.height + LABEL_H],
                           fill=(20, 40, 80))
            draw.text((x + 6, y + thumb.height + 6), label, fill=(255, 255, 255))
        y += row_heights[row] + LABEL_H + PAD

    os.makedirs(OUT_DIR, exist_ok=True)
    target = os.path.join(OUT_DIR, 'sheet-%s.png' % name)
    sheet.save(target)
    print('%s  %d 张  ->  %s' % (name, len(files), target))
    for index, file, _ in cells:
        print('  #%d %s' % (index, file))


if __name__ == '__main__':
    main()
