#!/usr/bin/env python3
"""用 GitHub connector 的 create_or_update_file 逐文件推送到远端。

背景：GitHub App 有 Contents 写权限（create_or_update_file 可用），但没有
git tree 批量接口权限（push_files 报 403），也没有可给 shell 用的 git 凭据。
所以这里直接调 API 逐个文件写入。

用法：
  python tools/push_via_api.py --repo cn.jsxpgz.com --branch main
  python tools/push_via_api.py --repo cn.jsxpgz.com --limit 20 --dry-run

文件清单来自本地 git ls-files，保证和本地提交一致。
"""
import argparse
import base64
import concurrent.futures
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER = 'calercai2026-cpu'
TOOL = 'connector__github__create_or_update_file'


def extract_json(raw):
    """从 connector 的输出里取出 JSON 对象。

    connector 返回的是 [{"type":"text","text":"{...}"}]，真正的 JSON 嵌在
    text 字段里。
    """
    try:
        outer = json.loads(raw)
    except ValueError:
        start = raw.find('{')
        end = raw.rfind('}') + 1
        if start < 0 or end <= start:
            return None
        try:
            return json.loads(raw[start:end])
        except ValueError:
            return None
    if isinstance(outer, list) and outer:
        first = outer[0]
        if isinstance(first, dict) and first.get('type') == 'text':
            try:
                return json.loads(first.get('text', ''))
            except ValueError:
                return None
        return outer
    if isinstance(outer, dict):
        return outer
    return None


def cli_command():
    """返回调用 mcode-tools 的命令前缀。

    mcode-tools 在 Windows 上是 .cmd 包装器，Python 的 subprocess 不会直接
    解析 .cmd，需要显式走 cmd /c。
    """
    found = shutil.which('mcode-tools.cmd') or shutil.which('mcode-tools')
    if not found:
        raise SystemExit('找不到 mcode-tools，请确认它在 PATH 上')
    if found.lower().endswith(('.cmd', '.bat')):
        return [os.environ.get('COMSPEC', 'cmd.exe'), '/c', found]
    return [found]


def git_ls_files():
    """列出本地 git 跟踪的文件（返回仓库内的相对路径，正斜杠分隔）。

    必须用 -z：中文路径在默认输出下会被转义成 "￿\\346\\226\\207..." 形式，
    直接按行处理会拿不到真实文件名，导致文件被静默跳过。
    """
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True,
                         check=True)
    raw = out.stdout
    if isinstance(raw, str):
        raw = raw.encode('utf-8')
    return [name.decode('utf-8') for name in raw.split(b'\x00') if name]


def call_tool(payload, retry_on_conflict=True):
    """调用 connector 写一个文件。返回 (ok, message)。

    连接器有速率限制，高并发会返回 "rate limited"；这类错误按提示退避后重试。
    409 表示传入的 SHA 与远端不符（文件已被上一轮改过），此时取一次真实 SHA 重试。
    403（App 无工作流文件写权限）不重试。
    """
    # 写文件前现取一次远端真实 SHA：get_repository_tree 返回的 SHA 可能过期。
    sha, state = fetch_blob_sha(payload['owner'], payload['repo'],
                                 payload['path'], payload['branch'])
    if state == 'error':
        time.sleep(3)
        sha, state = fetch_blob_sha(payload['owner'], payload['repo'],
                                    payload['path'], payload['branch'])
    if sha:
        payload = dict(payload)
        payload['sha'] = sha
    else:
        payload = dict(payload)
        payload.pop('sha', None)

    args_path = os.path.join(ROOT, 'admin', 'data', 'push-args.json')
    os.makedirs(os.path.dirname(args_path), exist_ok=True)
    # 并发写同一个临时文件会互相覆盖，改用独立临时文件
    handle, temp_path = tempfile.mkstemp(suffix='.json', dir=os.path.dirname(args_path))
    os.close(handle)
    try:
        with io.open(temp_path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(payload, f, ensure_ascii=False)
        result = subprocess.run(
            cli_command() + ['connector', 'call', TOOL, '--args-file', temp_path],
            cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
            errors='replace')
        if result.returncode == 0:
            return True, 'ok'
        text = (result.stdout or '') + (result.stderr or '')

        # 限流：按提示的秒数退避后重试
        if 'rate limited' in text.lower() or '429' in text:
            delay = 2
            match = re.search(r'retry after\s*(\d+)', text)
            if match:
                delay = int(match.group(1)) + 1
            time.sleep(delay)
            return call_tool(payload, retry_on_conflict=retry_on_conflict)

        if ('409' in text or 'already exists' in text.lower()
                or 'must provide the current file' in text.lower()) \
                and retry_on_conflict:
            sha, _state = fetch_blob_sha(payload['owner'], payload['repo'],
                                         payload['path'], payload['branch'])
            payload = dict(payload)
            if sha:
                payload['sha'] = sha
            else:
                # 取不到 SHA 通常说明远端其实没有这个文件（tree 返回的 SHA 可能过期），
                # 去掉 sha 当作新建再试一次。
                payload.pop('sha', None)
            return call_tool(payload, retry_on_conflict=False)

        error_line = ''
        for line in text.splitlines():
            if 'error' in line.lower():
                error_line = line.strip()
                break
        return False, error_line[:200] or text.strip()[-200:] or '未知错误'
    finally:
        try:
            os.unlink(temp_path)
        except OSError:
            pass


def fetch_blob_sha(owner, repo, path, branch):
    """取单个文件的 blob SHA。返回 (sha, 状态)。

    状态：ok=取到了；missing=远端没有这个文件；error=调用本身失败（限流等）。
    注意：get_repository_tree 返回的 SHA 可能过期，不能直接拿来覆盖，
    所以写文件前一律现取一次真实 SHA。
    """
    tool = 'connector__github__get_file_contents'
    handle, temp_path = tempfile.mkstemp(suffix='.json',
                                         dir=os.path.join(ROOT, 'admin', 'data'))
    os.close(handle)
    try:
        with io.open(temp_path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'owner': owner, 'repo': repo, 'path': path, 'ref': branch}, f)
        result = subprocess.run(cli_command() + ['connector', 'call', tool,
                                                '--args-file', temp_path],
                                cwd=ROOT, capture_output=True, text=True,
                                encoding='utf-8', errors='replace')
        text = (result.stdout or '') + (result.stderr or '')
        if result.returncode != 0:
            if 'rate limited' in text.lower() or '429' in text:
                time.sleep(3)
                return fetch_blob_sha(owner, repo, path, branch)
            if 'does not point to a file' in text or 'does not exist' in text:
                return None, 'missing'
            return None, 'error'
        raw = result.stdout or ''
        # 输出形如 [{"type":"text","text":"successfully downloaded text file (SHA: xxx)"}]
        match = re.search(r'SHA:\s*([0-9a-f]{40})', raw)
        if match:
            return match.group(1), 'ok'
        data = extract_json(raw)
        if isinstance(data, dict) and data.get('sha'):
            return data['sha'], 'ok'
        return None, 'error'
    finally:
        try:
            os.unlink(temp_path)
        except OSError:
            pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', default='cn.jsxpgz.com')
    parser.add_argument('--branch', default='main')
    parser.add_argument('--limit', type=int, default=0)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()

    files = git_ls_files()
    if args.limit:
        files = files[:args.limit]

    missing = []

    # 已存在的文件需要先取 SHA；这里先查一次现有 tree
    existing = {}
    tree_tool = 'connector__github__get_repository_tree'
    args_path = os.path.join(ROOT, 'admin', 'data', 'tree-args.json')
    with io.open(args_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'owner': OWNER, 'repo': args.repo, 'tree_sha': args.branch,
                   'recursive': True}, f)
    result = subprocess.run(cli_command() + ['connector', 'call', tree_tool,
                                            '--args-file', args_path],
                            cwd=ROOT, capture_output=True, text=True,
                            encoding='utf-8', errors='replace')
    if result.returncode == 0:
        data = extract_json(result.stdout)
        if isinstance(data, dict):
            for node in data.get('tree', []):
                if node.get('type') == 'blob':
                    existing[node['path']] = node.get('sha')
        elif isinstance(data, list):
            for node in data:
                if isinstance(node, dict) and node.get('type') == 'blob':
                    existing[node['path']] = node.get('sha')
    else:
        print('取 tree 失败（不致命，将靠冲突回退）：%s'
              % ((result.stderr or '').strip()[-160:]))
    print('远端已有文件 %d 个；本地待推 %d 个' % (len(existing), len(files)))

    todo = []
    binary = []
    for rel in files:
        full = os.path.join(ROOT, rel.replace('/', os.sep))
        if not os.path.exists(full):
            missing.append(rel)
            continue
        raw = open(full, 'rb').read()
        try:
            content = raw.decode('utf-8')
        except UnicodeDecodeError:
            # 连接器的 content 参数要求"文件原文"，由连接器自己做 base64 编码。
            # 二进制文件传 base64 会被二次编码成文本，传原文也会被 UTF-8 重编码破坏，
            # 两种方式都存不对，因此这里不推，改为列进 binary 清单，等 git push。
            binary.append(rel)
            continue
        payload = {
            'owner': OWNER,
            'repo': args.repo,
            'path': rel.replace('\\', '/'),
            'message': '同步中文站文件：%s' % rel,
            # 连接器会把空字符串参数丢掉（报 missing required parameter: content），
            # 空文件改写成一个换行符，内容语义不变。
            'content': content if content else '\n',
            'branch': args.branch,
        }
        sha = existing.get(payload['path'])
        if sha:
            # tree 返回的 SHA 可能过期，这里只当作提示；真正写入前会现取一次
            payload['sha'] = sha
        todo.append(payload)

    print('可经连接器推送的文本文件：%d' % len(todo))
    print('需 git push 的二进制文件：%d' % len(binary))
    if missing:
        print('索引里有但工作区缺失（已跳过）：%d' % len(missing))
        for rel in missing[:10]:
            print('    - %s' % rel)

    if args.dry_run:
        print('试运行：将推送 %d 个文件' % len(todo))
        for item in todo[:5]:
            print('  %s' % item['path'])
        return 0

    start = time.time()
    done = 0
    failed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(call_tool, item): item for item in todo}
        for future in concurrent.futures.as_completed(futures):
            item = futures[future]
            ok, message = future.result()
            done += 1
            if not ok:
                failed.append((item['path'], message))
            if done % 20 == 0 or done == len(todo):
                print('  进度 %d/%d  用时 %.0fs  失败 %d'
                      % (done, len(todo), time.time() - start, len(failed)))

    print('\n推送完成：成功 %d，失败 %d，用时 %.0fs'
          % (done - len(failed), len(failed), time.time() - start))
    for path, message in failed[:20]:
        print('  ✗ %s  →  %s' % (path, message))
    if binary:
        print('\n注意：%d 个二进制文件（图片 / 字体）未能推送。' % len(binary))
        print('      连接器的 create_or_update_file 只接受文本内容，'
              '二进制需用 git push 推。')
        print('      示例：%s ...' % ', '.join(binary[:3]))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
