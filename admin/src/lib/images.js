'use strict';
/**
 * 图片管理。
 *
 * 站点里的图片是真实文件（docs/assets/img/xxx.webp），不是 base64。
 * 每张图有两份：正文用（原比例，限宽 1600）与卡片用（4:3 裁切）。
 * 替换图片时按原槽位的尺寸与格式重新生成，页面尺寸不变、布局不跳。
 */
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');
const { ASSET_DIR, cfg } = require('./paths');

/** 列出站点里的全部图片槽位 */
function listAssets() {
  if (!fs.existsSync(ASSET_DIR)) return [];
  const out = [];
  const walk = (dir) => {
    for (const name of fs.readdirSync(dir)) {
      const full = path.join(dir, name);
      const st = fs.statSync(full);
      if (st.isDirectory()) {
        walk(full);
      } else if (/\.(webp|jpg|jpeg|png)$/i.test(name)) {
        const rel = path.relative(ASSET_DIR, full).replace(/\\/g, '/');
        out.push({
          asset: rel,
          key: rel.replace(/\.(webp|jpg|jpeg|png)$/i, ''),
          bytes: st.size,
          dir: path.dirname(rel) === '.' ? '' : path.dirname(rel),
        });
      }
    }
  };
  walk(ASSET_DIR);
  out.sort((a, b) => a.asset.localeCompare(b.asset));
  return out;
}

/** 内容 JSON 里引用到的图片，用来标出「在用 / 未用」 */
function referencedAssets() {
  const refs = new Set();
  const contentDir = path.join(cfg.repo, 'src', 'content');
  if (!fs.existsSync(contentDir)) return refs;
  const walkJson = (v) => {
    if (typeof v === 'string') {
      if (v.startsWith('assets/')) refs.add(v.replace(/^assets\/img\//, ''));
    } else if (Array.isArray(v)) {
      v.forEach(walkJson);
    } else if (v && typeof v === 'object') {
      Object.values(v).forEach(walkJson);
    }
  };
  for (const f of fs.readdirSync(contentDir)) {
    if (!f.endsWith('.json')) continue;
    try {
      walkJson(JSON.parse(fs.readFileSync(path.join(contentDir, f), 'utf8')));
    } catch (e) { /* 跳过坏文件 */ }
  }
  return refs;
}

/**
 * 用一张新图替换站点里的某张图。
 * - 保持原文件的扩展名与所在目录
 * - **保持原来的像素尺寸**，页面布局不变、不跳动
 * - 同步重做 card 尺寸（4:3 居中裁切）
 * - 写入是原子的：先写临时文件，再改名
 */
async function replaceAsset(assetPath, buffer) {
  const full = path.join(ASSET_DIR, assetPath);
  if (!fs.existsSync(full)) throw new Error('找不到要替换的图片：' + assetPath);
  const dir = path.dirname(full);
  const ext = path.extname(full).toLowerCase();
  const stem = path.basename(full, ext);
  const q = cfg.imageQuality;

  const quality = ext === '.webp' ? q.webp : ext === '.png' ? q.png : q.jpg;
  const format = ext === '.png' ? 'png' : ext === '.webp' ? 'webp' : 'jpeg';

  // 目标尺寸取原图的像素，替换后布局不变
  let targetW = 0;
  let targetH = 0;
  try {
    const m = await sharp(full).metadata();
    targetW = m.width || 0;
    targetH = m.height || 0;
  } catch (e) { /* 读不到就按原图处理 */ }

  // 正文版：resize 到与原图完全一致的像素尺寸（cover 会裁切，contain 会留白）
  let body = sharp(buffer);
  if (targetW && targetH) {
    body = body.resize(targetW, targetH, { fit: 'cover', position: 'centre' });
  } else if (targetW) {
    body = body.resize({ width: targetW, withoutEnlargement: true });
  }
  await body.toFormat(format).toFile(full + '.tmp');

  // 卡片版：沿用原卡片图的尺寸
  const cardPath = path.join(dir, stem + '-card' + ext);
  if (fs.existsSync(cardPath)) {
    let card = sharp(buffer);
    try {
      const cm = await sharp(cardPath).metadata();
      if (cm.width && cm.height) {
        card = card.resize(cm.width, cm.height, { fit: 'cover', position: 'centre' });
      } else {
        card = card.resize(800, 600, { fit: 'cover', position: 'centre' });
      }
    } catch (e) {
      card = card.resize(800, 600, { fit: 'cover', position: 'centre' });
    }
    await card.toFormat(format).toFile(cardPath + '.tmp');
  }

  // 原子替换
  fs.renameSync(full + '.tmp', full);
  if (fs.existsSync(cardPath + '.tmp')) fs.renameSync(cardPath + '.tmp', cardPath);
  return { asset: assetPath, bytes: fs.statSync(full).size, w: targetW, h: targetH };
}

/** 上传新图（不替换任何东西），存成真实文件并返回可用的路径 */
async function uploadImage(buffer, name, dir) {
  const safe = String(name || 'image')
    .replace(/[^\w.\-一-龥]+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 80) || 'image';
  const targetDir = dir ? path.join(ASSET_DIR, dir) : ASSET_DIR;
  fs.mkdirSync(targetDir, { recursive: true });

  const stem = safe.replace(/\.(webp|jpg|jpeg|png)$/i, '');
  let file = path.join(targetDir, stem + '.webp');
  let n = 1;
  while (fs.existsSync(file)) {
    file = path.join(targetDir, stem + '-' + n + '.webp');
    n++;
  }
  const rel = path.relative(ASSET_DIR, file).replace(/\\/g, '/');

  await sharp(buffer)
    .resize({ width: 1600, withoutEnlargement: true })
    .webp({ quality: cfg.imageQuality.webp })
    .toFile(file);

  // 同步生成卡片版
  const card = file.replace(/\.webp$/, '-card.webp');
  await sharp(buffer)
    .resize(800, 600, { fit: 'cover', position: 'centre' })
    .webp({ quality: cfg.imageQuality.webp })
    .toFile(card);

  const meta = await sharp(file).metadata();
  return {
    asset: rel,
    card: path.relative(ASSET_DIR, card).replace(/\\/g, '/'),
    w: meta.width,
    h: meta.height,
    bytes: fs.statSync(file).size,
  };
}

/** 读取一张图用于预览 */
function readAsset(relPath) {
  const safe = path.normalize(relPath).replace(/^(\.\.[\\/])+/, '');
  const full = path.join(ASSET_DIR, safe);
  if (!full.startsWith(ASSET_DIR)) throw new Error('非法路径');
  if (!fs.existsSync(full)) throw new Error('图片不存在');
  return full;
}

module.exports = { listAssets, referencedAssets, replaceAsset, uploadImage, readAsset };
