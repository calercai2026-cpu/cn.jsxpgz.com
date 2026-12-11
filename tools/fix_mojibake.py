#!/usr/bin/env python3
"""修复内容 JSON 里的乱码字符。

背景：早期用 PowerShell 写 JSON 时控制台编码把中文写坏了，留下
  * short_title 变成 '????'
  * 正文中出现 U+FFFD 替换符

本脚本按上下文逐条改正文，不做通用猜测。

用法： python tools/fix_mojibake.py
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'src', 'content', 'cases.json')

# short_title：按案例 slug 给回正确名字
SHORT_TITLES = {
    'lfp-spray-drying': '磷酸铁锂',
    'lithium-carbonate-kiln': '碳酸锂',
    'electrolyte-removal-drying': '电池回收脱电解液',
    'battery-recovery-pyrolysis': '电池回收热解',
    'molecular-sieve-flash-kiln': '分子筛催化剂',
    'hydrotreating-catalyst-line': '加氢催化剂',
    'pvdf-flash-dryer': 'PVDF',
    'sludge-dryer': '工业污泥',
    'oil-sludge-pyrolysis': '油泥',
    'waste-salt-kiln': '废盐资源化',
}

# 替换符：按上下文补回被写坏的那几个字。
# 损坏发生在字节层，替换符个数与实际字数不对应，所以按"匹配整段"来替换，
# 不依赖替换符的个数。
import re  # noqa: E402

REPLACEMENTS = [
    (re.compile(r'粉体的粒径、松密度与残�+在一定范围内'),
     '粉体的粒径、松密度与残余水分在一定范围内'),
    (re.compile(r'一是防止空气进入造成金属氧化，�+是控制可燃热解气的浓度避免超限'),
     '一是防止空气进入造成金属氧化，二是控制可燃热解气的浓度避免超限'),
    (re.compile(r'尾气中可能含有氨、硫化氢等有�+气体'),
     '尾气中可能含有氨、硫化氢等有害气体'),
]


def main():
    data = json.load(io.open(PATH, encoding='utf-8'))
    changed = []

    for case in data['items']:
        slug = case['slug']
        wanted = SHORT_TITLES.get(slug)
        if wanted and case.get('short_title') != wanted:
            changed.append('%s.short_title: %r -> %r'
                           % (slug, case.get('short_title'), wanted))
            case['short_title'] = wanted

    # 全文替换 U+FFFD
    def fix(node, trail):
        if isinstance(node, str):
            if '�' not in node:
                return node
            for pattern, fixed in REPLACEMENTS:
                node = pattern.sub(fixed, node)
            if '�' in node:
                raise SystemExit('还有未处理的替换符：%s' % node[:80])
            changed.append(trail)
            return node
        if isinstance(node, dict):
            for key in list(node):
                node[key] = fix(node[key], trail + '.' + key)
            return node
        if isinstance(node, list):
            for index in range(len(node)):
                node[index] = fix(node[index], trail + '[%d]' % index)
            return node
        return node

    data = fix(data, '')

    json.dump(data, io.open(PATH, 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=1)

    print('修复 %d 处：' % len(changed))
    for item in changed:
        print('  · %s' % item)
    return 0


if __name__ == '__main__':
    sys.exit(main())
