#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""删除远端指定文件（用于清理试水残留与被写坏的二进制）。

用法：
    python tools/remote_delete.py docs/assets/fonts/xxx.woff2 README-试水.md
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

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


def blob_sha(path):
    rc, out, _err = call('connector__github__get_file_contents',
                         {'owner': OWNER, 'repo': REPO, 'path': path, 'ref': BRANCH})
    if rc != 0:
        return None
    import re
    match = re.search(r'SHA:\s*([0-9a-f]{40})', out)
    if match:
        return match.group(1)
    try:
        outer = json.loads(out)
        if isinstance(outer, list) and outer and isinstance(outer[0], dict):
            return json.loads(outer[0].get('text', '{}')).get('sha')
    except ValueError:
        pass
    return None


def delete(path):
    sha = blob_sha(path)
    if not sha:
        print('  - %s  远端不存在，跳过' % path)
        return
    rc, out, _err = call('connector__github__delete_file',
                         {'owner': OWNER, 'repo': REPO, 'path': path, 'sha': sha,
                          'message': '清理：%s' % path, 'branch': BRANCH})
    print('  %s %s' % ('✓' if rc == 0 else '✗', path)
          + ('' if rc == 0 else '  → ' + (out or '').strip()[-160:]))


def main():
    targets = sys.argv[1:]
    if not targets:
        print('用法：python tools/remote_delete.py <路径> [路径...]')
        return 1
    for path in targets:
        delete(path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
