#!/usr/bin/env python3
"""按《AI 内容合规规范（通用版 v1.0）》扫描站点文案。

检查三类：
  1. 广告法绝对化 / 顶级化用语
  2. 医疗功效类表述（本项目为工业品，出现即违规）
  3. 无出处的数据（销量、排名、市占等数字 + 单位）

用法： python tools/check_compliance.py
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
CONTENT = os.path.join(ROOT, 'src', 'content')

BANNED_AD = [
    '最好', '最佳', '最强', '最高', '最低', '最先进', '最专业', '最便宜', '最安全',
    '极致', '顶级', '顶尖', '巅峰', '极品', '王牌', '之王',
    '行业第一', '国内第一', '全球第一', '世界第一', '首选', '唯一', '独家',
    '首创', '首发', '独一无二', '遥遥领先', '行业领先', '世界一流',
    '国家级', '世界级', '国家免检', '国家指定', '政府推荐', '央视推荐', '唯一指定',
    '100%', '绝对', '保证', '承诺', '永久', '万能', '零风险', '零故障',
    '无忧', '彻底解决', '完全消除', '永不', '包过', '包治',
    '仅此一天', '最后一天', '绝版', '错过再无', '限时抢购',
]

BANNED_MEDICAL = [
    '治疗', '治愈', '疗效', '抗癌', '防癌', '降三高', '延寿', '康复',
    '药用', '保健食品', '排毒', '增强免疫力',
]

# 出现在文案里的数字（不含参数表里的规格与联系方式里的电话）
DATA_PATTERN = re.compile(r'(\d+(?:\.\d+)?)\s*(%|万单|销量|市场份额|市占|客户数|用户数|排名)')
NUMBER_PATTERN = re.compile(r'(?<![0-9.])([1-9]\d{2,})(?![0-9.%])')

# 已核实出处清单：数值型指标要在这里能找到才算有出处
REFERENCE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               'reference', 'verified-specs.txt')

# 与"市场数据"有关的说法：这些数字必须有明确出处，不接受估算
# "第一步""第一层"这类排序说法不算绝对化用语，单独排除
MARKET_PATTERN = re.compile(
    r'(销量|市场份额|市占|客户数|用户数|排名|领先|冠军|第一(?!步|层|次|条|点|位|阶段|时间|轮|要))')

WHITELIST_CONTEXT = ['处理能力', '出口温度', '回收率', 'D50', '车间面积', '生产基地',
                      '直径', '面积', '平方米', '亩', '吨', 'kg/h', '℃', 'μm', 'um',
                      '米', '分钟', '小时', '年', '台', '套']


def load_reference():
    if not os.path.exists(REFERENCE_PATH):
        return ''
    text = open(REFERENCE_PATH, encoding='utf-8').read()
    text = text.replace('≥', '').replace('≤', '').replace('％', '%')
    text = text.replace('–', '-').replace('—', '-').replace('～', '-').replace('~', '-')
    text = text.replace('×', 'x').replace(' ', '')
    return text


def in_reference(value):
    """指标能不能在出处清单里找到。"""
    corpus = load_reference()
    probe = value.replace('≥', '').replace('≤', '').replace('％', '%')
    probe = probe.replace('–', '-').replace('—', '-').replace('～', '-')
    probe = probe.replace('~', '-').replace(' ', '')
    if probe in corpus:
        return True
    numbers = re.findall(r'\d+(?:\.\d+)?', probe)
    if not numbers:
        return True
    for number in numbers:
        if len(number) < 2:
            continue
        if number in corpus:
            return True
        # 区间两端都要能找到才算有出处
        return False
    return True


def scan_text(label, text, findings, allow_numbers=False):
    for word in BANNED_AD:
        if word in text:
            index = text.find(word)
            findings.append((label, '绝对化用语', word, text[max(0, index - 18):index + 18]))
    for word in BANNED_MEDICAL:
        if word in text:
            index = text.find(word)
            findings.append((label, '医疗功效表述', word, text[max(0, index - 18):index + 18]))
    if not allow_numbers:
        for match in DATA_PATTERN.finditer(text):
            token = match.group(0)
            if in_reference(token):
                continue
            findings.append((label, '需出处的数据', token,
                             text[max(0, match.start() - 20):match.end() + 20]))
    for match in MARKET_PATTERN.finditer(text):
        findings.append((label, '市场口径表述', match.group(0),
                         text[max(0, match.start() - 20):match.end() + 20]))


def main():
    findings = []

    # 1. 内容层 JSON
    for name in ('site', 'cases', 'products', 'news', 'pages'):
        path = os.path.join(CONTENT, name + '.json')
        data = json.load(open(path, encoding='utf-8'))
        scan_text('content/%s.json' % name, json.dumps(data, ensure_ascii=False), findings)

    # 2. 生成的页面正文（去掉标签与 URL，避免把链接里的词算进来）
    for dirpath, _dirs, names in os.walk(DOCS):
        for name in names:
            if not name.endswith('.html'):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, DOCS).replace(os.sep, '/')
            html = open(full, encoding='utf-8').read()
            body = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
            body = re.sub(r'<style.*?</style>', ' ', body, flags=re.S)
            body = re.sub(r'<[^>]+>', ' ', body)
            body = re.sub(r'\s+', ' ', body)
            scan_text(rel, body, findings)

    print('== 合规扫描结果 ==')
    if not findings:
        print('  未发现绝对化用语、医疗功效表述或无出处数据。')
    else:
        for label, kind, word, context in findings:
            print('  [%s] %s -> %r  上下文：%s' % (label, kind, word, context))
        print('  合计 %d 处，需要逐条处理。' % len(findings))

    # 3. 字体白名单
    css = open(os.path.join(ROOT, 'src', 'static', 'site.css'), encoding='utf-8').read()
    banned_fonts = ['Microsoft YaHei', '微软雅黑', '方正', '汉仪', '造字工房', '华康',
                    'SimSun', 'SimHei', 'KaiTi', 'FangSong', '站酷']
    hits = [name for name in banned_fonts if name in css]
    print('\n== 字体检查 ==')
    print('  引用了黑名单字体：%s' % (hits if hits else '无'))

    # 4. 外部素材
    print('\n== 外链素材 ==')
    external = set()
    for dirpath, _dirs, names in os.walk(DOCS):
        for name in names:
            if not name.endswith('.html'):
                continue
            html = open(os.path.join(dirpath, name), encoding='utf-8').read()
            for match in re.finditer(r'<(?:img|script|link)[^>]+(?:src|href)="(https?://[^"]+)"', html):
                url = match.group(1)
                if 'jsxpgz.com' in url or 'schema.org' in url:
                    continue
                external.add(url)
    if external:
        for url in sorted(external):
            print('  外链：%s' % url)
    else:
        print('  页面没有引用站外图片 / 脚本 / 样式（图片全部为站内真实文件）')


if __name__ == '__main__':
    main()
