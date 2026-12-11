#!/usr/bin/env python3
"""Page renderers for the Chinese Xinpu Drying site.

The case (material) pages are the core of the site: one page per material,
with a gallery of images whose alt text names the subject and its state,
a parameter table and a self-contained FAQ. That is the model the leading
competitor uses, with the technical layer the competitor is missing added.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import (  # noqa: E402
    BASE, BUILD_DATE, asset, breadcrumb, case_card, clip, esc, faq_block,
    faq_ld, html_to_text, icon, img_abs, img_tag, jsonld, media, news_card,
    organization_ld, page_head, product_card, root_for, section_head, url,
    website_ld, write, breadcrumb_ld, spec_table, cases, products, news,
    site, cases_by_industry, INDUSTRY_BY_SLUG,
)


def shell(root, title, description, canonical_path, body, ld_blocks=(),
          og_image=None, og_type='website', file_path=None, active=''):
    """The page frame. Every page gets a canonical link, an OG block and the
    organization and website JSON-LD.

    file_path is the path of the page inside docs/ and determines the
    relative root, so a page three directories deep links back to the site
    root correctly. active marks the top-level navigation entry to highlight.
    """
    if file_path:
        root = root_for_path(file_path)
    og = og_image or 'assets/img/logo-white.png'
    ld_extra = ''.join(jsonld(b) for b in ld_blocks)
    head_extra = '''
    <link rel="canonical" href="%s">
    <meta property="og:type" content="%s">
    <meta property="og:site_name" content="%s">
    <meta property="og:title" content="%s">
    <meta property="og:description" content="%s">
    <meta property="og:url" content="%s">
    <meta property="og:image" content="%s">
    <meta property="og:locale" content="zh_CN">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="%s">
    <meta name="twitter:description" content="%s">
    <meta name="twitter:image" content="%s">
    %s''' % (
        esc(BASE + '/' + canonical_path.lstrip('/')),
        esc(og_type), esc(site['short_name']), esc(title), esc(description),
        esc(BASE + '/' + canonical_path.lstrip('/')),
        esc(BASE + '/' + og.lstrip('/')) if og.startswith('assets/') else esc(og),
        esc(title), esc(description),
        esc(BASE + '/' + og.lstrip('/')) if og.startswith('assets/') else esc(og),
        ld_extra,
    )
    return '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>%s</title>
  <meta name="description" content="%s">
  <meta name="keywords" content="%s">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="stylesheet" href="%s">
  <link rel="icon" href="%s" type="image/png">%s
</head>
<body>
  <a class="skip-link" href="#main">跳到主要内容</a>
  %s
  <main id="main">%s</main>
  %s
  <script src="%s" defer></script>
</body>
</html>''' % (
        esc(title), esc(description), esc(site.get('meta_keywords', '')),
        esc(asset(root, 'assets/css/site.css')), esc(asset(root, 'assets/img/favicon.png')),
        head_extra,
        header_html(root, active), body, footer_html(root),
        esc(asset(root, 'assets/js/site.js')),
    )


def header_html(root, active=''):
    from lib import header
    return header(root, active)


def footer_html(root):
    from lib import footer
    return footer(root)


def root_for_path(url_path):
    """The relative root for a page that is written to this file path.

    index.html                    -> ''
    about/index.html              -> '../'
    cases/lithium/index.html      -> '../../'
    cases/lithium/lfp/index.html  -> '../../../'
    """
    path = url_path.replace('\\', '/').strip('/')
    if not path:
        return ''
    depth = path.count('/')
    return '../' * depth


# ------------------------------------------------------------------ home

def featured_cases(limit=8):
    """首页精选。

    逐行业各取一条，保证首屏不会连着出现八个同行业的物料，
    也能让访客一眼看到公司覆盖的行业范围。
    """
    picked = []
    for industry in cases['industries']:
        rows = cases_by_industry.get(industry['slug']) or []
        if rows:
            picked.append(rows[0])
    rest = [row for row in cases['items'] if row not in picked]
    return (picked + rest)[:limit]


def home():
    root = ''
    title = '喷雾干燥机_闪蒸干燥机_回转焙烧炉-江苏鑫普干燥工程科技有限公司'
    desc = ('江苏鑫普干燥工程科技有限公司专注锂电与新能源材料干燥焙烧装备，'
            '提供离心喷雾干燥机、旋转闪蒸干燥机、回转焙烧炉、闭路循环干燥系统，'
            '服务锂电正极材料、催化剂、氟化工与环保行业，支持按物料定制。')
    featured = featured_cases(8)
    body = '''<section class="hero">
  <div class="container hero-inner">
    <div class="hero-copy">
      <p class="eyebrow">干燥与焙烧装备制造商</p>
      <h1>喷雾干燥机 · 闪蒸干燥机 · 回转焙烧炉</h1>
      <p class="lead">面向磷酸铁锂、磷酸锰铁锂、碳酸锂等新能源材料，以及催化剂、氟化工与环保物料，
      提供从来料试验、工艺设计到设备交付与调试的成套装备。</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="%s">查看工程案例</a>
        <a class="btn btn-ghost" href="%s">产品中心</a>
      </div>
      <dl class="hero-stats">
        <div><dt>生产基地</dt><dd>268 亩</dd></div>
        <div><dt>车间面积</dt><dd>85000 余平方米</dd></div>
        <div><dt>设备规格</dt><dd>喷雾干燥塔直径至 18 米</dd></div>
      </dl>
    </div>
    <div class="hero-media">
      %s
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    %s
    <div class="grid grid-4">
      %s
    </div>
  </div>
</section>

<section class="section section--alt">
  <div class="container">
    %s
    <div class="grid grid-3">
      %s
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    %s
    <div class="grid grid-3">
      %s
    </div>
  </div>
</section>''' % (
        url(root, 'cases/'), url(root, 'products/'),
        img_tag(root, site['hero']['image'], site['hero']['alt'], priority=True,
                cls='hero-img'),
        section_head('按物料选型', '工程案例',
                     '每个物料对应一套工艺路线与装备配置，以下为常见物料的干燥与焙烧方案。',
                     link=(url(root, 'cases/'), '全部案例')),
        ''.join(case_card(root, c) for c in featured),
        section_head('核心设备', '产品中心',
                     '喷雾干燥、闪蒸干燥、回转焙烧与闭路循环四大装备系列。',
                     link=(url(root, 'products/'), '全部产品')),
        ''.join(product_card(root, p) for p in products['items'][:6]),
        section_head('技术资讯', '最新动态',
                     '围绕物料特性、设备选型与交付过程的工程记录。',
                     link=(url(root, 'news/'), '全部资讯')),
        ''.join(news_card(root, a) for a in news['items'][:3]),
    )
    ld = [organization_ld(), website_ld(),
          {'@context': 'https://schema.org', '@type': 'ItemList',
           'itemListElement': [
               {'@type': 'ListItem', 'position': i + 1, 'name': c['title'],
                'url': 'https://cn.jsxpgz.com/cases/%s/%s/' % (c['industry'], c['slug'])}
               for i, c in enumerate(cases['items'][:8])]}]
    return shell(root, title, desc, 'index.html', body, ld)


# ------------------------------------------------------------------ cases

def cases_index():
    root = '../'
    title = '工程案例-按物料干燥与焙烧方案-江苏鑫普干燥'
    desc = '江苏鑫普干燥按物料划分工程案例，覆盖磷酸铁锂、碳酸锂、电池回收、催化剂、污泥与废盐等物料的干燥焙烧工艺路线。'
    body = ['<section class="page-head"><div class="container">',
            '<p class="eyebrow">工程案例</p><h1>按物料的干燥与焙烧方案</h1>',
            '<p class="lead">不同物料的含水率、热敏性、粒径要求与后续工序差异很大，'
            '选型前先确定物料，再确定设备组合。以下按行业与物料列出已完成的项目。</p>',
            '</div></section>']
    for ind in cases['industries']:
        body.append('''<section class="section%s">
  <div class="container">
    %s
    <div class="grid grid-3">
      %s
    </div>
  </div>
</section>''' % (
            ' section--alt' if ind['index'] % 2 else '',
            section_head(ind['kicker'], ind['name'], ind['summary'],
                         link=(url(root, 'cases/%s/' % ind['slug']), '查看该行业全部案例')),
            ''.join(case_card(root, c) for c in cases_by_industry[ind['slug']])))
    ld = [organization_ld(), website_ld()]
    return shell(root, title, desc, 'cases/index.html', ''.join(body), ld, active='cases')


def industry_page(ind):
    root = '../../'
    title = '%s干燥设备与工艺方案-江苏鑫普干燥' % ind['name']
    desc = ind['meta_description']
    items = cases_by_industry[ind['slug']]
    body = [page_head(root, [('首页', ''), ('工程案例', 'cases/'), (ind['name'], '')],
                      ind['kicker'], ind['name'], ind['summary'])]
    body.append('''<section class="section">
  <div class="container">
    %s
    <div class="grid grid-3">
      %s
    </div>
  </div>
</section>''' % (
        section_head('物料方案', '本行业的物料与工艺路线',
                     '每个物料页给出工艺原理、适用参数与案例实拍。'),
        ''.join(case_card(root, c) for c in items)))
    body.append('''<section class="section section--alt">
  <div class="container">
    %s
    <div class="prose">%s</div>
  </div>
</section>''' % (section_head('行业说明', '关于%s' % ind['name']),
                 ''.join('<p>%s</p>' % esc(p) for p in ind['body'])))
    ld = [organization_ld(), website_ld(),
          breadcrumb_ld([('首页', ''), ('工程案例', 'cases/'), (ind['name'], 'cases/%s/' % ind['slug'])])]
    return shell(root, title, desc, 'cases/%s/index.html' % ind['slug'], ''.join(body), ld,
                 active='cases')


def case_page(case):
    root = '../../../'
    ind = INDUSTRY_BY_SLUG[case['industry']]
    path = 'cases/%s/%s/' % (case['industry'], case['slug'])
    title = case['title'] + '-江苏鑫普干燥'
    desc = case['meta_description']

    gallery = []
    for i, (path_key, alt) in enumerate(case['gallery']):
        gallery.append('<figure class="gallery-item"><a href="%s" class="gallery-link">%s</a>'
                       '<figcaption>%s</figcaption></figure>'
                       % (esc(img_abs(path_key)),
                          img_tag(root, path_key, alt, cls='gallery-img'),
                          esc(alt)))
    gallery_html = ('<div class="gallery">%s</div>' % ''.join(gallery)) if gallery else ''

    params_html = spec_table(case['params']) if case.get('params') else ''
    faq_html = faq_block(case['faq']) if case.get('faq') else ''

    sections = []
    for sec in case['sections']:
        paragraphs = ''.join('<p>%s</p>' % esc(p) for p in sec['paragraphs'])
        bullets = ''
        if sec.get('bullets'):
            bullets = '<ul class="feature-list">%s</ul>' % ''.join(
                '<li>%s</li>' % esc(b) for b in sec['bullets'])
        sections.append('''<section class="section">
  <div class="container">
    <h2>%s</h2>
    %s
    %s
  </div>
</section>''' % (esc(sec['title']), paragraphs, bullets))

    related = [c for c in cases_by_industry[case['industry']] if c['slug'] != case['slug']]
    related_html = ''
    if related:
        related_html = '''<section class="section section--alt">
  <div class="container">
    %s
    <div class="grid grid-3">
      %s
    </div>
  </div>
</section>''' % (
            section_head('相关案例', '同行业的其他物料方案'),
            ''.join(case_card(root, c) for c in related[:6]))

    body = [page_head(root, [('首页', ''), ('工程案例', 'cases/'),
                             (ind['name'], 'cases/%s/' % ind['slug']), (case['short_title'], '')],
                      ind['name'], case['title'], case['summary'])]
    if gallery_html:
        body.append('''<section class="section">
  <div class="container">
    <h2>%s</h2>
    %s
  </div>
</section>''' % (esc(case.get('gallery_title', '设备与现场实拍')), gallery_html))
    body.extend(sections)
    if params_html:
        body.append('''<section class="section section--alt">
  <div class="container">
    <h2>%s</h2>
    <p class="lead">%s</p>
    %s
  </div>
</section>''' % (esc(case.get('params_title', '核心技术参数')),
                     esc(case.get('params_note', '')), params_html))
    if faq_html:
        body.append('''<section class="section">
  <div class="container">
    <h2>%s</h2>
    %s
  </div>
</section>''' % (esc(case.get('faq_title', '常见问题')), faq_html))
    body.append(related_html)
    body.append('''<section class="section section--cta">
  <div class="container">
    %s
  </div>
</section>''' % '''<div class="cta">
  <h2>需要针对您的物料做一次选型？</h2>
  <p>提供物料的含水率、固含量、目标粒径与产量，我们可以先做来料试验再给配置建议。</p>
  <a class="btn btn-primary" href="%s">获取报价</a>
</div>''' % url(root, 'contact/#inquiry'))

    ld = [organization_ld(), website_ld(),
          breadcrumb_ld([('首页', ''), ('工程案例', 'cases/'),
                         (ind['name'], 'cases/%s/' % ind['slug']),
                         (case['short_title'], path)]),
          __import__('lib').case_ld(case)]
    if case.get('faq'):
        ld.append(faq_ld(case['faq']))
    return shell(root, title, desc, path, ''.join(body), ld,
                 og_image=case['gallery'][0][0] if case.get('gallery') else None,
                 og_type='article', active='cases')
