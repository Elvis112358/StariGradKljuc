import { PAGES } from './knjiga-tekst.js';

const $ = (id) => document.getElementById(id);
const book = $('book');
const narrow = matchMedia('(max-width:700px)');
const JUMPS = [[1, 'Naslovna strana'], [4, 'Polazak iz Ljubljane'], [9, 'Krupa'], [11, 'Kamengrad'], [13, 'Ključ'], [16, 'Sokol'], [19, 'Prijem kod Husrev-bega'], [20, 'Opis Bosne'],
  [25, 'Grob Radosava Pavlovića'], [27, 'Višegrad'], [31, 'Zvečan'], [37, 'Kosovski boj'], [48, 'Carigrad'], [55, 'Kod sultana Sulejmana'], [57, 'Povratak'], [63, 'Ponovo u Ključu']];
let mode = 'prijevod', plain = false, now = 1;

const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};
const file = (kind, n) => `knjiga/${kind}${String(n).padStart(2, '0')}.webp`;
// U štampi iz 1531. kosa crta stoji umjesto zareza; u čitljivijim slovima ostaje zarez.
const old = (s) => (plain ? s : s.replace(/, /g, ' / ').replace(/,$/, ' /'));
const lines = (n) => PAGES[n]?.t?.replace(/^\n|\n$/g, '').split('\n') ?? [];
const nextWord = (n) => {
  if (PAGES[n].k === false || !PAGES[n + 1]?.t) return '';
  return lines(n + 1).find(Boolean).replace(/^\^/, '').split(' ')[0].replace(/[,.]$/, '');
};

function cut(n) {
  const p = PAGES[n], box = el('div', 'cut'), img = el('img');
  img.src = file('d', n); img.alt = p.opis; box.append(img);
  img.onload = () => fit(box.closest('.page'));
  for (const [text, x, y, rot = 0, size] of p.natpisi ?? []) {
    const s = el('span', '', text);
    s.style.left = x + '%'; s.style.top = y + '%'; s.style.setProperty('--rot', rot + 'deg');
    if (size) s.style.setProperty('--size', size + 'cqw');
    box.append(s);
  }
  if (p.bok) box.append(el('span', 'side', p.bok));
  return box;
}

function translated(n) {
  const p = PAGES[n], sheet = el('div', 'sheet');
  if (p.naslov) {
    sheet.classList.add('title');
    sheet.append(el('b', '', 'ITINERARIVM'), el('div', 't1', 'Put poslanstva'), el('div', 't2', old('kraljevskog veličanstva, u Carigrad,')), el('div', 't3', 'turskom caru Sulejmanu. Godine 1530.'), cut(n), el('b', '', 'M. D. XXXI.'));
    return sheet;
  }
  if (p.zaglavlje) sheet.append(el('div', 'head right', p.zaglavlje));
  if (p.naslovak) sheet.append(el('div', 'head', p.naslovak));
  if (p.slika) sheet.append(cut(n));
  if (p.t) {
    const txt = el('div', 'txt');
    lines(n).forEach((line, i) => {
      const flush = line.startsWith('^');
      const para = el('p', line ? (flush ? 'flush' : '') : 'gap');
      let text = old(line.replace(/^\^/, ''));
      if (i === 0 && p.inicijal) {
        if (p.veliki) {
          const img = el('img', 'cap-img');
          img.src = file('d', n); img.alt = p.inicijal;
          img.onload = () => fit(para.closest('.page'));
          const at = text.indexOf(' ', 14);
          para.append(img, el('span', 'first', text.slice(0, at)));
          text = text.slice(at);
        } else para.append(el('span', 'cap', p.inicijal));
      }
      para.append(text);
      txt.append(para);
    });
    sheet.append(txt);
  }
  const foot = el('div', 'foot');
  if (p.s) foot.append(el('span', '', p.s));
  foot.append(el('span', '', nextWord(n)));
  foot.setAttribute('aria-hidden', 'true');
  sheet.append(foot);
  return sheet;
}

function page(n, kind) {
  const side = n % 2 ? 'r' : 'v';
  const e = el('article', `page ${side}`);
  if (!PAGES[n]) { e.classList.add('empty'); return e; }
  e.setAttribute('aria-label', `Strana ${n}, ${kind === 'original' ? 'original' : 'prijevod'}`);
  if (kind === 'original') {
    const img = el('img', 'scan');
    img.src = file('s', n); img.alt = `Sken strane ${n} iz izdanja 1531.`;
    e.append(img);
  } else if (!PAGES[n].prazna) e.append(translated(n));
  return e;
}

// Prijevod je duži ili kraći od njemačkog teksta, pa se slova smanje tek toliko da strana ostane ista strana.
function fit(e) {
  const txt = e?.querySelector('.txt');
  if (!txt) return;
  let lo = .5, hi = 1;
  txt.style.setProperty('--fit', hi);
  if (txt.scrollHeight <= txt.clientHeight + 1) return;
  for (let i = 0; i < 7; i++) {
    const mid = (lo + hi) / 2;
    txt.style.setProperty('--fit', mid);
    if (txt.scrollHeight > txt.clientHeight + 1) hi = mid; else lo = mid;
  }
  txt.style.setProperty('--fit', lo);
}

const step = () => (mode === 'uporedo' || narrow.matches ? 1 : 2);
const shown = () => (step() === 1 ? [now] : [now - now % 2, now - now % 2 + 1]);

function draw() {
  const one = mode !== 'uporedo' && narrow.matches;
  book.classList.toggle('one', one || (mode === 'uporedo' && narrow.matches));
  document.body.classList.toggle('plain', plain);
  if (mode === 'uporedo' && narrow.matches) book.replaceChildren(page(now, flip ? 'original' : 'prijevod'));
  else if (mode === 'uporedo') book.replaceChildren(page(now, 'original'), page(now, 'prijevod'));
  else book.replaceChildren(...shown().map((n) => page(n, mode)));
  book.querySelectorAll('.page').forEach(fit);
  const real = shown().filter((n) => PAGES[n]);
  $('where').textContent = real.length > 1 ? `Strane ${real[0]} i ${real[1]} od 64` : `Strana ${real[0]} od 64`;
  $('notes').replaceChildren(...real.filter((n) => PAGES[n].m).map((n) => {
    const p = el('p'); p.append(el('strong', '', `Str. ${n}: `), PAGES[n].m); return p;
  }));
  $('prev').disabled = real[0] === 1; $('next').disabled = real.at(-1) === 64;
  document.querySelectorAll('[data-mode]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.mode === mode));
  $('plain').setAttribute('aria-pressed', plain);
  $('jump').value = JUMPS.findLast(([n]) => n <= real.at(-1))[0];
  history.replaceState(null, '', `#strana-${now}`);
}
let flip = false;

// Kad se lista s dna strane, nova strana se otvara od vrha.
const top = () => { if (narrow.matches && book.getBoundingClientRect().top < 0) book.scrollIntoView({ block: 'start', behavior: 'instant' }); };
function go(n) { now = Math.min(64, Math.max(1, n)); flip = false; draw(); top(); }
function turn(dir) {
  if (step() === 2) return go(now - now % 2 + (dir > 0 ? 2 : -1));
  // na uskom ekranu „Uporedo“ prvo pokaže prijevod, pa original iste strane
  if (mode === 'uporedo' && narrow.matches) {
    if (dir > 0 && !flip) { flip = true; return draw(); }
    if (dir < 0 && flip) { flip = false; return draw(); }
  }
  go(now + dir);
}
function fromHash() { const m = location.hash.match(/^#strana-(\d+)$/); if (m) { go(+m[1]); return true; } }

for (const [n, name] of JUMPS) $('jump').add(new Option(name, n));
$('jump').onchange = (e) => go(+e.target.value);
$('prev').onclick = () => turn(-1); $('next').onclick = () => turn(1);
$('plain').onclick = () => { plain = !plain; draw(); };
document.querySelectorAll('[data-mode]').forEach((b) => { b.onclick = () => { mode = b.dataset.mode; flip = false; draw(); }; });
addEventListener('keydown', (e) => {
  if (e.target.matches('select') || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === 'ArrowRight') turn(1); else if (e.key === 'ArrowLeft') turn(-1);
});
let x0 = null, y0 = 0;
book.addEventListener('touchstart', (e) => {
  x0 = e.touches.length === 1 && (visualViewport?.scale ?? 1) < 1.05 ? e.touches[0].clientX : null; // uvećana strana se pomjera, ne lista
  y0 = e.touches[0].clientY;
}, { passive: true });
book.addEventListener('touchend', (e) => { const t = e.changedTouches[0], d = x0 === null ? 0 : t.clientX - x0; if (Math.abs(d) > 50 && Math.abs(d) > 1.5 * Math.abs(t.clientY - y0)) turn(-Math.sign(d)); });
addEventListener('hashchange', () => { if (fromHash()) scrollTo({ top: 0 }); });
addEventListener('resize', draw);
document.fonts?.ready.then(() => book.querySelectorAll('.page').forEach(fit));
document.fonts?.addEventListener('loadingdone', () => book.querySelectorAll('.page').forEach(fit));
if (!fromHash()) draw();
