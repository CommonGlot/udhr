/* CommonGlot UDHR site: theme, menu, the translation table and the compare view. */
(function () {
  const SUN = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>';
  const MOON = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
  const root = document.documentElement;
  const dark = () => root.getAttribute('data-theme') === 'dark' ||
    (!root.getAttribute('data-theme') && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
  const btn = document.getElementById('theme-toggle');
  const icon = () => { btn.innerHTML = dark() ? SUN : MOON; };
  icon();
  btn.addEventListener('click', () => {
    const next = dark() ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    try { localStorage.setItem('theme', next); } catch (e) { /* private mode */ }
    icon();
  });
  const ham = document.getElementById('nav-hamburger'), nav = document.getElementById('nav-links');
  ham.addEventListener('click', () => { const o = ham.classList.toggle('open'); ham.setAttribute('aria-expanded', o); nav.classList.toggle('open', o); });
  nav.querySelectorAll('a').forEach(a => a.addEventListener('click', () => { ham.classList.remove('open'); nav.classList.remove('open'); }));
})();

const UDHR = {
  esc: s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])),

  async index(url) {
    const data = await (await fetch(url)).json();
    const q = document.getElementById('q'), sc = document.getElementById('script'), src = document.getElementById('src');
    const tbody = document.getElementById('rows'), count = document.getElementById('count');
    let st = { k: 'name', asc: true, src: '' };
    const params = new URLSearchParams(location.search);
    if (params.get('q')) q.value = params.get('q');
    const norm = s => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
    data.forEach(d => { d._s = norm([d.name, d.id, d.lang, d.iso, d.bcp47, d.sname, d.title].join(' ')); });
    const draw = () => {
      const t = norm(q.value.trim());
      let rows = data.filter(d => (!t || t.split(/\s+/).every(w => d._s.includes(w))) && (!sc.value || d.script === sc.value) &&
        (!st.src || (st.src === 'corr' ? (d.rel || d.ch > 0) : d.src === st.src)));
      rows.sort((a, b) => { const x = a[st.k], y = b[st.k]; const c = typeof x === 'number' ? x - y : String(x).localeCompare(String(y)); return st.asc ? c : -c; });
      count.textContent = `${rows.length} of ${data.length} translations`;
      tbody.innerHTML = rows.map(d => `<tr>
        <td><a href="html/${d.id}.html">${UDHR.esc(d.name)}</a>${d.rel ? ' <span class="tag tag--accent" title="language code corrected">code</span>' : ''}${d.ch ? ` <span class="tag tag--yellow" title="${d.ch} units corrected">${d.ch} fixed</span>` : ''}</td>
        <td><code>${d.id}</code></td><td class="hide-md">${UDHR.esc(d.sname)}</td>
        <td class="title hide-sm" lang="${UDHR.esc(d.bcp47 || d.iso)}" dir="${d.dir}">${UDHR.esc(d.title)}</td>
        <td class="num">${d.art}</td><td class="num hide-sm">${Math.round(d.al * 100)}%</td>
        <td>${d.src === 'xml' ? 'Unicode' : d.src === 'fli' ? 'FLI' : d.src === 'web' ? 'Omniglot' : 'OHCHR'}</td></tr>`).join('') ||
        '<tr><td colspan="7" class="loading">No translation matches.</td></tr>';
    };
    q.addEventListener('input', draw); sc.addEventListener('change', draw);
    src.addEventListener('click', ev => {
      const b = ev.target.closest('.filter-tab'); if (!b) return;
      src.querySelectorAll('.filter-tab').forEach(x => x.classList.toggle('active', x === b)); st.src = b.dataset.v; draw();
    });
    document.querySelectorAll('#tbl th[data-k]').forEach(th => th.addEventListener('click', () => {
      const k = th.dataset.k; st = { ...st, k, asc: st.k === k ? !st.asc : !th.dataset.num };
      document.querySelectorAll('#tbl th').forEach(h => h.classList.toggle('sorted', h === th));
      const ar = th.querySelector('.sort-arrow'); if (ar) ar.textContent = st.asc ? '▲' : '▼';
      draw();
    }));
    draw();
  },

  // a searchable picker: an input that filters the translations by name, id, codes, script or title
  combo(root, data, onPick) {
    const fold = t => (t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
    const items = [...data].sort((x, y) => x.name.localeCompare(y.name)).map(d => ({ d,
      keys: [d.id, d.iso, d.bcp47, d.lang].map(fold), text: fold([d.name, d.id, d.iso, d.bcp47, d.sname, d.title].join(' ')) }));
    const inp = root.querySelector('input'), list = root.querySelector('ul');
    const label = d => `${d.name} (${d.id})`;
    let cur = null, shown = [], hi = -1;
    const close = () => { list.hidden = true; inp.setAttribute('aria-expanded', 'false'); hi = -1; };
    const render = () => {
      list.innerHTML = shown.length ? shown.map((it, k) =>
        `<li role="option" id="${root.id}-o${k}" data-k="${k}"${k === hi ? ' class="hi" aria-selected="true"' : ''}>${UDHR.esc(it.d.name)} <span>${it.d.id}</span></li>`).join('')
        : '<li class="none">No translation found</li>';
      inp.setAttribute('aria-activedescendant', hi >= 0 ? `${root.id}-o${hi}` : '');
      const h = list.querySelector('.hi'); if (h) h.scrollIntoView({ block: 'nearest' });
    };
    const filter = q => {
      q = fold(q.trim());
      if (!q) { shown = items; }
      else {
        const words = q.split(/\s+/);
        shown = items.filter(it => words.every(w => it.text.includes(w)))
          .map(it => [it.keys.includes(q) ? 0 : fold(it.d.name).startsWith(q) || it.keys.some(k => k.startsWith(q)) ? 1 : 2, it])
          .sort((a, b) => a[0] - b[0]).map(x => x[1]);
      }
      hi = shown.length ? 0 : -1; list.hidden = false; inp.setAttribute('aria-expanded', 'true'); render();
    };
    const pick = it => { if (!it) return; cur = it.d; inp.value = label(cur); close(); onPick(); };
    inp.addEventListener('focus', () => { inp.select(); filter(''); });
    inp.addEventListener('input', () => filter(inp.value));
    inp.addEventListener('keydown', e => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault(); if (list.hidden) filter(inp.value);
        if (shown.length) { hi = (hi + (e.key === 'ArrowDown' ? 1 : shown.length - 1)) % shown.length; render(); }
      } else if (e.key === 'Enter') { e.preventDefault(); pick(shown[hi]); inp.blur(); }
      else if (e.key === 'Escape') { e.preventDefault(); inp.value = cur ? label(cur) : ''; close(); inp.blur(); }
    });
    list.addEventListener('mousedown', e => { const li = e.target.closest('li[data-k]'); if (li) { e.preventDefault(); pick(shown[+li.dataset.k]); inp.blur(); } });
    inp.addEventListener('blur', () => { setTimeout(() => { if (cur) inp.value = label(cur); close(); }, 0); });
    return {
      get value() { return cur ? cur.id : ''; },
      set value(id) { const it = items.find(x => x.d.id === id); if (it) { cur = it.d; inp.value = label(cur); } }
    };
  },

  async compare(url) {
    const data = await (await fetch(url)).json();
    const by = Object.fromEntries(data.map(d => [d.id, d]));
    const out = document.getElementById('cmp');
    let draw = () => {};
    const A = UDHR.combo(document.getElementById('a'), data, () => draw()), B = UDHR.combo(document.getElementById('b'), data, () => draw());
    const p = new URLSearchParams(location.search);
    A.value = by[p.get('a')] ? p.get('a') : 'eng_Latn'; B.value = by[p.get('b')] ? p.get('b') : 'fra_Latn';
    const cache = {};
    const load = async id => cache[id] || (cache[id] = (await (await fetch(`jsonl/${id}.jsonl`)).text()).trim().split('\n').map(l => JSON.parse(l)));
    draw = async () => {
      history.replaceState(null, '', `?a=${A.value}&b=${B.value}`);
      out.innerHTML = '<p class="loading">Loading&hellip;</p>';
      const [ra, rb] = await Promise.all([load(A.value), load(B.value)]);
      const ma = Object.fromEntries(ra.map(r => [r.unit, r])), mb = Object.fromEntries(rb.map(r => [r.unit, r]));
      const order = [...ra.map(r => r.unit)];
      rb.forEach(r => { if (!(r.unit in ma)) order.push(r.unit); });
      const cell = (r, d) => !r ? '<div class="t none">not in this translation</div>' :
        !r.text ? `<div class="t none">${UDHR.esc(r.issue || 'no text')}</div>` :
        `<div class="t" lang="${UDHR.esc(d.bcp47 || d.iso)}" dir="${d.dir}">${UDHR.esc(r.text)}${r.aligned ? '' : '<sup title="not aligned with English">&#8224;</sup>'}</div>`;
      const da = by[A.value], db = by[B.value];
      out.innerHTML = `<div class="cmp-row head"><div class="u">unit</div><div><a href="html/${da.id}.html">${UDHR.esc(da.name)}</a></div><div><a href="html/${db.id}.html">${UDHR.esc(db.name)}</a></div></div>` +
        order.map(u => `<div class="cmp-row${/title$/.test(u) ? ' sec' : ''}"><div class="u">${u}</div>${cell(ma[u], da)}${cell(mb[u], db)}</div>`).join('');
    };
    document.getElementById('swap').addEventListener('click', () => { const t = A.value; A.value = B.value; B.value = t; draw(); });
    draw();
  }
};
