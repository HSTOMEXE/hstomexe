'use strict';

/* Game Hub front end: talks to the local Python server (gamehub.py). */

const TOKEN = document.querySelector('meta[name="hub-token"]').content;
const CID = Math.random().toString(36).slice(2) + Date.now().toString(36);
const $ = (sel, el = document) => el.querySelector(sel);

const ICONS = {
  play: '<svg viewBox="0 0 24 24"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.4-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/></svg>',
  star: '<svg viewBox="0 0 24 24"><path d="m12 3.3 2.65 5.4 5.95.86-4.3 4.2 1.01 5.93L12 16.9l-5.31 2.79 1.01-5.93-4.3-4.2 5.95-.86z"/></svg>',
  more: '<svg viewBox="0 0 24 24"><circle cx="5.5" cy="12" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="18.5" cy="12" r="1.8"/></svg>',
  grid: '<svg viewBox="0 0 24 24"><rect x="3.5" y="3.5" width="7" height="7" rx="1.8"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.8"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.8"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.8"/></svg>',
  starO: '<svg viewBox="0 0 24 24"><path d="m12 3.3 2.65 5.4 5.95.86-4.3 4.2 1.01 5.93L12 16.9l-5.31 2.79 1.01-5.93-4.3-4.2 5.95-.86z"/></svg>',
  clock: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
  eyeOff: '<svg viewBox="0 0 24 24"><path d="M3 3l18 18"/><path d="M10.6 5.2A9.6 9.6 0 0 1 12 5c5 0 8.5 4.5 9.5 7-.4 1-1.2 2.3-2.3 3.5M6.6 6.7C4.6 8 3.2 10 2.5 12c1 2.5 4.5 7 9.5 7 1.8 0 3.4-.6 4.8-1.4"/><path d="M9.9 10a3 3 0 0 0 4.1 4.1"/></svg>',
  eye: '<svg viewBox="0 0 24 24"><path d="M2.5 12C3.5 9.5 7 5 12 5s8.5 4.5 9.5 7c-1 2.5-4.5 7-9.5 7s-8.5-4.5-9.5-7z"/><circle cx="12" cy="12" r="3"/></svg>',
  pencil: '<svg viewBox="0 0 24 24"><path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/><path d="m13.5 6.5 4 4"/></svg>',
  folder: '<svg viewBox="0 0 24 24"><path d="M3.5 7.5A2 2 0 0 1 5.5 5.5h4l2 2.5h7a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/></svg>',
  trash: '<svg viewBox="0 0 24 24"><path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 12.5h9l1-12.5"/></svg>',
  playO: '<svg viewBox="0 0 24 24"><path d="M8 5.5v13l10.5-6.5z"/></svg>',
};

const state = {
  games: [],
  launchers: [],
  errors: [],
  running: {},
  view: 'all',
  search: '',
  sort: localStorage.getItem('gh.sort') || 'name',
  size: Number(localStorage.getItem('gh.size')) || 170,
  platform: '',
  demo: false,
  loaded: false,
};
const coverInfo = new Map();   // "id|name" -> {appid}

/* ---------------- helpers ---------------- */

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

function hue(str) {
  let h = 0;
  for (const ch of String(str)) h = (h * 31 + ch.codePointAt(0)) >>> 0;
  return h % 360;
}

function ago(ts) {
  if (!ts) return '';
  const s = Date.now() / 1000 - ts;
  if (s < 90) return 'Played just now';
  if (s < 3600) return `Played ${Math.round(s / 60)} min ago`;
  if (s < 86400) return `Played ${Math.round(s / 3600)} h ago`;
  if (s < 2 * 86400) return 'Played yesterday';
  if (s < 30 * 86400) return `Played ${Math.round(s / 86400)} days ago`;
  return 'Played ' + new Date(ts * 1000).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
}

const launcherOf = key => state.launchers.find(l => l.key === key) || { key, name: key, short: '?', color: '#888' };
const gameById = id => state.games.find(g => g.id === id);

async function api(path, body) {
  const init = { method: body === undefined ? 'GET' : 'POST', headers: { 'X-Hub-Token': TOKEN } };
  if (body !== undefined) {
    init.headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(path, init);
  } catch (err) {
    showGone();
    throw new Error('Game Hub is not running.');
  }
  let data = {};
  try { data = await res.json(); } catch { /* empty body */ }
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

/* ---------------- toast / confirm / gone ---------------- */

let toastTimer;
function toast(message, kind = 'info', action) {
  const t = $('#toast');
  t.className = `toast ${kind}`;
  t.innerHTML = `<span>${esc(message)}</span>`;
  const hide = () => { t.classList.remove('show'); setTimeout(() => { if (!t.classList.contains('show')) t.hidden = true; }, 220); };
  if (action) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = action.label;
    b.onclick = () => { hide(); action.fn(); };
    t.append(b);
  }
  t.hidden = false;
  requestAnimationFrame(() => t.classList.add('show'));
  clearTimeout(toastTimer);
  toastTimer = setTimeout(hide, action ? 7000 : kind === 'error' ? 6000 : 3500);
}

function confirmBox(title, text, okLabel) {
  const d = $('#dlg-confirm');
  $('#confirm-title').textContent = title;
  $('#confirm-text').textContent = text;
  $('#confirm-ok').textContent = okLabel;
  d.returnValue = '';
  d.showModal();
  return new Promise(resolve => d.addEventListener('close', () => resolve(d.returnValue === 'ok'), { once: true }));
}

function showGone() { $('#gone').hidden = false; }

/* ---------------- loading data ---------------- */

async function loadLibrary(rescan = false) {
  const slow = setTimeout(() => { $('#loading').hidden = false; }, 150);
  try {
    const data = rescan ? await api('/api/rescan', {}) : await api('/api/library');
    applyLibrary(data);
    if (rescan) toast(`Found ${plural(data.games.length, 'game')}`, 'ok');
  } catch (err) {
    toast(err.message, 'error');
  } finally {
    clearTimeout(slow);
    $('#loading').hidden = true;
  }
}

function applyLibrary(d) {
  state.games = d.games;
  state.launchers = d.launchers;
  state.errors = d.errors || [];
  state.platform = d.platform;
  state.demo = d.demo;
  state.loaded = true;
  document.body.classList.toggle('is-win', d.platform === 'win32');
  $('#demo-badge').hidden = !d.demo;
  if (state.view.startsWith('launcher:') && !state.launchers.some(l => 'launcher:' + l.key === state.view && l.installed)) state.view = 'all';
  renderAll();
  refreshStatus();
}

async function refreshStatus() {
  try {
    const r = await api('/api/status');
    const changed = JSON.stringify(r.running) !== JSON.stringify(state.running);
    state.running = r.running;
    if (changed) {
      renderNav();
      if (state.view === 'launchers') renderLaunchers();
    }
  } catch { /* shown by api() */ }
}

/* ---------------- filtering ---------------- */

function filteredGames() {
  const v = state.view;
  let list = state.games.filter(g => (v === 'hidden' ? g.hidden : !g.hidden));
  if (v === 'favorites') list = list.filter(g => g.favorite);
  else if (v === 'recent') list = list.filter(g => g.last_played);
  else if (v.startsWith('launcher:')) list = list.filter(g => g.launcher === v.slice(9));

  const words = norm(state.search).split(' ').filter(Boolean);
  if (words.length) {
    list = list.filter(g => {
      const hay = `${norm(g.name)} ${norm(g.original_name)} ${norm(launcherOf(g.launcher).name)}`;
      return words.every(w => hay.includes(w));
    });
  }
  const byName = (a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base', numeric: true });
  const sorts = {
    name: byName,
    recent: (a, b) => (b.last_played || 0) - (a.last_played || 0) || byName(a, b),
    plays: (a, b) => (b.plays || 0) - (a.plays || 0) || byName(a, b),
    launcher: (a, b) => launcherOf(a.launcher).name.localeCompare(launcherOf(b.launcher).name) || byName(a, b),
  };
  return list.slice().sort(sorts[v === 'recent' ? 'recent' : state.sort] || byName);
}

function viewTitle() {
  const v = state.view;
  if (v === 'favorites') return 'Favorites';
  if (v === 'recent') return 'Recently played';
  if (v === 'hidden') return 'Hidden games';
  if (v.startsWith('launcher:')) return launcherOf(v.slice(9)).name;
  return 'All games';
}

/* ---------------- rendering ---------------- */

function renderAll() {
  renderNav();
  renderView();
}

function setView(view) {
  state.view = view;
  closeMenu();
  renderAll();
  $('#content').scrollTop = 0;
}

function renderNav() {
  const visible = state.games.filter(g => !g.hidden);
  const items = [
    { view: 'all', label: 'All games', icon: ICONS.grid, num: visible.length },
    { view: 'favorites', label: 'Favorites', icon: ICONS.starO, num: visible.filter(g => g.favorite).length },
    { view: 'recent', label: 'Recently played', icon: ICONS.clock, num: visible.filter(g => g.last_played).length },
  ];
  const hiddenCount = state.games.length - visible.length;
  if (hiddenCount) items.push({ view: 'hidden', label: 'Hidden', icon: ICONS.eyeOff, num: hiddenCount });

  $('#nav-library').innerHTML = items.map(i => `
    <button type="button" data-view="${i.view}" class="${state.view === i.view ? 'active' : ''}" title="${esc(i.label)}">
      ${i.icon}<span class="label">${esc(i.label)}</span><span class="num">${i.num}</span>
    </button>`).join('');

  const counts = {};
  for (const g of visible) counts[g.launcher] = (counts[g.launcher] || 0) + 1;
  const installed = state.launchers.filter(l => l.installed);
  $('#nav-launchers').innerHTML = installed.map(l => `
    <button type="button" data-view="launcher:${esc(l.key)}" class="${state.view === 'launcher:' + l.key ? 'active' : ''}" style="--c:${esc(l.color)}" title="${esc(l.name)}">
      <span class="dot"></span><span class="label">${esc(l.name)}</span>
      ${state.running[l.key] ? '<span class="live" title="Running"></span>' : ''}
      <span class="num">${counts[l.key] || 0}</span>
    </button>`).join('') || '<p class="none">No launchers found</p>';

  const live = installed.filter(l => state.running[l.key]).length;
  $('#live-count').hidden = !live;
  $('#live-count').textContent = live;
  $('#live-count').title = `${live} running`;
  $('#btn-manage').classList.toggle('active', state.view === 'launchers');
}

function renderView() {
  const launchersView = state.view === 'launchers';
  $('#view-games').hidden = launchersView;
  $('#view-launchers').hidden = !launchersView;
  if (launchersView) renderLaunchers();
  else renderGames();
}

function renderGames() {
  const list = filteredGames();
  $('#view-title').textContent = viewTitle();
  $('#view-count').textContent = plural(list.length, 'game');

  const recent = state.view === 'all' && !state.search
    ? state.games.filter(g => !g.hidden && g.last_played).sort((a, b) => b.last_played - a.last_played).slice(0, 6)
    : [];
  $('#recent').hidden = recent.length === 0;
  $('#recent-row').replaceChildren(...recent.map(g => makeCard(g, true)));
  fitRecent();
  $('#grid').replaceChildren(...list.map(g => makeCard(g, false)));
  renderEmpty(list.length);
}

/* "Jump back in" is a single row: hide the cards that would wrap to a second one. */
function fitRecent() {
  const row = $('#recent-row');
  const cols = getComputedStyle(row).gridTemplateColumns.split(' ').filter(Boolean).length || 1;
  [...row.children].forEach((card, i) => { card.hidden = i >= cols; });
}
new ResizeObserver(fitRecent).observe($('#recent-row'));

function renderEmpty(n) {
  const el = $('#empty');
  el.hidden = n > 0 || !state.loaded;
  if (n > 0) return;
  const v = state.view;
  let html;
  if (state.search) {
    html = `<h2>Nothing matches “${esc(state.search)}”</h2><p>Check the spelling, or add the game yourself.</p>
      <div class="btns"><button class="btn primary" type="button" data-empty="add">Add a game</button></div>`;
  } else if (v === 'favorites') {
    html = '<h2>No favorites yet</h2><p>Hover over a game and click the star to keep it here.</p>';
  } else if (v === 'recent') {
    html = '<h2>Nothing played yet</h2><p>Games you start from Game Hub show up here.</p>';
  } else if (!state.games.length) {
    const names = state.launchers.filter(l => l.key !== 'custom').map(l => l.name).join(', ');
    html = `<h2>No games found yet</h2>
      <p>Game Hub looked in ${esc(names)}. Install a game in any of them and press Rescan, or add one yourself.</p>
      <div class="btns"><button class="btn primary" type="button" data-empty="add">Add a game</button>
      <button class="btn" type="button" data-empty="rescan">Rescan</button></div>`;
  } else {
    html = '<h2>No games here</h2><p>Nothing to show in this view.</p>';
  }
  el.innerHTML = html;
}

function makeCard(g, wide) {
  const L = launcherOf(g.launcher);
  const el = document.createElement('article');
  el.className = 'card noart' + (wide ? ' wide-card' : '');
  el.tabIndex = 0;
  el.dataset.id = g.id;
  el.setAttribute('role', 'listitem');
  el.setAttribute('aria-label', `${g.name}, ${L.name}. Press Enter to play.`);
  el.style.setProperty('--lc', L.color);
  el.style.setProperty('--h', hue(g.name));
  el.innerHTML = `
    <div class="art"><div class="fallback" data-short="${esc(L.short)}"><span>${esc(g.name)}</span></div></div>
    <div class="shade"></div>
    <button type="button" class="icon-btn more" data-act="menu" title="More" aria-label="More options for ${esc(g.name)}">${ICONS.more}</button>
    <button type="button" class="icon-btn fav${g.favorite ? ' on' : ''}" data-act="fav" aria-pressed="${g.favorite}"
      title="${g.favorite ? 'Remove from favorites' : 'Add to favorites'}" aria-label="Favorite ${esc(g.name)}">${ICONS.star}</button>
    <span class="play" aria-hidden="true">${ICONS.play}</span>
    <div class="meta">
      <div class="name">${esc(g.name)}</div>
      <div class="sub"><span class="pill"><i></i>${esc(L.name)}</span>${wide && g.last_played ? `<span class="ago">${esc(ago(g.last_played))}</span>` : ''}</div>
    </div>`;
  coverObserver.observe(el);
  return el;
}

/* ---------------- cover art ---------------- */

const coverObserver = new IntersectionObserver(entries => {
  for (const e of entries) {
    if (e.isIntersecting) {
      coverObserver.unobserve(e.target);
      loadCover(e.target);
    }
  }
}, { root: $('#content'), rootMargin: '600px 0px' });

const lookups = [];
let activeLookups = 0;
function queueLookup(fn) {
  return new Promise(resolve => { lookups.push([fn, resolve]); pumpLookups(); });
}
function pumpLookups() {
  while (activeLookups < 3 && lookups.length) {
    const [fn, resolve] = lookups.shift();
    activeLookups++;
    fn().then(resolve, () => resolve({})).finally(() => { activeLookups--; pumpLookups(); });
  }
}

async function loadCover(card) {
  const g = gameById(card.dataset.id);
  if (!g) return;
  let info = null;
  if (!g.cover && !g.steam_appid) {
    const key = `${g.id}|${g.name}`;
    info = coverInfo.get(key);
    if (info === undefined) {
      info = await queueLookup(() => api('/api/cover?id=' + encodeURIComponent(g.id)));
      coverInfo.set(key, info);
    }
  }
  tryImages(card, coverSources(g, info, card.classList.contains('wide-card')));
}

function coverSources(g, info, wide) {
  const out = [];
  const t = encodeURIComponent(TOKEN);
  if (g.cover) out.push({ src: g.cover.startsWith('/') ? `${g.cover}&t=${t}` : g.cover });
  const appid = g.steam_appid || (info && info.appid);
  if (appid) {
    const local = k => `/art/steam/${appid}/${k}?t=${t}`;
    const cdn = k => `https://cdn.cloudflare.steamstatic.com/steam/apps/${appid}/${k}`;
    const shared = k => `https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/${appid}/${k}`;
    if (!wide) {
      for (const f of [local, cdn, shared]) out.push({ src: f('library_600x900.jpg') });
    }
    for (const f of [local, cdn, shared]) out.push({ src: f('header.jpg'), wide: !wide });
  }
  return out;
}

function tryImages(card, sources) {
  const art = $('.art', card);
  let i = 0;
  const next = () => {
    if (i >= sources.length) return;
    const s = sources[i++];
    const img = new Image();
    img.alt = '';
    img.decoding = 'async';
    img.referrerPolicy = 'no-referrer';
    img.onload = () => {
      if (img.naturalWidth < 32) return next();
      art.querySelectorAll('img, .bg').forEach(n => n.remove());
      art.classList.toggle('wide', !!s.wide);
      if (s.wide) {
        const bg = document.createElement('div');
        bg.className = 'bg';
        bg.style.backgroundImage = `url("${s.src.replace(/"/g, '%22')}")`;
        art.append(bg);
      }
      art.append(img);
      card.classList.remove('noart');
      card.classList.add('hasart');
      requestAnimationFrame(() => img.classList.add('ok'));
    };
    img.onerror = next;
    img.src = s.src;
  };
  next();
}

/* ---------------- actions ---------------- */

const launching = new Set();
async function launch(g) {
  if (!g || launching.has(g.id)) return;
  launching.add(g.id);
  const cards = () => document.querySelectorAll(`.card[data-id="${CSS.escape(g.id)}"]`);
  cards().forEach(c => c.classList.add('launching'));
  try {
    const r = await api('/api/launch', { id: g.id });
    g.last_played = r.last_played;
    g.plays = r.plays;
    toast(r.demo ? `Demo mode: ${g.name} would start now` : `Starting ${g.name} via ${launcherOf(g.launcher).name}…`, 'ok');
    setTimeout(() => { if (!$('#dlg-edit').open) renderAll(); }, 1800);
  } catch (err) {
    toast(err.message, 'error');
  } finally {
    setTimeout(() => { launching.delete(g.id); cards().forEach(c => c.classList.remove('launching')); }, 1800);
  }
}

async function toggleFav(g) {
  const value = !g.favorite;
  try {
    await api('/api/favorite', { id: g.id, value });
    g.favorite = value;
    if (state.view === 'favorites') renderGames();
    else document.querySelectorAll(`.card[data-id="${CSS.escape(g.id)}"] .fav`).forEach(b => {
      b.classList.toggle('on', value);
      b.setAttribute('aria-pressed', value);
      b.title = value ? 'Remove from favorites' : 'Add to favorites';
    });
    renderNav();
  } catch (err) { toast(err.message, 'error'); }
}

async function toggleHidden(g) {
  const value = !g.hidden;
  try {
    await api('/api/hide', { id: g.id, value });
    g.hidden = value;
    if (state.view === 'hidden' && !state.games.some(x => x.hidden)) state.view = 'all';
    renderAll();
    toast(value ? `${g.name} is hidden. Find it under Hidden in the sidebar.` : `${g.name} is back in your library`, 'ok',
      value ? { label: 'Undo', fn: () => toggleHidden(g) } : undefined);
  } catch (err) { toast(err.message, 'error'); }
}

async function removeCustom(g) {
  if (!(await confirmBox(`Remove ${g.name}?`, 'It will be removed from Game Hub only. Nothing is deleted from your PC.', 'Remove'))) return;
  try {
    await api('/api/custom/remove', { id: g.id });
    state.games = state.games.filter(x => x.id !== g.id);
    const mine = state.launchers.find(l => l.key === 'custom');
    if (mine) { mine.games = state.games.filter(x => x.custom).length; mine.installed = mine.games > 0; }
    if (state.view === 'launcher:custom' && !mine?.installed) state.view = 'all';
    renderAll();
    toast(`Removed ${g.name}`, 'ok');
  } catch (err) { toast(err.message, 'error'); }
}

function surprise() {
  if (state.view === 'launchers') setView('all');
  const list = filteredGames();
  if (!list.length) return toast('No games to pick from here', 'info');
  const g = list[Math.floor(Math.random() * list.length)];
  const card = $(`#grid .card[data-id="${CSS.escape(g.id)}"]`);
  if (card) {
    card.scrollIntoView({ block: 'center', behavior: 'smooth' });
    card.classList.remove('flash');
    void card.offsetWidth;
    card.classList.add('flash');
    setTimeout(() => card.classList.remove('flash'), 2600);
  }
  toast(`How about ${g.name}?`, 'info', { label: 'Play', fn: () => launch(g) });
}

/* ---------------- context menu ---------------- */

let menuItems = [];
let menuFor = null;
function openMenu(g, anchor, x, y) {
  const m = $('#menu');
  menuFor = g.id;
  menuItems = [
    { icon: ICONS.playO, label: 'Play', fn: () => launch(g) },
    { icon: ICONS.starO, label: g.favorite ? 'Remove from favorites' : 'Add to favorites', fn: () => toggleFav(g) },
    { icon: ICONS.pencil, label: 'Edit…', fn: () => openEdit(g) },
    g.install_dir && { icon: ICONS.folder, label: 'Open install folder', fn: () => api('/api/open-folder', { id: g.id }).catch(e => toast(e.message, 'error')) },
    'sep',
    { icon: g.hidden ? ICONS.eye : ICONS.eyeOff, label: g.hidden ? 'Show in library' : 'Hide from library', fn: () => toggleHidden(g) },
    g.custom && { icon: ICONS.trash, label: 'Remove from Game Hub', fn: () => removeCustom(g), cls: 'danger' },
  ].filter(Boolean);
  m.innerHTML = menuItems.map((it, i) => it === 'sep' ? '<hr>' :
    `<button type="button" role="menuitem" data-i="${i}" class="${it.cls || ''}">${it.icon}<span>${esc(it.label)}</span></button>`).join('');
  m.hidden = false;
  if (anchor) {
    const r = anchor.getBoundingClientRect();
    x = r.left;
    y = r.bottom + 6;
  }
  const w = m.offsetWidth, h = m.offsetHeight;
  m.style.left = Math.max(8, Math.min(x, innerWidth - w - 8)) + 'px';
  m.style.top = Math.max(8, Math.min(y, innerHeight - h - 8)) + 'px';
  $('button', m)?.focus();
}

function closeMenu() { $('#menu').hidden = true; }

$('#menu').addEventListener('click', e => {
  const b = e.target.closest('button[data-i]');
  if (!b) return;
  closeMenu();
  menuItems[+b.dataset.i].fn();
});
$('#menu').addEventListener('keydown', e => {
  if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
  e.preventDefault();
  const btns = [...$('#menu').querySelectorAll('button')];
  const i = btns.indexOf(document.activeElement);
  btns[(i + (e.key === 'ArrowDown' ? 1 : -1) + btns.length) % btns.length].focus();
});
document.addEventListener('pointerdown', e => {
  if (!$('#menu').hidden && !e.target.closest('#menu') && !e.target.closest('[data-act="menu"]')) closeMenu();
});
$('#content').addEventListener('scroll', closeMenu, { passive: true });

/* ---------------- dialogs ---------------- */

function formError(form, message) {
  const p = $('.form-error', form);
  p.textContent = message || '';
  p.hidden = !message;
}

function openAdd() {
  const d = $('#dlg-add'), f = $('#form-add');
  f.reset();
  formError(f);
  d.showModal();
  f.elements.target.focus();
}

$('#form-add').addEventListener('submit', async e => {
  e.preventDefault();
  const f = e.currentTarget, btn = $('button[type=submit]', f);
  btn.disabled = true;
  try {
    const g = await api('/api/custom/add', { name: f.elements.name.value, target: f.elements.target.value, args: f.elements.args.value });
    state.games.push(g);
    const mine = state.launchers.find(l => l.key === 'custom');
    if (mine) { mine.installed = true; mine.games = (mine.games || 0) + 1; }
    $('#dlg-add').close();
    renderAll();
    toast(`Added ${g.name}`, 'ok', { label: 'Play', fn: () => launch(g) });
  } catch (err) {
    formError(f, err.message);
  } finally { btn.disabled = false; }
});

$('#form-add').elements.target.addEventListener('input', e => {
  const name = $('#form-add').elements.name;
  if (name.dataset.touched) return;
  const file = e.target.value.trim().replace(/^"|"$/g, '').split(/[\\/]/).pop();
  name.placeholder = /\.(exe|lnk|url|bat|cmd)$/i.test(file) ? file.replace(/\.[^.]+$/, '') : 'Taken from the file name if empty';
});
$('#form-add').elements.name.addEventListener('input', e => { e.target.dataset.touched = '1'; });

let editing = null;
function openEdit(g) {
  editing = g;
  const f = $('#form-edit');
  formError(f);
  f.elements.name.value = g.name;
  f.elements.cover.value = g.cover_override || '';
  f.elements.launch.value = g.launch_override || '';
  $('#edit-via').textContent = g.launch_desc || '';
  $('#edit-dir').textContent = g.install_dir || '—';
  $('#dlg-edit').showModal();
  f.elements.name.select();
}

$('#form-edit').addEventListener('submit', async e => {
  e.preventDefault();
  const f = e.currentTarget, btn = $('button[type=submit]', f);
  if (!editing) return;
  if (!f.elements.name.value.trim()) return formError(f, 'Give the game a name.');
  btn.disabled = true;
  try {
    const updated = await api('/api/edit', {
      id: editing.id, name: f.elements.name.value, cover: f.elements.cover.value, launch: f.elements.launch.value,
    });
    const i = state.games.findIndex(x => x.id === editing.id);
    if (i >= 0) state.games[i] = updated;
    for (const k of [...coverInfo.keys()]) if (k.startsWith(editing.id + '|')) coverInfo.delete(k);
    $('#dlg-edit').close();
    renderAll();
    toast('Saved', 'ok');
  } catch (err) {
    formError(f, err.message);
  } finally { btn.disabled = false; }
});

document.addEventListener('click', async e => {
  const close = e.target.closest('[data-close]');
  if (close) return close.closest('dialog').close();

  const b = e.target.closest('[data-browse]');
  if (!b) return;
  const input = b.closest('form').elements[b.dataset.target];
  b.disabled = true;
  try {
    const r = await api('/api/browse', { kind: b.dataset.browse });
    if (r.path) {
      input.value = r.path;
      input.dispatchEvent(new Event('input', { bubbles: true }));
    }
  } catch (err) { toast(err.message, 'error'); }
  finally { b.disabled = false; }
});

/* ---------------- launchers page ---------------- */

function renderLaunchers() {
  const all = state.launchers.filter(l => l.key !== 'custom');
  const installed = all.filter(l => l.installed);
  const missing = all.filter(l => !l.installed);
  const running = installed.filter(l => state.running[l.key]).length;
  const tile = l => {
    const on = !!state.running[l.key];
    return `<div class="ltile${l.installed ? '' : ' missing'}" style="--lc:${esc(l.color)}" data-key="${esc(l.key)}">
      <div class="badge">${esc(l.short)}</div>
      <div class="linfo">
        <div class="lname">${esc(l.name)}</div>
        <div class="lmeta">${l.installed
          ? `<span class="status${on ? ' on' : ''}">${on ? 'Running' : 'Not running'}</span><a data-lact="games">${plural(l.games, 'game')}</a>`
          : 'Not installed'}</div>
      </div>
      ${l.installed ? `<div class="lactions">
        <button type="button" class="btn sm" data-lact="open">${on ? 'Show' : 'Open'}</button>
        <button type="button" class="btn sm ghost" data-lact="close" ${on ? '' : 'disabled'}>Close</button>
      </div>` : ''}
    </div>`;
  };
  $('#launch-count').textContent = `${installed.length} found · ${running} running`;
  $('#lgrid').innerHTML = installed.map(tile).join('') || '<p class="muted">No launchers found on this PC.</p>';
  $('#lgrid-missing').innerHTML = missing.map(tile).join('');
  $('#missing-wrap').hidden = !missing.length;
  $('#btn-close-all').disabled = running === 0;
  const errs = $('#scan-errors');
  errs.hidden = !state.errors.length;
  errs.innerHTML = state.errors.length ? `<b>Some launchers couldn't be read:</b>${state.errors.map(x => `<div>${esc(x)}</div>`).join('')}` : '';
}

$('#view-launchers').addEventListener('click', async e => {
  const b = e.target.closest('[data-lact]');
  if (!b) return;
  const key = b.closest('[data-key]').dataset.key;
  const L = launcherOf(key);
  const act = b.dataset.lact;
  if (act === 'games') return setView('launcher:' + key);
  if (act === 'close' && !(await confirmBox(`Close ${L.name}?`, 'A game you started from it may close too.', 'Close'))) return;
  b.disabled = true;
  try {
    await api(`/api/launcher/${act}`, { key });
    toast(act === 'open' ? `Opening ${L.name}…` : `Closing ${L.name}…`, 'ok');
  } catch (err) { toast(err.message, 'error'); }
  finally {
    b.disabled = false;
    setTimeout(refreshStatus, 1500);
    setTimeout(refreshStatus, 5000);
  }
});

$('#btn-close-all').addEventListener('click', async () => {
  const names = state.launchers.filter(l => l.installed && state.running[l.key]).map(l => l.name);
  if (!names.length) return;
  if (!(await confirmBox('Close all running launchers?', `${names.join(', ')}. Games started from them may close too.`, 'Close all'))) return;
  try {
    const r = await api('/api/launchers/close-all', {});
    toast(r.closed.length ? `Closing ${r.closed.join(', ')}…` : 'Nothing was running', 'ok');
  } catch (err) { toast(err.message, 'error'); }
  setTimeout(refreshStatus, 1500);
  setTimeout(refreshStatus, 5000);
});

/* ---------------- wiring ---------------- */

document.querySelector('.sidebar').addEventListener('click', e => {
  const b = e.target.closest('[data-view]');
  if (b) setView(b.dataset.view);
});
$('#btn-manage').addEventListener('click', () => setView('launchers'));
$('#btn-add').addEventListener('click', openAdd);
$('#btn-rescan').addEventListener('click', async e => {
  e.currentTarget.disabled = true;
  coverInfo.clear();
  await loadLibrary(true);
  $('#btn-rescan').disabled = false;
});
$('#btn-random').addEventListener('click', surprise);
$('#empty').addEventListener('click', e => {
  const act = e.target.closest('[data-empty]')?.dataset.empty;
  if (act === 'add') openAdd();
  if (act === 'rescan') $('#btn-rescan').click();
});

const content = $('#content');
content.addEventListener('click', e => {
  const card = e.target.closest('.card');
  if (!card) return;
  const g = gameById(card.dataset.id);
  const actBtn = e.target.closest('[data-act]');
  if (actBtn?.dataset.act === 'fav') return toggleFav(g);
  if (actBtn?.dataset.act === 'menu') return !$('#menu').hidden && menuFor === g.id ? closeMenu() : openMenu(g, actBtn);
  launch(g);
});
content.addEventListener('keydown', e => {
  const card = e.target.closest?.('.card');
  if (!card || e.target !== card) return;
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); launch(gameById(card.dataset.id)); }
  if (e.key === 'ContextMenu' || (e.shiftKey && e.key === 'F10')) {
    e.preventDefault();
    openMenu(gameById(card.dataset.id), $('[data-act="menu"]', card));
  }
});
content.addEventListener('contextmenu', e => {
  const card = e.target.closest('.card');
  if (!card) return;
  e.preventDefault();
  openMenu(gameById(card.dataset.id), null, e.clientX, e.clientY);
});

const search = $('#search');
let searchTimer;
search.addEventListener('input', () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.search = search.value.trim();
    if (state.view === 'launchers') state.view = 'all';
    renderAll();
  }, 80);
});
search.addEventListener('keydown', e => {
  if (e.key === 'Enter') {
    clearTimeout(searchTimer);
    state.search = search.value.trim();
    const first = filteredGames()[0];
    if (first) launch(first);
  } else if (e.key === 'ArrowDown') {
    e.preventDefault();
    $('#grid .card')?.focus();
  } else if (e.key === 'Escape') {
    search.value = '';
    state.search = '';
    renderAll();
    search.blur();
  }
});

const sortSel = $('#sort');
sortSel.value = state.sort;
sortSel.addEventListener('change', () => {
  state.sort = sortSel.value;
  localStorage.setItem('gh.sort', state.sort);
  renderGames();
});

const size = $('#size');
size.value = state.size;
document.documentElement.style.setProperty('--card', state.size + 'px');
size.addEventListener('input', () => {
  state.size = Number(size.value);
  document.documentElement.style.setProperty('--card', state.size + 'px');
  localStorage.setItem('gh.size', state.size);
});

document.addEventListener('keydown', e => {
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName);
  if (e.key === '/' && !typing && !document.querySelector('dialog[open]')) {
    e.preventDefault();
    search.focus();
    search.select();
  } else if (e.key === 'Escape' && !$('#menu').hidden) {
    closeMenu();
  }
});

/* Tell the server this window is open; it quits a few seconds after the last one closes. */
function heartbeat() {
  fetch('/api/heartbeat', {
    method: 'POST',
    headers: { 'X-Hub-Token': TOKEN, 'Content-Type': 'application/json' },
    body: JSON.stringify({ cid: CID }),
  }).catch(showGone);
}
heartbeat();
setInterval(heartbeat, 10000);
setInterval(() => { if (!document.hidden && state.loaded) refreshStatus(); }, 7000);
addEventListener('pagehide', () => navigator.sendBeacon('/api/bye', JSON.stringify({ cid: CID, token: TOKEN })));
addEventListener('pageshow', e => { if (e.persisted) heartbeat(); });

loadLibrary();
