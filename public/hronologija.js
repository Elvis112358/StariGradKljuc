/** Ključ kroz vrijeme: hronologija ispod prizora. Skrol vodi kroz događaje iz hronologija-tekst.js, a timeline lijevo pokazuje gdje smo. */
import { EVENTS } from './hronologija-tekst.js';
import { SHAPES } from './hronologija-obrisi.js';
import { glow, outline } from './sjaj.js';

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, phone = matchMedia('(max-width:700px),(max-aspect-ratio:6/5)');
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), smooth = (x) => { const u = clamp(x); return u * u * (3 - 2 * u); }, mix = (a, b, t) => a + (b - a) * t;
const FACTS = 'cinjenice.html';

// Jedan korak skrola je jedna visina ekrana. Događaj ima onoliko koraka koliko mu priča traži.
const beats = EVENTS.map((e) => e.beats);
const start = beats.reduce((s, b) => [...s, s.at(-1) + b.length], [0]), total = start.at(-1), n = EVENTS.length;

/** „oko“, „poslije“ i „stoljeće“ su manji od godine, da stanu u isti red. */
const big = (y) => (/\d/.test(y) ? y.replace(/\p{L}+\s?|\s\p{L}+/gu, '<small>$&</small>') : y);

const root = document.getElementById('vrijeme');
root.setAttribute('aria-label', 'Ključ kroz vrijeme');
root.innerHTML = `<div class="stage">
  ${EVENTS.map((e, i) => `<div class="picture${e.image.credit ? ' photo' : ''}" data-n="${i}"><img class="soft" data-src="${e.image.src.replace('/', '/mali/')}" width="${e.image.width}" height="${e.image.height}" alt=""><img data-src="${e.image.src}" width="${e.image.width}" height="${e.image.height}" alt="${e.image.alt}" decoding="async"></div>`).join('')}
  <div class="shade"></div><div class="dusk"></div>
  ${EVENTS.map((e, i) => `<article class="card" data-n="${i}"><h2><span>${big(e.year)}</span> ${e.title}</h2><div class="story">${beats[i].map((b) => `<p class="beat">${b.text}</p>`).join('')}</div>
    ${e.enter ? '<button type="button" class="primary" data-enter></button>' : ''}${e.image.credit ? `<p class="credit">${e.image.credit}</p>` : ''}</article>`).join('')}
  ${EVENTS.map((e, i) => (e.people ?? []).map((p, k) => `<button type="button" class="name" data-n="${i}" data-k="${k}">${p.name}</button>`).join('')).join('')}
  <a class="info" title="Izvori za ovaj događaj"><span aria-hidden="true">i</span></a>
  <aside class="who" aria-live="polite"><h3></h3><p></p><i></i></aside>
  <nav class="rail" aria-label="Hronologija"><i class="gone"></i><i class="lily"></i><ol>${EVENTS.map((e, i) => `<li style="top:${(i / (n - 1)) * 100}%"><button type="button" aria-label="${e.year} ${e.title}"><b>${e.year}</b><b class="tiny">${e.tiny ?? e.year}</b><em>${e.title}</em></button></li>`).join('')}</ol></nav>
  <i class="seam"></i><i class="veil"></i><a class="cue" href="#vrijeme">Kroz vrijeme</a></div>`;
root.style.setProperty('--total', total);

const stage = root.querySelector('.stage'), rail = root.querySelector('.rail'), who = root.querySelector('.who'), dusk = root.querySelector('.dusk'), info = root.querySelector('.info');
const marks = [...rail.querySelectorAll('li')], cards = [...root.querySelectorAll('.card')], names = [...root.querySelectorAll('.name')];
const views = EVENTS.map((_, i) => root.querySelector(`.picture[data-n="${i}"]`));

// Ljudi i predmeti s opisom: obris za klik i platno sa sjajem, koje se nacrta kad se slika učita.
const things = EVENTS.map((e) => (e.people ?? []).map((_, k) => ({ ...outline(SHAPES[e.image.src.match(/A\d\d/)[0]][k], e.image.width, e.image.height), glow: null })));
/** Slike se učitavaju kako im se posjetilac približava. Prva čeka da se učita 3D prizor ili da stranica krene: inače bi uzele internet videu i prizoru. Male kopije (sve zajedno oko 100 KB) dođu odmah, pa ni brz skrol ne naiđe na prazno. */
let free = false;
const soft = views.map((v) => v.firstChild), full = views.map((v) => v.lastChild);
function fetchNear() {
  if (free) for (const s of soft) if (!s.src) s.src = s.dataset.src;
  if (free) for (const i of [near, near + 1, near - 1]) {
    const img = full[i];
    if (!img || img.src) continue;
    img.onload = () => img.decode().catch(() => {}).then(() => { views[i].classList.add('here'); setTimeout(() => soft[i].remove(), 900); rest(); });
    img.onerror = () => { img.removeAttribute('src'); }; // pokuša ponovo kad se posjetilac vrati na događaj
    img.src = img.dataset.src;
  }
}

/** Sjaj se crta tek kad se skrol smiri, jedan po jedan: crtanje traje i inače bi zakočilo skrolanje. */
function rest(ms = 200) { clearTimeout(quiet); quiet = setTimeout(gleam, ms); }
function gleam() {
  const t = things[near]?.find((x) => !x.glow);
  if (!t || !views[near].classList.contains('here')) return;
  views[near].append(t.glow = glow(full[near], t)); void t.glow.offsetWidth; ask(); rest(60);
}

let size = { w: 1, h: 1, bar: 0, floor: [] }, want = 0, shown = 0, come = 0, here = 0, open = null, near = -1, frame = 0, last = 0, seen = null, hover = null, later = 0, finger = false, quiet = 0, turn = 0;
const top = () => scrollY + root.getBoundingClientRect().top;
const go = (p, behavior = calm ? 'instant' : 'smooth') => scrollTo({ top: top() + p * size.h + 1, behavior });
/** S timelinea se ide pravo na događaj: slika se pretopi u izabranu, a one između se ne listaju. */
const jump = (i) => { go(start[i], 'instant'); read(); shown = want; ask(); };

/** Gdje kamera gleda: stoji na jednom mjestu slike, pa između dva koraka pređe na sljedeće. */
function look(i, p) {
  const list = beats[i], q = clamp(p - start[i], 0, list.length - 1), k = Math.floor(q), t = calm ? Math.round(q - k) : smooth((q - k - 0.2) / 0.6), a = list[k], b = list[k + 1] ?? a;
  const at = (x) => (phone.matches && x.small) || x.at;
  return { at: at(a).map((v, j) => mix(v, at(b)[j], t)), dusk: mix(a.dusk ?? 0, b.dusk ?? 0, t) };
}

/** Gdje slika stoji na ekranu. Kroz cijeli događaj kamera polako ide naprijed, pa se skrol osjeti i kad događaj ima samo jedan korak. */
function place(k, p, at) {
  const { w, h, bar, floor } = size, { image } = EVENTS[k], small = phone.matches, field = small ? floor[k] + 0.02 * h : h; // na uskom ekranu slika stoji između trake s menijem i teksta, a ne ispod njih
  const push = calm ? 1 : 1 + 0.045 * clamp(p - start[k] + 0.5, 0, beats[k].length), s = Math.max(w / image.width, (field - bar) / image.height) * at[2] * push;
  const iw = image.width * s, ih = image.height * s, x = clamp(w * (small ? 0.58 : 0.67) - at[0] * iw, w - iw, 0), y = clamp(bar + (field - bar) * (small ? 0.44 : 0.48) - at[1] * ih, field - ih, bar);
  soft[k].style.transform = full[k].style.transform = `translate3d(${x}px,${y}px,0) scale(${s})`;
  for (const { glow: g } of things[k]) if (g) g.style.transform = `translate3d(${x + g.at[0] * s}px,${y + g.at[1] * s}px,0) scale(${s})`;
  return { x, y, s };
}

function draw(now) {
  frame = 0;
  const dt = Math.min(64, now - last), ease = 1 - Math.exp(-dt / 110); last = now;
  shown = calm || Math.abs(want - shown) > 3 ? want : shown + (want - shown) * ease;
  if (Math.abs(want - shown) < 0.0005) shown = want;
  here = calm || Math.abs(come - here) > 0.9 ? come : here + (come - here) * ease;
  if (Math.abs(come - here) < 0.0005) here = come;
  const p = shown, { w, h } = size, small = phone.matches;
  let i = n - 1; while (i > 0 && p < start[i] - 0.5 - (i > near ? -0.03 : 0.03)) i--; // malo zadrške, da slike ne trepere kad prst stoji na granici
  if (i !== near) arrive(i);

  // Prva slika sviće ispod početne: rub između njih je mrak, ali ni na pola puta nije prazno.
  stage.style.setProperty('--dawn', smooth((here - 0.15) / 0.4)); stage.style.setProperty('--here', here); stage.classList.toggle('in', here > 0.4);

  // Skrol bira događaj, a smjena slika i teksta ide sama (arrive, u CSS-u): gdje god da stranica stane, jedna slika se vidi cijela.
  const spot = { ...place(i, p, look(i, p).at), on: here > 0.8 }, beat = Math.round(clamp(p - start[i], 0, beats[i].length - 1));
  views[i].classList.toggle('set', here > 0.9); cards[i].inert = Boolean(open) && small;
  cards[i].querySelectorAll('.beat').forEach((b, j) => { b.classList.toggle('on', j <= beat); b.classList.toggle('now', j === beat); });

  const edge = small ? rail.offsetWidth + 14 : cards[i].offsetLeft + cards[i].offsetWidth + 12;
  seen = { i, ...spot, box: [edge, 64, w - 8, small ? size.floor[i] - 10 : h - 20] };
  for (const t of things[i]) { t.part = part(t); t.glow?.classList.toggle('off', !t.part); }
  for (const d of names) { const t = things[i][d.dataset.k], v = Number(d.dataset.n) === i && t.part; d.hidden = !v; if (v) d.style.transform = `translate(${v.x}px,${v.t}px)`; }

  const story = look(i, p), told = open && things[i][open.k]?.part;
  if (open && !told) show(null);
  if (told || story.dusk) { const a = story.at, f = EVENTS[i].image; dusk.style.setProperty('--x', `${told ? told.x : seen.x + a[0] * f.width * seen.s}px`); dusk.style.setProperty('--y', `${told ? (told.t + told.b) / 2 : seen.y + a[1] * f.height * seen.s}px`); }
  dusk.style.opacity = Math.max(story.dusk, told ? 0.66 : 0);
  if (small) who.style.transform = ''; else if (told) beside(told); // dok se gasi ostaje gdje je bila
  light();

  const j = Math.max(0, start.findLastIndex((s, k) => k < n && s <= p)), f = j + (j < n - 1 ? clamp((p - start[j]) / beats[j].length) : 0);
  rail.style.setProperty('--p', f / (n - 1));
  if (shown !== want || here !== come) ask();
}
/** Novi događaj: smjena slike i teksta, ljiljan na timelineu, link na izvore i slike za susjedne događaje. */
const FADE = 500; // isto trajanje je u hronologija.css
function arrive(i) {
  // Nova slika se pretopi preko stare. Stara ostaje ispod dok je nova ne pokrije, pa ni pri brzom skrolu nije prazno.
  const now = performance.now(), v = views[i];
  if (near >= 0) { views[near].left = now; views[near].classList.remove('on', 'set'); if (!calm && !(now - v.left < FADE)) v.animate([{ opacity: 0 }, { opacity: 1 }], { duration: FADE, easing: 'ease' }); }
  v.classList.add('on'); v.style.zIndex = ++turn - 1e6;
  cards.forEach((c, k) => { c.classList.toggle('on', k === i); c.inert = k !== i; });
  near = i; rail.style.setProperty('--at', i / (n - 1));
  marks.forEach((m, k) => { if (k === i) m.setAttribute('aria-current', 'step'); else m.removeAttribute('aria-current'); });
  info.href = `${FACTS}#dogadjaj-${EVENTS[i].fact}`; info.setAttribute('aria-label', `Izvori za ovaj događaj: ${EVENTS[i].year} ${EVENTS[i].title}`);
  fetchNear();
}
/** Bilješka stoji uz ono o čemu govori i ne prekriva ga ako ima mjesta: desno, lijevo, iznad ili ispod. */
function beside({ l, r, t, b }) {
  const [x0, y0, x1, y1] = seen.box, w = who.offsetWidth, h = who.offsetHeight, gap = 16, room = [x1 - r, l - x0, t - y0, y1 - b], fits = room.findIndex((v, k) => v >= (k < 2 ? w : h) + gap);
  const side = fits < 0 ? (room[0] > room[1] ? 0 : 1) : fits, mid = (l + r - w) / 2, level = t + Math.min(90, (b - t) / 2) - h / 2;
  const x = side === 0 ? r + gap : side === 1 ? l - gap - w : mid, y = side === 2 ? t - gap - h : side === 3 ? b + gap : level;
  who.style.transform = `translate(${Math.round(clamp(x, x0, x1 - w))}px,${Math.round(clamp(y, y0, y1 - h))}px)`;
}
/** Dio lika koji se vidi pored teksta: sredina i rubovi na ekranu. Ništa ako je premalo da se pogodi. */
const pen = document.createElement('canvas').getContext('2d'), GRID = 9;
function part({ path, box: t }) {
  const { x, y, s, box: b, on } = seen, l = Math.max(b[0], x + t[0] * s), u = Math.max(b[1], y + t[1] * s), w = Math.min(b[2], x + t[2] * s) - l, h = Math.min(b[3], y + t[3] * s) - u;
  if (!on || w <= 0 || h <= 0) return null;
  const cw = w / GRID / 2, ch = h / GRID / 2; let count = 0, sum = 0, x0 = Infinity, x1 = 0, y0 = Infinity, y1 = 0;
  for (let i = 0; i < GRID; i++) for (let j = 0; j < GRID; j++) {
    const px = l + ((i + 0.5) / GRID) * w, py = u + ((j + 0.5) / GRID) * h;
    if (pen.isPointInPath(path, (px - x) / s, (py - y) / s)) { count++; sum += px; x0 = Math.min(x0, px - cw); x1 = Math.max(x1, px + cw); y0 = Math.min(y0, py - ch); y1 = Math.max(y1, py + ch); }
  }
  return (count / GRID ** 2) * w * h >= Math.min(900, (t[2] - t[0]) * (t[3] - t[1]) * s * s * 0.15) ? { x: sum / count, l: x0, r: x1, t: y0, b: y1 } : null;
}
/** Šta je pod mišem ili prstom. Manji predmet ima prednost, a uz rub ima malo mjesta za promašaj. */
function hit(cx, cy, slack) {
  if (!seen?.on) return null;
  const r = stage.getBoundingClientRect(), a = cx - r.left, b = cy - r.top, [l, t, w, f] = seen.box;
  if (a < l || b < t || a > w || b > f) return null;
  const px = (a - seen.x) / seen.s, py = (b - seen.y) / seen.s, list = things[seen.i].map((o, k) => ({ o, k })).filter(({ o }) => o.part).sort((m, n) => m.o.area - n.o.area);
  pen.lineWidth = (2 * slack) / seen.s;
  const found = list.find(({ o }) => o.area * seen.s ** 2 < 4000 && pen.isPointInStroke(o.path, px, py)) ?? list.find(({ o }) => pen.isPointInPath(o.path, px, py)) ?? list.find(({ o }) => pen.isPointInStroke(o.path, px, py));
  return found ? found.k : null;
}
/** Jače svjetlo za ono na šta pokazuje miš ili što je otvoreno; ostalo se dotle ugasi. */
function light() {
  stage.classList.toggle('over', hover !== null); stage.classList.toggle('told', Boolean(open));
  things.forEach((list, i) => list.forEach((t, k) => t.glow?.classList.toggle('lit', i === near && k === (open?.k ?? hover))));
}
const ask = () => { if (!frame) { if (performance.now() - last > 100) last = performance.now() - 16; frame = requestAnimationFrame(draw); } };
function read() {
  if (!size.h) return; // sakriveno, npr. u alatu za poređenje
  if (!free && scrollY > 40) { free = true; fetchNear(); }
  rest(); want = clamp((scrollY - top()) / size.h, 0, total - 1); come = clamp(1 - root.getBoundingClientRect().top / size.h);
  if (open && Math.abs(want - open.p) > 0.12) { hover = null; show(null); }
  ask();
}
function measure() {
  const head = document.querySelector('.top');
  size = { w: stage.clientWidth, h: stage.clientHeight, bar: getComputedStyle(head).position === 'fixed' ? head.offsetHeight : 0, floor: cards.map((c) => c.offsetTop) };
  views.forEach((v, k) => v.style.setProperty('--floor', `${size.floor[k]}px`)); read();
}

/**
 * Bilješka o onome što svijetli. Mišu se otvori čim zastane iznad i zatvori kad ode, bez klika.
 * Na dodir se otvori dodirom, a zatvori sama: sekunda i po za svaki red teksta (36 slova). Zatvara je i skrol i svaki sljedeći dodir.
 */
const LINE = 36, reading = (text) => 1500 * Math.max(2, Math.ceil(text.length / LINE));
function show(k, by) {
  clearTimeout(later);
  if (k !== null && k === open?.k) return;
  open = k === null ? null : { k, by, p: want };
  who.classList.toggle('on', Boolean(open)); who.classList.remove('timed');
  names.forEach((d) => d.setAttribute('aria-expanded', Boolean(open) && Number(d.dataset.n) === near && Number(d.dataset.k) === k));
  if (open) {
    const { name, text } = EVENTS[near].people[k];
    who.children[0].textContent = name; who.children[1].textContent = text;
    if (by === 'touch') { const ms = reading(text); who.style.setProperty('--read', `${ms}ms`); void who.offsetWidth; who.classList.add('timed'); later = setTimeout(() => show(null), ms); }
  }
  ask();
}
function aim(k) {
  if (k === hover) return;
  hover = k; clearTimeout(later);
  if (k !== null) later = setTimeout(() => show(k, 'mouse'), 130); else if (open) later = setTimeout(() => show(null), 350);
  light();
}
const own = (e) => e.target.closest('a,button,.rail,.who');
// Šta je dodirnulo ekran pamti se ovdje: iPhone uz sam `click` i za prst javi „mouse“ (WebKit 282988), pa se bilješka ne bi zatvorila.
stage.addEventListener('pointerdown', (e) => { finger = e.pointerType !== 'mouse'; });
stage.addEventListener('pointermove', (e) => {
  if (e.pointerType !== 'mouse') return;
  if (e.target.closest('.who')) { hover = null; clearTimeout(later); return; } // s predmeta se smije preći na bilješku
  if (open?.by === 'mouse' && hover === null) hover = open.k;
  aim(own(e) ? null : hit(e.clientX, e.clientY, 5));
});
stage.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') aim(null); });
stage.addEventListener('click', (e) => {
  if (finger && e.target.closest('.who')) return show(null);
  if (own(e)) return;
  const k = hit(e.clientX, e.clientY, finger ? 16 : 5);
  show(finger && k === open?.k ? null : k, finger ? 'touch' : 'mouse');
});
// Tastatura i čitač ekrana: dugme je nevidljivo, a pokazuje ga sjaj i bilješka.
for (const d of names) {
  d.onfocus = () => { if (d.matches(':focus-visible')) show(Number(d.dataset.k), 'key'); };
  d.onblur = () => { if (open?.by === 'key') show(null); };
  d.onclick = () => show(open?.k === Number(d.dataset.k) ? null : Number(d.dataset.k), 'key');
}

// Timeline: klik na godinu ili povlačenje.
let drag = null;
const pull = (e) => { const r = rail.getBoundingClientRect(), i = Math.round(clamp((e.clientY - r.top) / r.height) * (n - 1)); if (i !== near) jump(i); };
rail.addEventListener('pointerdown', (e) => { if (e.button) return; drag = { y: e.clientY, moved: false, hit: e.target.closest('li') }; rail.setPointerCapture(e.pointerId); });
rail.addEventListener('pointermove', (e) => { if (!drag) return; if (Math.abs(e.clientY - drag.y) > 5) { drag.moved = true; rail.classList.add('pulled'); } if (drag.moved) pull(e); });
const drop = (e) => { if (e.type === 'pointerup' && drag && !drag.moved && drag.hit) jump(marks.indexOf(drag.hit)); drag = null; rail.classList.remove('pulled'); };
rail.addEventListener('pointerup', drop); rail.addEventListener('pointercancel', drop);
marks.forEach((m, i) => { m.firstChild.onclick = (e) => { if (e.detail === 0) jump(i); }; }); // tastatura; miš i dodir su iznad

for (const a of document.querySelectorAll('a[href="#vrijeme"]')) a.onclick = (e) => { e.preventDefault(); go(0); };
// Dugme uz 1530. radi isto što i ono na početnoj, pa ima i isti natpis: dok se prizor učitava, čeka.
const enter = document.getElementById('enter'), twin = root.querySelector('[data-enter]');
const mirror = () => { twin.disabled = enter.disabled; twin.textContent = enter.textContent; if (!enter.disabled) { free = true; fetchNear(); } };
new MutationObserver(mirror).observe(enter, { attributes: true, childList: true });
twin.onclick = () => enter.click();
addEventListener('keydown', (e) => {
  if (document.documentElement.classList.contains('immersive')) return;
  if (e.key === 'Escape' && open) return show(null);
  const d = { ArrowDown: 1, ArrowUp: -1 }[e.key], r = root.getBoundingClientRect();
  if (!d || e.altKey || e.ctrlKey || e.metaKey || r.top > 8 || e.target.closest?.('input,select,textarea')) return;
  const next = d > 0 ? Math.floor(want + 0.02) + 1 : Math.ceil(want - 0.02) - 1;
  if (next < 0 || next > total - 1) return; // prije prvog i poslije zadnjeg stranica se lista obično
  e.preventDefault(); go(next);
});
addEventListener('scroll', read, { passive: true }); addEventListener('resize', measure); phone.addEventListener('change', measure);
measure(); shown = want; here = come; ask(); mirror();
const land = () => { if (location.hash === '#vrijeme' && !history.state?.prizor) go(0, 'instant'); };
if (performance.getEntriesByType('navigation')[0]?.type === 'navigate') { land(); if (document.readyState !== 'complete') addEventListener('load', land, { once: true }); } // „Nazad“ i osvježavanje vraćaju mjesto na kojem je posjetilac bio
