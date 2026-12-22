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
const VIEWS = {
  logor: { from: [475.2, 303.6, 2.5], to: [452, 279, 6.4], fov: 56, focus: [[290, 120, -90], 330], sure: 'inferred', title: 'Logor na Sani',
    text: 'Ovdje stoji crtač. Poslanstvo cara Ferdinanda noćilo je 30. augusta 1530. „preko Sane, na jednom polju“. Šator, čovjek koji pokazuje i raspored kula su s drvoreza; tačno mjesto logora nije poznato.' },
  podgradje: { from: [182, 208, 17], to: [116, 100, 8], fov: 50, focus: [[130, 135, -65], 85], sure: 'speculative', title: 'Podgrađe',
    text: 'Zbijene kuće ispod tvrđave i crkva s tornjem prema drvorezu. Broj, raspored i izgled kuća su pretpostavka. Odluka o nacionalnom spomeniku lokalitet „Podgrađe“ spominje ispod južnih bedema, a drvorez kuće crta s prednje strane.' },
  kapija: { abs: true, from: [141, -17, -20], to: [126, -45, -14], fov: 62, focus: [[128, -45, -15], 60], sure: 'inferred', title: 'Isturena kapija',
    text: 'Kruništem ojačana kapija ispod glavne kule. Drvorez je crta s lučnim ulazom, a kamena kapija s prolazom stoji na grebenu i danas. Da je riječ o istoj građevini, zaključak je iz rasporeda.' },
  kula: { from: [166, -20, 24], to: [133, -58, 13], fov: 52, focus: [[131, -59, -5], 50], sure: 'speculative', title: 'Glavna kula',
    text: 'Najviša kula na drvorezu, s redom prozorčića pod strmim krovom. Položaj je s današnje karte, a visina od oko 24 m do krova je pretpostavka.' },
  zapad: { from: [33, -16, 9], to: [3, 11, 9], fov: 60, focus: [[5, 5, 5], 48], sure: 'speculative', title: 'Zapadna kula',
    text: 'Tijelo, drvena galerija na kosnicima i šindra oblikovani su prema današnjoj obnovljenoj kuli. Šiljati ugnuti krov i krst su s drvoreza.' },
  litica: { from: [243, 6, 9], to: [184, -75, 5], fov: 50, focus: [[178, -70, -20], 75], sure: 'inferred', title: 'Istočna litica',
    text: 'Okrugla kula sa širim gornjim spratom na samoj ivici stijene, kao lijevo na drvorezu. Litica postoji i danas. Satelitski reljef je ublažava, pa je ovdje podignuta prema fotografijama, mjestimično i 50 metara. Visina nije izmjerena.' },
  ljubica: { abs: true, from: [-68, 98, 61], to: [-107, 122, 65], fov: 52, focus: [[-108, 122, 62], 55], sure: 'speculative', title: 'Kula Ljubica',
    text: 'Izdvojena kula na stijeni iznad grada. Tlocrt je s karte. Na drvorezu desno na brdu stoji niska utvrda bez krova; vjerovatno je to ona.' },
  zrak: { from: [345, 190, 150], to: [112, 0, 0], fov: 45, focus: [[110, 20, -40], 200], sure: 'speculative', title: 'Iz zraka',
    text: 'Tvrđava prati uski greben od zapadnog dvorišta do litice nad Sanom. Bedemi slijede obris s današnje karte.' },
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
async function createRenderer(small) {
  if (!new URLSearchParams(location.search).has('svg')) {
    try {
      const renderer = new T.WebGLRenderer({ antialias: true, powerPreference: 'high-performance', logarithmicDepthBuffer: false });
      renderer.setPixelRatio(Math.min(devicePixelRatio || 1, small ? 1.4 : 1.75));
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
  $('view-text').textContent = view.text;
  $('view-sure').textContent = SURE[view.sure];
  $('view-sure').className = 'tag ' + view.sure;
}

async function start() {
  const small = matchMedia('(max-width:700px), (pointer:coarse)').matches;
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
  function lens() {
    const wide = Math.tan((fov * Math.PI) / 360) * Math.min(1.25, Math.max(1, 0.95 / camera.aspect));
    camera.fov = (Math.atan(wide) * 360) / Math.PI;
    camera.updateProjectionMatrix();
    // Drvorez prati vidni ugao, da kule ostanu preko kula.
    wrap.style.setProperty('--art', Math.tan((56 * Math.PI) / 360) / wide);
  }

  function go(view, instant = calm) {
    const from = place(view.from, view.abs), to = place(view.to, view.abs);
    if (instant) {
      flight = null; fov = view.fov;
      camera.position.copy(from); control.target.copy(to);
    } else {
      const a = camera.position.clone(), far = a.distanceTo(from);
      flight = { t: 0, a, b: from, ta: control.target.clone(), tb: to, fa: fov, fb: view.fov, lift: Math.min(70, far * 0.16), time: Math.min(4.2, 1.6 + far / 180) };
    }
    if (view.focus) past?.shade(view.focus.length ? [[view.focus[0][0], view.focus[0][1], view.focus[0][2]], view.focus[1]] : undefined);
    lens(); redraw();
  }

  function view(name, instant) {
    const v = simple ? SIMPLE : era === 'today' ? TODAY : VIEWS[name];
    current = name;
    for (const b of document.querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', era === '1530' && b.dataset.view === name);
    caption(v);
    go(v, instant);
    if (name !== 'logor') setArt(0);
    $('blend-box').hidden = era !== '1530' || name !== 'logor';
  }

  function setArt(value) { blend.value = value; art.style.opacity = value / 100; art.hidden = value <= 0; }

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

  function resize() {
    const w = root.clientWidth, h = root.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    lens(); redraw();
  }
  new ResizeObserver(resize).observe(root);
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
  blend.oninput = () => setArt(Number(blend.value));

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
    renderer.setPixelRatio(want);
    dirty = true;
  }

  let seen = true, last = performance.now(), drawn = 0;
  new IntersectionObserver(([x]) => { seen = x.isIntersecting; redraw(); }).observe(root);
  const ease = (t) => t * t * (3 - 2 * t);
  renderer.domElement.addEventListener('webglcontextlost', (e) => e.preventDefault());
  (function frame(now = performance.now()) {
    requestAnimationFrame(frame);
    if (!seen || document.hidden || !root.clientWidth) { last = now; return; }
    const ms = now - last, dt = Math.min(0.1, ms / 1000);
    last = now;
    if (flight) {
      flight.t = Math.min(1, flight.t + dt / flight.time);
      const k = ease(flight.t);
      camera.position.lerpVectors(flight.a, flight.b, k);
      camera.position.y += Math.sin(Math.PI * k) * flight.lift;
      control.target.lerpVectors(flight.ta, flight.tb, k);
      fov = flight.fa + (flight.fb - flight.fa) * k;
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
    setTimeout(() => { $('intro').hidden = true; document.querySelector('[data-view=logor]').focus({ preventScroll: true }); }, calm ? 0 : 900);
  };
  // Za provjeru iz konzole.
  window.kljuc = { get ratio() { return [ratio, used, full]; }, scene, camera, control, renderer, grid, view, setEra, setArt, past, today, VIEWS };
}

start().catch((error) => {
  console.error(error);
  status.hidden = false;
  status.textContent = 'Prizor se nije učitao. Provjeri internet vezu i osvježi stranicu.';
});
