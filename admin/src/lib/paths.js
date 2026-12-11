'use strict';
/**
 * 鑫普中文站管理后台 —— 配置与路径。
 *
 * 与路径相关的配置全部来自 config.json，不写死任何绝对路径，
 * 这样同一套代码既能在本机跑，也能直接拷到服务器上跑。
 */
const fs = require('fs');
const path = require('path');

const APP_DIR = path.resolve(__dirname, '..', '..');
const CONFIG_FILE = path.join(APP_DIR, 'config.json');

const DEFAULT_CONFIG = {
  // 站点仓库根目录（用相对路径，部署到服务器时不用改）
  repo: '..',
  port: 8181,
  // 监听地址：默认只监听本机。放到公网服务器上时改成 '0.0.0.0'
  host: '127.0.0.1',
  // 管理后台登录口令（留空 = 不需要登录，仅建议本机使用）
  password: '',
  python: 'python',
  // 发布方式：'git' 推 GitHub Pages，'rsync' 同步到服务器
  publish: {
    mode: 'git',
    branch: 'main',
    remote: 'origin',
    // rsync 模式的目标
    rsyncHost: '',
    rsyncUser: '',
    rsyncPath: '',
    rsyncSshPort: '',
  },
  imageQuality: { webp: 82, jpg: 88, png: 9 },
};

function loadConfig() {
  let cfg = { ...DEFAULT_CONFIG };
  if (fs.existsSync(CONFIG_FILE)) {
    try {
      const raw = JSON.parse(fs.readFileSync(CONFIG_FILE, 'utf8'));
      cfg = { ...cfg, ...raw, publish: { ...DEFAULT_CONFIG.publish, ...(raw.publish || {}) } };
    } catch (e) {
      console.error('config.json 解析失败，使用默认配置：', e.message);
    }
  }
  if (!path.isAbsolute(cfg.repo)) {
    cfg.repo = path.resolve(APP_DIR, cfg.repo);
  }
  return cfg;
}

const cfg = loadConfig();

function req(file) {
  const p = path.join(cfg.repo, file);
  if (!fs.existsSync(p)) throw new Error('路径不存在：' + file);
  return p;
}

module.exports = {
  APP_DIR,
  CONFIG_FILE,
  cfg,
  REPO: cfg.repo,
  CONTENT_DIR: path.join(cfg.repo, 'src', 'content'),
  ASSET_DIR: path.join(cfg.repo, 'docs', 'assets', 'img'),
  DOCS_DIR: path.join(cfg.repo, 'docs'),
  DATA_DIR: path.join(APP_DIR, 'data'),
  WEB_DIR: path.join(APP_DIR, 'web'),
  UPLOAD_DIR: path.join(APP_DIR, 'data', 'uploads'),
  BACKUP_DIR: path.join(APP_DIR, 'data', 'backups'),
  PREVIEW_DIR: path.join(APP_DIR, 'data', 'preview'),
  req,
};
