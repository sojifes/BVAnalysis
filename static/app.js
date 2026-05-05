(() => {
  const STORAGE_KEY = 'bv-analysis-copied-v1';
  const JUST_COPIED_MS = 2200;

  const $ = (sel) => document.querySelector(sel);
  const input = $('#input');
  const parseBtn = $('#parse-btn');
  const parseBtnLabel = parseBtn.querySelector('.btn-label');
  const hint = $('#hint');
  const result = $('#result');

  const copiedSet = new Set(loadCopied());

  function loadCopied() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }

  function persistCopied() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify([...copiedSet]));
    } catch {}
  }

  function markCopied(key) {
    copiedSet.add(key);
    persistCopied();
  }

  async function copyToClipboard(text) {
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch {}
    }
    // Fallback for HTTP / older browsers
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.left = '-9999px';
    ta.setAttribute('readonly', '');
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch {}
    document.body.removeChild(ta);
    return ok;
  }

  function setHint(text, kind = '') {
    hint.textContent = text || '';
    hint.classList.remove('error', 'success');
    if (kind) hint.classList.add(kind);
  }

  function escapeHtml(s) {
    return String(s ?? '').replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[c]));
  }

  function makeKey(bvid, p) { return `${bvid}:${p ?? 1}`; }

  function applyState(btn, key, justCopied) {
    btn.classList.remove('just-copied', 'previously-copied', 'error');
    if (justCopied) {
      btn.classList.add('just-copied');
      btn.textContent = '✓ 已复制';
    } else if (copiedSet.has(key)) {
      btn.classList.add('previously-copied');
      btn.textContent = '↻ 再次复制';
    } else {
      btn.textContent = '复制直链';
    }
  }

  function setupItem(item) {
    const btn = item.querySelector('.copy-btn');
    const bvid = item.dataset.bvid;
    const p = parseInt(item.dataset.page || '1', 10) || 1;
    const key = makeKey(bvid, p);

    applyState(btn, key, false);

    let revertTimer = null;

    btn.addEventListener('click', async () => {
      if (btn.disabled) return;
      btn.disabled = true;
      if (revertTimer) { clearTimeout(revertTimer); revertTimer = null; }

      const needsParse = !item.dataset.url;
      btn.classList.remove('just-copied', 'previously-copied', 'error');
      btn.textContent = needsParse ? '解析中...' : '复制中...';

      try {
        let url = item.dataset.url;
        if (!url) {
          const r = await fetch(`/api/url?bvid=${encodeURIComponent(bvid)}&p=${p}`);
          const data = await r.json().catch(() => ({}));
          if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
          url = data.url;
          item.dataset.url = url;
          item.classList.add('parsed');
          const urlEl = item.querySelector('.item-url');
          if (urlEl) urlEl.textContent = url;
        }

        const ok = await copyToClipboard(url);
        if (!ok) throw new Error('复制失败，请检查浏览器权限');

        markCopied(key);
        applyState(btn, key, true);
        revertTimer = setTimeout(() => applyState(btn, key, false), JUST_COPIED_MS);
      } catch (e) {
        btn.classList.remove('just-copied', 'previously-copied');
        btn.classList.add('error');
        btn.textContent = '⚠ ' + (e.message || '出错').slice(0, 24);
        revertTimer = setTimeout(() => applyState(btn, key, false), 2800);
      } finally {
        btn.disabled = false;
      }
    });
  }

  function itemHtml({ bvid, page, num, title }) {
    return `
      <div class="item" data-bvid="${escapeHtml(bvid)}" data-page="${page}">
        <div class="num">${escapeHtml(num)}</div>
        <div class="item-body">
          <div class="item-title" title="${escapeHtml(title)}">${escapeHtml(title)}</div>
          <div class="item-url"></div>
        </div>
        <button class="copy-btn" type="button">复制直链</button>
      </div>`;
  }

  function renderResult(data) {
    const badges = [];
    if (data.is_multi_part) {
      badges.push(`<span class="badge accent">分 P · ${data.pages.length}</span>`);
    }
    if (data.is_collection) {
      badges.push(`<span class="badge pink">合集 · ${data.season.episodes.length} 个视频</span>`);
    }
    if (!data.is_multi_part && !data.is_collection) {
      badges.push(`<span class="badge">单视频</span>`);
    }
    badges.push(`<span class="badge">${escapeHtml(data.bvid)}</span>`);

    let listHtml = '';

    if (data.is_multi_part) {
      listHtml += `<div class="section-title">分 P 列表</div><div class="list">`;
      data.pages.forEach((p) => {
        listHtml += itemHtml({
          bvid: data.bvid,
          page: p.page,
          num: 'P' + p.page,
          title: p.title,
        });
      });
      listHtml += `</div>`;
    } else {
      listHtml += `<div class="section-title">视频直链</div><div class="list">`;
      const onlyPage = (data.pages[0] || {}).page || 1;
      listHtml += itemHtml({
        bvid: data.bvid,
        page: onlyPage,
        num: '·',
        title: data.title || data.bvid,
      });
      listHtml += `</div>`;
    }

    if (data.is_collection) {
      listHtml += `<div class="section-title">合集：${escapeHtml(data.season.title)}</div><div class="list">`;
      data.season.episodes.forEach((ep, i) => {
        if (!ep.bvid) return;
        listHtml += itemHtml({
          bvid: ep.bvid,
          page: 1,
          num: String(i + 1).padStart(2, '0'),
          title: ep.title || ep.bvid,
        });
      });
      listHtml += `</div>`;
    }

    const coverHtml = data.cover
      ? `<img class="video-cover" src="${escapeHtml(data.cover)}" alt="" referrerpolicy="no-referrer" loading="lazy">`
      : '';
    const ownerHtml = data.owner
      ? `<div class="owner">UP · ${escapeHtml(data.owner)}</div>`
      : '';

    result.innerHTML = `
      <div class="card">
        <div class="video-header">
          ${coverHtml}
          <div class="video-meta">
            <h2>${escapeHtml(data.title || data.bvid)}</h2>
            ${ownerHtml}
            <div class="badges">${badges.join('')}</div>
          </div>
        </div>
        ${listHtml}
      </div>`;

    result.querySelectorAll('.item').forEach(setupItem);
  }

  async function parse() {
    const text = input.value.trim();
    if (!text) {
      setHint('请输入 Bilibili 视频链接或 BV 号', 'error');
      input.focus();
      return;
    }

    parseBtn.disabled = true;
    parseBtnLabel.textContent = '解析中...';
    setHint('正在请求 Bilibili...');

    try {
      const r = await fetch(`/api/parse?input=${encodeURIComponent(text)}`);
      const data = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);

      renderResult(data);

      const tags = [];
      if (data.is_multi_part) tags.push(`${data.pages.length} 个分 P`);
      if (data.is_collection) tags.push(`合集含 ${data.season.episodes.length} 个视频`);
      const summary = tags.length ? ` · ${tags.join(' · ')}` : '';
      setHint(`已识别 ${data.bvid}${summary}`, 'success');
    } catch (e) {
      result.innerHTML = '';
      setHint(e.message || '解析失败', 'error');
    } finally {
      parseBtn.disabled = false;
      parseBtnLabel.textContent = '解析';
    }
  }

  parseBtn.addEventListener('click', parse);
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); parse(); }
  });
  input.addEventListener('focus', () => input.select());
})();
