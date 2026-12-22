/**
 * Uvodni video: let dronom od Ljubice do logora, dok se 3D prizor učitava u pozadini. Snima ga tools/uvod.mjs.
 * Na kraju se preko zadnjeg kadra pojavi drvorez, pa klizne na svoje mjesto na početnoj. Kamera se pritom primakne, sumrak potamni, a grad se otkrije iza drvoreza.
 * Ne zavisi od 3D biblioteke, pa krene i prije nego se ona učita. Da li uvod uopšte ide, odlučuje kratka skripta na vrhu stranice.
 */
export const BLEND = 13.2, CLOSE = 3400; // sekunda videa kad počne prelaz i koliko prelaz traje, u ms
/** Gdje je drvorez u zadnjem kadru: [lijevo, gore, širina, visina] kao dio slike. Mjere ispisuje alat za snimanje. */
export const ART = { racunar: [0.3605, -0.142, 0.4414, 1.42], telefon: [0.0192, 0.1109, 0.981, 0.8606] };
export const LINES = [
  [0.3, 2.3, 'Ključ na Sani, 30. augusta 1530.', 'Rekonstrukcija prema maketi iz Vojnog muzeja i drvorezu'],
  [2.6, 4, 'Tabor', 'Za 1530. nije potvrđen'], [4.2, 5.7, 'Osmougaona kula'], [6.5, 7.8, 'Istočna kula'], [8.5, 9.9, 'Ulaz'], [10.5, 12, 'Podgrađe'],
];

const page = globalThis.document?.documentElement, $ = (id) => document.getElementById(id);
const ready = () => document.body.classList.contains('ready'); // 3D prizor je učitan (app.js)

/** Čeka da se video preuzme, pa tek onda počinje učitavanje prizora: na sporijoj vezi bi mu inače uzelo internet i video bi stao. */
export async function first() {
  const video = $('fly');
  while (page.classList.contains('film')) {
    const b = video.buffered;
    if (b.length && (b.end(b.length - 1) > video.duration - 0.2 || video.networkState === video.NETWORK_IDLE)) return; // cijeli je tu, ili preglednik ne želi više unaprijed
    await new Promise((r) => setTimeout(r, 50));
  }
}

/** Pomak i veličina koji sliku s početne dovedu tačno preko drvoreza u zadnjem kadru videa. */
export function overlay(video, size, art, img, natural) {
  const s = Math.max(video.width / size.w, video.height / size.h), w = size.w * s, h = size.h * s; // video ispunjava okvir (object-fit: cover)
  const x = video.left + (video.width - w) / 2 + (art[0] + art[2] / 2) * w, y = video.top + (video.height - h) / 2 + (art[1] + art[3] / 2) * h;
  const high = Math.min(img.height, (img.width * natural.h) / natural.w); // sam crtež može biti manji od svog okvira (object-fit: contain)
  return { x: x - img.left - img.width / 2, y: y - img.top - img.height / 2, scale: (art[3] * h) / high };
}

function start() {
  const video = $('fly'), line = $('film-line'), intro = $('intro'), img = intro.querySelector('img');
  let shown = null, over = false, at = 0, seen = performance.now(), idle = 0;

  /** Na kraju prelazi u početnu; `quick` je kad posjetilac preskoči ili video ne može dalje. */
  async function finish(quick) {
    if (over) return;
    over = true; clearInterval(guard); removeEventListener('keydown', key); line.classList.remove('on');
    // Traka za listanje se vraća tek na kraju: mjesto za nju se ostavi unaprijed, da se ništa ne pomjeri.
    page.style.overflow = 'scroll'; const bar = innerWidth - page.clientWidth; page.style.overflow = '';
    page.style.setProperty('--bar', `${bar}px`);
    page.classList.add('closing');
    const deep = 'rgb(16,44,46)', all = [];
    if (quick) all.push(intro.animate([{ opacity: 0, backgroundColor: deep }, { opacity: 1, backgroundColor: deep }], { duration: 600, easing: 'ease', fill: 'both' }));
    else {
      const o = overlay(video.getBoundingClientRect(), { w: video.videoWidth, h: video.videoHeight }, ART[video.dataset.name], img.getBoundingClientRect(), { w: img.naturalWidth, h: img.naturalHeight });
      const away = `translate(${o.x}px, ${o.y}px) scale(${o.scale})`, time = { duration: CLOSE, fill: 'both' };
      const near = getComputedStyle(page).getPropertyValue('--close').trim() || 'none', push = [{ transform: 'none' }, { transform: 'none', offset: 0.46, easing: 'cubic-bezier(.6,0,.2,1)' }, { transform: near }];
      all.push(
        img.animate([{ transform: away, opacity: 0, easing: 'ease-out' }, { transform: away, opacity: 0.5, offset: 0.27 }, { transform: away, opacity: 0.5, offset: 0.4 }, { transform: away, opacity: 1, offset: 0.54, easing: 'cubic-bezier(.6,0,.2,1)' }, { transform: 'none', opacity: 1 }], time),
        intro.animate([{ clipPath: 'inset(6svh 0 0)' }, { clipPath: 'inset(6svh 0 0)', offset: 0.42 }, { clipPath: 'inset(0)', offset: 0.56 }, { clipPath: 'inset(0)' }], time),
        // Video i pozadina početne su isti kadar: zajedno se primaknu, a pozadina se usput pojavi preko videa.
        video.animate(push, time), intro.animate(push, { ...time, pseudoElement: '::before' }),
        ...['::before', '::after'].map((pseudoElement) => intro.animate([{ opacity: 0 }, { opacity: 0, offset: 0.5 }, { opacity: 1, offset: 0.88 }, { opacity: 1 }], { ...time, pseudoElement })),
        ...[intro.querySelector('.intro-text'), document.querySelector('.top')].map((n) => n.animate([{ opacity: 0 }, { opacity: 0, offset: 0.78 }, { opacity: 1 }], time)),
      );
    }
    await Promise.all(all.map((a) => a.finished));
    try { sessionStorage.setItem('uvod', '1'); } catch { /* privatni način rada */ }
    page.classList.remove('film', 'closing');
    for (const a of all) a.cancel();
    video.pause(); video.removeAttribute('src'); video.load(); // oslobodi memoriju za 3D prizor
  }
  const key = (e) => { if (e.key === 'Escape' && ready()) finish(true); };

  // Dok se stranica ne vidi (kartica u pozadini, aplikacija tek kreće) preglednik ne pušta video. To nije kvar: guard ga pusti kad se otvori.
  const play = () => video.play().catch((e) => { if (e.name !== 'AbortError' && !document.hidden) finish(true); }); // npr. iPhone u štednji baterije ne pušta video sam

  // Ako video ne krene ili zapinje jer je veza spora, posjetilac dobije početnu umjesto čekanja. Broje se svi zastoji zajedno.
  const guard = setInterval(() => {
    const now = performance.now();
    if (video.currentTime >= BLEND) return finish(); // i kad se sličice ne crtaju, pa tick() ispod stoji
    if (video.currentTime === at && !document.hidden) { idle += Math.min(now - seen, 500); if (video.paused) play(); } // u pozadini se ovo rijetko poziva, pa prvi razmak nije zastoj
    else if (!at) idle = 0;
    at = video.currentTime; seen = now;
    if (idle > (at ? 1500 : 5000)) finish(true);
  }, 250);
  (function tick() {
    if (over) return;
    const t = video.currentTime;
    const l = LINES.find((x) => t >= x[0] && t < x[1]) ?? null;
    if (l !== shown) { shown = l; line.classList.toggle('on', !!l); if (l) line.innerHTML = l[2] + (l[3] ? `<small>${l[3]}</small>` : ''); }
    if (t >= BLEND) finish(); else requestAnimationFrame(tick);
  })();
  addEventListener('keydown', key);
  $('skip').onclick = () => finish(true);
  video.onerror = () => finish(true);
  play();
}

if (page?.classList.contains('film')) start();
