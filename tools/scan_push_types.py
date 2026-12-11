#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统计本地待推文件里 文本 / 二进制 的分布，并列出远端现有文件。

二进制（图片、字体）无法通过连接器的 create_or_update_file 上传：
该接口的 content 参数要求"文件原文"，连接器内部自己做 base64 编码，
所以传进去的字节必须本身就是合法 UTF-8 文本；传 base64 会被二次编码成
base64 文本，传原文也会被 UTF-8 重编码破坏。这部分需要 git push。
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER = 'calercai2026-cpu'
REPO = 'cn.jsxpgz.com'
BRANCH = 'main'
DATA = os.path.join(ROOT, 'admin', 'data')
BINARY_EXT = {'.webp', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.woff',
               '.woff2', '.ttf', '.otf', '.eot', '.pdf', '.zip', '.mp4'}


def cli():
    found = shutil.which('mcode-tools.cmd') or shutil.which('mcode-tools')
    if not found:
        raise SystemExit('找不到 mcode-tools')
    return [os.environ.get('COMSPEC', 'cmd.exe'), '/c', found]


def ls_files():
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True,
                         check=True).stdout
    return [n.decode('utf-8') for n in out.split(b'\x00') if n]


def remote_tree():
    p = os.path.join(DATA, '_tree_probe.json')
    io.open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(
        {'owner': OWNER, 'repo': REPO, 'tree_sha': BRANCH, 'recursive': True},
        ensure_ascii=False))
    res = subprocess.run(cli() + ['connector', 'call',
                                  'connector__github__get_repository_tree',
                                  '--args-file', p],
                         cwd=ROOT, capture_output=True, text=True,
                         encoding='utf-8', errors='replace')
    if res.returncode != 0:
        return []
    raw = res.stdout
    try:
        outer = json.loads(raw)
        if isinstance(outer, list) and outer and isinstance(outer[0], dict):
            raw = outer[0].get('text', '')
        data = json.loads(raw)
    except ValueError:
        return []
    nodes = data.get('tree', []) if isinstance(data, dict) else data
    return [n for n in nodes if isinstance(n, dict) and n.get('type') == 'blob']


def main():
    files = ls_files()
    text, binary, missing = [], [], []
    for rel in files:
        full = os.path.join(ROOT, rel.replace('/', os.sep))
        if not os.path.exists(full):
            missing.append(rel)
            continue
        ext = os.path.splitext(rel)[1].lower()
        if ext in BINARY_EXT:
            binary.append(rel)
            continue
        with open(full, 'rb') as handle:
            raw = handle.read()
        try:
            raw.decode('utf-8')
            text.append(rel)
        except UnicodeDecodeError:
            binary.append(rel)

    print('本地跟踪文件：%d' % len(files))
    print('  文本（可经连接器推送）：%d' % len(text))
    print('  二进制（图片/字体，需 git push）：%d' % len(binary))
    print('  索引里有但工作区缺失：%d' % len(missing))
    if missing:
        for rel in missing[:10]:
            print('    -', rel)

    by_ext = {}
    for rel in binary:
        ext = os.path.splitext(rel)[1].lower()
        by_ext[ext] = by_ext.get(ext, 0) + 1
    print('  二进制按扩展名：%s' % ', '.join(
        '%s×%d' % (k, v) for k, v in sorted(by_ext.items(), key=lambda x: -x[1])))

    nodes = remote_tree()
    print('\n远端现有文件：%d' % len(nodes))
    remote_binary = [n for n in nodes
                     if os.path.splitext(n['path'])[1].lower() in BINARY_EXT]
    print('  远端二进制（可能是被写坏的，需核对）：%d' % len(remote_binary))
    for n in remote_binary[:10]:
        print('    - %s  size=%s' % (n['path'], n.get('size')))


if __name__ == '__main__':
    main()
