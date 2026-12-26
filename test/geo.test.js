import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { distanceToLine, HeightGrid, insidePolygon, ORIGIN, toLocal, toScene, used, valley } from '../public/geo.js';

const data = (name) => readFile(new URL(`../public/data/${name}`, import.meta.url));
const meta = JSON.parse(await data('terrain.json')), osm = JSON.parse(await data('osm.json'));
const raw = await data('terrain.bin');
const grid = new HeightGrid(meta, raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length));

test('toLocal se slaže s PROJ-om (referentne vrijednosti iz pyproj)', () => {
  for (const [lat, lon, e, n] of [
    [44.53768, 16.78582, 0, 0], [44.53878, 16.78444549, -109.242, 122.236],
    [44.56, 16.82, 2715.531, 2480.833], [44.515, 16.75, -2848.018, -2519.635]]) {
    const p = toLocal(lat, lon);
    assert.ok(Math.hypot(p.e - e, p.n - n) < 0.5, `${lat},${lon}: ${p.e}, ${p.n}`);
  }
});

test('podaci i kod koriste isto ishodište; sjever je −z', () => {
  assert.deepEqual({ lat: meta.origin.lat, lon: meta.origin.lon }, ORIGIN);
  assert.ok(Math.abs(grid.y(0, 0)) < 0.06);
  assert.deepEqual(toScene(10, 20, 430, 424), [10, 6, -20]);
});

test('mreža nije okrenuta: Ljubica je viša od tvrđave, Sana je znatno niža', () => {
  const at = (ring) => grid.heightAt(...ring[0]);
  assert.ok(at(osm.ljubica.en) > at(osm.gate.en) + 20);
  const river = osm.sana.en.filter(([e, n]) => Math.hypot(e, n) < 1500);
  assert.ok(river.length > 10);
  for (const p of river) assert.ok(grid.heightAt(...p) < 290, `${p}: ${grid.heightAt(...p)}`);
});

test('kule leže na bedemima ili unutar njih', () => {
  for (const { en, osm: id } of [...osm.towers, osm.gate]) {
    assert.ok(insidePolygon(en[0], osm.walls.en) || distanceToLine(en[0], osm.walls.en) < 15, id);
  }
});

test('telefon sam usiječe korito Sane, cijelom dolinom i široko kao na karti', async () => {
  const { sana } = JSON.parse(await data('daljina1530.json')), p = JSON.parse(await data('terrain1530.json')), side = (p.size - 1) * p.step;
  const v = valley(grid, sana, { ...p, east: p.west + side, south: p.north - side });
  assert.equal(v.meta.size, 601);
  let dry = 0, narrow = 0, wide = 0;
  for (let i = 1; i < sana.length - 1; i++) {
    const [e, n, level, half] = sana[i], dx = sana[i + 1][0] - sana[i - 1][0], dy = sana[i + 1][1] - sana[i - 1][1], L = Math.hypot(dx, dy), across = (k) => v.y(e - (dy / L) * k, n + (dx / L) * k);
    if (across(0) > level - 0.5) dry++;
    if (across(half * 0.6) > level && across(-half * 0.6) > level) narrow++;
    if (across(half + 14) < level && across(-half - 14) < level) wide++;
  }
  assert.equal(dry, 0, 'voda se mora vidjeti na cijelom toku');
  assert.equal(narrow, 0);
  assert.ok(wide < sana.length * 0.02, `voda šira nego na karti na ${wide} mjesta`);
  // daleko od rijeke ostaje isti reljef
  for (const [e, n] of [[-1500, 1500], [2000, 800], [-2400, -2000]]) { assert.ok(v.shore(e, n) > 130); assert.ok(Math.abs(v.y(e, n) - grid.y(e, n)) < 0.01); }
});

test('mreža bez suvišnih tačaka crta iste trouglove', () => {
  const xyz = Float32Array.from({ length: 30 }, (_, i) => i), tone = Uint8Array.from({ length: 10 }, (_, i) => i * 3), index = [9, 2, 5, 5, 2, 0];
  const q = used(index, [{ array: xyz, size: 3 }, { array: tone, size: 1 }]);
  assert.equal(q.arrays[0].length, 12); assert.ok(q.arrays[1] instanceof Uint8Array);
  index.forEach((k, i) => { assert.equal(q.arrays[0][q.index[i] * 3 + 1], xyz[k * 3 + 1]); assert.equal(q.arrays[1][q.index[i]], tone[k]); });
});
