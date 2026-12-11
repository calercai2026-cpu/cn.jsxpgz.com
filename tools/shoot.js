'use strict';
/**
 * 用 Chrome DevTools Protocol 截图（Node 24 自带 WebSocket，无需装包）。
 *
 * 为什么不用 --screenshot 命令行截图：
 * 命令行截图在页面很高时会漏画一部分图片，看起来像"图片空白"，
 * 其实是采样时机的问题。CDP 可以等所有图片 complete 之后再截，
 * 结论才可靠。
 *
 * 用法： node tools/shoot.js <输出目录>
 */
const { spawn } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const BASE = 'http://127.0.0.1:8181/site/';
const PORT = 9333;

const PAGES = [
  ['01-home', '', 1440, 900],
  ['02-cases-index', 'cases/', 1440, 900],
  ['03-case-lfp', 'cases/lithium-battery/lfp-spray-drying/', 1440, 900],
  ['04-products', 'products/', 1440, 900],
  ['05-contact', 'contact/', 1440, 900],
  ['06-news', 'news/', 1440, 900],
  ['07-about', 'about/', 1440, 900],
  ['08-product-lpg', 'products/spray-drying/centrifugal-spray-dryer/', 1440, 900],
  ['09-product-ypg', 'products/spray-drying/pressure-spray-dryer/', 1440, 900],
  ['m01-home', '', 390, 780],
  ['m02-cases-index', 'cases/', 390, 780],
  ['m03-case-lfp', 'cases/lithium-battery/lfp-spray-drying/', 390, 780],
  ['m04-products', 'products/', 390, 780],
  ['m05-contact', 'contact/', 390, 780],
];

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
    const events = [];

    socket.addEventListener('open', () => resolve(api));
    socket.addEventListener('error', reject);
    socket.addEventListener('message', (event) => {
      const message = JSON.parse(event.data);
      if (message.id && pending.has(message.id)) {
        const { resolve: done, reject: fail } = pending.get(message.id);
        pending.delete(message.id);
        if (message.error) fail(new Error(JSON.stringify(message.error)));
        else done(message.result);
      } else if (message.method) {
        events.push(message.method);
      }
    });

    const api = {
      events,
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

async function main() {
  const outDir = process.argv[2] || path.join(__dirname, '..', '.shots');
  fs.mkdirSync(outDir, { recursive: true });
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'xinpu-chrome-'));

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

  for (const [name, page, width, height] of PAGES) {
    await client.send('Emulation.setDeviceMetricsOverride', {
      width, height, deviceScaleFactor: 1, mobile: width < 700,
    });
    await client.send('Page.navigate', { url: BASE + page });
    await sleep(1200);

    // 先滚到底再滚回顶：懒加载图片只有进入视口才会开始下载
    await client.send('Runtime.evaluate', {
      expression: `(async () => {
        const step = window.innerHeight;
        const total = document.body.scrollHeight;
        for (let y = 0; y < total; y += step) {
          window.scrollTo(0, y);
          await new Promise(r => setTimeout(r, 120));
        }
        window.scrollTo(0, total);
        await new Promise(r => setTimeout(r, 400));
        window.scrollTo(0, 0);
        await new Promise(r => setTimeout(r, 300));
      })()`,
      awaitPromise: true, returnByValue: true,
    });

    // 再等所有图片解码完成
    const readyResult = await client.send('Runtime.evaluate', {
      expression: `(async () => {
        const imgs = Array.from(document.images);
        await Promise.all(imgs.map(img => img.complete && img.naturalWidth > 0
          ? Promise.resolve()
          : new Promise(res => {
              img.addEventListener('load', res, { once: true });
              img.addEventListener('error', res, { once: true });
              setTimeout(res, 8000);
            })));
        const broken = imgs.filter(i => !i.complete || i.naturalWidth === 0)
          .map(i => i.getAttribute('src'));
        return JSON.stringify({
          total: imgs.length,
          broken: broken,
          height: document.body.scrollHeight,
        });
      })()`,
      awaitPromise: true,
      returnByValue: true,
    });

    let info = { total: 0, broken: [], height: 0 };
    try {
      info = JSON.parse(readyResult.result.value);
    } catch (err) { /* 保留默认 */ }

    const shot = await client.send('Page.captureScreenshot', {
      format: 'png', captureBeyondViewport: true, fromSurface: true,
    });
    const file = path.join(outDir, name + '.png');
    fs.writeFileSync(file, Buffer.from(shot.data, 'base64'));

    // 再补一张首屏（不超出视口），用来核对页头与首屏区块
    await client.send('Runtime.evaluate', {
      expression: 'window.scrollTo(0,0); new Promise(r=>setTimeout(r,300))',
      awaitPromise: true, returnByValue: true,
    });
    const topShot = await client.send('Page.captureScreenshot', {
      format: 'png', fromSurface: true,
    });
    const topFile = path.join(outDir, name + '-top.png');
    fs.writeFileSync(topFile, Buffer.from(topShot.data, 'base64'));

    console.log(name + '  ' + fs.statSync(file).size + ' B (整页)  '
      + fs.statSync(topFile).size + ' B (首屏)  图片 ' + info.total
      + ' 张，未加载 ' + info.broken.length + ' 张'
      + (info.broken.length ? ' -> ' + info.broken.slice(0, 3).join(' | ') : ''));
  }

  client.close();
  chrome.kill();
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch (err) { /* 忽略 */ }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
