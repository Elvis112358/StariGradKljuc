import test from 'node:test';
import assert from 'node:assert/strict';
import { Behind } from '../public/film/iza.js';

const free = () => Infinity, flat = () => 0, RAD = Math.PI / 180;
const walk = (b, hero, seconds, each = () => {}) => { for (let t = 0; t < seconds; t += 1 / 30) { hero.x += Math.sin(hero.yaw) * 1.6 / 30; hero.z -= Math.cos(hero.yaw) * 1.6 / 30; hero.y = b.ground(hero.x, hero.z); b.step(1 / 30, hero); each(); } };
const start = (o, yaw = 0) => { const b = new Behind({ ray: free, ground: flat, ...o }), hero = { x: 0, y: 0, z: 0, yaw, moving: 1 }; hero.y = b.ground(0, 0); b.reset(yaw); b.step(0, hero); return [b, hero]; };

test('kamera stoji iza lika i gleda kuda i on', () => {
  const [b] = start({}, 90 * RAD);
  assert.ok(b.at[0] < -3.5 && Math.abs(b.at[2]) < 0.8 && b.at[1] > 1.5, `${b.at}`);
  assert.ok(b.to[0] - b.at[0] > 5);
});

test('uzbrdo se spusti i pogleda uvis, nizbrdo se digne, a nikad nije pod zemljom', () => {
  const hill = (x, z) => -z * 0.45, look = (b) => Math.asin((b.to[1] - b.at[1]) / 6) / RAD;
  const [up, a] = start({ ground: hill }, 0); walk(up, a, 7, () => assert.ok(up.at[1] >= hill(up.at[0], up.at[2]) + 0.2));
  const [down, c] = start({ ground: hill }, Math.PI); walk(down, c, 7, () => assert.ok(down.at[1] >= hill(down.at[0], down.at[2]) + 0.2));
  const [even, d] = start({}, 0); walk(even, d, 7);
  assert.ok(look(up) > look(even) + 8, `uzbrdo ${look(up)}, ravno ${look(even)}`);
  assert.ok(look(down) < look(even) - 3, `nizbrdo ${look(down)}, ravno ${look(even)}`);
});

test('zid iza lika primakne kameru odmah, a poslije se polako odmakne', () => {
  // zid u ravni z = 1.5, iza lika koji gleda na sjever
  const wall = (x, y, z, dx, dy, dz, far) => { const t = (1.5 - z) / dz; return dz > 0 && t > 0 && t < far ? t : Infinity; };
  let there = true; const [b, hero] = start({ ray: (...a) => (there ? wall(...a) : Infinity) });
  hero.moving = 0; b.step(1 / 30, hero); assert.ok(b.at[2] < 1.5 - 0.1, `${b.at}`);
  there = false; const close = b.dist; b.step(1 / 30, hero); assert.ok(b.dist - close < 0.4); for (let i = 0; i < 120; i++) b.step(1 / 30, hero); assert.ok(b.dist > 4);
});

test('kad posjetilac okrene pogled, kamera ga neko vrijeme ne vraća', () => {
  const [b, hero] = start({}); b.turn(1, 0); walk(b, hero, 1.2); assert.ok(Math.abs(b.yaw - 1) < 1e-6);
  walk(b, hero, 8); assert.ok(Math.abs(b.yaw) < 0.15, `${b.yaw}`);
});
