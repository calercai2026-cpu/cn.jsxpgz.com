#!/usr/bin/env python3
"""按图片事实档案重写站点所有图片 alt，并重选与画面匹配的图集。

背景：初版 alt 是按"设备词 + 部件"想象写的，与照片实际内容不符（例如把
车间里的卧式筒体写成"喷雾干燥塔出料锥体"）。本脚本把 alt 的唯一依据换成
tools/reference/image-facts.txt —— 那里逐张记录了每个独立画面的真实内容。

同时按画面匹配重选图集：某个物料页只放画面上确实是该类设备的照片。

用法： python tools/apply_image_facts.py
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


def load_facts():
    """读出 U 编号 → alt 文本，以及 路径 → U 编号。

    alt 的唯一来源是 tools/reference/image-facts.txt，脚本里不再另存一份，
    避免两处文字不一致。
    """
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


# 每个 U 编号的 alt 文本一律从 tools/reference/image-facts.txt 读取，
# 这里是空占位，避免脚本里出现第二份文案副本。
ALT_BY_U = {}

# 物料页图集重选：只放画面上确实是该类设备的照片。
# 目录内照片经内容哈希去重后，很多是同一批通用设备照；
# 这里按"画面主体是否匹配该物料页主题"来挑，不按目录名机械全收。
#
# 说明：case 的 gallery 字段是 [路径, alt] 二元组。
GALLERY_BY_SLUG = {
    # 磷酸铁锂喷雾干燥：喷雾塔 / 旋风分离器 / 工艺流程图
    'lfp-spray-drying': [
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_02.webp',   # U24 喷雾塔
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_03.webp',   # U37 喷雾塔另一角度
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_02_2.webp',  # U36 塔上部近景
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_04.webp',   # U25 旋风分离器
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_03_2.webp',  # U38 锥形设备群
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_04_2.webp',  # U39 锥体与爬梯
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_05.webp',   # U26 流程图
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_05_2.webp',  # U40 立式主机
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_06.webp',   # U27 卧式筒体全景
    ],
    # 碳酸锂干燥回转窑：回转窑筒体 / 窑头 / 流程图
    'lithium-carbonate-kiln': [
        'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_02.webp',   # U19 成品区
        'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_04.webp',   # U21 平板车
        'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_05.webp',   # U22 流程图
        'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_06.webp',   # U17 车间大设备
        'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_07.webp',   # U18 锥形设备
        'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_09.webp',   # U15 平板车待发运
    ],
    # 脱电解液回转干燥：窑头 / 筒体调试 / 平台
    'electrolyte-removal-drying': [
        'assets/img/脱电解液回转干燥/脱电解液回转干燥_02.webp',   # U20
        'assets/img/脱电解液回转干燥/脱电解液回转干燥_04.webp',   # U28 窑头
        'assets/img/脱电解液回转干燥/脱电解液回转干燥_05.webp',   # U29 调试
        'assets/img/脱电解液回转干燥/脱电解液回转干燥_06.webp',   # U30 端部
        'assets/img/脱电解液回转干燥/脱电解液回转干燥_08.webp',   # U17 车间
        'assets/img/脱电解液回转干燥/脱电解液回转干燥_09.webp',   # U18
    ],
    # 电池回收热解炉：炉体 / 端部 / 待发运
    'battery-recovery-pyrolysis': [
        'assets/img/电池回收热解炉/电池回收热解炉_02.webp',   # U15
        'assets/img/电池回收热解炉/电池回收热解炉_04.webp',   # U16 户外
        'assets/img/电池回收热解炉/电池回收热解炉_06.webp',   # U17
        'assets/img/电池回收热解炉/电池回收热解炉_07.webp',   # U18
        'assets/img/电池回收热解炉/电池回收热解炉_08.webp',   # U19
        'assets/img/电池回收热解炉/电池回收热解炉_09.webp',   # U20
    ],
    # 分子筛催化剂生产线：锥形设备 / 流程图 / 三维渲染
    'molecular-sieve-flash-kiln': [
        'assets/img/（分子筛催化剂）闪蒸干燥+回转窑生产线/（分子筛催化剂）闪蒸干燥+回转窑生产线_02.webp',  # U32
        'assets/img/（分子筛催化剂）闪蒸干燥+回转窑生产线/（分子筛催化剂）闪蒸干燥+回转窑生产线_05.webp',  # U33
        'assets/img/（分子筛催化剂）闪蒸干燥+回转窑生产线/（分子筛催化剂）闪蒸干燥+回转窑生产线_04.webp',  # U23
        'assets/img/（分子筛催化剂）闪蒸干燥+回转窑生产线/（分子筛催化剂）闪蒸干燥+回转窑生产线_06.webp',  # U34
        'assets/img/（分子筛催化剂）闪蒸干燥+回转窑生产线/（分子筛催化剂）闪蒸干燥+回转窑生产线_03.webp',  # U49
    ],
    # 加氢催化剂生产线：锥形设备 / 流程图 / 三维渲染
    'hydrotreating-catalyst-line': [
        'assets/img/（加氢催化剂）喷雾干燥+回转窑生产线/（加氢催化剂）喷雾干燥+回转窑生产线_02.webp',  # U33
        'assets/img/（加氢催化剂）喷雾干燥+回转窑生产线/（加氢催化剂）喷雾干燥+回转窑生产线_02_2.webp',  # U47
        'assets/img/（加氢催化剂）喷雾干燥+回转窑生产线/（加氢催化剂）喷雾干燥+回转窑生产线_03.webp',  # U48
        'assets/img/（加氢催化剂）喷雾干燥+回转窑生产线/（加氢催化剂）喷雾干燥+回转窑生产线_05.webp',  # U35
        'assets/img/（加氢催化剂）喷雾干燥+回转窑生产线/（加氢催化剂）喷雾干燥+回转窑生产线_06.webp',  # U32
        'assets/img/（加氢催化剂）喷雾干燥+回转窑生产线/（加氢催化剂）喷雾干燥+回转窑生产线_07.webp',  # U34
    ],
    # PVDF 专用闪蒸：管道 / 除尘器 / 户外平台
    'pvdf-flash-dryer': [
        'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_02.webp',   # U0
        'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_04.webp',   # U1
        'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_05.webp',   # U2
        'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_06.webp',   # U3
    ],
    # 污泥烘干机：卧式筒体各角度
    'sludge-dryer': [
        'assets/img/污泥烘干机-桨叶烘干机、圆盘烘干机/污泥烘干机-桨叶烘干机、圆盘烘干机_02.webp',  # U11
        'assets/img/污泥烘干机-桨叶烘干机、圆盘烘干机/污泥烘干机-桨叶烘干机、圆盘烘干机_03.webp',  # U12
        'assets/img/污泥烘干机-桨叶烘干机、圆盘烘干机/污泥烘干机-桨叶烘干机、圆盘烘干机_04.webp',  # U13
        'assets/img/污泥烘干机-桨叶烘干机、圆盘烘干机/污泥烘干机-桨叶烘干机、圆盘烘干机_05.webp',  # U14
    ],
    # 油泥热脱附回转窑：户外 / 车间
    'oil-sludge-pyrolysis': [
        'assets/img/油泥热脱附回转窑/油泥热脱附回转窑_02.webp',   # U5 户外
        'assets/img/油泥热脱附回转窑/油泥热脱附回转窑_04.webp',   # U4 车间
        'assets/img/油泥热脱附回转窑/油泥热脱附回转窑_06.webp',   # U6 端部
    ],
    # 废盐资源化回转窑：车间 / 户外 / 端部
    'waste-salt-kiln': [
        'assets/img/废盐资源化回转窑/废盐资源化回转窑_02.webp',   # U4
        'assets/img/废盐资源化回转窑/废盐资源化回转窑_03.webp',   # U5
        'assets/img/废盐资源化回转窑/废盐资源化回转窑_06.webp',   # U6
    ],
}

# 缩略图（thumb）重选：卡片图必须与卡片主题一致。
THUMB_BY_SLUG = {
    'lfp-spray-drying': 'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_02.webp',
    'lithium-carbonate-kiln': 'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_02.webp',
    'electrolyte-removal-drying': 'assets/img/脱电解液回转干燥/脱电解液回转干燥_04.webp',
    'battery-recovery-pyrolysis': 'assets/img/电池回收热解炉/电池回收热解炉_06.webp',
    'molecular-sieve-flash-kiln':
        'assets/img/（分子筛催化剂）闪蒸干燥+回转窑生产线/（分子筛催化剂）闪蒸干燥+回转窑生产线_02.webp',
    'hydrotreating-catalyst-line':
        'assets/img/（加氢催化剂）喷雾干燥+回转窑生产线/（加氢催化剂）喷雾干燥+回转窑生产线_02.webp',
    'pvdf-flash-dryer': 'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_06.webp',
    'sludge-dryer': 'assets/img/污泥烘干机-桨叶烘干机、圆盘烘干机/污泥烘干机-桨叶烘干机、圆盘烘干机_03.webp',
    'oil-sludge-pyrolysis': 'assets/img/油泥热脱附回转窑/油泥热脱附回转窑_02.webp',
    'waste-salt-kiln': 'assets/img/废盐资源化回转窑/废盐资源化回转窑_02.webp',
}

# 额外补充图同样登记在事实档案里（U36-U49），脚本内不再另存一份文案。
EXTRA_ALT = {}

# 首页 hero：必须与"喷雾干燥机"这一主题画面相符。
# 原 _06 是车间卧式筒体（U27），已改为真正的喷雾塔 _02（U24）。
HERO_IMAGE = 'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_02.webp'

HERO_SLIDES = [
    {
        'image': 'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_02.webp',
        'title': '喷雾干燥 · 闪蒸干燥 · 回转焙烧',
        'caption': '面向锂电正极材料、催化剂与环保物料的成套装备。',
        'alt_u': 'U24',
    },
    {
        'image': 'assets/img/脱电解液回转干燥/脱电解液回转干燥_04.webp',
        'title': '电池回收干燥与热解',
        'caption': '脱电解液回转干燥与热解炉成套方案。',
        'alt_u': 'U28',
    },
    {
        'image': 'assets/img/废盐资源化回转窑/废盐资源化回转窑_03.webp',
        'title': '废盐资源化回转窑',
        'caption': '连续式回转气氛炉处理高含盐固废。',
        'alt_u': 'U5',
    },
]

# 产品页图集重选
PRODUCT_GALLERY = {
    'centrifugal-spray-dryer': [
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_02.webp',
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_04.webp',
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_03.webp',
    ],
    'pressure-spray-dryer': [
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_05.webp',
        'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_02_2.webp',
    ],
    'rotary-flash-dryer': [
        'assets/img/旋转闪蒸干燥机/旋转闪蒸干燥机_03.webp',
        'assets/img/旋转闪蒸干燥机/旋转闪蒸干燥机_06.webp',
        'assets/img/旋转闪蒸干燥机/旋转闪蒸干燥机_09.webp',
    ],
    'continuous-rotary-kiln': [
        'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_06.webp',
        'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_07.webp',
    ],
    'rotary-atmosphere-kiln': [
        'assets/img/废盐资源化回转窑/废盐资源化回转窑_03.webp',
        'assets/img/废盐资源化回转窑/废盐资源化回转窑_02.webp',
    ],
    'closed-loop-spray-system': [
        'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_06.webp',
        'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_04.webp',
    ],
    'paddle-dryer': [
        'assets/img/污泥烘干机-桨叶烘干机、圆盘烘干机/污泥烘干机-桨叶烘干机、圆盘烘干机_03.webp',
        'assets/img/污泥烘干机-桨叶烘干机、圆盘烘干机/污泥烘干机-桨叶烘干机、圆盘烘干机_04.webp',
    ],
    'baghouse-dust-collector': [
        'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_04.webp',
        'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_02.webp',
    ],
}

# 分类缩略图
CATEGORY_THUMB = {
    'spray-drying': 'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_02.webp',
    'flash-drying': 'assets/img/旋转闪蒸干燥机/旋转闪蒸干燥机_03.webp',
    'calcination': 'assets/img/碳酸锂干燥回转窑/碳酸锂干燥回转窑_06.webp',
    'closed-loop': 'assets/img/PVDF专用闪蒸干燥机/PVDF专用闪蒸干燥机_06.webp',
    'special-equipment': 'assets/img/污泥烘干机-桨叶烘干机、圆盘烘干机/污泥烘干机-桨叶烘干机、圆盘烘干机_03.webp',
}

# 资讯缩略图
NEWS_THUMB = {
    0: 'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_02.webp',
    1: 'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_04.webp',
    2: 'assets/img/磷酸铁旋转闪蒸干燥_+_回转焙烧窑生产线/磷酸铁旋转闪蒸干燥_+_回转焙烧窑生产线_06.webp',
    3: 'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_03.webp',
    4: 'assets/img/磷酸铁锂喷雾干燥机组/磷酸铁锂喷雾干燥机组_05.webp',
    5: 'assets/img/旋转闪蒸干燥机/旋转闪蒸干燥机_05.webp',
    6: 'assets/img/脱电解液回转干燥/脱电解液回转干燥_05.webp',
}


def alt_for(path, u_map):
    """按路径取 alt：alt 文本只来自事实档案。"""
    u = u_map.get(path)
    if u and u in ALT_BY_U:
        return ALT_BY_U[u]
    return None


def main():
    facts, u_map = load_facts()
    ALT_BY_U.update(facts)
    missing_u = sorted(set(u_map.values()) - set(ALT_BY_U))
    if missing_u:
        print('缺少 alt 的编号：', missing_u)
        return 1

    changed = []

    # ---- site.json：hero 与 slides
    path = os.path.join(CONT, 'site.json')
    site = json.load(io.open(path, encoding='utf-8'))
    hero = site['hero']
    hero['image'] = HERO_IMAGE
    hero['alt'] = ALT_BY_U[u_map[HERO_IMAGE]]
    slides = []
    for slide in HERO_SLIDES:
        item = dict(slide)
        item['alt'] = ALT_BY_U[item.pop('alt_u')]
        slides.append(item)
    hero['slides'] = slides
    changed.append('site.json hero/slides')
    json.dump(site, io.open(path, 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=1)

    # ---- cases.json：图集重选 + alt 重写 + thumb 重选
    path = os.path.join(CONT, 'cases.json')
    cases = json.load(io.open(path, encoding='utf-8'))
    for case in cases['items']:
        slug = case['slug']
        gallery = GALLERY_BY_SLUG.get(slug)
        if gallery:
            rows = []
            for image in gallery:
                alt = alt_for(image, u_map)
                if alt is None:
                    print('  ! 没有 alt：', image)
                    continue
                rows.append([image, alt])
            case['gallery'] = rows
        thumb = THUMB_BY_SLUG.get(slug)
        if thumb:
            case['thumb'] = thumb
    changed.append('cases.json gallery/thumb')
    json.dump(cases, io.open(path, 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=1)

    # ---- products.json：图集 + 分类缩略图
    path = os.path.join(CONT, 'products.json')
    products = json.load(io.open(path, encoding='utf-8'))
    for category in products['categories']:
        thumb = CATEGORY_THUMB.get(category['slug'])
        if thumb:
            category['thumb'] = thumb
    for item in products['items']:
        gallery = PRODUCT_GALLERY.get(item['slug'])
        if gallery:
            item['gallery'] = gallery
    changed.append('products.json gallery/thumb')
    json.dump(products, io.open(path, 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=1)

    # ---- news.json：缩略图
    path = os.path.join(CONT, 'news.json')
    news = json.load(io.open(path, encoding='utf-8'))
    for index, item in enumerate(news['items']):
        thumb = NEWS_THUMB.get(index)
        if thumb:
            item['thumb'] = thumb
    changed.append('news.json thumb')
    json.dump(news, io.open(path, 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=1)

    print('已更新：', '；'.join(changed))

    # ---- 校验：所有引用的图片路径都在档案里，且都有 alt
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
        walk(json.load(io.open(os.path.join(CONT, name), encoding='utf-8')))

    unknown = [p for p in sorted(refs)
               if p not in u_map]
    print('引用图片 %d 张；档案未覆盖 %d 张' % (len(refs), len(unknown)))
    for p in unknown:
        print('   未覆盖：', p)
    return 0


if __name__ == '__main__':
    sys.exit(main())
