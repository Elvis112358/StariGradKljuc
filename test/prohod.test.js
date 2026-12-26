import test from 'node:test';
import assert from 'node:assert/strict';
import { BODY, Relief, Solids, Walker, carve, within } from '../public/film/prohod.js';

/** Kvadar od x0,y0,z0 do x1,y1,z1. */
const box = (x0, y0, z0, x1, y1, z1) => {
  const xyz = [], index = [];
  for (const x of [x0, x1]) for (const y of [y0, y1]) for (const z of [z0, z1]) xyz.push(x, y, z);
  for (const [a, b, c, d] of [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]) index.push(a, b, c, a, c, d);
  return { xyz: new Float32Array(xyz), index: new Uint32Array(index) };
};
const flat = () => 0;
const go = (w, x, z, steps = 200, lift = Infinity) => { for (let i = 0; i < steps; i++) { const dx = x - w.x, dz = z - w.z, L = Math.hypot(dx, dz); if (L < 0.02) break; const k = Math.min(0.1, L) / L; w.move(dx * k, dz * k, lift); } return w; };

test('zid zaustavlja, a ukoso se klizi uz njega', () => {
  const s = new Solids().build([box(-10, 0, 2, 10, 4, 2.6)]), w = new Walker(s, flat).put(0, 0);
  go(w, 0, 6); assert.ok(w.z < 2 - BODY.wide + 0.02 && w.z > 1.6, `stao na ${w.z}`);
  go(w, 5, 6); assert.ok(w.x > 4 && w.z < 2, `klizi do ${w.x}, ${w.z}`);
});

test('ni brz korak ne prolazi kroz tanak zid', () => {
  const s = new Solids().build([box(-10, 0, 2, 10, 4, 2.02)]), w = new Walker(s, flat).put(0, 0);
  w.move(0, 7); assert.ok(w.z < 2);
});

test('stepenice nose do vrha, a visok prag ne', () => {
  const stairs = Array.from({ length: 10 }, (_, i) => box(-1, 0, 1 + i * 0.3, 1, 0.26 * (i + 1), 1.3 + i * 0.3)), s = new Solids().build(stairs);
  const w = go(new Walker(s, flat).put(0, 0), 0, 3.8); assert.ok(Math.abs(w.y - 2.6) < 0.01, `na visini ${w.y}`);
  const t = go(new Walker(new Solids().build([box(-1, 0, 1, 1, 0.9, 3)]), flat).put(0, 0), 0, 2); assert.ok(t.z < 1 && t.y === 0);
});

test('s bedema se ne pada, a s niskog zidića se siđe', () => {
  const w = go(new Walker(new Solids().build([box(-2, 0, -2, 2, 3, 2)]), flat).put(0, 0, 3), 0, 6); assert.ok(w.z < 2.1 && w.y === 3);
  const t = go(new Walker(new Solids().build([box(-2, 0, -2, 2, 0.8, 2)]), flat).put(0, 0, 0.8), 0, 6); assert.ok(t.z > 5.9 && t.y === 0);
});

test('uz strmu stijenu se penje postepeno i s nje silazi', () => {
  const cliff = (x, z) => Math.min(8, Math.max(0, (z - 2) * 6)), w = new Walker(new Solids(), cliff).put(0, 0);
  go(w, 0, 2, 40); let climbed = 0;
  for (let i = 0; i < 200 && w.z < 3.6; i++) { const y = w.y; w.move(0, 0.1, 0.06); if (w.climbing) { climbed++; assert.ok(w.y - y <= 0.0601, `skok ${w.y - y}`); assert.ok(w.face[1] > 0.99); } }
  assert.ok(climbed > 100 && w.y > 7.9, `popeo se do ${w.y}`);
  for (let i = 0; i < 260 && w.z > 1; i++) { const y = w.y; w.move(0, -0.1, 0.06); assert.ok(y - w.y <= 0.0601 || !w.climbing); }
  assert.ok(w.y < 0.01 && w.z <= 1);
});

test('nizak strop ne pušta uspravnog čovjeka', () => {
  const w = go(new Walker(new Solids().build([box(-3, 1.4, 2, 3, 1.5, 6)]), flat).put(0, 0), 0, 5); assert.ok(w.z < 2.1);
});

test('otvor vrata propušta kroz zid', () => {
  const door = [0, 2.3, 0, 1, 0.6, 1, 1, 0, 2.2]; // sredina, smjer, pola širine, naprijed, nazad, dno, vrh
  assert.ok(within(door, 0.5, 1, 2)); assert.ok(!within(door, 0.7, 1, 2)); assert.ok(!within(door, 0, 2.3, 2));
  const wall = [box(-10, 0, 2, -0.6, 4, 2.6), box(0.6, 0, 2, 10, 4, 2.6), box(-0.6, 2.2, 2, 0.6, 4, 2.6)], plank = box(-0.6, 0, 2.5, 0.6, 2.2, 2.55);
  assert.ok(go(new Walker(new Solids().build([...wall, plank]), flat).put(0, 0), 0, 5).z < 2.5);
  assert.ok(go(new Walker(new Solids().build([...wall, plank], [door]), flat).put(0, 0), 0, 5).z > 4.9);
});

test('po krovu se ne hoda', () => {
  const roof = { ...box(-2, 0, 1, 2, 0.3, 4), stand: false }, w = go(new Walker(new Solids().build([roof]), flat).put(0, 0), 0, 2.5);
  assert.equal(w.y, 0);
});

test('zrak nalazi najbliži zid', () => {
  const s = new Solids().build([box(-10, 0, 2, 10, 4, 2.6), box(-10, 0, 5, 10, 4, 6)]);
  assert.ok(Math.abs(s.ray(0, 1, 0, 0, 0, 1, 20) - 2) < 1e-4); assert.equal(s.ray(0, 5, 0, 0, 0, 1, 20), 20);
  assert.ok(Math.abs(s.ray(0.2, 1, 0, Math.SQRT1_2, 0, Math.SQRT1_2, 20) - 2 * Math.SQRT2) < 1e-4);
});

test('reljef uzima najvišu plohu, a izvan nje visinsku mrežu', () => {
  const r = new Relief(() => 1, { west: -5, east: 5, north: -5, south: 5 }).add(box(-2, 0, -2, 2, 3, 2)).add(box(-2, 0, -2, 2, 2, 2));
  assert.ok(Math.abs(r.y(0, 0) - 3) < 1e-5); assert.equal(r.y(4, 4), 1); assert.equal(r.y(40, 4), 1);
});

test('otvor se izreže tačno, a ostatak zida ostane iste površine', () => {
  const box = [0, 0, 0, 1, 0.5, 0.2, 0.2, 0, 2], wall = [[-2, 0, 0], [2, 0, 0], [2, 4, 0]], area = (t) => Math.abs((t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[2][0] - t[0][0]) * (t[1][1] - t[0][1])) / 2;
  const left = carve(wall, box), whole = area(wall);
  // zid je y <= x + 2: iz vrata od -0,5 do 0,5 i do visine 2 nedostaje mali ugao gore lijevo
  assert.ok(Math.abs(whole - left.reduce((s, t) => s + area(t), 0) - (2 - 0.125)) < 1e-9);
  assert.equal(carve([[3, 0, 0], [4, 0, 0], [4, 1, 0]], box), null);
});

test('stopalo ne propada kroz spoj dasaka, a kroz pravu rupu se ne hoda', () => {
  const plank = (z0, z1) => ({ xyz: [-1, 3, z0, 1, 3, z0, 1, 3, z1, -1, 3, z1], index: [0, 1, 2, 0, 2, 3] });
  const w = new Walker(new Solids().build([plank(-2, 0), plank(0.006, 2), plank(3, 5)]), () => -5); w.put(0, -1, 3);
  for (let i = 0; i < 400; i++) w.move(0, 0.03, 0.02);
  assert.ok(Math.abs(w.y - 3) < 1e-6 && w.z > 1.5 && w.z < 2.1, `${w.y} ${w.z}`);
});
