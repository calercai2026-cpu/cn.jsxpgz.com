#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""鑫普干燥中文站 —— 公共库。

本模块负责：
  * 读取 src/content/*.json 内容层
  * 相对路径 / 绝对地址换算
  * 图片标签输出（带尺寸，避免布局跳动）
  * 页头、页脚与通用区块组件
  * schema.org 结构化数据

所有内容从 JSON 读取，渲染逻辑不写死在代码里；
后台修改 JSON 后重新构建即可更新站点。
"""
import datetime
import html
import json
import os
import re

# ---------------------------------------------------------------- 路径

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT_DIR = os.path.join(ROOT, 'src', 'content')
STATIC_DIR = os.path.join(ROOT, 'src', 'static')
DOCS_DIR = os.path.join(ROOT, 'docs')
BUILD_DATE = datetime.date.today().isoformat()


def _load(filename):
    with open(os.path.join(CONTENT_DIR, filename), encoding='utf-8') as handle:
        return json.load(handle)


site = _load('site.json')
cases = _load('cases.json')
products = _load('products.json')
news = _load('news.json')
pages = _load('pages.json')
media = _load('media.json')

# 发布地址：默认取 site.json 的 base_url，可用环境变量 SITE_BASE_URL 覆盖。
# 覆盖用于同一套源码构建不同发布目标的产物，例如 GitHub Pages 试水地址。
BASE = (os.environ.get('SITE_BASE_URL') or site['base_url']).rstrip('/')
IMAGE_HOST = (site.get('image_base') or '').rstrip('/')

CASE_BY_SLUG = {row['slug']: row for row in cases['items']}
INDUSTRY_BY_SLUG = {row['slug']: row for row in cases['industries']}
PRODUCT_BY_SLUG = {row['slug']: row for row in products['items']}
CATEGORY_BY_SLUG = {row['slug']: row for row in products['categories']}
ARTICLE_BY_SLUG = {row['slug']: row for row in news['items']}

cases_by_industry = {
    row['slug']: [CASE_BY_SLUG[slug] for slug in row['cases']]
    for row in cases['industries']
}


# ---------------------------------------------------------------- 文本

def esc(value):
    """HTML 文本转义。属性值与正文都用它。"""
    return html.escape('' if value is None else str(value), quote=True)


def strip_tags(markup):
    """去掉标签，只留文字。"""
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', markup or '')).strip()


def clip(text, limit=200):
    """截断摘要。

    中文没有词间空格，按空格切会切在词中间，所以这里先找句号一类的
    断句符，找不到再退到逗号，最后才硬截并加省略号。
    """
    text = re.sub(r'\s+', ' ', text or '').strip()
    if len(text) <= limit:
        return text

    window = text[:limit]
    for mark in ('。', '；', '！', '？', '.', ';', '!', '?'):
        pos = window.rfind(mark)
        if pos >= int(limit * 0.55):
            return window[:pos + 1]
    for mark in ('，', '、', ',', '；'):
        pos = window.rfind(mark)
        if pos >= int(limit * 0.55):
            return window[:pos] + '…'
    return window.rstrip() + '…'


def html_to_text(markup):
    """把富文本正文转成纯文本，用于 llms-full.txt 与元信息回退。"""
    chunks = []
    pattern = (r'<h2[^>]*>(.*?)</h2>|<h3[^>]*>(.*?)</h3>|<p[^>]*>(.*?)</p>'
               r'|<li[^>]*>(.*?)</li>|<tr[^>]*>(.*?)</tr>|<img[^>]*alt="([^"]*)"[^>]*>')
    for match in re.finditer(pattern, markup or '', flags=re.S):
        h2, h3, para, item, row, img_alt = match.groups()
        if img_alt is not None:
            chunks.append('[图片：%s]' % html.unescape(img_alt))
            continue
        if h2 is not None:
            chunks.append('## ' + strip_tags(h2))
        elif h3 is not None:
            chunks.append('### ' + strip_tags(h3))
        elif para is not None:
            chunks.append(strip_tags(para))
        elif item is not None:
            chunks.append('- ' + strip_tags(item))
        else:
            cells = [strip_tags(cell) for cell in
                     re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, flags=re.S)]
            chunks.append(' | '.join(cells))
    return '\n\n'.join(part for part in chunks if part)


# ---------------------------------------------------------------- 地址

def root_for(depth):
    """返回指定层级深度的相对根路径。"""
    return '../' * depth


def url(root, path):
    """把站点内路径拼到相对根上。"""
    return root + str(path).lstrip('/')


def abs_url(path):
    """站点内路径转成绝对地址。"""
    return BASE + '/' + str(path).lstrip('/')


def asset(root, path):
    """静态资源（图片、样式、脚本）相对地址。"""
    return url(root, path)


def img_abs(path):
    """图片的绝对地址。站内托管时就是站点地址。"""
    if IMAGE_HOST:
        return IMAGE_HOST + '/' + str(path).lstrip('/')
    return abs_url(path)


# ---------------------------------------------------------------- 图片

def _media_entry(original):
    """取图片在 media.json 中的记录。"""
    record = media.get(original)
    if record:
        return record
    if str(original).startswith('assets/'):
        return {'main': original, 'w': 0, 'h': 0}
    raise KeyError('media.json 里没有这张图片：%s' % original)


def img_tag(root, original, alt, variant='main', cls='', lazy=True,
              sizes=None, priority=False, width=None, height=None):
    """输出一张图片。

    - alt 必须写清楚画面主体，这是图片搜索能匹配上的关键
    - 主图带 width/height，浏览器可以提前占位，页面不会跳动
    - 首屏大图给 fetchpriority，其余走 lazy
    """
    record = _media_entry(original)
    path = record.get(variant) or record['main']
    natural_w = record.get('w', 0)
    natural_h = record.get('h', 0)
    source = img_abs(path) if IMAGE_HOST else asset(root, path)

    parts = ['src="%s"' % esc(source), 'alt="%s"' % esc(alt)]
    if width:
        parts.append('width="%d"' % width)
    if height:
        parts.append('height="%d"' % height)
    elif natural_w and natural_h and variant == 'main':
        parts.append('width="%d" height="%d"' % (natural_w, natural_h))
    if cls:
        parts.append('class="%s"' % cls)
    if priority:
        parts.append('fetchpriority="high"')
    elif lazy:
        parts.append('loading="lazy"')
    parts.append('decoding="async"')
    if sizes:
        parts.append('sizes="%s"' % sizes)
    return '<img %s>' % ' '.join(parts)


def write(path, markup):
    """把产物写进 docs/。"""
    target = os.path.join(DOCS_DIR, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(markup)


# ---------------------------------------------------------------- 图标

ICON_PATHS = {
    'phone': '<path d="M6.2 3.5h2.9l1.6 4-1.9 1.4a12 12 0 0 0 5.3 5.3l1.4-1.9 4 1.6v2.9a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 4.2 5.7a2 2 0 0 1 2-2.2Z"/>',
    'mail': '<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="m3.8 7 8.2 5.6L20.2 7"/>',
    'pin': '<path d="M12 21.5s-6.6-5.6-6.6-11a6.6 6.6 0 0 1 13.2 0c0 5.4-6.6 11-6.6 11Z"/><circle cx="12" cy="10.3" r="2.4"/>',
    'user': '<circle cx="12" cy="8.2" r="3.9"/><path d="M4.4 20.6c0-3.9 3.4-6.2 7.6-6.2s7.6 2.3 7.6 6.2"/>',
    'check': '<path d="m5 12.6 4.6 4.6L19 7.4"/>',
    'arrow': '<path d="M4.5 12h14"/><path d="m13 6.5 5.5 5.5-5.5 5.5"/>',
    'clock': '<circle cx="12" cy="12" r="8.4"/><path d="M12 7.2V12l3 1.9"/>',
    'external': '<path d="M14 4.5h5.5V10"/><path d="M19.5 4.5 10 14"/><path d="M18.5 13.8V19a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4.5 19V8a1.5 1.5 0 0 1 1.5-1.5H11"/>',
    'ruler': '<path d="m3 15 6-6 6 6 6-6"/><path d="M3 20.5h18"/>',
    'layers': '<path d="m12 3.5 8.5 4.7L12 12.9 3.5 8.2 12 3.5Z"/><path d="m3.5 12.6 8.5 4.7 8.5-4.7"/>',
    'shield': '<path d="M12 3.4 4.8 6.2v5.5c0 4.5 3 7.6 7.2 8.9 4.2-1.3 7.2-4.4 7.2-8.9V6.2L12 3.4Z"/>',
    'flame': '<path d="M12 3.2s4 4.2 4 8.1a4 4 0 0 1-8 0c0-1.5.8-2.7 1.5-3.6C9 5.9 9 4 9 4s1 2 2 3c0-3.1 1-3.8 1-3.8Z"/>',
    'droplet': '<path d="M12 3.2s5.8 6.2 5.8 9.7A5.8 5.8 0 0 1 6.2 12.9C6.2 9.4 12 3.2 12 3.2Z"/>',
    'doc': '<path d="M13.5 3.5H7a1.5 1.5 0 0 0-1.5 1.5v14A1.5 1.5 0 0 0 7 20.5h10a1.5 1.5 0 0 0 1.5-1.5V8.5l-5-5Z"/><path d="M13.5 3.5v5h5"/>',
    'factory': '<path d="M3.5 20.5V10l5 3.2V10l5 3.2V10l5 3.2v7.3h-15Z"/><path d="M6.5 20.5v-3.7"/>',
    'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 3.5v2.2M12 18.3v2.2M20.5 12h-2.2M5.7 12H3.5M18 6l-1.6 1.6M7.6 16.4 6 18M18 18l-1.6-1.6M7.6 7.6 6 6"/>',
}

SOCIAL_PATHS = {
    'facebook': '<path d="M14.6 20.5v-7.4h2.5l.4-2.9h-2.9V8.4c0-.8.2-1.4 1.4-1.4h1.6V4.4c-.3 0-1.2-.1-2.3-.1-2.2 0-3.7 1.4-3.7 3.8v2.1H8.8v2.9h2.8v7.4h3Z"/>',
    'x': '<path d="M18 2.6h3.2l-7 8 8.2 10.8h-6.4l-5-6.5-5.8 6.5H1.8l7.5-8.6L1.4 2.6h6.6l4.5 5.9L18 2.6Zm-1.1 16.6h1.8L7.2 4.2H5.3l11.6 15Z"/>',
    'youtube': '<path d="M21.6 7.2a2.6 2.6 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.6 2.6 0 0 0 2.4 7.2 27 27 0 0 0 2 12a27 27 0 0 0 .4 4.8 2.6 2.6 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.6 2.6 0 0 0 1.8-1.8A27 27 0 0 0 22 12a27 27 0 0 0-.4-4.8ZM10 15V9l5.2 3-5.2 3Z"/>',
}


def icon(name, cls='icon'):
    """内联 SVG 图标。图形自己画，不引用第三方图标库。"""
    body = ICON_PATHS.get(name, '')
    return ('<svg class="%s" viewBox="0 0 24 24" width="24" height="24" fill="none" '
            'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true" focusable="false">%s</svg>'
            % (cls, body))


def brand_icon(name, cls='icon'):
    body = SOCIAL_PATHS.get(name, '')
    return ('<svg class="%s" viewBox="0 0 24 24" width="24" height="24" fill="currentColor" '
            'aria-hidden="true" focusable="false">%s</svg>' % (cls, body))


# ---------------------------------------------------------------- 导航

def nav_items():
    """主导航结构。二级菜单里放全物料入口，任何页面都能点到案例。"""
    case_children = [(row['name'], 'cases/%s/' % row['slug']) for row in cases['industries']]
    return [
        {'key': 'about', 'label': '关于我们', 'href': 'about/', 'children': [
            ('公司简介', 'about/'), ('发展历程', 'about/history/'),
            ('荣誉资质', 'about/honors/'), ('企业文化', 'about/culture/')]},
        {'key': 'products', 'label': '产品中心', 'href': 'products/', 'children': [
            (row['name'], 'products/%s/' % row['slug']) for row in products['categories']]},
        {'key': 'cases', 'label': '工程案例', 'href': 'cases/', 'children': case_children},
        {'key': 'news', 'label': '技术资讯', 'href': 'news/'},
        {'key': 'contact', 'label': '联系我们', 'href': 'contact/'},
    ]


def header(root, active, overlay=False):
    """页头。

    桌面端：品牌 + 主导航 + 电话 + 获取报价 + 英文站入口
    移动端：品牌 + 汉堡按钮，展开后抽屉里带电话、报价与英文入口
    两套联系入口互斥显示，避免同一信息在页头出现两次。
    """
    rows = []
    for entry in nav_items():
        state = ' is-active' if entry['key'] == active else ''
        if entry.get('children'):
            links = ''.join('<li><a href="%s">%s</a></li>'
                            % (esc(url(root, href)), esc(label))
                            for label, href in entry['children'])
            rows.append(
                '<li class="nav-item has-children%s">'
                '<a class="nav-link" href="%s">%s</a>'
                '<button class="sub-toggle" type="button" aria-expanded="false" '
                'aria-label="展开%s子菜单"></button>'
                '<ul class="sub-menu">%s</ul></li>'
                % (state, esc(url(root, entry['href'])), esc(entry['label']),
                   esc(entry['label']), links))
        else:
            rows.append('<li class="nav-item%s"><a class="nav-link" href="%s">%s</a></li>'
                        % (state, esc(url(root, entry['href'])), esc(entry['label'])))

    contact = site['contact']
    phone = contact['phone_href']
    phone_text = contact['phone_display']
    quote_href = esc(url(root, 'contact/#inquiry'))
    english_href = esc(site['en_site'])

    return '''<header class="site-header%s" data-header>
  <div class="container header-inner">
    <a class="brand" href="%s" aria-label="%s - 首页">
      <img src="%s" width="658" height="150" alt="%s" loading="lazy" decoding="async">
    </a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="切换导航菜单">
      <span></span><span></span><span></span>
    </button>
    <nav class="site-nav" id="site-nav" aria-label="主导航">
      <ul class="nav-list">%s</ul>
      <div class="nav-extra">
        <a class="nav-phone" href="tel:%s">%s %s</a>
        <a class="btn btn-primary btn-sm" href="%s">获取报价</a>
        <a class="lang-switch" href="%s" lang="en" hreflang="en">English</a>
      </div>
    </nav>
    <div class="header-actions">
      <a class="header-phone" href="tel:%s">%s <span>%s</span></a>
      <a class="btn btn-primary btn-sm" href="%s">获取报价</a>
      <a class="lang-switch" href="%s" lang="en" hreflang="en">English</a>
    </div>
  </div>
</header>''' % (
        ' header--overlay' if overlay else '',
        esc(url(root, '')), esc(site['short_name']),
        esc(asset(root, 'assets/img/logo.png')), esc(site['name']),
        ''.join(rows),
        esc(phone), icon('phone', 'icon icon-sm'), esc(phone_text), quote_href, english_href,
        esc(phone), icon('phone', 'icon icon-sm'), esc(phone_text), quote_href, english_href,
    )


def footer(root):
    """页脚。案例、产品、公司信息、联系方式四组链接 + 底部工具条。"""
    contact = site['contact']
    case_links = ''.join(
        '<li><a href="%s">%s</a></li>'
        % (esc(url(root, 'cases/%s/%s/' % (row['industry'], row['slug']))), esc(row['title']))
        for row in cases['items'][:24])
    product_links = ''.join(
        '<li><a href="%s">%s</a></li>'
        % (esc(url(root, 'products/%s/' % row['slug'])), esc(row['name']))
        for row in products['categories'])
    company_links = ''.join(
        '<li><a href="%s">%s</a></li>' % (esc(url(root, href)), esc(label))
        for label, href in [('公司简介', 'about/'), ('发展历程', 'about/history/'),
                            ('荣誉资质', 'about/honors/'), ('企业文化', 'about/culture/'),
                            ('技术资讯', 'news/'), ('联系我们', 'contact/')])
    mail_links = ''.join('<li><a href="mailto:%s">%s</a></li>' % (esc(addr), esc(addr))
                         for addr in contact['emails'])
    qr_path = contact.get('qr_image')
    qr_html = ''
    if qr_path:
        qr_html = ('<figure class="footer-qr">%s<figcaption>扫码联系我们</figcaption></figure>'
                   % img_tag(root, qr_path, '鑫普干燥微信公众号二维码',
                             cls='qr-img', width=400, height=400))

    # 备案号归属：苏ICP备2023017035号-2 是主站 jsxpdrying.com 的备案号，
    # 不能直接挂到尚未备案的新域名下。页脚明确标注它属于主站，并说明
    # 新站的备案状态，避免构成虚假备案显示。
    icp = contact.get('icp', '')
    icp_domain = contact.get('icp_domain', '')
    icp_note = contact.get('icp_note', '')
    if icp and icp_domain:
        icp_html = ('<a href="https://beian.miit.gov.cn/" rel="nofollow noopener" '
                    'target="_blank">%s</a>（主站 %s 备案号）　%s'
                    % (esc(icp), esc(icp_domain), esc(icp_note)))
    else:
        icp_html = esc(icp_note or icp)

    return '''<footer class="site-footer">
  <div class="container footer-grid">
    <div class="footer-brand">
      <a class="brand" href="%s" aria-label="%s - 首页">
        <img src="%s" width="658" height="150" alt="%s" loading="lazy" decoding="async">
      </a>
      <p>%s</p>
      <ul class="footer-certs">%s</ul>
    </div>
    <div class="footer-col">
      <h2>工程案例</h2>
      <ul>%s</ul>
    </div>
    <div class="footer-col">
      <h2>产品中心</h2>
      <ul>%s</ul>
    </div>
    <div class="footer-col">
      <h2>公司信息</h2>
      <ul>%s</ul>
    </div>
    <div class="footer-col footer-contact">
      <h2>联系方式</h2>
      <ul>
        <li><span class="contact-label">服务热线</span><a href="tel:%s">%s</a></li>
        <li><span class="contact-label">联系人</span><span>%s</span></li>
        %s
        <li><span class="contact-label">销售办公室</span><span>%s</span></li>
        <li><span class="contact-label">生产基地</span><span>%s</span></li>
      </ul>
    </div>
    <div class="footer-col footer-social">
      <h2>扫码联系</h2>
      %s
    </div>
  </div>
  <div class="container footer-bottom">
    <p>&copy; %s %s 版权所有</p>
    <p class="footer-links">
      <a href="%s" lang="en" hreflang="en">English</a>
      <a href="%s">站点地图</a>
      <a href="%s">llms.txt</a>
      <a href="%s">llms-full.txt</a>
    </p>
    <p class="footer-icp">%s</p>
  </div>
</footer>''' % (
        esc(url(root, '')), esc(site['short_name']),
        esc(asset(root, 'assets/img/logo-white.png')), esc(site['name']),
        esc(site['description']),
        ''.join('<li>%s</li>' % esc(item) for item in site['certifications']),
        case_links, product_links, company_links,
        esc(contact['phone_href']), esc(contact['phone_display']), esc(contact['person']),
        mail_links, esc(contact['office']), esc(contact['factory']), qr_html,
        BUILD_DATE[:4], esc(site['name']),
        esc(site['en_site']), esc(url(root, 'sitemap.xml')),
        esc(url(root, 'llms.txt')), esc(url(root, 'llms-full.txt')),
        icp_html,
    )


# ---------------------------------------------------------------- 组件

def breadcrumb(root, crumbs):
    """面包屑。最后一项是当前页，不加链接。"""
    items = []
    for index, (label, href) in enumerate(crumbs):
        if index == len(crumbs) - 1:
            items.append('<li aria-current="page">%s</li>' % esc(label))
        else:
            items.append('<li><a href="%s">%s</a></li>'
                         % (esc(url(root, href)), esc(label)))
    return '<nav class="breadcrumb" aria-label="面包屑导航"><ol>%s</ol></nav>' % ''.join(items)


def page_head(root, crumbs, eyebrow, title, lead=None, cls=''):
    """内页顶部的标题区。"""
    lead_html = '<p class="lead">%s</p>' % esc(lead) if lead else ''
    return '''<section class="page-head%s">
  <div class="container">
    %s
    <p class="eyebrow">%s</p>
    <h1>%s</h1>
    %s
  </div>
</section>''' % ((' ' + cls) if cls else '', breadcrumb(root, crumbs),
                 esc(eyebrow), esc(title), lead_html)


def section_head(eyebrow, title, lead=None, link=None, level='h2'):
    """区块标题。"""
    link_html = ''
    if link:
        link_html = '<a class="section-link" href="%s">%s %s</a>' % (
            esc(link[0]), esc(link[1]), icon('arrow', 'icon icon-sm'))
    lead_html = '<p class="section-lead">%s</p>' % esc(lead) if lead else ''
    return '''<header class="section-head">
  <div class="section-head-text">
    <p class="eyebrow">%s</p>
    <%s>%s</%s>
    %s
  </div>
  %s
</header>''' % (esc(eyebrow), level, esc(title), level, lead_html, link_html)


def case_card(root, row):
    """工程案例卡片。

    缩略图用案例自己的实拍图；眉题用物料名而不是行业名，
    否则同一行业的多个物料排在一起会看到一排重复字样。
    """
    industry = INDUSTRY_BY_SLUG[row['industry']]
    link = url(root, 'cases/%s/%s/' % (row['industry'], row['slug']))
    media_html = ''
    if row.get('thumb'):
        media_html = ('<a class="card-media" href="%s" tabindex="-1" aria-hidden="true">%s</a>'
                      % (esc(link),
                         img_tag(root, row['thumb'], row['title'],
                                   variant='card', cls='card-img')))
    return '''<article class="card project-card">
  %s
  <div class="card-body">
    <p class="card-kicker">%s</p>
    <h3 class="card-title"><a href="%s">%s</a></h3>
    <p class="card-text">%s</p>
    <span class="card-link">查看案例 %s</span>
  </div>
</article>''' % (
        media_html,
        esc(row['short_title'] or industry['name']),
        esc(link), esc(row['title']),
        esc(clip(row['summary'], 108)),
        icon('arrow', 'icon icon-sm'),
    )


def product_card(root, row):
    """产品卡片。"""
    category = CATEGORY_BY_SLUG[row['category']]
    link = url(root, 'products/%s/%s/' % (row['category'], row['slug']))
    gallery = row.get('gallery') or []
    media_html = ''
    if gallery:
        media_html = ('<a class="card-media" href="%s" tabindex="-1" aria-hidden="true">%s</a>'
                      % (esc(link),
                         img_tag(root, gallery[0], row['title'],
                                   variant='card', cls='card-img')))
    return '''<article class="card product-card">
  %s
  <div class="card-body">
    <p class="card-kicker">%s</p>
    <h3 class="card-title"><a href="%s">%s</a></h3>
    <p class="card-text">%s</p>
    <span class="card-link">查看详情 %s</span>
  </div>
</article>''' % (
        media_html,
        esc(category['name']),
        esc(link), esc(row['title']),
        esc(clip(row['summary'], 108)),
        icon('arrow', 'icon icon-sm'),
    )


def news_card(root, row):
    """资讯卡片。"""
    link = url(root, 'news/%s/' % row['slug'])
    media_html = ''
    if row.get('thumb'):
        media_html = ('<a class="card-media" href="%s" tabindex="-1" aria-hidden="true">%s</a>'
                      % (esc(link),
                         img_tag(root, row['thumb'], row['title'],
                                   variant='card', cls='card-img')))
    return '''<article class="card news-card">
  %s
  <div class="card-body">
    <p class="card-kicker"><time datetime="%s">%s</time></p>
    <h3 class="card-title"><a href="%s">%s</a></h3>
    <p class="card-text">%s</p>
    <span class="card-link">阅读全文 %s</span>
  </div>
</article>''' % (
        media_html,
        esc(row['date']), esc(row['date']),
        esc(link), esc(row['title']),
        esc(clip(row['summary'], 108)),
        icon('arrow', 'icon icon-sm'),
    )


def spec_table(rows, caption='核心技术参数'):
    """单列参数表。"""
    body = ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % (esc(k), esc(v))
                   for k, v in rows)
    return ('<table class="spec-table"><caption>%s</caption><tbody>%s</tbody></table>'
            % (esc(caption), body))


def spec_table_multi(columns, rows, caption='主推型号与技术规格'):
    """多型号对比表。第一列是参数名，后面每列一个型号。

    rows 里的每一行可以是 (参数名, [各列值]) 也可以直接写成
    [参数名, 各列值...]，两种写法都能用。
    """
    head = ''.join('<th scope="col">%s</th>' % esc(name) for name in columns)
    body = ''
    for row in rows:
        if isinstance(row, (list, tuple)) and len(row) == 2 and isinstance(row[1], (list, tuple)):
            label, values = row[0], row[1]
        else:
            label, values = row[0], list(row[1:])
        cells = ''.join('<td>%s</td>' % esc(value) for value in values)
        body += '<tr><th scope="row">%s</th>%s</tr>' % (esc(label), cells)
    return ('<table class="spec-table spec-table--multi"><caption>%s</caption>'
            '<thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
            % (esc(caption), head, body))


def faq_block(items):
    """常见问题。每个答案自成一段，便于答案引擎直接摘取。"""
    rows = ''.join('<details class="faq-item"><summary>%s</summary><p>%s</p></details>'
                   % (esc(question), esc(answer)) for question, answer in items)
    return '<div class="faq-list">%s</div>' % rows


# ---------------------------------------------------------------- 结构化数据

def jsonld(payload):
    """输出 schema.org JSON-LD。"""
    return ('<script type="application/ld+json">%s</script>'
            % json.dumps(payload, ensure_ascii=False, separators=(',', ':')))


def organization_ld():
    """企业信息。"""
    contact = site['contact']
    return {
        '@context': 'https://schema.org',
        '@type': 'Organization',
        '@id': BASE + '/#organization',
        'name': site['name'],
        'alternateName': site['cn_name'],
        'url': BASE + '/',
        'logo': img_abs('assets/img/logo-white.png'),
        'description': site['description'],
        'telephone': contact['phone_href'],
        'email': contact['emails'][0],
        'address': [{
            '@type': 'PostalAddress',
            'streetAddress': contact['office'],
            'addressLocality': '常州市',
            'addressRegion': '江苏省',
            'addressCountry': 'CN',
        }],
        'contactPoint': [{
            '@type': 'ContactPoint',
            'telephone': contact['phone_href'],
            'contactType': 'sales',
            'areaServed': 'CN',
            'availableLanguage': ['zh-CN', 'en'],
        }],
    }


def website_ld():
    """站点信息。"""
    return {
        '@context': 'https://schema.org',
        '@type': 'WebSite',
        '@id': BASE + '/#website',
        'url': BASE + '/',
        'name': site['name'],
        'inLanguage': 'zh-CN',
        'publisher': {'@id': BASE + '/#organization'},
    }


def breadcrumb_ld(crumbs):
    """面包屑结构化数据。"""
    return {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [{
            '@type': 'ListItem',
            'position': index + 1,
            'name': label,
            'item': abs_url(href),
        } for index, (label, href) in enumerate(crumbs)],
    }


def faq_ld(items):
    """常见问题结构化数据。"""
    return {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'mainEntity': [{
            '@type': 'Question',
            'name': question,
            'acceptedAnswer': {'@type': 'Answer', 'text': answer},
        } for question, answer in items],
    }


def case_ld(row):
    """案例页结构化数据。

    图片列表取页面上真实出现的那些，标注内容与页面可见文字保持一致。
    """
    pictures = []
    for entry in row.get('gallery', []):
        key = entry[0] if isinstance(entry, (list, tuple)) else entry
        pictures.append(img_abs(key))
    url = abs_url('cases/%s/%s/' % (row['industry'], row['slug']))
    payload = {
        '@context': 'https://schema.org',
        '@type': 'Article',
        '@id': url + '#article',
        'headline': row['title'],
        'description': row['summary'],
        'inLanguage': 'zh-CN',
        'datePublished': row.get('date', BUILD_DATE),
        'dateModified': row.get('date', BUILD_DATE),
        'author': {'@id': BASE + '/#organization'},
        'publisher': {'@id': BASE + '/#organization'},
        'mainEntityOfPage': url,
        'image': pictures[:6],
    }
    if row.get('params'):
        payload['about'] = [{'@type': 'Thing', 'name': pair[0], 'description': pair[1]}
                            for pair in row['params']]
    return payload
