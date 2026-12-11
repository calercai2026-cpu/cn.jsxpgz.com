'use strict';
/**
 * 鑫普中文站管理后台 —— 本地/服务器服务。
 *
 * 功能：内容编辑、图片替换与上传、本地预览、构建、发布。
 * 部署到公网服务器时，把 config.json 里的 host 改成 0.0.0.0 并设置 password。
 */
const fs = require('fs');
const path = require('path');
const express = require('express');

const { cfg, WEB_DIR, DOCS_DIR, DATA_DIR, UPLOAD_DIR, BACKUP_DIR } = require('./lib/paths');
const content = require('./lib/content');
const images = require('./lib/images');
const builder = require('./lib/builder');

const app = express();
app.use(express.json({ limit: '80mb' }));
app.use(express.raw({ type: ['image/*', 'application/octet-stream'], limit: '80mb' }));
app.use(express.urlencoded({ extended: true, limit: '80mb' }));
app.use(express.static(WEB_DIR));

for (const d of [DATA_DIR, UPLOAD_DIR, BACKUP_DIR]) {
  if (!fs.existsSync(d)) fs.mkdirSync(d, { recursive: true });
}

// ------------------------------------------------------------------ 工具

function ok(res, data) { res.json({ ok: true, ...data }); }
function fail(res, err, code = 400) {
  res.status(code).json({ ok: false, message: err && err.message ? err.message : String(err) });
}
function wrap(fn) {
  return async (req, res) => {
    try { await fn(req, res); }
    catch (e) { fail(res, e); }
  };
}

/** 登录口令校验：留空时不做校验 */
function auth(req, res, next) {
  if (!cfg.password) return next();
  const given = req.get('x-admin-token') || req.query.token || '';
  if (given === cfg.password) return next();
  res.status(401).json({ ok: false, message: '口令不正确' });
}

app.use('/api', auth);

// ------------------------------------------------------------------ 概览

app.get('/api/health', (req, res) => {
  ok(res, {
    repo: cfg.repo,
    repoExists: fs.existsSync(cfg.repo),
    python: cfg.python,
    host: cfg.host,
    port: cfg.port,
    publishMode: cfg.publish.mode,
    hasPassword: !!cfg.password,
  });
});

app.get('/api/status', wrap(async (req, res) => {
  ok(res, {
    git: builder.status(),
    publish: { mode: cfg.publish.mode, branch: cfg.publish.branch },
    contentFiles: content.listFiles(),
  });
}));

// ------------------------------------------------------------------ 内容

app.get('/api/content/files', (req, res) => {
  ok(res, {
    files: content.listFiles(),
    meta: content.FILE_META,
  });
});

/** 读一个内容文件，带字段列表 */
app.get('/api/content/:file', wrap(async (req, res) => {
  const file = String(req.params.file);
  if (!content.listFiles().includes(file)) throw new Error('未知的内容文件：' + file);
  const obj = content.read(file);
  ok(res, { file, data: obj, fields: content.collectFields(obj, '', []) });
}));

/** 保存一个内容文件（整体写入，带备份与校验） */
app.post('/api/content/:file', wrap(async (req, res) => {
  const file = String(req.params.file);
  if (!content.listFiles().includes(file)) throw new Error('未知的内容文件：' + file);
  const data = req.body && req.body.data;
  const errors = content.validate(file, data);
  if (errors.length) {
    res.status(400).json({ ok: false, message: '内容校验未通过', errors });
    return;
  }
  content.write(file, data);
  ok(res, { file, saved: true });
}));

/** 改单个字段：只替换目标那几个字符，其余字节不动 */
app.post('/api/content/:file/field', wrap(async (req, res) => {
  const file = String(req.params.file);
  const { path: p, value } = req.body || {};
  if (!p) throw new Error('缺少 path');
  const obj = content.read(file);
  if (!obj) throw new Error('内容文件不存在：' + file);
  content.backup(file);
  content.setPath(obj, p, value);
  const errors = content.validate(file, obj);
  if (errors.length) {
    res.status(400).json({ ok: false, message: '内容校验未通过', errors });
    return;
  }
  fs.writeFileSync(
    path.join(cfg.repo, 'src', 'content', file),
    JSON.stringify(obj, null, 1) + '\n', 'utf8');
  ok(res, { file, path: p, saved: true });
}));

/** 列出某类内容的条目（用于选择要编辑哪一条） */
app.get('/api/content/:file/items', wrap(async (req, res) => {
  const file = String(req.params.file);
  const obj = content.read(file);
  if (!obj) throw new Error('内容文件不存在');
  const key = String(req.query.key || 'items');
  const list = obj[key] || [];
  ok(res, {
    file, key,
    items: list.map((it, i) => ({
      index: i,
      slug: it.slug || '',
      title: it.title || it.name || '',
      date: it.date || '',
      section: it.industry || it.category || '',
    })),
  });
}));

// ------------------------------------------------------------------ 图片

app.get('/api/images', wrap(async (req, res) => {
  const refs = images.referencedAssets();
  const all = images.listAssets();
  const q = String(req.query.q || '').toLowerCase();
  let list = all;
  if (q) list = list.filter((a) => a.asset.toLowerCase().includes(q));
  ok(res, {
    total: all.length,
    items: list.map((a) => ({ ...a, used: refs.has(a.asset) })),
  });
}));

/** 替换一张图：请求体是原始图片字节 */
app.post('/api/images/replace', wrap(async (req, res) => {
  const asset = String(req.query.asset || '');
  const buf = req.body;
  if (!Buffer.isBuffer(buf) || !buf.length) throw new Error('没有收到图片数据');
  const r = await images.replaceAsset(asset, buf, {});
  ok(res, r);
}));

/** 上传新图 */
app.post('/api/images/upload', wrap(async (req, res) => {
  const buf = req.body;
  if (!Buffer.isBuffer(buf) || !buf.length) throw new Error('没有收到图片数据');
  const name = String(req.query.name || 'image');
  const dir = String(req.query.dir || '');
  const r = await images.uploadImage(buf, name, dir);
  ok(res, r);
}));

/** 预览某张图 */
app.get('/api/images/raw', wrap(async (req, res) => {
  const rel = String(req.query.path || '');
  const full = images.readAsset(rel);
  const ext = path.extname(full).toLowerCase();
  const mime = ext === '.png' ? 'image/png' : ext === '.webp' ? 'image/webp' : 'image/jpeg';
  res.setHeader('Content-Type', mime);
  res.setHeader('Cache-Control', 'no-store');
  fs.createReadStream(full).pipe(res);
}));

// ------------------------------------------------------------------ 构建与发布

app.post('/api/build', wrap(async (req, res) => {
  const r = await builder.build();
  ok(res, r);
}));

app.post('/api/preview', wrap(async (req, res) => {
  const r = await builder.buildPreview();
  ok(res, r);
}));

app.post('/api/publish', wrap(async (req, res) => {
  const message = String((req.body && req.body.message) || '');
  const r = await builder.publish(message);
  ok(res, r);
}));

app.get('/api/diff', wrap(async (req, res) => {
  const st = builder.status();
  ok(res, { changed: st.changed, branch: st.branch, lastCommit: st.lastCommit });
}));

// ------------------------------------------------------------------ 站点预览

// 预览：把 docs/ 当静态目录挂在 /site 下
app.use('/site', express.static(DOCS_DIR, { extensions: ['html'] }));
app.get('/', (req, res) => res.redirect('/admin/'));
app.get('/admin', (req, res) => res.redirect('/admin/'));
app.get('/admin/', (req, res) => res.sendFile(path.join(WEB_DIR, 'index.html')));

app.listen(cfg.port, cfg.host, () => {
  const shown = cfg.host === '0.0.0.0' ? 'localhost' : cfg.host;
  console.log('鑫普中文站管理后台已启动：http://' + shown + ':' + cfg.port + '/');
  console.log('  仓库：' + cfg.repo);
  console.log('  发布方式：' + cfg.publish.mode + (cfg.password ? '（已启用口令）' : '（未设口令，仅限本机）'));
});
