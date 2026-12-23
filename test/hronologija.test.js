import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { SHAPES } from '../public/hronologija-obrisi.js';
import { EVENTS } from '../public/hronologija-tekst.js';

const read = (f, kind = 'utf8') => readFile(new URL(`../public/${f}`, import.meta.url), kind);
const [home, facts, book, script, app] = await Promise.all(['index.html', 'cinjenice.html', 'knjiga.html', 'hronologija.js', 'app.js'].map((f) => read(f)));

/** Širina i visina iz zaglavlja WebP datoteke. */
function dimensions(b) {
  const kind = b.toString('latin1', 12, 16);
  if (kind === 'VP8X') return [b.readUIntLE(24, 3) + 1, b.readUIntLE(27, 3) + 1];
  if (kind === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
  const n = b.readUInt32LE(21); return [(n & 0x3fff) + 1, ((n >> 14) & 0x3fff) + 1];
}

test('svaki događaj ima sliku navedene veličine i obris za sve što svijetli', async () => {
  for (const { year, image, people = [], beats } of EVENTS) {
    assert.ok(beats.length, year);
    const file = await read(image.src, null), name = image.src.match(/(\w+)\.webp/)[1];
    assert.deepEqual(dimensions(file), [image.width, image.height], image.src);
    assert.ok(file.length < 500e3 && image.alt.length > 40, image.src);
    assert.equal((SHAPES[name] ?? []).length, people.length, name);
    if (!/^A\d\d$/.test(name)) assert.match(image.credit, /creativecommons|javno vlasništvo/, `${name}: fotografija ima autora i licencu`);
    for (const { at, small = at } of beats) for (const v of [at, small]) assert.ok(v.length === 3 && v[0] > 0 && v[0] < 1 && v[1] > 0 && v[1] < 1 && v[2] >= 1, `${name}: ${v}`);
  }
});

test('svaki događaj vodi na isti događaj među činjenicama, a tamo svaki ima izvor', () => {
  const items = [...facts.matchAll(/<li id="dogadjaj-(\d+)"><b>(.*?)<\/b>([\s\S]*?)<\/li>/g)];
  assert.equal(items.length, 15);
  for (const [, n, year, text] of items) assert.match(text, /<small>[\s\S]*<a href=/, `${n}. ${year}`);
  for (const e of EVENTS) assert.equal(items[e.fact - 1][2].toLowerCase(), e.year.toLowerCase());
});

test('svijetli samo ono o čemu postoji zapis ili nalaz, a sporedan događaj se prođe u jednom koraku', () => {
  for (const { year, people = [] } of EVENTS) for (const { name, text } of people) assert.doesNotMatch(text, /ne kaž|ne znamo|nije zapisano|zamišljen/, `${year} ${name}`);
  assert.ok(new Set(EVENTS.map((e) => e.beats.length)).size > 1 && EVENTS.filter((e) => e.beats.length === 1).length >= 5);
});

test('info ikona na svakoj slici vodi na izvore za taj događaj, a tamo piše da su prizori zamišljeni i rađeni uz AI', () => {
  assert.match(script, /class="info"/);
  assert.ok(script.includes('info.href = `${FACTS}#dogadjaj-${EVENTS[i].fact}`'));
  assert.match(facts, /zamišljeni prizori, a ne dokumenti\. Izrađene su uz AI/);
});

test('bilješka se na telefonu zatvori sama i kad Safari dodir javi kao klik mišem', () => {
  const click = script.slice(script.indexOf("addEventListener('click'"), script.indexOf('// Tastatura i čitač ekrana'));
  assert.match(script, /addEventListener\('pointerdown', \(e\) => \{ finger = e\.pointerType !== 'mouse'/);
  assert.ok(click.length > 100 && !click.includes('e.pointerType'), 'WebKit 282988: vrsta dodira se ne čita iz klika');
});

test('između dva događaja nikad nije prazno: mala kopija slike stigne prije velike', async () => {
  for (const { image } of EVENTS) {
    const small = await read(image.src.replace('/', '/mali/'), null), [w, h] = dimensions(small);
    assert.ok(small.length < 15e3 && Math.abs(w / h - image.width / image.height) < 0.01, image.src);
  }
});

test('imena, brojevi i godine iz hronologije stoje i među činjenicama', () => {
  for (const { year, title, beats, people = [] } of EVENTS) {
    const said = [...beats, ...people].map((x) => x.text).join(' ');
    for (const [n] of said.matchAll(/\d{2,4}/g)) assert.ok(facts.includes(n), `${year} ${title}: ${n}`);
  }
  for (const name of ['Bahada', 'Balša', 'Bršljanovac', 'Mahmud-paši', 'Nikola Keser', 'Turopolje', 'tobdžije', 'azebe', 'farise', 'dizdar', 'Redžić', 'Grb Kotromanića']) assert.ok(facts.includes(name), name);
});

test('početna ima hronologiju ispod prizora, a tekst je preseljen bez pokidanih linkova', () => {
  assert.ok(home.indexOf('id="scene"') < home.indexOf('<section id="vrijeme">'));
  assert.ok(!home.includes('class="about"'));
  assert.ok(home.includes("location.replace('cinjenice.html'+location.hash)"), 'stari linkovi #o i #historija');
  for (const id of ['o', 'historija', 'slike', 'gradnja', 'predanja', 'licence']) assert.ok(facts.includes(`id="${id}"`), id);
  for (const [page, name] of [[home, 'početna'], [facts, 'činjenice'], [book, 'knjiga']]) {
    assert.ok(!/href="\/?#(o|historija)"/.test(page) || page === facts, name);
    assert.match(page, /href="\/?#vrijeme"/, name);
  }
  assert.ok(!script.includes('Ovdje dolazi'));
});

test('slike ne uzimaju internet uvodnom videu ni prizoru', () => {
  assert.ok(script.includes('data-src=') && !/<img src=/.test(script));
  assert.match(script, /if \(free\) for/);
  assert.match(home, /back_forward/, '„Nazad“ ne pušta uvod ispočetka preko hronologije');
});

test('„Zakorači u 1530.“ svuda ide preko cijelog ekrana, a izlaz vraća početnu', () => {
  assert.match(app, /classList\.add\('entered'\);\s*screen\.enter\(\);/);
  const close = app.slice(app.indexOf('function close()'), app.indexOf('const leave ='));
  assert.ok(!close.includes('phone.matches') && close.includes("classList.remove('entered')") && close.includes("$('enter').focus"));
  assert.ok(!home.includes('id="full"') && !app.includes("$('full')"));
  const enter = app.slice(app.indexOf('function enter()'), app.indexOf('function close()')), clean = enter.indexOf('location.pathname + location.search');
  assert.ok(clean > 0 && clean < enter.indexOf('pushState'), 'adresa s #vrijeme ne vuče stranicu s početne');
});
