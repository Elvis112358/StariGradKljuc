import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { HeightGrid, toScene } from './geo.js';
import { buildMapped, buildSpeculative, buildTerrain } from './layers.js';

const $ = (id) => document.getElementById(id);
const root = $('model'), wrap = $('scene'), status = $('status'), art = $('art'), blend = $('blend');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

/**
 * Pogledi na 1530: [istok, sjever, visina iznad tla] kamere i cilja, vidni ugao, žarište sjene.
 * Uz `abs` je visina računata od h0, a ne od tla.
 * `sure` je najslabija karika onoga što se u kadru vidi.
 */
/** Uz svaki pogled stoji šta je odakle: drvorez, pisani izvor, karta, današnje stanje ili pretpostavka. */
const ZAVOD = '<a target="_blank" rel="noopener" href="https://www.kulturnonaslijedjeusk.ba/bs/clanak/graditeljska-cjelina-stari-grad-kljuc/55">Zavod za zaštitu kulturnog naslijeđa USK</a>';
const VIEWS = {
  logor: { from: [475.2, 303.6, 2.5], to: [452, 279, 6.4], fov: 56, focus: [[290, 120, -90], 330], sure: 'inferred', title: 'Logor na Sani',
    text: 'Ovdje stoji crtač. Poslanstvo cara Ferdinanda noćilo je 30. augusta 1530. „preko Sane, na jednom polju“.',
    source: { 'Drvorez': 'šator, čovjek koji pokazuje, onaj u šatoru i raspored kula.', 'Zaključeno': 'mjesto logora, po tome kako se odavde nižu litica, kule i Ljubica.', 'Pretpostavka': 'vatra, konji, kola, odjeća i boje.' } },
  podgradje: { from: [182, 208, 17], to: [116, 100, 8], fov: 50, focus: [[130, 135, -65], 85], sure: 'speculative', title: 'Podgrađe',
    text: 'Zbijene kuće ispod tvrđave. Naselje Podključ spominje se kao varoš već 1446. godine.',
    source: { 'Drvorez': 'kuće i crkva s tornjem na padini prema crtaču.', 'Drugi izvori': 'povelja kralja Tomaša iz 1446. potvrđuje da je naselje postojalo, ali ne i kako je izgledalo. Odluka o nacionalnom spomeniku podgrađe smješta ispod južnih bedema.', 'Pretpostavka': 'broj, raspored i građa kuća.' } },
  kapija: { abs: true, from: [134, -4, -17], to: [116, -38, -16], fov: 58, focus: [[115, -38, -16], 60], sure: 'inferred', title: 'Kapija',
    text: 'Utvrđeni ulaz tačno ispod najviše kule. Do njega vodi uzak put uz samu stijenu.',
    source: { 'Drvorez': 'mjesto ispod visoke kule, krunište, lučni ulaz i par prozora iznad njega.', 'Drugi izvori': `šiljato čelo, prostor pred kapijom i put uz zid opisuje ${ZAVOD}. Opis ne kaže iz kojeg su vremena.`, 'Današnje stanje': 'mjesto i visina kamenog prolaza, procijenjeni s fotografija.', 'Pretpostavka': 'debljina zidova, unutrašnjost i stepenište.' } },
  kula: { abs: true, from: [104, -8, 10], to: [71, -48, 17], fov: 58, focus: [[71, -48, 14], 50], sure: 'speculative', title: 'Visoka kula',
    text: 'Najviša kula na drvorezu, na stijeni usred grebena. Danas od nje stoje samo ostaci.',
    source: { 'Drvorez': 'najviša, strm krov, red prozorčića pod njim i jedan prozor na sredini zida.', 'Drugi izvori': `masivnu višeugaonu kulu na ovoj stijeni opisuje ${ZAVOD}, bez datiranja. Drvorez je crta četvrtastu, pa se izvori ovdje ne slažu.`, 'Karta': 'položaj i tlocrt ostataka.', 'Pretpostavka': 'visina, oko 17 metara do krova, i da je kula s drvoreza baš ova.' } },
  zapad: { abs: true, from: [38, 32, 11], to: [8, 9, 5], fov: 52, focus: [[8, 8, 6], 48], sure: 'speculative', title: 'Kula s krstom',
    text: 'Krajnja desna kula na drvorezu, sa zidom koji se od nje spušta ka podgrađu. Krst je na drvorezu iako je Ključ 1530. bio osmanski; crkva u tvrđavi u izvorima nije nađena.',
    source: { 'Drvorez': 'ravni kameni zidovi, ugnut krov, krst i zid niz padinu. Lijevo od nje je niska zgrada s dva vitka stuba nejasne namjene.', 'Karta': 'položaj i tlocrt današnje kule.', 'Kasnije doba': 'kula koja danas ovdje stoji obnovljena je prema kasnijem, osmanskom stanju. Njena drvena galerija zato nije prikazana.', 'Pretpostavka': 'visina i da obje kule imaju isti tlocrt.' } },
  palata: { abs: true, from: [166, -44, 4], to: [145, -63, -9], fov: 60, focus: [[146, -65, -9], 48], sure: 'speculative', title: 'Palata',
    text: 'Velika zgrada u istočnom dijelu tvrđave, između visoke kule i litice.',
    source: { 'Drvorez': 'velika zgrada s dva reda prozora i niskim krovom, lijevo od visoke kule, i natkriven hod do kule na litici.', 'Drugi izvori': `temelje palate sa širokim trijemom i vrt iza nje opisuje ${ZAVOD}.`, 'Karta': 'manja kula uz palatu. Na drvorezu se ne razaznaje.', 'Pretpostavka': 'mjere, dimnjak i donji zid.' } },
  litica: { abs: true, from: [236, -22, -12], to: [180, -73, -17], fov: 58, focus: [[180, -73, -20], 75], sure: 'inferred', title: 'Kula na litici',
    text: 'Okrugla kula na samoj ivici stijene iznad Sane.',
    source: { 'Drvorez': 'mjesto na litici, gornji dio širi od donjeg, zvonast krov i visok šiljak.', 'Današnje stanje': 'litica postoji i danas. Satelitski reljef je ublažava, pa je ovdje podignuta prema fotografijama, mjestimično i više od 50 metara. Visina nije izmjerena.', 'Pretpostavka': 'mjere kule. Na današnjoj karti ovdje nema ucrtane kule.' } },
  ljubica: { abs: true, from: [-68, 98, 79], to: [-107, 122, 83], fov: 52, focus: [[-108, 122, 80], 55], sure: 'speculative', title: 'Ljubica',
    text: 'Isturena kula na stijeni iznad grada. Štitila ga je sa strane i služila kao stražara.',
    source: { 'Drvorez': 'niska utvrda bez krova na brdu desno; vjerovatno je to Ljubica.', 'Drugi izvori': `Truhelka je kulu smještao u 13, a Bojanovski u 15. stoljeće, kako navodi i ${ZAVOD}. Po oba mišljenja stajala je 1530.`, 'Karta': 'tlocrt kule.', 'Pretpostavka': 'visina kule i vanjski zid.' } },
  zrak: { from: [345, 190, 150], to: [112, 0, 0], fov: 45, focus: [[110, 20, -40], 200], sure: 'speculative', title: 'Iz zraka',
    text: 'Tvrđava prati uski greben od zapadnog dvorišta do litice nad Sanom.',
    source: { 'Drvorez': 'krunište i redoslijed kula.', 'Karta': 'obris bedema.', 'Kasnije doba': 'Tabor, zapadno predgrađe tvrđave, u današnjem obliku je osmanski, pa nije prikazan.', 'Pretpostavka': 'visine bedema.' } },
};
const TODAY = { from: [400, 240, 260], to: [60, 20, 0], fov: 45, title: 'Danas', sure: 'confirmed',
  text: 'Današnji reljef i ostaci tvrđave kako su ucrtani na OpenStreetMapu. Bez rekonstrukcije.' };
/** Bez WebGL-a se crta grub model s pretpostavljenim visinama, pa ne smije nositi natpis „potvrđeno“. */
const SIMPLE = { from: [330, 330, 300], to: [75, 10, 0], fov: 45, title: 'Pojednostavljeni model', sure: 'speculative',
  text: 'Ovaj preglednik ne prikazuje 3D grafiku, pa je ovdje grubi model na današnjem reljefu. Položaj bedema i kula je s karte, a visine, krovovi i kuće su pretpostavka.' };
const SURE = { confirmed: 'potvrđeno', inferred: 'zaključeno', speculative: 'pretpostavka' };

async function get(url, kind) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response[kind]();
}

/** `?svg` u adresi prisilno uključuje rezervni prikaz, radi testiranja. */
const remember = (key, value) => { try { sessionStorage.setItem(key, value); } catch { /* privatni način rada */ } };
const recall = (key) => { try { return sessionStorage.getItem(key); } catch { return null; } };

async function createRenderer(small) {
  if (!new URLSearchParams(location.search).has('svg')) {
    try {
      const renderer = new T.WebGLRenderer({ antialias: true, powerPreference: 'high-performance', logarithmicDepthBuffer: false });
      renderer.setPixelRatio(Math.min(devicePixelRatio || 1, recall('slabo') ? 1 : small ? 1.4 : 1.75));
      renderer.toneMapping = T.ACESFilmicToneMapping;
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = T.PCFSoftShadowMap;
      return { renderer, simple: false };
    } catch (error) {
      console.warn('WebGL nije dostupan, koristi se SVG', error);
    }
  }
  const { SVGRenderer } = await import('three/addons/renderers/SVGRenderer.js');
  return { renderer: new SVGRenderer(), simple: true };
}

function caption(view) {
  $('view-title').textContent = view.title;
  $('caption-open').textContent = `ⓘ ${view.title}`;
  $('view-text').textContent = view.text;
  $('view-sure').textContent = SURE[view.sure];
  $('view-sure').className = 'tag ' + view.sure;
  $('view-source').innerHTML = Object.entries(view.source || {}).map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('');
  $('view-more').hidden = !view.source;
}

/** Prozori preko prizora: opis se može skloniti, a „Sakrij prozore“ ostavlja samo sliku. */
function setupWindows() {
  const caption = $('caption'), chip = $('caption-open'), tidy = $('tidy');
  const show = (open) => { caption.hidden = !open; chip.hidden = open; };
  $('caption-close').onclick = () => { show(false); chip.focus({ preventScroll: true }); };
  chip.onclick = () => { show(true); $('caption-close').focus({ preventScroll: true }); };
  tidy.onclick = () => {
    const clean = document.body.classList.toggle('clean');
    tidy.textContent = clean ? 'Prikaži prozore' : 'Sakrij prozore';
  };
  const dock = document.querySelector('.dock');
  new ResizeObserver(() => wrap.style.setProperty('--dock', `${dock.offsetHeight}px`)).observe(dock);
}

/**
 * Prizor preko cijelog ekrana. iPhone ne dopušta stranici pravi puni ekran,
 * pa prizor uvijek prekrije stranicu, a puni ekran se zatraži gdje postoji.
 */
function setupFullscreen(phone) {
  const page = document.documentElement, on = () => page.classList.contains('immersive');
  const real = () => document.fullscreenElement || document.webkitFullscreenElement;
  const toTop = () => scrollTo({ top: 0, behavior: 'instant' });
  function enter() {
    if (on()) return;
    toTop(); // „Nazad“ pamti mjesto na stranici
    page.classList.add('immersive');
    history.pushState({ prizor: true }, ''); // „Nazad“ na telefonu izlazi iz prizora, a ne sa stranice.
    try { (page.requestFullscreen || page.webkitRequestFullscreen)?.call(page, { navigationUI: 'hide' })?.catch?.(() => {}); } catch { /* ostaje prikaz preko stranice */ }
  }
  function close() {
    if (!on()) return;
    page.classList.remove('immersive');
    if (real()) (document.exitFullscreen || document.webkitExitFullscreen).call(document)?.catch?.(() => {});
    if (phone.matches) { // Prizor na telefonu hvata dodir, pa se izvan njega vraća naslovnica koja se može listati.
      $('intro').hidden = false;
      document.body.classList.remove('entered');
      toTop(); setTimeout(toTop, 60);
      $('enter').focus({ preventScroll: true });
    } else $('full').focus({ preventScroll: true });
  }
  const leave = () => { if (history.state?.prizor) history.back(); else close(); };
  addEventListener('popstate', close);
  const changed = () => { if (!real() && !phone.matches && on()) leave(); };
  document.addEventListener('fullscreenchange', changed);
  document.addEventListener('webkitfullscreenchange', changed);
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && on() && !real()) leave(); });
  $('full').onclick = enter;
  $('leave').onclick = leave;
  return { enter, on };
}

async function start() {
  const phone = matchMedia('(max-width:700px), (max-height:500px), (pointer:coarse)'), small = phone.matches;
  setupWindows();
  const screen = setupFullscreen(phone);
  const [meta, buffer, osm, { renderer, simple }] = await Promise.all([
    get('data/terrain.json', 'json'), get('data/terrain.bin', 'arrayBuffer'), get('data/osm.json', 'json'), createRenderer(small),
  ]);
  const grid = new HeightGrid(meta, buffer);
  root.append(renderer.domElement);
  document.body.classList.toggle('simple', simple);

  const scene = new T.Scene();
  const today = new T.Group(), hemi = new T.HemisphereLight(0xfff8ea, 0x6e7466, 1.7), day = new T.DirectionalLight(0xffedcc, 2.2);
  day.position.set(-600, 700, 500);
  const mapped = buildMapped(grid, osm, { labels: !simple });
  let past, era = simple ? 'today' : '1530';
  today.add(hemi, day, mapped);
  if (simple) { // Bez WebGL-a ostaje pojednostavljeni model.
    scene.background = new T.Color(0xdfe5df);
    today.add(buildTerrain(grid, osm, { simple }), buildSpeculative(grid, osm, { simple }));
  } else {
    const [{ buildScene1530 }, patchMeta, patchBuffer, marks] = await Promise.all([
      import('./scene1530.js'), get('data/terrain1530.json', 'json'), get('data/terrain1530.bin', 'arrayBuffer'), get('data/oznake1530.json', 'json')]);
    past = await buildScene1530({ grid, patchMeta, patchBuffer, marks, renderer, small });
    scene.add(past.group);
  }
  scene.add(today);
  let todayBuilt = simple;

  const camera = new T.PerspectiveCamera(45, 1, 0.3, 14000);
  const control = new OrbitControls(camera, renderer.domElement);
  control.enableDamping = true;
  control.minDistance = 4;
  control.maxDistance = 1600;
  control.maxPolarAngle = 2.1;
  const ground = (e, n) => (era === '1530' && past ? past.ground(e, n) : grid.y(e, n));
  const place = ([e, n, up], abs) => new T.Vector3(e, abs ? up : ground(e, n) + up, -n);

  let dirty = true, flight = null, fov = 45, current = 'logor';
  const redraw = () => { dirty = true; };

  /** Vidni ugao je zadan za položen ekran; uspravnom treba širi da kadar stane. */
  let camp = 0; // 1 u pogledu „Logor“, između dok kamera putuje
  function lens() {
    // Drvorez je širi od uspravnog telefona: dok se vidi, kadar se širi i pomjera da stane cijeli, a kule ostaju ispod kula.
    const w = root.clientWidth || 1, h = root.clientHeight || 1, drawn = T.MathUtils.smoothstep(Number(blend.value), 0, 35);
    const upright = Math.min(1, Math.max(0, (0.95 - camera.aspect) / 0.45)), aside = camp * upright * (0.1 + 0.09 * drawn);
    const wide = Math.tan((fov * Math.PI) / 360) * Math.min(1.25 + 0.4 * camp * drawn, Math.max(1, 0.95 / camera.aspect));
    camera.fov = (Math.atan(wide) * 360) / Math.PI;
    if (aside > 0.0005) camera.setViewOffset(w, h, aside * w, 0, w, h); else camera.clearViewOffset();
    camera.updateProjectionMatrix();
    wrap.style.setProperty('--aside', `${aside * 100}%`);
    // Drvorez prati vidni ugao, da kule ostanu preko kula.
    wrap.style.setProperty('--art', Math.tan((56 * Math.PI) / 360) / wide);
  }

  function go(view, instant = calm) {
    const from = place(view.from, view.abs), to = place(view.to, view.abs);
    if (instant) {
      flight = null; fov = view.fov; camp = view === VIEWS.logor ? 1 : 0;
      camera.position.copy(from); control.target.copy(to);
    } else {
      const a = camera.position.clone(), far = a.distanceTo(from);
      flight = { t: 0, a, b: from, ta: control.target.clone(), tb: to, fa: fov, fb: view.fov, ca: camp, cb: view === VIEWS.logor ? 1 : 0, lift: Math.min(70, far * 0.16), time: Math.min(4.2, 1.6 + far / 180) };
    }
    if (view.focus) past?.shade(view.focus.length ? [[view.focus[0][0], view.focus[0][1], view.focus[0][2]], view.focus[1]] : undefined);
    lens(); redraw();
  }

  function view(name, instant) {
    const v = simple ? SIMPLE : era === 'today' ? TODAY : VIEWS[name];
    current = name;
    for (const b of document.querySelectorAll('[data-view]')) {
      const chosen = era === '1530' && b.dataset.view === name;
      b.setAttribute('aria-pressed', chosen);
      if (chosen) { const views = b.parentElement, row = views.scrollWidth > views.clientWidth + 1 ? views : views.parentElement, x = b.getBoundingClientRect(), y = row.getBoundingClientRect();
        row.scrollBy({ left: x.left + x.width / 2 - y.left - y.width / 2, behavior: calm ? 'auto' : 'smooth' }); }
    }
    caption(v);
    go(v, instant);
    if (name !== 'logor') setArt(0);
    $('blend-box').hidden = era !== '1530' || name !== 'logor';
  }

  /** Dok je drvorez vidljiv kamera miruje; inače bi se crtež i model razišli. */
  function setArt(value) {
    blend.value = value; art.style.opacity = value / 100; art.hidden = value <= 0;
    control.enabled = value <= 0;
    lens(); redraw();
  }

  function setEra(name) {
    era = name;
    if (era === 'today' && !todayBuilt) {
      today.add(buildTerrain(grid, osm, { simple: false, textureSize: small ? 2048 : 4096 }));
      todayBuilt = true;
    }
    today.visible = era === 'today';
    if (past) {
      past.group.visible = era === '1530';
      scene.fog = era === '1530' ? past.fog : new T.Fog(0xdfe5df, 2500, 7500);
      scene.background = era === '1530' ? null : new T.Color(0xdfe5df);
      if (era === '1530') past.light(document.querySelector('[data-light][aria-pressed=true]').dataset.light, scene);
      else { scene.environment = null; renderer.toneMappingExposure = 1; }
    }
    for (const b of document.querySelectorAll('[data-era]')) b.setAttribute('aria-pressed', b.dataset.era === era);
    document.body.dataset.era = era;
    view(current, true);
  }

  let width = 0, height = 0, share = 1, settle = 0;
  function resize() {
    const w = root.clientWidth, h = root.clientHeight;
    if (!w || !h || (w === width && h === height)) return;
    width = w; height = h;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    part(share); lens(); redraw();
  }
  /** Crta samo dio platna i rasteže ga na cijeli ekran. Promjena veličine platna svaki put traži novu memoriju, od čega se telefon ruši. */
  function part(q) {
    share = q;
    if (simple) return;
    const c = renderer.domElement, full = renderer.getPixelRatio(), w = Math.round(c.width * q), h = Math.round(c.height * q);
    renderer.setViewport(0, 0, (w + 0.01) / full, (h + 0.01) / full);
    c.style.transformOrigin = '0 100%';
    c.style.transform = q === 1 ? '' : `scale(${(c.width / w) * 1.003},${(c.height / h) * 1.003})`;
  }
  // Traka preglednika na telefonu mijenja visinu u mnogo koraka: čeka se zadnji.
  new ResizeObserver(() => { clearTimeout(settle); settle = setTimeout(resize, width ? 120 : 0); }).observe(root);
  control.addEventListener('start', () => { flight = null; });
  control.addEventListener('change', redraw);

  for (const b of document.querySelectorAll('[data-view]')) b.onclick = () => { if (era !== '1530') setEra('1530'); view(b.dataset.view); };
  for (const b of document.querySelectorAll('[data-era]')) b.onclick = () => setEra(b.dataset.era);
  for (const b of document.querySelectorAll('[data-light]')) {
    b.onclick = () => {
      for (const o of document.querySelectorAll('[data-light]')) o.setAttribute('aria-pressed', o === b);
      past?.light(b.dataset.light, scene); redraw();
    };
  }
  blend.oninput = () => {
    const v = VIEWS.logor;
    setArt(Number(blend.value));
    if (!flight && (camera.position.distanceTo(place(v.from)) > 0.3 || control.target.distanceTo(place(v.to)) > 0.3)) go(v);
  };

  resize();
  setEra(era);
  setArt(0);
  if (past) await renderer.compileAsync(scene, camera);

  // Slabija grafika ne stigne punu rezoluciju: u pokretu se smanjuje dok ne bude tečno, a u mirovanju je slika opet oštra.
  const full = simple ? 1 : renderer.getPixelRatio(), least = Math.min(full, 0.6);
  let ratio = full, used = full, pace = 0, movedAt = -1e9;
  const pose = new T.Vector3(), aim = new T.Quaternion();
  function sharpness(now, ms) {
    const moved = !pose.equals(camera.position) || !aim.equals(camera.quaternion);
    pose.copy(camera.position); aim.copy(camera.quaternion);
    if (moved) movedAt = now;
    const moving = now - movedAt < 180;
    if (moving && moved && ms < 400) {
      pace = pace ? pace * 0.8 + ms * 0.2 : ms;
      if (pace > 36 && ratio > least) { ratio = Math.max(least, ratio * 0.85); pace = 28; }
      else if (pace < 19 && ratio < full) { ratio = Math.min(full, ratio * 1.04); pace = 24; }
    }
    const want = moving ? ratio : full;
    if (Math.abs(want - used) < 0.02) return;
    used = want;
    part(want / full);
    dirty = true;
  }

  let seen = true, last = performance.now(), drawn = 0;
  new IntersectionObserver(([x]) => { seen = x.isIntersecting; redraw(); }).observe(root);
  const ease = (t) => t * t * (3 - 2 * t);
  // Telefon može oduzeti grafiku kad mu ponestane memorije: prizor se tada vraća sam, a ako ne uspije, nudi se ponovno učitavanje.
  let lost = false, giveUp = 0;
  renderer.domElement.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    lost = true; renderer.domElement.style.visibility = 'hidden';
    remember('slabo', '1');
    status.hidden = false;
    status.textContent = 'Vraćam prizor…';
    giveUp = setTimeout(() => {
      status.textContent = 'Prizor se zaustavio. ';
      const again = document.createElement('button');
      again.textContent = 'Učitaj ponovo';
      again.onclick = () => location.reload();
      status.append(again);
    }, 4000);
  });
  renderer.domElement.addEventListener('webglcontextrestored', () => {
    clearTimeout(giveUp);
    lost = false; renderer.domElement.style.visibility = '';
    status.hidden = true;
    if (era === '1530') past?.light(document.querySelector('[data-light][aria-pressed=true]').dataset.light, scene);
    part(share); redraw();
  });
  (function frame(now = performance.now()) {
    requestAnimationFrame(frame);
    if (now - last < 9 && now > last) return; // ekrani od 120 Hz: 60 sličica je dovoljno, telefon se manje grije
    if (lost || !seen || document.hidden || !root.clientWidth) { last = now; return; }
    const ms = now - last, dt = Math.min(0.1, ms / 1000);
    last = now;
    if (flight) {
      flight.t = Math.min(1, flight.t + dt / flight.time);
      const k = ease(flight.t);
      camera.position.lerpVectors(flight.a, flight.b, k);
      camera.position.y += Math.sin(Math.PI * k) * flight.lift;
      control.target.lerpVectors(flight.ta, flight.tb, k);
      fov = flight.fa + (flight.fb - flight.fa) * k;
      camp = flight.ca + (flight.cb - flight.ca) * k;
      lens();
      if (flight.t === 1) flight = null;
      dirty = true;
    }
    control.update();
    // Kamera ne smije pod teren.
    const floor = ground(camera.position.x, -camera.position.z) + 1.5;
    if (camera.position.y < floor) { camera.position.y = floor; camera.lookAt(control.target); }
    if (!simple) sharpness(now, ms);
    // Voda, dim i ptice traže stalno crtanje; na mobitelu i slabijoj grafici rjeđe.
    const alive = era === '1530' && past && !calm;
    if (dirty || (alive && now - drawn > (ratio < full * 0.9 ? 80 : small ? 32 : 15))) {
      if (alive) past.animate(now / 1000);
      dirty = false; drawn = now;
      renderer.render(scene, camera);
    }
  })();

  status.hidden = true;
  document.body.classList.add('ready');
  const enter = $('enter');
  enter.disabled = false;
  enter.textContent = simple ? 'Otvori prikaz' : 'Zakorači u 1530.';
  enter.onclick = () => {
    document.body.classList.add('entered');
    if (phone.matches) screen.enter();
    if (!simple && !calm) {
      const v = VIEWS.logor, back = place(v.from).add(new T.Vector3(9, 2.2, -9.5));
      setArt(100);
      camera.position.copy(back);
      go(v);
      flight.time = 5; flight.lift = 0;
      const t0 = performance.now();
      (function fade(now = performance.now()) {
        const k = Math.min(1, (now - t0) / 3200);
        setArt(100 * (1 - ease(k)));
        if (k < 1) requestAnimationFrame(fade);
      })();
    }
    setTimeout(() => { if (!document.body.classList.contains('entered')) return; $('intro').hidden = true; document.querySelector('[data-view=logor]').focus({ preventScroll: true }); }, calm ? 0 : 900);
  };
  // Za provjeru iz konzole.
  window.kljuc = { get ratio() { return [ratio, used, full]; }, scene, camera, control, renderer, grid, view, setEra, setArt, past, today, VIEWS };
}

start().catch((error) => {
  console.error(error);
  status.hidden = false;
  status.textContent = 'Prizor se nije učitao. Provjeri internet vezu i osvježi stranicu.';
});
