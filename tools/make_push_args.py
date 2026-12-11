#!/usr/bin/env python3
"""生成 mcode-tools connector call 的 --args-file（push_files 批量推送）。

用法： python tools/make_push_args.py <输出json> [--limit N] [--only-docs]

产物格式：
{
  "owner": "...",
  "repo": "...",
  "branch": "main",
  "message": "...",
  "files": [ {"path": "...", "content": "..."}, ... ]
}

二进制文件按 GitHub Contents API 的要求转成 base64 字符串。
"""
import base64
import io
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OWNER = 'calercai2026-cpu'
REPO = 'cn.jsxpgz.com'
BRANCH = 'main'


def git_ls_files():
    out = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True,
                         text=True, encoding='utf-8', check=True)
    return [line for line in out.stdout.splitlines() if line.strip()]


def main():
    out_path = sys.argv[1]
    limit = None
    only_docs = False
    message = '推送中文站代码'
    for index, arg in enumerate(sys.argv):
        if arg == '--limit' and index + 1 < len(sys.argv):
            limit = int(sys.argv[index + 1])
        elif arg == '--only-docs':
            only_docs = True
        elif arg == '--message' and index + 1 < len(sys.argv):
            message = sys.argv[index + 1]

    files = git_ls_files()
    if only_docs:
        files = [f for f in files if f.startswith('docs/')]
    if limit:
        files = files[:limit]

    entries = []
    for rel in files:
        full = os.path.join(ROOT, rel.replace('/', os.sep))
        if not os.path.exists(full):
            continue
        with open(full, 'rb') as handle:
            raw = handle.read()
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            text = base64.b64encode(raw).decode('ascii')
        entries.append({'path': rel.replace('\\', '/'), 'content': text})

    payload = {
        'owner': OWNER,
        'repo': REPO,
        'branch': BRANCH,
        'message': message,
        'files': entries,
    }
    with io.open(out_path, 'w', encoding='utf-8', newline='\n') as handle:
        json.dump(payload, handle, ensure_ascii=False)
    size = os.path.getsize(out_path)
    print('写入 %s：%d 个文件，%.1f MB'
          % (out_path, len(entries), size / 1048576))
    return 0


if __name__ == '__main__':
    sys.exit(main())
