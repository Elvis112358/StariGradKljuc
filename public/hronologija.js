/** Ključ kroz vrijeme: hronologija ispod prizora. Skrol vodi kroz događaje iz hronologija-tekst.js, a timeline lijevo pokazuje gdje smo. */
import { EVENTS } from './hronologija-tekst.js';
import { SHAPES } from './hronologija-obrisi.js';
import { glow, outline } from './sjaj.js';

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, phone = matchMedia('(max-width:700px),(max-aspect-ratio:6/5)'), touch = matchMedia('(hover:none)').matches;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), smooth = (x) => { const u = clamp(x); return u * u * (3 - 2 * u); }, mix = (a, b, t) => a + (b - a) * t;
const FACTS = 'cinjenice.html';

// Jedan korak skrola je jedna visina ekrana. Događaj ima onoliko koraka koliko i rečenica.
const beats = EVENTS.map((e) => e.beats ?? e.story.map((text) => ({ at: [0.5, 0.5, 1], text })));
const start = beats.reduce((s, b) => [...s, s.at(-1) + b.length], [0]), total = start.at(-1), n = EVENTS.length;

const root = document.getElementById('vrijeme');
root.setAttribute('aria-label', 'Ključ kroz vrijeme');
root.innerHTML = `<div class="stage">
  ${EVENTS.map((e, i) => (e.image ? `<div class="picture" data-n="${i}"><img data-src="${e.image.src}" width="${e.image.width}" height="${e.image.height}" alt="${e.image.alt}" decoding="async"></div>` : '')).join('')}
  <div class="shade"></div><div class="dusk"></div>
  ${EVENTS.map((e, i) => `<article class="card" data-n="${i}"><h2><span>${e.year}</span> ${e.title}</h2>${beats[i].map((b) => `<p class="beat">${b.text}</p>`).join('')}
    ${e.enter ? '<button type="button" class="primary" data-enter></button>' : ''}
    <div class="foot">${e.people ? `<p>${touch ? 'Dodirni' : 'Klikni na'} ono što na slici svijetli i saznaj više.</p>` : ''}
    <p>${e.image ? 'Prizor je zamišljen, a slika izrađena uz AI. ' : ''}<a href="${FACTS}${e.fact ? `#dogadjaj-${e.fact}` : ''}">${e.fact ? 'Šta kažu izvori' : 'Sve činjenice i izvori'}</a></p></div></article>`).join('')}
  ${EVENTS.map((e, i) => (e.people ?? []).map((p, k) => `<button type="button" class="name" data-n="${i}" data-k="${k}">${p.name}</button>`).join('')).join('')}
  <aside class="who" aria-live="polite" hidden><h3></h3><p></p><button type="button">Zatvori</button></aside>
  <nav class="rail" aria-label="Hronologija"><i class="gone"></i><i class="lily"></i><ol>${EVENTS.map((e, i) => `<li style="top:${(i / (n - 1)) * 100}%"><button type="button" aria-label="${e.year} ${e.title}"><b>${e.year}</b><b class="tiny">${e.tiny ?? e.year}</b><em>${e.title}</em></button></li>`).join('')}</ol></nav></div>`;
root.style.setProperty('--total', total);

const stage = root.querySelector('.stage'), rail = root.querySelector('.rail'), who = root.querySelector('.who'), shade = root.querySelector('.dusk');
const marks = [...rail.querySelectorAll('li')], cards = [...root.querySelectorAll('.card')], names = [...root.querySelectorAll('.name')];
const views = EVENTS.map((_, i) => root.querySelector(`.picture[data-n="${i}"]`));

// Ljudi i predmeti s opisom: obris za klik i platno sa sjajem, koje se nacrta kad se slika učita.
const things = EVENTS.map((e) => (e.people ?? []).map((_, k) => ({ ...outline(SHAPES[e.image.src.match(/A\d\d/)[0]][k], e.image.width, e.image.height), glow: null })));
/** Slike se učitavaju kako im se posjetilac približava. Prva čeka da se učita 3D prizor ili da stranica krene: inače bi uzele internet videu i prizoru. */
let free = false;
function fetchNear() {
  if (free) for (const i of [near, near + 1, near - 1]) {
    const img = views[i]?.firstChild;
    if (!img || img.src) continue;
    img.onload = () => { views[i].classList.add('here'); for (const t of things[i]) views[i].append(t.glow = glow(img, t)); ask(); };
    img.onerror = () => { img.removeAttribute('src'); }; // pokuša ponovo kad se posjetilac vrati na događaj
    img.src = img.dataset.src;
  }
}

let size = { w: 1, h: 1 }, want = 0, shown = 0, open = null, near = -1, frame = 0, last = 0, cam = null, seen = null, mouse = null, hover = null;
const top = () => scrollY + root.getBoundingClientRect().top;
const go = (p, behavior = calm ? 'instant' : 'smooth') => scrollTo({ top: top() + p * size.h + 1, behavior });

/** Gdje kamera gleda: stoji na jednom mjestu slike, pa pred kraj koraka pređe na sljedeće. */
function look(i, p) {
  const list = beats[i], q = clamp(p - start[i], 0, list.length - 1), k = Math.floor(q), t = calm ? Math.round(q - k) : smooth((q - k - 0.35) / 0.65), a = list[k], b = list[k + 1] ?? a;
  const at = (x) => (phone.matches && x.small) || x.at;
  return { at: at(a).map((v, j) => mix(v, at(b)[j], t)), dusk: mix(a.dusk ?? 0, b.dusk ?? 0, t) };
}

function draw(now) {
  frame = 0;
  const dt = Math.min(64, now - last); last = now;
  shown = calm || Math.abs(want - shown) > 3 ? want : shown + (want - shown) * (1 - Math.exp(-dt / 110));
  if (Math.abs(want - shown) < 0.0005) shown = want;
  const p = shown, { w, h } = size;
  let i = n - 1; while (i > 0 && p < start[i] - 0.3) i--;
  EVENTS.forEach((e, k) => {
    const into = k ? smooth((p - start[k] + 0.3) / 0.22) : 1, out = k < n - 1 ? 1 - smooth((p - start[k + 1] + 0.55) / 0.22) : 1;
    const card = cards[k], on = calm ? Number(k === i) : Math.min(into, out), seen = calm ? on : Math.min(k ? smooth((p - start[k] + 0.45) / 0.35) : 1, k < n - 1 ? 1 - smooth((p - start[k + 1] + 0.45) / 0.35) : 1);
    card.style.opacity = open ? 0 : on; card.inert = on < 0.5 || Boolean(open);
    if (views[k]) { views[k].style.opacity = seen; views[k].style.visibility = seen ? 'visible' : 'hidden'; }
    card.querySelectorAll('.beat').forEach((b, j) => b.classList.toggle('on', j === 0 || p >= start[k] + j - 0.35));
  });

  const e = EVENTS[i];
  let moving = false;
  if (e.image) {
    const base = look(i, p), goal = open ? { at: e.people[open.k].at, dusk: 0.8 } : base, small = phone.matches;
    // Klik na osobu primakne kameru postepeno; skrol je već postepen sam po sebi.
    if (!cam || cam.i !== i || calm) cam = { i, at: [...goal.at], dusk: goal.dusk, free: 0 };
    else if (cam.free > 0) { const s = 1 - Math.exp(-dt / 170); cam.at = cam.at.map((v, j) => mix(v, goal.at[j], s)); cam.dusk = mix(cam.dusk, goal.dusk, s); cam.free -= dt; moving = true; } else { cam.at = [...goal.at]; cam.dusk = goal.dusk; }
    const [fx, fy, z] = cam.at, field = small ? h * 0.74 : h, s = Math.max(w / e.image.width, field / e.image.height) * z, iw = e.image.width * s, ih = e.image.height * s, tx = small ? 0.58 : 0.67, ty = small ? 0.42 : 0.48;
    const x = clamp(w * tx - fx * iw, w - iw, 0), y = clamp(field * ty - fy * ih, field - ih, 0); // na telefonu donji dio ekrana pripada tekstu
    views[i].firstChild.style.transform = `translate3d(${x}px,${y}px,0) scale(${s})`;
    shade.style.opacity = cam.dusk; shade.style.setProperty('--x', `${x + fx * iw}px`); shade.style.setProperty('--y', `${y + fy * ih}px`);
    const edge = small ? rail.offsetWidth + 14 : cards[i].getBoundingClientRect().right + 12, floor = small ? (open ? who : cards[i]).offsetTop - 10 : h - 20;
    seen = { i, x, y, s, box: [edge, 64, w - 8, floor], on: Number(cards[i].style.opacity) + Number(Boolean(open)) >= 0.5 };
    for (const t of things[i]) { t.part = part(t); if (t.glow) { t.glow.style.transform = `translate3d(${x + t.glow.at[0] * s}px,${y + t.glow.at[1] * s}px,0) scale(${s})`; t.glow.classList.toggle('off', !t.part); } }
    for (const d of names) {
      const k = Number(d.dataset.k), v = Number(d.dataset.n) === i && things[i][k].part;
      d.hidden = !v; if (v) { const half = d.offsetWidth / 2 + 6; d.style.transform = `translate(${clamp(v.x, seen.box[0] + half, w - half)}px,${Math.max(v.top - 12, 104)}px) translate(-50%,-100%)`; d.setAttribute('aria-pressed', open?.k === k); }
    }
    point();
  } else { shade.style.opacity = 0; seen = null; for (const d of names) d.hidden = true; point(); }

  const j = Math.max(0, start.findLastIndex((s, k) => k < n && s <= p)), f = j + (j < n - 1 ? clamp((p - start[j]) / beats[j].length) : 0);
  rail.style.setProperty('--p', f / (n - 1));
  if (i !== near) { near = i; rail.style.setProperty('--at', i / (n - 1)); marks.forEach((m, k) => { if (k === i) m.setAttribute('aria-current', 'step'); else m.removeAttribute('aria-current'); }); fetchNear(); }
  if (moving || shown !== want) ask();
}
/** Dio lika koji se vidi pored teksta: gdje mu je sredina i vrh na ekranu. Ništa ako je premalo da se klikne. */
const pen = document.createElement('canvas').getContext('2d'), GRID = 9;
function part({ path, box: t }) {
  const { x, y, s, box: b, on } = seen, l = Math.max(b[0], x + t[0] * s), u = Math.max(b[1], y + t[1] * s), w = Math.min(b[2], x + t[2] * s) - l, h = Math.min(b[3], y + t[3] * s) - u;
  if (!on || w <= 0 || h <= 0) return null;
  let count = 0, sum = 0, high = Infinity;
  for (let i = 0; i < GRID; i++) for (let j = 0; j < GRID; j++) {
    const px = l + ((i + 0.5) / GRID) * w, py = u + ((j + 0.5) / GRID) * h;
    if (pen.isPointInPath(path, (px - x) / s, (py - y) / s)) { count++; sum += px; high = Math.min(high, py - (h / GRID) / 2); }
  }
  return (count / GRID ** 2) * w * h >= Math.min(900, (t[2] - t[0]) * (t[3] - t[1]) * s * s * 0.15) ? { x: sum / count, top: high } : null;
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
/** Jače svjetlo i ime za ono na šta pokazuje miš, tastatura ili što je otvoreno. */
function point() {
  const key = names.find((d) => !d.hidden && d.matches(':focus-visible'));
  hover = mouse && hit(...mouse, 5);
  stage.classList.toggle('over', hover !== null); stage.classList.toggle('told', Boolean(open));
  things.forEach((list, i) => list.forEach((t, k) => t.glow?.classList.toggle('lit', i === seen?.i && (k === hover || k === open?.k || k === Number(key?.dataset.k ?? -1)))));
  for (const d of names) d.classList.toggle('on', Number(d.dataset.n) === seen?.i && Number(d.dataset.k) === hover && hover !== open?.k);
}
const ask = () => { if (!frame) { if (performance.now() - last > 100) last = performance.now() - 16; frame = requestAnimationFrame(draw); } };
function read() {
  if (!size.h) return; // sakriveno, npr. u alatu za poređenje
  if (!free && scrollY > 40) { free = true; fetchNear(); }
  want = clamp((scrollY - top()) / size.h, 0, total - 1);
  if (open && Math.abs(want - open.p) > 0.12) show(null);
  ask();
}
function measure() { size = { w: stage.clientWidth, h: stage.clientHeight }; read(); }

/** Klik na lik: primakne kameru i umjesto priče pokaže ko je to. */
function show(k) {
  const back = open?.k;
  open = k === null ? null : { k, p: want };
  if (cam) cam.free = 1200;
  who.hidden = !open;
  if (open) { const p = EVENTS[near].people[k]; who.children[0].textContent = p.name; who.children[1].textContent = p.text; }
  else if (who.contains(document.activeElement) || document.activeElement === document.body) names.find((d) => !d.hidden && Number(d.dataset.k) === back)?.focus({ preventScroll: true, focusVisible: false });
  ask();
}
for (const d of names) d.onclick = () => show(open?.k === Number(d.dataset.k) ? null : Number(d.dataset.k)); // tastatura i čitač ekrana
for (const d of names) d.onfocus = d.onblur = point;
const own = (e) => e.target.closest('a,button,.rail,.who');
stage.addEventListener('pointermove', (e) => { if (e.pointerType !== 'mouse') return; mouse = own(e) ? null : [e.clientX, e.clientY]; point(); });
stage.addEventListener('pointerleave', () => { mouse = null; point(); });
stage.addEventListener('click', (e) => { if (own(e)) return; const k = hit(e.clientX, e.clientY, e.pointerType === 'mouse' ? 5 : 16); if (k !== null) show(open?.k === k ? null : k); else if (open) show(null); });
who.lastElementChild.onclick = () => show(null);

// Timeline: klik na godinu ili povlačenje.
let drag = null;
const pull = (e) => { const r = rail.getBoundingClientRect(), f = clamp((e.clientY - r.top) / r.height) * (n - 1), i = Math.min(n - 2, Math.floor(f)); go(mix(start[i], start[i + 1], f - i), 'instant'); };
rail.addEventListener('pointerdown', (e) => { if (e.button) return; drag = { y: e.clientY, moved: false, hit: e.target.closest('li') }; rail.setPointerCapture(e.pointerId); });
rail.addEventListener('pointermove', (e) => { if (!drag) return; if (Math.abs(e.clientY - drag.y) > 5) { drag.moved = true; rail.classList.add('pulled'); } if (drag.moved) pull(e); });
const drop = (e) => { if (e.type === 'pointerup' && drag && !drag.moved && drag.hit) go(start[marks.indexOf(drag.hit)]); drag = null; rail.classList.remove('pulled'); };
rail.addEventListener('pointerup', drop); rail.addEventListener('pointercancel', drop);
marks.forEach((m, i) => { m.firstChild.onclick = (e) => { if (e.detail === 0) go(start[i]); }; }); // tastatura; miš i dodir su iznad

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
measure(); shown = want; ask(); mirror();
const land = () => { if (location.hash === '#vrijeme' && !history.state?.prizor) go(0, 'instant'); };
if (performance.getEntriesByType('navigation')[0]?.type === 'navigate') { land(); if (document.readyState !== 'complete') addEventListener('load', land, { once: true }); } // „Nazad“ i osvježavanje vraćaju mjesto na kojem je posjetilac bio
