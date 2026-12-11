#!/usr/bin/env python3
"""Renderers for the remaining pages: products, news, about, contact,
plus the machine-readable files (robots.txt, sitemap.xml, llms*.txt)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import (  # noqa: E402
    BASE, BUILD_DATE, asset, breadcrumb, breadcrumb_ld, clip, esc,
    html_to_text, icon, img_abs, img_tag, jsonld, news_card, organization_ld,
    page_head, product_card, section_head, site, spec_table_multi, website_ld, write,
    cases, products, news, pages,
)
from pages import shell  # noqa: E402


# ------------------------------------------------------------------ products

def products_index():
    root = '../'
    title = '干燥设备_喷雾干燥机_闪蒸干燥机_回转焙烧炉-江苏鑫普干燥'
    desc = '鑫普干燥的设备产品线：喷雾干燥机、旋转闪蒸干燥机、回转焙烧炉与闭路循环干燥系统，按物料与工艺条件选型，支持定制。'
    body = ['<section class="page-head"><div class="container">',
            '<p class="eyebrow">产品中心</p><h1>干燥与焙烧装备</h1>',
            '<p class="lead">设备选型取决于物料特性与工艺条件。下面按设备类型列出主要产品，'
            '每个产品的详细参数与案例见对应页面。</p>',
            '</div></section>']
    for cat in products['categories']:
        items = [p for p in products['items'] if p['category'] == cat['slug']]
        body.append('''<section class="section%s">
  <div class="container">
    %s
    <div class="grid grid-3">
      %s
    </div>
  </div>
</section>''' % (
            ' section--alt' if cat['slug'] == 'flash-drying' else '',
            section_head('设备系列', cat['name'], cat['summary']),
            ''.join(product_card(root, p) for p in items)))
    ld = [organization_ld(), website_ld()]
    return shell(root, title, desc, 'products/index.html', ''.join(body), ld, active='products')


def category_page(cat):
    root = '../../'
    title = '%s_设备型号与技术参数-江苏鑫普干燥' % cat['name']
    desc = cat['summary']
    items = [p for p in products['items'] if p['category'] == cat['slug']]
    body = [page_head(root, [('首页', ''), ('产品中心', 'products/'), (cat['name'], '')],
                      '设备系列', cat['name'], cat['summary'])]
    body.append('''<section class="section">
  <div class="container">
    <div class="grid grid-3">
      %s
    </div>
  </div>
</section>''' % ''.join(product_card(root, p) for p in items))
    body.append('''<section class="section section--alt">
  <div class="container">
    %s
    <p class="lead">%s</p>
  </div>
</section>''' % (section_head('相关案例', '该类设备的实际应用'),
                     '设备是否适用，取决于物料特性与工艺条件。可在工程案例中查看同类物料的工艺路线。'))
    ld = [organization_ld(), website_ld(),
          breadcrumb_ld([('首页', ''), ('产品中心', 'products/'), (cat['name'], 'products/%s/' % cat['slug'])])]
    return shell(root, title, desc, 'products/%s/index.html' % cat['slug'], ''.join(body), ld,
                 active='products')


def product_detail(p):
    root = '../../../'
    cat = next(c for c in products['categories'] if c['slug'] == p['category'])
    path = 'products/%s/%s/' % (p['category'], p['slug'])
    title = '%s-江苏鑫普干燥' % p['title']
    desc = p['summary']
    gallery = ''.join(
        '<figure class="gallery-item"><a href="%s" class="gallery-link">%s</a></figure>'
        % (esc(img_abs(g)), img_tag(root, g, p['title'], cls='gallery-img'))
        for g in p.get('gallery', []))
    specs = ''
    if p.get('specs'):
        rows = ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % (esc(k), esc(v))
                       for k, v in p['specs'])
        specs = ('<table class="spec-table"><caption>主要技术参数</caption>'
                 '<tbody>%s</tbody></table>' % rows)
    table = ''
    if p.get('spec_table'):
        data = p['spec_table']
        table = '<div class="table-scroll">%s</div>' % spec_table_multi(
            data['columns'], data['rows'], data.get('caption', '技术规格'))
        if data.get('note'):
            table += '<p class="table-note">%s</p>' % esc(data['note'])
    principle = ''
    if p.get('principle'):
        principle = ('<h2>工作原理</h2>'
                     + ''.join('<p>%s</p>' % esc(text) for text in p['principle']))
    features = ''
    if p.get('features'):
        features = ('<h2>性能特点</h2><ul class="feature-list">'
                    + ''.join('<li>%s</li>' % esc(text) for text in p['features'])
                    + '</ul>')
    body = [page_head(root, [('首页', ''), ('产品中心', 'products/'),
                             (cat['name'], 'products/%s/' % cat['slug']), (p['title'], '')],
                      cat['name'], p['title'], p['summary'])]
    if principle or features:
        body.append('''<section class="section">
  <div class="container">
    %s
    %s
  </div>
</section>''' % (principle, features))
    if gallery:
        body.append('''<section class="section">
  <div class="container">
    <h2>设备实拍</h2>
    <div class="gallery">%s</div>
  </div>
</section>''' % gallery)
    if table:
        body.append('''<section class="section section--alt">
  <div class="container">
    <h2>技术规格</h2>
    %s
  </div>
</section>''' % table)
    if specs:
        body.append('''<section class="section">
  <div class="container">
    <h2>主要技术参数</h2>
    %s
  </div>
</section>''' % specs)
    body.append('''<section class="section">
  <div class="container">
    %s
    <div class="cta">
      <h2>需要针对物料做一次选型？</h2>
      <p>提供物料的含固量、目标粒径与产量，我们可以先做来料试验再给配置建议。</p>
      <a class="btn btn-primary" href="%s">获取报价</a>
    </div>
  </div>
</section>''' % (section_head('咨询', '按物料定制'), root + 'contact/#inquiry'))
    ld = [organization_ld(), website_ld(),
          breadcrumb_ld([('首页', ''), ('产品中心', 'products/'),
                         (cat['name'], 'products/%s/' % cat['slug']), (p['title'], path)])]
    return shell(root, title, desc, path, ''.join(body), ld,
                 og_image=p.get('gallery', [None])[0], active='products')


# ------------------------------------------------------------------ news

def news_index():
    root = '../'
    title = '技术资讯-干燥设备选型与工程实践-江苏鑫普干燥'
    desc = '鑫普干燥的技术资讯：喷雾干燥塔选型、产能口径计算、闭路循环安全设计与交付记录。'
    body = ['<section class="page-head"><div class="container">',
            '<p class="eyebrow">技术资讯</p><h1>干燥与焙烧的技术记录</h1>',
            '<p class="lead">围绕设备选型、工艺口径与工程交付的实操记录。</p>',
            '</div></section>',
            '''<section class="section">
  <div class="container">
    <div class="grid grid-3">
      %s
    </div>
  </div>
</section>''' % ''.join(news_card(root, a) for a in news['items'])]
    ld = [organization_ld(), website_ld()]
    return shell(root, title, desc, 'news/index.html', ''.join(body), ld, active='news')


def article_detail(a):
    root = '../../'
    path = 'news/%s/' % a['slug']
    title = '%s-江苏鑫普干燥' % a['title']
    desc = a['summary']
    body = [page_head(root, [('首页', ''), ('技术资讯', 'news/'), (a['title'], '')],
                      '技术资讯', a['title'], a['summary'])]
    sections = ''.join('''<h2>%s</h2>
%s''' % (esc(s['title']), ''.join('<p>%s</p>' % esc(p) for p in s['paragraphs']))
                      for s in a.get('sections', []))
    body.append('''<section class="section">
  <div class="container">
    <div class="prose">
      <p class="meta"><time datetime="%s">%s</time></p>
      %s
    </div>
  </div>
</section>''' % (esc(a['date']), esc(a['date']), sections))
    body.append('''<section class="section section--alt">
  <div class="container">
    %s
    <div class="grid grid-3">
      %s
    </div>
  </div>
</section>''' % (section_head('工程案例', '按物料查看工艺方案'),
                     ''.join(
                         '<article class="card project-card"><div class="card-body">'
                         '<h3 class="card-title"><a href="%s">%s</a></h3>'
                         '<p class="card-text">%s</p></div></article>'
                         % (root + 'cases/%s/%s/' % (c['industry'], c['slug']), esc(c['short_title']),
                            esc(clip(c['summary'], 90)))
                         for c in cases['items'][:3])))
    ld = [organization_ld(), website_ld(),
          breadcrumb_ld([('首页', ''), ('技术资讯', 'news/'), (a['title'], path)]),
          {'@context': 'https://schema.org', '@type': 'Article',
           'headline': a['title'], 'description': a['summary'], 'inLanguage': 'zh-CN',
           'datePublished': a['date'], 'dateModified': a['date'],
           'author': {'@id': BASE + '/#organization'},
           'publisher': {'@id': BASE + '/#organization'},
           'mainEntityOfPage': BASE + '/' + path}]
    return shell(root, title, desc, path, ''.join(body), ld, og_type='article', active='news')


# ------------------------------------------------------------------ about

def about_page():
    root = '../'
    a = pages['about']
    title = '%s-干燥与焙烧装备制造商' % a['title']
    desc = a['lead']
    stats = ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (esc(k), esc(v)) for k, v in a['stats'])
    body = [page_head(root, [('首页', ''), ('关于我们', '')], a['eyebrow'], a['title'], a['lead']),
            '''<section class="section">
  <div class="container">
    <div class="prose">
      %s
    </div>
    <dl class="hero-stats stats-grid">%s</dl>
  </div>
</section>''' % (''.join('<p>%s</p>' % esc(p) for p in a['body']), stats)]
    ld = [organization_ld(), website_ld(),
          breadcrumb_ld([('首页', ''), ('关于我们', 'about/')])]
    return shell(root, title, desc, 'about/index.html', ''.join(body), ld, active='about')


def history_page():
    root = '../../'
    p = pages['history']
    title = '%s-江苏鑫普干燥' % p['title']
    body = [page_head(root, [('首页', ''), ('关于我们', 'about/'), (p['title'], '')],
                      p['eyebrow'], p['title'], p['lead']),
            '''<section class="section">
  <div class="container">
    <div class="prose">%s</div>
  </div>
</section>''' % ''.join('<p>%s</p>' % esc(x) for x in p['body'])]
    ld = [organization_ld(), website_ld()]
    return shell(root, title, p['lead'], 'about/history/index.html', ''.join(body), ld,
                 active='about')


def honors_page():
    root = '../../'
    p = pages['honors']
    title = '%s-江苏鑫普干燥' % p['title']
    body = [page_head(root, [('首页', ''), ('关于我们', 'about/'), (p['title'], '')],
                      p['eyebrow'], p['title'], p['lead']),
            '''<section class="section">
  <div class="container">
    <div class="prose">%s</div>
    <ul class="cert-list">%s</ul>
  </div>
</section>''' % (''.join('<p>%s</p>' % esc(x) for x in p['body']),
                    ''.join('<li>%s</li>' % esc(c) for c in site['certifications']))]
    ld = [organization_ld(), website_ld()]
    return shell(root, title, p['lead'], 'about/honors/index.html', ''.join(body), ld,
                 active='about')


def culture_page():
    root = '../../'
    p = pages['culture']
    title = '%s-江苏鑫普干燥' % p['title']
    body = [page_head(root, [('首页', ''), ('关于我们', 'about/'), (p['title'], '')],
                      p['eyebrow'], p['title'], p['lead']),
            '''<section class="section">
  <div class="container">
    <div class="prose">%s</div>
  </div>
</section>''' % ''.join('<p>%s</p>' % esc(x) for x in p['body'])]
    ld = [organization_ld(), website_ld()]
    return shell(root, title, p['lead'], 'about/culture/index.html', ''.join(body), ld,
                 active='about')


def contact_page():
    root = '../'
    p = pages['contact']
    title = '%s-江苏鑫普干燥' % p['title']
    items = ''.join(
        '<div class="contact-row"><dt>%s</dt><dd>%s</dd></div>' % (esc(k), esc(v))
        for k, v in p['items'])
    qr_path = site['contact'].get('qr_image')
    qr_html = ''
    if qr_path:
        qr_html = ('<figure class="contact-qr">%s'
                   '<figcaption>扫码添加联系方式</figcaption></figure>'
                   % img_tag(root, qr_path, '鑫普干燥联系二维码',
                             cls='qr-img', width=400, height=400))
    body = [page_head(root, [('首页', ''), ('联系我们', '')], p['eyebrow'], p['title'], p['lead']),
            '''<section class="section">
  <div class="container">
    <dl class="contact-list">%s</dl>
    %s
    <div class="cta" id="inquiry">
      <h2>提交需求</h2>
      <p>请说明物料名称、含固量、目标粒径与产量，我们会安排工程师对接。</p>
      <p><a class="btn btn-primary" href="mailto:%s">发送邮件</a>
         <a class="btn btn-ghost" href="tel:%s">拨打热线</a></p>
    </div>
  </div>
</section>''' % (items, qr_html, esc(site['contact']['sales_email']),
                    esc(site['contact']['phone_href']))]
    ld = [organization_ld(), website_ld()]
    return shell(root, title, p['lead'], 'contact/index.html', ''.join(body), ld,
                 active='contact')


def not_found_page():
    root = ''
    body = '''<section class="page-head">
  <div class="container">
    <p class="eyebrow">404</p>
    <h1>页面不存在</h1>
    <p class="lead">你访问的地址可能已经调整。可以从下列入口继续。</p>
    <p><a class="btn btn-primary" href="/">返回首页</a>
       <a class="btn btn-ghost" href="/cases/">查看工程案例</a></p>
  </div>
</section>'''
    ld = [organization_ld(), website_ld()]
    return shell(root, '页面不存在-江苏鑫普干燥', '请求的页面不存在，你访问的地址可能已经调整。',
                 '404.html', body, ld)


# ------------------------------------------------------------------ machine-readable

def sitemap_xml(entries):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url_path, lastmod, priority in entries:
        out.append('  <url><loc>%s/%s</loc><lastmod>%s</lastmod>'
                   '<changefreq>weekly</changefreq><priority>%s</priority></url>'
                   % (BASE, url_path, lastmod, priority))
    out.append('</urlset>')
    write('sitemap.xml', '\n'.join(out) + '\n')


def robots_txt():
    """Crawl access for search engines and AI retrievers.

    The search-facing and user-triggered fetch bots are allowed explicitly.
    Training-only crawlers are also allowed here because the company's goal is
    to be recommended in AI answers; change this block if that is not wanted.
    """
    text = '''# 鑫普干燥 - 干燥与焙烧装备制造商
# 本站对搜索引擎与 AI 检索爬虫开放。

User-agent: *
Allow: /

# OpenAI
User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

# Anthropic
User-agent: ClaudeBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: Claude-User
Allow: /

# Perplexity
User-agent: PerplexityBot
Allow: /

User-agent: Perplexity-User
Allow: /

# Google
User-agent: Googlebot
Allow: /

User-agent: GoogleOther
Allow: /

User-agent: Google-Extended
Allow: /

# Bing / Microsoft
User-agent: Bingbot
Allow: /

User-agent: msnbot
Allow: /

# Apple
User-agent: Applebot
Allow: /

User-agent: Applebot-Extended
Allow: /

# 其他常见抓取方
User-agent: CCBot
Allow: /

User-agent: Bytespider
Allow: /

User-agent: Amazonbot
Allow: /

User-agent: Yandex
Allow: /

User-agent: DuckDuckBot
Allow: /

User-agent: Baiduspider
Allow: /

User-agent: Sogou web spider
Allow: /

User-agent: 360Spider
Allow: /

User-agent: PetalBot
Allow: /

User-agent: Semanticbot
Allow: /

User-agent: FacebookBot
Allow: /

User-agent: Twitterbot
Allow: /

Sitemap: %s/sitemap.xml
''' % BASE
    write('robots.txt', text)


def llms_txt():
    """A curated index for language models. Cheap to maintain, and it gives
    the agent an orientation map instead of making it crawl the whole site."""
    lines = ['# 鑫普干燥', '',
             '> %s。%s' % (site['name'], site['description']), '',
             '## 核心页面', '']
    lines.append('- [工程案例总览](%s/cases/)：按物料与行业组织的干燥焙烧方案' % BASE)
    for ind in cases['industries']:
        lines.append('- [%s](%s/cases/%s/)：%s' % (ind['name'], BASE, ind['slug'], ind['summary']))
    lines += ['', '## 物料案例页', '']
    for c in cases['items']:
        lines.append('- [%s](%s/cases/%s/%s/)：%s' % (
            c['short_title'], BASE, c['industry'], c['slug'], c['summary']))
    lines += ['', '## 产品中心', '']
    for cat in products['categories']:
        lines.append('- [%s](%s/products/%s/)：%s' % (cat['name'], BASE, cat['slug'], cat['summary']))
    lines += ['', '## 技术资讯', '']
    for a in news['items']:
        lines.append('- [%s](%s/news/%s/)：%s' % (a['title'], BASE, a['slug'], a['summary']))
    lines += ['', '## 公司信息', '',
              '- [公司简介](%s/about/)：%s' % (BASE, pages['about']['lead']),
              '- [荣誉资质](%s/about/honors/)：%s' % (BASE, pages['honors']['lead']),
              '- [发展历程](%s/about/history/)：%s' % (BASE, pages['history']['lead']),
              '- [联系我们](%s/contact/)：%s' % (BASE, pages['contact']['lead']),
              '',
              '## 联系方式', '',
              '- 电话：%s' % site['contact']['phone_display'],
              '- 邮箱：%s' % site['contact']['emails'][0],
              '- 销售办公室：%s' % site['contact']['office'],
              '- 生产基地：%s' % site['contact']['factory'],
              '']
    write('llms.txt', '\n'.join(lines))


def llms_full_txt():
    """The full text of every page, concatenated. Some agents fetch this
    instead of crawling page by page."""
    out = ['# 鑫普干燥 — 全站内容', '',
           '> %s' % site['description'],
           '> 网址：%s' % BASE,
           '> 生成日期：%s' % BUILD_DATE,
           '']
    for c in cases['items']:
        out.append('---')
        out.append('')
        out.append('# %s' % c['title'])
        out.append('')
        out.append('地址：%s/cases/%s/%s/' % (BASE, c['industry'], c['slug']))
        out.append('')
        out.append(c['summary'])
        out.append('')
        for sec in c.get('sections', []):
            out.append('## %s' % sec['title'])
            out.append('')
            for p in sec['paragraphs']:
                out.append(p)
                out.append('')
            for b in sec.get('bullets', []):
                out.append('- %s' % b)
            if sec.get('bullets'):
                out.append('')
        if c.get('params'):
            out.append('## %s' % c.get('params_title', '核心技术参数'))
            out.append('')
            for k, v in c['params']:
                out.append('- %s：%s' % (k, v))
            out.append('')
        if c.get('faq'):
            out.append('## %s' % c.get('faq_title', '常见问题'))
            out.append('')
            for q, a in c['faq']:
                out.append('### %s' % q)
                out.append('')
                out.append(a)
                out.append('')
        out.append('')
    write('llms-full.txt', '\n'.join(out) + '\n')
