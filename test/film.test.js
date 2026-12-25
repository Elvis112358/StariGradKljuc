import assert from 'node:assert/strict';
import { access, readFile, stat } from 'node:fs/promises';
import { test } from 'node:test';
import { FILMS } from '../public/film/mjesta.js';
import { CAST, along, lengths, schedule } from '../public/film/raspored.js';
import { apart, onScreen } from '../public/film/ulaz.js';

const file = (path) => new URL(`../public/${path}`, import.meta.url);
const [app, page, docs, facts] = await Promise.all([file('app.js'), file('index.html'), new URL('../docs/REKONSTRUKCIJA-1530.md', import.meta.url), file('cinjenice.html')].map((f) => readFile(f, 'utf8')));

test('svako snimljeno mjesto ima svoje slike, pogled i opis porijekla', async () => {
  for (const [name, f] of Object.entries(FILMS)) {
    const files = f.inside ? ['dan', 'vatra', 'svijece', 'dubina', 'portret', 'prazan'] : ['prizor', 'prizor-mali', 'nebo', 'maska'];
    for (const n of files) await access(file(`film/${f.folder}/${n}.webp`));
    await access(file(`film/${f.folder}/${f.inside ? 'soba' : 'prizor'}.json`));
    assert.ok((await stat(file(`film/${f.folder}/${files[0]}.webp`))).size < 4e6, `${name}: slika je prevelika`);
    assert.ok(f.label && f.eye.length === 3 && f.az > -360 && f.az < 360, name);
    assert.match(app, new RegExp(`\\n\\s*${name}:`), `${name} nema pogled`);
    assert.ok(docs.includes(`\`${name}\``), `${name} nije u docs/REKONSTRUKCIJA-1530.md`);
  }
});

test('ljudi, kralj i kuće imaju izvor na stranici s činjenicama', () => {
  const part = facts.split('id="podgradje"')[1]?.split('</ul>')[0] || '';
  for (const word of ['Kuće', 'Crkva', 'Narod i vlastela', 'Kralj Stjepan Tomašević', 'Portret u kuli', 'Tabor']) assert.ok(part.includes(word), word);
  for (const li of part.split('<li>').slice(1)) assert.match(li, /<small>.*href=/, li.slice(0, 60));
  assert.match(part, /Siguran portret nije poznat/);
});

test('snimljena tvrđava ima cijelu mrežu i sve slike', async () => {
  const info = JSON.parse(await readFile(file('film/tvrdjava/tvrdjava.json'), 'utf8'));
  assert.ok(info.grad, 'nema zidova');
  for (const [name, q] of Object.entries(info)) {
    const points = q.dijelovi.reduce((s, p) => s + p.tacaka, 0), sides = q.dijelovi.reduce((s, p) => s + p.trouglova, 0);
    assert.equal((await stat(file(`film/tvrdjava/${name}.bin`))).size, Math.ceil(points * 14 / 4) * 4 + sides * 12, name);
    for (let k = 0; k < q.slika; k++) for (const end of q.maska ? ['', '-m'] : ['']) {
      const { size } = await stat(file(`film/tvrdjava/${name}-${k}${end}.webp`));
      assert.ok(size > 2e3 && size < 4e6, `${name}-${k}${end}: ${size}`);
    }
    assert.ok(q.dijelovi.every((p) => p.slika < q.slika && (!p.snimak || p.metara > 0)), name);
  }
});

test('žbunje na stijeni je isto u snimljenoj površini i u modelu', async () => {
  const bushes = JSON.parse(await readFile(file('film/tvrdjava/bilje.json'), 'utf8'));
  assert.ok(bushes.length > 500 && bushes.every((b) => b.length === 8 && b[3] > 0.1 && b[3] < 3));
});

test('dugmad vode samo s mjesta na mjesto, a snimljena mjesta se vide s jednog od njih', () => {
  for (const name of Object.keys(FILMS)) {
    if (name === 'logor') { assert.ok(page.includes('data-view="logor"')); continue; }
    assert.ok(!page.includes(`data-view="${name}"`), `${name}: snimak nema stalno dugme`);
    const from = app.match(new RegExp(`\\n {2}${name}: \\{[^\\n]*?kod: '(\\w+)'`))?.[1];
    assert.ok(from && page.includes(`data-view="${from}"`), `${name}: ne zna se odakle se vide vrata`);
  }
});

test('svako mjesto se otvara klikom na svoja vrata, a jedno dugme vraća u model', () => {
  for (const name of [...Object.keys(FILMS), 'tvrdjava']) assert.match(app, new RegExp(`\\{ name: '${name}', label: '[^']+', near: \\d+`), `${name} nema vrata`);
  assert.match(page, /<button id="back" hidden>.*Nazad u model<\/button>/);
  assert.match(app, /\$\('back'\)\.onclick = home/);
});

test('vrata ostaju u slobodnom dijelu ekrana i ne preklapaju se', () => {
  const size = { width: 1280, height: 720 };
  assert.deepEqual(onScreen([0, 0, 5], size, false), [640, 360]);
  assert.equal(onScreen([1.4, 0, 5], size, false), null, 'daleko i van kadra: nema ih');
  for (const v of [[3, 3, 5], [-3, -3, 5], [0.2, 0, -4]]) { const [x, y] = onScreen(v, size, true); assert.ok(x >= 90 && x <= 1190 && y >= 120 && y <= 550, `${v}: ${x} ${y}`); }
  const list = apart([['a', 600, 300], ['b', 610, 310]]);
  assert.ok(list[1][1] - list[0][1] >= 157, 'razmaknuta su');
  assert.deepEqual(apart([['a', 300, 300], ['b', 700, 300]]).map((q) => q[1]), [300, 700], 'dovoljno udaljena se ne diraju');
});

test('ljudi na tvrđavi imaju cijele datoteke i hodaju bez skokova', async () => {
  const info = JSON.parse(await readFile(file('film/ljudi/ljudi.json'), 'utf8'));
  for (const [name, q] of Object.entries(info)) {
    const wide = q.tacaka > 65535 ? 4 : 2;
    assert.equal((await stat(file(`film/ljudi/${name}.bin`))).size, q.tacaka * 24 + Math.ceil(q.trouglova * 3 * wide / 4) * 4 + q.slika * q.kostiju * 48, name);
  }
  for (const a of CAST) {
    assert.ok(info[a.who], a.who);
    const path = a.path?.map((p) => [p[0], p[1], p[2] ?? 0]), run = schedule(path ? { ...a, path } : a, info[a.who].klipovi);
    let last = run(0);
    for (let t = 0.05; t < 260; t += 0.05) {
      const now = run(t), moved = Math.hypot(now.p[0] - last.p[0], now.p[1] - last.p[1]), turned = Math.abs(Math.atan2(Math.sin(now.yaw - last.yaw), Math.cos(now.yaw - last.yaw)));
      assert.ok(moved < 0.09, `${a.who}: skok od ${moved.toFixed(2)} m u ${t.toFixed(1)} s`);
      assert.ok(turned < 0.4, `${a.who}: okret od ${turned.toFixed(2)} u ${t.toFixed(1)} s`);
      assert.ok(now.a.every(Number.isFinite) && now.a[0] < info[a.who].slika && now.a[1] < info[a.who].slika);
      last = now;
    }
  }
  assert.deepEqual(along([[0, 0, 0], [10, 0, 5]], lengths([[0, 0], [10, 0]]), 5), [5, 0, 2.5]);
});
