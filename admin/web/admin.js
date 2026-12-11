'use strict';
/**
 * 鑫普中文站管理后台 —— 前端。
 */
(function () {
  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

  let currentFile = null;
  let currentData = null;
  let token = localStorage.getItem('xp_admin_token') || '';

  // ------------------------------------------------------------------ 工具

  function toast(msg, kind) {
    const el = $('#toast');
    el.textContent = msg;
    el.className = 'toast is-show' + (kind ? ' is-' + kind : '');
    clearTimeout(el._t);
    el._t = setTimeout(() => { el.className = 'toast'; }, 3600);
  }

  async function api(path, opts) {
    opts = opts || {};
    const headers = Object.assign({}, opts.headers || {});
    if (token) headers['x-admin-token'] = token;
    if (opts.json !== undefined) {
      headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(opts.json);
    }
    const res = await fetch(path, { method: opts.method || 'GET', headers, body: opts.body });
    const ct = res.headers.get('content-type') || '';
    if (!ct.includes('json')) {
      if (!res.ok) throw new Error('请求失败：' + res.status);
      return res;
    }
    const data = await res.json();
    if (!res.ok || data.ok === false) {
      const extra = (data.errors || []).length ? '：' + data.errors.slice(0, 3).join('；') : '';
      throw new Error((data.message || '请求失败') + extra);
    }
    return data;
  }

  // ------------------------------------------------------------------ 标签页

  $$('.tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      $$('.tab').forEach((t) => t.classList.remove('is-active'));
      $$('.panel').forEach((p) => p.classList.remove('is-active'));
      tab.classList.add('is-active');
      $('#panel-' + tab.dataset.tab).classList.add('is-active');
      if (tab.dataset.tab === 'images') loadImages();
      if (tab.dataset.tab === 'publish') loadDiff();
    });
  });

  // ------------------------------------------------------------------ 概览

  async function loadOverview() {
    try {
      const h = await api('/api/health');
      $('#status-chip').textContent = '已连接';
      $('#status-chip').className = 'chip is-ok';
      setKv('#status-table', {
        '仓库路径': h.repo,
        '仓库存在': h.repoExists ? '是' : '否',
        'Python': h.python,
        '监听地址': h.host + ':' + h.port,
        '后台口令': h.hasPassword ? '已启用' : '未设置（仅限本机使用）',
      });
      setKv('#publish-table', {
        '发布方式': h.publishMode === 'rsync' ? 'rsync 同步到服务器' : 'git 推送 GitHub Pages',
      });
    } catch (e) {
      $('#status-chip').textContent = '连接失败';
      $('#status-chip').className = 'chip is-err';
      toast(e.message, 'err');
    }
    try {
      const s = await api('/api/status');
      const g = s.git || {};
      setKv('#status-table', {
        '当前分支': g.branch,
        '最近提交': g.lastCommit,
        '待提交改动': (g.changed || []).length + ' 个文件',
      }, true);
    } catch (e) { /* 概览不因状态失败而中断 */ }
  }

  function setKv(sel, obj, append) {
    const tb = $(sel + ' tbody');
    if (!append) tb.innerHTML = '';
    Object.keys(obj).forEach((k) => {
      const tr = document.createElement('tr');
      const a = document.createElement('td');
      const b = document.createElement('td');
      a.textContent = k;
      b.textContent = obj[k];
      tr.appendChild(a); tr.appendChild(b);
      tb.appendChild(tr);
    });
  }

  $('#btn-build').addEventListener('click', async () => {
    const log = $('#build-log');
    log.textContent = '构建中…';
    try {
      const r = await api('/api/build', { method: 'POST' });
      log.textContent = r.output || '构建完成';
      toast('构建完成，用时 ' + r.seconds + ' 秒', 'ok');
      loadOverview();
    } catch (e) {
      log.textContent = e.message;
      toast(e.message, 'err');
    }
  });

  $('#btn-preview').addEventListener('click', async () => {
    const log = $('#build-log');
    log.textContent = '构建中…';
    try {
      const r = await api('/api/preview', { method: 'POST' });
      log.textContent = r.output || '构建完成';
      toast('预览已刷新', 'ok');
    } catch (e) {
      log.textContent = e.message;
      toast(e.message, 'err');
    }
  });

  // ------------------------------------------------------------------ 内容

  async function loadFiles() {
    try {
      const r = await api('/api/content/files');
      const ul = $('#file-list');
      ul.innerHTML = '';
      (r.files || []).forEach((f) => {
        const meta = (r.meta || {})[f] || {};
        const li = document.createElement('li');
        li.innerHTML = '<span>' + f + '</span><span>' + (meta.label || '') + '</span>';
        li.addEventListener('click', () => selectFile(f));
        ul.appendChild(li);
      });
      if (r.files && r.files.length && !currentFile) selectFile(r.files[0]);
    } catch (e) { toast(e.message, 'err'); }
  }

  async function selectFile(file) {
    try {
      const r = await api('/api/content/' + encodeURIComponent(file));
      currentFile = file;
      currentData = r.data;
      $$('.file-list li').forEach((li) => {
        li.classList.toggle('is-active', li.textContent.indexOf(file) === 0);
      });
      $('#content-title').textContent = file + ' — 编辑';
      $('#btn-save-content').disabled = false;
      renderFields(r.fields || []);
      await loadItems(file);
    } catch (e) { toast(e.message, 'err'); }
  }

  async function loadItems(file) {
    try {
      const r = await api('/api/content/' + encodeURIComponent(file) + '/items');
      const sel = $('#item-select');
      const prev = sel.value;
      sel.innerHTML = '<option value="">（全部条目）</option>';
      (r.items || []).forEach((it) => {
        const o = document.createElement('option');
        o.value = String(it.index);
        o.textContent = '#' + it.index + ' ' + (it.title || it.slug || '');
        sel.appendChild(o);
      });
      if (prev) sel.value = prev;
    } catch (e) { /* 条目列表可选 */ }
  }

  function renderFields(fields) {
    const box = $('#field-list');
    box.innerHTML = '';
    fields.forEach((f) => {
      const row = document.createElement('div');
      row.className = 'field-row';
      row.dataset.path = f.path;
      const label = document.createElement('div');
      label.className = 'field-label';
      label.textContent = f.path;
      const input = document.createElement('textarea');
      input.value = f.value === undefined || f.value === null ? '' : String(f.value);
      input.rows = Math.min(8, Math.max(2, Math.ceil(input.value.length / 60) + 1));
      input.addEventListener('input', () => {
        input.style.height = 'auto';
        input.style.height = input.scrollHeight + 'px';
      });
      row.appendChild(label);
      row.appendChild(input);
      box.appendChild(row);
    });
    applyFilter();
  }

  $('#field-filter').addEventListener('input', applyFilter);

  function applyFilter() {
    const q = $('#field-filter').value.trim().toLowerCase();
    const itemSel = $('#item-select');
    const itemVal = itemSel.value;
    $$('#field-list .field-row').forEach((row) => {
      const p = row.dataset.path;
      let show = !q || p.toLowerCase().indexOf(q) >= 0;
      if (show && itemVal !== '') {
        show = p.startsWith('items.' + itemVal + '.');
      }
      row.style.display = show ? '' : 'none';
    });
  }

  $('#item-select').addEventListener('change', applyFilter);

  $('#btn-save-content').addEventListener('click', async () => {
    if (!currentFile || !currentData) return;
    const rows = $$('#field-list .field-row');
    rows.forEach((row) => {
      const input = $('textarea', row);
      const p = row.dataset.path;
      const val = input.value;
      setDeep(currentData, p, val);
    });
    try {
      await api('/api/content/' + encodeURIComponent(currentFile), {
        method: 'POST', json: { data: currentData },
      });
      toast('已保存 ' + currentFile, 'ok');
      loadOverview();
    } catch (e) { toast(e.message, 'err'); }
  });

  function setDeep(obj, pathStr, value) {
    const parts = pathStr.split('.');
    let cur = obj;
    for (let i = 0; i < parts.length - 1; i++) {
      if (cur[parts[i]] === undefined) cur[parts[i]] = /^\d+$/.test(parts[i + 1]) ? [] : {};
      cur = cur[parts[i]];
    }
    cur[parts[parts.length - 1]] = value;
  }

  // ------------------------------------------------------------------ 图片

  let allImages = [];

  async function loadImages() {
    try {
      const r = await api('/api/images');
      allImages = r.items || [];
      $('#image-count').textContent = '共 ' + (r.total || 0) + ' 张';
      renderImages();
    } catch (e) { toast(e.message, 'err'); }
  }

  function renderImages() {
    const q = $('#image-filter').value.trim().toLowerCase();
    const onlyUsed = $('#only-used').checked;
    const grid = $('#image-grid');
    grid.innerHTML = '';
    const list = allImages.filter((a) => {
      if (onlyUsed && !a.used) return false;
      if (q && a.asset.toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
    list.forEach((a) => {
      const cell = document.createElement('div');
      cell.className = 'image-cell' + (a.used ? ' is-used' : '');
      const img = document.createElement('img');
      img.loading = 'lazy';
      img.src = '/api/images/raw?path=' + encodeURIComponent(a.asset);
      img.alt = a.asset;
      const name = document.createElement('div');
      name.className = 'image-name';
      name.textContent = a.asset;
      cell.appendChild(img);
      cell.appendChild(name);
      cell.addEventListener('click', () => pickReplace(a));
      grid.appendChild(cell);
    });
    if (!list.length) {
      const p = document.createElement('p');
      p.className = 'hint';
      p.textContent = '没有匹配的图片';
      grid.appendChild(p);
    }
  }

  $('#image-filter').addEventListener('input', renderImages);
  $('#only-used').addEventListener('change', renderImages);

  /** 选一张新图替换某个槽位 */
  function pickReplace(asset) {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'image/*';
    input.addEventListener('change', async () => {
      const f = input.files && input.files[0];
      if (!f) return;
      const buf = await f.arrayBuffer();
      try {
        await api('/api/images/replace?asset=' + encodeURIComponent(asset.asset), {
          method: 'POST', body: buf,
          headers: { 'Content-Type': f.type || 'application/octet-stream' },
        });
        toast('已替换 ' + asset.asset, 'ok');
        loadImages();
      } catch (e) { toast(e.message, 'err'); }
    });
    input.click();
  }

  $('#upload-input').addEventListener('change', async (ev) => {
    const files = Array.from(ev.target.files || []);
    if (!files.length) return;
    for (const f of files) {
      const buf = await f.arrayBuffer();
      try {
        const r = await api('/api/images/upload?name=' + encodeURIComponent(f.name), {
          method: 'POST', body: buf,
          headers: { 'Content-Type': f.type || 'application/octet-stream' },
        });
        toast('已上传 ' + r.asset, 'ok');
      } catch (e) { toast(f.name + '：' + e.message, 'err'); }
    }
    ev.target.value = '';
    loadImages();
  });

  // ------------------------------------------------------------------ 发布

  async function loadDiff() {
    try {
      const r = await api('/api/diff');
      const tb = $('#diff-table tbody');
      tb.innerHTML = '';
      const tr = document.createElement('tr');
      tr.innerHTML = '<td>分支</td><td>' + (r.branch || '') + '</td>';
      tb.appendChild(tr);
      const tr2 = document.createElement('tr');
      tr2.innerHTML = '<td>待提交</td><td>' + (r.changed || []).length + ' 个文件</td>';
      tb.appendChild(tr2);
      if (r.changed && r.changed.length) {
        const tr3 = document.createElement('tr');
        tr3.innerHTML = '<td>文件列表</td><td>' +
          r.changed.map((c) => c.status + ' ' + c.file).join('<br>') + '</td>';
        tb.appendChild(tr3);
      }
    } catch (e) { toast(e.message, 'err'); }
  }

  $('#btn-publish').addEventListener('click', async () => {
    const log = $('#publish-log');
    log.textContent = '发布中…';
    try {
      const msg = $('#commit-message').value.trim();
      const r = await api('/api/publish', { method: 'POST', json: { message: msg } });
      log.textContent = r.message || '发布完成';
      toast(r.message || '发布完成', 'ok');
      $('#commit-message').value = '';
      loadOverview();
      loadDiff();
    } catch (e) {
      log.textContent = e.message;
      toast(e.message, 'err');
    }
  });

  // ------------------------------------------------------------------ 启动

  loadOverview();
  loadFiles();
})();
