import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { ART, BLEND, LINES, overlay } from '../public/uvod.js';
import { CAMP, EVENING, LONG, PATH, TEMPO, dusk, route } from '../tools/uvod-let.js';

const read = (f, kind = 'utf8') => readFile(new URL(`../public/${f}`, import.meta.url), kind);
const last = { from: [475.2, 303.6, -177], to: [452, 279, -173.1], fov: 56 }, at = route(last), ARRIVE = TEMPO.at(-1)[0];
const steps = Array.from({ length: LONG * 20 + 1 }, (_, i) => i / 20);

test('dron ide samo naprijed i staje tačno u kadru „Logor“', () => {
  assert.equal(TEMPO.at(-1)[1], CAMP);
  TEMPO.slice(1).forEach(([t, s], i) => assert.ok(t > TEMPO[i][0] && s > TEMPO[i][1]));
  PATH.slice(1).forEach(([s], i) => assert.ok(s > PATH[i][0]));
  for (const t of [ARRIVE, LONG]) assert.deepEqual(at(t), last);
  const near = at(ARRIVE - 0.1).from.map((x, i) => x - last.from[i]);
  assert.ok(Math.hypot(...near) < 1.5, 'pred kraj se umiri');
});

test('dron ne prolazi kroz tlo', async () => {
  const meta = JSON.parse(await read('data/terrain1530.json')), b = await read('data/terrain1530.bin', null);
  const h = new Int16Array(b.buffer, b.byteOffset, b.length / 2);
  const ground = (e, n) => h[Math.round((meta.north - n) / meta.step) * meta.size + Math.round((e - meta.west) / meta.step)] * meta.scale;
  for (const t of steps) { const { from } = at(t); assert.ok(from[2] - ground(from[0], from[1]) > (t > ARRIVE - 0.8 ? 1.5 : 5), `prenisko u ${t}. sekundi`); }
});

test('uz natpise dron uspori, a između mjesta žuri', () => {
  const speed = (t) => Math.hypot(...at(t + 0.05).from.map((x, i) => x - at(t - 0.05).from[i])) * 10, slowest = (a, b) => Math.min(...steps.filter((t) => t >= a && t <= b).map(speed));
  const fastest = Math.max(...steps.filter((t) => t > 0.1).map(speed));
  for (const [a, b, name] of LINES) if (name !== 'Tabor') assert.ok(slowest(a, b) < fastest / 3, name);
});

test('natpisi se ne preklapaju, a svjetlo ide od zalaska u sumrak', () => {
  LINES.forEach(([a, b], i) => assert.ok(a < b && b <= (LINES[i + 1]?.[0] ?? BLEND)));
  EVENING.slice(1).forEach((e, i) => { assert.ok(e.t > EVENING[i].t); assert.ok(e.el < EVENING[i].el); });
  assert.ok(EVENING.at(-1).hemi >= EVENING[0].hemi, 'grad se u zadnjem kadru i dalje vidi');
  assert.ok(BLEND < LONG && LONG <= 15);
});

test('drvorez s početne legne tačno na zadnji kadar videa', () => {
  const natural = { w: 1200, h: 1930 }, img = { left: 100, top: 50, width: 300, height: 600 };
  for (const [name, size, video] of [['racunar', { w: 1600, h: 800 }, { left: 0, top: 48, width: 1440, height: 713 }], ['telefon', { w: 720, h: 1320 }, { left: 0, top: 49, width: 375, height: 714 }]]) {
    const o = overlay(video, size, ART[name], img, natural), s = Math.max(video.width / size.w, video.height / size.h);
    const cx = img.left + img.width / 2 + o.x, cy = img.top + img.height / 2 + o.y, high = Math.min(img.height, (img.width * 1930) / 1200) * o.scale;
    assert.ok(Math.abs(cy - high / 2 - (video.top + video.height / 2 + (ART[name][1] - 0.5) * size.h * s)) < 0.01, name);
    assert.ok(Math.abs(cx - (high * 1200) / 1930 / 2 - (video.left + video.width / 2 + (ART[name][0] - 0.5) * size.w * s)) < 1.5, name);
  }
});

test('video je lagan i može krenuti prije nego se cijeli preuzme', async () => {
  for (const [name, limit] of [['racunar', 5e6], ['telefon', 4e6]]) {
    const b = await read(`uvod/${name}.mp4`, null);
    assert.ok(b.length < limit, `${name}: ${(b.length / 1e6).toFixed(1)} MB`);
    assert.ok(b.indexOf('moov') < b.indexOf('mdat'), name);
  }
});

test('pozadina početne je zadnji kadar istog videa, i to lagana slika', async () => {
  const css = await read('style.css'), page = await read('index.html');
  for (const name of ['racunar', 'telefon']) {
    assert.ok(css.includes(`url(uvod/${name}.webp)`), name);
    assert.ok((await read(`uvod/${name}.webp`, null)).length < 250e3, name);
  }
  assert.ok(page.includes('innerWidth<innerHeight*.92') && css.includes('max-aspect-ratio:23/25'), 'video i slika biraju uspravnu verziju na istoj granici');
  assert.ok((await read('uvod.js')).includes("getPropertyValue('--close')") && css.includes('transform:var(--close)'), 'video se primakne tačno u kadar pozadine');
  assert.ok(css.includes('body:not(.entered) #model{visibility:hidden}'), 'platno ne viri ispod početne');
});

test('na početnoj su grad i vatra svijetli, a sve oko njih tamno', () => {
  const light = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  // Mjesta u kadru: zid grada, vatra, padina iza naslova i šator; svuda ista topla boja, kao na šatoru.
  for (const [wide, w, h, town, fire, dark] of [[true, 200, 100, [0.53, 0.25], [0.655, 0.8], [[0.55, 0.55], [0.12, 0.6]]], [false, 108, 198, [0.45, 0.31], [0.72, 0.6], [[0.3, 0.8], [0.1, 0.55]]]]) {
    const px = new Uint8ClampedArray(w * h * 4); for (let i = 0; i < px.length; i += 4) px.set([215, 150, 85, 255], i);
    const out = dusk(px, w, h, wide), at = ([x, y]) => { const o = (Math.floor(y * h) * w + Math.floor(x * w)) * 4; return light(out.slice(o, o + 3)); };
    for (const d of dark) for (const l of [town, fire]) assert.ok(at(l) > at(d) * 2.2, `${wide ? 'racunar' : 'telefon'}: ${at(l).toFixed(0)} prema ${at(d).toFixed(0)}`);
  }
  const px = new Uint8ClampedArray(2 * 4 * 4); px.set([200, 200, 200, 255], 0); // donji red u WebGL-u
  const out = dusk(px, 2, 4, true); assert.ok(out[3 * 2 * 4] > out[0], 'slika nije naopako');
});

test('uvod se može preskočiti i ne pušta se kad smeta', async () => {
  const page = await read('index.html');
  assert.match(page, /<video id="fly" muted playsinline/);
  assert.match(page, /id="skip"/);
  assert.ok(page.indexOf('src="uvod.js"') < page.indexOf('src="app.js"'), 'video ne čeka 3D biblioteku');
  const app = await read('app.js');
  assert.ok(app.indexOf('await first()') > 0 && app.indexOf('await first()') < app.indexOf("get('data/terrain.json'"), 'prizor ne uzima internet videu');
  for (const reason of ['prefers-reduced-motion', 'location.hash', 'sessionStorage.uvod', 'self!==top', 'saveData']) assert.ok(page.includes(reason), reason);
});

test('u kartici otvorenoj u pozadini uvod sačeka posjetioca, a bez dozvole se odmah otvara početna', async (t) => {
  const pause = (ms) => new Promise((r) => setTimeout(r, ms)), names = ['document', 'innerWidth', 'addEventListener', 'removeEventListener', 'requestAnimationFrame', 'getComputedStyle'], before = names.map((n) => Object.getOwnPropertyDescriptor(globalThis, n));
  const videos = []; t.after(() => { videos.forEach((v) => v.onerror?.()); names.forEach((n, i) => (before[i] ? Object.defineProperty(globalThis, n, before[i]) : delete globalThis[n])); }); // onerror gasi i tajmer
  /** Najmanja stranica u kojoj uvod može krenuti; `play` odlučuje da li preglednik pušta video. */
  const open = async (id, play) => {
    const classes = new Set(['film']), node = { classList: { toggle() {}, remove() {} }, style: { setProperty() {} }, querySelector: () => node, animate: () => ({ finished: new Promise(() => {}) }), getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 100 }) };
    const page = { ...node, clientWidth: 1000, classList: { contains: (c) => classes.has(c), add: (c) => classes.add(c), remove: (c) => classes.delete(c) } };
    const video = { ...node, currentTime: 0, paused: true, dataset: { name: 'racunar' }, played: 0, async play() { await play(); video.paused = false; video.played++; video.currentTime = 0.1; } };
    videos.push(video);
    const doc = { documentElement: page, hidden: true, body: { classList: { contains: () => false } }, querySelector: () => node, getElementById: (n) => (n === 'fly' ? video : node) };
    Object.assign(globalThis, { document: doc, innerWidth: 1000, addEventListener() {}, removeEventListener() {}, requestAnimationFrame() {}, getComputedStyle: () => ({ getPropertyValue: () => '' }) });
    await import(`../public/uvod.js?${id}`);
    return { doc, video, closed: () => classes.has('closing') };
  };
  const refuse = (name) => { throw Object.assign(new Error(name), { name }); };
  const back = await open('pozadina', () => { if (document.hidden) refuse('AbortError'); });
  await pause(600); assert.ok(!back.closed(), 'uvod čeka da se kartica otvori');
  back.doc.hidden = false; await pause(400); assert.ok(back.video.played > 0 && !back.closed(), 'video krene kad se kartica otvori');
  const { played } = back.video; Object.assign(back.video, { currentTime: LONG, paused: true }); // kraj videa, a sličice se ne crtaju
  await pause(400); assert.ok(back.closed() && back.video.played === played, 'na kraju se otvara početna, video ne ide ispočetka');
  const denied = await open('zabranjen', () => refuse('NotAllowedError'));
  await pause(50); assert.ok(!denied.closed(), 'dok se stranica ne vidi, odbijanje još ne znači ništa');
  denied.doc.hidden = false; await pause(400); assert.ok(denied.closed(), 'npr. iPhone u štednji baterije');
});
