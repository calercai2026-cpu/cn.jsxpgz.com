#!/usr/bin/env python3
"""把站点里出现的具体技术指标，回老站备份里找出处。

合规规范要求：技术指标必须有出处，不能凭空写。
这个脚本把 src/content 里的数字片段拿到备份目录里比对，
列出"站点写了但老站找不到"的项，供人工判断。
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP = r'D:\xpdrying 网站备份'
CONTENT = os.path.join(ROOT, 'src', 'content')

# 只查"看起来像技术指标"的数字片段
PATTERN = re.compile(
    r'(≥\s*\d+(?:\.\d+)?\s*%|\d+(?:\.\d+)?\s*[–\-~]\s*\d+(?:\.\d+)?\s*%'
    r'|\d+(?:\.\d+)?\s*%[^\n，。；"]{0,12}'
    r'|\d+(?:\.\d+)?\s*(?:μm|um|mm|m|米|吨|kg/h|℃|MPa|kPa|rpm|kg)'
    r'|\d+(?:\.\d+)?\s*[–\-~]\s*\d+(?:\.\d+)?\s*(?:μm|um|mm|米|吨|kg/h|℃|MPa|kPa))')


def collect_text():
    chunks = []
    for name in ('site', 'cases', 'products', 'news', 'pages'):
        path = os.path.join(CONTENT, name + '.json')
        chunks.append(open(path, encoding='utf-8').read())
    return '\n'.join(chunks)


def backup_corpus():
    parts = []
    for dirpath, _dirs, names in os.walk(BACKUP):
        for name in names:
            if name.lower().endswith(('.html', '.htm', '.txt', '.xml', '.json', '.css')):
                full = os.path.join(dirpath, name)
                try:
                    parts.append(open(full, encoding='utf-8', errors='ignore').read())
                except Exception:
                    pass
    return '\n'.join(parts)


def normalize(text):
    text = text.replace('≥', '').replace('≤', '').replace('–', '-').replace('—', '-')
    text = text.replace('～', '-').replace('~', '-').replace('，', ',')
    text = re.sub(r'\s+', '', text)
    return text


def main():
    site_text = collect_text()
    corpus = normalize(backup_corpus())
    print('老站备份文本量：%d 字符' % len(corpus))

    values = sorted(set(PATTERN.findall(site_text)))
    missing = []
    for value in values:
        probe = normalize(value)
        # 取数字主体做匹配，"≥95%" 与 "95%" 视为同一条
        numbers = re.findall(r'\d+(?:\.\d+)?', probe)
        if not numbers:
            continue
        if probe and probe in corpus:
            continue
        hit = any(num in corpus for num in numbers if len(num) >= 2)
        if not hit:
            missing.append(value)

    print('\n== 在老站备份里没找到出处的指标 ==')
    if not missing:
        print('  （全部有出处）')
    for value in missing:
        print('   ', value)
    print('\n共 %d 个指标片段，其中 %d 个未在备份里直接命中（需人工确认来源）'
          % (len(values), len(missing)))


if __name__ == '__main__':
    main()
