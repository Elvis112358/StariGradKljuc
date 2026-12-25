import assert from 'node:assert/strict';
import { access, readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { clusters, pieces, thin } from '../public/geo.js';

const file = (path) => new URL(`../public/${path}`, import.meta.url);
const meta = JSON.parse(await readFile(file('data/terrain1530.json')));
const scene = await readFile(file('scene1530.js'), 'utf8'), app = await readFile(file('app.js'), 'utf8'), page = await readFile(file('index.html'), 'utf8');

async function glb(name) {
  const b = await readFile(file(`data/${name}`));
  assert.equal(b.toString('latin1', 0, 4), 'glTF');
  return JSON.parse(b.toString('utf8', 20, 20 + b.readUInt32LE(12)));
}

test('fina mreža i njeno svjetlo imaju isti broj tačaka, u oba paketa', async () => {
  for (const q of meta.insets) {
    for (const [end, cols, rows] of [['', q.cols, q.rows], ['-lako', (q.cols + 1) / 2, (q.rows + 1) / 2]]) {
      assert.ok(Number.isInteger(cols) && Number.isInteger(rows));
      assert.equal((await readFile(file(`data/stijena-${q.name}${end}.bin`))).length, cols * rows * 8, q.name + end);
      assert.equal((await readFile(file(`data/svjetlo-${q.name}${end}.bin`))).length, cols * rows * 3, q.name + end);
    }
  }
});

test('svaki materijal iz Blendera ima postavke, a svaki dio modela svjetlo', async () => {
  for (const name of ['kljuc1530.glb', 'kljuc1530-lako.glb']) {
    const g = await glb(name);
    for (const { name: m } of g.materials) assert.ok(scene.includes(`make('${m}'`) || scene.includes(`wood('${m}'`) || scene.includes(`['${m}', `), `${name}: ${m}`);
    for (const { primitives } of g.meshes) for (const p of primitives) assert.ok('COLOR_0' in p.attributes, name);
  }
});

test('laka verzija je manja, a ima iste dijelove', async () => {
  const [full, light] = await Promise.all(['kljuc1530.glb', 'kljuc1530-lako.glb'].map(async (n) => [await glb(n), (await readFile(file(`data/${n}`))).length]));
  assert.ok(light[1] < full[1] * 0.7, `${light[1]} / ${full[1]}`);
  const parts = ([g]) => new Set(g.nodes.map((n) => n.name?.split('_')[0]));
  assert.deepEqual([...parts(light)].sort(), [...parts(full)].sort());
});

test('sve teksture postoje u obje veličine', async () => {
  const names = new Set([...scene.matchAll(/texture\(loader, '(\w+)'/g)].map((m) => m[1]));
  for (const [, , map] of scene.matchAll(/make\('(\w+)', '(\w+)'/g)) { names.add(map); if (map !== 'zemlja') names.add(map + '_n'); }
  assert.ok(names.size > 10);
  for (const n of names) { await access(file(`tex/${n}.webp`)); await access(file(`tex/lako/${n}.webp`)); }
  const wood = [...scene.matchAll(/wood\('(\w+)', '(\w+)'/g)].map((m) => m[2]); // samo na računaru
  assert.ok(wood.length > 3);
  for (const n of wood) for (const end of ['', '_n']) await access(file(`tex/${n}${end}.webp`));
});

test('svaki pogled ima porijeklo i oznaku pouzdanosti, a svako dugme svoj pogled', () => {
  const views = [...app.slice(app.indexOf('const VIEWS'), app.indexOf('const TODAY')).matchAll(/^ {2}(\w+): \{[\s\S]*?sure: '(\w+)'[\s\S]*?source: \{/gm)].map((m) => m[1]);
  assert.ok(views.length >= 10);
  const buttons = [...page.matchAll(/data-view="(\w+)"/g)].map((m) => m[1]), inside = [...app.matchAll(/^ {2}(\w+): \{[^\n]*?kod: '\w+'/gm)].map((m) => m[1]);
  assert.deepEqual([...buttons, ...inside].sort(), views.sort());
});

test('prorijeđena mreža tla nema rupa ni pukotina, a stijena ostaje puna', () => {
  const cols = 43, rows = 31, hole = (c, r) => c > 20 && c < 27 && r > 9 && r < 15, position = [], normal = [], lit = [];
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    position.push(c, c < 14 ? Math.sin(c * 2.1 + r * 1.7) : 0, r); normal.push(0, 1, 0); lit.push(9, 9, 9, 0);
  }
  let index;
  const wrap = (a) => ({ array: a });
  thin({ attributes: { position: wrap(position), normal: wrap(normal), lit: wrap(lit) }, setIndex: (i) => { index = i; } }, cols, rows, 0.05, { hole });
  const edges = new Map(); let area = 0, rocky = 0;
  for (let i = 0; i < index.length; i += 3) {
    const t = index.slice(i, i + 3), [a, b, c] = t.map((v) => [v % cols, Math.floor(v / cols)]);
    const twice = (c[0] - a[0]) * (b[1] - a[1]) - (b[0] - a[0]) * (c[1] - a[1]);
    assert.ok(twice > 0, 'svi trouglovi gledaju gore');
    area += twice / 2; if (Math.max(a[0], b[0], c[0]) <= 13) rocky++;
    t.forEach((v, k) => { const e = `${v}>${t[(k + 1) % 3]}`; assert.ok(!edges.has(e)); edges.set(e, 1); });
  }
  assert.equal(area, 42 * 30 - 6 * 5);
  assert.equal(rocky, 13 * 30 * 2);
  assert.ok(index.length / 3 < 42 * 30 * 2 * 0.65);
  // Ivica bez para smije biti samo na rubu mreže i oko rupe, i to duga jedno polje.
  const open = [...edges.keys()].filter((e) => !edges.has(e.split('>').reverse().join('>')));
  assert.equal(open.length, 2 * (42 + 30) + 2 * (6 + 5));
});

test('mreža podijeljena na dijelove ima iste trouglove, a dijelovi su mali i odvojeni', () => {
  const cols = 41, rows = 31, index = [];
  for (let r = 0; r < rows - 1; r++) for (let c = 0; c < cols - 1; c++) { const a = r * cols + c; index.push(a, a + cols, a + 1, a + 1, a + cols, a + cols + 1); }
  const xyz = Float32Array.from({ length: cols * rows * 3 }, (_, j) => { const i = Math.floor(j / 3); return [i % cols, 0, Math.floor(i / cols)][j % 3]; });
  const parts = pieces(index, xyz, 300), key = (list) => { const out = []; for (let i = 0; i < list.length; i += 3) out.push([list[i], list[i + 1], list[i + 2]].join()); return out; };
  assert.deepEqual(parts.flatMap((p) => key(p.index)).sort(), key(index).sort());
  assert.ok(parts.length >= 8);
  for (const { index: p, low, high } of parts) {
    assert.ok(p.length / 3 <= 300);
    for (const k of [0, 1, 2]) { const v = [...p].map((i) => xyz[i * 3 + k]); assert.deepEqual([low[k], high[k]], [Math.min(...v), Math.max(...v)]); }
    assert.ok((high[0] - low[0]) * (high[2] - low[2]) < 40 * 30 * 0.35);
  }
  assert.deepEqual(clusters(new Float32Array([5, 5, 5, 5, 5, 5]), 1).map((l) => [...l]), [[0, 1]], 'iste tačke se ne mogu dijeliti u nedogled');
  assert.deepEqual(clusters(new Float32Array(), 5), []);
});

test('prizor za računar: Sana teče cijelom dolinom bez prekida i nizbrdo, a mreže imaju zapisanu veličinu', async () => {
  const far = JSON.parse(await readFile(file('data/daljina1530.json')));
  for (const n of ['dolina', 'planine']) assert.equal((await readFile(file(`data/${n}1530.bin`))).length, far[n].size ** 2 * 2, n);
  let length = 0;
  far.sana.forEach(([e, n, y, half], i) => {
    assert.ok(half > 3 && half < 60, `širina ${half}`);
    if (!i) return;
    const [a, b, z] = far.sana[i - 1], d = Math.hypot(e - a, n - b);
    length += d;
    assert.ok(d < 60, `prekid od ${d} m`); assert.ok(y <= z + 0.01, 'voda teče uzbrdo');
  });
  assert.ok(length > 9000, `${length} m`);
  const ends = [far.sana[0], far.sana.at(-1)].map(([e, n]) => Math.max(Math.abs(e), Math.abs(n)));
  assert.ok(Math.min(...ends) > far.dolina.half * 0.95, 'rijeka mora doći do ruba doline');
});

test('logor za računar ima svoje slike i svjetlo, a stare figure se sklanjaju', async () => {
  const g = await glb('logor1530.glb'), old = await glb('kljuc1530.glb'), world = await readFile(file('svijet1530.js'), 'utf8');
  for (const { primitives } of g.meshes) for (const p of primitives) assert.ok('COLOR_0' in p.attributes);
  for (const m of ['koza1', 'koza2', 'koza3', 'vuna', 'barsun', 'lan', 'kozac', 'platno', 'drvo', 'kora']) assert.ok(g.materials.find((q) => q.name === m)?.pbrMetallicRoughness.baseColorTexture, m);
  assert.ok(old.nodes.some((n) => /^likovi_/.test(n.name)) && old.nodes.some((n) => /^logor_/.test(n.name)) && world.includes('/^(likovi|logor)_/'));
  assert.ok((await readFile(file('data/logor1530.glb'))).length < 14e6);
});

test('sve slike koje traži prizor za računar postoje', async () => {
  const world = await readFile(file('svijet1530.js'), 'utf8'), names = new Set([...world.matchAll(/'(trava|livada|put|stijena|lom|sljunak|listinac|kamenjar|krosnje-\w+)'/g)].map((m) => m[1]));
  assert.ok(names.size >= 8, [...names].join());
  for (const n of names) for (const end of ['', '_n']) await access(file(`tex/svijet/${n}${end}.webp`));
  for (const n of ['drvece', 'grmlje']) for (const end of ['', '_a', '_n']) await access(file(`tex/svijet/${n}${end}.webp`));
});
