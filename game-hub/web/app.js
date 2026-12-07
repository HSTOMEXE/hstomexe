'use strict';

/* Game Hub 2: the window. It talks only to Game Hub's own local server, with this window's secret token. */

const TOKEN = document.querySelector('meta[name="hub-token"]').content;
const CID = Math.random().toString(36).slice(2) + Date.now().toString(36);
const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const root = document.documentElement;
const content = $('#content');
const searchBox = $('#search');

const I = {
  play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.4-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/></svg>',
  playO: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z"/></svg>',
  star: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3.3 2.65 5.4 5.95.86-4.3 4.2 1.01 5.93L12 16.9l-5.31 2.79 1.01-5.93-4.3-4.2 5.95-.86z"/></svg>',
  more: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle class="f" cx="5.5" cy="12" r="1.9"/><circle class="f" cx="12" cy="12" r="1.9"/><circle class="f" cx="18.5" cy="12" r="1.9"/></svg>',
  grid: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="3.5" width="7" height="7" rx="1.8"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.8"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.8"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.8"/></svg>',
  clock: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
  eye: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 12C3.5 9.5 7 5 12 5s8.5 4.5 9.5 7c-1 2.5-4.5 7-9.5 7s-8.5-4.5-9.5-7z"/><circle cx="12" cy="12" r="3"/></svg>',
  eyeOff: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3l18 18"/><path d="M10.6 5.2A9.6 9.6 0 0 1 12 5c5 0 8.5 4.5 9.5 7-.4 1-1.2 2.3-2.3 3.5M6.6 6.7C4.6 8 3.2 10 2.5 12c1 2.5 4.5 7 9.5 7 1.8 0 3.4-.6 4.8-1.4"/><path d="M9.9 10a3 3 0 0 0 4.1 4.1"/></svg>',
  pencil: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/><path d="m13.5 6.5 4 4"/></svg>',
  folder: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 7.5A2 2 0 0 1 5.5 5.5h4l2 2.5h7a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/></svg>',
  trash: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 12.5h9l1-12.5"/></svg>',
  info: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 11v5"/><circle class="f" cx="12" cy="7.8" r="1.1"/></svg>',
  doc: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3.5H6.5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V9z"/><path d="M14 3.5V9h5.5"/><path d="M8.5 13h7M8.5 16.5h4.5"/></svg>',
  image: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="4.5" width="17" height="15" rx="2.5"/><circle cx="9" cy="10" r="1.8"/><path d="m20.5 16-4.5-4.5L7 19.5"/></svg>',
  back: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
  chev: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
  sliders: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg>',
  x: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>',
};

const PILL = { epic: 'Epic', gog: 'GOG', riot: 'Riot', ubisoft: 'Ubisoft', rockstar: 'Rockstar', amazon: 'Amazon', ea: 'EA', battlenet: 'Battle.net', custom: 'Added by you' };
const VIEW_TITLES = { all: 'All games', favorites: 'Favorites', recent: 'Recently played', hidden: 'Hidden games' };
const ACCENTS = [['', 'Violet'], ['#3b82f6', 'Blue'], ['#06b6d4', 'Cyan'], ['#22c55e', 'Green'], ['#f59e0b', 'Amber'], ['#f43f5e', 'Rose'], ['#ec4899', 'Pink']];
const THEMES = [['midnight', 'Midnight', '#0a0c11', '#1c2230'], ['oled', 'OLED black', '#000000', '#18181b'], ['slate', 'Slate', '#1a1e26', '#303745']];
const DELAYS = [[0, 'Right away'], [30, '30 seconds'], [60, '1 minute'], [120, '2 minutes'], [300, '5 minutes'], [600, '10 minutes']];

const state = {
  games: [], byId: new Map(), launchers: [], errors: [],
  running: {}, playing: {}, rev: 0, scanning: false, ready: false, loaded: false, demo: false,
  page: 'games', view: 'all', detailId: null, detail: null, detailKey: '',
  search: '',
  sort: localStorage.getItem('gh.sort') || 'name',
  size: Number(localStorage.getItem('gh.size')) || 170,
  layout: localStorage.getItem('gh.layout') === 'list' ? 'list' : 'grid',
  info: null,        // GET /api/settings
  settings: {},
};
const launching = new Map();      // game id -> when Play was clicked (instant "Starting…" feedback)
const launcherBusy = new Set();
const tints = new Map();          // "id|art_v" -> "r, g, b" picked from the cover
const cards = new Map();          // "g|id" / "s|id" -> {sig, el}: re-renders reuse cards, so art never flickers
const rows = new Map();
const scrolls = new Map();
let padMode = false, kbdMode = false, quitting = false;

/* ---------------- small helpers ---------------- */

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
const plural = (n, one, many = one + 's') => `${n.toLocaleString()} ${n === 1 ? one : many}`;
const field = (form, name) => form.elements.namedItem(name);
const initial = name => ((String(name).match(/[\p{L}\p{N}]/u) || ['?'])[0]).toUpperCase();
const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });

function hue(str) {
  let h = 0;
  for (const ch of String(str)) h = (h * 31 + ch.codePointAt(0)) >>> 0;
  return h % 360;
}

function setHTML(el, html) {
  if (el && el._html !== html) {
    el._html = html;
    el.innerHTML = html;
  }
}

function ago(ts) {
  if (!ts) return '';
  const s = Date.now() / 1000 - ts;
  if (s < 90) return 'just now';
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  if (s < 2 * 86400) return 'yesterday';
  if (s < 30 * 86400) return `${Math.round(s / 86400)} days ago`;
  return new Date(ts * 1000).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
}

function fmtPlaytime(sec) {
  if (!sec) return '';
  if (sec < 3600) return `${Math.max(1, Math.round(sec / 60))} min`;
  const h = sec / 3600;
  return h < 10 ? `${(Math.round(h * 10) / 10).toLocaleString()} h` : `${Math.round(h).toLocaleString()} h`;
}

function fmtDur(sec) {
  const m = Math.floor((sec || 0) / 60);
  if (m < 1) return 'under a minute';
  const h = Math.floor(m / 60);
  return h ? `${h} h${m % 60 ? ` ${m % 60} min` : ''}` : `${m} min`;
}

function fmtWhen(ts) {
  if (!ts) return '';
  const d = new Date(ts * 1000);
  const time = d.toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' });
  const days = Math.round((new Date(new Date().toDateString()) - new Date(d.toDateString())) / 86400000);
  if (days === 0) return `Today, ${time}`;
  if (days === 1) return `Yesterday, ${time}`;
  return `${d.toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' })}, ${time}`;
}

const fmtDelay = s => (DELAYS.find(([v]) => v === s) || [s, `${s} seconds`])[1].replace('Right away', 'right');

const launcherOf = key => state.launchers.find(l => l.key === key) || { key, name: key, short: '?', color: '#888888', games: 0 };
const pillName = key => PILL[key] || launcherOf(key).name;
const gameById = id => state.byId.get(id);
const artUrl = (g, kind) => `/img/${kind}?id=${encodeURIComponent(g.id)}&t=${encodeURIComponent(TOKEN)}&v=${encodeURIComponent(g.art_v || '')}`;

function hexToTriple(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || '');
  if (!m) return '139, 108, 255';
  const n = parseInt(m[1], 16);
  return `${n >> 16}, ${(n >> 8) & 255}, ${n & 255}`;
}

/* ---------------- talking to Game Hub ---------------- */

async function api(path, body) {
  const init = { method: body === undefined ? 'GET' : 'POST', headers: { 'X-Hub-Token': TOKEN } };
  if (body !== undefined) {
    init.headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(path, init);
  } catch {
    if (!quitting) showGone();
    throw new Error('Game Hub is not running.');
  }
  let data = {};
  try { data = await res.json(); } catch { /* empty body */ }
  if (res.status === 403) showGone();
  if (!res.ok) throw new Error(data.error || `Something went wrong (${res.status}).`);
  return data;
}

async function act(path, body, okMessage) {
  try {
    const r = await api(path, body);
    if (okMessage) toast(okMessage, 'ok');
    return r;
  } catch (err) {
    sound('error');
    toast(err.message, 'error');
    return null;
  }
}

/* ---------------- sounds (off unless turned on in Settings) ---------------- */

let audio;
const TUNES = {
  move: [[1320, 0, 0.025, 0.018]],
  select: [[660, 0, 0.06, 0.045], [990, 0.05, 0.07, 0.04]],
  back: [[560, 0, 0.06, 0.04], [400, 0.05, 0.07, 0.035]],
  launch: [[523, 0, 0.09, 0.05], [659, 0.07, 0.09, 0.05], [784, 0.14, 0.18, 0.055]],
  fav: [[880, 0, 0.05, 0.04], [1175, 0.04, 0.09, 0.04]],
  error: [[196, 0, 0.18, 0.06]],
};
function sound(kind) {
  if (!state.settings.sounds || !TUNES[kind]) return;
  try {
    audio = audio || new AudioContext();
    if (audio.state === 'suspended') audio.resume();
    const t0 = audio.currentTime + 0.01;
    for (const [freq, at, dur, vol] of TUNES[kind]) {
      const osc = audio.createOscillator();
      const gain = audio.createGain();
      osc.type = kind === 'error' ? 'triangle' : 'sine';
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.0001, t0 + at);
      gain.gain.exponentialRampToValueAtTime(vol, t0 + at + 0.008);
      gain.gain.exponentialRampToValueAtTime(0.0001, t0 + at + dur);
      osc.connect(gain).connect(audio.destination);
      osc.start(t0 + at);
      osc.stop(t0 + at + dur + 0.03);
    }
  } catch { /* no sound device */ }
}

/* ---------------- toast / confirm / gone ---------------- */

let toastTimer;
function toast(message, kind = 'info', action = null) {
  const t = $('#toast');
  t.className = `toast ${kind}`;
  t.innerHTML = `<span>${esc(message)}</span>`;
  const hide = () => {
    t.classList.remove('show');
    setTimeout(() => { if (!t.classList.contains('show')) t.hidden = true; }, 220);
  };
  if (action) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = action.label;
    b.addEventListener('click', () => { hide(); action.fn(); });
    t.append(b);
  }
  t.hidden = false;
  requestAnimationFrame(() => t.classList.add('show'));
  clearTimeout(toastTimer);
  toastTimer = setTimeout(hide, action ? 7000 : kind === 'error' ? 6000 : 3200);
}

function confirmBox({ title, text, buttons }) {
  const d = $('#dlg-confirm');
  $('#confirm-title').textContent = title;
  $('#confirm-text').textContent = text;
  $('#confirm-actions').innerHTML = buttons.map(b =>
    `<button class="btn ${b.kind || 'ghost'}" value="${esc(b.value)}">${esc(b.label)}</button>`).join('');
  d.returnValue = '';
  d.showModal();
  $('#confirm-actions button:last-child').focus();
  return new Promise(resolve => d.addEventListener('close', () => resolve(d.returnValue), { once: true }));
}

function showGone(title, text) {
  const g = $('#gone');
  if (title) {
    $('h2', g).textContent = title;
    $('p', g).textContent = text || '';
  }
  g.hidden = false;
}

/* ---------------- loading data ---------------- */

async function loadLibrary({ rescan = false, quiet = false } = {}) {
  try {
    const d = rescan ? await api('/api/rescan', {}) : await api('/api/library');
    applyLibrary(d);
    return d;
  } catch (err) {
    if (!quiet) toast(err.message, 'error');
    return null;
  }
}

function applyLibrary(d) {
  state.games = d.games;
  state.byId = new Map(d.games.map(g => [g.id, g]));
  state.launchers = d.launchers;
  state.errors = d.errors || [];
  state.rev = d.rev;
  state.scanning = d.scanning;
  state.ready = d.ready;
  state.demo = d.demo;
  state.loaded = true;
  if (d.playing) {                 // the first paint already shows what's running
    state.running = d.running || {};
    state.playing = d.playing;
  }
  for (const k of cards.keys()) if (!state.byId.has(k.slice(2))) cards.delete(k);
  for (const k of rows.keys()) if (!state.byId.has(k)) rows.delete(k);
  $('#demo-badge').hidden = !d.demo;
  render();
}

async function loadSettings() {
  try {
    state.info = await api('/api/settings');
    state.settings = state.info.settings;
  } catch (err) {
    if (state.page === 'settings') toast(err.message, 'error');
  }
}

let pollTimer = 0;
function pollSoon(ms) {
  clearTimeout(pollTimer);
  pollTimer = setTimeout(refreshStatus, ms);
}

async function refreshStatus() {
  clearTimeout(pollTimer);
  if (document.hidden || quitting) return;     // starts again when the window is shown
  try {
    const s = await api('/api/status');
    const before = Object.keys(state.playing).sort().join();
    const wasReady = state.ready;
    state.running = s.running || {};
    state.playing = s.playing || {};
    state.scanning = s.scanning;
    state.ready = s.ready;
    const now = Date.now();
    for (const [id, t] of launching) if (state.playing[id] || now - t > 45000) launching.delete(id);
    if (s.rev !== state.rev || (s.ready && !wasReady)) {
      await loadLibrary({ quiet: true });       // new games, a finished session, a synced change, first scan done
    } else {
      if (before !== Object.keys(state.playing).sort().join() && state.page === 'games') renderGames();
      if (state.page === 'games') $('#scanning').hidden = !state.scanning;
      updateLive();
    }
  } catch { /* api() shows the "stopped" screen */ }
  pollSoon(launching.size || !state.ready || state.scanning ? 1000 : 4000);
}

/* ---------------- navigation (with real Back: Esc, mouse back button, controller B) ---------------- */

const scrollKey = () => state.page === 'games' ? `g:${state.view}` : state.page === 'detail' ? `d:${state.detailId}` : state.page;
const saveScroll = () => scrolls.set(scrollKey(), content.scrollTop);

function go(page, opts = {}, replace = false) {
  const nav = { page, view: opts.view ?? state.view, detailId: opts.detailId ?? null };
  if (!replace && page === state.page && nav.view === state.view && nav.detailId === state.detailId) {
    content.scrollTo({ top: 0, behavior: 'smooth' });
    return;
  }
  saveScroll();
  const idx = (history.state?.idx || 0) + (replace ? 0 : 1);
  history[replace ? 'replaceState' : 'pushState']({ ...nav, idx }, '');
  show(nav, true);
}

function show(nav, fresh) {
  closeMenu();
  const from = { page: state.page, id: state.detailId };
  state.page = ['games', 'detail', 'launchers', 'settings'].includes(nav.page) ? nav.page : 'games';
  state.view = nav.view || 'all';
  state.detailId = nav.detailId || null;
  render();
  if (state.page === 'settings') {
    renderSettings();
    loadSettings().then(() => { if (state.page === 'settings') renderSettings(); });
  }
  content.scrollTop = fresh ? 0 : (scrolls.get(scrollKey()) || 0);
  if (!fresh && state.page === 'games' && from.page === 'detail' && (padMode || kbdMode)) {
    const sel = `[data-id="${CSS.escape(from.id || '')}"]`;
    ($(`#grid .card${sel}`) || $(`#list-body tr${sel}`) || $(`#recent-row .card${sel}`))?.focus({ preventScroll: true });
  }
}

addEventListener('popstate', e => {
  saveScroll();
  show(e.state || { page: 'games', view: 'all' }, false);
});

function back() {
  if (state.page !== 'games') {
    sound('back');
    if ((history.state?.idx || 0) > 0) history.back();
    else go('games', { view: state.view }, true);
    return true;
  }
  if (state.search) {
    searchBox.value = '';
    applySearch();
    return true;
  }
  if (state.view !== 'all') {
    go('games', { view: 'all' });
    return true;
  }
  return false;
}

function openDetail(id) {
  if (!gameById(id)) return;
  sound('select');
  go('detail', { detailId: id });
  if (padMode || kbdMode) requestAnimationFrame(() => $('#view-detail .big-play')?.focus({ preventScroll: true }));
}

/* ---------------- rendering ---------------- */

function render() {
  const p = state.page;
  $('#view-games').hidden = p !== 'games';
  $('#view-detail').hidden = p !== 'detail';
  $('#view-launchers').hidden = p !== 'launchers';
  $('#view-settings').hidden = p !== 'settings';
  content.classList.toggle('on-detail', p === 'detail');
  if (p !== 'games') $('#loading').hidden = true;
  renderSidebar();
  if (p === 'games') renderGames();
  else if (p === 'detail') renderDetail();
  else if (p === 'launchers') renderLaunchers();
}

function renderSidebar() {
  const c = { all: 0, favorites: 0, recent: 0, hidden: 0 };
  const per = {};
  for (const g of state.games) {
    if (g.hidden) { c.hidden++; continue; }
    c.all++;
    if (g.favorite) c.favorites++;
    if (g.last_played) c.recent++;
    per[g.launcher] = (per[g.launcher] || 0) + 1;
  }
  const active = v => state.page === 'games' && state.view === v;
  const navBtn = (v, icon, label, num) =>
    `<button type="button" data-view="${esc(v)}"${active(v) ? ' class="active" aria-current="page"' : ''} title="${esc(label)}">${icon}<span class="label">${esc(label)}</span><span class="num">${num.toLocaleString()}</span></button>`;
  setHTML($('#nav-library'), [
    navBtn('all', I.grid, 'All games', c.all),
    navBtn('favorites', I.star, 'Favorites', c.favorites),
    navBtn('recent', I.clock, 'Recently played', c.recent),
    c.hidden || state.view === 'hidden' ? navBtn('hidden', I.eyeOff, 'Hidden', c.hidden) : '',
  ].join(''));
  const ls = state.launchers.filter(l => per[l.key]);
  setHTML($('#nav-launchers'), ls.length
    ? ls.map(l => navBtn(`launcher:${l.key}`, `<span class="dot" style="--c:${esc(l.color)}"></span>`,
      l.key === 'custom' ? 'Added by you' : l.name, per[l.key])).join('')
    : `<p class="none">${state.loaded ? 'None found yet' : ''}</p>`);

  const now = Object.entries(state.playing).map(([id, p]) => [gameById(id), p]).filter(([g]) => g);
  $('#now-playing').hidden = !now.length;
  setHTML($('#now-list'), now.map(([g, p]) =>
    `<button type="button" class="now-item" data-detail="${esc(g.id)}" title="${esc(g.name)}">` +
    `<span class="thumb" style="--h:${hue(g.name)}"><img data-role="thumb" alt="" draggable="false" src="${artUrl(g, 'cover')}"></span>` +
    `<span class="label"><b>${esc(g.name)}</b><span class="sub">${p.seconds >= 60 ? esc(fmtPlaytime(p.seconds)) : 'Just started'}</span></span>` +
    '<span class="live"></span></button>').join(''));

  $('#btn-manage').classList.toggle('active', state.page === 'launchers');
  $('#btn-settings').classList.toggle('active', state.page === 'settings');
  const running = state.launchers.filter(l => l.key !== 'custom' && l.installed && state.running[l.key]).length;
  const lc = $('#live-count');
  lc.hidden = !running;
  lc.textContent = running;
  $('#btn-manage').title = running ? `Launchers (${running} running)` : 'Launchers';
}

/* ---- the game list ---- */

function viewGames(view) {
  if (view === 'hidden') return state.games.filter(g => g.hidden);
  const shown = state.games.filter(g => !g.hidden);
  if (view === 'favorites') return shown.filter(g => g.favorite);
  if (view === 'recent') return shown.filter(g => g.last_played || state.playing[g.id]);
  if (view.startsWith('launcher:')) return shown.filter(g => g.launcher === view.slice(9));
  return shown;
}

function sortGames(list, how) {
  const byName = (a, b) => collator.compare(a.name, b.name);
  const order = Object.fromEntries(state.launchers.map((l, i) => [l.key, i]));
  const live = g => (state.playing[g.id] ? 1 : 0);
  const fns = {
    name: byName,
    recent: (a, b) => live(b) - live(a) || (b.last_played || 0) - (a.last_played || 0) || byName(a, b),
    playtime: (a, b) => b.playtime - a.playtime || byName(a, b),
    launcher: (a, b) => (order[a.launcher] ?? 99) - (order[b.launcher] ?? 99) || byName(a, b),
  };
  return [...list].sort(fns[how] || byName);
}

const sortNow = () => state.view === 'recent' ? 'recent' : state.sort;

function filteredGames() {
  let list = viewGames(state.view);
  const q = norm(state.search);
  if (q) {
    const words = q.split(' ');
    list = list.filter(g => {
      g._hay = g._hay || norm(`${g.name} ${g.original_name} ${launcherOf(g.launcher).name}`);
      return words.every(w => g._hay.includes(w));
    });
  }
  return sortGames(list, sortNow());
}

function subText(g) {
  if (sortNow() === 'playtime' && g.playtime) return fmtPlaytime(g.playtime);
  return g.last_played ? ago(g.last_played) : '';
}

function buildCard(g, shelf) {
  const l = launcherOf(g.launcher);
  const kind = shelf ? 'hero' : 'cover';
  const el = document.createElement('div');
  el.className = `card noart${shelf ? ' shelf' : ''}`;
  el.tabIndex = 0;
  el.dataset.id = g.id;
  el.setAttribute('role', 'listitem');
  el.setAttribute('aria-label', g.name);
  el.style.setProperty('--lc', l.color);
  el.style.setProperty('--h', hue(g.name));
  el.innerHTML =
    `<div class="fallback" data-short="${esc(initial(g.name))}"><span>${esc(g.name)}</span></div>` +
    `<div class="art"><div class="bg"></div><img data-role="${kind}" alt="" loading="lazy" decoding="async" draggable="false" src="${artUrl(g, kind)}"></div>` +
    '<div class="shade"></div>' +
    (shelf ? `<img class="logo-img" data-role="logo" alt="" loading="lazy" decoding="async" draggable="false" src="${artUrl(g, 'logo')}">` : '') +
    '<span class="state-badge"></span>' +
    `<div class="meta"><div class="name">${esc(g.name)}</div><div class="sub"><span class="pill"><i></i>${esc(pillName(g.launcher))}</span><span class="ago"></span></div></div>` +
    `<button type="button" class="play" data-act="play" tabindex="-1" title="Play" aria-label="Play ${esc(g.name)}">${I.play}</button>` +
    `<button type="button" class="icon-btn more" data-act="menu" tabindex="-1" title="More options" aria-label="More options for ${esc(g.name)}">${I.more}</button>` +
    `<button type="button" class="icon-btn fav" data-act="fav" tabindex="-1">${I.star}</button>`;
  return el;
}

function liveState(el, id) {
  const p = state.playing[id];
  const starting = !p && launching.has(id);
  el.classList.toggle('playing', !!p);
  el.classList.toggle('launching', starting);
  const badge = $('.state-badge', el);
  if (badge) badge.textContent = p ? (p.seconds >= 60 ? `Playing · ${fmtPlaytime(p.seconds)}` : 'Playing') : starting ? 'Starting…' : '';
}

function updateCard(el, g) {
  const fav = $('.fav', el);
  fav.classList.toggle('on', g.favorite);
  fav.title = g.favorite ? 'Remove from favorites' : 'Add to favorites';
  fav.setAttribute('aria-label', fav.title);
  fav.setAttribute('aria-pressed', String(g.favorite));
  $('.ago', el).textContent = subText(g);
  liveState(el, g.id);
}

function cardFor(g, shelf) {
  const key = (shelf ? 's|' : 'g|') + g.id;
  const sig = `${g.name}|${g.art_v}|${g.launcher}`;
  let c = cards.get(key);
  if (!c || c.sig !== sig) {
    c = { sig, el: buildCard(g, shelf) };
    cards.set(key, c);
  }
  updateCard(c.el, g);
  return c.el;
}

function buildRow(g) {
  const l = launcherOf(g.launcher);
  const tr = document.createElement('tr');
  tr.className = 'lrow';
  tr.tabIndex = 0;
  tr.dataset.id = g.id;
  tr.style.setProperty('--h', hue(g.name));
  tr.style.setProperty('--lc', l.color);
  tr.innerHTML =
    `<td class="c-art"><span class="thumb"><img data-role="thumb" alt="" loading="lazy" decoding="async" draggable="false" src="${artUrl(g, 'cover')}"></span></td>` +
    `<td class="t-name"><span class="n">${esc(g.name)}</span><span class="star" hidden>★</span><span class="now" hidden></span></td>` +
    `<td class="c-l"><span class="pill"><i></i>${esc(pillName(g.launcher))}</span></td>` +
    '<td class="c-n"></td><td class="c-d"></td>' +
    `<td class="c-act"><button type="button" class="row-play" data-act="play" tabindex="-1" title="Play" aria-label="Play ${esc(g.name)}">${I.play}</button></td>`;
  return tr;
}

function updateRow(tr, g) {
  $('.star', tr).hidden = !g.favorite;
  const p = state.playing[g.id];
  const starting = !p && launching.has(g.id);
  const now = $('.now', tr);
  now.hidden = !(p || starting);
  now.textContent = p ? 'Playing' : starting ? 'Starting…' : '';
  $('.c-n', tr).textContent = fmtPlaytime(g.playtime) || '—';
  $('.c-d', tr).textContent = g.last_played ? ago(g.last_played) : 'Never';
}

function rowFor(g) {
  const sig = `${g.name}|${g.art_v}|${g.launcher}`;
  let r = rows.get(g.id);
  if (!r || r.sig !== sig) {
    r = { sig, el: buildRow(g) };
    rows.set(g.id, r);
  }
  updateRow(r.el, g);
  return r.el;
}

/* Put exactly these nodes in this order, touching only what moved (keeps focus and loaded pictures). */
function syncChildren(parent, nodes) {
  nodes.forEach((n, i) => {
    const cur = parent.children[i];
    if (cur !== n) parent.insertBefore(n, cur || null);
  });
  while (parent.children.length > nodes.length) parent.lastElementChild.remove();
}

function renderShelf() {
  let pick = [];
  if (state.view === 'all' && !state.search && state.layout === 'grid') {
    const live = g => (state.playing[g.id] ? 1 : 0);
    const recent = state.games.filter(g => !g.hidden && (g.last_played || state.playing[g.id]))
      .sort((a, b) => live(b) - live(a) || (b.last_played || 0) - (a.last_played || 0));
    const width = (content.clientWidth || 1100) - 56;
    pick = recent.slice(0, Math.max(2, Math.min(6, Math.floor((width + 16) / 276))));
  }
  $('#recent').hidden = !pick.length;
  syncChildren($('#recent-row'), pick.map(g => cardFor(g, true)));
}

function renderGames() {
  const list = filteredGames();
  const v = state.view;
  $('#view-title').textContent = v.startsWith('launcher:')
    ? (v === 'launcher:custom' ? 'Added by you' : launcherOf(v.slice(9)).name) : VIEW_TITLES[v] || 'All games';
  const counted = state.loaded && (state.ready || state.games.length);
  $('#view-count').textContent = !counted ? '' : state.search ? plural(list.length, 'match', 'matches') : plural(list.length, 'game');
  $('#scanning').hidden = !state.scanning;
  renderShelf();
  const grid = $('#grid');
  const wrap = $('#list-wrap');
  grid.hidden = state.layout !== 'grid' || !list.length;
  wrap.hidden = state.layout !== 'list' || !list.length;
  if (state.layout === 'grid') {
    syncChildren(grid, list.map(g => cardFor(g, false)));
  } else {
    syncChildren($('#list-body'), list.map(rowFor));
    for (const b of $$('#list th [data-sort]')) b.classList.toggle('on', b.dataset.sort === sortNow());
  }
  renderEmpty(list);
  if (state.loaded) $('#loading').hidden = state.ready || state.games.length > 0;
}

function renderEmpty(list) {
  const e = $('#empty');
  if (list.length || !state.loaded || (!state.ready && !state.games.length)) {
    e.hidden = true;
    return;
  }
  let html;
  if (state.search) {
    html = `<h2>No games match “${esc(state.search)}”</h2><p>Check the spelling, or add the game yourself if Game Hub didn't find it.</p>` +
      '<div class="btns"><button type="button" class="btn" data-empty="clear">Clear search</button><button type="button" class="btn primary" data-empty="add">Add game</button></div>';
  } else if (!state.games.length) {
    html = '<h2>No games found yet</h2><p>Game Hub looks in Steam, Epic, GOG, EA, Ubisoft, Battle.net, Riot, Rockstar, Amazon and Xbox. Install a game there, or add any game yourself.</p>' +
      '<div class="btns"><button type="button" class="btn" data-empty="rescan">Look again</button><button type="button" class="btn primary" data-empty="add">Add game</button></div>';
  } else if (state.view === 'favorites') {
    html = '<h2>No favorites yet</h2><p>Click the star on a game to keep it here.</p>';
  } else if (state.view === 'recent') {
    html = "<h2>Nothing played yet</h2><p>Games you play show up here, even ones you start from somewhere else while Game Hub is running.</p>";
  } else if (state.view === 'hidden') {
    html = "<h2>No hidden games</h2><p>Hide tools, test servers and things you never play from a game's ⋯ menu.</p>";
  } else {
    html = '<h2>No games here</h2><p>Nothing from this launcher right now.</p>';
  }
  setHTML(e, html);
  e.hidden = false;
}

/* Playing / starting badges, sidebar, launcher states: cheap, runs after every status check. */
function updateLive() {
  for (const el of $$('#grid .card, #recent-row .card')) liveState(el, el.dataset.id);
  for (const tr of $$('#list-body tr.lrow')) {
    const g = gameById(tr.dataset.id);
    if (g) updateRow(tr, g);
  }
  renderSidebar();
  if (state.page === 'launchers') renderLaunchers();
  if (state.page === 'detail') updateDetailLive();
}

/* ---- pictures: one place decides what to show when a picture loads or is missing ---- */

function imgLoaded(img) {
  const role = img.dataset.role;
  const card = img.closest('.card');
  if (role === 'cover' || role === 'hero') {
    const art = img.parentElement;
    const shelf = role === 'hero';
    const wide = img.naturalWidth > img.naturalHeight * 1.1;
    const odd = shelf ? !wide : wide;       // a tall picture in a wide slot, or the other way round
    art.classList.toggle(shelf ? 'tall' : 'wide', odd);
    $('.bg', art).style.backgroundImage = odd ? `url("${img.src}")` : '';
    card?.classList.replace('noart', 'hasart');
  } else if (role === 'logo') {
    card?.classList.add('haslogo');
  } else if (role === 'dlogo') {
    img.hidden = false;
    img.parentElement.querySelector('.hero-title')?.classList.add('sr-only');
  }
  img.classList.add('ok');
}

function imgFailed(img) {
  const role = img.dataset.role;
  if (role === 'hero' && !img.dataset.fell) {      // no background picture: use the cover instead
    const g = gameById(img.closest('.card')?.dataset.id);
    if (g) {
      img.dataset.fell = '1';
      img.src = artUrl(g, 'cover');
      return;
    }
  }
  if (role === 'dhero') {
    const g = gameById(state.detailId);
    const blur = img.parentElement.querySelector('.hero-blur');
    if (g && blur) blur.src = artUrl(g, 'cover');
  }
  img.hidden = true;
}

document.addEventListener('load', e => { if (e.target.tagName === 'IMG' && e.target.dataset.role) imgLoaded(e.target); }, true);
document.addEventListener('error', e => { if (e.target.tagName === 'IMG' && e.target.dataset.role) imgFailed(e.target); }, true);

/* The game page takes its color from the cover. */
function rgbToHsl(r, g, b) {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  const l = (max + min) / 2;
  if (max === min) return [0, 0, l];
  const d = max - min;
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
  const h = max === r ? (g - b) / d + (g < b ? 6 : 0) : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h / 6, s, l];
}

function hslToRgb(h, s, l) {
  const f = n => {
    const k = (n + h * 12) % 12;
    const a = s * Math.min(l, 1 - l);
    return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1))));
  };
  return [f(0), f(8), f(4)];
}

function extractTint(g) {
  const key = `${g.id}|${g.art_v}`;
  if (tints.has(key)) return;
  tints.set(key, null);
  const img = new Image();
  img.decoding = 'async';
  img.onload = () => {
    try {
      const c = document.createElement('canvas');
      c.width = c.height = 24;
      const x = c.getContext('2d', { willReadFrequently: true });
      x.drawImage(img, 0, 0, 24, 24);
      const px = x.getImageData(0, 0, 24, 24).data;
      let r = 0, gr = 0, b = 0, sum = 0;
      for (let i = 0; i < px.length; i += 4) {
        const max = Math.max(px[i], px[i + 1], px[i + 2]), min = Math.min(px[i], px[i + 1], px[i + 2]);
        const sat = max ? (max - min) / max : 0;
        const lum = (max + min) / 510;
        const w = sat * sat * (1 - Math.abs(lum - 0.5) * 1.6) + 0.002;   // vivid, mid-bright pixels count most
        r += px[i] * w; gr += px[i + 1] * w; b += px[i + 2] * w; sum += w;
      }
      const [h, s, l] = rgbToHsl(r / sum, gr / sum, b / sum);
      if (s < 0.12) return;                       // a gray cover: keep the launcher's color
      const rgb = hslToRgb(h, Math.min(0.85, Math.max(0.45, s)), Math.min(0.52, Math.max(0.4, l))).join(', ');
      tints.set(key, rgb);
      if (state.page === 'detail' && state.detailId === g.id) $('#view-detail').style.setProperty('--tint', rgb);
    } catch { /* no canvas */ }
  };
  img.src = artUrl(g, 'cover');
}

/* ---- the game page ---- */

const stat = (label, value, cls = '') => `<div class="stat ${cls}"><span>${esc(label)}</span><b>${esc(value)}</b></div>`;

function renderDetail() {
  const sec = $('#view-detail');
  const g = gameById(state.detailId);
  if (!g) {
    sec.dataset.sig = '';
    sec.innerHTML = '<div class="empty"><h2>This game isn\'t in your library anymore</h2><p>It may have been uninstalled.</p>' +
      '<div class="btns"><button type="button" class="btn" data-act="back">Back to your games</button></div></div>';
    return;
  }
  const sig = [g.id, g.name, g.art_v, g.launcher, g.profiles.map(p => p.id + p.name).join(',')].join('|');
  if (sec.dataset.sig !== sig) {
    sec.dataset.sig = sig;
    buildDetail(sec, g);
  }
  updateDetailLive();
  const want = `${g.id}|${state.rev}`;
  if (state.detailKey !== want) {
    state.detailKey = want;
    loadDetailExtra(g.id);
  } else {
    renderDetailExtra();
  }
}

function buildDetail(sec, g) {
  const l = launcherOf(g.launcher);
  sec.style.setProperty('--tint', tints.get(`${g.id}|${g.art_v}`) || hexToTriple(l.color));
  const play = `<button type="button" class="big-play" data-act="play">${I.play}<span>Play</span></button>`;
  sec.innerHTML = `
    <div class="hero" style="--h:${hue(g.name)}">
      <div class="fallback" data-short="${esc(initial(g.name))}"></div>
      <img class="hero-blur" data-role="dblur" alt="">
      <img class="hero-img" data-role="dhero" alt="" src="${artUrl(g, 'hero')}">
      <button type="button" class="back" data-act="back">${I.back}<span>Back</span></button>
      <div class="hero-body">
        <img class="hero-logo" data-role="dlogo" alt="${esc(g.name)}" src="${artUrl(g, 'logo')}" hidden>
        <h1 class="hero-title">${esc(g.name)}</h1>
        <div class="hero-actions">
          ${g.profiles.length ? `<div class="split">${play}<button type="button" class="big-more" data-act="profiles" title="Choose how to start it" aria-label="Launch profiles">${I.chev}</button></div>` : play}
          <button type="button" class="round fav" data-act="fav">${I.star}</button>
          <button type="button" class="round" data-act="edit" title="Edit name, artwork and launch options" aria-label="Edit">${I.pencil}</button>
          <button type="button" class="round" data-act="menu" title="More" aria-label="More options">${I.more}</button>
        </div>
      </div>
    </div>
    <div class="detail-body">
      <div class="stats" id="d-stats"></div>
      <div class="cols">
        <section><h2 class="sub-h">Recent sessions</h2><ul class="sessions" id="d-sessions"><li class="muted">Loading…</li></ul></section>
        <section><h2 class="sub-h">Details</h2><dl class="facts" id="d-facts"></dl></section>
      </div>
    </div>`;
  extractTint(g);
}

function updateDetailLive() {
  const sec = $('#view-detail');
  const g = gameById(state.detailId);
  if (!g || state.page !== 'detail') return;
  const p = state.playing[g.id];
  const starting = !p && launching.has(g.id);
  const btn = $('.big-play', sec);
  if (btn) {
    btn.classList.toggle('playing', !!p);
    btn.classList.toggle('launching', starting);
    $('span', btn).textContent = p ? (p.seconds >= 60 ? `Playing · ${fmtPlaytime(p.seconds)}` : 'Playing') : starting ? 'Starting…' : 'Play';
  }
  const fav = $('.round.fav', sec);
  if (fav) {
    fav.classList.toggle('on', g.favorite);
    fav.title = g.favorite ? 'Remove from favorites' : 'Add to favorites';
    fav.setAttribute('aria-label', fav.title);
    fav.setAttribute('aria-pressed', String(g.favorite));
  }
  const total = g.playtime + (p ? p.seconds : 0);
  setHTML($('#d-stats'), [
    stat('Playtime', total ? fmtPlaytime(total) : 'None yet', p ? 'now' : ''),
    stat('Last played', p ? 'Playing now' : g.last_played ? ago(g.last_played) : 'Never', p ? 'now' : ''),
    stat('Sessions', (g.sessions || 0).toLocaleString()),
    stat('Launcher', launcherOf(g.launcher).name),
  ].join(''));
}

async function loadDetailExtra(id) {
  try {
    const d = await api(`/api/game?id=${encodeURIComponent(id)}`);
    if (state.detailId !== id) return;
    state.detail = d;
    renderDetailExtra();
  } catch (err) {
    if (state.detailId === id) {
      state.detail = null;
      renderDetailExtra(err.message);
    }
  }
}

function renderDetailExtra(error) {
  const g = gameById(state.detailId);
  const d = state.detail;
  const ul = $('#d-sessions');
  const dl = $('#d-facts');
  if (!g || !ul || !dl) return;
  if (!d || d.id !== g.id) {
    setHTML(ul, `<li class="muted">${esc(error || 'Loading…')}</li>`);
    return;
  }
  const hist = d.history || [];
  setHTML(ul, hist.length
    ? hist.slice(0, 6).map(h => `<li><span>${esc(fmtWhen(h.start))}</span><span>${esc(fmtDur(h.seconds))}</span></li>`).join('')
    : '<li class="muted">No sessions yet. Game Hub counts the time while a game runs, even if you start it somewhere else.</li>');
  const facts = [
    ['Starts with', `<code>${esc(d.launch_desc)}</code>`],
    d.profiles.length ? ['Profiles', d.profiles.map(p => esc(p.name)).join(', ')] : null,
    ['Folder', d.install_dir ? `<code>${esc(d.install_dir)}</code>${d.folder_exists ? ' <button type="button" class="link" data-act="folder">Open</button>' : ''}` : '<span class="muted">Unknown</span>'],
    d.found_in ? ['Found in', /[\\/]/.test(d.found_in) ? `<code>${esc(d.found_in)}</code>` : esc(d.found_in)] : null,
    d.steam_appid ? ['Steam app', esc(d.steam_appid)] : null,
    ['Something off?', '<button type="button" class="link" data-act="inspect">Inspect this game</button>'],
  ].filter(Boolean);
  setHTML(dl, facts.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join(''));
}

/* ---- launchers page ---- */

function launcherTile(l) {
  const on = !!state.running[l.key];
  const busy = launcherBusy.has(l.key) ? ' disabled' : '';
  const meta = l.installed ? `<span class="status${on ? ' on' : ''}">${on ? 'Running' : 'Not running'}</span>` : '<span>Not installed</span>';
  const games = l.games ? `<button type="button" class="link" data-view-launcher="${esc(l.key)}">${plural(l.games, 'game')}</button>` : '';
  const actions = l.installed
    ? `<div class="lactions"><button type="button" class="btn sm" data-lact="open" data-key="${esc(l.key)}"${busy}>Open</button>` +
      (on ? `<button type="button" class="btn sm danger" data-lact="close" data-key="${esc(l.key)}"${busy}>Close</button>` : '') + '</div>'
    : '';
  return `<div class="ltile${l.installed ? '' : ' missing'}" style="--lc:${esc(l.color)}"><div class="badge">${esc(l.short)}</div>` +
    `<div class="linfo"><div class="lname">${esc(l.name)}</div><div class="lmeta">${meta}${games}</div></div>${actions}</div>`;
}

function renderLaunchers() {
  const ls = state.launchers.filter(l => l.key !== 'custom');
  const inst = ls.filter(l => l.installed);
  const missing = ls.filter(l => !l.installed);
  const n = inst.filter(l => state.running[l.key]).length;
  $('#launch-count').textContent = `${inst.length} installed · ${n} running`;
  $('#btn-close-all').disabled = !n;
  setHTML($('#lgrid'), inst.map(launcherTile).join('') || '<p class="muted">No launchers found on this PC.</p>');
  $('#missing-wrap').hidden = !missing.length;
  setHTML($('#lgrid-missing'), missing.map(launcherTile).join(''));
  const s = state.settings;
  const auto = s.auto_close
    ? ` After you stop playing, launchers Game Hub opened for that game close ${s.auto_close_delay ? `${esc(fmtDelay(s.auto_close_delay))} later` : 'right away'}.`
    : '';
  setHTML($('#launchers-hint'), `Open or close any launcher from here. Closing a launcher can also close a game you started from it.${auto} ` +
    `<button type="button" class="link" data-goto="settings">${s.auto_close ? 'Change' : 'Close them automatically after playing'}</button>`);
  const errs = state.errors;
  $('#scan-errors').hidden = !errs.length;
  setHTML($('#scan-errors'), errs.length ? `<b>Some launchers couldn't be read</b>${errs.map(e => `<div>${esc(e)}</div>`).join('')}` : '');
}

async function launcherAction(key, what) {
  const l = launcherOf(key);
  launcherBusy.add(key);
  renderLaunchers();
  const r = await act(what === 'open' ? '/api/launcher/open' : '/api/launcher/close', { key });
  if (r) toast(state.demo ? `Demo mode: ${l.name} isn't really ${what === 'open' ? 'opened' : 'closed'}` : `${what === 'open' ? 'Opening' : 'Closing'} ${l.name}…`, 'ok');
  setTimeout(() => {
    launcherBusy.delete(key);
    refreshStatus();
  }, 1500);
}

/* ---- settings page ---- */

const toggleRow = (key, on, title, sub = '', cls = '', disabled = false) =>
  `<label class="srow ${cls}"><div class="stext"><b>${title}</b>${sub ? `<small>${sub}</small>` : ''}</div>` +
  `<div class="ctl"><span class="switch"><input type="checkbox" data-set="${key}"${on ? ' checked' : ''}${disabled ? ' disabled' : ''}><span></span></span></div></label>`;
const ctlRow = (title, sub, ctl, cls = '') =>
  `<div class="srow ${cls}"><div class="stext"><b>${title}</b>${sub ? `<small>${sub}</small>` : ''}</div><div class="ctl">${ctl}</div></div>`;

function renderSettings() {
  const sec = $('#view-settings');
  const info = state.info;
  if (!info) {
    setHTML(sec, '<div class="view-head"><h1>Settings</h1></div><div class="spinner"></div>');
    return;
  }
  const s = info.settings;
  const d = info.diagnostics;
  const tray = info.tray;
  const trayBroken = info.windows && !tray.running;

  const general = [
    toggleRow('close_to_tray', s.close_to_tray, 'Keep Game Hub in the tray',
      'Closing the window leaves it running by the clock, so it opens instantly and keeps counting playtime.' +
      (trayBroken ? ` <span class="bad-t">The tray icon isn't working: ${esc(tray.error || 'unknown problem')}</span>` : ''), 'win-only'),
    toggleRow('autostart', info.autostart, 'Start with Windows', 'Starts quietly in the tray when you sign in.', 'win-only'),
    toggleRow('hotkey', s.hotkey, 'Open with Ctrl+Alt+G', 'From anywhere, even from inside a game.' +
      (s.hotkey && tray.running && !tray.hotkey ? ' <span class="bad-t">Another app is using this shortcut.</span>' : ''), 'win-only'),
    toggleRow('track_playtime', s.track_playtime, 'Count playtime',
      'Notices when a game is running, even one you started somewhere else. It only looks at the list of running programs.'),
  ].join('');

  const delays = DELAYS.some(([v]) => v === s.auto_close_delay) ? DELAYS : [...DELAYS, [s.auto_close_delay, `${s.auto_close_delay} seconds`]];
  const lchips = state.launchers.filter(l => l.key !== 'custom' && l.installed).map(l =>
    `<label class="chip" style="--lc:${esc(l.color)}"><input type="checkbox" data-close-launcher="${esc(l.key)}"${(s.auto_close_launchers || []).includes(l.key) ? ' checked' : ''}${s.auto_close ? '' : ' disabled'}><i></i>${esc(l.name)}</label>`).join('');
  const launchers = [
    toggleRow('auto_close', s.auto_close, 'Close launchers after playing',
      'Only a launcher that Game Hub opened for that game, and only when nothing else is playing.'),
    ctlRow('Wait before closing', 'Gives the launcher time to sync your saves to the cloud.',
      `<select data-set="auto_close_delay"${s.auto_close ? '' : ' disabled'}>${delays.map(([v, label]) => `<option value="${v}"${v === s.auto_close_delay ? ' selected' : ''}>${esc(label)}</option>`).join('')}</select>`),
    lchips ? ctlRow('Which launchers', '', `<div class="chips">${lchips}</div>`, 'col') : '',
  ].join('');

  const keyTag = { unknown: '<span class="tag">Saved</span>', ok: '<span class="tag ok">Working</span>', bad: '<span class="tag bad">Key rejected</span>' }[info.sgdb_status] || '';
  const artwork = [
    ctlRow(`SteamGridDB key ${keyTag}`,
      "Free. Gets covers, backgrounds and logos that Steam doesn't have: Epic, EA, Ubisoft, Battle.net, Riot, Xbox and your own games. " +
      '<button type="button" class="link" data-sact="sgdb-site">Get a key (steamgriddb.com → Preferences → API)</button>',
      `<input type="password" id="sgdb-key" autocomplete="off" spellcheck="false" placeholder="${s.sgdb_key_set ? esc(s.sgdb_key_hint || 'Key saved') : 'Paste your API key'}" aria-label="SteamGridDB API key">` +
      '<button type="button" class="btn sm" data-sact="sgdb-save">Save</button>' +
      (s.sgdb_key_set ? '<button type="button" class="btn sm ghost" data-sact="sgdb-clear">Remove</button>' : '')),
    ctlRow('Missing pictures', 'Look again for games that have no cover yet.', '<button type="button" class="btn sm" data-sact="art-refresh">Look again</button>'),
  ].join('');

  const themes = THEMES.map(([id, label, bg, panel]) =>
    `<button type="button" class="theme-opt${s.theme === id ? ' on' : ''}" data-theme-opt="${id}" aria-pressed="${s.theme === id}"><span class="sw" style="background:linear-gradient(135deg, ${bg} 0 58%, ${panel} 58% 100%)"></span>${esc(label)}</button>`).join('');
  const accent = s.accent || '';
  const swatches = ACCENTS.map(([c, label]) =>
    `<button type="button" class="swatch${accent === c ? ' on' : ''}" data-accent="${c}" style="--c:${c || '#8b6cff'}" title="${label}" aria-label="${label}" aria-pressed="${accent === c}"></button>`).join('') +
    `<input type="color" data-accent-custom value="${esc(accent || '#8b6cff')}" title="Any color" aria-label="Pick any color">`;
  const appearance = [
    ctlRow('Theme', '', `<div class="themes">${themes}</div>`),
    ctlRow('Accent color', '', `<div class="swatches">${swatches}</div>`),
    toggleRow('sounds', s.sounds, 'Sounds', 'Soft clicks when you move around with a controller and start a game.'),
  ].join('');

  const scriptRow = (key, title) => ctlRow(title, '',
    `<input type="text" data-set="${key}" value="${esc(s[key] || '')}" placeholder="e.g. C:\\Tools\\${key === 'script_before' ? 'hdr-on' : 'hdr-off'}.bat" spellcheck="false" aria-label="${esc(title)}">` +
    `<button type="button" class="btn sm win-only" data-browse-set="${key}">Browse…</button>`, 'col');

  const custom = d.data_dir !== d.default_data_dir;
  const data = [
    ctlRow('Saved in', `<code>${esc(d.data_dir)}</code>`,
      '<button type="button" class="btn sm win-only" data-sact="data-browse">Change…</button><button type="button" class="btn sm" data-sact="data-open">Open</button>'),
    ctlRow('Move it', 'Type a folder, for example in OneDrive. If a library is already there, you choose which one to keep.',
      '<input type="text" id="data-path" spellcheck="false" placeholder="C:\\Users\\you\\OneDrive\\Game Hub" aria-label="New folder"><button type="button" class="btn sm" data-sact="data-move">Move</button>', 'col'),
    custom ? ctlRow('Default folder', `<code>${esc(d.default_data_dir)}</code>`, '<button type="button" class="btn sm" data-sact="data-default">Move back</button>') : '',
    ctlRow('Backups', d.backups.length
      ? `One copy of your library per day, the last ${plural(d.backups.length, 'day')} kept (newest: ${esc(d.backups[0])}).`
      : 'A copy of your library is saved once a day in the backups folder.', ''),
  ].join('');

  const diag = Object.values(d.launchers || {}).map(v =>
    `<tr><td>${esc(v.name)}</td><td>${v.installed ? '<span class="ok-t">Found</span>' : '<span class="muted">Not installed</span>'}</td>` +
    `<td>${v.games}</td><td>${v.scan_seconds != null ? `${Number(v.scan_seconds).toFixed(2)} s` : '—'}</td>` +
    `<td>${v.error ? `<span class="bad-t">${esc(v.error)}</span>` : v.program ? `<code>${esc(v.program)}</code>` : ''}</td></tr>`).join('');
  const about = [
    ctlRow('Game Hub', `Version ${esc(d.version)}${d.frozen ? '' : ` · Python ${esc(d.python)}`}${d.demo ? ' · demo library' : ''}`,
      '<button type="button" class="btn sm" data-sact="open-log">Open log</button><button type="button" class="btn sm" data-sact="open-cache">Open cache</button>'),
    ctlRow('Last scan', d.scanned_at ? `${esc(ago(d.scanned_at))}${d.from_cache ? ' (from the saved list)' : ''}` : 'Not yet',
      '<button type="button" class="btn sm" data-sact="rescan">Rescan now</button>'),
    diag ? `<div class="srow col"><table class="diag"><thead><tr><th>Launcher</th><th>Status</th><th>Games</th><th>Scan</th><th>Program</th></tr></thead><tbody>${diag}</tbody></table></div>` : '',
    ctlRow('Quit Game Hub', "Playtime isn't counted until you open it again.", '<button type="button" class="btn sm danger" data-sact="quit">Quit</button>'),
  ].join('');

  const html = `<div class="view-head"><h1>Settings</h1></div>
    <section class="sgroup"><h2>General</h2>${general}</section>
    <section class="sgroup"><h2>Launchers</h2>${launchers}</section>
    <section class="sgroup"><h2>Artwork</h2>${artwork}</section>
    <section class="sgroup"><h2>Appearance</h2>${appearance}</section>
    <section class="sgroup"><h2>Scripts</h2><p class="muted">Run a program or .bat file around every game: switch HDR on, close a chat app, start a recorder. Each game can also have its own (Edit → Advanced). Your script gets GAME_NAME, GAME_ID, LAUNCHER, INSTALL_DIR, PROFILE and SESSION_SECONDS.</p>
      ${scriptRow('script_before', 'Before any game starts')}${scriptRow('script_after', 'After you stop playing')}</section>
    <section class="sgroup"><h2>Your data</h2><p class="muted">Favorites, playtime, edits and settings. Put this folder in OneDrive or Dropbox to have the same library on every PC.</p>${data}</section>
    <section class="sgroup"><h2>About</h2>${about}</section>`;
  keepFocus(sec, () => setHTML(sec, html));
}

function keepFocus(container, fn) {
  const a = document.activeElement;
  let sel = null;
  if (a && a !== document.body && container.contains(a)) {
    for (const attr of ['data-set', 'data-sact', 'data-theme-opt', 'data-accent', 'data-close-launcher', 'data-browse-set', 'id']) {
      if (a.hasAttribute(attr)) {
        sel = `[${attr}="${CSS.escape(a.getAttribute(attr))}"]`;
        break;
      }
    }
  }
  fn();
  if (sel) container.querySelector(sel)?.focus({ preventScroll: true });
}

function applyAppearance() {
  const s = state.settings;
  root.dataset.theme = s.theme || 'midnight';
  if (s.accent) root.style.setProperty('--accent', s.accent);
  else root.style.removeProperty('--accent');
}

async function saveSettings(changes, extra = {}, okMessage = '') {
  let ok = false;
  try {
    state.info = await api('/api/settings', { settings: changes, ...extra });
    state.settings = state.info.settings;
    ok = true;
    if (okMessage) toast(okMessage, 'ok');
  } catch (err) {
    sound('error');
    toast(err.message, 'error');
  }
  applyAppearance();
  if (state.page === 'settings') renderSettings();
  if (state.page === 'launchers') renderLaunchers();
  return ok;
}

async function changeDataDir(path) {
  try {
    let r = await api('/api/data-dir', { path, mode: '' });
    if (r.needs_choice) {
      const choice = await confirmBox({
        title: 'That folder already has a Game Hub library',
        text: `${r.path} already has favorites, playtime and edits, maybe from another PC. Use that library here, or replace it with this PC's?`,
        buttons: [{ label: 'Cancel', value: '' }, { label: "Replace with this PC's", value: 'replace', kind: 'danger' },
          { label: 'Use that library', value: 'use', kind: 'primary' }],
      });
      if (!choice) return;
      r = await api('/api/data-dir', { path: r.path, mode: choice });
    }
    toast(`Game Hub now saves your library in ${r.data_dir}`, 'ok');
    await Promise.all([loadLibrary({ quiet: true }), loadSettings()]);
    applyAppearance();
    if (state.page === 'settings') renderSettings();
  } catch (err) {
    sound('error');
    toast(err.message, 'error');
  }
}

/* ---------------- actions on games ---------------- */

async function play(g, profile = null) {
  if (!g) return;
  if (state.playing[g.id]) {
    toast(`${g.name} is already running.`);
    return;
  }
  const t = launching.get(g.id);
  if (t && Date.now() - t < 5000) return;          // a double click starts it once
  launching.set(g.id, Date.now());
  sound('launch');
  updateLive();
  try {
    const r = await api('/api/launch', { id: g.id, profile });
    g.last_played = r.last_played;
    g.plays = r.plays;
    const pname = profile ? (g.profiles.find(p => p.id === profile) || {}).name : '';
    toast(r.demo ? `Demo mode: ${g.name} isn't really started` : `Starting ${g.name}${pname ? ` (${pname})` : ''}…`, 'ok');
    if (r.script_failed && r.script_failed.length) toast(`Your "before" script didn't finish cleanly: ${r.script_failed[0]}`, 'error');
    pollSoon(1000);
  } catch (err) {
    launching.delete(g.id);
    updateLive();
    sound('error');
    toast(err.message, 'error');
  }
}

async function toggleFav(g) {
  const value = !g.favorite;
  g.favorite = value;
  sound('fav');
  render();
  try {
    await api('/api/favorite', { id: g.id, value });
  } catch (err) {
    g.favorite = !value;
    render();
    toast(err.message, 'error');
  }
}

async function toggleHide(g) {
  const value = !g.hidden;
  try {
    await api('/api/hide', { id: g.id, value });
    g.hidden = value;
    render();
    toast(value ? `${g.name} is hidden` : `${g.name} is back in your library`, 'ok', value ? { label: 'Undo', fn: () => toggleHide(g) } : null);
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function removeCustom(g) {
  const ok = await confirmBox({
    title: `Remove ${g.name}?`,
    text: 'This only removes it from Game Hub, with its playtime and edits. The game itself stays on your PC.',
    buttons: [{ label: 'Cancel', value: '' }, { label: 'Remove', value: 'ok', kind: 'danger' }],
  });
  if (!ok) return;
  if (await act('/api/custom/remove', { id: g.id })) {
    state.games = state.games.filter(x => x.id !== g.id);
    state.byId.delete(g.id);
    state.launchers = state.launchers.map(l => l.key === 'custom' ? { ...l, games: Math.max(0, l.games - 1) } : l);
    if (state.page === 'detail' && state.detailId === g.id) back();
    else render();
    toast(`Removed ${g.name}`, 'ok');
  }
}

async function refreshArt(g) {
  if (await act('/api/art/refresh', { id: g.id }, `Looking for new pictures for ${g.name}…`)) {
    tints.clear();
    await loadLibrary({ quiet: true });
  }
}

function surprise() {
  const list = filteredGames().filter(g => !state.playing[g.id]);
  const pool = list.length ? list : viewGames('all');
  if (!pool.length) return;
  const g = pool[Math.floor(Math.random() * pool.length)];
  openDetail(g.id);
  toast(`How about ${g.name}?`);
}

/* ---------------- menu ---------------- */

let menuFor = null, menuKind = '', menuAnchor = null;

function openMenu(g, anchor, x, y, kind = 'full') {
  const m = $('#menu');
  menuFor = g.id;
  menuKind = kind;
  menuAnchor = anchor || document.activeElement;
  const mi = (act, icon, label, extra = '') =>
    `<button type="button" role="menuitem" data-mact="${act}"${extra}>${icon}<span>${esc(label)}</span></button>`;
  const profiles = g.profiles.map(p => mi('profile', I.sliders, p.name, ` data-pid="${esc(p.id)}"`)).join('');
  let html;
  if (kind === 'profiles') {
    html = mi('play', I.playO, 'Play normally') + (profiles ? `<div class="mh">Launch profiles</div>${profiles}` : '');
  } else {
    html = mi('play', I.playO, state.playing[g.id] ? 'Playing now' : 'Play') +
      (profiles ? `<div class="mh">Play with</div>${profiles}` : '') + '<hr>' +
      (state.page === 'detail' && state.detailId === g.id ? '' : mi('details', I.info, 'Details')) +
      mi('fav', I.star, g.favorite ? 'Remove from favorites' : 'Add to favorites') +
      mi('edit', I.pencil, 'Edit…') +
      (g.install_dir ? mi('folder', I.folder, 'Open folder') : '') +
      mi('inspect', I.doc, 'Inspect…') +
      mi('art', I.image, 'Refresh artwork') + '<hr>' +
      mi('hide', g.hidden ? I.eye : I.eyeOff, g.hidden ? 'Show in library' : 'Hide from library') +
      (g.custom ? mi('remove', I.trash, 'Remove from Game Hub', ' class="danger"') : '');
  }
  m.innerHTML = html;
  m.hidden = false;
  const r = anchor && (x === undefined || x === null) ? anchor.getBoundingClientRect() : { left: x, right: x, top: y, bottom: y };
  const mw = m.offsetWidth, mh = m.offsetHeight;
  let left = r.left;
  let top = r.bottom + (anchor ? 6 : 0);
  if (left + mw > innerWidth - 8) left = Math.max(8, r.right - mw);
  if (top + mh > innerHeight - 8) top = Math.max(8, r.top - mh - (anchor ? 6 : 0));
  m.style.left = `${left}px`;
  m.style.top = `${top}px`;
  $('button', m)?.focus({ preventScroll: true });
}

function closeMenu(restoreFocus = false) {
  const m = $('#menu');
  if (m.hidden) return;
  m.hidden = true;
  menuFor = null;
  if (restoreFocus && menuAnchor?.isConnected) menuAnchor.focus({ preventScroll: true });
  menuAnchor = null;
}

function toggleMenu(g, anchor, kind = 'full') {
  if (!$('#menu').hidden && menuFor === g.id && menuKind === kind) closeMenu();
  else openMenu(g, anchor, null, null, kind);
}

function menuStep(step) {
  const items = $$('#menu button');
  if (!items.length) return;
  const i = items.indexOf(document.activeElement);
  const next = i < 0 ? (step > 0 ? 0 : items.length - 1) : (i + step + items.length) % items.length;
  items[next].focus();
  sound('move');
}

$('#menu').addEventListener('click', e => {
  const b = e.target.closest('[data-mact]');
  if (!b) return;
  const g = gameById(menuFor);
  closeMenu(true);
  if (!g) return;
  switch (b.dataset.mact) {
    case 'play': return play(g);
    case 'profile': return play(g, b.dataset.pid);
    case 'details': return openDetail(g.id);
    case 'fav': return toggleFav(g);
    case 'edit': return openEdit(g);
    case 'folder': return act('/api/open-folder', { id: g.id });
    case 'inspect': return openInspect(g);
    case 'art': return refreshArt(g);
    case 'hide': return toggleHide(g);
    case 'remove': return removeCustom(g);
  }
});

document.addEventListener('pointerdown', e => {
  if ($('#menu').hidden || e.target.closest('#menu, [data-act="menu"], [data-act="profiles"]')) return;
  closeMenu();
}, true);
content.addEventListener('scroll', () => closeMenu(), { passive: true });
addEventListener('blur', () => closeMenu());

/* ---------------- dialogs ---------------- */

for (const d of $$('dialog')) {
  let downOnBackdrop = false;
  d.addEventListener('pointerdown', e => { downOnBackdrop = e.target === d; });
  d.addEventListener('click', e => { if (e.target === d && downOnBackdrop) d.close(); });
}

function showError(form, msg) {
  const p = $('.form-error', form);
  p.textContent = msg;
  p.hidden = false;
}

function openAdd() {
  const f = $('#form-add');
  f.reset();
  $('.form-error', f).hidden = true;
  $('#dlg-add').showModal();
  field(f, 'target').focus();
}

$('#form-add').addEventListener('submit', async e => {
  e.preventDefault();
  const f = e.currentTarget;
  const target = field(f, 'target').value.trim();
  if (!target) return showError(f, 'Choose a game file, or paste a path or link.');
  const btn = $('button[type=submit]', f);
  btn.disabled = true;
  try {
    const g = await api('/api/custom/add', { target, name: field(f, 'name').value.trim(), args: field(f, 'args').value.trim() });
    $('#dlg-add').close();
    state.games.push(g);
    state.byId.set(g.id, g);
    state.launchers = state.launchers.map(l => l.key === g.launcher ? { ...l, games: l.games + 1, installed: true } : l);
    searchBox.value = '';
    state.search = '';
    if (state.page === 'games' && state.view === 'all') render();
    else go('games', { view: 'all' });
    requestAnimationFrame(() => {
      const el = $(`#grid .card[data-id="${CSS.escape(g.id)}"]`);
      if (!el) return;
      el.scrollIntoView({ block: 'center' });
      el.classList.add('flash');
      setTimeout(() => el.classList.remove('flash'), 2600);
    });
    toast(`Added ${g.name}`, 'ok');
  } catch (err) {
    showError(f, err.message);
  } finally {
    btn.disabled = false;
  }
});

/* ---- edit ---- */

let editing = null;

function profileRow(p = {}) {
  const div = document.createElement('div');
  div.className = 'prow';
  div.dataset.pid = p.id || '';
  div.innerHTML =
    `<input class="p-name" maxlength="60" placeholder="Name, e.g. Windowed" value="${esc(p.name || '')}" aria-label="Profile name">` +
    `<input class="p-value" placeholder="-windowed -w 1600 -h 900" value="${esc(p.launch || p.args || '')}" spellcheck="false" aria-label="Options or command">` +
    `<button type="button" class="x" title="Remove this profile" aria-label="Remove this profile">${I.x}</button>`;
  return div;
}

/* "-dx11 -novid" are options; "C:\Games\x.exe -dx11" or "steam://..." is a whole command. */
function looksLikeCommand(v) {
  if (!v || /^[-+/]/.test(v)) return false;
  return /^"?([a-z]:[\\/]|\\\\)/i.test(v) || /^[a-z][a-z0-9+.-]*:/i.test(v) || /\.(exe|bat|cmd|lnk|url)("|\s|$)/i.test(v);
}

function openEdit(g) {
  editing = g.id;
  const f = $('#form-edit');
  f.reset();
  $('.form-error', f).hidden = true;
  $('#edit-title').textContent = g.name;
  field(f, 'name').value = g.name;
  field(f, 'name').placeholder = g.original_name;
  for (const k of ['cover', 'hero', 'logo', 'icon', 'launch', 'track', 'before', 'after']) field(f, k).value = g.edits[k] || '';
  $('#edit-via').textContent = g.default_launch;
  $('#edit-dir').textContent = g.install_dir || 'Unknown';
  $('details.adv', f).open = Boolean(g.edits.track || g.edits.before || g.edits.after);
  $('#profiles').replaceChildren(...g.profiles.filter(p => !p.builtin).map(profileRow));
  $('#dlg-edit').showModal();
  field(f, 'name').focus();
}

$('#btn-add-profile').addEventListener('click', () => {
  const row = profileRow();
  $('#profiles').append(row);
  $('.p-name', row).focus();
});

$('#profiles').addEventListener('click', e => {
  if (e.target.closest('.x')) e.target.closest('.prow').remove();
});

$('#form-edit').addEventListener('submit', async e => {
  e.preventDefault();
  const f = e.currentTarget;
  const body = { id: editing };
  for (const k of ['name', 'cover', 'hero', 'logo', 'icon', 'launch', 'track', 'before', 'after']) body[k] = field(f, k).value.trim();
  body.profiles = [];
  for (const r of $$('#profiles .prow')) {
    const name = $('.p-name', r).value.trim();
    const v = $('.p-value', r).value.trim();
    if (!name && !v) continue;
    if (!v) return showError(f, `Add options or a command to the profile "${name}", or remove it.`);
    if (!name) return showError(f, 'Give each launch profile a name.');
    const cmd = looksLikeCommand(v);
    body.profiles.push({ id: r.dataset.pid, name, launch: cmd ? v : '', args: cmd ? '' : v });
  }
  const btn = $('button[type=submit]', f);
  btn.disabled = true;
  try {
    const g = await api('/api/edit', body);
    const i = state.games.findIndex(x => x.id === g.id);
    if (i >= 0) state.games[i] = g;
    state.byId.set(g.id, g);
    $('#dlg-edit').close();
    render();
    toast('Saved', 'ok');
  } catch (err) {
    showError(f, err.message);
  } finally {
    btn.disabled = false;
  }
});

/* ---- inspect ---- */

let inspectData = null;

function renderInspect(x) {
  const kv = list => `<dl class="kv">${list.filter(Boolean).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>`;
  const code = v => (v || v === 0) ? `<code>${esc(v)}</code>` : '<span class="muted">none</span>';
  const okBad = (ok, a, b) => `<span class="${ok ? 'ok-t' : 'bad-t'}">${esc(ok ? a : b)}</span>`;
  const section = (title, body) => `<section><h3>${esc(title)}</h3>${body}</section>`;
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
  const tr = x.tracking || {};
  const detect = !tr.enabled ? '<span class="muted">Playtime counting is off (Settings)</span>'
    : tr.how === 'program' ? `When ${code(tr.target)} is running`
      : tr.how === 'folder' ? `Any program inside ${code(tr.target)}`
        : okBad(false, '', "Can't tell when it runs: its folder is unknown. Set “Detect playing by” in Edit → Advanced.");
  const running = x.running_now && x.running_now.length
    ? x.running_now.map(p => `${code(p.name)} <span class="muted">pid ${esc(p.pid)}${p.path ? ` · ${esc(p.path)}` : ''}</span>`).join('<br>')
    : '<span class="muted">Nothing right now</span>';
  const ll = x.last_launch;
  const last = ll
    ? `${esc(fmtWhen(ll.time))} · ${okBad(ll.ok, 'started', `failed: ${ll.error || ''}`)}${ll.profile ? ` · ${esc(ll.profile)}` : ''}<br>${code(ll.how)}`
    : '<span class="muted">Not since Game Hub started</span>';
  const ses = x.session
    ? `Playing for ${esc(fmtDur(x.session.played))}, since ${esc(fmtWhen(x.session.start))} (${x.session.hub ? 'started by Game Hub' : 'started outside Game Hub'})`
    : '<span class="muted">Not running</span>';
  const runs = (x.scripts || []).slice().reverse().map(r =>
    `<div>${esc(fmtWhen(r.time))} · ${esc(r.event || '')} · ${okBad(r.ok, `done in ${r.seconds}s`, r.code == null ? 'still running, or timed out' : `exit code ${r.code}`)}<br>${code(r.command)}` +
    `${r.output ? `<br><code>${esc(String(r.output).slice(0, 400))}</code>` : ''}</div>`).join('');
  const st = x.stats || {};
  return [
    section('Game', kv([
      ['Name', esc(x.name)], ['ID', code(x.id)], ['Launcher', esc(x.launcher)], ['Found in', code(x.found_in)],
      ['Folder', x.install_dir ? `${code(x.install_dir)} ${okBad(x.install_dir_exists, 'exists', 'not found')}` : '<span class="muted">unknown</span>'],
      x.steam_appid ? ['Steam app ID', code(x.steam_appid)] : null,
    ])),
    section('Starting it', kv([
      ['Starts with', code(x.launch)],
      x.launch_overridden ? ['Normally', code(x.default_launch)] : null,
      ['Launcher program', code(x.launcher_program)],
      ['Profiles', x.profiles && x.profiles.length ? x.profiles.map(p => `${esc(p.name)}: ${code(p.launch || p.args)}`).join('<br>') : '<span class="muted">none</span>'],
      ['Last Play click', last],
    ])),
    section('Playtime', kv([
      ['Detects it', detect], ['Running now', running], ['Session', ses],
      ['Totals', `${esc(fmtPlaytime(st.playtime || 0) || '0 min')} in ${esc(st.sessions || 0)} sessions · started ${esc(st.count || 0)} times`],
    ])),
    section('Scripts', kv([
      ...Object.entries(x.script_settings || {}).map(([k, v]) => [cap(k), code(v)]),
      ['Recent runs', runs || '<span class="muted">none yet</span>'],
    ])),
    section('Artwork', kv(Object.entries(x.art || {}).map(([k, v]) => [cap(k), esc(v)]))),
    x.edits && Object.keys(x.edits).length ? section('Your changes', `<code>${esc(JSON.stringify(x.edits, null, 1))}</code>`) : '',
  ].join('');
}

async function openInspect(g) {
  inspectData = null;
  $('#inspect-title').textContent = g.name;
  $('#inspect-body').innerHTML = '<div class="spinner"></div>';
  $('#dlg-inspect').showModal();
  try {
    inspectData = await api(`/api/inspect?id=${encodeURIComponent(g.id)}`);
    $('#inspect-body').innerHTML = renderInspect(inspectData);
  } catch (err) {
    $('#inspect-body').innerHTML = `<p class="bad-t">${esc(err.message)}</p>`;
  }
}

$('#inspect-copy').addEventListener('click', async () => {
  if (!inspectData) return;
  const text = JSON.stringify(inspectData, null, 2);
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const ta = document.createElement('textarea');
    ta.value = text;
    $('#dlg-inspect').append(ta);
    ta.select();
    document.execCommand('copy');
    ta.remove();
  }
  toast('Copied. Paste it wherever you need help.', 'ok');
});

/* ---- file pickers (Windows) ---- */

document.addEventListener('click', async e => {
  const closer = e.target.closest('[data-close]');
  if (closer) {
    closer.closest('dialog')?.close();
    return;
  }
  const b = e.target.closest('[data-browse]');
  if (!b) return;
  const form = b.closest('form');
  b.disabled = true;
  try {
    const r = await api('/api/browse', { kind: b.dataset.browse });
    if (r.path) field(form, b.dataset.target).value = r.path;
  } catch (err) {
    toast(err.message, 'error');
  } finally {
    b.disabled = false;
  }
});

/* ---------------- wiring ---------------- */

$('#nav-library').addEventListener('click', e => {
  const b = e.target.closest('[data-view]');
  if (b) go('games', { view: b.dataset.view });
});
$('#nav-launchers').addEventListener('click', e => {
  const b = e.target.closest('[data-view]');
  if (b) go('games', { view: b.dataset.view });
});
$('#now-list').addEventListener('click', e => {
  const b = e.target.closest('[data-detail]');
  if (b) openDetail(b.dataset.detail);
});
$('#btn-manage').addEventListener('click', () => go('launchers'));
$('#btn-settings').addEventListener('click', () => go('settings'));
$('#btn-add').addEventListener('click', openAdd);
$('#btn-random').addEventListener('click', surprise);

$('#btn-rescan').addEventListener('click', async () => {
  const b = $('#btn-rescan');
  if (b.disabled) return;
  b.disabled = true;
  b.classList.add('spin');
  state.scanning = true;
  if (state.page === 'games') $('#scanning').hidden = false;
  const before = state.games.length;
  const d = await loadLibrary({ rescan: true });
  b.disabled = false;
  b.classList.remove('spin');
  if (d) {
    const diff = d.games.length - before;
    toast(diff > 0 ? `Found ${plural(diff, 'new game')}` : diff < 0 ? `${plural(-diff, 'game')} gone (uninstalled)` : `Up to date · ${plural(d.games.length, 'game')}`, 'ok');
  }
});

$('#empty').addEventListener('click', e => {
  const a = e.target.closest('[data-empty]')?.dataset.empty;
  if (a === 'add') openAdd();
  else if (a === 'rescan') $('#btn-rescan').click();
  else if (a === 'clear') {
    searchBox.value = '';
    applySearch();
    searchBox.focus();
  }
});

/* Cards and list rows: click opens the game's page; the round button plays right away. */
content.addEventListener('click', e => {
  const item = e.target.closest('.card[data-id], tr.lrow[data-id]');
  if (!item) return;
  const g = gameById(item.dataset.id);
  if (!g) return;
  const btn = e.target.closest('[data-act]');
  const a = btn?.dataset.act;
  if (a === 'play') return play(g);
  if (a === 'fav') return toggleFav(g);
  if (a === 'menu') return toggleMenu(g, btn);
  openDetail(g.id);
});

content.addEventListener('contextmenu', e => {
  const item = e.target.closest('.card[data-id], tr.lrow[data-id]');
  const g = item ? gameById(item.dataset.id) : state.page === 'detail' && e.target.closest('.hero') ? gameById(state.detailId) : null;
  if (!g) return;
  e.preventDefault();
  if (!e.clientX && !e.clientY) openMenu(g, item || e.target);     // the keyboard's menu key
  else openMenu(g, null, e.clientX, e.clientY);
});

content.addEventListener('keydown', e => {
  const item = e.target.closest?.('.card[data-id], tr.lrow[data-id]');
  if (!item || e.target !== item) return;
  const g = gameById(item.dataset.id);
  if (e.key === 'Enter') {
    e.preventDefault();
    openDetail(g.id);
  } else if (e.key === ' ') {
    e.preventDefault();
    play(g);
  }
});

$('#view-detail').addEventListener('click', e => {
  const b = e.target.closest('[data-act]');
  if (!b) return;
  if (b.dataset.act === 'back') return back();
  const g = gameById(state.detailId);
  if (!g) return;
  switch (b.dataset.act) {
    case 'play': return play(g);
    case 'profiles': return toggleMenu(g, b, 'profiles');
    case 'fav': return toggleFav(g);
    case 'edit': return openEdit(g);
    case 'menu': return toggleMenu(g, b);
    case 'folder': return act('/api/open-folder', { id: g.id });
    case 'inspect': return openInspect(g);
  }
});

$('#view-launchers').addEventListener('click', e => {
  const t = e.target.closest('[data-lact], [data-view-launcher], [data-goto]');
  if (!t) return;
  if (t.dataset.lact) launcherAction(t.dataset.key, t.dataset.lact);
  else if (t.dataset.viewLauncher) go('games', { view: `launcher:${t.dataset.viewLauncher}` });
  else if (t.dataset.goto) go(t.dataset.goto);
});

$('#btn-close-all').addEventListener('click', async () => {
  const names = state.launchers.filter(l => l.key !== 'custom' && l.installed && state.running[l.key]).map(l => l.name);
  if (!names.length) return;
  const ok = await confirmBox({
    title: 'Close all running launchers?',
    text: `${names.join(', ')}. Games started from them may close too.`,
    buttons: [{ label: 'Cancel', value: '' }, { label: 'Close all', value: 'ok', kind: 'danger' }],
  });
  if (!ok) return;
  const r = await act('/api/launchers/close-all', {});
  if (r) toast(state.demo ? "Demo mode: nothing is really closed" : r.closed.length ? `Closed ${r.closed.join(', ')}` : 'Nothing was running', 'ok');
  pollSoon(1500);
});

const settingsPage = $('#view-settings');
settingsPage.addEventListener('change', e => {
  const el = e.target;
  if (el.dataset.set) {
    const key = el.dataset.set;
    let v = el.type === 'checkbox' ? el.checked : el.value;
    if (key === 'auto_close_delay') v = Number(v);
    if (key === 'autostart') return saveSettings({}, { autostart: v });
    return saveSettings({ [key]: v });
  }
  if (el.dataset.closeLauncher) {
    const shown = $$('[data-close-launcher]', settingsPage);
    const keep = (state.settings.auto_close_launchers || []).filter(k => !shown.some(x => x.dataset.closeLauncher === k));
    return saveSettings({ auto_close_launchers: [...keep, ...shown.filter(x => x.checked).map(x => x.dataset.closeLauncher)] });
  }
  if (el.matches('[data-accent-custom]')) return saveSettings({ accent: el.value });
});

settingsPage.addEventListener('input', e => {
  if (e.target.matches('[data-accent-custom]')) root.style.setProperty('--accent', e.target.value);
});

settingsPage.addEventListener('keydown', e => {
  if (e.key === 'Enter' && e.target.id === 'sgdb-key') $('[data-sact="sgdb-save"]', settingsPage).click();
  if (e.key === 'Enter' && e.target.id === 'data-path') $('[data-sact="data-move"]', settingsPage).click();
});

settingsPage.addEventListener('click', async e => {
  const t = e.target.closest('[data-sact], [data-theme-opt], [data-accent], [data-browse-set]');
  if (!t) return;
  if (t.dataset.themeOpt) {
    root.dataset.theme = t.dataset.themeOpt;
    return saveSettings({ theme: t.dataset.themeOpt });
  }
  if (t.dataset.accent !== undefined) return saveSettings({ accent: t.dataset.accent });
  if (t.dataset.browseSet) {
    const r = await act('/api/browse', { kind: 'script' });
    if (r && r.path) saveSettings({ [t.dataset.browseSet]: r.path });
    return;
  }
  switch (t.dataset.sact) {
    case 'sgdb-save': {
      const v = $('#sgdb-key').value.trim();
      if (!v) return toast('Paste your key first', 'error');
      if (await saveSettings({ sgdb_key: v }, {}, 'Key saved. Looking for the missing pictures…')) loadLibrary({ quiet: true });
      return;
    }
    case 'sgdb-clear':
      if (await saveSettings({ sgdb_key: '' }, {}, 'Key removed')) loadLibrary({ quiet: true });
      return;
    case 'sgdb-site': return act('/api/open-url', { url: 'https://www.steamgriddb.com/profile/preferences/api' });
    case 'art-refresh':
      if (await act('/api/art/refresh', {}, 'Looking again for missing pictures…')) {
        tints.clear();
        loadLibrary({ quiet: true });
      }
      return;
    case 'data-browse': {
      const r = await act('/api/browse-folder', {});
      if (r && r.path) changeDataDir(r.path);
      return;
    }
    case 'data-move': {
      const v = $('#data-path').value.trim();
      if (!v) return toast('Type a folder first', 'error');
      return changeDataDir(v);
    }
    case 'data-default': return changeDataDir('');
    case 'data-open': return act('/api/open-path', { what: 'data' });
    case 'open-log': return act('/api/open-path', { what: 'log' });
    case 'open-cache': return act('/api/open-path', { what: 'cache' });
    case 'rescan': return $('#btn-rescan').click();
    case 'quit': {
      const ok = await confirmBox({
        title: 'Quit Game Hub?', text: "Playtime isn't counted until you open it again.",
        buttons: [{ label: 'Cancel', value: '' }, { label: 'Quit', value: 'ok', kind: 'danger' }],
      });
      if (!ok) return;
      quitting = true;
      try { await api('/api/quit', {}); } catch { /* already gone */ }
      showGone('Game Hub has quit', 'You can close this window.');
      window.close();
    }
  }
});

/* ---- toolbar ---- */

let searchTimer;
function applySearch() {
  clearTimeout(searchTimer);
  const q = searchBox.value.trim();
  if (q === state.search) return;
  state.search = q;
  if (state.page !== 'games') {
    if (q) go('games');                         // typing a search shows the games; clearing it stays put
  } else {
    renderGames();
    content.scrollTop = 0;
  }
}
function focusSearch() {
  searchBox.focus();
  searchBox.select();
}
searchBox.addEventListener('input', () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(applySearch, 60);
});
searchBox.addEventListener('keydown', e => {
  if (e.key === 'Enter') {
    e.preventDefault();
    applySearch();
    const first = filteredGames()[0];
    if (first) play(first);                     // type a few letters, press Enter, play
  } else if (e.key === 'ArrowDown') {
    e.preventDefault();
    applySearch();
    $(state.layout === 'grid' ? '#grid .card' : '#list-body tr.lrow')?.focus();
  } else if (e.key === 'Escape') {
    e.preventDefault();
    e.stopPropagation();
    if (searchBox.value) {
      searchBox.value = '';
      applySearch();
    } else {
      searchBox.blur();
    }
  }
});

function setSort(v) {
  state.sort = v;
  $('#sort').value = v;
  localStorage.setItem('gh.sort', v);
  if (state.view === 'recent' && v !== 'recent') go('games', { view: 'all' });
  else renderGames();
}
$('#sort').addEventListener('change', e => setSort(e.target.value));
$('#list').addEventListener('click', e => {
  const b = e.target.closest('th [data-sort]');
  if (b) setSort(b.dataset.sort);
});

function syncLayout() {
  for (const b of $$('.seg [data-layout]')) {
    b.classList.toggle('on', b.dataset.layout === state.layout);
    b.setAttribute('aria-pressed', String(b.dataset.layout === state.layout));
  }
  $('#size').hidden = state.layout !== 'grid';
}
$('.seg').addEventListener('click', e => {
  const b = e.target.closest('[data-layout]');
  if (!b || b.dataset.layout === state.layout) return;
  state.layout = b.dataset.layout;
  localStorage.setItem('gh.layout', state.layout);
  syncLayout();
  if (state.page === 'games') renderGames();
  else go('games');
});

$('#size').addEventListener('input', e => {
  state.size = Number(e.target.value);
  root.style.setProperty('--card', `${state.size}px`);
  localStorage.setItem('gh.size', state.size);
});

let resizeTimer;
addEventListener('resize', () => {
  closeMenu();
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => { if (state.page === 'games') renderShelf(); }, 150);
});

/* ---- keyboard ---- */

document.addEventListener('keydown', e => {
  if (e.key === 'Tab' || e.key.startsWith('Arrow') || e.key === 'Enter') kbdMode = true;
  const t = e.target;
  const typing = t instanceof HTMLElement && t.matches('input:not([type=checkbox]):not([type=range]):not([type=color]), textarea, select');
  if (!$('#menu').hidden) {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      menuStep(e.key === 'ArrowDown' ? 1 : -1);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      closeMenu(true);
    } else if (e.key === 'Tab') {
      closeMenu(true);
    }
    return;
  }
  if (document.querySelector('dialog[open]')) return;
  if ((e.key === '/' && !typing) || (e.key.toLowerCase() === 'f' && (e.ctrlKey || e.metaKey))) {
    e.preventDefault();
    focusSearch();
    return;
  }
  if (typing) return;
  if (e.key === 'Escape' || e.key === 'Backspace') {
    if (back()) e.preventDefault();
    return;
  }
  const dir = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' }[e.key];
  if (dir && !e.altKey && (t === document.body || t.closest('.card, tr.lrow, .nav, .side-foot, .hero-actions, #now-list'))) {
    e.preventDefault();
    moveFocus(dir);
  }
});
document.addEventListener('pointerdown', () => { kbdMode = false; }, true);

/* ---------------- controller ---------------- */

const NAV_SEL = 'button, input, select, textarea, summary, [tabindex="0"]';

function navScope() {
  if (!$('#menu').hidden) return $('#menu');
  return document.querySelector('dialog[open]') || $('.app');
}

const gap = (a1, a2, b1, b2) => Math.max(0, Math.max(a1, b1) - Math.min(a2, b2));

/* Move focus to the nearest thing in that direction, like a TV or console menu. */
function moveFocus(dir) {
  const scope = navScope();
  const cur = document.activeElement;
  const list = $$(NAV_SEL, scope).filter(el => el.tabIndex >= 0 && !el.disabled && el.getClientRects().length);
  if (!list.length) return;
  if (!cur || cur === document.body || !scope.contains(cur)) {
    focusEl($('#content .card, #content tr.lrow, #content .big-play', scope) || list[0]);
    return;
  }
  const a = cur.getBoundingClientRect();
  const acx = a.left + a.width / 2, acy = a.top + a.height / 2;
  let best = null, bestScore = Infinity;
  for (const el of list) {
    if (el === cur || el.contains(cur) || cur.contains(el)) continue;
    const b = el.getBoundingClientRect();
    const bcx = b.left + b.width / 2, bcy = b.top + b.height / 2;
    let main, cross;
    if (dir === 'right') {
      if (bcx <= acx + 1) continue;
      main = Math.max(0, b.left - a.right); cross = gap(a.top, a.bottom, b.top, b.bottom);
    } else if (dir === 'left') {
      if (bcx >= acx - 1) continue;
      main = Math.max(0, a.left - b.right); cross = gap(a.top, a.bottom, b.top, b.bottom);
    } else if (dir === 'down') {
      if (bcy <= acy + 1) continue;
      main = Math.max(0, b.top - a.bottom); cross = gap(a.left, a.right, b.left, b.right);
    } else {
      if (bcy >= acy - 1) continue;
      main = Math.max(0, a.top - b.bottom); cross = gap(a.left, a.right, b.left, b.right);
    }
    const align = dir === 'left' || dir === 'right' ? Math.abs(bcy - acy) : Math.abs(bcx - acx);
    const score = main + cross * 4 + align * 0.1;
    if (score < bestScore) {
      bestScore = score;
      best = el;
    }
  }
  if (best) focusEl(best);
}

function focusEl(el) {
  if (!el) return;
  el.focus({ preventScroll: true });
  el.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  sound('move');
}

function focusedGame() {
  const item = document.activeElement?.closest?.('.card[data-id], tr.lrow[data-id]');
  if (item) return gameById(item.dataset.id);
  return state.page === 'detail' ? gameById(state.detailId) : null;
}

function cycleView(step) {
  const views = $$('#nav-library [data-view], #nav-launchers [data-view]').map(b => b.dataset.view);
  if (!views.length) return;
  const i = Math.max(0, views.indexOf(state.view));
  go('games', { view: views[(i + step + views.length) % views.length] });
  sound('move');
  requestAnimationFrame(() => $(state.layout === 'grid' ? '#grid .card' : '#list-body tr.lrow')?.focus({ preventScroll: true }));
}

function setPad(on) {
  if (padMode === on) return;
  padMode = on;
  document.body.classList.toggle('pad', on);
}
addEventListener('mousemove', () => setPad(false), { passive: true });

const pad = { prev: [], hold: {}, raf: 0, timer: 0 };

function padTick() {
  pad.raf = pad.timer = 0;
  const gp = [...(navigator.getGamepads ? navigator.getGamepads() : [])].find(Boolean);
  if (!gp) return;                                 // starts again on 'gamepadconnected'
  if (document.hasFocus() && !document.hidden) {
    readPad(gp);
    pad.raf = requestAnimationFrame(padTick);
  } else {
    pad.prev = [];                                 // the game has focus: ignore the controller
    pad.hold = {};
    pad.timer = setTimeout(padTick, 300);
  }
}

function readPad(gp) {
  const now = performance.now();
  const btn = i => Boolean(gp.buttons[i] && gp.buttons[i].pressed);
  const ax = i => gp.axes[i] || 0;
  const dirs = { up: btn(12) || ax(1) < -0.6, down: btn(13) || ax(1) > 0.6, left: btn(14) || ax(0) < -0.6, right: btn(15) || ax(0) > 0.6 };
  for (const [d, on] of Object.entries(dirs)) {
    if (!on) {
      delete pad.hold[d];
    } else if (!(d in pad.hold)) {
      pad.hold[d] = now + 400;
      padDir(d);
    } else if (now >= pad.hold[d]) {
      pad.hold[d] = now + 120;
      padDir(d);
    }
  }
  for (const i of [0, 1, 2, 3, 4, 5, 8, 9]) {
    const on = btn(i);
    if (on && !pad.prev[i]) padPress(i);
    pad.prev[i] = on;
  }
}

function padDir(d) {
  setPad(true);
  if (!$('#menu').hidden) menuStep(d === 'up' ? -1 : d === 'down' ? 1 : 0);
  else moveFocus(d);
}

/* A open · B back · X play · Y favorite · LB/RB switch list · Menu: options · View: search */
function padPress(i) {
  setPad(true);
  const menuOpen = !$('#menu').hidden;
  const dlg = document.querySelector('dialog[open]');
  const el = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
  const g = focusedGame();
  if (i === 0) {
    if (!el) return moveFocus('down');
    sound('select');
    if (el.matches('.card[data-id], tr.lrow[data-id]')) openDetail(el.dataset.id);
    else if (el.matches('select')) {           // a dropdown can't be opened from script: step through it
      el.selectedIndex = (el.selectedIndex + 1) % el.options.length;
      el.dispatchEvent(new Event('change', { bubbles: true }));
    } else if (!el.matches('input:not([type=checkbox]), textarea')) el.click();
  } else if (i === 1) {
    sound('back');
    if (menuOpen) closeMenu(true);
    else if (dlg) dlg.close();
    else back();
  } else if (i === 2) {
    if (g && !dlg) play(g);
  } else if (i === 3) {
    if (g && !dlg) toggleFav(g);
  } else if (i === 4 || i === 5) {
    if (!dlg && !menuOpen) cycleView(i === 4 ? -1 : 1);
  } else if (i === 8) {
    if (!dlg) focusSearch();
  } else if (i === 9) {
    if (menuOpen) closeMenu(true);
    else if (g && !dlg) openMenu(g, el || $('#view-detail .round[data-act="menu"]'));
  }
}

addEventListener('gamepadconnected', () => {
  toast('Controller connected. A: open · X: play · Y: favorite · B: back · LB/RB: switch list', 'ok');
  if (!pad.raf && !pad.timer) padTick();
});

/* ---------------- staying in touch with Game Hub ---------------- */

/* Tell Game Hub this window is open; without the tray it quits a few seconds after the last window closes. */
function heartbeat() {
  if (quitting) return;
  fetch('/api/heartbeat', {
    method: 'POST',
    headers: { 'X-Hub-Token': TOKEN, 'Content-Type': 'application/json' },
    body: JSON.stringify({ cid: CID }),
  }).catch(() => showGone());
}

addEventListener('pagehide', () => navigator.sendBeacon('/api/bye', JSON.stringify({ cid: CID, token: TOKEN })));
addEventListener('pageshow', e => { if (e.persisted) heartbeat(); });
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) {
    heartbeat();
    refreshStatus();
  }
});

(async function start() {
  history.scrollRestoration = 'manual';
  history.replaceState({ page: 'games', view: 'all', idx: 0 }, '');
  $('#sort').value = state.sort;
  $('#size').value = state.size;
  root.style.setProperty('--card', `${state.size}px`);
  $('#recent-row').setAttribute('role', 'list');
  syncLayout();
  const slow = setTimeout(() => { if (!state.loaded) $('#loading').hidden = false; }, 150);
  heartbeat();
  setInterval(heartbeat, 10000);
  setInterval(() => { if (!document.hidden && state.page === 'games') renderGames(); }, 60000);   // "5 min ago" stays true
  loadSettings().then(() => { if (state.page === 'launchers') renderLaunchers(); });
  await loadLibrary();
  clearTimeout(slow);
  pollSoon(state.ready ? 1500 : 700);
  if (navigator.getGamepads && [...navigator.getGamepads()].some(Boolean)) padTick();
}());
