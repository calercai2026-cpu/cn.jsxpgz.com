'use strict';
/**
 * 构建与发布。
 *
 * 构建：调用仓库里的 Python 生成器（src/build.py），产出 docs/。
 * 发布：两种方式
 *   - git   ：提交并推送到 GitHub，由 GitHub Actions 部署（试水阶段用）
 *   - rsync ：直接把 docs/ 同步到服务器（正式部署用）
 */
const fs = require('fs');
const path = require('path');
const { spawn, spawnSync } = require('child_process');
const { cfg, REPO, DOCS_DIR, PREVIEW_DIR } = require('./paths');

function run(cmd, args, opts) {
  return new Promise((resolve, reject) => {
    const p = spawn(cmd, args, { cwd: opts && opts.cwd ? opts.cwd : REPO, shell: true, ...opts });
    let out = '';
    let err = '';
    p.stdout.on('data', (d) => { out += d; });
    p.stderr.on('data', (d) => { err += d; });
    p.on('close', (code) => {
      if (code === 0) resolve(out);
      else reject(new Error((err || out || '命令失败').slice(-2000)));
    });
  });
}

function git(args) {
  return run('git', args);
}

/** 跑一次站点构建 */
async function build() {
  const started = Date.now();
  const out = await run(cfg.python, ['src/build.py']);
  return { ok: true, seconds: ((Date.now() - started) / 1000).toFixed(1), output: out.trim() };
}

/** 构建到本地预览目录（不覆盖 docs/） */
async function buildPreview() {
  const started = Date.now();
  const out = await run(cfg.python, ['src/build.py']);
  // 生成器写 docs/，再拷一份到预览目录
  if (fs.existsSync(PREVIEW_DIR)) {
    spawnSync('cmd', ['/c', 'rmdir', '/s', '/q', PREVIEW_DIR], { shell: false });
  }
  fs.mkdirSync(PREVIEW_DIR, { recursive: true });
  spawnSync('cmd', ['/c', 'xcopy', DOCS_DIR, PREVIEW_DIR, '/E', '/I', '/Y', '/Q'], { shell: false });
  return { ok: true, seconds: ((Date.now() - started) / 1000).toFixed(1), output: out.trim() };
}

/** 工作区状态 */
function status() {
  const st = spawnSync('git', ['status', '--porcelain'], { cwd: REPO, encoding: 'utf8' });
  const branch = spawnSync('git', ['rev-parse', '--abbrev-ref', 'HEAD'], { cwd: REPO, encoding: 'utf8' });
  const last = spawnSync('git', ['log', '-1', '--pretty=%h %s'], { cwd: REPO, encoding: 'utf8' });
  const rows = (st.stdout || '').split('\n').filter(Boolean).map((line) => ({
    status: line.slice(0, 2).trim(),
    file: line.slice(3),
  }));
  return {
    branch: (branch.stdout || '').trim(),
    lastCommit: (last.stdout || '').trim(),
    changed: rows,
    dirty: rows.length > 0,
  };
}

/** 提交并推送（GitHub 模式） */
async function publishGit(message) {
  const st = status();
  if (!st.dirty) return { ok: true, message: '没有待提交的改动', skipped: true };
  await git(['add', '-A']);
  await git(['commit', '-m', message || ('后台更新 ' + new Date().toISOString().slice(0, 16))]);
  await git(['push', cfg.publish.remote, cfg.publish.branch]);
  return { ok: true, message: '已提交并推送，GitHub Actions 会在 1–3 分钟内发布' };
}

/** 同步到服务器（rsync 模式） */
async function publishRsync() {
  const p = cfg.publish;
  if (!p.rsyncHost || !p.rsyncUser || !p.rsyncPath) {
    throw new Error('未配置 rsync 发布目标（rsyncHost / rsyncUser / rsyncPath）');
  }
  const target = p.rsyncUser + '@' + p.rsyncHost + ':' + p.rsyncPath + '/';
  const args = ['-az', '--delete', '--exclude', '.git'];
  if (p.rsyncSshPort) args.push('-e', 'ssh -p ' + p.rsyncSshPort);
  args.push(DOCS_DIR + '/', target);
  const out = await run('rsync', args);
  return { ok: true, message: '已同步到 ' + target, output: out.trim() };
}

/** 按配置里的 publish.mode 发布 */
async function publish(message) {
  if (cfg.publish.mode === 'rsync') return publishRsync();
  return publishGit(message);
}

/** 本地预览服务器：静态托管 docs/ */
function previewRoot() {
  return DOCS_DIR;
}

module.exports = { build, buildPreview, status, publish, publishGit, publishRsync, previewRoot, run, git };
