#!/usr/bin/env python3
"""重建列表缩略图（-card 变体）。

上一版的 -card 变体是在 1600px 主图上直接裁 4:3，体积几乎等于主图，
整站图片因此翻了一倍。这里按最长边 800px 重新生成，
文件名保持不变，内容 JSON 与 media.json 都不用改。

用法： python tools/regen_cards.py
"""
import os
import sys

from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, 'docs', 'assets', 'img')

CARD_MAX = 800
CARD_QUALITY = 78
MIN_SOURCE = 500          # 小于这个尺寸的图不再生成缩略图


def main():
    saved = 0
    count = 0
    total_before = total_after = 0
    for dirpath, _dirs, names in os.walk(IMG_DIR):
        for name in sorted(names):
            if not name.endswith('.webp') or name.endswith('-card.webp'):
                continue
            body = os.path.join(dirpath, name)
            stem = body[:-len('.webp')]
            card = stem + '-card.webp'
            if not os.path.exists(card):
                continue
            with Image.open(body) as image:
                width, height = image.size
                if width < MIN_SOURCE:
                    continue
                image = image.convert('RGB')
                if max(image.size) > CARD_MAX:
                    ratio = CARD_MAX / float(max(image.size))
                    image = image.resize((max(1, int(image.width * ratio)),
                                          max(1, int(image.height * ratio))),
                                         Image.LANCZOS)
                cw, ch = image.size
                target = 4 / 3
                if cw / ch > target:
                    nw = int(ch * target)
                    left = (cw - nw) // 2
                    crop = image.crop((left, 0, left + nw, ch))
                else:
                    nh = int(cw / target)
                    top = (ch - nh) // 2
                    crop = image.crop((0, top, cw, top + nh))
                before = os.path.getsize(card)
                crop.save(card, 'WEBP', quality=CARD_QUALITY, method=6)
            after = os.path.getsize(card)
            total_before += before
            total_after += after
            saved += before - after
            count += 1
    print('重建缩略图 %d 张' % count)
    print('缩略图体积：%.1f MB -> %.1f MB（省下 %.1f MB）'
          % (total_before / 1048576, total_after / 1048576, saved / 1048576))


if __name__ == '__main__':
    main()
