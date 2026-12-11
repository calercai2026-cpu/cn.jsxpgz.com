'use strict';
/**
 * 内容读写。
 *
 * 内容源文件是仓库 src/content/ 下的 JSON，工具直接改这些文件，
 * 不建数据库、也不留第二份副本。每次保存前自动备份。
 */
const fs = require('fs');
const path = require('path');
const { CONTENT_DIR, BACKUP_DIR } = require('./paths');

/** 内容文件的中文字段说明，后台表单据此生成 */
const FILE_META = {
  'site.json': { label: '站点信息', desc: '公司名、联系方式、首页主视觉与导航文案' },
  'cases.json': { label: '工程案例（物料页）', desc: '每个物料一页：正文、图集、参数表、FAQ' },
  'products.json': { label: '产品中心', desc: '设备分类与设备详情' },
  'news.json': { label: '技术资讯', desc: '文章与新闻' },
  'pages.json': { label: '页面文案', desc: '关于、联系等固定页面的文字' },
};

function listFiles() {
  if (!fs.existsSync(CONTENT_DIR)) return [];
  return fs.readdirSync(CONTENT_DIR).filter((f) => f.endsWith('.json')).sort();
}

function read(file) {
  const p = path.join(CONTENT_DIR, file);
  if (!fs.existsSync(p)) return null;
  return JSON.parse(fs.readFileSync(p, 'utf8'));
}

function backup(file) {
  if (!fs.existsSync(BACKUP_DIR)) fs.mkdirSync(BACKUP_DIR, { recursive: true });
  const src = path.join(CONTENT_DIR, file);
  if (!fs.existsSync(src)) return null;
  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  const dst = path.join(BACKUP_DIR, stamp + '-' + file);
  fs.copyFileSync(src, dst);
  return dst;
}

/**
 * 按路径写一个值，其余字节不动 —— 这样 git diff 只有一行。
 * path 形如 'items.3.title'，数组下标用数字。
 */
function setPath(obj, pathStr, value) {
  const parts = pathStr.split('.');
  let cur = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    const k = parts[i];
    if (cur[k] === undefined) cur[k] = /^\d+$/.test(parts[i + 1]) ? [] : {};
    cur = cur[k];
  }
  cur[parts[parts.length - 1]] = value;
  return obj;
}

function getPath(obj, pathStr) {
  const parts = pathStr.split('.');
  let cur = obj;
  for (const p of parts) {
    if (cur === null || cur === undefined) return undefined;
    cur = cur[p];
  }
  return cur;
}

/** 找出所有可编辑的字符串字段，供后台表单列出 */
function collectFields(obj, prefix, out) {
  out = out || [];
  if (Array.isArray(obj)) {
    obj.forEach((v, i) => collectFields(v, prefix + '.' + i, out));
  } else if (obj && typeof obj === 'object') {
    Object.keys(obj).forEach((k) => {
      const v = obj[k];
      const p = prefix ? prefix + '.' + k : k;
      if (typeof v === 'string') {
        out.push({ path: p, value: v, key: k });
      } else if (typeof v === 'number' || typeof v === 'boolean') {
        out.push({ path: p, value: v, key: k });
      } else if (v && typeof v === 'object') {
        collectFields(v, p, out);
      }
    });
  }
  return out;
}

function write(file, obj) {
  backup(file);
  const p = path.join(CONTENT_DIR, file);
  fs.writeFileSync(p, JSON.stringify(obj, null, 1) + '\n', 'utf8');
  return p;
}

/** 校验：内容文件必须能解析，且关键字段齐全 */
function validate(file, obj) {
  const errors = [];
  if (!obj || typeof obj !== 'object') {
    errors.push('内容不是对象');
    return errors;
  }
  if (file === 'cases.json') {
    if (!Array.isArray(obj.items) || !obj.items.length) errors.push('cases.items 为空');
    (obj.items || []).forEach((c, i) => {
      if (!c.slug) errors.push('items[' + i + '] 缺 slug');
      if (!c.title) errors.push('items[' + i + '] 缺 title');
      if (!c.industry) errors.push('items[' + i + '] 缺 industry');
      if (!Array.isArray(c.sections) || !c.sections.length) errors.push('items[' + i + '] 缺 sections');
      if (!Array.isArray(c.gallery) || !c.gallery.length) errors.push('items[' + i + '] 缺 gallery');
    });
  }
  if (file === 'site.json') {
    ['name', 'short_name', 'description', 'contact'].forEach((k) => {
      if (!obj[k]) errors.push('缺 ' + k);
    });
  }
  return errors;
}

module.exports = { FILE_META, listFiles, read, write, backup, setPath, getPath, collectFields, validate };
