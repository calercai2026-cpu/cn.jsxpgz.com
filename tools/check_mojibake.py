#!/usr/bin/env python3
"""扫描内容文件与产物里的乱码字符。

乱码来源：早期用 PowerShell 写 JSON 时控制台编码把中文换成了问号或替换符。
检查两类：
  * '?'  连续出现（中文被写成问号）
  * U+FFFD 替换符（写坏了的字符）

用法： python tools/check_mojibake.py
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONT = os.path.join(ROOT, 'src', 'content')
DOCS = os.path.join(ROOT, 'docs')

# 连续两个以上的问号，且不在 URL / 代码语境里
QUESTION_RUN = re.compile(r'\?{2,}')
REPLACEMENT = '�'

# 允许出现问号的场景：URL 查询串、JS 三元、代码片段
ALLOW = re.compile(r'(https?://[^\s"\']*\?|localhost:\d+|\?\w+=|#\?)')


def scan_text(text, label, problems, allow_question=False):
    for match in QUESTION_RUN.finditer(text):
        if not allow_question and ALLOW.search(text[max(0, match.start() - 30):match.end() + 10]):
            continue
        start = max(0, match.start() - 30)
        context = text[start:match.end() + 30].replace('\n', '|')
        problems.append('%s：连续问号 %r  →  …%s…' % (label, match.group(0), context))
    for match in re.finditer(re.escape(REPLACEMENT), text):
        start = max(0, match.start() - 30)
        context = text[start:match.end() + 30].replace('\n', '|')
        problems.append('%s：替换符 U+FFFD  →  …%s…' % (label, context))


def main():
    problems = []

    # 内容 JSON：逐个字段查
    for name in ('site.json', 'cases.json', 'products.json', 'news.json', 'pages.json'):
        path = os.path.join(CONT, name)
        if not os.path.exists(path):
            continue
        data = json.load(io.open(path, encoding='utf-8'))

        def walk(node, trail):
            if isinstance(node, str):
                scan_text(node, '%s %s' % (name, trail), problems)
            elif isinstance(node, dict):
                for key, value in node.items():
                    walk(value, trail + '.' + key)
            elif isinstance(node, list):
                for index, value in enumerate(node):
                    walk(value, trail + '[%d]' % index)

        walk(data, '')

    # 产物 HTML：只查可见文本，忽略 script 里的 JSON-LD（上面已查过源）
    for dirpath, dirs, names in os.walk(DOCS):
        if 'assets' in dirpath:
            continue
        for name in names:
            if not name.endswith('.html'):
                continue
            full = os.path.join(dirpath, name)
            html = io.open(full, encoding='utf-8').read()
            html = re.sub(r'(?is)<script.*?</script>', '', html)
            html = re.sub(r'(?is)<style.*?</style>', '', html)
            rel = os.path.relpath(full, DOCS).replace(os.sep, '/')
            scan_text(html, rel, problems)

    if problems:
        print('发现 %d 处乱码：' % len(problems))
        for problem in problems[:80]:
            print('  ✗ %s' % problem)
        if len(problems) > 80:
            print('  … 另有 %d 处' % (len(problems) - 80))
        return 1
    print('✓ 未发现乱码字符')
    return 0


if __name__ == '__main__':
    sys.exit(main())
