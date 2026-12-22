import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { distanceToLine, HeightGrid, insidePolygon, ORIGIN, toLocal, toScene } from '../public/geo.js';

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
