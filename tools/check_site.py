#!/usr/bin/env python3
"""Validate the built site in docs/.

Checks:
  - every internal link resolves to a file that exists
  - every page has exactly one H1 and it is not empty
  - every page has a canonical link
  - every content image has a non-empty alt
  - every page has valid JSON-LD
  - the machine-readable files exist and are non-trivial

Usage:  python3 tools/check_site.py
"""
import json
import os
import re
import sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')

problems = []
stats = {'pages': 0, 'images': 0, 'links': 0, 'ld_blocks': 0}


def rel(path):
    return os.path.relpath(path, DOCS).replace(os.sep, '/')


def check_page(full):
    stats['pages'] += 1
    name = rel(full)
    html = open(full, encoding='utf-8').read()

    # ---- H1
    h1s = re.findall(r'(?is)<h1[^>]*>(.*?)</h1>', html)
    if len(h1s) != 1:
        problems.append('%s: H1 数量 = %d（应为 1）' % (name, len(h1s)))
    else:
        text = re.sub(r'<[^>]+>', ' ', h1s[0]).strip()
        if not text:
            problems.append('%s: H1 为空' % name)

    # ---- title / description
    if not re.search(r'(?is)<title>.{5,}</title>', html):
        problems.append('%s: title 缺失或过短' % name)
    if not re.search(r'(?is)<meta name="description" content="[^"]{20,}">', html):
        problems.append('%s: description 缺失或过短' % name)

    # ---- canonical
    cans = re.findall(r'(?is)<link[^>]+rel="canonical"[^>]+href="([^"]+)"', html)
    if len(cans) != 1:
        problems.append('%s: canonical 数量 = %d（应为 1）' % (name, len(cans)))

    # ---- html lang
    if not re.search(r'(?i)<html[^>]+lang="zh-CN"', html):
        problems.append('%s: html lang 不是 zh-CN' % name)

    # ---- images alt
    for tag in re.findall(r'(?is)<img\b[^>]*>', html):
        stats['images'] += 1
        alt = re.search(r'(?i)alt="([^"]*)"', tag)
        if not alt or not alt.group(1).strip():
            problems.append('%s: 图片缺少 alt — %s' % (name, tag[:110]))
        if 'loading="lazy"' not in tag and 'fetchpriority="high"' not in tag:
            problems.append('%s: 图片既未懒加载也未标高优先级 — %s' % (name, tag[:90]))

    # ---- JSON-LD
    blocks = re.findall(r'(?is)<script type="application/ld\+json">(.*?)</script>', html)
    stats['ld_blocks'] += len(blocks)
    if not blocks:
        problems.append('%s: 没有 JSON-LD' % name)
    for b in blocks:
        try:
            obj = json.loads(b)
        except Exception as e:
            problems.append('%s: JSON-LD 解析失败 %s' % (name, e))
            continue
        if obj.get('@type') in ('Article', 'Product'):
            if not obj.get('description'):
                problems.append('%s: %s 缺少 description' % (name, obj.get('@type')))

    # ---- internal links
    for href in re.findall(r'(?is)<a[^>]+href="([^"]+)"', html):
        if href.startswith(('http://', 'https://', 'mailto:', 'tel:', '#', 'javascript:')):
            continue
        if href.startswith('/site/'):
            continue
        stats['links'] += 1
        target = href.split('#')[0].split('?')[0]
        if not target:
            continue
        if target.startswith('/'):
            p = os.path.join(DOCS, target.lstrip('/'))
        else:
            p = os.path.normpath(os.path.join(os.path.dirname(full), target))
        if os.path.isdir(p):
            p = os.path.join(p, 'index.html')
        if not os.path.exists(p):
            problems.append('%s: 死链 %s' % (name, href))


def main():
    if not os.path.exists(DOCS):
        print('docs/ 不存在，先运行 src/build.py')
        return 1
    for dirpath, _dirs, names in os.walk(DOCS):
        if 'assets' in dirpath:
            continue
        for n in names:
            if n.endswith('.html'):
                check_page(os.path.join(dirpath, n))

    for f, min_size in (('robots.txt', 200), ('sitemap.xml', 500),
                        ('llms.txt', 500), ('llms-full.txt', 1000)):
        p = os.path.join(DOCS, f)
        if not os.path.exists(p):
            problems.append('%s 缺失' % f)
        elif os.path.getsize(p) < min_size:
            problems.append('%s 过短（%d 字节）' % (f, os.path.getsize(p)))

    # alt 必须与图片事实档案一致，防止 alt 被改回"想象文案"
    # 内容文件里不能有乱码字符（早期写 JSON 时编码损坏留下的）
    import subprocess
    for script in ('check_image_alts.py', 'check_mojibake.py'):
        alt_check = subprocess.run(
            [sys.executable, os.path.join(ROOT, 'tools', script)],
            capture_output=True, text=True, encoding='utf-8')
        if alt_check.returncode != 0:
            for line in (alt_check.stdout or '').splitlines():
                if line.strip().startswith('✗'):
                    problems.append('%s：%s'
                                    % (script, line.strip().lstrip('✗ ')))

    print('检查页面 %d 个｜图片 %d 张｜内链 %d 条｜JSON-LD %d 段'
          % (stats['pages'], stats['images'], stats['links'], stats['ld_blocks']))
    if problems:
        print('\n发现 %d 个问题：' % len(problems))
        for p in problems[:60]:
            print('  ✗ ' + p)
        if len(problems) > 60:
            print('  … 另有 %d 个' % (len(problems) - 60))
        return 1
    print('\n✓ 全部通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
