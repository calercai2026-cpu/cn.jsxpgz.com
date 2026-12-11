#!/usr/bin/env python3
"""扫描 docs/assets/img，写出 src/content/media.json。

media.json 记录每张图的路径、像素尺寸与体积，页面模板据此输出
width/height，避免图片加载后页面跳动。

约定：
  * <名字>.webp        主图
  * <名字>-card.webp   列表缩略图
  * 缩略图本身不再派生缩略图，card 字段直接指向自己

用法： python tools/build_media.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, 'docs', 'assets', 'img')
OUT = os.path.join(ROOT, 'src', 'content', 'media.json')
EXTS = ('.webp', '.jpg', '.jpeg', '.png', '.gif')


def main():
    media = {}
    total = 0
    for dirpath, _dirs, names in os.walk(IMG_DIR):
        for name in sorted(names):
            if not name.lower().endswith(EXTS):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, IMG_DIR).replace(os.sep, '/')
            key = 'assets/img/' + rel
            stem, ext = os.path.splitext(rel)

            if stem.endswith('-card'):
                card_path = 'assets/img/' + rel
            else:
                sibling = 'assets/img/' + stem + '-card' + ext
                card_path = sibling if os.path.exists(
                    os.path.join(IMG_DIR, stem + '-card' + ext)) else 'assets/img/' + rel

            record = {
                'main': 'assets/img/' + rel,
                'card': card_path,
                'bytes': os.path.getsize(full),
            }
            try:
                from PIL import Image
                with Image.open(full) as image:
                    record['w'], record['h'] = image.size
            except Exception:
                pass
            media[key] = record
            total += record['bytes']

    with open(OUT, 'w', encoding='utf-8', newline='\n') as handle:
        json.dump(media, handle, ensure_ascii=False, indent=1, sort_keys=True)
        handle.write('\n')

    missing = [key for key, record in media.items()
               if not os.path.exists(os.path.join(ROOT, 'docs', record['card']))]
    print('media.json：%d 张图，%.1f MB' % (len(media), total / 1048576))
    if missing:
        print('缩略图指向的文件缺失：%d 张' % len(missing))
        for key in missing[:10]:
            print('   ', key)
    else:
        print('缩略图指向全部有效')


if __name__ == '__main__':
    main()
