#!/usr/bin/env python3
"""校验站点里的每张图都有符合事实档案的 alt，防止alt 被改回"想象文案"。

规则：
  1. 站点引用的每张图片，都必须在 tools/reference/image-facts.txt 的档案里
     （或在该脚本的 EXTRA_ALT 里单独登记过）。
  2. 案例页图集的 alt 必须与档案中该画面的描述一致（同一画面在多个页面
     用同一句 alt，避免"同一张照片两种说法"）。
  3. alt 不能是文件名、不能过短（少于 6 个字说明没写描述）。

用法： python tools/check_image_alts.py
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONT = os.path.join(ROOT, 'src', 'content')
FACTS = os.path.join(ROOT, 'tools', 'reference', 'image-facts.txt')


def load():
    text = io.open(FACTS, encoding='utf-8').read()
    facts = {}
    for line in text.splitlines():
        match = re.match(r'^(U\d+)\s+=\s+(.+)$', line.strip())
        if match:
            facts[match.group(1)] = match.group(2).strip()
    paths = {}
    for line in text.splitlines():
        match = re.match(r'^(assets/img/\S+)\s+(U\d+)\s*$', line.strip())
        if match:
            paths[match.group(1)] = match.group(2)
    return facts, paths


def collect_refs():
    refs = set()

    def walk(node):
        if isinstance(node, str):
            if 'assets/img/' in node:
                refs.add(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for name in ('site.json', 'cases.json', 'products.json', 'pages.json', 'news.json'):
        path = os.path.join(CONT, name)
        if os.path.exists(path):
            walk(json.load(io.open(path, encoding='utf-8')))
    return refs


def main():
    facts, paths = load()
    problems = []

    # 1. 引用的图片都要在档案里
    refs = collect_refs()
    for ref in sorted(refs):
        if ref not in paths:
            problems.append('图片未登记进事实档案：%s' % ref)

    # 2. 案例页图集 alt 与档案一致
    cases = json.load(io.open(os.path.join(CONT, 'cases.json'), encoding='utf-8'))
    for case in cases['items']:
        for entry in case.get('gallery', []):
            image, alt = entry[0], entry[1]
            u = paths.get(image)
            if not u:
                problems.append('案例 %s 的图未登记：%s' % (case['slug'], image))
                continue
            expected = facts.get(u, '')
            if alt != expected:
                problems.append('案例 %s：%s 的 alt 与事实档案不一致\n      档案：%s\n      实际：%s'
                                % (case['slug'], os.path.basename(image), expected, alt))

    # 3. alt 质量：不能是文件名、不能过短
    def check_alt(label, alt):
        if not alt or not alt.strip():
            problems.append('%s 的 alt 为空' % label)
            return
        if len(alt.strip()) < 6:
            problems.append('%s 的 alt 过短：%s' % (label, alt))
        if re.search(r'\.(webp|png|jpe?g)$', alt, re.I):
            problems.append('%s 的 alt 是文件名不是描述：%s' % (label, alt))
        if alt.strip().endswith('.webp'):
            problems.append('%s 的 alt 是文件名不是描述：%s' % (label, alt))

    for case in cases['items']:
        for entry in case.get('gallery', []):
            check_alt('案例 %s' % case['slug'], entry[1])

    site = json.load(io.open(os.path.join(CONT, 'site.json'), encoding='utf-8'))
    check_alt('首页 hero', site['hero'].get('alt', ''))
    for index, slide in enumerate(site['hero'].get('slides', [])):
        check_alt('首页 hero 第 %d 张' % (index + 1), slide.get('alt', ''))

    print('检查图片 %d 张 | 事实档案 %d 条' % (len(refs), len(paths)))
    if problems:
        print('\n发现 %d 个问题：' % len(problems))
        for problem in problems:
            print('  ✗ %s' % problem)
        return 1
    print('\n✓ 每张图的 alt 都与事实档案一致')
    return 0


if __name__ == '__main__':
    sys.exit(main())
