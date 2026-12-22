import { EVENTS } from './dogadjaji.js';

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, phone = matchMedia('(max-width:700px),(max-aspect-ratio:6/5)');
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), smooth = (x) => { const u = clamp(x); return u * u * (3 - 2 * u); }, mix = (a, b, t) => a + (b - a) * t;
const FACTS = 'cinjenice.html';

// Jedan korak skrola je jedna visina ekrana. Događaj ima onoliko koraka koliko i rečenica.
const beats = EVENTS.map((e) => e.beats ?? e.story.map((text) => ({ at: [0.5, 0.5, 1], text })));
const start = beats.reduce((s, b) => [...s, s.at(-1) + b.length], [0]), total = start.at(-1), n = EVENTS.length;

const root = document.getElementById('vrijeme');
root.setAttribute('aria-label', 'Ključ kroz vrijeme');
root.innerHTML = `<div class="stage">
  ${EVENTS.map((e, i) => (e.image ? `<div class="picture" data-n="${i}"><img src="${e.image.src}" width="${e.image.width}" height="${e.image.height}" alt="${e.image.alt}" decoding="async" loading="lazy"></div>`
    : `<p class="missing" data-n="${i}">${e.year === 'Danas' ? 'Ovdje dolazi fotografija' : `Ovdje dolazi slika A${String(i + 1).padStart(2, '0')}`}</p>`)).join('')}
  <div class="shade"></div><div class="dusk"></div>
  ${EVENTS.map((e, i) => `<article class="card" data-n="${i}"><h2><span>${e.year}</span> ${e.title}</h2>${beats[i].map((b) => `<p class="beat">${b.text}</p>`).join('')}
    ${e.enter ? '<button type="button" class="primary" data-enter>Zakorači u 1530.</button>' : ''}
    <div class="foot">${e.people ? `<p>${e.hint ?? 'Klikni na tačke na slici i saznaj ko je ko.'}</p>` : ''}
    <p>${e.image ? 'Prizor je zamišljen, a slika izrađena uz AI. ' : ''}<a href="${FACTS}${e.fact ? `#dogadjaj-${e.fact}` : ''}">${e.fact ? 'Šta kažu izvori' : 'Sve činjenice i izvori'}</a></p></div></article>`).join('')}
  ${EVENTS.map((e, i) => (e.people ?? []).map((p, k) => `<button type="button" class="dot" data-n="${i}" data-k="${k}"><span>${p.name}</span></button>`).join('')).join('')}
  <aside class="who" aria-live="polite" hidden><h3></h3><p></p><button type="button">Zatvori</button></aside>
  <nav class="rail" aria-label="Hronologija"><i class="gone"></i><ol>${EVENTS.map((e, i) => `<li style="top:${(i / (n - 1)) * 100}%"><button type="button" aria-label="${e.year} ${e.title}"><b>${e.year}</b><b class="tiny">${e.tiny ?? e.year}</b><em>${e.title}</em></button></li>`).join('')}</ol></nav></div>`;
root.style.setProperty('--total', total);

const stage = root.querySelector('.stage'), rail = root.querySelector('.rail'), who = root.querySelector('.who'), shade = root.querySelector('.dusk');
const marks = [...rail.querySelectorAll('li')], cards = [...root.querySelectorAll('.card')], dots = [...root.querySelectorAll('.dot')];
const views = EVENTS.map((_, i) => root.querySelector(`.picture[data-n="${i}"],.missing[data-n="${i}"]`));

let size = { w: 1, h: 1 }, want = 0, shown = 0, open = null, near = -1, frame = 0, last = 0, cam = null;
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
    views[k].style.opacity = seen; views[k].style.visibility = seen ? 'visible' : 'hidden';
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
    for (const d of dots) {
      const [a, b] = EVENTS[d.dataset.n].people[d.dataset.k].dot, dx = x + a * iw, dy = y + b * ih, off = Number(d.dataset.n) !== i || dx < edge || dx > w - 24 || dy < 60 || dy > floor || Number(cards[i].style.opacity) + Number(Boolean(open)) < 0.5;
      d.hidden = off; if (!off) { d.style.transform = `translate(${dx}px,${dy}px)`; d.classList.toggle('left', dx > w - 240); d.setAttribute('aria-pressed', open?.k === Number(d.dataset.k)); }
    }
  } else { shade.style.opacity = 0; for (const d of dots) d.hidden = true; }

  const j = Math.max(0, start.findLastIndex((s, k) => k < n && s <= p)), f = j + (j < n - 1 ? clamp((p - start[j]) / beats[j].length) : 0);
  rail.style.setProperty('--p', f / (n - 1));
  if (i !== near) { near = i; marks.forEach((m, k) => { if (k === i) m.setAttribute('aria-current', 'step'); else m.removeAttribute('aria-current'); }); }
  if (moving || shown !== want) ask();
}
const ask = () => { if (!frame) { if (performance.now() - last > 100) last = performance.now() - 16; frame = requestAnimationFrame(draw); } };
function read() {
  want = clamp((scrollY - top()) / size.h, 0, total - 1);
  if (open && Math.abs(want - open.p) > 0.12) show(null);
  ask();
}
function measure() { size = { w: stage.clientWidth, h: stage.clientHeight }; read(); }

/** Tačka na slici: primakne kameru i umjesto priče pokaže ko je to. */
function show(k) {
  const back = open?.k;
  open = k === null ? null : { k, p: want };
  if (cam) cam.free = 1200;
  who.hidden = !open;
  if (open) { const p = EVENTS[near].people[k]; who.children[0].textContent = p.name; who.children[1].textContent = p.text; }
  else if (who.contains(document.activeElement) || document.activeElement === document.body) dots.find((d) => Number(d.dataset.k) === back)?.focus({ preventScroll: true });
  ask();
}
for (const d of dots) d.onclick = () => show(open?.k === Number(d.dataset.k) ? null : Number(d.dataset.k));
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
root.querySelector('[data-enter]').onclick = () => { const b = document.getElementById('enter'); if (!b.disabled) b.click(); };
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
measure(); shown = want; ask();
if (location.hash === '#vrijeme') go(0, 'instant');
