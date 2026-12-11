#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核对远端仓库与本地提交是否一致。

比对依据是 blob SHA：git 的 blob SHA = sha1("blob <字节数>\\0" + 文件内容)，
GitHub API 返回的 blob SHA 用的是同一套算法，所以两边可以直接比字符串，
既验证了路径存在，也验证了内容逐字节一致。

用法：
    python tools/verify_remote.py            # 打印差异摘要
    python tools/verify_remote.py --list     # 列出差异明细
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys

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


def local_tree():
    """本地 HEAD 的 blob 路径 → blob SHA。"""
    out = subprocess.run(['git', 'ls-tree', '-r', '-z', 'HEAD'], cwd=ROOT,
                         capture_output=True, check=True).stdout
    result = {}
    for record in out.split(b'\x00'):
        if not record:
            continue
        meta, _, path = record.partition(b'\t')
        parts = meta.split()
        if len(parts) < 3:
            continue
        mode, kind, sha = parts[0], parts[1], parts[2]
        if kind != b'blob':
            continue
        result[path.decode('utf-8')] = (sha.decode('ascii'), mode.decode('ascii'))
    return result


def remote_tree():
    handle, temp_path = _mkstemp()
    try:
        with io.open(temp_path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'owner': OWNER, 'repo': REPO, 'tree_sha': BRANCH,
                       'recursive': True}, f, ensure_ascii=False)
        res = subprocess.run(cli() + ['connector', 'call',
                                      'connector__github__get_repository_tree',
                                      '--args-file', temp_path],
                             cwd=ROOT, capture_output=True, text=True,
                             encoding='utf-8', errors='replace')
        if res.returncode != 0:
            print('远端 tree 读取失败：', (res.stderr or '').strip()[-300:])
            return {}
        raw = res.stdout
        outer = json.loads(raw)
        if isinstance(outer, list) and outer and isinstance(outer[0], dict):
            raw = outer[0].get('text', '')
        data = json.loads(raw)
        nodes = data.get('tree', []) if isinstance(data, dict) else data
        return {n['path']: (n.get('sha'), n.get('mode'), n.get('size'))
                for n in nodes if isinstance(n, dict) and n.get('type') == 'blob'}
    finally:
        try:
            os.unlink(temp_path)
        except OSError:
            pass


def _mkstemp():
    os.makedirs(DATA, exist_ok=True)
    handle, path = _mkstemp_inner()
    os.close(handle)
    return handle, path


def _mkstemp_inner():
    import tempfile
    return tempfile.mkstemp(suffix='.json', dir=DATA)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--list', action='store_true', help='列出差异明细')
    args = parser.parse_args()

    local = local_tree()
    remote = remote_tree()
    if not remote:
        return 1

    missing, differ, extra = [], [], []
    for path, (sha, _mode) in local.items():
        if path not in remote:
            missing.append(path)
        elif remote[path][0] != sha:
            differ.append((path, sha, remote[path][0]))
    for path in remote:
        if path not in local:
            extra.append(path)

    print('本地 HEAD 文件：%d' % len(local))
    print('远端 main 文件：%d' % len(remote))
    print('缺失（本地有、远端无）：%d' % len(missing))
    print('内容不一致：%d' % len(differ))
    print('远端多出：%d' % len(extra))

    binary = [p for p in missing
              if os.path.splitext(p)[1].lower() in
              {'.webp', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.woff',
               '.woff2', '.ttf', '.otf'}]
    print('  其中图片/字体（需 git push）：%d' % len(binary))
    print('  其中文本（可经连接器推送）：%d' % (len(missing) - len(binary)))

    if args.list:
        print('\n--- 缺失明细 ---')
        for path in missing[:400]:
            print('  -', path)
        print('\n--- 不一致明细 ---')
        for path, a, b in differ[:100]:
            print('  ~ %s\n      本地 %s\n      远端 %s' % (path, a, b))
        if extra:
            print('\n--- 远端多出 ---')
            for path in extra[:50]:
                print('  +', path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
