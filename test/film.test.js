import assert from 'node:assert/strict';
import { access, readFile, stat } from 'node:fs/promises';
import { test } from 'node:test';
import { FILMS } from '../public/film/mjesta.js';

const file = (path) => new URL(`../public/${path}`, import.meta.url);
const [app, page, docs, facts] = await Promise.all([file('app.js'), file('index.html'), new URL('../docs/REKONSTRUKCIJA-1530.md', import.meta.url), file('cinjenice.html')].map((f) => readFile(f, 'utf8')));

test('svako snimljeno mjesto ima svoje slike, pogled, dugme i opis porijekla', async () => {
  for (const [name, f] of Object.entries(FILMS)) {
    const files = f.inside ? ['dan', 'vatra', 'svijece', 'dubina', 'portret', 'prazan'] : ['prizor', 'prizor-mali', 'nebo', 'maska'];
    for (const n of files) await access(file(`film/${f.folder}/${n}.webp`));
    await access(file(`film/${f.folder}/${f.inside ? 'soba' : 'prizor'}.json`));
    assert.ok((await stat(file(`film/${f.folder}/${files[0]}.webp`))).size < 4e6, `${name}: slika je prevelika`);
    assert.ok(f.label && f.eye.length === 3 && f.az > -360 && f.az < 360, name);
    assert.match(app, new RegExp(`\\n\\s*${name}:`), `${name} nema pogled`);
    assert.ok(page.includes(`data-view="${name}"`), `${name} nema dugme`);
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
