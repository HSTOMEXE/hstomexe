'use strict';

/* Game Hub 3: the window. It talks only to Game Hub's own local server, with this window's secret token. */

const TOKEN = document.querySelector('meta[name="hub-token"]').content;
const CID = Math.random().toString(36).slice(2) + Date.now().toString(36);
const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const root = document.documentElement;
const body = document.body;
const content = $('#content');
const searchBox = $('#search');
const backdropEl = $('#backdrop');
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');

const I = {
  play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.4-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/></svg>',
  playO: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z"/></svg>',
  star: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3.3 2.65 5.4 5.95.86-4.3 4.2 1.01 5.93L12 16.9l-5.31 2.79 1.01-5.93-4.3-4.2 5.95-.86z"/></svg>',
  more: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle class="f" cx="5.5" cy="12" r="1.9"/><circle class="f" cx="12" cy="12" r="1.9"/><circle class="f" cx="18.5" cy="12" r="1.9"/></svg>',
  eye: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 12C3.5 9.5 7 5 12 5s8.5 4.5 9.5 7c-1 2.5-4.5 7-9.5 7s-8.5-4.5-9.5-7z"/><circle cx="12" cy="12" r="3"/></svg>',
  eyeOff: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3l18 18"/><path d="M10.6 5.2A9.6 9.6 0 0 1 12 5c5 0 8.5 4.5 9.5 7-.4 1-1.2 2.3-2.3 3.5M6.6 6.7C4.6 8 3.2 10 2.5 12c1 2.5 4.5 7 9.5 7 1.8 0 3.4-.6 4.8-1.4"/><path d="M9.9 10a3 3 0 0 0 4.1 4.1"/></svg>',
  pencil: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/><path d="m13.5 6.5 4 4"/></svg>',
  folder: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 7.5A2 2 0 0 1 5.5 5.5h4l2 2.5h7a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/></svg>',
  trash: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 12.5h9l1-12.5"/></svg>',
  info: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 11v5"/><circle class="f" cx="12" cy="7.8" r="1.1"/></svg>',
  doc: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3.5H6.5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V9z"/><path d="M14 3.5V9h5.5"/><path d="M8.5 13h7M8.5 16.5h4.5"/></svg>',
  image: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="4.5" width="17" height="15" rx="2.5"/><circle cx="9" cy="10" r="1.8"/><path d="m20.5 16-4.5-4.5L7 19.5"/></svg>',
  chev: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
  chevR: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>',
  sliders: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg>',
  x: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>',
  plus: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>',
  refresh: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 4v7h-7"/></svg>',
  user: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8.5" r="3.8"/><path d="M4.5 20c.8-4 3.8-6 7.5-6s6.7 2 7.5 6"/></svg>',
  warn: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4 2.8 19.5h18.4z"/><path d="M12 10v4.5"/><circle class="f" cx="12" cy="17" r="1"/></svg>',
  moon: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19.5 14.5A8 8 0 0 1 9.5 4.5a8 8 0 1 0 10 10z"/></svg>',
  ext: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4.5h5.5V10M19.5 4.5 11 13M18 14v4a1.5 1.5 0 0 1-1.5 1.5h-10A1.5 1.5 0 0 1 5 18V8a1.5 1.5 0 0 1 1.5-1.5h4"/></svg>',
};

const PILL = { epic: 'Epic', gog: 'GOG', riot: 'Riot', ubisoft: 'Ubisoft', rockstar: 'Rockstar', amazon: 'Amazon', ea: 'EA', battlenet: 'Battle.net', custom: 'Added by you' };
const ACCENTS = [['', 'Violet'], ['#3b82f6', 'Blue'], ['#06b6d4', 'Cyan'], ['#22c55e', 'Green'], ['#f59e0b', 'Amber'], ['#f43f5e', 'Rose'], ['#ec4899', 'Pink']];
const THEMES = [['midnight', 'Midnight', '#0d0e12', '#1c1f26'], ['oled', 'OLED black', '#000000', '#16171b'], ['slate', 'Slate', '#171a21', '#2b313d']];
const DELAYS = [[0, 'Right away'], [30, '30 seconds'], [60, '1 minute'], [120, '2 minutes'], [300, '5 minutes'], [600, '10 minutes']];
const STATE_TEXT = { playing: 'Playing', online: 'Online', busy: 'Busy', away: 'Away', offline: 'Offline' };
const PAGES = ['game', 'library', 'launchers', 'settings'];

const state = {
  games: [], byId: new Map(), launchers: [], errors: [],
  running: {}, playing: {}, rev: 0, scanning: false, ready: false, loaded: false, demo: false,
  page: 'game', navId: null, gameId: null,     // navId: the game asked for (null = Home: your latest game)
  view: 'all', store: '', search: '',
  sort: localStorage.getItem('gh.sort') || 'name',
  size: Number(localStorage.getItem('gh.size')) || 170,
  layout: localStorage.getItem('gh.layout') === 'list' ? 'list' : 'grid',
  info: null,          // GET /api/settings
  settings: {},
  friends: null,       // GET /api/friends
  friendsByGame: new Map(),
  detail: null, detailKey: '',
  metas: new Map(),    // game id -> GET /api/meta
};
const launching = new Map();      // game id -> when Play was clicked (instant "Starting…" feedback)
const launcherBusy = new Set();
const tints = new Map();          // "id|art_v" -> "r, g, b" picked from the cover
const cards = new Map();          // game id -> {sig, el}: re-renders reuse cards, so art never flickers
const rows = new Map();
const swItems = new Map();
const scrolls = new Map();
let padMode = false, kbdMode = false, quitting = false;

/* ---------------- small helpers ---------------- */

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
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
const storeName = key => (key === 'custom' ? 'Added by you' : launcherOf(key).name);
const gameById = id => state.byId.get(id);
const imgUrl = (kind, params) => `/img/${kind}?${new URLSearchParams({ ...params, t: TOKEN })}`;
const artUrl = (g, kind) => imgUrl(kind, { id: g.id, v: g.art_v || '' });
const shotUrl = (g, n, size) => imgUrl('shot', { id: g.id, n, size });
const avatarUrl = f => imgUrl('avatar', { u: f.id, v: f.avatar });

function hexToTriple(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || '');
  if (!m) return '139, 108, 255';
  const n = parseInt(m[1], 16);
  return `${n >> 16}, ${(n >> 8) & 255}, ${n & 255}`;
}

/* A friend's profile picture, with their initial underneath in case it doesn't load. */
function avatarHTML(f) {
  const pic = f.avatar ? `<img data-role="av" alt="" draggable="false" src="${esc(avatarUrl(f))}">` : '';
  return `<span class="av" style="--h:${hue(f.name)}">${esc(initial(f.name))}${pic}</span>`;
}

/* A game's square picture (its icon, or the middle of its cover), for small round spots. */
const iconImg = g => `<img data-role="ic" data-gid="${esc(g.id)}" alt="" draggable="false" src="${artUrl(g, 'icon')}">`;

function friendsSentence(fs, rich = false) {
  const n = f => (rich ? `<b>${esc(f.name)}</b>` : f.name);
  if (!fs.length) return '';
  if (fs.length === 1) return `${n(fs[0])} is playing now`;
  if (fs.length === 2) return `${n(fs[0])} and ${n(fs[1])} are playing now`;
  return `${n(fs[0])}, ${n(fs[1])} and ${fs.length - 2} more are playing now`;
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

/* ---------------- toast / confirm / gone / tooltips ---------------- */

let toastTimer;
function toast(message, kind = 'info', action = null, ms = 0) {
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
  toastTimer = setTimeout(hide, ms || (action ? 7000 : kind === 'error' ? 6000 : 3200));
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

const tipEl = $('#tip');
let tipFor = null;
function showTip(el) {
  const text = el.dataset.tip;
  if (!text) {
    hideTip();
    return;
  }
  tipFor = el;
  tipEl.textContent = text;
  tipEl.hidden = false;
  const r = el.getBoundingClientRect();
  const w = tipEl.offsetWidth, h = tipEl.offsetHeight;
  let x, y;
  if (el.closest('.rail')) {
    x = r.right + 12; y = r.top + r.height / 2 - h / 2;
  } else if (el.closest('.dock')) {
    x = r.left - 12 - w; y = r.top + r.height / 2 - h / 2;
  } else {
    x = r.left + r.width / 2 - w / 2; y = r.bottom + 10;
    if (y + h > innerHeight - 8) y = r.top - h - 10;
  }
  tipEl.style.left = `${Math.max(8, Math.min(innerWidth - w - 8, x))}px`;
  tipEl.style.top = `${Math.max(8, Math.min(innerHeight - h - 8, y))}px`;
}
function hideTip() {
  tipFor = null;
  tipEl.hidden = true;
}
document.addEventListener('pointerover', e => {
  const el = e.target.closest?.('[data-tip]') || null;
  if (el === tipFor) return;
  if (el && e.pointerType !== 'touch') showTip(el);
  else hideTip();
});
document.addEventListener('pointerout', e => { if (!e.relatedTarget) hideTip(); });
document.addEventListener('focusin', e => {
  const el = e.target.closest?.('[data-tip]');
  if (el && (kbdMode || padMode)) showTip(el);
  else if (tipFor) hideTip();
});
document.addEventListener('pointerdown', hideTip, true);
addEventListener('blur', hideTip);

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
  for (const m of [cards, rows, swItems]) for (const k of m.keys()) if (!state.byId.has(k)) m.delete(k);
  if (state.page === 'game' && !state.navId && !gameById(state.gameId)) state.gameId = featuredId();
  $('#demo-badge').hidden = !d.demo;
  indexFriends();
  render();
}

function updateGame(g) {
  const i = state.games.findIndex(x => x.id === g.id);
  if (i >= 0) state.games[i] = g;
  else state.games.push(g);
  state.byId.set(g.id, g);
}

async function loadSettings() {
  try {
    state.info = await api('/api/settings');
    state.settings = state.info.settings;
  } catch (err) {
    if (state.page === 'settings') toast(err.message, 'error');
  }
}

let pollTimer = 0, upgradeShown = false;
function pollSoon(ms) {
  clearTimeout(pollTimer);
  pollTimer = setTimeout(refreshStatus, ms);
}

async function refreshStatus() {
  clearTimeout(pollTimer);
  if (document.hidden || quitting) return;     // starts again when the window is shown
  try {
    const s = await api('/api/status');
    if (s.upgrade && !upgradeShown) {           // this copy just replaced an older Game Hub
      upgradeShown = true;
      toast(s.upgrade.message, s.upgrade.ok ? 'ok' : 'error', null, 9000);
    }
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
      if (before !== Object.keys(state.playing).sort().join() && state.page === 'library') renderLibrary();
      updateLive();
    }
  } catch { /* api() shows the "stopped" screen */ }
  pollSoon(launching.size || !state.ready || state.scanning ? 1000 : 4000);
}

/* ---------------- Steam friends ---------------- */

const friendsOn = () => state.settings.friends !== false;
const friendsReady = () => friendsOn() && (state.demo || !!state.settings.steam_key_set);
let friendsTimer = 0;

/* "ok", or why the list can't be shown: "no_key", "private", "offline"… ("loading" while asking Steam). */
function friendsStatus(fr = state.friends) {
  if (!friendsOn()) return 'off';
  if (fr?.status && fr.status !== 'unknown') return fr.status;
  return friendsReady() ? 'loading' : 'no_key';
}

async function loadFriends(force = false) {
  clearTimeout(friendsTimer);
  if (quitting) return;
  if (!friendsOn()) {
    state.friends = null;
  } else if (!document.hidden || force) {
    try {
      state.friends = await api(`/api/friends${force ? '?force=1' : ''}`);
    } catch { /* keep what we had */ }
  }
  indexFriends();
  renderFriendsEverywhere();
  friendsTimer = setTimeout(loadFriends, 60000);
}

function indexFriends() {
  const m = new Map();
  for (const f of state.friends?.friends || []) {
    const gid = f.state === 'playing' && f.game?.gid;
    if (!gid) continue;
    if (!m.has(gid)) m.set(gid, []);
    m.get(gid).push(f);
  }
  state.friendsByGame = m;
}
const friendsOf = id => state.friendsByGame.get(id) || [];

function findFriend(sid) {
  const fr = state.friends;
  if (!fr) return null;
  return (fr.friends || []).find(f => f.id === sid) || (fr.me?.id === sid ? fr.me : null);
}

function openFriend(sid) {
  const f = findFriend(sid);
  if (!f) return;
  const g = f.game?.gid && gameById(f.game.gid);
  closePop();
  if (g) {
    openGame(g.id);
    return;
  }
  act('/api/friends/open', { steamid: sid }).then(r => {
    if (r) toast(state.demo ? `Demo mode: ${f.name}'s Steam profile isn't really opened` : `Opening ${f.name}'s profile in Steam…`, 'ok');
  });
}

/* What to tell you when the friends list can't be shown. */
function friendsProblem(fr) {
  switch (friendsStatus(fr)) {
    case 'ok': case 'off': return null;
    case 'no_key': return { icon: I.plus, short: 'Show your Steam friends here', text: 'See which friends are online and what they\'re playing. It needs a free Steam Web API key.', btn: ['settings', 'Set it up'] };
    case 'private': return { icon: I.warn, short: 'Your friends list is private', text: 'Your Steam friends list is private, so Steam won\'t share it. In Steam\'s privacy settings, set Friends list to Public.', btn: ['privacy', 'Open privacy settings'] };
    case 'bad_key': return { icon: I.warn, short: 'Steam didn\'t accept your key', text: 'Steam didn\'t accept your Web API key. Copy it again from steamcommunity.com/dev/apikey.', btn: ['settings', 'Fix it in Settings'] };
    case 'no_account': return { icon: I.warn, short: 'No Steam account found', text: 'Game Hub couldn\'t find a Steam account on this PC. Paste your Steam profile link in Settings.', btn: ['settings', 'Add your profile'] };
    case 'offline': return { icon: I.warn, short: 'Couldn\'t reach Steam', text: 'Couldn\'t reach Steam. Game Hub tries again in a minute.' };
    case 'busy': return { icon: I.moon, short: 'Steam is busy', text: 'Steam is busy right now. Game Hub tries again soon.' };
    case 'error': return { icon: I.warn, short: 'Steam had a problem', text: 'Steam had a problem answering. Game Hub tries again soon.' };
    case 'loading': return { icon: '<span class="spinner sm"></span>', short: 'Asking Steam…', text: 'Asking Steam who\'s online…' };
    default: return { icon: I.warn, short: 'Steam friends aren\'t available', text: 'Steam friends aren\'t available right now. Game Hub tries again soon.' };
  }
}

function renderFriendsEverywhere() {
  renderDock();
  renderMe();
  if (state.page === 'library') {
    if (state.view === 'friends') renderLibrary();
    else {
      for (const el of $$('#grid .card')) {
        liveState(el, el.dataset.id);
        friendsMini(el, el.dataset.id);
      }
      for (const tr of $$('#list-body tr.lrow')) rowFriends(tr, tr.dataset.id);
    }
  }
  $('#filter option[value="friends"]').hidden = !friendsOn();
  if (state.page === 'game') updateGameLive();
  if (state.page === 'settings') updateFriendsStatus();
  if (!$('#pop').hidden) {
    renderPop();
    positionPop();
  }
}

/* ---- the dock on the right: who's online ---- */

function dockAv(f) {
  const g = f.game?.gid && gameById(f.game.gid);
  const tip = f.state === 'playing' ? `${f.name} · playing ${f.game.name}` : `${f.name} · ${STATE_TEXT[f.state] || 'Online'}`;
  const gm = f.state === 'playing' ? `<span class="gm" style="--h:${hue(f.game.name)}">${g ? iconImg(g) : I.play}</span>` : '';
  return `<button type="button" class="dock-av st-${esc(f.state)}" data-sid="${esc(f.id)}" data-tip="${esc(tip)}" aria-label="${esc(tip)}">${avatarHTML(f)}${gm}</button>`;
}

function renderDock() {
  const show = friendsOn() && state.loaded;
  body.classList.toggle('has-dock', show);
  $('#dock').hidden = !show;
  if (!show) return;
  const fr = state.friends;
  const problem = friendsProblem(fr);
  const awake = (fr?.friends || []).filter(f => f.state !== 'offline');
  const num = $('#dock-num');
  num.hidden = !fr?.playing;
  num.textContent = fr?.playing || '';
  $('#dock-head').dataset.tip = fr && fr.status === 'ok'
    ? `Friends · ${fr.playing} playing · ${fr.online} online` : 'Friends';
  let html;
  if (problem && (!fr || !(fr.friends || []).length)) {
    const setup = friendsStatus(fr) === 'no_key';
    html = `<button type="button" class="${setup ? 'dock-add' : 'dock-msg'}" data-dock="${setup ? 'setup' : 'msg'}" data-tip="${esc(problem.short)}" aria-label="${esc(problem.short)}">${problem.icon}</button>`;
  } else if (!awake.length) {
    html = `<button type="button" class="dock-msg" data-dock="msg" data-tip="No friends online right now" aria-label="No friends online right now">${I.moon}</button>`;
  } else {
    const list = $('#dock-list');
    const fit = Math.max(1, Math.floor(((list.clientHeight || 400) + 12) / 54));
    const shown = awake.length > fit ? awake.slice(0, fit - 1) : awake;
    html = shown.map(dockAv).join('') + (awake.length > shown.length
      ? `<button type="button" class="dock-more" data-dock="more" data-tip="${esc(`${awake.length - shown.length} more online`)}" aria-label="All friends">+${awake.length - shown.length}</button>` : '');
  }
  setHTML($('#dock-list'), html);
}

function renderMe() {
  const b = $('#me-btn');
  const me = state.friends?.me;
  const sig = me ? `${me.id}|${me.avatar}|${me.name}` : 'none';
  if (b.dataset.sig !== sig) {
    b.dataset.sig = sig;
    b.innerHTML = me ? avatarHTML(me) : I.user;
  }
  b.classList.toggle('online', !!me && me.state !== 'offline');
  b.hidden = !friendsOn();
  b.dataset.tip = me ? `${me.name} · Steam friends` : friendsReady() ? 'Steam friends' : 'Show your Steam friends';
}

/* ---- the friends list (a popover next to the dock) ---- */

let popAnchor = null;

function frRow(f) {
  const g = f.game?.gid && gameById(f.game.gid);
  const text = f.state === 'playing' ? `Playing ${f.game.name}` : STATE_TEXT[f.state] || 'Online';
  const gi = g ? `<span class="fr-gi" style="--h:${hue(g.name)}">${iconImg(g)}</span>` : f.state === 'playing' ? `<span class="fr-go">${I.ext}</span>` : '';
  const tip = g ? `Open ${g.name}` : 'Open their Steam profile';
  return `<button type="button" class="fr-row st-${esc(f.state)}" data-sid="${esc(f.id)}" data-tip="${esc(tip)}">` +
    `<span class="fr-av">${avatarHTML(f)}</span><span class="fr-text"><b>${esc(f.name)}</b><small>${esc(text)}</small></span>${gi}</button>`;
}

function renderPop() {
  const fr = state.friends;
  const list = fr?.friends || [];
  const problem = friendsProblem(fr);
  const playing = list.filter(f => f.state === 'playing');
  const online = list.filter(f => f.state !== 'playing' && f.state !== 'offline');
  const offline = list.filter(f => f.state === 'offline');
  const sub = fr && fr.status === 'ok' ? `${fr.playing} playing · ${fr.online} online` : '';
  let html = `<div class="pop-head"><h3>Friends</h3><small>${esc(sub)}</small>` +
    `<button type="button" class="btn ghost icon-only sm" data-pop="refresh" data-tip="Ask Steam again" aria-label="Refresh">${I.refresh}</button></div>`;
  if (problem) {
    html += `<div class="pop-msg"><span>${esc(problem.text)}</span>` +
      (problem.btn ? `<button type="button" class="btn sm" data-pop="${problem.btn[0]}">${esc(problem.btn[1])}</button>` : '') + '</div>';
  }
  if (playing.length) html += `<div class="pop-sec">Playing</div>${playing.map(frRow).join('')}`;
  if (online.length) html += `<div class="pop-sec">Online</div>${online.map(frRow).join('')}`;
  if (offline.length) {
    html += `<div class="pop-sec">Offline · ${offline.length}</div>${offline.slice(0, 40).map(frRow).join('')}` +
      (offline.length > 40 ? `<div class="pop-off">and ${offline.length - 40} more</div>` : '');
  }
  if (fr && fr.status === 'ok' && !list.length) html += '<div class="pop-msg">Your friends list is empty.</div>';
  html += `<div class="pop-foot"><button type="button" class="btn sm ghost" data-pop="settings">Friends settings</button>` +
    (fr?.me ? `<button type="button" class="btn sm ghost" data-sid="${esc(fr.me.id)}">Your profile</button>` : '') + '</div>';
  setHTML($('#pop'), html);
}

function positionPop() {
  const p = $('#pop');
  if (!popAnchor?.isConnected) return;
  const r = popAnchor.getBoundingClientRect();
  const w = p.offsetWidth, h = p.offsetHeight;
  let left, top;
  if (popAnchor.closest('.dock')) {
    left = r.left - w - 14;
    top = r.top - 8;
  } else {
    left = popAnchor.closest('.top-right') ? r.right - w : r.left;
    top = r.bottom + 10;
    if (top + h > innerHeight - 14) top = r.top - h - 10;
  }
  p.style.left = `${Math.max(14, Math.min(innerWidth - w - 14, left))}px`;
  p.style.top = `${Math.max(14, Math.min(innerHeight - h - 14, top))}px`;
}

function openPop(anchor) {
  popAnchor = anchor;
  closeMenu();
  renderPop();
  $('#pop').hidden = false;
  positionPop();
  $('#dock-head').classList.add('open');
  if (kbdMode || padMode) $('#pop .fr-row, #pop button')?.focus({ preventScroll: true });
  if (friendsOn() && (!state.friends || Date.now() / 1000 - (state.friends.updated || 0) > 50)) loadFriends();
}

function closePop(restoreFocus = false) {
  const p = $('#pop');
  if (p.hidden) return;
  p.hidden = true;
  $('#dock-head').classList.remove('open');
  if (restoreFocus && popAnchor?.isConnected) popAnchor.focus({ preventScroll: true });
  popAnchor = null;
}

function togglePop(anchor) {
  if (!$('#pop').hidden && popAnchor === anchor) closePop();
  else openPop(anchor);
}

/* ---------------- navigation (with real Back: Esc, mouse back button, controller B) ---------------- */

const scrollKey = () => (state.page === 'game' ? `g:${state.gameId}` : state.page === 'library' ? `l:${state.view}:${state.store}` : state.page);
const saveScroll = () => scrolls.set(scrollKey(), content.scrollTop);

/* Home shows what you're playing, else the game you played last. */
function featuredId() {
  for (const id of Object.keys(state.playing)) if (gameById(id)) return id;
  let best = null;
  for (const g of state.games) if (!g.hidden && g.last_played && (!best || g.last_played > best.last_played)) best = g;
  if (best) return best.id;
  const shown = state.games.filter(g => !g.hidden);
  return (sortGames(shown.filter(g => g.favorite), 'name')[0] || sortGames(shown, 'name')[0])?.id || null;
}

function go(page, opts = {}, replace = false) {
  const nav = {
    page, id: page === 'game' ? (opts.id ?? null) : null,
    view: opts.view ?? state.view, store: opts.store ?? state.store, section: opts.section || '',
  };
  if (!replace && !nav.section && page === state.page && nav.id === state.navId && nav.view === state.view && nav.store === state.store) {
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
  closePop();
  hideTip();
  const from = { page: state.page, id: state.gameId };
  state.page = PAGES.includes(nav.page) ? nav.page : 'game';
  state.navId = state.page === 'game' ? nav.id || null : null;
  state.view = nav.view || 'all';
  state.store = nav.store || '';
  if (state.page === 'game') state.gameId = state.navId || featuredId();
  render();
  if (state.page === 'settings') {
    renderSettings();
    loadSettings().then(() => {
      if (state.page !== 'settings') return;
      renderSettings();
      if (nav.section) jumpToSection(nav.section);
    });
  }
  content.scrollTop = fresh ? 0 : (scrolls.get(scrollKey()) || 0);
  onScroll(true);
  if (!fresh && state.page === 'library' && from.page === 'game' && (padMode || kbdMode)) {
    const sel = `[data-id="${CSS.escape(from.id || '')}"]`;
    ($(`#grid .card${sel}`) || $(`#list-body tr${sel}`))?.focus({ preventScroll: true });
  }
}

addEventListener('popstate', e => {
  saveScroll();
  show(e.state || { page: 'game' }, false);
});

function back() {
  if (state.page === 'library') {
    if (state.search) {
      clearSearch();
      return true;
    }
    if (state.store || state.view !== 'all') {
      setFilter(state.store ? { store: '' } : { view: 'all' });
      return true;
    }
  }
  if ((history.state?.idx || 0) > 0) {
    sound('back');
    history.back();
    return true;
  }
  if (state.page !== 'game' || state.navId) {
    sound('back');
    go('game', {}, true);
    return true;
  }
  return false;
}

function openGame(id, { replace = false } = {}) {
  if (!gameById(id)) return;
  sound('select');
  go('game', { id }, replace);
  if (padMode || kbdMode) requestAnimationFrame(() => $('#view-game .play-btn')?.focus({ preventScroll: true }));
}

/* Library filters change in place: Back clears them one at a time instead of stepping through each. */
function setFilter(changes) {
  const scrolled = content.scrollTop > 160;
  Object.assign(state, changes);
  history.replaceState({ ...(history.state || {}), page: 'library', view: state.view, store: state.store }, '');
  renderLibrary({ flip: !scrolled });
  if (scrolled) content.scrollTop = 0;
}

/* ---------------- rendering: the frame around every page ---------------- */

function render() {
  const p = state.page;
  body.dataset.page = p;
  for (const id of PAGES) $(`#view-${id}`).hidden = p !== id;
  if (state.loaded) $('#loading').hidden = state.ready || state.games.length > 0;
  renderRail();
  renderSwitcher();
  renderStatus();
  renderDock();
  if (p === 'game') renderGame();
  else {
    setSticky(false);
    if (p === 'library') renderLibrary();
    else if (p === 'launchers') renderLaunchers();
  }
}

function renderRail() {
  for (const b of $$('.rail [data-nav]')) {
    const on = b.dataset.nav === state.page;
    b.classList.toggle('active', on);
    if (on) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  }
  const running = state.launchers.filter(l => l.key !== 'custom' && l.installed && state.running[l.key]).length;
  const lc = $('#live-count');
  lc.hidden = !running;
  lc.textContent = running;
  $('.rail [data-nav="launchers"]').dataset.tip = running ? `Launchers · ${running} running` : 'Launchers';
}

/* ---- the quick switcher: round icons of what you play, the current game opened up with its name ---- */

function switcherList() {
  const shown = state.games.filter(g => !g.hidden);
  const out = [], seen = new Set();
  const add = g => {
    if (g && !g.hidden && !seen.has(g.id)) {
      seen.add(g.id);
      out.push(g);
    }
  };
  Object.keys(state.playing).forEach(id => add(gameById(id)));
  shown.filter(g => g.last_played).sort((a, b) => b.last_played - a.last_played).forEach(add);
  sortGames(shown.filter(g => g.favorite), 'name').forEach(add);
  if (out.length < 6) sortGames(shown, 'name').forEach(add);      // a new library: a few games to start with
  return out;
}

function swItem(g, active) {
  const sig = `${g.name}|${g.art_v}`;
  let it = swItems.get(g.id);
  if (!it || it.sig !== sig) {
    const el = document.createElement('button');
    el.type = 'button';
    el.className = 'sw-item';
    el.dataset.id = g.id;
    el.style.setProperty('--h', hue(g.name));
    el.innerHTML = `<span class="sw-ic">${esc(initial(g.name))}${iconImg(g)}</span><span class="sw-label">${esc(g.name)}</span>`;
    it = { sig, el };
    swItems.set(g.id, it);
  }
  const el = it.el;
  const live = !!state.playing[g.id];
  el.classList.toggle('active', active);
  el.classList.toggle('live', live);
  el.dataset.tip = active ? '' : live ? `${g.name} · playing now` : g.name;
  el.setAttribute('aria-label', g.name);
  if (active) el.setAttribute('aria-current', 'true');
  else el.removeAttribute('aria-current');
  return el;
}

function renderSwitcher() {
  const bar = $('#switcher');
  const cur = state.page === 'game' ? gameById(state.gameId) : null;
  const width = bar.clientWidth || 600;
  const room = Math.max(1, Math.floor((width - (cur ? 230 : 0)) / 54) + (cur ? 1 : 0));
  let list = switcherList().slice(0, room);
  if (cur && !list.includes(cur)) list = [cur, ...list.slice(0, room - 1)];
  syncChildren(bar, list.map(g => swItem(g, !!cur && g.id === cur.id)));
}

/* ---- the top right: what's running, a search box, and you ---- */

function renderStatus() {
  const chip = $('#now-chip');
  const pid = Object.keys(state.playing).find(id => gameById(id));
  const lid = pid ? null : [...launching.keys()].find(id => gameById(id));
  const id = pid || lid;
  if (!id) {
    chip.hidden = true;
  } else {
    const g = gameById(id);
    const p = state.playing[id];
    const sig = `${id}|${g.art_v}`;
    if (chip.dataset.sig !== sig) {
      chip.dataset.sig = sig;
      chip.innerHTML = `<span class="now-ic" style="--h:${hue(g.name)}">${iconImg(g)}</span><span class="nc-text"><b></b><small></small></span>`;
    }
    const what = pid ? (p.seconds >= 60 ? `Playing · ${fmtPlaytime(p.seconds)}` : 'Playing now') : 'Starting…';
    chip.dataset.id = id;
    chip.hidden = false;
    chip.classList.toggle('starting', !pid);
    $('b', chip).textContent = g.name;
    $('small', chip).textContent = what;
    chip.dataset.tip = `${g.name} · ${what}`;
    chip.setAttribute('aria-label', `${g.name}: ${what}`);
  }
  $('#scanning').hidden = !state.scanning;
  $('#lib-scanning').hidden = !state.scanning;
  renderMe();
}

/* Put exactly these nodes in this order, touching only what moved (keeps focus and loaded pictures). */
function syncChildren(parent, nodes) {
  nodes.forEach((n, i) => {
    const cur = parent.children[i];
    if (cur !== n) parent.insertBefore(n, cur || null);
  });
  while (parent.children.length > nodes.length) parent.lastElementChild.remove();
}

/* Cards glide to their new places when the filter changes (FLIP: first, last, invert, play). */
function flip(container, mutate, animate) {
  if (!animate || reduceMotion.matches || container.hidden || !container.isConnected) {
    mutate();
    return;
  }
  const vh = innerHeight;
  const before = new Map();
  for (const el of container.children) {
    const r = el.getBoundingClientRect();
    if (r.bottom > -60 && r.top < vh + 60) before.set(el, r);
  }
  mutate();
  if (before.size > 200) return;
  let n = 0;
  for (const el of container.children) {
    const r = el.getBoundingClientRect();
    if (r.bottom < -60 || r.top > vh + 60) continue;
    if (++n > 200) break;
    const b = before.get(el);
    if (b) {
      const dx = b.left - r.left, dy = b.top - r.top;
      if (Math.abs(dx) > 1 || Math.abs(dy) > 1) {
        el.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: 'none' }], { duration: 360, easing: 'cubic-bezier(.2,.8,.2,1)' });
      }
    } else {
      el.animate([{ opacity: 0, transform: 'scale(.92)' }, { opacity: 1, transform: 'none' }],
        { duration: 300, delay: Math.min(160, n * 10), easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards' });
    }
  }
}

/* ---------------- the library ---------------- */

function viewGames(view) {
  if (view === 'hidden') return state.games.filter(g => g.hidden);
  const shown = state.games.filter(g => !g.hidden);
  if (view === 'favorites') return shown.filter(g => g.favorite);
  if (view === 'recent') return shown.filter(g => g.last_played || state.playing[g.id]);
  if (view === 'friends') return shown.filter(g => friendsOf(g.id).length);
  return shown;
}

function searched(list) {
  const q = norm(state.search);
  if (!q) return list;
  const words = q.split(' ');
  return list.filter(g => {
    g._hay = g._hay || norm(`${g.name} ${g.original_name} ${launcherOf(g.launcher).name}`);
    return words.every(w => g._hay.includes(w));
  });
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

const sortNow = () => (state.view === 'recent' ? 'recent' : state.sort);

function filteredGames() {
  const base = searched(viewGames(state.view));
  return sortGames(state.store ? base.filter(g => g.launcher === state.store) : base, sortNow());
}

function subText(g) {
  const when = sortNow() === 'playtime' && g.playtime ? `${fmtPlaytime(g.playtime)} played` : g.last_played ? ago(g.last_played) : '';
  return [pillName(g.launcher), when].filter(Boolean).join(' · ');
}

function buildCard(g) {
  const l = launcherOf(g.launcher);
  const el = document.createElement('div');
  el.className = 'card noart';
  el.tabIndex = 0;
  el.dataset.id = g.id;
  el.setAttribute('role', 'listitem');
  el.setAttribute('aria-label', g.name);
  el.style.setProperty('--lc', l.color);
  el.style.setProperty('--h', hue(g.name));
  el.innerHTML =
    `<div class="fallback" data-short="${esc(initial(g.name))}"><span>${esc(g.name)}</span></div>` +
    `<div class="art"><div class="bg"></div><img data-role="cover" alt="" loading="lazy" decoding="async" draggable="false" src="${artUrl(g, 'cover')}"></div>` +
    '<div class="shade"></div>' +
    `<div class="badges"><span class="store-badge" data-tip="${esc(storeName(g.launcher))}">${esc(l.short)}</span>` +
    '<span class="state-badge"></span><span class="fr-mini" hidden></span></div>' +
    `<div class="meta"><div class="name">${esc(g.name)}</div><div class="sub"></div></div>` +
    `<button type="button" class="play" data-act="play" tabindex="-1" aria-label="Play ${esc(g.name)}">${I.play}</button>` +
    `<button type="button" class="fav-btn" data-act="fav" tabindex="-1">${I.star}</button>` +
    `<button type="button" class="more-btn" data-act="menu" tabindex="-1" data-tip="More" aria-label="More options for ${esc(g.name)}">${I.more}</button>`;
  return el;
}

function liveState(el, id) {
  const p = state.playing[id];
  const starting = !p && launching.has(id);
  el.classList.toggle('playing', !!p);
  el.classList.toggle('launching', starting);
  const badge = $('.state-badge', el);
  const roomy = !friendsOf(id).length;          // friends playing it get the room next to the badge
  if (badge) badge.textContent = p ? (p.seconds >= 60 && roomy ? `Playing · ${fmtPlaytime(p.seconds)}` : 'Playing') : starting ? 'Starting…' : '';
}

function friendsMini(el, id) {
  const fs = friendsOf(id);
  const box = $('.fr-mini', el);
  if (!box) return;
  const sig = fs.map(f => f.id + f.avatar).join();
  if (box.dataset.sig === sig) return;
  box.dataset.sig = sig;
  box.hidden = !fs.length;
  box.innerHTML = fs.slice(0, 3).map(avatarHTML).join('') + (fs.length > 3 ? `<b>+${fs.length - 3}</b>` : '');
  box.dataset.tip = friendsSentence(fs);
}

function updateCard(el, g) {
  const fav = $('.fav-btn', el);
  fav.classList.toggle('on', g.favorite);
  fav.dataset.tip = g.favorite ? 'Remove from favorites' : 'Add to favorites';
  fav.setAttribute('aria-label', fav.dataset.tip);
  fav.setAttribute('aria-pressed', String(g.favorite));
  $('.sub', el).textContent = subText(g);
  liveState(el, g.id);
  friendsMini(el, g.id);
}

function cardFor(g) {
  const sig = `${g.name}|${g.art_v}|${g.launcher}`;
  let c = cards.get(g.id);
  if (!c || c.sig !== sig) {
    c = { sig, el: buildCard(g) };
    cards.set(g.id, c);
  }
  updateCard(c.el, g);
  return c.el;
}

function buildRow(g) {
  const tr = document.createElement('tr');
  tr.className = 'lrow';
  tr.tabIndex = 0;
  tr.dataset.id = g.id;
  tr.style.setProperty('--h', hue(g.name));
  tr.style.setProperty('--lc', launcherOf(g.launcher).color);
  tr.innerHTML =
    `<td class="c-art"><span class="thumb"><img data-role="thumb" alt="" loading="lazy" decoding="async" draggable="false" src="${artUrl(g, 'cover')}"></span></td>` +
    `<td class="t-name"><span class="n">${esc(g.name)}</span><span class="star" hidden>★</span><span class="now" hidden></span><span class="fr"></span></td>` +
    `<td class="c-l"><span class="lpill"><i></i>${esc(pillName(g.launcher))}</span></td>` +
    '<td class="c-n"></td><td class="c-d"></td>' +
    `<td class="c-act"><button type="button" class="row-play" data-act="play" tabindex="-1" aria-label="Play ${esc(g.name)}">${I.play}</button></td>`;
  return tr;
}

function rowFriends(tr, id) {
  const fs = friendsOf(id);
  const box = $('.fr', tr);
  setHTML(box, fs.slice(0, 3).map(avatarHTML).join(''));
  box.dataset.tip = friendsSentence(fs);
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
  rowFriends(tr, g.id);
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

function keepFocus(container, fn) {
  const a = document.activeElement;
  let sel = null;
  if (a && a !== document.body && container.contains(a)) {
    for (const attr of ['data-set', 'data-sact', 'data-theme-opt', 'data-accent', 'data-close-launcher', 'data-browse-set', 'data-store', 'data-wp', 'id']) {
      if (a.hasAttribute(attr)) {
        sel = `[${attr}="${CSS.escape(a.getAttribute(attr))}"]`;
        break;
      }
    }
  }
  fn();
  if (sel) container.querySelector(sel)?.focus({ preventScroll: true });
}

/* The launcher pills, each with how many games it has right now (the search and the Show filter count). */
function renderPills(base) {
  const counts = {};
  for (const g of base) counts[g.launcher] = (counts[g.launcher] || 0) + 1;
  const pool = state.view === 'hidden' ? state.games.filter(g => g.hidden) : state.games.filter(g => !g.hidden);
  const present = new Set(pool.map(g => g.launcher));
  if (state.store) present.add(state.store);
  const ls = state.launchers.filter(l => present.has(l.key));
  const pill = (key, name, color, n) =>
    `<button type="button" class="pill-btn${state.store === key ? ' on' : ''}${n ? '' : ' zero'}" data-store="${esc(key)}" aria-pressed="${state.store === key}"` +
    `${color ? ` style="--lc:${esc(color)}"` : ''}>${color ? '<i></i>' : ''}${esc(name)}<span class="pc">${n.toLocaleString()}</span></button>`;
  const html = pill('', 'All', '', base.length) + ls.map(l => pill(l.key, pillName(l.key), l.color, counts[l.key] || 0)).join('');
  const box = $('#pills');
  keepFocus(box, () => setHTML(box, html));
  box.hidden = ls.length < 2 && !state.store;
}

function renderLibrary({ flip: animate = false } = {}) {
  const base = searched(viewGames(state.view));
  const list = sortGames(state.store ? base.filter(g => g.launcher === state.store) : base, sortNow());
  const counted = state.loaded && (state.ready || state.games.length);
  const badge = $('#lib-count');
  badge.hidden = !counted;
  badge.textContent = list.length.toLocaleString();
  badge.setAttribute('aria-label', state.search ? plural(list.length, 'match', 'matches') : plural(list.length, 'game'));
  $('#filter').value = state.view;
  $('#sort').value = state.sort;
  $('#lib-scanning').hidden = !state.scanning;
  renderPills(base);
  const grid = $('#grid');
  const wrap = $('#list-wrap');
  grid.hidden = state.layout !== 'grid' || !list.length;
  wrap.hidden = state.layout !== 'list' || !list.length;
  if (state.layout === 'grid') {
    flip(grid, () => syncChildren(grid, list.map(cardFor)), animate);
  } else {
    const tb = $('#list-body');
    flip(tb, () => syncChildren(tb, list.map(rowFor)), animate);
    for (const b of $$('#list th [data-sort]')) b.classList.toggle('on', b.dataset.sort === sortNow());
  }
  renderEmpty(list);
}

function emptyHTML(kind) {
  const btn = (a, label, primary) => `<button type="button" class="btn${primary ? ' primary' : ''}" data-empty="${a}">${esc(label)}</button>`;
  if (kind === 'none') {
    return '<div class="empty"><h2>No games found yet</h2><p>Game Hub looks in Steam, Epic, GOG, EA, Ubisoft, Battle.net, Riot, Rockstar, Amazon and Xbox. Install a game there, or add any game yourself.</p>' +
      `<div class="btns">${btn('rescan', 'Look again')}${btn('add', 'Add game', true)}</div></div>`;
  }
  return '';
}

function renderEmpty(list) {
  const e = $('#empty');
  if (list.length || !state.loaded || (!state.ready && !state.games.length)) {
    e.hidden = true;
    return;
  }
  const btn = (a, label, primary) => `<button type="button" class="btn${primary ? ' primary' : ''}" data-empty="${a}">${esc(label)}</button>`;
  let html;
  if (state.search) {
    html = `<h2>No games match “${esc(state.search)}”</h2><p>Check the spelling, or add the game yourself if Game Hub didn't find it.</p>` +
      `<div class="btns">${btn('clear', 'Clear search')}${btn('add', 'Add game', true)}</div>`;
  } else if (!state.games.length) {
    setHTML(e, emptyHTML('none'));
    e.hidden = false;
    return;
  } else if (state.store) {
    html = `<h2>No ${esc(pillName(state.store))} games here</h2><p>Nothing from this launcher matches the filter.</p><div class="btns">${btn('filters', 'Show all games')}</div>`;
  } else if (state.view === 'favorites') {
    html = '<h2>No favorites yet</h2><p>Click the star on a game to keep it here.</p>';
  } else if (state.view === 'recent') {
    html = '<h2>Nothing played yet</h2><p>Games you play show up here, even ones you start from somewhere else while Game Hub is running.</p>';
  } else if (state.view === 'friends') {
    html = friendsReady()
      ? "<h2>None of your friends are playing your games</h2><p>When a Steam friend plays a game you have, it shows up here.</p>"
      : `<h2>See what your friends are playing</h2><p>Connect your Steam friends list in Settings.</p><div class="btns">${btn('friends', 'Set it up', true)}</div>`;
  } else if (state.view === 'hidden') {
    html = "<h2>No hidden games</h2><p>Hide tools, test servers and things you never play from a game's ⋯ menu.</p>";
  } else {
    html = '<h2>No games here</h2><p>Nothing matches right now.</p>';
  }
  setHTML(e, `<div>${html}</div>`);
  e.hidden = false;
}

/* After every status check: playing / starting badges, the switcher, launcher states. */
function updateLive() {
  if (state.page === 'library') {
    for (const el of $$('#grid .card')) liveState(el, el.dataset.id);
    for (const tr of $$('#list-body tr.lrow')) {
      const g = gameById(tr.dataset.id);
      if (g) updateRow(tr, g);
    }
  }
  renderRail();
  renderSwitcher();
  renderStatus();
  if (state.page === 'launchers') renderLaunchers();
  if (state.page === 'game') updateGameLive();
}

/* ---------------- pictures: one place decides what to show when a picture loads or is missing ---------------- */

function imgLoaded(img) {
  const role = img.dataset.role;
  if (role === 'cover') {
    const art = img.parentElement;
    const wide = img.naturalWidth > img.naturalHeight * 1.1;     // a wide picture in a tall slot
    art.classList.toggle('wide', wide);
    $('.bg', art).style.backgroundImage = wide ? `url("${img.src}")` : '';
    img.closest('.card')?.classList.replace('noart', 'hasart');
  } else if (role === 'glogo') {
    img.hidden = false;
    $('#view-game .g-title')?.classList.add('sr-only');
  }
  img.classList.add('ok');
}

function imgFailed(img) {
  const role = img.dataset.role;
  if (role === 'ic' && !img.dataset.fell) {          // no square icon: use the middle of the cover
    const g = gameById(img.dataset.gid);
    if (g) {
      img.dataset.fell = '1';
      img.src = artUrl(g, 'cover');
      return;
    }
  }
  if (role === 'glogo') $('#view-game .g-title')?.classList.remove('sr-only');
  img.hidden = true;
}

document.addEventListener('load', e => { if (e.target.tagName === 'IMG' && e.target.dataset.role) imgLoaded(e.target); }, true);
document.addEventListener('error', e => { if (e.target.tagName === 'IMG' && e.target.dataset.role) imgFailed(e.target); }, true);

/* The Play button takes its color from the cover. */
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

function setTint(rgb) {
  $('#view-game').style.setProperty('--tint', rgb);
  $('#sticky').style.setProperty('--tint', rgb);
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
      if (state.page === 'game' && state.gameId === g.id) setTint(rgb);
    } catch { /* no canvas */ }
  };
  img.src = artUrl(g, 'cover');
}

/* ---------------- the backdrop: the game's art fills the window and fades from game to game ---------------- */

const bd = { imgs: $$('.bd-img', backdropEl), front: 0, key: '', seq: 0 };

function preload(src) {
  return new Promise((resolve, reject) => {
    const im = new Image();
    im.decoding = 'async';
    im.onload = () => (im.decode ? im.decode().catch(() => {}) : Promise.resolve()).then(() => resolve(src));
    im.onerror = reject;
    im.src = src;
  });
}

function setBackdrop(g) {
  const key = g ? `${g.id}|${g.art_v}` : '';
  if (key === bd.key) return;
  bd.key = key;
  const seq = ++bd.seq;
  backdropEl.style.setProperty('--h', g ? hue(g.name) : 250);
  if (!g) {
    showBackdrop('', false, seq);
    return;
  }
  preload(artUrl(g, 'hero'))
    .then(src => showBackdrop(src, false, seq))
    .catch(() => preload(artUrl(g, 'cover'))                     // no background picture: the cover, blurred
      .then(src => showBackdrop(src, true, seq))
      .catch(() => showBackdrop('', false, seq)));
}

function showBackdrop(src, soft, seq) {
  if (seq !== bd.seq) return;                                    // you've already moved on to another game
  const cur = bd.imgs[bd.front], next = bd.imgs[1 - bd.front];
  backdropEl.classList.toggle('empty', !src);
  if (!src) {
    cur.classList.remove('on');
    next.classList.remove('on');
    return;
  }
  next.src = src;
  next.classList.toggle('soft', soft);
  bd.front = 1 - bd.front;
  requestAnimationFrame(() => {
    next.classList.add('on');
    cur.classList.remove('on');
  });
}

/* ---------------- the game page ---------------- */

function renderGame() {
  const sec = $('#view-game');
  const g = gameById(state.gameId);
  if (!g) {
    setBackdrop(null);
    setSticky(false);
    sec.dataset.sig = '';
    let html = '';
    if (state.loaded && (state.ready || state.games.length)) {
      html = !state.games.length ? emptyHTML('none')
        : state.navId ? "<div class=\"empty\"><h2>This game isn't in your library anymore</h2><p>It may have been uninstalled.</p><div class=\"btns\"><button type=\"button\" class=\"btn\" data-empty=\"library\">Go to your library</button></div></div>"
          : '<div class="empty"><h2>Nothing to show here</h2><p>All your games are hidden.</p><div class="btns"><button type="button" class="btn" data-empty="library">Go to your library</button></div></div>';
    }
    setHTML(sec, html);
    return;
  }
  sec._html = null;
  const sig = [g.id, g.name, g.launcher, g.profiles.map(p => p.id + p.name).join(',')].join('|');
  if (sec.dataset.sig !== sig) {
    sec.dataset.sig = sig;
    buildGame(sec, g);
  }
  syncGameArt(sec, g);
  setBackdrop(g);
  updateGameLive();
  const want = `${g.id}|${state.rev}`;
  if (state.detailKey !== want) {
    state.detailKey = want;
    loadGameExtra(g.id);
  } else {
    renderGameExtra();
  }
}

function buildGame(sec, g) {
  const play = `<button type="button" class="play-btn" data-act="play">${I.play}<span>Play</span></button>`;
  sec.dataset.art = '';
  sec.innerHTML = `
    <div class="g-top">
      <div class="g-hero">
        <div class="g-pills" id="g-pills"></div>
        <img class="g-logo" data-role="glogo" alt="" draggable="false" hidden>
        <h1 class="g-title">${esc(g.name)}</h1>
        <p class="g-summary" id="g-summary" hidden></p>
        <div class="g-actions">
          ${g.profiles.length ? `<div class="split">${play}<button type="button" class="play-more" data-act="profiles" data-tip="Launch profiles" aria-label="Choose how to start it">${I.chev}</button></div>` : play}
          <button type="button" class="fav-pill glass" data-act="fav">${I.star}<span>Favorite</span></button>
          <button type="button" class="round glass" data-act="edit" data-tip="Edit name, artwork and launch options" aria-label="Edit">${I.pencil}</button>
          <button type="button" class="round glass" data-act="menu" data-tip="More" aria-label="More options">${I.more}</button>
        </div>
        <button type="button" class="g-friends" id="g-friends" data-act="friends" hidden></button>
      </div>
    </div>
    <div class="g-below">
      <div class="g-cols">
        <section class="about" id="g-about">
          <h2 class="label">About</h2>
          <div class="about-text"><div class="skel line"></div><div class="skel line"></div><div class="skel line"></div><div class="skel line"></div></div>
        </section>
        <section><h2 class="label">Details</h2><dl class="kv-grid panel" id="g-kv"></dl></section>
      </div>
      <section id="g-shots" hidden><h2 class="label">Screenshots</h2><div class="shots" id="g-shots-row"></div></section>
      <section id="g-wall"><h2 class="label">Customize wallpaper</h2><div class="wp-row" id="g-wp"></div></section>
      <div class="g-cols">
        <section><h2 class="label">Recent sessions</h2><ul class="sessions panel" id="g-sessions"><li class="muted">Loading…</li></ul></section>
        <section><h2 class="label">On this PC</h2><dl class="kv-grid panel" id="g-tech"></dl></section>
      </div>
    </div>`;
  const st = $('#sticky');
  st.dataset.id = g.id;
  st.innerHTML = `<span class="st-ic" style="--h:${hue(g.name)}">${iconImg(g)}</span>` +
    `<span class="st-text"><b>${esc(g.name)}</b><small></small></span>` +
    `<button type="button" class="play-btn" data-act="play">${I.play}<span>Play</span></button>` +
    `<button type="button" class="round" data-act="folder" data-tip="Open folder" aria-label="Open folder">${I.folder}</button>` +
    `<button type="button" class="round" data-act="menu" data-tip="More" aria-label="More options">${I.more}</button>`;
}

/* New artwork for the same game: swap the pictures in place, no rebuild. */
function syncGameArt(sec, g) {
  if (sec.dataset.art === g.art_v) return;
  sec.dataset.art = g.art_v;
  const logo = $('.g-logo', sec);
  if (logo) {
    logo.dataset.fell = '';
    logo.src = artUrl(g, 'logo');
  }
  const ic = $('#sticky .st-ic img');
  if (ic) {
    ic.dataset.fell = '';
    ic.hidden = false;
    ic.src = artUrl(g, 'icon');
  }
  setTint(tints.get(`${g.id}|${g.art_v}`) || hexToTriple(launcherOf(g.launcher).color));
  extractTint(g);
}

function updateGameLive() {
  const sec = $('#view-game');
  const g = gameById(state.gameId);
  if (!g || state.page !== 'game' || !$('.g-top', sec)) return;
  const p = state.playing[g.id];
  const starting = !p && launching.has(g.id);
  for (const btn of [...$$('.play-btn', sec), ...$$('#sticky .play-btn')]) {
    btn.classList.toggle('playing', !!p);
    btn.classList.toggle('launching', starting);
    $('span', btn).textContent = p ? (p.seconds >= 60 ? `Playing · ${fmtPlaytime(p.seconds)}` : 'Playing') : starting ? 'Starting…' : 'Play';
  }
  const fav = $('.fav-pill', sec);
  fav.classList.toggle('on', g.favorite);
  $('span', fav).textContent = g.favorite ? 'Favorited' : 'Favorite';
  fav.setAttribute('aria-pressed', String(g.favorite));
  fav.dataset.tip = g.favorite ? 'Remove from favorites' : 'Add to favorites';

  const m = state.metas.get(g.id);
  const l = launcherOf(g.launcher);
  const total = g.playtime + (p ? p.seconds : 0);
  setHTML($('#g-pills'), [
    `<span class="mpill" style="--lc:${esc(l.color)}"><i></i>${esc(storeName(g.launcher))}</span>`,
    ...(m?.status === 'ok' ? m.genres.slice(0, 2) : []).map(x => `<span class="mpill">${esc(x)}</span>`),
    p ? '<span class="mpill live"><i></i>Playing now</span>' : starting ? '<span class="mpill">Starting…</span>'
      : g.last_played ? `<span class="mpill">Played ${esc(ago(g.last_played))}</span>` : '',
    total ? `<span class="mpill">${esc(fmtPlaytime(total))} played</span>` : '',
  ].join(''));

  const fs = friendsOf(g.id);
  const fb = $('#g-friends');
  fb.hidden = !fs.length;
  setHTML(fb, fs.length ? `<span class="av-stack">${fs.slice(0, 4).map(avatarHTML).join('')}</span><span class="gf-dot"></span><span>${friendsSentence(fs, true)}</span>` : '');
  fb.dataset.tip = fs.length ? 'See who' : '';

  const st = $('#sticky');
  if (st.dataset.id === g.id) {
    const small = $('small', st);
    small.textContent = p ? `Playing now${total >= 60 ? ` · ${fmtPlaytime(total)} in all` : ''}`
      : [storeName(g.launcher), g.playtime ? `${fmtPlaytime(g.playtime)} played` : ''].filter(Boolean).join(' · ');
    small.classList.toggle('now-t', !!p);
    $('[data-act="folder"]', st).hidden = !g.install_dir;
  }
  renderKv(g, m);
}

function loadGameExtra(id) {
  api(`/api/game?id=${encodeURIComponent(id)}`).then(d => {
    if (state.gameId !== id) return;
    state.detail = d;
    renderGameExtra();
  }, err => {
    if (state.gameId !== id) return;
    state.detail = null;
    renderGameExtra(err.message);
  });
  const known = state.metas.get(id);
  if (!known || known.status === 'offline' || Date.now() - known._at > 10 * 60000) {
    api(`/api/meta?id=${encodeURIComponent(id)}`).catch(() => ({ status: 'offline' })).then(m => {
      m._at = Date.now();
      state.metas.set(id, m);
      if (state.gameId === id && state.page === 'game') {
        renderGameExtra();
        updateGameLive();
      }
    });
  }
  renderGameExtra();
}

function renderGameExtra(error) {
  const g = gameById(state.gameId);
  if (!g || !$('#g-about')) return;
  const m = state.metas.get(g.id);
  const d = state.detail && state.detail.id === g.id ? state.detail : null;
  const sum = $('#g-summary');
  const text = m?.status === 'ok' ? m.summary : '';
  sum.hidden = !text;
  sum.textContent = text;
  renderAbout(g, m);
  renderKv(g, m);
  renderShots(g, m);
  renderWallpapers(g, m);
  renderSessions(d, error);
  renderTech(d);
}

function renderAbout(g, m) {
  const sec = $('#g-about');
  if (!m) return;                        // still asking: the placeholder lines stay
  sec.hidden = m.status === 'off';
  const key = `${g.id}|${m.status}|${m._at}`;
  if (sec.dataset.key === key) return;
  sec.dataset.key = key;
  let html, long = false;
  if (m.status === 'ok' && (m.about || m.summary)) {
    const text = m.about || m.summary;
    long = text.length > 650;
    html = text.split(/\n{2,}/).map(p => `<p>${esc(p)}</p>`).join('');
  } else if (m.status === 'offline') {
    html = "<p class=\"g-note\">Couldn't load this game's description. Game Hub tries again the next time you open it.</p>";
  } else {
    html = "<p class=\"g-note\">The Steam store doesn't sell this game, so there's no description to show.</p>";
  }
  const feats = m.status === 'ok' && m.features.length ? `<div class="feat">${m.features.map(f => `<span>${esc(f)}</span>`).join('')}</div>` : '';
  sec.classList.toggle('clamp', long);
  sec.classList.remove('open');
  sec.innerHTML = `<h2 class="label">About</h2><div class="about-text">${html}</div>` +
    (long ? '<button type="button" class="link read-more" data-act="more-about">Read more</button>' : '') + feats;
}

function renderKv(g, m) {
  const dl = $('#g-kv');
  if (!dl || !g) return;
  const p = state.playing[g.id];
  const ok = m?.status === 'ok';
  const total = g.playtime + (p ? p.seconds : 0);
  const storeLink = g.steam_appid || (ok && m.appid)
    ? ' <span class="sub">·</span> <button type="button" class="link" data-act="store">Store page</button>' : '';
  const loading = '<span class="sub">…</span>';
  const rows = [
    ['Developer', ok ? esc(m.developers.join(', ') || '—') : m ? null : loading],
    ok && m.publishers.length && m.publishers.join() !== m.developers.join() ? ['Publisher', esc(m.publishers.join(', '))] : null,
    ok && m.genres.length ? ['Genre', esc(m.genres.join(', '))] : null,
    ok && m.release ? ['Released', esc(m.release) + (m.coming_soon ? ' <span class="sub">(coming soon)</span>' : '')] : null,
    ['Store', esc(storeName(g.launcher)) + storeLink],
    ['Playtime', total ? `${esc(fmtPlaytime(total))}${g.sessions ? ` <span class="sub">· ${plural(g.sessions, 'session')}</span>` : ''}` : '<span class="sub">None yet</span>'],
    ['Last played', p ? '<span class="now-t">Playing now</span>' : g.last_played ? esc(ago(g.last_played)) : '<span class="sub">Never</span>'],
    ok && (m.rating || m.metacritic) ? ['Rating', [m.rating && esc(m.rating), m.metacritic && `Metacritic ${esc(m.metacritic)}`].filter(Boolean).join(' <span class="sub">·</span> ')] : null,
  ].filter(r => r && r[1] !== null);
  setHTML(dl, rows.map(([k, v]) => `<div class="kv"><dt>${esc(k)}</dt><dd>${v}</dd></div>`).join(''));
}

function renderShots(g, m) {
  const sec = $('#g-shots');
  const n = m?.status === 'ok' ? m.shots : 0;
  sec.hidden = !n;
  setHTML($('#g-shots-row'), Array.from({ length: n }, (_, i) =>
    `<button type="button" class="shot" data-shot-open="${i}" aria-label="Screenshot ${i + 1}">` +
    `<img data-role="shot" alt="" loading="lazy" decoding="async" draggable="false" src="${esc(shotUrl(g, i, 'thumb'))}"></button>`).join(''));
}

function wallpaperChoice(g, m) {
  if (!g.edits.hero) return 'default';
  return m?.wallpaper && m.wallpaper !== 'default' ? m.wallpaper : 'custom';
}

function renderWallpapers(g, m) {
  const n = m?.status === 'ok' ? m.shots : 0;
  const choice = wallpaperChoice(g, m);
  const tile = (key, label, src) =>
    `<button type="button" class="wp-tile${choice === key ? ' on' : ''}" data-wp="${key}" aria-pressed="${choice === key}">` +
    `${src ? `<img data-role="wp" alt="" loading="lazy" decoding="async" draggable="false" src="${esc(src)}">` : ''}<span class="wp-name">${esc(label)}</span></button>`;
  const html = tile('default', 'Default', imgUrl('hero', { id: g.id, auto: 1, v: g.art_v || '' })) +
    Array.from({ length: n }, (_, i) => tile(`shot:${i}`, `Screenshot ${i + 1}`, shotUrl(g, i, 'thumb'))).join('') +
    (choice === 'custom' ? tile('custom', 'Your picture', artUrl(g, 'hero')) : '') +
    `<button type="button" class="wp-tile add" data-wp="add"><span>${I.plus}Custom…</span></button>`;
  const row = $('#g-wp');
  keepFocus(row, () => setHTML(row, html));
}

function renderSessions(d, error) {
  const ul = $('#g-sessions');
  if (!ul) return;
  if (!d) {
    setHTML(ul, `<li class="muted">${esc(error || 'Loading…')}</li>`);
    return;
  }
  const hist = d.history || [];
  setHTML(ul, hist.length
    ? hist.slice(0, 6).map(h => `<li><span>${esc(fmtWhen(h.start))}</span><span>${esc(fmtDur(h.seconds))}</span></li>`).join('')
    : '<li class="muted">No sessions yet. Game Hub counts the time while a game runs, even if you start it somewhere else.</li>');
}

function renderTech(d) {
  const dl = $('#g-tech');
  if (!dl) return;
  if (!d) {
    setHTML(dl, '<div class="kv"><dt>Starts with</dt><dd><span class="sub">…</span></dd></div>');
    return;
  }
  const rows = [
    ['Starts with', `<code>${esc(d.launch_desc)}</code>`],
    d.profiles.length ? ['Profiles', esc(d.profiles.map(p => p.name).join(', '))] : null,
    ['Folder', d.install_dir ? `<code>${esc(d.install_dir)}</code>${d.folder_exists ? ' <button type="button" class="link" data-act="folder">Open</button>' : ''}` : '<span class="sub">Unknown</span>'],
    d.found_in ? ['Found in', /[\\/]/.test(d.found_in) ? `<code>${esc(d.found_in)}</code>` : esc(d.found_in)] : null,
    d.steam_appid ? ['Steam app', esc(d.steam_appid)] : null,
    ['Something off?', '<button type="button" class="link" data-act="inspect">Inspect this game</button>'],
  ].filter(Boolean);
  setHTML(dl, rows.map(([k, v]) => `<div class="kv"><dt>${esc(k)}</dt><dd>${v}</dd></div>`).join(''));
}

/* ---- scrolling: the art dims, the title drifts up, and a compact header takes over ---- */

let scrollRaf = 0;
function onScroll(now) {
  const run = () => {
    scrollRaf = 0;
    const y = content.scrollTop;
    body.classList.toggle('scrolled', y > 8);
    if (state.page === 'game') {
      const top = $('#view-game .g-top');
      const fold = top ? top.offsetHeight : innerHeight;
      const sp = Math.min(1, Math.max(0, y / (fold * 0.8))).toFixed(3);
      backdropEl.style.setProperty('--sp', sp);
      $('#view-game').style.setProperty('--sp', sp);
      setSticky(!!top && y > fold - 110);
    } else {
      backdropEl.style.setProperty('--sp', '0');
      setSticky(false);
    }
  };
  if (now === true) {
    cancelAnimationFrame(scrollRaf);
    run();
  } else if (!scrollRaf) {
    scrollRaf = requestAnimationFrame(run);
  }
}

function setSticky(show) {
  const st = $('#sticky');
  if (st.classList.contains('show') === show && st.inert === !show) return;
  st.classList.toggle('show', show);
  st.inert = !show;
  st.setAttribute('aria-hidden', String(!show));
}

/* ---------------- the launchers page ---------------- */

function launcherTile(l) {
  const on = !!state.running[l.key];
  const busy = launcherBusy.has(l.key) ? ' disabled' : '';
  const meta = l.installed ? `<span class="status${on ? ' on' : ''}">${on ? 'Running' : 'Not running'}</span>` : '<span>Not installed</span>';
  const games = l.games ? `<button type="button" class="link" data-view-launcher="${esc(l.key)}">${plural(l.games, 'game')}</button>` : '';
  const actions = l.installed
    ? `<div class="lactions"><button type="button" class="btn sm" data-lact="open" data-key="${esc(l.key)}"${busy}>Open</button>` +
      (on ? `<button type="button" class="btn sm danger" data-lact="close" data-key="${esc(l.key)}"${busy}>Close</button>` : '') + '</div>'
    : '';
  return `<div class="ltile${l.installed ? '' : ' missing'}${on ? ' on' : ''}" style="--lc:${esc(l.color)}"><div class="badge">${esc(l.short)}</div>` +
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
    `<button type="button" class="link" data-goto="launchers">${s.auto_close ? 'Change' : 'Close them automatically after playing'}</button>`);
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

/* ---------------- the settings page ---------------- */

const toggleRow = (key, on, title, sub = '', cls = '', disabled = false) =>
  `<label class="srow ${cls}"><div class="stext"><b>${title}</b>${sub ? `<small>${sub}</small>` : ''}</div>` +
  `<div class="ctl"><span class="switch"><input type="checkbox" data-set="${key}"${on ? ' checked' : ''}${disabled ? ' disabled' : ''}><span></span></span></div></label>`;
const ctlRow = (title, sub, ctl, cls = '') =>
  `<div class="srow ${cls}"><div class="stext"><b>${title}</b>${sub ? `<small>${sub}</small>` : ''}</div><div class="ctl">${ctl}</div></div>`;

const STEAM_KEY_URL = 'https://steamcommunity.com/dev/apikey';
const STEAM_PRIVACY_URL = 'https://steamcommunity.com/my/edit/settings';

/* The Status line in Settings → Steam friends (updated in place, so typing in the boxes above is never lost). */
function friendsStatusHTML() {
  const fr = state.friends;
  const sum = state.info?.friends || {};
  const status = fr ? friendsStatus(fr) : !friendsOn() ? 'off' : sum.status && sum.status !== 'unknown' ? sum.status : friendsStatus(null);
  const me = fr ? fr.me : null;
  const meName = me?.name || sum.me || '';
  const count = fr ? (fr.friends || []).length : sum.count || 0;
  const online = fr ? fr.online || 0 : sum.online || 0;
  const playing = fr ? fr.playing || 0 : sum.playing || 0;
  let text;
  if (status === 'ok') {
    text = `<span class="ok-t">Connected</span>${meName ? ` as <b>${esc(meName)}</b>` : ''} · ${plural(count, 'friend')}, ${online.toLocaleString()} online, ${playing.toLocaleString()} playing` +
      (state.demo ? ' <span class="muted">(made-up demo friends)</span>' : '');
  } else if (status === 'off') {
    text = 'Turned off.';
  } else if (status === 'no_key') {
    text = 'Add your key above to see your friends.';
  } else if (status === 'loading') {
    text = 'Asking Steam…';
  } else {
    text = `<span class="bad-t">${esc(friendsProblem({ status }).text)}</span>`;
  }
  return `${me ? avatarHTML(me) : ''}<span>${text}</span>`;
}

function updateFriendsStatus() {
  const el = $('#fr-status');
  if (el) setHTML(el, friendsStatusHTML());
}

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

  const fsum = info.friends || {};
  const fstat = friendsStatus(state.friends || (fsum.status && fsum.status !== 'unknown' ? fsum : null));
  const steamTag = !s.steam_key_set ? ''
    : fstat === 'bad_key' ? '<span class="tag bad">Key rejected</span>'
      : fstat === 'ok' || fstat === 'private' ? '<span class="tag ok">Working</span>' : '<span class="tag">Saved</span>';
  const local = fsum.accounts || [];
  const accSub = s.steam_id
    ? `Using the profile you entered.${fstat === 'no_account' ? " <span class=\"bad-t\">Steam couldn't find it: check the link.</span>" : ''}`
    : local.length
      ? `Found on this PC: <b>${esc(local[0].name)}</b>, the account last signed in to Steam. To use another one, paste its profile link.`
      : 'No Steam account found on this PC. Paste your profile link, like steamcommunity.com/id/yourname, or your SteamID64.';
  const friends = [
    toggleRow('friends', s.friends, 'Show your Steam friends',
      "Who's online and what they're playing: next to your games, on each game's page and in the bar on the right."),
    ctlRow(`Steam Web API key ${steamTag}`,
      'Free, from Steam. It asks for a domain name: type anything, like <code>localhost</code>. The key stays on this PC and only reads public profile info. ' +
      '<button type="button" class="link" data-sact="steam-key-site">Get a key (steamcommunity.com/dev/apikey)</button>',
      `<input type="password" id="steam-key" autocomplete="off" spellcheck="false" placeholder="${s.steam_key_set ? esc(s.steam_key_hint || 'Key saved') : 'Paste your key'}" aria-label="Steam Web API key">` +
      '<button type="button" class="btn sm" data-sact="steam-key-save">Save</button>' +
      (s.steam_key_set ? '<button type="button" class="btn sm ghost" data-sact="steam-key-clear">Remove</button>' : '')),
    ctlRow('Your Steam profile', accSub,
      `<input type="text" id="steam-id" value="${esc(s.steam_id || '')}" spellcheck="false" autocomplete="off" placeholder="steamcommunity.com/id/yourname" aria-label="Your Steam profile link or SteamID64">` +
      '<button type="button" class="btn sm" data-sact="steam-id-save">Save</button>' +
      (s.steam_id ? `<button type="button" class="btn sm ghost" data-sact="steam-id-clear">${local.length ? "Use this PC's" : 'Clear'}</button>` : ''), 'col'),
    `<div class="srow"><div class="stext"><b>Status</b><div class="fr-status" id="fr-status">${friendsStatusHTML()}</div></div>` +
      '<div class="ctl"><button type="button" class="btn sm" data-sact="friends-check">Check now</button></div></div>',
    ctlRow('Privacy', 'Steam only shares your friends list when it is public: Edit Profile → Privacy Settings → Friends List → Public.',
      '<button type="button" class="btn sm" data-sact="steam-privacy">Open privacy settings</button>'),
  ].join('');

  const keyTag = { unknown: '<span class="tag">Saved</span>', ok: '<span class="tag ok">Working</span>', bad: '<span class="tag bad">Key rejected</span>' }[info.sgdb_status] || '';
  const artwork = [
    toggleRow('game_info', s.game_info, 'Game info from the Steam store',
      "Descriptions, developers, genres and screenshots on each game's page. Games from other launchers are matched by name."),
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
    `<button type="button" class="swatch${accent === c ? ' on' : ''}" data-accent="${c}" style="--c:${c || '#8b6cff'}" data-tip="${label}" aria-label="${label}" aria-pressed="${accent === c}"></button>`).join('') +
    `<input type="color" data-accent-custom value="${esc(accent || '#8b6cff')}" data-tip="Any color" aria-label="Pick any color">`;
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
    <section class="sgroup" id="s-general"><h2>General</h2>${general}</section>
    <section class="sgroup" id="s-launchers"><h2>Launchers</h2>${launchers}</section>
    <section class="sgroup" id="s-friends"><h2>Steam friends</h2>${friends}</section>
    <section class="sgroup" id="s-artwork"><h2>Artwork and game info</h2>${artwork}</section>
    <section class="sgroup" id="s-appearance"><h2>Appearance</h2>${appearance}</section>
    <section class="sgroup" id="s-scripts"><h2>Scripts</h2><p class="muted">Run a program or .bat file around every game: switch HDR on, close a chat app, start a recorder. Each game can also have its own (Edit → Advanced). Your script gets GAME_NAME, GAME_ID, LAUNCHER, INSTALL_DIR, PROFILE and SESSION_SECONDS.</p>
      ${scriptRow('script_before', 'Before any game starts')}${scriptRow('script_after', 'After you stop playing')}</section>
    <section class="sgroup" id="s-data"><h2>Your data</h2><p class="muted">Favorites, playtime, edits and settings. Put this folder in OneDrive or Dropbox to have the same library on every PC.</p>${data}</section>
    <section class="sgroup" id="s-about"><h2>About</h2>${about}</section>`;
  keepFocus(sec, () => setHTML(sec, html));
}

function jumpToSection(name) {
  const el = $(`#s-${CSS.escape(name)}`);
  if (!el) return;
  el.scrollIntoView({ block: 'start', behavior: reduceMotion.matches ? 'auto' : 'smooth' });
  el.classList.remove('flash');
  void el.offsetWidth;                       // restart the glow
  el.classList.add('flash');
  setTimeout(() => el.classList.remove('flash'), 1900);
  if (kbdMode || padMode) $('input, select, button', el)?.focus({ preventScroll: true });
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
  if (ok && ['friends', 'steam_key', 'steam_id'].some(k => k in changes)) {
    state.friends = null;                    // start over: a new key or account is a new list
    loadFriends(true);
  }
  if (ok && 'game_info' in changes) {
    state.metas.clear();
    state.detailKey = '';
  }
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
    loadFriends(true);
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
    if (state.page === 'game' && state.gameId === g.id) go('game', {}, true);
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
  const base = state.page === 'library' ? filteredGames() : viewGames('all');
  const pool = base.filter(g => !state.playing[g.id] && g.id !== state.gameId);
  const list = pool.length ? pool : viewGames('all');
  if (!list.length) return;
  const g = list[Math.floor(Math.random() * list.length)];
  openGame(g.id);
  toast(`How about ${g.name}?`);
}

function gameAction(g, a, btn) {
  switch (a) {
    case 'play': return play(g);
    case 'profiles': return toggleMenu(g, btn, 'profiles');
    case 'fav': return toggleFav(g);
    case 'edit': return openEdit(g);
    case 'menu': return toggleMenu(g, btn);
    case 'folder': return act('/api/open-folder', { id: g.id });
    case 'inspect': return openInspect(g);
    case 'friends': return togglePop(btn);
    case 'store':
      return act('/api/store-page', { id: g.id }).then(r => {
        if (r) toast(state.demo ? "Demo mode: Steam isn't really opened" : `Opening ${g.name} in the Steam store…`, 'ok');
      });
    case 'more-about': {
      const sec = $('#g-about');
      const open = sec.classList.toggle('open');
      btn.textContent = open ? 'Show less' : 'Read more';
      if (!open) sec.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }
  }
}

/* ---- wallpaper: the usual background, one of the screenshots, or your own picture ---- */

let wpFor = null;

async function setWallpaper(g, choice) {
  if (choice === 'add') {
    openWallpaper(g);
    return false;
  }
  const m = state.metas.get(g.id);
  if (choice === 'custom' || choice === wallpaperChoice(g, m)) return false;
  const shot = choice === 'default' ? 'default' : Number(choice.split(':')[1]);
  const r = await act('/api/wallpaper', { id: g.id, shot });
  if (!r) return false;
  updateGame(r);
  if (m) m.wallpaper = choice;
  sound('select');
  render();
  return true;
}

function openWallpaper(g) {
  wpFor = g.id;
  const f = $('#form-wallpaper');
  f.reset();
  $('.form-error', f).hidden = true;
  if (wallpaperChoice(g, state.metas.get(g.id)) === 'custom') field(f, 'hero').value = g.edits.hero;
  $('#dlg-wallpaper').showModal();
  field(f, 'hero').focus();
}

$('#form-wallpaper').addEventListener('submit', async e => {
  e.preventDefault();
  const f = e.currentTarget;
  const hero = field(f, 'hero').value.trim();
  if (!hero) return showError(f, 'Choose a picture, or paste a link to one.');
  const btn = $('button[type=submit]', f);
  btn.disabled = true;
  try {
    const g = await api('/api/edit', { id: wpFor, hero });
    updateGame(g);
    const m = state.metas.get(g.id);
    if (m) m.wallpaper = 'custom';
    $('#dlg-wallpaper').close();
    render();
    toast('Wallpaper changed', 'ok');
  } catch (err) {
    showError(f, err.message);
  } finally {
    btn.disabled = false;
  }
});

/* ---- screenshots, full size ---- */

let shotAt = 0;

function shotInfo() {
  const g = gameById(state.gameId);
  const m = g && state.metas.get(g.id);
  return g && m?.status === 'ok' && m.shots ? { g, m, n: m.shots } : null;
}

function showShot(n) {
  const x = shotInfo();
  if (!x) return;
  shotAt = ((n % x.n) + x.n) % x.n;
  const img = $('#shot-img');
  img.src = shotUrl(x.g, shotAt, 'full');
  img.alt = `${x.g.name}, screenshot ${shotAt + 1}`;
  $('#shot-caption').textContent = `${x.g.name} · ${shotAt + 1} of ${x.n}`;
  const mine = wallpaperChoice(x.g, x.m) === `shot:${shotAt}`;
  const b = $('#shot-wallpaper');
  b.textContent = mine ? 'Your wallpaper ✓' : 'Use as wallpaper';
  b.disabled = mine;
  for (const v of $$('#dlg-shot .vnav')) v.hidden = x.n < 2;
  if (x.n > 1) new Image().src = shotUrl(x.g, (shotAt + 1) % x.n, 'full');    // the next one is ready when you get there
}

function openShot(n) {
  if (!shotInfo()) return;
  showShot(n);
  $('#dlg-shot').showModal();
  $('#dlg-shot .vnav.next:not([hidden])')?.focus({ preventScroll: true });
}

function stepShot(step) {
  showShot(shotAt + step);
  sound('move');
}

$('#dlg-shot').addEventListener('click', e => {
  const b = e.target.closest('[data-shot]');
  if (b) stepShot(Number(b.dataset.shot));
});

$('#shot-wallpaper').addEventListener('click', async () => {
  const x = shotInfo();
  if (x && await setWallpaper(x.g, `shot:${shotAt}`)) {
    toast('Wallpaper changed', 'ok');
    showShot(shotAt);
  }
});

/* ---------------- the ⋯ menu ---------------- */

let menuFor = null, menuKind = '', menuAnchor = null;

function openMenu(g, anchor, x, y, kind = 'full') {
  const m = $('#menu');
  closePop();
  menuFor = g.id;
  menuKind = kind;
  menuAnchor = anchor || document.activeElement;
  const mi = (a, icon, label, extra = '') =>
    `<button type="button" role="menuitem" data-mact="${a}"${extra}>${icon}<span>${esc(label)}</span></button>`;
  const profiles = g.profiles.map(p => mi('profile', I.sliders, p.name, ` data-pid="${esc(p.id)}"`)).join('');
  let html;
  if (kind === 'profiles') {
    html = mi('play', I.playO, 'Play normally') + (profiles ? `<div class="mh">Launch profiles</div>${profiles}` : '');
  } else {
    html = mi('play', I.playO, state.playing[g.id] ? 'Playing now' : 'Play') +
      (profiles ? `<div class="mh">Play with</div>${profiles}` : '') + '<hr>' +
      (state.page === 'game' && state.gameId === g.id ? '' : mi('details', I.info, 'Open game page')) +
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
    case 'details': return openGame(g.id);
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
  if (!$('#menu').hidden && !e.target.closest('#menu, [data-act="menu"], [data-act="profiles"]')) closeMenu();
  if (!$('#pop').hidden && !e.target.closest('#pop, #dock, #me-btn, [data-act="friends"]')) closePop();
}, true);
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
    if (state.page === 'library' && state.view === 'all' && !state.store) render();
    else go('library', { view: 'all', store: '' });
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
    `<button type="button" class="x" data-tip="Remove this profile" aria-label="Remove this profile">${I.x}</button>`;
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
    const before = gameById(editing);
    const g = await api('/api/edit', body);
    updateGame(g);
    const m = state.metas.get(g.id);
    if (m && (before?.edits.hero || '') !== (g.edits.hero || '')) m.wallpaper = g.edits.hero ? 'custom' : 'default';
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
  const kv = list => `<dl class="ikv">${list.filter(Boolean).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>`;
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

/* ---- Close buttons and file pickers (Windows) in every dialog ---- */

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

$('.rail').addEventListener('click', e => {
  const b = e.target.closest('[data-nav]');
  if (b) go(b.dataset.nav, {});
});
$('#btn-add').addEventListener('click', openAdd);
$('#btn-random').addEventListener('click', surprise);

$('#btn-rescan').addEventListener('click', async () => {
  const b = $('#btn-rescan');
  if (b.disabled) return;
  b.disabled = true;
  b.classList.add('spin');
  state.scanning = true;
  renderStatus();
  const before = state.games.length;
  const d = await loadLibrary({ rescan: true });
  b.disabled = false;
  b.classList.remove('spin');
  if (d) {
    const diff = d.games.length - before;
    toast(diff > 0 ? `Found ${plural(diff, 'new game')}` : diff < 0 ? `${plural(-diff, 'game')} gone (uninstalled)` : `Up to date · ${plural(d.games.length, 'game')}`, 'ok');
  }
});

$('#switcher').addEventListener('click', e => {
  const b = e.target.closest('.sw-item[data-id]');
  if (b) openGame(b.dataset.id, { replace: state.page === 'game' });
});
$('#switcher').addEventListener('contextmenu', e => {
  const b = e.target.closest('.sw-item[data-id]');
  const g = b && gameById(b.dataset.id);
  if (!g) return;
  e.preventDefault();
  openMenu(g, b);
});
$('#now-chip').addEventListener('click', e => {
  const id = e.currentTarget.dataset.id;
  if (id) openGame(id);
});
$('#me-btn').addEventListener('click', e => {
  if (friendsReady()) togglePop(e.currentTarget);
  else go('settings', { section: 'friends' });
});

$('#dock').addEventListener('click', e => {
  const t = e.target.closest('[data-sid], [data-dock], #dock-head');
  if (!t) return;
  if (t.dataset.sid) return openFriend(t.dataset.sid);
  if (t.dataset.dock === 'setup') return go('settings', { section: 'friends' });
  togglePop(t);
});

$('#pop').addEventListener('click', e => {
  const t = e.target.closest('[data-sid], [data-pop]');
  if (!t) return;
  if (t.dataset.sid) return openFriend(t.dataset.sid);
  switch (t.dataset.pop) {
    case 'refresh':
      t.disabled = true;
      loadFriends(true).then(() => { if (t.isConnected) t.disabled = false; });
      return;
    case 'settings':
      closePop();
      return go('settings', { section: 'friends' });
    case 'privacy':
      return act('/api/open-url', { url: STEAM_PRIVACY_URL });
  }
});

$('#pills').addEventListener('click', e => {
  const b = e.target.closest('[data-store]');
  if (b && b.dataset.store !== state.store) {
    sound('move');
    setFilter({ store: b.dataset.store });
  }
});
$('#filter').addEventListener('change', e => setFilter({ view: e.target.value }));

function emptyAction(a) {
  if (a === 'add') openAdd();
  else if (a === 'rescan') $('#btn-rescan').click();
  else if (a === 'clear') {
    clearSearch();
    searchBox.focus();
  } else if (a === 'filters') setFilter({ store: '', view: 'all' });
  else if (a === 'friends') go('settings', { section: 'friends' });
  else if (a === 'library') go('library', { view: 'all', store: '' });
}

/* Cards and list rows open the game's page (the round button plays right away); the game page's own buttons. */
content.addEventListener('click', e => {
  const item = e.target.closest('.card[data-id], tr.lrow[data-id]');
  if (item) {
    const g = gameById(item.dataset.id);
    if (!g) return;
    const btn = e.target.closest('[data-act]');
    const a = btn?.dataset.act;
    if (a === 'play') return play(g);
    if (a === 'fav') return toggleFav(g);
    if (a === 'menu') return toggleMenu(g, btn);
    return openGame(g.id);
  }
  const em = e.target.closest('[data-empty]');
  if (em) return emptyAction(em.dataset.empty);
  if (state.page !== 'game') return;
  const g = gameById(state.gameId);
  const t = e.target.closest('[data-act], [data-wp], [data-shot-open]');
  if (!g || !t) return;
  if (t.dataset.wp) {
    setWallpaper(g, t.dataset.wp).then(ok => {
      if (ok) toast(t.dataset.wp === 'default' ? 'Back to the usual background' : 'Wallpaper changed', 'ok');
    });
  } else if (t.dataset.shotOpen) {
    openShot(Number(t.dataset.shotOpen));
  } else {
    gameAction(g, t.dataset.act, t);
  }
});

$('#sticky').addEventListener('click', e => {
  const g = gameById(state.gameId);
  if (!g) return;
  const b = e.target.closest('[data-act]');
  if (b) gameAction(g, b.dataset.act, b);
  else content.scrollTo({ top: 0, behavior: reduceMotion.matches ? 'auto' : 'smooth' });
});

content.addEventListener('contextmenu', e => {
  const item = e.target.closest('.card[data-id], tr.lrow[data-id]');
  const g = item ? gameById(item.dataset.id) : state.page === 'game' && e.target.closest('.g-top') ? gameById(state.gameId) : null;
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
    openGame(g.id);
  } else if (e.key === ' ') {
    e.preventDefault();
    play(g);
  }
});

content.addEventListener('scroll', () => {
  onScroll();
  closeMenu();
}, { passive: true });

$('#view-launchers').addEventListener('click', e => {
  const t = e.target.closest('[data-lact], [data-view-launcher], [data-goto]');
  if (!t) return;
  if (t.dataset.lact) launcherAction(t.dataset.key, t.dataset.lact);
  else if (t.dataset.viewLauncher) go('library', { view: 'all', store: t.dataset.viewLauncher });
  else if (t.dataset.goto) go('settings', { section: t.dataset.goto });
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
  if (r) toast(state.demo ? 'Demo mode: nothing is really closed' : r.closed.length ? `Closed ${r.closed.join(', ')}` : 'Nothing was running', 'ok');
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
  if (e.key !== 'Enter') return;
  const save = { 'sgdb-key': 'sgdb-save', 'steam-key': 'steam-key-save', 'steam-id': 'steam-id-save', 'data-path': 'data-move' }[e.target.id];
  if (save) {
    e.preventDefault();
    $(`[data-sact="${save}"]`, settingsPage).click();
  }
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
    case 'steam-key-save': {
      const v = $('#steam-key').value.trim();
      if (!v) return toast('Paste your key first', 'error');
      if (!/^[0-9a-f]{32}$/i.test(v)) return toast("That isn't a Steam Web API key. It's 32 letters and numbers, from steamcommunity.com/dev/apikey.", 'error');
      return saveSettings({ steam_key: v }, {}, 'Key saved. Asking Steam for your friends…');
    }
    case 'steam-key-clear': return saveSettings({ steam_key: '' }, {}, 'Key removed');
    case 'steam-key-site': return act('/api/open-url', { url: STEAM_KEY_URL });
    case 'steam-id-save': {
      const v = $('#steam-id').value.trim();
      return saveSettings({ steam_id: v }, {}, v ? 'Saved' : "Using this PC's Steam account");
    }
    case 'steam-id-clear': return saveSettings({ steam_id: '' }, {}, "Using this PC's Steam account");
    case 'steam-privacy': return act('/api/open-url', { url: STEAM_PRIVACY_URL });
    case 'friends-check':
      if (!friendsOn()) return toast('Turn on “Show your Steam friends” first', 'error');
      t.disabled = true;
      await loadFriends(true);
      if (t.isConnected) t.disabled = false;
      return;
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

/* ---- search, sort, layout ---- */

let searchTimer;
function applySearch() {
  clearTimeout(searchTimer);
  const q = searchBox.value.trim();
  if (q === state.search) return;
  state.search = q;
  if (state.page !== 'library') {
    if (q) go('library');                       // typing a search shows your games; clearing it stays put
  } else {
    renderLibrary();
    content.scrollTop = 0;
  }
}
function clearSearch() {
  searchBox.value = '';
  applySearch();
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
    if (searchBox.value) clearSearch();
    else searchBox.blur();
  }
});

function setSort(v) {
  state.sort = v;
  $('#sort').value = v;
  localStorage.setItem('gh.sort', v);
  if (state.view === 'recent' && v !== 'recent') setFilter({ view: 'all' });
  else renderLibrary({ flip: content.scrollTop < 160 });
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
  renderLibrary();
});

$('#size').addEventListener('input', e => {
  state.size = Number(e.target.value);
  root.style.setProperty('--card', `${state.size}px`);
  localStorage.setItem('gh.size', state.size);
});

let resizeTimer;
addEventListener('resize', () => {
  closeMenu();
  closePop();
  hideTip();
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    renderSwitcher();
    renderDock();
    onScroll(true);
  }, 120);
});

/* ---------------- keyboard ---------------- */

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
  if ($('#dlg-shot').open) {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      stepShot(e.key === 'ArrowLeft' ? -1 : 1);
    }
    return;
  }
  if (document.querySelector('dialog[open]')) return;
  if (e.key === 'Escape' && !$('#pop').hidden) {
    e.preventDefault();
    closePop(true);
    return;
  }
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
  if ((e.key === '[' || e.key === ']') && !e.ctrlKey && !e.altKey && !e.metaKey) {
    e.preventDefault();
    cycle(e.key === ']' ? 1 : -1);
    return;
  }
  const dir = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' }[e.key];
  if (dir && !e.altKey && !e.ctrlKey && !t.matches?.('input[type=range]')) {
    e.preventDefault();
    moveFocus(dir);
  }
});
document.addEventListener('pointerdown', () => { kbdMode = false; }, true);

/* ---------------- moving around with arrows or a controller ---------------- */

const NAV_SEL = 'button, input, select, textarea, summary, [tabindex="0"]';

function navScope() {
  if (!$('#menu').hidden) return $('#menu');
  if (!$('#pop').hidden) return $('#pop');
  return document.querySelector('dialog[open]') || $('.app');
}

const gap = (a1, a2, b1, b2) => Math.max(0, Math.max(a1, b1) - Math.min(a2, b2));

/* Move focus to the nearest thing in that direction, like a TV or console menu. */
function moveFocus(dir) {
  const scope = navScope();
  const cur = document.activeElement;
  const list = $$(NAV_SEL, scope).filter(el => el.tabIndex >= 0 && !el.disabled && !el.closest('[inert], [hidden]') && el.getClientRects().length);
  if (!list.length) return;
  if (!cur || cur === document.body || !scope.contains(cur)) {
    focusEl(list.find(el => el.matches('#content .card, #content tr.lrow, #view-game .play-btn')) || list.find(el => content.contains(el)) || list[0]);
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
  const item = document.activeElement?.closest?.('.card[data-id], tr.lrow[data-id], .sw-item[data-id]');
  if (item) return gameById(item.dataset.id);
  return state.page === 'game' ? gameById(state.gameId) : null;
}

/* [ and ] (or LB and RB): the next game in the switcher, or the next launcher in the library. */
function cycle(step) {
  if (state.page === 'game') {
    const items = $$('#switcher .sw-item');
    if (items.length < 2) return;
    const i = items.findIndex(b => b.dataset.id === state.gameId);
    const next = items[((i < 0 ? (step > 0 ? -1 : 0) : i) + step + items.length) % items.length];
    openGame(next.dataset.id, { replace: true });
  } else if (state.page === 'library') {
    const pills = $$('#pills [data-store]');
    if (pills.length < 2 || $('#pills').hidden) return;
    const i = Math.max(0, pills.findIndex(b => b.dataset.store === state.store));
    setFilter({ store: pills[(i + step + pills.length) % pills.length].dataset.store });
    if (padMode || kbdMode) requestAnimationFrame(() => $(state.layout === 'grid' ? '#grid .card' : '#list-body tr.lrow')?.focus({ preventScroll: true }));
  } else {
    return;
  }
  sound('move');
}

function setPad(on) {
  if (padMode === on) return;
  padMode = on;
  body.classList.toggle('pad', on);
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
  else if ($('#dlg-shot').open && (d === 'left' || d === 'right')) stepShot(d === 'left' ? -1 : 1);
  else moveFocus(d);
}

/* A open · B back · X play · Y favorite · LB/RB switch game or launcher · Menu: options · View: search */
function padPress(i) {
  setPad(true);
  const menuOpen = !$('#menu').hidden;
  const popOpen = !$('#pop').hidden;
  const dlg = document.querySelector('dialog[open]');
  const el = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
  const g = focusedGame();
  if (i === 0) {
    if (!el) return moveFocus('down');
    sound('select');
    if (el.matches('.card[data-id], tr.lrow[data-id]')) openGame(el.dataset.id);
    else if (el.matches('select')) {           // a dropdown can't be opened from script: step through it
      el.selectedIndex = (el.selectedIndex + 1) % el.options.length;
      el.dispatchEvent(new Event('change', { bubbles: true }));
    } else if (!el.matches('input:not([type=checkbox]), textarea')) el.click();
  } else if (i === 1) {
    sound('back');
    if (menuOpen) closeMenu(true);
    else if (dlg) dlg.close();
    else if (popOpen) closePop(true);
    else back();
  } else if (i === 2) {
    if (g && !dlg) play(g);
  } else if (i === 3) {
    if (g && !dlg) toggleFav(g);
  } else if (i === 4 || i === 5) {
    if ($('#dlg-shot').open) stepShot(i === 4 ? -1 : 1);
    else if (!dlg && !menuOpen) cycle(i === 4 ? -1 : 1);
  } else if (i === 8) {
    if (!dlg) focusSearch();
  } else if (i === 9) {
    if (menuOpen) closeMenu(true);
    else if (g && !dlg) {
      const anchor = el?.closest('.card, tr.lrow, .sw-item') || ($('#sticky').classList.contains('show')
        ? $('#sticky [data-act="menu"]') : $('#view-game .g-actions [data-act="menu"]')) || el;
      openMenu(g, anchor);
    }
  }
}

addEventListener('gamepadconnected', () => {
  toast('Controller connected. A: open · X: play · Y: favorite · B: back · LB/RB: switch game or launcher', 'ok');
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
  if (document.hidden) return;
  heartbeat();
  refreshStatus();
  if (friendsOn() && (!state.friends || Date.now() / 1000 - (state.friends.updated || 0) > 60)) loadFriends();
});

(async function start() {
  history.scrollRestoration = 'manual';
  history.replaceState({ page: 'game', id: null, view: 'all', store: '', idx: 0 }, '');
  backdropEl.classList.add('empty');
  $('#sort').value = state.sort;
  $('#size').value = state.size;
  root.style.setProperty('--card', `${state.size}px`);
  syncLayout();
  render();                                        // the frame right away; the games fill in
  const slow = setTimeout(() => { if (!state.loaded) $('#loading').hidden = false; }, 150);
  heartbeat();
  setInterval(heartbeat, 10000);
  setInterval(() => {                              // "5 min ago" stays true
    if (document.hidden) return;
    if (state.page === 'library') renderLibrary();
    else if (state.page === 'game') updateGameLive();
  }, 60000);
  await Promise.all([loadSettings(), loadLibrary()]);
  clearTimeout(slow);
  render();
  loadFriends();
  pollSoon(state.ready ? 1500 : 700);
  if (navigator.getGamepads && [...navigator.getGamepads()].some(Boolean)) padTick();
}());
