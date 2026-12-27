// The window, keyboard, sound card and clock of RattlDOOM in a browser: what tools/live/shim.c does on Linux, and like it outside the proofs.
// The game is the proved program //live:rattlive, translated to WebAssembly by build.sh. live/src/main.rt says what goes in and comes out.
import { open } from './engine.js';

const W = 320, H = 200, STATUS = 768 + W * H, FRAME = STATUS + 16, SAVES = 'saves';
const $ = (id) => document.getElementById(id), ctx = $('screen').getContext('2d'), image = ctx.createImageData(W, H);
const say = (text) => { $('say').textContent = text; };

/* ---- Files: compressed ones from the server, and Doom's saved games, which the browser keeps */
async function get(name, size) {
  const answer = await fetch(name);
  if (!answer.ok) throw new Error(`${name}: ${answer.status}`);
  let got = 0;
  const count = new TransformStream({ transform(part, to) { got += part.length; if (size) say(`Loading ${Math.min(99, Math.round(100 * got / size))} %`); to.enqueue(part); } });
  let body = answer.body.pipeThrough(count);
  if (name.endsWith('.gz')) body = body.pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(body).arrayBuffer());
}
const done = (request) => new Promise((yes, no) => { request.onsuccess = () => yes(request.result); request.onerror = () => no(request.error); });
class Files extends Map {
  async load() {
    const asked = indexedDB.open('rattldoom', 1);
    asked.onupgradeneeded = () => asked.result.createObjectStore('files');
    const db = await done(asked), all = db.transaction('files').objectStore('files'), [names, files] = await Promise.all([done(all.getAllKeys()), done(all.getAll())]);
    names.forEach((n, i) => this.set(n, files[i]));
    this.db = db;
  }
  set(name, bytes) {
    // The game writes NAME.new and renames it, so what arrives here under its own name is whole.
    if (this.db && /doomsav\d\.dsg$/.test(name)) this.db.transaction('files', 'readwrite').objectStore('files').put(bytes, name).onerror = () => say('The browser could not keep the saved game.');
    return super.set(name, bytes);
  }
}

/* ---- The game: a new program for each game, demo or page of the title, as on Linux */
let game, about, wad, store, child, more, inbox, outbox, settings = Uint8Array.of(8, 8, 1, 0, 7, 5, 0, 0), frame = new Uint8Array(FRAME);
function start(...args) {
  inbox = []; outbox = []; more = true;
  child = open(game, about, {
    args: ['rattlive', 'freedoom1.wad', ...args], store,
    read(most) { return inbox.length ? Uint8Array.from(inbox.splice(0, most)) : null; },
    write(stream, bytes) { stream === 1 ? outbox.push(bytes) : console.warn(new TextDecoder().decode(bytes)); },
  });
  send(settings);
}
function send(bytes) { inbox.push(...bytes); if (more) more = child.run(); }
// Shows the frame that the game answered with and plays its sounds. False if it ended instead.
function show() {
  const all = new Uint8Array(outbox.reduce((n, b) => n + b.length, 0)); let at = 0;
  for (const b of outbox) { all.set(b, at); at += b.length; }
  outbox = [];
  if (all.length < FRAME + 2) return false;
  frame = all.slice(0, FRAME); settings = frame.slice(STATUS + 8);
  hear(all.slice(FRAME + 2));
  const to = image.data;
  for (let i = 0; i < W * H; i++) { const p = 3 * frame[768 + i]; to[4 * i] = frame[p]; to[4 * i + 1] = frame[p + 1]; to[4 * i + 2] = frame[p + 2]; to[4 * i + 3] = 255; }
  ctx.putImageData(image, 0, 0);
  return true;
}

/* ---- Sound: the calls go to worklet.js. A page may make none before a key or a touch; until then the song and volumes are kept. */
let audio, card;
const kept = new Map();
function hear(calls) {
  for (let i = 0; i < calls.length; i += 6) { const kind = calls[i]; if (kind >= 4) kept.set(kind === 6 ? 5 : kind, calls.slice(i, i + 6)); }
  if (card && calls.length) card.port.postMessage(calls);
}
// The lumps that the sound card reads, as a WAD of their own.
function soundWad() {
  const v = new DataView(wad.buffer), parts = [], names = []; let size = 12;
  for (let n = v.getUint32(4, true), at = v.getUint32(8, true); n--; at += 16) {
    const name = wad.slice(at + 8, at + 16), from = v.getUint32(at, true), long = v.getUint32(at + 4, true);
    if (!/^(DS|D_|GENMIDI)/.test(String.fromCharCode(...name))) continue;
    names.push([size, long, name]); parts.push(wad.subarray(from, from + long)); size += long;
  }
  const out = new Uint8Array(size + 16 * names.length), o = new DataView(out.buffer); let at = 12;
  out.set([80, 87, 65, 68]); o.setUint32(4, names.length, true); o.setUint32(8, size, true);
  for (const p of parts) { out.set(p, at); at += p.length; }
  for (const [from, long, name] of names) { o.setUint32(at, from, true); o.setUint32(at + 4, long, true); out.set(name, at + 8); at += 16; }
  return out;
}
const wake = () => { if (audio && !document.hidden) audio.resume().catch(() => {}); };      // refused without a sound device
async function openCard() {
  if (audio) return wake();
  if (!wad || !window.AudioWorkletNode) return;
  audio = new AudioContext({ sampleRate: 44100 });
  wake();
  try {
    const [code] = await Promise.all([get('sound.wasm'), audio.audioWorklet.addModule('worklet.js')]);
    card = new AudioWorkletNode(audio, 'card', { numberOfInputs: 0, outputChannelCount: [2], processorOptions: { code, wad: soundWad() } });
    card.connect(audio.destination);
    for (const kind of [7, 4, 5]) if (kept.has(kind)) card.port.postMessage(kept.get(kind));
  } catch (error) { console.warn('no sound:', error); }
}

/* ---- Keys. X fires like Ctrl, since a browser keeps Ctrl+W and others for itself. No cheat has an x. */
const NAMED = { ArrowUp: 173, ArrowDown: 175, ArrowLeft: 172, ArrowRight: 174, Enter: 13, Backspace: 127, Escape: 27, Tab: 9, F11: 215 }, SHIFTED = { _: '-', '!': '1', '?': '/', '+': '=' };
const held = new Set(); let events = [], weapon = -1;
function doomkey(key) {
  if (NAMED[key]) return NAMED[key];
  if (/^F\d+$/.test(key)) return +key.slice(1) <= 10 ? 186 + +key.slice(1) : 0;
  const c = (SHIFTED[key] ?? key).toLowerCase();
  return c.length === 1 && c >= ' ' && c < '\x7f' ? c.charCodeAt(0) : 0;
}
function press(key, code, down, repeat = false) {
  if (down) { held.add(code); openCard(); } else held.delete(code);
  const d = doomkey(key);
  if (d && !(repeat && ![173, 175, 127].includes(d))) events.push([129, d, +down, key.length === 1 && key < '\x7f' ? key.charCodeAt(0) : 0]);
}
for (const type of ['keydown', 'keyup']) addEventListener(type, (e) => {
  if (e.metaKey || e.isComposing) return;
  press(e.key, e.code, type === 'keydown', e.repeat);
  e.preventDefault();
});
addEventListener('blur', () => held.clear());
addEventListener('pointerdown', openCard);
for (const b of document.querySelectorAll('[data-key]')) {
  const [key, code = key] = b.dataset.key.split('|');
  b.addEventListener('pointerdown', (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); b.classList.add('on'); press(key, code, true); });
  for (const type of ['pointerup', 'pointercancel']) b.addEventListener(type, () => { b.classList.remove('on'); press(key, code, false); });
}
$('full').addEventListener('click', async () => {
  $('full').blur();
  if (document.fullscreenElement) return document.exitFullscreen();
  await document.documentElement.requestFullscreen?.();
  await navigator.keyboard?.lock?.().catch(() => {});      // where a browser offers it, Ctrl+W and Esc are the game's too
});
function passKeys() {
  let any = false;
  for (const r of events.splice(0)) { if (r[2] && r[1] >= 49 && r[1] <= 55) weapon = r[1] - 49; any ||= r[2] === 1; send(r); }
  return any;
}
// g_game.c G_BuildTiccmd, as in the shim.
let turnheld = 0, carry = 0;
function build() {
  const k = (...codes) => codes.some((c) => held.has(c)), arrows = !(frame[STATUS] & 2), speed = +k('ShiftLeft', 'ShiftRight');
  const left = arrows && k('ArrowLeft'), right = arrows && k('ArrowRight'), forwardmove = [25, 50], sidemove = [24, 40], angleturn = [640, 1280, 320];
  turnheld = left || right ? turnheld + 1 : 0;
  let forward = 0, side = 0, turn = 0;
  if (k('AltLeft', 'AltRight')) side += (right - left) * sidemove[speed]; else turn += (left - right) * angleturn[turnheld < 6 ? 2 : speed];
  if (arrows) forward += (k('ArrowUp') - k('ArrowDown')) * forwardmove[speed];
  side += (k('Period') - k('Comma')) * sidemove[speed];
  side = Math.max(-50, Math.min(50, side));
  const buttons = k('ControlLeft', 'ControlRight', 'KeyX') | k('Space') << 1 | (weapon >= 0 ? 4 | weapon << 3 : 0), want = turn + carry, high = want + 128 >> 8;
  carry = want - (high << 8);
  return [forward & 255, side & 255, high & 255, buttons];
}

/* ---- The clock: 35 tics a second, and none while the page can't be seen */
let due = 0, seen = null;
document.addEventListener('visibilitychange', () => { document.hidden ? (held.clear(), audio?.suspend()) : (wake(), seen?.()); });
async function tic() {
  if (document.hidden) await new Promise((r) => { seen = r; });
  const now = performance.now();
  due += 1000 / 35;
  if (due < now - 1000 / 35 || due > now + 1000) due = now;
  await new Promise((r) => setTimeout(r, Math.max(0, due - now)));
}

/* ---- What the shim's run_title and run_game do */
const ASK = [130, 0, 0, 0];
let skill = 2, episode = 1, map = 1, slot = 0;
function decided() {
  switch (frame[STATUS + 1]) {
    case 1: [skill, episode, map] = frame.subarray(STATUS + 2, STATUS + 5); return 'new';
    case 2: return 'quit';
    case 3: slot = frame[STATUS + 5]; return 'load';
    case 5: return 'title';
  }
  return '';
}
async function title() {
  const pages = [['--title', 'TITLEPIC', 170], ['--attract', 'DEMO1', 0], ['--title', 'CREDIT', 200], ['--attract', 'DEMO2', 0], ['--title', 'CREDIT', 200], ['--attract', 'DEMO3', 0], ['--attract', 'DEMO4', 0]];
  for (let i = 0; ; i = (i + 1) % 7) {
    const [mode, what, tics] = pages[i];
    start(mode, what, SAVES);
    for (let t = 0; ; t++) {
      passKeys(); send(ASK);
      if (!show()) break;
      const r = decided();
      if (r) return r;
      if (tics && t >= tics && !(frame[STATUS] & 1)) break;
      await tic();
    }
  }
}
async function play(load) {
  if (load) { skill = 2; episode = map = 1; }
  start('--menu', SAVES, ...(load ? [String(slot)] : []));
  turnheld = carry = 0; weapon = -1; frame = new Uint8Array(FRAME);
  send([109, skill, episode, map, 0, 0, 0, 0, 0, 1, 0, 0, 0]);
  for (let t = 0, save = -1; ; t++) {
    if (t >= 2) {
      // Keys are passed once there is a frame to answer with. While the menu is open the game waits.
      let any = passKeys();
      while (any || frame[STATUS] & 1) {
        send(ASK);
        if (!show()) return 'title';
        if (frame[STATUS + 1] === 4) save = frame[STATUS + 5];
        const r = decided();
        if (r) return r;
        if (!(frame[STATUS] & 1)) break;
        await tic();
        any = passKeys(); weapon = -1;
      }
    }
    const cmd = build();
    weapon = -1;
    if (save >= 0) { cmd[3] = 0x82 | save << 2; save = -1; }      // BT_SPECIAL | BTS_SAVEGAME
    send(cmd);
    if (t >= 1 && !show()) return 'title';
    await tic();
  }
}

try {
  store = new Files();
  const [code, facts] = await Promise.all([get('game.wasm.gz'), fetch('game.json').then((r) => r.json()), store.load().catch(() => say('Saved games will not be kept.'))]);
  about = facts;
  [game, wad] = await Promise.all([WebAssembly.compile(code), get('freedoom1.wad.gz', facts.wad)]);
  store.set('freedoom1.wad', wad);
  say(''); document.body.classList.add('ready');
  addEventListener('beforeunload', (e) => { if (playing) e.preventDefault(); });
  let playing = false;
  for (let r = 'title'; ; r = r === 'title' || r === 'quit' ? await title() : await play(r === 'load')) playing = r === 'new' || r === 'load';
} catch (error) {
  console.error(error);
  say(`This browser could not start the game: ${error.message}`);
}
