#!/usr/bin/env python3
"""Produce the site logo and favicon from the master logo.

The master logo is white background with blue artwork. The header sits on a
white bar, so the logo is used as-is there; the footer sits on a dark bar and
needs a white version.

Usage:  python3 tools/make_logo.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'assets', 'img')
MASTER = r'D:\minimax code\image\鑫普 LOGO.png'


def main():
    os.makedirs(OUT, exist_ok=True)
    im = Image.open(MASTER).convert('RGBA')

    # 主 logo：白底蓝字，直接缩放保存
    logo = im.copy()
    logo.thumbnail((660, 150), Image.LANCZOS)
    logo.save(os.path.join(OUT, 'logo.png'), 'PNG', optimize=True)

    # 白色版本：把蓝色像素换成白色，背景透明
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a > 0 and b > 90 and b > r + 30 and b > g + 20:
                px[x, y] = (255, 255, 255, a)
    white = im.copy()
    white.thumbnail((660, 150), Image.LANCZOS)
    white.save(os.path.join(OUT, 'logo-white.png'), 'PNG', optimize=True)

    # favicon：取图标部分并缩到 64px
    icon = im.crop((0, 0, 600, 755)).convert('RGBA')
    icon.thumbnail((64, 64), Image.LANCZOS)
    canvas = Image.new('RGBA', (64, 64), (255, 255, 255, 0))
    canvas.paste(icon, ((64 - icon.width) // 2, (64 - icon.height) // 2), icon)
    canvas.save(os.path.join(OUT, 'favicon.png'), 'PNG', optimize=True)

    for f in ('logo.png', 'logo-white.png', 'favicon.png'):
        p = os.path.join(OUT, f)
        print('  %-18s %d bytes' % (f, os.path.getsize(p)))


if __name__ == '__main__':
    main()
