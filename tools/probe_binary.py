#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""探测 create_or_update_file 对二进制内容的正确传法（带树校验）。

推两个测试文件 → 拉 tree 找出它们的 blob size → 与原文件比对 → 删除。
"""
import base64
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER = 'calercai2026-cpu'
REPO = 'cn.jsxpgz.com'
BRANCH = 'main'
DATA = os.path.join(ROOT, 'admin', 'data')


def cli():
    found = shutil.which('mcode-tools.cmd') or shutil.which('mcode-tools')
    if not found:
        raise SystemExit('找不到 mcode-tools')
    return [os.environ.get('COMSPEC', 'cmd.exe'), '/c', found]


def call(tool, payload):
    handle, temp_path = tempfile.mkstemp(suffix='.json', dir=DATA)
    os.close(handle)
    try:
        with io.open(temp_path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(payload, f, ensure_ascii=False)
        res = subprocess.run(cli() + ['connector', 'call', tool, '--args-file', temp_path],
                             cwd=ROOT, capture_output=True, text=True,
                             encoding='utf-8', errors='replace')
        return res.returncode, (res.stdout or ''), (res.stderr or '')
    finally:
        os.unlink(temp_path)


def tree_nodes():
    rc, out, _err = call('connector__github__get_repository_tree',
                          {'owner': OWNER, 'repo': REPO, 'tree_sha': BRANCH,
                           'recursive': True})
    if rc != 0:
        print('tree 读取失败：', out[-300:])
        return []
    raw = out
    try:
        outer = json.loads(raw)
        if isinstance(outer, list) and outer and isinstance(outer[0], dict):
            raw = outer[0].get('text', '')
        data = json.loads(raw)
    except ValueError:
        print('tree 解析失败，原始输出片段：', out[:400])
        return []
    nodes = data.get('tree', []) if isinstance(data, dict) else data
    print('  tree 根 sha=%s，条目 %d 个' % (
        data.get('sha', '?') if isinstance(data, dict) else '?', len(nodes)))
    return [n for n in nodes if isinstance(n, dict) and n.get('type') == 'blob']


def main():
    src = os.path.join(ROOT, 'docs', 'assets', 'img', 'favicon.png')
    with open(src, 'rb') as handle:
        raw = handle.read()
    b64 = base64.b64encode(raw).decode('ascii')
    print('原文件字节数：%d ；base64 长度：%d' % (len(raw), len(b64)))

    tests = [
        ('bintest-a.bin', b64, 'A：base64 字符串'),
        ('bintest-b.bin', raw.decode('utf-8', 'replace'), 'B：UTF-8 原文'),
    ]
    for path, content, label in tests:
        rc, out, _err = call('connector__github__create_or_update_file',
                       {'owner': OWNER, 'repo': REPO, 'path': path,
                        'message': 'binary encoding probe: %s' % label,
                        'content': content, 'branch': BRANCH})
        print('%s → %s' % (label, 'ok' if rc == 0 else out.strip()[-200:]))

    time.sleep(3)
    nodes = tree_nodes()
    sizes = {n['path']: n.get('size') for n in nodes}
    for path, _content, label in tests:
        size = sizes.get(path)
        if size is None:
            verdict = 'tree 中未找到'
        elif size == len(raw):
            verdict = '正确：与原文件同字节数'
        elif size == len(b64):
            verdict = '错误：存进去的是 base64 文本（二次编码）'
        else:
            verdict = '其它：size=%d' % size
        print('  %-16s size=%s → %s' % (path, size, verdict))

    for path, _content, _label in tests:
        rc, out, _err = call('connector__github__delete_file',
                       {'owner': OWNER, 'repo': REPO, 'path': path,
                        'message': 'remove probe', 'branch': BRANCH})
        print('清理 %s → %s' % (path, 'ok' if rc == 0 else out.strip()[-160:]))


if __name__ == '__main__':
    main()
