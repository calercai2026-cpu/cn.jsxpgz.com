#!/usr/bin/env python3
"""按内容哈希去掉图集里的重复照片。

素材库里有同一张照片存了两份的情况（例如 _02 与 _03 字节完全相同），
放在同一页里会显得内容重复，也不利于图片搜索。
"""
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
CONTENT = os.path.join(ROOT, 'src', 'content')


def digest(path):
    full = os.path.join(DOCS, path)
    if not os.path.exists(full):
        return None
    with open(full, 'rb') as handle:
        return hashlib.md5(handle.read()).hexdigest()


def main():
    removed = 0
    for name in ('cases', 'products', 'news'):
        path = os.path.join(CONTENT, name + '.json')
        data = json.load(open(path, encoding='utf-8'))
        for row in data['items']:
            gallery = row.get('gallery')
            if not gallery:
                continue
            seen = {}
            kept = []
            for item in gallery:
                key = item[0] if isinstance(item, (list, tuple)) else item
                mark = digest(key)
                if mark and mark in seen:
                    print('  去掉重复图：%s <- %s（与 %s 相同）' % (key, row['slug'], seen[mark]))
                    removed += 1
                    continue
                if mark:
                    seen[mark] = key
                kept.append(item)
            row['gallery'] = kept
        with open(path, 'w', encoding='utf-8', newline='\n') as handle:
            json.dump(data, handle, ensure_ascii=False, indent=1)
            handle.write('\n')
    print('共去掉 %d 张重复照片' % removed)


if __name__ == '__main__':
    main()
