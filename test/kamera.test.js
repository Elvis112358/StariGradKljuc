import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { steady } from '../public/kamera.js';

/** Zamjena za OrbitControls: isto računa zaostatak okretanja i pomjeranja. */
function fake() {
  const vec = () => ({ x: 0, set(x) { this.x = x; } }), on = {};
  return {
    angle: 0, _sphericalDelta: vec(), _panOffset: vec(),
    addEventListener: (n, f) => { on[n] = f; }, emit: (n) => on[n]?.(),
    drag(a) { this._sphericalDelta.x += a; },
    update() { this.angle += this._sphericalDelta.x * this.dampingFactor; this._sphericalDelta.x *= 1 - this.dampingFactor; },
  };
}

test('kad se miš pusti, kamera ostaje tačno gdje je', () => {
  for (const fps of [8, 30, 60]) {
    const c = fake(), update = steady(c);
    c.emit('start');
    for (let i = 0; i < fps; i++) { c.drag(90 / fps); update(1 / fps); }
    c.emit('end');
    const released = c.angle;
    for (let i = 0; i < fps * 3; i++) update(1 / fps);
    assert.equal(c.angle, released, `${fps} sličica`);
  }
});

test('kamera prati ruku jednako na brzom i sporom računaru', () => {
  for (const fps of [8, 30, 60]) {
    const c = fake(), update = steady(c);
    for (let i = 0; i < fps; i++) { c.drag(90 / fps); update(1 / fps); }
    assert.ok(90 - c.angle < 6, `${fps} sličica: kasni ${(90 - c.angle).toFixed(1)}°`);
  }
});

test('na klik reaguju samo dugmad, ne cijela stranica', async () => {
  const read = (f) => readFile(new URL(`../public/${f}`, import.meta.url), 'utf8');
  const app = await read('app.js'), page = await read('index.html');
  // <body data-era> služi samo stilu. Kad bi i on dobio klik, svako puštanje miša bi vratilo kameru na početak.
  assert.match(page, /<body data-era=/);
  const loops = [...app.matchAll(/querySelectorAll\('([^']+)'\)\)\s*(?:\{\s*)?(?:b\.onclick|b\.setAttribute)/g)].map((m) => m[1]);
  assert.ok(loops.length >= 4);
  for (const s of loops) assert.match(s, /^button\[/, s);
});
