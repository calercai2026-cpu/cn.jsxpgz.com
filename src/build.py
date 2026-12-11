#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""鑫普干燥中文站 —— 构建入口。

用法：
    python src/build.py

做三件事：
  1. 清掉 docs/ 里上一轮的产物（assets/ 下的图片库保留）
  2. 把 src/static/ 里的样式与脚本复制进 docs/assets/
  3. 调用各页面渲染器，写出 HTML、robots.txt、sitemap.xml、llms*.txt

产物目录 docs/ 就是可以直接发布的静态站点。
"""
import hashlib
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _parse_args():
    """先解析发布地址，再导入 lib —— lib 在导入时读取该地址。

    用法：
        python src/build.py                                  # 默认 cn.jsxpgz.com
        python src/build.py --base-url https://<user>.github.io/cn.jsxpgz.com
    """
    import argparse

    parser = argparse.ArgumentParser(description='构建鑫普中文站')
    parser.add_argument('--base-url', default='',
                        help='发布地址，默认取 src/content/site.json 的 base_url')
    parser.add_argument('--no-cname', action='store_true',
                        help='不生成 CNAME 文件（试水地址用）')
    args = parser.parse_args()
    if args.base_url:
        os.environ['SITE_BASE_URL'] = args.base_url.strip().rstrip('/')
    return args


ARGS = _parse_args()

import pages  # noqa: E402
import pages_content  # noqa: E402
from lib import (  # noqa: E402
    BASE, BUILD_DATE, DOCS_DIR, STATIC_DIR, cases, news, products, site, write,
)

STATIC_TARGETS = [
    ('site.css', os.path.join('assets', 'css', 'site.css')),
    ('site.js', os.path.join('assets', 'js', 'site.js')),
]

PUBLISHABLE = ('.webp', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico',
               '.woff2', '.woff', '.ttf')


def purge_output():
    """删掉上一轮的页面产物。assets/ 里的图片库是后台管理的，不动。"""
    removed = 0
    for folder, _dirs, files in os.walk(DOCS_DIR):
        for name in files:
            full = os.path.join(folder, name)
            rel = os.path.relpath(full, DOCS_DIR).replace(os.sep, '/')
            if rel.startswith('assets/'):
                continue
            os.remove(full)
            removed += 1
    return removed


def copy_static():
    """把 src/static/ 复制到 docs/assets/ 对应位置。"""
    for source_name, target_rel in STATIC_TARGETS:
        source = os.path.join(STATIC_DIR, source_name)
        target = os.path.join(DOCS_DIR, target_rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(source, target)


def build_manifest():
    """资源清单：记录发布出去的每个文件，便于核对体积与校验。"""
    items = []
    for folder in ('assets/img', 'assets/fonts'):
        base = os.path.join(DOCS_DIR, folder)
        if not os.path.exists(base):
            continue
        for dirpath, _dirs, names in os.walk(base):
            for name in sorted(names):
                if not name.lower().endswith(PUBLISHABLE):
                    continue
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, DOCS_DIR).replace(os.sep, '/')
                with open(full, 'rb') as handle:
                    payload = handle.read()
                record = {
                    'path': rel,
                    'bytes': len(payload),
                    'sha256': hashlib.sha256(payload).hexdigest(),
                }
                try:
                    from PIL import Image
                    with Image.open(full) as image:
                        record['width'], record['height'] = image.size
                except Exception:
                    pass
                items.append(record)
    items.sort(key=lambda row: row['path'])
    manifest = {
        'generated': BUILD_DATE,
        'site': BASE,
        'count': len(items),
        'total_bytes': sum(row['bytes'] for row in items),
        'files': items,
    }
    write('assets-manifest.json', json.dumps(manifest, ensure_ascii=False, indent=1) + '\n')
    return manifest


def main():
    removed = purge_output()
    copy_static()

    published = []

    def emit(file_path, url_path, markup, lastmod=None, priority='0.7'):
        write(file_path, markup)
        published.append((url_path, lastmod or BUILD_DATE, priority))

    emit('index.html', '', pages.home(), priority='1.0')

    emit('cases/index.html', 'cases/', pages.cases_index(), priority='0.9')
    for industry in cases['industries']:
        emit('cases/%s/index.html' % industry['slug'],
             'cases/%s/' % industry['slug'],
             pages.industry_page(industry), priority='0.8')
    for row in cases['items']:
        emit('cases/%s/%s/index.html' % (row['industry'], row['slug']),
             'cases/%s/%s/' % (row['industry'], row['slug']),
             pages.case_page(row), lastmod=row.get('date'), priority='0.8')

    emit('products/index.html', 'products/', pages_content.products_index(), priority='0.9')
    for category in products['categories']:
        emit('products/%s/index.html' % category['slug'],
             'products/%s/' % category['slug'],
             pages_content.category_page(category), priority='0.8')
    for row in products['items']:
        emit('products/%s/%s/index.html' % (row['category'], row['slug']),
             'products/%s/%s/' % (row['category'], row['slug']),
             pages_content.product_detail(row), priority='0.8')

    emit('news/index.html', 'news/', pages_content.news_index(), priority='0.8')
    for article in news['items']:
        emit('news/%s/index.html' % article['slug'],
             'news/%s/' % article['slug'],
             pages_content.article_detail(article),
             lastmod=article.get('date'), priority='0.7')

    emit('about/index.html', 'about/', pages_content.about_page(), priority='0.7')
    emit('about/history/index.html', 'about/history/',
         pages_content.history_page(), priority='0.6')
    emit('about/honors/index.html', 'about/honors/',
         pages_content.honors_page(), priority='0.6')
    emit('about/culture/index.html', 'about/culture/',
         pages_content.culture_page(), priority='0.6')
    emit('contact/index.html', 'contact/', pages_content.contact_page(), priority='0.8')

    write('404.html', pages_content.not_found_page())
    pages_content.sitemap_xml(published)
    pages_content.robots_txt()
    pages_content.llms_txt()
    pages_content.llms_full_txt()
    write('.nojekyll', '')
    # CNAME 只在发布目标就是自有域名时才写：写进 GitHub 会让 Pages 去认领
    # cn.jsxpgz.com，域名实际指向自有服务器时会造成两处冲突。
    base_host = BASE.split('/')[2] if '://' in BASE else ''
    if (site.get('custom_domain') and base_host == site['custom_domain']
            and not ARGS.no_cname):
        write('CNAME', site['custom_domain'] + '\n')
    else:
        print('不生成 CNAME（发布地址 %s 不是自有域名 %s）'
              % (base_host or BASE, site.get('custom_domain')))

    manifest = build_manifest()
    print('资源清单：%d 个文件，%.1f MB' % (manifest['count'], manifest['total_bytes'] / 1048576))
    print('清理旧文件：%d 个' % removed)
    print('页面数：%d（另含 404、robots.txt、sitemap.xml、llms.txt、llms-full.txt）' % len(published))


if __name__ == '__main__':
    main()
