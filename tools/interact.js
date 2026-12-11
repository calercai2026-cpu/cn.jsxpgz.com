'use strict';
/**
 * 交互级验证：真的去点，而不是只看静态截图。
 *
 * 验证三件事：
 *   1. 图集灯箱点开的是当前站点下的图片，不跳到未上线域名
 *   2. 灯箱能打开、能关闭
 *   3. 移动端抽屉菜单能展开、子菜单能展开
 *
 * 用法： node tools/interact.js
 * 前提：后台服务已启动（http://127.0.0.1:8181/site/）
 */
const { spawn } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const BASE = 'http://127.0.0.1:8181/site/';
const PORT = 9335;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function fetchJson(url, options) {
  const res = await fetch(url, options);
  return res.json();
}

function connect(wsUrl) {
  return new Promise((resolve, reject) => {
    const socket = new WebSocket(wsUrl);
    let nextId = 1;
    const pending = new Map();

    socket.addEventListener('open', () => resolve(api));
    socket.addEventListener('error', reject);
    socket.addEventListener('message', (event) => {
      const message = JSON.parse(event.data);
      if (message.id && pending.has(message.id)) {
        const { resolve: done, reject: fail } = pending.get(message.id);
        pending.delete(message.id);
        if (message.error) fail(new Error(JSON.stringify(message.error)));
        else done(message.result);
      }
    });

    const api = {
      send(method, params) {
        const id = nextId++;
        return new Promise((done, fail) => {
          pending.set(id, { resolve: done, reject: fail });
          socket.send(JSON.stringify({ id, method, params: params || {} }));
        });
      },
      close() { socket.close(); },
    };
  });
}

async function evaluate(client, expression) {
  const result = await client.send('Runtime.evaluate', {
    expression, awaitPromise: true, returnByValue: true,
  });
  if (result.exceptionDetails) {
    throw new Error(result.exceptionDetails.text || '页面脚本异常');
  }
  return result.result.value;
}

let failures = 0;
function check(label, ok, detail) {
  console.log((ok ? '  ✓ ' : '  ✗ ') + label + (detail ? '  →  ' + detail : ''));
  if (!ok) failures++;
}

async function main() {
  const outDir = path.join(__dirname, '..', '.shots');
  fs.mkdirSync(outDir, { recursive: true });
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'xinpu-interact-'));

  const chrome = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
    '--remote-debugging-port=' + PORT, '--user-data-dir=' + profile,
    '--no-first-run', '--no-default-browser-check', '--disable-extensions',
    'about:blank',
  ], { stdio: 'ignore' });

  let ready = false;
  for (let i = 0; i < 60; i++) {
    try {
      await fetchJson('http://127.0.0.1:' + PORT + '/json/version');
      ready = true;
      break;
    } catch (err) {
      await sleep(250);
    }
  }
  if (!ready) {
    chrome.kill();
    throw new Error('Chrome 调试端口没起来');
  }

  const target = await fetchJson('http://127.0.0.1:' + PORT + '/json/new?about:blank',
    { method: 'PUT' });
  const client = await connect(target.webSocketDebuggerUrl);
  await client.send('Page.enable');
  await client.send('Runtime.enable');

  /* ---------------------------------------------- 桌面端：图集灯箱 */
  console.log('\n[桌面端 1440×900] 案例页图集灯箱');
  await client.send('Emulation.setDeviceMetricsOverride', {
    width: 1440, height: 900, deviceScaleFactor: 1, mobile: false,
  });
  await client.send('Page.navigate', { url: BASE + 'cases/lithium-battery/lfp-spray-drying/' });
  await sleep(2000);

  const galleryInfo = await evaluate(client, `JSON.stringify({
    links: document.querySelectorAll('.gallery-link').length,
    firstHref: (document.querySelector('.gallery-link') || {}).href || null,
    firstSrc: (document.querySelector('.gallery-link img') || {}).getAttribute
      ? document.querySelector('.gallery-link img').getAttribute('src') : null,
    alts: Array.from(document.querySelectorAll('.gallery-link img')).map(i => i.alt),
  })`);
  const gallery = JSON.parse(galleryInfo);
  check('案例页有图集', gallery.links > 0, gallery.links + ' 张');
  check('每张图都有 alt', gallery.alts.every(a => a && a.length >= 6),
    gallery.alts[0] || '(空)');

  // 点第一张图
  const before = await evaluate(client, 'location.href');
  await evaluate(client, `document.querySelector('.gallery-link').click(); 'clicked'`);
  await sleep(600);

  const lightbox = JSON.parse(await evaluate(client, `JSON.stringify({
    open: document.querySelector('.lightbox').classList.contains('is-open'),
    src: (document.querySelector('.lightbox img') || {}).src || '',
    alt: (document.querySelector('.lightbox img') || {}).alt || '',
    bodyLocked: document.body.style.overflow === 'hidden',
  })`));

  check('灯箱已打开', lightbox.open);
  check('灯箱图片来自当前站点', lightbox.src.startsWith('http://127.0.0.1:8181/'),
    lightbox.src);
  check('灯箱没跳到外部域名', !/cn\.jsxpgz\.com/.test(lightbox.src), lightbox.src);
  check('灯箱图片与图集 alt 一致', lightbox.alt === gallery.alts[0], lightbox.alt);
  check('打开时锁住页面滚动', lightbox.bodyLocked);

  const after = await evaluate(client, 'location.href');
  check('点击后地址未跳转', before === after, after);

  // 截图：灯箱打开的样子
  const shot = await client.send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(outDir, 'i01-lightbox-open.png'), Buffer.from(shot.data, 'base64'));

  // 关闭
  await evaluate(client, `document.querySelector('.lightbox-close').click(); 'closed'`);
  await sleep(400);
  const closed = JSON.parse(await evaluate(client, `JSON.stringify({
    open: document.querySelector('.lightbox').classList.contains('is-open'),
    bodyLocked: document.body.style.overflow === 'hidden',
  })`));
  check('灯箱可关闭', !closed.open);
  check('关闭后恢复滚动', !closed.bodyLocked);

  // 点遮罩关闭
  await evaluate(client, `document.querySelector('.gallery-link').click(); 'clicked'`);
  await sleep(400);
  await evaluate(client, `document.querySelector('.lightbox').click(); 'closed'`);
  await sleep(300);
  const closedByBackdrop = await evaluate(client,
    `document.querySelector('.lightbox').classList.contains('is-open')`);
  check('点遮罩也能关闭', !closedByBackdrop);

  /* ---------------------------------------------- 移动端：抽屉菜单 */
  console.log('\n[移动端 390×780] 导航抽屉与二级菜单');
  await client.send('Emulation.setDeviceMetricsOverride', {
    width: 390, height: 780, deviceScaleFactor: 1, mobile: true,
  });
  await client.send('Page.navigate', { url: BASE + '' });
  await sleep(1800);

  const toggleVisible = await evaluate(client, `(() => {
    const t = document.querySelector('.nav-toggle');
    if (!t) return 'missing';
    const box = t.getBoundingClientRect();
    return getComputedStyle(t).display !== 'none' && box.width > 0 ? 'visible' : 'hidden';
  })()`);
  check('移动端显示汉堡按钮', toggleVisible === 'visible', toggleVisible);

  await evaluate(client, `document.querySelector('.nav-toggle').click(); 'clicked'`);
  await sleep(500);
  const drawer = JSON.parse(await evaluate(client, `JSON.stringify({
    open: document.getElementById('site-nav').classList.contains('is-open'),
    expanded: document.querySelector('.nav-toggle').getAttribute('aria-expanded'),
    links: document.querySelectorAll('#site-nav a').length,
  })`));
  check('抽屉菜单能展开', drawer.open);
  check('aria-expanded 同步', drawer.expanded === 'true', drawer.expanded);
  check('抽屉里有导航链接', drawer.links > 3, drawer.links + ' 条');

  const drawerShot = await client.send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(outDir, 'i02-mobile-drawer.png'),
    Buffer.from(drawerShot.data, 'base64'));

  // 二级菜单
  const hasChildren = await evaluate(client,
    `document.querySelectorAll('.nav-item.has-children').length`);
  if (hasChildren > 0) {
    await evaluate(client, `document.querySelector('.sub-toggle').click(); 'clicked'`);
    await sleep(400);
    const sub = JSON.parse(await evaluate(client, `JSON.stringify({
      open: document.querySelector('.nav-item.has-children').classList.contains('is-open'),
      expanded: document.querySelector('.sub-toggle').getAttribute('aria-expanded'),
      visible: (() => {
        const ul = document.querySelector('.nav-item.has-children .sub-menu');
        return ul ? getComputedStyle(ul).display !== 'none' : false;
      })(),
    })`));
    check('二级菜单能展开', sub.open);
    check('二级菜单 aria-expanded 同步', sub.expanded === 'true', sub.expanded);
    check('二级菜单可见', sub.visible);

    const subShot = await client.send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(outDir, 'i03-mobile-submenu.png'),
      Buffer.from(subShot.data, 'base64'));
  } else {
    check('存在二级菜单', false, '页面里没有 .nav-item.has-children');
  }

  // 点链接后抽屉应自动收起
  await evaluate(client, `document.querySelector('.nav-toggle').click(); 'closed'`);
  await sleep(300);
  await evaluate(client, `(() => {
    const a = document.querySelector('#site-nav a[href*="cases/"]');
    if (a) a.click();
    return 'clicked';
  })()`);
  await sleep(1200);
  const navAfter = await evaluate(client, `JSON.stringify({
    url: String(location.href),
    navOpen: (document.getElementById('site-nav') || { className: '' }).className
      .indexOf('is-open') >= 0,
  })`);
  const afterNav = JSON.parse(navAfter);
  check('点导航后进入案例页', afterNav.url.indexOf('cases') >= 0, afterNav.url);
  check('跳转后抽屉已收起', !afterNav.navOpen);

  client.close();
  chrome.kill();
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch (err) { /* 忽略 */ }

  console.log('\n' + (failures === 0
    ? '✓ 交互验证全部通过'
    : '✗ ' + failures + ' 项交互验证未通过'));
  process.exit(failures === 0 ? 0 : 1);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
