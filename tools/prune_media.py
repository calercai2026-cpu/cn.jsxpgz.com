#!/usr/bin/env python3
"""从 media.json 里剔除磁盘上已不存在的图片条目。

后台的"上传 / 替换"测试会往 docs/assets/img 里写临时文件，跑完删掉文件后
media.json 里的记录会残留，导致验收脚本报"media card targets missing on disk"。

用法： python tools/prune_media.py
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'src', 'content')
DOCS = os.path.join(ROOT, 'docs')


def main():
    path = os.path.join(CONTENT, 'media.json')
    media = json.load(io.open(path, encoding='utf-8'))

    removed = []
    for key in list(media.keys()):
        record = media[key]
        targets = {record.get('main'), record.get('card')}
        for target in targets:
            if not target:
                continue
            full = os.path.join(DOCS, target.replace('/', os.sep))
            if not os.path.exists(full):
                removed.append((key, target))
                del media[key]
                break

    if removed:
        json.dump(media, io.open(path, 'w', encoding='utf-8', newline='\n'),
                  ensure_ascii=False, indent=1, sort_keys=True)

    print('media.json 条目 %d → %d' % (len(media) + len(removed), len(media)))
    for key, target in removed:
        print('  移除：%s（缺 %s）' % (key, target))
    return 0


if __name__ == '__main__':
    sys.exit(main())
