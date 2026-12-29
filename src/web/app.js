(() => {
  'use strict';
  const DATA = JSON.parse(document.getElementById('pulse-data').textContent);
  const $ = (id) => document.getElementById(id);
  const PAGE = 20;
  const DAY = 86400;

  /* ---------- helpers ---------- */
  const store = {
    get(key, fallback) {
      try { const v = localStorage.getItem('mp-' + key); return v === null ? fallback : JSON.parse(v); } catch (e) { return fallback; }
    },
    set(key, value) { try { localStorage.setItem('mp-' + key, JSON.stringify(value)); } catch (e) {} },
  };

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === 'class') node.className = v;
      else if (k === 'style') node.style.cssText = v;
      else if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? '' : v);
    }
    for (const c of children.flat()) if (c !== null && c !== undefined && c !== false) node.append(c);
    return node;
  }
  const btn = (attrs, ...children) => el('button', { type: 'button', ...attrs }, ...children);
  const SVGNS = 'http://www.w3.org/2000/svg';
  function svg(tag, attrs, ...children) {
    const node = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs || {})) node.setAttribute(k, v);
    node.append(...children);
    return node;
  }
  const ICONS = {
    save: 'M6 3h12v18l-6-4-6 4z',
    link: 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
  };
  const icon = (name) => svg('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, svg('path', { d: ICONS[name] }));
  const safeLink = (url) => (/^https?:\/\//i.test(url || '') ? url : null);
  const extLink = (url, cls, ...children) => safeLink(url)
    ? el('a', { class: cls, href: url, target: '_blank', rel: 'noopener noreferrer' }, ...children)
    : el('span', { class: cls }, ...children);

  const nowSec = () => Date.now() / 1000;
  const num = (v, d = 2) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const pct = (v) => (v === null || v === undefined ? '—' : (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(2) + '%');
  const signed = (v) => (v >= 0 ? '+' : '−') + num(Math.abs(v));
  const dir = (v) => (v === null || v === undefined ? 'flat' : v >= 0 ? 'up' : 'down');
  const plural = (n, one, many) => n + ' ' + (n === 1 ? one : many);
  function price(m, v = m.price) {
    if (v === null || v === undefined) return '—';
    if (m.unit === '%') return num(v, 2) + '%';
    return (m.unit || '') + num(v, m.symbol === 'BTC-USD' ? 0 : 2);
  }

  const fmt = (opts) => new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', ...opts });
  const fTime = fmt({ hour: '2-digit', minute: '2-digit', hour12: false });
  const fDay = fmt({ day: 'numeric', month: 'short' });
  const fMonth = fmt({ month: 'short', year: 'numeric' });
  const fFull = fmt({ day: 'numeric', month: 'short', year: 'numeric' });
  const fLong = fmt({ weekday: 'long', day: 'numeric', month: 'long' });
  const fKey = fmt({ year: 'numeric', month: '2-digit', day: '2-digit' });
  const at = (f, t) => f.format(new Date(t * 1000));
  const stamp = (t) => `${at(fDay, t)}, ${at(fTime, t)} IST`;
  function ago(t) {
    const s = Math.max(0, nowSec() - t);
    if (s < 90) return 'just now';
    if (s < 3600) return Math.round(s / 60) + ' min ago';
    if (s < DAY) return plural(Math.floor(s / 3600), 'hour', 'hours') + ' ago';
    if (s < 7 * DAY) return plural(Math.floor(s / DAY), 'day', 'days') + ' ago';
    return at(fFull, t);
  }

  let toastTimer;
  function toast(msg) {
    const t = $('toast');
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove('show'), 2200);
  }

  /* ---------- header ---------- */
  function setTheme(theme) {
    document.documentElement.dataset.theme = theme;
    document.querySelector('meta[name="theme-color"]').content = theme === 'light' ? '#f6f4ef' : '#0b0e12';
    $('themeBtn').setAttribute('aria-label', theme === 'light' ? 'Switch to dark theme' : 'Switch to light theme');
  }
  function toggleTheme() {
    const next = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
    setTheme(next);
    try { localStorage.setItem('mp-theme', next); } catch (e) {}
  }
  setTheme(document.documentElement.dataset.theme);
  $('themeBtn').addEventListener('click', toggleTheme);

  function tick() {
    const ist = new Date(Date.now() + 19800 * 1000);
    const wd = ist.getUTCDay();
    const mins = ist.getUTCHours() * 60 + ist.getUTCMinutes();
    const open = wd >= 1 && wd <= 5 && mins >= 555 && mins < 930;
    $('session').hidden = false;
    $('session').classList.toggle('open', open);
    $('sessionText').textContent = open ? 'Trading hours' : 'Outside trading hours';
    $('clock').textContent = at(fTime, nowSec()) + ' IST';
    $('updatedAgo').textContent = ago(DATA.generated);
  }
  tick();
  setInterval(tick, 30000);

  $('helpBtn').addEventListener('click', () => $('help').showModal());
  $('helpClose').addEventListener('click', () => $('help').close());
  $('help').addEventListener('click', (e) => { if (e.target === $('help')) $('help').close(); });

  /* ---------- market maths ---------- */
  function unpack(p) {
    if (!p || !p.v) return [];
    let t = p.t;
    return p.v.map((v, i) => { if (i) t += p.g[i - 1] * 60; return [t, v]; });
  }
  const markets = (DATA.markets || []).map((m) => ({ ...m, daily: unpack(m.daily), intraday: unpack(m.intraday) }));
  const bySymbol = new Map(markets.map((m) => [m.symbol, m]));
  const live = markets.filter((m) => m.available);
  const group = (g) => markets.filter((m) => m.group === g);

  const RANGES = [['1D', 0], ['1W', 7], ['1M', 30], ['3M', 91], ['6M', 182], ['1Y', 366]];
  function window_(m, days) {
    const d = m.daily || [];
    if (d.length < 2) return null;
    const start = d[d.length - 1][0] - days * DAY;
    if (d[0][0] > start + 6 * DAY) return null; // not enough history
    let i = 0;
    while (i + 1 < d.length - 1 && d[i + 1][0] <= start + DAY / 2) i++;
    return d.slice(i);
  }
  function ret(m, days) {
    if (!m.available) return null;
    if (days === 0) return m.change ?? null;
    const w = window_(m, days);
    return w && w[0][1] ? ((w[w.length - 1][1] - w[0][1]) / w[0][1]) * 100 : null;
  }
  function seriesFor(m, days) {
    if (days === 0) return (m.intraday || []).length > 1 ? m.intraday : null;
    return window_(m, days);
  }

  let gradId = 0;
  function gradient(color) {
    const id = 'g' + ++gradId;
    const defs = svg('defs', {}, svg('linearGradient', { id, x1: 0, y1: 0, x2: 0, y2: 1 },
      svg('stop', { offset: '0%', 'stop-color': color, 'stop-opacity': 0.28 }),
      svg('stop', { offset: '100%', 'stop-color': color, 'stop-opacity': 0 })));
    return { id, defs };
  }
  function sparkline(points, change, fill = true) {
    const vals = points.map((p) => p[1]);
    const lo = Math.min(...vals), hi = Math.max(...vals), span = hi - lo || 1;
    const line = vals.map((v, i) => `${i ? 'L' : 'M'}${((i / (vals.length - 1)) * 100).toFixed(2)},${(36 - ((v - lo) / span) * 32).toFixed(2)}`).join('');
    const color = change >= 0 ? 'var(--up)' : 'var(--down)';
    const root = svg('svg', { viewBox: '0 0 100 40', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
    if (fill) {
      const g = gradient(color);
      root.append(g.defs, svg('path', { d: line + 'L100,40L0,40Z', fill: `url(#${g.id})`, stroke: 'none' }));
    }
    root.append(svg('path', { d: line, class: 'line', stroke: color }));
    return root;
  }

  /* ---------- tape and summary ---------- */
  const tapeItems = live.filter((m) => m.group !== 'sector');
  if (tapeItems.length) {
    const make = (hidden) => tapeItems.map((m) => el('span', { class: 'tape-item', 'aria-hidden': hidden ? 'true' : null },
      el('b', {}, m.name), el('span', {}, price(m)), el('span', { class: dir(m.change) }, pct(m.change))));
    $('tapeTrack').append(...make(false), ...make(true));
    $('tape').hidden = false;
  }

  const nifty = bySymbol.get('^NSEI');
  const sectors = group('sector').filter((m) => m.available && m.change !== null && m.change !== undefined);
  if (nifty && nifty.available && nifty.change !== null) {
    const c = nifty.change;
    const verb = Math.abs(c) < 0.05 ? 'is flat' : c > 0 ? 'is up' : 'is down';
    const h = $('headline');
    h.replaceChildren('Nifty 50 ' + verb + (Math.abs(c) < 0.05 ? ' at ' : ' '),
      Math.abs(c) < 0.05 ? '' : el('span', { class: dir(c) }, Math.abs(c).toFixed(2) + '%'),
      (Math.abs(c) < 0.05 ? '' : ' at ') + num(nifty.price));
    const parts = [];
    if (nifty.time) parts.push(`As of ${stamp(nifty.time)}.`);
    if (sectors.length > 1) {
      const ranked = [...sectors].sort((a, b) => b.change - a.change);
      const ups = sectors.filter((s) => s.change >= 0).length;
      const best = ranked[0], worst = ranked[ranked.length - 1];
      parts.push(`${ups} of ${sectors.length} sector and broader indices rose. ${best.name} led at ${pct(best.change)} and ${worst.name} trailed at ${pct(worst.change)}.`);
    }
    $('lede').textContent = parts.join(' ');
  }

  const notes = [];
  const ageDays = (nowSec() - DATA.generated) / DAY;
  if (ageDays > 4) notes.push(`This snapshot is ${Math.floor(ageDays)} days old, so prices and headlines may be out of date.`);
  const failed = (DATA.sources || []).filter((s) => !s.ok).map((s) => s.name);
  if (failed.length) notes.push(`Could not refresh ${failed.join(', ')} in this update.`);
  const missing = markets.filter((m) => !m.available || m.stale).length;
  if (missing) notes.push(`${plural(missing, 'market quote', 'market quotes')} could not be refreshed.`);
  if (notes.length) { $('notice').textContent = notes.join(' '); $('notice').hidden = false; }

  /* ---------- chart ---------- */
  let current = null, range = 0, userRange = null, points = [], cursor = -1, geom = null;

  function select(symbol, scroll) {
    const m = bySymbol.get(symbol);
    if (!m || !m.available) return;
    current = m;
    const wanted = [userRange, m.group === 'india' ? 0 : 30, 0, ...RANGES.map((r) => r[1])].find((d) => d !== null && seriesFor(m, d));
    range = wanted ?? 0;
    document.querySelectorAll('[data-symbol]').forEach((n) => {
      if (n.hasAttribute('aria-pressed')) n.setAttribute('aria-pressed', String(n.dataset.symbol === symbol));
    });
    renderRanges();
    renderStats();
    drawChart();
    if (scroll) $('chartPanel').scrollIntoView({ block: 'start' });
  }

  function renderRanges() {
    $('ranges').replaceChildren(...RANGES.filter(([, d]) => seriesFor(current, d)).map(([label, d]) =>
      btn({ 'aria-pressed': String(d === range), onclick: () => { range = userRange = d; renderRanges(); drawChart(); $('ranges').querySelector('[aria-pressed="true"]').focus(); } }, label)));
  }

  const baseValue = () => (range === 0 ? current.previous || points[0][1] : points[0][1]);
  function readout(i) {
    const m = current;
    $('chartName').textContent = m.group === 'sector' ? 'NIFTY ' + m.name.toUpperCase() : m.name;
    const when = m.time ? 'As of ' + stamp(m.time) + (m.stale ? ' · last known price' : '') : 'Time unavailable';
    if (i < 0 || !points.length) {
      $('chartPrice').textContent = price(m);
      const r = ret(m, range);
      const label = { 0: 'today', 7: 'past week', 30: 'past month', 91: 'past 3 months', 182: 'past 6 months', 366: 'past year' }[range];
      const diff = points.length && range ? points[points.length - 1][1] - baseValue() : m.previous ? m.price - m.previous : null;
      $('chartChange').className = dir(r);
      $('chartChange').textContent = r === null ? '' : `${diff === null ? '' : signed(diff) + ' '}(${pct(r)}) ${range === 0 ? 'on the day' : label}`;
      $('chartWhen').textContent = when;
      return;
    }
    const [t, v] = points[i];
    const base = baseValue();
    const r = ((v - base) / base) * 100;
    $('chartPrice').textContent = price(m, v);
    $('chartChange').className = dir(r);
    $('chartChange').textContent = `${signed(v - base)} (${pct(r)})`;
    $('chartWhen').textContent = range === 0 ? stamp(t) : at(fFull, t);
  }

  function niceTicks(lo, hi, count) {
    const raw = (hi - lo) / count;
    const mag = 10 ** Math.floor(Math.log10(raw));
    const step = [1, 2, 2.5, 5, 10].map((k) => k * mag).find((s) => s >= raw);
    const ticks = [];
    for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) ticks.push(v);
    return { ticks, step };
  }

  function drawChart() {
    if (!current) return;
    const box = $('chart');
    points = seriesFor(current, range) || [];
    cursor = -1;
    geom = null;
    readout(-1);
    if (points.length < 2) {
      box.replaceChildren(el('p', { class: 'empty' }, 'No price history is available for this market.'));
      box.setAttribute('aria-label', 'No price history available');
      return;
    }
    const W = box.clientWidth || 600, H = box.clientHeight || 300;
    const right = 62, bottom = 26, top = 8;
    const vals = points.map((p) => p[1]);
    const base = baseValue();
    let lo = Math.min(...vals, base), hi = Math.max(...vals, base);
    const pad = (hi - lo || hi * 0.01 || 1) * 0.08;
    lo -= pad; hi += pad;
    const x = (i) => (i / (points.length - 1)) * (W - right);
    const y = (v) => top + (1 - (v - lo) / (hi - lo)) * (H - top - bottom);
    const color = vals[vals.length - 1] >= base ? 'var(--up)' : 'var(--down)';
    const g = gradient(color);
    const root = svg('svg', { viewBox: `0 0 ${W} ${H}`, 'aria-hidden': 'true' }, g.defs);

    const { ticks, step } = niceTicks(lo, hi, 4);
    const dec = step >= 1 ? 0 : step >= 0.1 ? 1 : 2;
    for (const t of ticks) {
      root.append(svg('line', { class: 'grid-line', x1: 0, x2: W - right, y1: y(t), y2: y(t) }),
        svg('text', { x: W, y: y(t) + 4, 'text-anchor': 'end' }, num(t, dec)));
    }
    const labels = W < 480 ? 3 : 5;
    for (let k = 0; k < labels; k++) {
      const i = Math.round((k / (labels - 1)) * (points.length - 1));
      root.append(svg('text', { x: x(i), y: H - 4, 'text-anchor': k === 0 ? 'start' : k === labels - 1 ? 'end' : 'middle' },
        at(range === 0 ? fTime : range > 91 ? fMonth : fDay, points[i][0])));
    }
    const line = vals.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('');
    root.append(
      svg('path', { d: `${line}L${x(vals.length - 1)},${H - bottom}L0,${H - bottom}Z`, fill: `url(#${g.id})`, stroke: 'none' }),
      svg('line', { class: 'base-line', x1: 0, x2: W - right, y1: y(base), y2: y(base) }),
      svg('path', { class: 'price-line', d: line, stroke: color }));
    const cross = svg('line', { class: 'cross', y1: top, y2: H - bottom, visibility: 'hidden' });
    const dot = svg('circle', { class: 'cross-dot', r: 5.5, fill: color, visibility: 'hidden' });
    root.append(cross, dot);
    geom = { x, y, cross, dot, width: W - right };
    box.replaceChildren(root);
    box.setAttribute('aria-label', `${current.name} chart, ${pct(ret(current, range))} over the selected range. Use the arrow keys to inspect prices.`);
  }
  function moveCursor(i) {
    if (!geom) return;
    cursor = i;
    const vis = i < 0 ? 'hidden' : 'visible';
    geom.cross.setAttribute('visibility', vis);
    geom.dot.setAttribute('visibility', vis);
    if (i >= 0) {
      const cx = geom.x(i), cy = geom.y(points[i][1]);
      geom.cross.setAttribute('x1', cx); geom.cross.setAttribute('x2', cx);
      geom.dot.setAttribute('cx', cx); geom.dot.setAttribute('cy', cy);
    }
    readout(i);
  }
  const chartBox = $('chart');
  const pointAt = (e) => {
    if (!geom) return;
    const ratio = (e.clientX - chartBox.getBoundingClientRect().left) / geom.width;
    moveCursor(Math.max(0, Math.min(points.length - 1, Math.round(ratio * (points.length - 1)))));
  };
  chartBox.addEventListener('pointermove', pointAt);
  chartBox.addEventListener('pointerdown', pointAt);
  chartBox.addEventListener('pointerleave', () => moveCursor(-1));
  chartBox.addEventListener('blur', () => moveCursor(-1));
  chartBox.addEventListener('keydown', (e) => {
    if (!geom || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;
    e.preventDefault();
    const last = points.length - 1;
    const from = cursor < 0 ? last : cursor;
    const next = { ArrowLeft: from - 1, ArrowRight: from + 1, Home: 0, End: last }[e.key];
    moveCursor(Math.max(0, Math.min(last, next)));
  });
  let lastWidth = 0;
  new ResizeObserver(() => {
    if (chartBox.clientWidth !== lastWidth) { lastWidth = chartBox.clientWidth; drawChart(); }
  }).observe(chartBox);

  function renderStats() {
    const m = current;
    const stat = (label, value, cls) => el('div', {}, el('dt', {}, label), el('dd', { class: cls }, value));
    const bar = (label, lo, hi) => {
      if (!lo || !hi || hi <= lo) return null;
      const pos = Math.max(0, Math.min(100, ((m.price - lo) / (hi - lo)) * 100));
      return el('div', { class: 'wide' }, el('dt', {}, label), el('dd', {},
        el('div', { class: 'range-bar' }, el('i', { style: `left:${pos}%` })),
        el('div', { class: 'range-ends' }, el('span', {}, price(m, lo)), el('span', {}, price(m, hi)))));
    };
    $('stats').replaceChildren(...[
      stat('Previous close', price(m, m.previous ?? null)),
      ...[['1 week', 7], ['1 month', 30], ['1 year', 366]].map(([l, d]) => { const r = ret(m, d); return stat(l, pct(r), dir(r)); }),
      bar('Day range', m.day_low, m.day_high),
      bar('52-week range', m.year_low, m.year_high),
    ].filter(Boolean));
  }

  document.querySelectorAll('.market-card').forEach((card) => {
    const m = bySymbol.get(card.dataset.symbol);
    if (!m || !m.available) return;
    const s = seriesFor(m, 0) || seriesFor(m, 30);
    if (s) card.querySelector('.spark').append(sparkline(s, seriesFor(m, 0) ? m.change ?? 0 : ret(m, 30)));
    card.setAttribute('role', 'button');
    card.setAttribute('tabindex', '0');
    card.setAttribute('aria-pressed', 'false');
    card.addEventListener('click', () => select(m.symbol));
    card.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(m.symbol); } });
  });

  /* ---------- sectors ---------- */
  let sectorRange = 0;
  function renderSectors() {
    const list = group('sector').filter((m) => m.available);
    $('sectorRanges').replaceChildren(...RANGES.filter(([, d]) => d !== 182).map(([label, d]) =>
      btn({ 'aria-pressed': String(d === sectorRange), onclick: () => { sectorRange = d; renderSectors(); $('sectorRanges').querySelector('[aria-pressed="true"]').focus(); } }, label)));
    const rows = list.map((m) => ({ m, r: ret(m, sectorRange) })).filter((x) => x.r !== null).sort((a, b) => b.r - a.r);
    if (!rows.length) { $('breadth').replaceChildren(); $('heatmap').replaceChildren(el('p', { class: 'empty' }, 'Sector data is unavailable right now.')); return; }
    const ups = rows.filter((x) => x.r >= 0).length, downs = rows.length - ups;
    $('breadth').replaceChildren(el('span', { class: 'up' }, `${ups} up`),
      el('div', { class: 'breadth-bar', 'aria-hidden': 'true' },
        ups ? el('i', { class: 'b-up', style: `flex:${ups}` }) : '', downs ? el('i', { class: 'b-down', style: `flex:${downs}` }) : ''),
      el('span', { class: 'down' }, `${downs} down`));
    const max = Math.max(...rows.map((x) => Math.abs(x.r)), 0.5);
    $('heatmap').replaceChildren(...rows.map(({ m, r }) => btn({
      class: 'tile' + (r < 0 ? ' neg' : ''),
      style: `--heat:${(0.06 + (Math.abs(r) / max) * 0.2).toFixed(3)}`,
      title: `Chart ${m.name}`,
      onclick: () => { userRange = sectorRange; select(m.symbol, true); },
    }, el('span', { class: 'tile-name' }, m.name), el('span', { class: 'tile-change ' + dir(r) }, pct(r)), el('span', { class: 'tile-price' }, num(m.price)))));
  }

  /* ---------- global ---------- */
  function renderGlobal() {
    const sections = new Map();
    for (const m of group('global')) {
      if (!sections.has(m.section)) sections.set(m.section, []);
      sections.get(m.section).push(m);
    }
    const panels = [...sections].map(([name, list]) => el('div', { class: 'panel g-panel' }, el('h3', {}, name), list.map((m) => {
      if (!m.available) return el('div', { class: 'g-row' }, el('span', { class: 'g-name' }, m.name), el('span'), el('span', { class: 'g-quote muted' }, 'Unavailable'));
      const w = window_(m, 30), r = ret(m, 30);
      return btn({ class: 'g-row', 'data-symbol': m.symbol, 'aria-pressed': 'false', title: m.time ? 'As of ' + stamp(m.time) : null,
        onclick: () => select(m.symbol, true) },
        el('span', {}, el('span', { class: 'g-name' }, m.name), el('span', { class: 'g-sub' }, m.stale ? 'Last known price' : r === null ? '' : `1M ${pct(r)}`)),
        el('span', { class: 'mini' }, w ? sparkline(w, r, false) : ''),
        el('span', { class: 'g-quote' }, price(m), el('span', { class: dir(m.change) }, pct(m.change))));
    })));
    $('globalGrid').replaceChildren(...panels);
  }

  /* ---------- news state ---------- */
  const stories = DATA.stories || [];
  const topics = DATA.topics || [];
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const wordRe = (terms) => new RegExp('(?<![\\p{L}\\p{N}_])(?:' + terms.map((t) => esc(t).replace(/\s+/g, '[\\s-]+')).join('|') + ')(?![\\p{L}\\p{N}_])', 'giu');
  topics.forEach((t) => { t.re = new RegExp(wordRe(t.terms).source, 'iu'); });
  stories.forEach((s) => { s.hay = `${s.title} ${s.summary} ${s.source} ${s.category}`.toLowerCase(); });

  const catColor = (c) => {
    const i = DATA.categories.indexOf(c);
    return c === 'Other Market News' || i < 0 ? 'var(--c5)' : `var(--c${i % 5})`;
  };
  let saved = store.get('saved', {});
  if (!saved || typeof saved !== 'object' || Array.isArray(saved)) saved = {};
  const read = new Set(Array.isArray(store.get('read', [])) ? store.get('read', []) : []);
  const defaults = { tab: 'all', q: '', cat: '', src: '', time: '', topic: '', sort: 'new', hideRead: false };
  const state = { ...defaults, limit: PAGE };
  let view = ['list', 'grid', 'compact'].includes(store.get('view')) ? store.get('view') : 'list';

  const params = new URLSearchParams(location.search);
  for (const k of ['q', 'cat', 'src', 'time', 'topic', 'sort']) if (params.get(k)) state[k] = params.get(k);
  if (state.cat && !DATA.categories.includes(state.cat)) state.cat = '';
  if (state.topic && !topics.some((t) => t.label === state.topic)) state.topic = '';

  const sourceNames = [...new Set(stories.map((s) => s.source))].sort();
  $('sourceFilter').append(...sourceNames.map((n) => el('option', { value: n }, n)));
  for (const [id, k] of [['sourceFilter', 'src'], ['timeFilter', 'time'], ['sort', 'sort']]) {
    $(id).value = state[k];
    if ($(id).value !== state[k]) state[k] = defaults[k];
  }

  function syncUrl() {
    const p = new URLSearchParams();
    for (const k of ['q', 'cat', 'src', 'time', 'topic', 'sort']) if (state[k] && state[k] !== defaults[k]) p.set(k, state[k]);
    const qs = p.toString();
    try { history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash); } catch (e) {}
  }

  const pool = () => (state.tab === 'saved' ? Object.values(saved).filter((s) => s && s.id && s.title) : stories);
  const hayOf = (s) => s.hay || `${s.title} ${s.summary || ''} ${s.source} ${s.category}`.toLowerCase();
  const terms = () => state.q.toLowerCase().split(/\s+/).filter(Boolean);

  function matches(s, ignoreCat) {
    if (!ignoreCat && state.cat && s.category !== state.cat) return false;
    if (state.src && s.source !== state.src) return false;
    if (state.time && (!s.time || s.time < DATA.generated - Number(state.time) * 3600)) return false;
    if (state.hideRead && read.has(s.id)) return false;
    if (state.topic) { const t = topics.find((x) => x.label === state.topic); if (t && !t.re.test(s.title)) return false; }
    const hay = hayOf(s);
    return terms().every((t) => hay.includes(t));
  }
  const SORTS = {
    new: (a, b) => (b.time || 0) - (a.time || 0),
    old: (a, b) => (a.time || Infinity) - (b.time || Infinity),
    az: (a, b) => a.title.localeCompare(b.title),
    source: (a, b) => a.source.localeCompare(b.source) || (b.time || 0) - (a.time || 0),
  };
  const filtered = () => pool().filter((s) => matches(s)).sort(SORTS[state.sort]);
  const hasFilters = () => Boolean(state.q || state.cat || state.src || state.time || state.topic || state.hideRead);

  function update(patch, scroll) {
    Object.assign(state, patch, { limit: PAGE });
    renderNews();
    syncUrl();
    if (scroll) $('news').scrollIntoView({ block: 'start' });
  }
  const resetFilters = () => update({ ...defaults, tab: state.tab, sort: state.sort });

  /* ---------- news rendering ---------- */
  function highlighter() {
    const t = terms();
    if (t.length) return new RegExp(t.sort((a, b) => b.length - a.length).map(esc).join('|'), 'gi');
    const topic = topics.find((x) => x.label === state.topic);
    return topic ? wordRe(topic.terms) : null;
  }
  function highlight(text, re) {
    if (!re) return [text];
    const out = [];
    let last = 0;
    for (const m of text.matchAll(re)) {
      if (!m[0]) break;
      out.push(text.slice(last, m.index), el('mark', {}, m[0]));
      last = m.index + m[0].length;
    }
    out.push(text.slice(last));
    return out;
  }

  function markRead(s) {
    if (read.has(s.id)) return;
    read.add(s.id);
    store.set('read', [...read].slice(-600));
    document.querySelectorAll(`.story[data-id="${CSS.escape(s.id)}"]`).forEach((n) => n.classList.add('read'));
  }
  function toggleSave(s) {
    if (saved[s.id]) { delete saved[s.id]; toast('Removed from saved stories'); }
    else { const { hay, ...copy } = s; saved[s.id] = copy; toast('Saved on this device'); }
    store.set('saved', saved);
    renderSavedCount();
    if (state.tab === 'saved') { renderNews(); return; }
    document.querySelectorAll(`.story[data-id="${CSS.escape(s.id)}"] .act-save`).forEach((b) => {
      b.setAttribute('aria-pressed', String(Boolean(saved[s.id])));
      b.setAttribute('aria-label', saved[s.id] ? 'Remove from saved' : 'Save story');
    });
  }
  function renderSavedCount() {
    const n = Object.keys(saved).length;
    $('savedCount').textContent = n;
    $('savedCount').hidden = !n;
    $('savedTabCount').textContent = n;
    $('savedBtn').setAttribute('aria-label', `Saved stories (${n})`);
  }
  async function copyLink(url) {
    try { await navigator.clipboard.writeText(url); toast('Link copied'); }
    catch (e) {
      const ta = el('textarea', { style: 'position:fixed;opacity:0' });
      ta.value = url; document.body.append(ta); ta.select();
      let ok = false;
      try { ok = document.execCommand('copy'); } catch (err) {}
      ta.remove();
      toast(ok ? 'Link copied' : 'Could not copy the link');
    }
  }
  const timeEl = (s) => (s.time ? el('time', { datetime: new Date(s.time * 1000).toISOString(), title: stamp(s.time) }, ago(s.time)) : null);

  function storyEl(s, re) {
    const link = extLink(s.link, 'story-title', ...highlight(s.title, re));
    link.addEventListener('click', () => markRead(s));
    link.addEventListener('auxclick', () => markRead(s));
    const isNew = s.time && nowSec() - s.time < 3 * 3600;
    return el('article', { class: 'story' + (read.has(s.id) ? ' read' : ''), 'data-id': s.id, 'data-category': s.category, style: `--cat:${catColor(s.category)}` },
      el('div', { class: 'story-meta' },
        isNew ? el('span', { class: 'new-tag' }, 'New') : null,
        el('span', { class: 'story-source' }, ...highlight(s.source, state.q ? re : null)), timeEl(s),
        el('span', { class: 'story-cat' }, el('i', { class: 'cat-dot' }), el('span', {}, ...highlight(s.category, state.q ? re : null)))),
      link,
      s.summary ? el('p', { class: 'story-summary' }, ...highlight(s.summary, state.q ? re : null)) : null,
      el('div', { class: 'story-foot' },
        el('div', { class: 'tags' }, (s.tags || []).map((t) => btn({ class: 'tag', title: `Search for “${t}”`, onclick: () => update({ q: t, topic: '' }, true) }, t))),
        el('div', { class: 'story-actions' },
          safeLink(s.link) ? btn({ class: 'act', 'aria-label': 'Copy link', title: 'Copy link', onclick: () => copyLink(s.link) }, icon('link')) : null,
          btn({ class: 'act act-save', 'aria-pressed': String(Boolean(saved[s.id])), 'aria-label': saved[s.id] ? 'Remove from saved' : 'Save story', title: 'Save story', onclick: () => toggleSave(s) }, icon('save')))));
  }

  function groupLabel(s) {
    if (state.sort === 'source') return s.source;
    if (state.sort === 'az') return null;
    if (!s.time) return 'Undated';
    const key = at(fKey, s.time);
    if (key === at(fKey, nowSec())) return 'Today';
    if (key === at(fKey, nowSec() - DAY)) return 'Yesterday';
    return at(fLong, s.time);
  }

  function renderChips() {
    const base = pool();
    const cats = state.tab === 'saved' ? [...new Set(base.map((s) => s.category))] : DATA.categories;
    const counts = {};
    let total = 0;
    for (const s of base) if (matches(s, true)) { counts[s.category] = (counts[s.category] || 0) + 1; total++; }
    const chip = (value, label, n) => btn({ class: 'chip', 'aria-pressed': String(state.cat === value), 'data-cat': value, style: `--cat:${catColor(value)}`,
      onclick: () => { update({ cat: value }); [...$('chips').children].find((c) => c.dataset.cat === value)?.focus({ preventScroll: true }); } },
      value ? el('i', { class: 'cat-dot' }) : null, label, el('span', { class: 'n' }, String(n)));
    $('chips').replaceChildren(...(cats.length ? [chip('', 'All', total), ...cats.map((c) => chip(c, c, counts[c] || 0))] : []));
  }

  function renderNews() {
    if ($('search').value !== state.q) $('search').value = state.q;
    $('sourceFilter').value = state.src;
    $('timeFilter').value = state.time;
    $('sort').value = state.sort;
    $('hideRead').checked = state.hideRead;
    document.querySelectorAll('[data-tab]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.tab === state.tab)));
    document.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.view === view)));
    document.querySelectorAll('[data-topic]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.topic === state.topic)));
    document.querySelectorAll('[data-src]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.src === state.src)));
    renderChips();

    const list = filtered();
    const shown = list.slice(0, state.limit);
    const box = $('stories');
    box.className = 'stories view-' + view;
    const re = highlighter();
    const nodes = [];
    let lastGroup = null;
    for (const s of shown) {
      const g = groupLabel(s);
      if (g && g !== lastGroup) nodes.push(el('h3', { class: 'day' }, g));
      lastGroup = g;
      nodes.push(storyEl(s, re));
    }
    if (!list.length) {
      const none = !pool().length;
      nodes.push(el('div', { class: 'empty' },
        el('strong', {}, none ? (state.tab === 'saved' ? 'No saved stories yet' : 'No stories in this update') : 'No stories match these filters'),
        none ? (state.tab === 'saved' ? 'Use the bookmark on any story to keep it here on this device.' : 'Check back after the next refresh.') : 'Try a different search or clear the filters.',
        none && state.tab === 'saved' ? el('div', {}, btn({ class: 'btn', onclick: () => update({ ...defaults }) }, 'Browse all stories'))
          : !none ? el('div', {}, btn({ class: 'btn', onclick: resetFilters }, 'Clear filters')) : null));
    }
    box.replaceChildren(...nodes);
    $('results').textContent = `Showing ${shown.length} of ${plural(list.length, 'story', 'stories')}` + (state.topic ? ` about ${state.topic}` : '');
    $('reset').hidden = !hasFilters();
    $('export').hidden = !list.length;
    $('more').hidden = list.length <= state.limit;
    $('more').textContent = `Show ${Math.min(PAGE, list.length - state.limit)} more`;
  }

  function renderSidebar() {
    $('topics').replaceChildren(...(topics.length ? topics.map((t) => btn({ class: 'topic', 'data-topic': t.label,
      onclick: () => update({ ...defaults, sort: state.sort, topic: state.topic === t.label ? '' : t.label }, true) }, t.label, el('span', {}, String(t.count))))
      : [el('p', { class: 'muted small' }, 'No recurring topics yet.')]));

    const counts = DATA.categories.map((c) => [c, stories.filter((s) => s.category === c).length]);
    const max = Math.max(1, ...counts.map((c) => c[1]));
    $('coverage').parentElement.hidden = !counts.length;
    $('coverage').replaceChildren(...counts.map(([c, n]) => btn({ class: 'bar-row', style: `--cat:${catColor(c)}`,
      onclick: () => update({ ...defaults, sort: state.sort, cat: c }, true) },
      el('span', {}, el('span', {}, c), el('em', {}, String(n))),
      el('span', { class: 'bar' }, el('i', { style: `width:${(n / max) * 100}%` })))));

    $('sources').replaceChildren(...(DATA.sources || []).map((s) => el('li', {}, btn({
      class: s.ok ? '' : s.stale ? 'warn' : 'bad', 'data-src': s.name,
      title: s.ok ? 'Updated' : `Could not refresh: ${s.error || 'unknown error'}`,
      onclick: () => { if (sourceNames.includes(s.name)) update({ ...defaults, sort: state.sort, src: state.src === s.name ? '' : s.name }, true); else toast('No stories from this source'); },
    }, el('i', { class: 'dot' }), el('span', {}, s.name), el('em', {}, s.ok ? String(s.shown) : s.stale ? `${s.shown} earlier` : 'Unavailable')))));
  }

  function renderLatest() {
    // Take the newest story from each source in turn so one feed does not fill the panel.
    const queues = new Map();
    for (const s of stories) { if (!queues.has(s.source)) queues.set(s.source, []); queues.get(s.source).push(s); }
    const picked = [];
    for (let round = 0; picked.length < 5 && round < 5; round++)
      for (const q of queues.values()) if (q[round] && picked.length < 5) picked.push(q[round]);
    picked.sort(SORTS.new);
    $('latest').replaceChildren(...(picked.length ? picked.map((s) => {
      const a = extLink(s.link, '', s.title);
      a.addEventListener('click', () => markRead(s));
      return el('li', { style: `--cat:${catColor(s.category)}` },
        el('div', { class: 'story-meta' }, el('i', { class: 'cat-dot', title: s.category }), el('span', { class: 'story-source' }, s.source), timeEl(s)), a);
    }) : [el('li', { class: 'muted' }, 'No headlines in this update.')]));
  }

  function exportCsv() {
    const cell = (v) => {
      let t = String(v ?? '');
      if (/^[=+\-@\t\r]/.test(t)) t = "'" + t; // keep spreadsheets from running formulas
      return '"' + t.replace(/"/g, '""') + '"';
    };
    const list = filtered();
    const rows = [['Published (UTC)', 'Source', 'Category', 'Headline', 'Summary', 'Link'],
      ...list.map((s) => [s.time ? new Date(s.time * 1000).toISOString() : '', s.source, s.category, s.title, s.summary, s.link])];
    const blob = new Blob(['\ufeff' + rows.map((r) => r.map(cell).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8' });
    const a = el('a', { href: URL.createObjectURL(blob), download: `market-pulse-${new Date(DATA.generated * 1000).toISOString().slice(0, 10)}.csv` });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    toast(`Exported ${plural(list.length, 'story', 'stories')}`);
  }

  /* ---------- events ---------- */
  let debounce;
  $('search').addEventListener('input', (e) => { clearTimeout(debounce); debounce = setTimeout(() => update({ q: e.target.value }), 120); });
  $('sourceFilter').addEventListener('change', (e) => update({ src: e.target.value }));
  $('timeFilter').addEventListener('change', (e) => update({ time: e.target.value }));
  $('sort').addEventListener('change', (e) => update({ sort: e.target.value }));
  $('hideRead').addEventListener('change', (e) => update({ hideRead: e.target.checked }));
  $('reset').addEventListener('click', resetFilters);
  $('export').addEventListener('click', exportCsv);
  $('more').addEventListener('click', () => {
    const from = state.limit;
    state.limit += PAGE;
    renderNews();
    const next = $('stories').querySelectorAll('.story')[from];
    next?.querySelector('.story-title')?.focus({ preventScroll: true });
  });
  $('tabs').addEventListener('click', (e) => { const b = e.target.closest('[data-tab]'); if (b) update({ ...defaults, sort: state.sort, tab: b.dataset.tab }); });
  $('views').addEventListener('click', (e) => { const b = e.target.closest('[data-view]'); if (b) { view = b.dataset.view; store.set('view', view); renderNews(); } });
  $('savedBtn').addEventListener('click', () => update({ ...defaults, tab: 'saved' }, true));
  $('toTop').addEventListener('click', () => scrollTo({ top: 0 }));

  document.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || $('help').open) return;
    const tag = e.target.tagName;
    if (e.key === 'Escape' && e.target.id === 'search') { clearTimeout(debounce); update({ q: '' }); e.target.blur(); return; }
    if (['INPUT', 'SELECT', 'TEXTAREA'].includes(tag)) return;
    const key = e.key.toLowerCase();
    if (key === '/') { e.preventDefault(); $('search').focus(); $('search').select(); }
    else if (key === 't') toggleTheme();
    else if (key === '?') $('help').showModal();
    else if (key === 'j' || key === 'k') {
      const links = [...$('stories').querySelectorAll('a.story-title')];
      if (!links.length) return;
      const active = e.target.closest?.('.story');
      const i = active ? links.indexOf(active.querySelector('a.story-title')) : -1;
      const next = links[Math.max(0, Math.min(links.length - 1, i + (key === 'j' ? 1 : -1)))];
      next.focus({ preventScroll: true });
      next.closest('.story').scrollIntoView({ block: 'center' });
    } else if (key === 's') e.target.closest?.('.story')?.querySelector('.act-save')?.click();
  });

  const navLinks = [...document.querySelectorAll('.nav a')];
  function onScroll() {
    $('toTop').hidden = scrollY < 700;
    let active = navLinks[0];
    for (const a of navLinks) {
      const sec = document.querySelector(a.getAttribute('href'));
      if (!sec.hidden && sec.getBoundingClientRect().top <= Math.max(180, innerHeight * 0.3)) active = a;
    }
    navLinks.forEach((a) => a.classList.toggle('active', a === active));
  }
  addEventListener('scroll', onScroll, { passive: true });

  /* ---------- start ---------- */
  if (live.length) {
    renderSectors();
    renderGlobal();
    select(live[0].symbol);
  } else {
    $('chartPanel').hidden = true;
    document.querySelector('.overview-grid').style.gridTemplateColumns = '1fr';
    for (const id of ['sectors', 'global']) { $(id).hidden = true; document.querySelector(`.nav a[href="#${id}"]`).hidden = true; }
  }
  renderLatest();
  renderSidebar();
  renderSavedCount();
  renderNews();
  onScroll();
})();
