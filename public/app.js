import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { HeightGrid, toScene } from './geo.js';
import { nextRatio, restGap, stopwatch } from './brzina.js';
import { steady } from './kamera.js';
import { first } from './uvod.js';
import { filmed } from './film/film.js';
import { ulazi } from './film/ulaz.js';
import { ask } from './film/uho.js';
import { hurry } from './film/sazmi.js';
import { buildMapped, buildSpeculative, buildTerrain } from './layers.js';

const $ = (id) => document.getElementById(id);
const root = $('model'), wrap = $('scene'), status = $('status'), art = $('art'), blend = $('blend');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

/**
 * Pogledi na 1530: [istok, sjever, visina iznad tla] kamere i cilja, vidni ugao, žarište sjene.
 * Uz `abs` je visina računata od h0, a ne od tla.
 * `sure` je najslabija karika onoga što se u kadru vidi.
 */
/** Dugmad vode samo s mjesta na mjesto. Snimljena mjesta nemaju svoje dugme (osim Logora, gdje prizor počinje): otvaraju se svijetlim vratima, a `kod` je pogled iz kojeg se ta vrata vide.
 *  Uz svaki pogled stoji šta je odakle: maketa, drvorez, pisani izvor, karta ili pretpostavka. Gdje se maketa i drvorez razlikuju, vrijedi maketa. */
const ZAVOD = '<a target="_blank" rel="noopener" href="https://www.kulturnonaslijedjeusk.ba/bs/clanak/graditeljska-cjelina-stari-grad-kljuc/55">Zavod za zaštitu kulturnog naslijeđa USK</a>';
const VIEWS = {
  logor: { film: 'logor', from: [475.2, 303.6, 2.5], to: [452, 279, 6.4], fov: 56, focus: [[290, 120, -90], 330], sure: 'speculative', title: 'Logor na Sani',
    text: 'Ovdje stoji crtač. Poslanstvo cara Ferdinanda noćilo je 30. augusta 1530. „preko Sane, na jednom polju“.',
    source: { 'Drvorez': 'šator, čovjek koji pokazuje, onaj u šatoru, kuće i crkva na padini.', 'Maketa': 'sve kule i bedemi gore na stijeni, prema rekonstrukciji Aleksandra Deroka.', 'Zaključeno': 'mjesto logora, po tome kako se odavde nižu stijena, kule i Ljubica.', 'Karta': 'Sana je nacrtana po današnjem toku. Kako je tekla 1530. nije zabilježeno.', 'Pretpostavka': 'vatra, konji, kola, lica, odjeća, boje i svjetlo.' } },
  podgradje: { krug: [128, 88, -58, 78, 44], abs: true, from: [215, 238, -52], to: [118, 110, -52], fov: 50, focus: [[130, 90, -50], 170], sure: 'speculative', title: 'Podgrađe',
    text: 'Kuće ispod tvrđave. Naselje Podključ spominje se kao varoš već 1446. godine.',
    source: { 'Drvorez': 'kuće i crkva s tornjem na padini prema crtaču. Na maketi podgrađa nema.', 'Drugi izvori': 'povelja kralja Tomaša iz 1446. potvrđuje da je naselje postojalo, ali ne i kako je izgledalo. Odluka o nacionalnom spomeniku podgrađe smješta ispod južnih bedema.', 'Pretpostavka': 'broj, raspored i građa kuća.' } },
  sokak: { film: 'sokak', kod: 'podgradje', from: [154, 141.5, 1.66], to: [147.45, 112.22, 10.4], fov: 60, focus: [[150, 128, -70], 90], sure: 'speculative', title: 'Sokak u podgrađu',
    text: 'Ispod tvrđave je živjela varoš: zanatlije, kmetovi i njihova stoka, a vlastela je kroz nju prolazila prema gradu.',
    source: { 'Drvorez': 'zbijene kuće i crkva na ovoj padini.', 'Drugi izvori': 'povelja kralja Tomaša iz 1446. spominje varoš Podključ.', 'Zaključeno': 'kuće od brvana na kamenom podzidu, sa strmim krovom od šimle i bez dimnjaka, prema opisima srednjovjekovnih kuća u Bosni.', 'Pretpostavka': 'raspored kuća, ljudi, lica i boje. <a href="cinjenice.html#podgradje">Više o tome</a>.' } },
  crkva: { film: 'crkva', kod: 'podgradje', from: [81.5, 177, 1.66], to: [91.8, 189.4, 1.5], fov: 78, focus: [[90, 184, -40], 70], sure: 'speculative', title: 'Crkva u podgrađu',
    text: 'Zgrada s tornjem na rubu naselja, iznad doline. Oko nje su stećci.',
    source: { 'Drvorez': 'odvojena zgrada s četvrtastim tornjem i šiljatim krovom na desnoj strani.', 'Zaključeno': 'da je to crkva, po izgledu; tekst putopisa je ne spominje.', 'Pretpostavka': 'građa, veličina i stećci. <a href="cinjenice.html#podgradje">Više o tome</a>.' } },
  kapija: { krug: [117, -52, -9, 34, 26], abs: true, from: [97, -21, -8.5], to: [117, -52, -8.5], fov: 58, focus: [[118, -52, -10], 60], sure: 'speculative', title: 'Ulaz',
    text: 'Uski put uz stijenu vodi do isturenog ugla bedema, ispod četvrtaste kule.',
    source: { 'Maketa': 'istureni ugao, četvrtasta kula i put koji vodi do njih. Sama vrata se na maketi ne vide.', 'Drvorez': 'lučni ulaz ispod kula.', 'Drugi izvori': `šiljato čelo i uzak put uz zid opisuje ${ZAVOD}. Opis ne kaže iz kojeg su vremena.`, 'Pretpostavka': 'da su vrata baš u ovom zidu.' } },
  palata: { krug: [150, -72, -10, 44, 34], abs: true, from: [185, -61.5, 5], to: [150, -76, -8], fov: 60, focus: [[150, -72, -8], 60], sure: 'speculative', title: 'Kuće u tvrđavi',
    text: 'Bijele kuće zbijene između sjevernog bedema i stijene.',
    source: { 'Maketa': 'tri kuće s dimnjacima, niska prizemnica uz bedem i njihov raspored.', 'Drvorez': 'velika zgrada s dva reda prozora lijevo od najviše kule.', 'Drugi izvori': `temelje palate u istočnom dijelu opisuje ${ZAVOD}.`, 'Pretpostavka': 'bunar, stepeništa, bačve i drva.' } },
  dvor: { film: 'dvor', kod: 'palata', from: [145.4, -63.3, 1.66], to: [129.6, -60.4, 2.5], fov: 62, focus: [[150, -72, -8], 60], sure: 'speculative', title: 'Dvorište tvrđave',
    text: 'Jutro u dvorištu ispod četvrtaste kule. Gospodar nosi sokola, konj čeka osedlan, a straža je na zidu.',
    source: { 'Maketa': 'četvrtasta kula, bedem sa stazom, tri kuće i kulica na stijeni.', 'Drugi izvori': `temelje palate u istočnom dijelu opisuje ${ZAVOD}. Odjeća vlastele prati dubrovačke knjige i prizore lova na stećcima.`, 'Pretpostavka': 'bunar, stepeništa, bačve i drva. <a href="cinjenice.html#podgradje">Više o tome</a>.' } },
  litica: { krug: [181, -76, -6, 26, 20], abs: true, from: [220, -47, -3], to: [181, -76, -6], fov: 52, focus: [[178, -74, -10], 70], sure: 'speculative', title: 'Istočna kula',
    text: 'Kula na samoj ivici stijene iznad Sane. Donji dio je četvrtast, a gornji osmougaon, s velikim lučnim prozorima.',
    source: { 'Maketa': 'oblik, istake pod prozorima i strm krov.', 'Drvorez': 'kula na istom mjestu, na litici, s gornjim dijelom širim od donjeg.', 'Današnje stanje': 'stijena je ovdje podignuta prema fotografijama, mjestimično i više od 50 metara u odnosu na satelitski reljef. Visina nije izmjerena.', 'Pretpostavka': 'mjere. Na današnjoj karti ovdje nema ucrtane kule.' } },
  doksat: { krug: [146, -86, 12, 36, 8], abs: true, from: [109, -60, 19], to: [145, -87, 13], fov: 50, focus: [[146, -84, 0], 55], sure: 'speculative', title: 'Kulica na stijeni',
    text: 'Mala okrugla kula na vrhu stijene usred grada. Odavde se vidi cijela dolina.',
    source: { 'Maketa': 'stijena i kulica s dva prozorčića i zvonastim krovom.', 'Drugi izvori': `stijene unutar zidina, „gradske doksate“, spominje ${ZAVOD}.`, 'Pretpostavka': 'visina i tačan oblik stijene.' } },
  soba: { film: 'soba', kod: 'kula', abs: true, from: [97, -12, 6], to: [72, -47, 9], fov: 58, focus: [[71, -48, 6], 55], sure: 'speculative', title: 'Soba u kuli', text: 'Unutrašnjost osmougaone kule. Pogledajte portret na zidu.', source: { 'Drugi izvori': 'debljina zida i spratovi po glavnoj kuli u Srebreniku.', 'Pretpostavka': 'cijela soba, namještaj, portret i lik kralja. O unutrašnjosti kule nema zapisa, a siguran portret Stjepana Tomaševića nije poznat. <a href="cinjenice.html#podgradje">Više o tome</a>.' } },
  kula: { krug: [71, -48, 7, 44, 10], abs: true, from: [97, -12, 6], to: [72, -47, 9], fov: 58, focus: [[71, -48, 6], 55], sure: 'speculative', title: 'Osmougaona kula',
    text: 'Najviša kula, na uzdignutom kraju grada. Iz njenog kruništa diže se okrugla kulica.',
    source: { 'Maketa': 'osam strana, krunište, kulica s kupastim krovom i zid koji se spušta niz procjep.', 'Karta': 'mjesto i širina ostataka.', 'Drugi izvori': `masivnu višeugaonu kulu na ovoj stijeni opisuje ${ZAVOD}, bez datiranja.`, 'Drvorez': 'crta je kao četvrtastu, s krovom preko cijele kule. Ovdje je maketa imala prednost.' } },
  zapad: { krug: [-6, 2, 6, 52, 22], abs: true, from: [47, 24, 15], to: [-3, 1, 6], fov: 52, focus: [[-6, 2, 6], 62], sure: 'speculative', title: 'Tabor',
    text: 'Zapadni dio tvrđave: tri kule, bedem i zgrade u dvorištu.',
    source: { 'Maketa': 'kule, visina bedema, vrata uz istočnu kulu i zgrade.', 'Karta': 'položaj kula i obris bedema.', 'Pažnja': `ovo je Derokova rekonstrukcija. ${ZAVOD} navodi da je osnova srednjovjekovna, a današnji oblik osmanski. Zato se ne može potvrditi da je Tabor ovako izgledao baš 1530.`, 'Drvorez': 'na desnoj kuli crta krst. Na maketi ga nema, pa nije ni ovdje.' } },
  tabor: { film: 'tabor', kod: 'zapad', from: [1.6, 8.6, 1.65], to: [-5.5, 3.2, 2], fov: 62, focus: [[-6, 2, 6], 62], sure: 'speculative', title: 'Dvorište Tabora',
    text: 'Osmanska posada u zapadnom dijelu tvrđave. Zapovjednik ključki je 1530. izašao pred poslanstvo s devet pratilaca.',
    source: { 'Maketa': 'kule, bedem i zgrade u dvorištu.', 'Drvorez': 'odjeća prati čovjeka s velikim turbanom na slici Kamengrada iz iste knjige.', 'Drugi izvori': 'da je zapovjednik izašao s devet pratilaca, piše u <a href="knjiga.html">putopisu</a>.', 'Pažnja': `${ZAVOD} navodi da je osnova Tabora srednjovjekovna, a današnji oblik osmanski. Ne zna se kada je pregrađen.`, 'Pretpostavka': 'lica, boje, oružje, konj, vatra, bunar i raspored ljudi. <a href="cinjenice.html#podgradje">Više o tome</a>.' } },
  ljubica: { krug: [-108, 122, 80, 46, 18], abs: true, from: [-68, 98, 79], to: [-107, 122, 83], fov: 52, focus: [[-108, 122, 80], 55], sure: 'speculative', title: 'Ljubica',
    text: 'Isturena kula na stijeni iznad grada. Štitila ga je sa strane i služila kao stražara.',
    source: { 'Drvorez': 'niska utvrda bez krova na brdu desno; vjerovatno je to Ljubica. Na maketi je nema.', 'Drugi izvori': `Truhelka je kulu smještao u 13, a Bojanovski u 15. stoljeće, kako navodi i ${ZAVOD}. Po oba mišljenja stajala je 1530.`, 'Karta': 'tlocrt kule.', 'Pretpostavka': 'visina kule i vanjski zid.' } },
  zrak: { krug: [118, -55, -8, 130, 52], abs: true, from: [212, 92, 32], to: [104, -46, -8], fov: 46, focus: [[90, -30, -20], 200], sure: 'speculative', title: 'Iz zraka',
    text: 'Donji grad na litici, osmougaona kula na njegovom kraju i Tabor na zapadnoj uzvisini.',
    source: { 'Maketa': 'izgled i raspored tvrđave. Nacrt je izradio Aleksandar Deroko, a maketu P. Bibić; čuva se u Vojnom muzeju u Beogradu. Maketa je rekonstrukcija iz 20. stoljeća, a ne nalaz iz 1530.', 'Karta': 'položaj kula i bedema koji danas postoje, današnji reljef i današnji tok Sane.', 'Pretpostavka': 'oblik svake pojedine stijene, raslinje, boje i to da je Sana 1530. tekla istim koritom.' } },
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
    // Uz #vrijeme u adresi preglednik bi pri izlazu sam krenuo prema hronologiji i uzeo fokus dugmetu.
    try {
      if (location.hash) history.replaceState(history.state, '', location.pathname + location.search);
      history.pushState({ prizor: true }, ''); // „Nazad“ izlazi iz prizora, a ne sa stranice.
    } catch { /* u tuđem okviru adresa se možda ne smije mijenjati; „Izlaz“ radi i bez toga */ }
    try { (page.requestFullscreen || page.webkitRequestFullscreen)?.call(page, { navigationUI: 'hide' })?.catch?.(() => {}); } catch { /* ostaje prikaz preko stranice */ }
  }
  function close() {
    if (!on()) return;
    page.classList.remove('immersive');
    if (real()) (document.exitFullscreen || document.webkitExitFullscreen).call(document)?.catch?.(() => {});
    // Izvan cijelog ekrana uvijek stoji početna s dugmetom, a ispod nje se lista hronologija.
    $('intro').hidden = false;
    document.body.classList.remove('entered');
    toTop(); setTimeout(toTop, 60);
    $('enter').focus({ preventScroll: true });
  }
  const leave = () => { if (history.state?.prizor) history.back(); else close(); };
  addEventListener('popstate', close);
  const changed = () => { if (!real() && !phone.matches && on()) leave(); };
  document.addEventListener('fullscreenchange', changed);
  document.addEventListener('webkitfullscreenchange', changed);
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && on() && !real()) leave(); });
  $('leave').onclick = leave;
  return { enter };
}

async function start() {
  const phone = matchMedia('(max-width:700px), (max-height:500px), (pointer:coarse)'), small = phone.matches;
  setupWindows();
  const screen = setupFullscreen(phone);
  await first();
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
    // Računar dobija prizor od snimljenih materijala, telefon ostaje na lakšem.
    const [build, patchMeta, patchBuffer, marks] = await Promise.all([
      small ? import('./scene1530.js').then((m) => m.buildScene1530) : import('./svijet1530.js').then((m) => m.buildSvijet1530), get('data/terrain1530.json', 'json'), get('data/terrain1530.bin', 'arrayBuffer'), get('data/oznake1530.json', 'json')]);
    past = await build({ grid, patchMeta, patchBuffer, marks, renderer, small });
    scene.add(past.group);
  }
  scene.add(today);
  let todayBuilt = simple;

  const UP = new T.Vector3(0, 1, 0), camera = new T.PerspectiveCamera(45, 1, 0.3, past?.far ?? 14000);
  const control = new OrbitControls(camera, renderer.domElement);
  const follow = steady(control);
  control.minDistance = 4;
  control.maxDistance = 1600;
  control.maxPolarAngle = 2.1;
  const ground = (e, n) => (era === '1530' && past ? past.ground(e, n) : grid.y(e, n));
  const place = ([e, n, up], abs) => new T.Vector3(e, abs ? up : ground(e, n) + up, -n);

  let films = null; // snimljena mjesta
  let circling = false, held = false; // kruženje oko odabranog dijela
  let explorer = null, asked = null; // hod kroz grad kao crtač, samo na računaru
  const roaming = () => !!explorer?.on && !explorer.paused;
  let gates = null, pending = null, back = null, live = false; // vrata mjesta, mjesto u koje se ulazi, odakle je posjetilac došao i da li je tvrđava oživljena
  let dirty = true, flight = null, fov = 45, current = 'logor', intro = false;
  const redraw = () => { dirty = true; };

  /** Vidni ugao je zadan za položen ekran; uspravnom treba širi da kadar stane. */
  const upright_ = (more = 0) => Math.min(1.25 + more, Math.max(1, 0.95 / camera.aspect));
  const wider = (deg, k = upright_()) => (Math.atan(Math.tan((deg * Math.PI) / 360) * k) * 360) / Math.PI;
  let camp = 0; // 1 u pogledu „Logor“, između dok kamera putuje
  function lens() {
    // Drvorez je širi od uspravnog telefona: dok se vidi, kadar se širi i pomjera da stane cijeli, a kule ostaju ispod kula.
    const w = root.clientWidth || 1, h = root.clientHeight || 1, drawn = T.MathUtils.smoothstep(Number(blend.value), 0, 35);
    const upright = Math.min(1, Math.max(0, (0.95 - camera.aspect) / 0.45)), aside = camp * upright * (0.1 + 0.09 * drawn);
    const wide = Math.tan((fov * Math.PI) / 360) * upright_(0.4 * camp * drawn);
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

  /** Iz snimka se izlazi tako da model preuzme isti kadar. */
  function unfilm() { const f = films?.leave(); if (f) { fov = wider(f, 1 / upright_()); camp = 0; flight = null; feet(false); lens(); redraw(); } return !!f; }

  function view(name, instant) {
    const v = simple ? SIMPLE : era === 'today' ? TODAY : VIEWS[name];
    if (explorer?.on) { // dok se hoda, dugme pogleda vodi crtača na to mjesto; „Iz zraka“ završava hod
      if (!instant && era === '1530' && explorer.go(name)) { films.leave(); pending = back = flight = null; current = name; press(v.kod ?? name); caption(v); $('blend-box').hidden = true; setArt(0); return; }
      explore(false);
    }
    if (films?.on && films.on.name === v.film && !instant) { const s = films.on.f.start; films.on.step.fill(0); films.on.look(s.yaw, s.pitch, wider(s.fov)); return; }
    unfilm(); feet(false); pending = back = null;
    if (live && !v.krug && !['soba', 'tabor', 'dvor'].includes(v.film)) enliven(false);
    if (films && v.film && !small) films.load(v.film).catch(() => {}); // telefon učitava tek na klik
    if (films && v.krug && !small) wake().catch(() => {}); // učitava se već dok kamera putuje prema tvrđavi
    if (intro) setArt(0); // dugme pritisnuto dok se drvorez još gubi
    current = name; intro = false;
    press(v.kod ?? name);
    caption(v);
    go(v, instant);
    if ((circling || live) && v.krug && !instant) orbit(true);
    if (name !== 'logor' || era !== '1530') setArt(0);
    $('blend-box').hidden = era !== '1530' || name !== 'logor';
  }
  /** Označi dugme odabranog pogleda i pomjeri red da se vidi. */
  function press(name) {
    for (const b of document.querySelectorAll('button[data-view]')) {
      const chosen = era === '1530' && b.dataset.view === name;
      b.setAttribute('aria-pressed', chosen);
      if (chosen) { const views = b.parentElement, row = views.scrollWidth > views.clientWidth + 1 ? views : views.parentElement, x = b.getBoundingClientRect(), y = row.getBoundingClientRect();
        row.scrollBy({ left: x.left + x.width / 2 - y.left - y.width / 2, behavior: calm ? 'auto' : 'smooth' }); }
    }
  }

  // Hodanje: tipke WASD i strelice, ili klik na mjesto kuda se želi. Pješak ostaje na visini očiju, a iz zraka se leti.
  const keys = new Set(), WALK = { KeyW: [1, 0], ArrowUp: [1, 0], KeyS: [-1, 0], ArrowDown: [-1, 0], KeyA: [0, -1], KeyD: [0, 1] }, TURN = { ArrowLeft: -1, ArrowRight: 1, KeyQ: -1, KeyE: 1 }, ray = new T.Raycaster();
  let foot = false, pace_ = 0;
  function feet(v) { if (foot === v) return; foot = v; control.minDistance = v ? 0.2 : 4; control.enableZoom = !v; if (v) { const d = control.target.clone().sub(camera.position).setLength(1); control.target.copy(camera.position).add(d); } }
  addEventListener('keydown', (e) => { if (!document.body.classList.contains('entered') || e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|TEXTAREA|SELECT|SUMMARY)$/.test(e.target.tagName)) return; if (WALK[e.code] || TURN[e.code]) { keys.add(e.code); e.preventDefault(); } });
  addEventListener('keyup', (e) => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
  function walk(dt) {
    if (roaming()) return;
    let ahead = 0, aside = 0, turn = 0; for (const k of keys) { const w = WALK[k]; if (w) { ahead += w[0]; aside += w[1]; } turn += TURN[k] || 0; }
    const going = ahead || aside; pace_ += ((going ? 1 : 0) - pace_) * Math.min(1, dt * 6);
    if (films?.on) {
      if (turn) films.on.turn(turn * dt * 1.1, 0);
      if (!going) return;
      const v = (films.on.f.inside ? 0.8 : 1.5) * pace_ * dt;
      if (films.walk(ahead * v, aside * v) || films.on.f.inside) return;
      if (explorer?.on) return home();
      back = null; unfilm(); feet(true);
    }
    if (!going && !turn) return;
    flight = null; if (Number(blend.value) > 0) setArt(0); if (!foot) feet(true);
    const d = control.target.clone().sub(camera.position), high = camera.position.y - ground(camera.position.x, -camera.position.z);
    if (turn) d.applyAxisAngle(new T.Vector3(0, 1, 0), -turn * dt * 1.1);
    const air = high > 7, f = d.clone(); if (!air) f.y = 0; f.normalize(); const r = new T.Vector3(-f.z, 0, f.x).normalize(), v = (air ? Math.min(70, 6 + high * 0.7) : 3.4) * pace_ * dt * (keys.size && going ? 1 : 0);
    camera.position.addScaledVector(f, ahead * v).addScaledVector(r, aside * v);
    if (!air) camera.position.y += (ground(camera.position.x, -camera.position.z) + 1.75 - camera.position.y) * Math.min(1, dt * 5);
    control.target.copy(camera.position).add(d); redraw();
  }
  /** Klik u prizor vodi na to mjesto: na tlo pred zidom ili na snimljeno mjesto ako je blizu. */
  function tap(from, dir) {
    const o = new T.Vector3(...from), d = new T.Vector3(...dir).normalize(); let hit = null, step = 0.5;
    for (let t = 1; t < 2500; t += step) { const x = o.x + d.x * t, y = o.y + d.y * t, z = o.z + d.z * t; if (y < ground(x, -z)) { hit = t; break; } step = Math.max(0.5, t * 0.01); }
    ray.set(o, d); ray.far = hit ?? 2500; const solid = past?.solid?.() ?? []; const wall = solid.length ? ray.intersectObjects(solid, false)[0] : null;
    const t = wall ? Math.max(0, wall.distance - 4) : hit; if (t === null || t < 1.5) return;
    let to = o.clone().addScaledVector(d, t); const spot = films?.near(to, Math.min(28, 6 + t * 0.12)); if (spot && spot !== films.on?.name) { const name = Object.keys(VIEWS).find((k) => VIEWS[k].film === spot); if (name) return view(name); }
    feet(false); setArt(0);
    const h = ground(to.x, -to.z) + 1.75, b = new T.Vector3(to.x, h, to.z), flat = new T.Vector3(d.x, Math.max(-0.12, Math.min(0.12, d.y * 0.4)), d.z).normalize(), far = camera.position.distanceTo(b);
    flight = { t: 0, a: camera.position.clone(), b, ta: control.target.clone(), tb: b.clone().addScaledVector(flat, 30), fa: fov, fb: 58, ca: camp, cb: 0, lift: far < 40 ? 0 : Math.min(50, far * 0.1), time: Math.min(4.6, 1.1 + far / 70) }; redraw();
  }

  /** Dok je drvorez vidljiv kamera miruje; inače bi se crtež i model razišli. */
  function setArt(value) {
    blend.value = value; art.style.opacity = value / 100; art.hidden = value <= 0;
    control.enabled = value <= 0 && !roaming();
    lens(); redraw();
  }

  /** Kadar koji je posjetilac namjestio čeka ga kad se vrati iz „Danas“ u 1530. i obrnuto. */
  const kept = {};
  function setEra(name) {
    unfilm(); if (name !== '1530') { explore(false); if (live) enliven(false); }
    const again = name === era ? null : kept[name];
    kept[era] = { from: camera.position.clone(), to: control.target.clone(), fov, camp };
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
      if (era === '1530') past.light(document.querySelector('button[data-light][aria-pressed=true]').dataset.light, scene);
      else { scene.environment = null; renderer.toneMapping = T.ACESFilmicToneMapping; renderer.toneMappingExposure = 1; }
    }
    for (const b of document.querySelectorAll('button[data-era]')) b.setAttribute('aria-pressed', b.dataset.era === era);
    document.body.dataset.era = era;
    view(current, true);
    if (again) { camera.position.copy(again.from); control.target.copy(again.to); ({ fov, camp } = again); lens(); redraw(); }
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

  for (const b of document.querySelectorAll('button[data-view]')) b.onclick = () => { if (era !== '1530') setEra('1530'); view(b.dataset.view); };
  // Ko odmah krene okretati ili zumirati, ne čeka kraj uvoda: drvorez nestaje, a kamera sluša ruku.
  for (const n of ['pointerdown', 'wheel']) renderer.domElement.addEventListener(n, () => { if (intro) { intro = false; flight = null; setArt(0); } }, { capture: true, passive: true });
  for (const b of document.querySelectorAll('button[data-era]')) b.onclick = () => setEra(b.dataset.era);
  for (const b of document.querySelectorAll('button[data-light]')) {
    b.onclick = () => {
      for (const o of document.querySelectorAll('button[data-light]')) o.setAttribute('aria-pressed', o === b);
      unfilm(); if (b.dataset.light !== 'jutro') explore(false); past?.light(b.dataset.light, scene); stone?.show(live && b.dataset.light === 'jutro'); redraw();
    };
  }
  blend.oninput = () => {
    const v = VIEWS.logor;
    setArt(Number(blend.value));
    if (!flight && (camera.position.distanceTo(place(v.from)) > 0.3 || control.target.distanceTo(place(v.to)) > 0.3)) go(v);
  };

  if (!simple) {
    films = filmed({ host: root, camera, control, ground, changed: tell, dropped: (n) => gates?.forget(n), widen: wider, keep: small ? 1 : 3, lost: (inside) => { if (inside) home(); } });
    $('sound').onclick = () => { ask(); films.loud = !films.loud; hum?.set(films.loud && live && !films.on); $('sound').textContent = films.loud ? 'Zvuk: uključen' : 'Zvuk: isključen'; };
  }
  if (!simple && !small) {
    let down = null; renderer.domElement.addEventListener('pointerdown', (e) => { down = e.button === 0 ? [e.clientX, e.clientY, performance.now()] : null; });
    renderer.domElement.addEventListener('pointerup', (e) => { if (!down || era !== '1530' || !control.enabled || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5 || performance.now() - down[2] > 450) return; const b = root.getBoundingClientRect(); ray.setFromCamera(new T.Vector2((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2), camera); tap(ray.ray.origin.toArray(), ray.ray.direction.toArray()); });
    renderer.domElement.addEventListener('wheel', (e) => { if (!foot) return; e.preventDefault(); fov = Math.min(72, Math.max(22, fov * Math.exp(e.deltaY * 0.0009))); lens(); redraw(); }, { passive: false });
  }
  resize();
  setEra(era);
  setArt(0);
  if (past) await renderer.compileAsync(scene, camera);

  // Slabija grafika ne stigne punu rezoluciju: u pokretu se smanjuje dok ne bude tečno, a u mirovanju je slika opet oštra.
  const full = simple ? 1 : renderer.getPixelRatio(), least = Math.min(full, 0.6);
  const clock = stopwatch(simple ? null : renderer.getContext());
  let ratio = full, used = full, pace = 0, movedAt = -1e9, triedAt = 0;
  const pose = new T.Vector3(), aim = new T.Quaternion();
  function sharpness(now, ms) {
    const moved = !pose.equals(camera.position) || !aim.equals(camera.quaternion);
    pose.copy(camera.position); aim.copy(camera.quaternion);
    if (moved) movedAt = now;
    const moving = now - movedAt < 180;
    if (moving && moved && ms < 400) {
      pace = pace ? pace * 0.8 + ms * 0.2 : ms;
      const cost = clock.cost(), next = now - triedAt > 90 ? nextRatio(ratio, cost ?? pace, { least, full, measured: cost !== null }) : ratio;
      if (next !== ratio) { ratio = next; triedAt = now; pace = 26; } // novi trošak se zna tek za koju sliku
    }
    const want = moving ? ratio : full;
    if (Math.abs(want - used) < 0.02) return;
    used = want;
    part(want / full);
    dirty = true;
  }

  const morning = () => era === '1530' && document.querySelector('button[data-light=jutro]').getAttribute('aria-pressed') === 'true';
  let hinted = false; // uputa za prst, samo pri prvom ulasku na telefonu
  /** Kamera je stigla na mjesto u koje je posjetilac kliknuo: model se pretopi u snimak. */
  function arrive() { const f = pending; if (!f || !films) return; pending = null; setArt(0); gates.busy(f, true); films.enter(f).then((ok) => { if (ok && small && !hinted) { hinted = true; $('hint').innerHTML = '<b>Povuci</b> da se osvrneš <b>Dva prsta</b> zum'; $('hint').hidden = false; setTimeout(() => { $('hint').hidden = true; }, 5000); } }).finally(() => gates.busy(f, false)); }
  let seen = true, last = performance.now(), drawn = 0;
  new IntersectionObserver(([x]) => { seen = x.isIntersecting; redraw(); }).observe(root);
  // Snimljena površina tvrđave dolazi poslije ostalog; dok ne stigne, vidi se model.
  let stone = null, life = null, hum = null, waking = null;
  /** Snimljeni kamen, zastave, ptice i ljudi; učitava se kad se posjetilac približi tvrđavi. */
  const wake = () => waking ??= Promise.all([import('./film/tvrdjava.js').then((m) => m.tvrdjava({ renderer, group: past.group, layers: past.layers, scene, camera, redraw })), import('./film/zivot.js').then((m) => m.zivot({ group: past.group, model: past.model, sun: past.sun, ground, camera })).then((l) => { life = window.kljuc.life = l; life.show(live); redraw(); })])
    .then(([s]) => { stone = window.kljuc.stone = s; redraw(); }).catch((e) => { waking = null; throw e; });
  const spot = () => ({ from: camera.position.clone(), to: control.target.clone(), fov, camp, name: current });
  /** Šta je sada otvoreno: od toga zavise dugme za povratak i zvuk. */
  function tell() {
    const film = films?.on; $('back').hidden = !film && !live; $('explore').setAttribute('aria-pressed', !!explorer?.on); $('circle').disabled = !!explorer?.on; document.body.classList.toggle('hoda', roaming()); $('sound').hidden = !(film ? film.f.sound : live); document.body.classList.toggle('zivo', live);
    hum?.set(films.loud && live && !film);
  }
  /** Oživi tvrđavu ili je vrati u običan model. Kamen se pretapa od mjesta na koje je posjetilac gledao. */
  async function enliven(on) {
    if (on === live) return; live = on;
    const heart = control.target.toArray();
    if (!on) { circling = false; $('circle').setAttribute('aria-pressed', false); stone?.reveal(false, heart); life?.show(false); tell(); redraw(); return; }
    ask(); tell(); // zvuk smije krenuti samo uz klik, pa se izlaz otvara odmah
    import('./film/zvuk.js').then(({ zvuk }) => { hum ??= zvuk({ river: 0.6, fire: 0.45, mix: [0.13, 0.1, 0.95], birds: 1.7, flags: 1.1, work: 1.7 }); tell(); }).catch((e) => console.warn(e));
    gates.busy('tvrdjava', true);
    hurry(true);
    try { await wake(); } catch (e) { console.warn(e); } finally { gates.busy('tvrdjava', false); hurry(false); }
    if (!live) return;
    if (morning()) stone?.reveal(true, heart); life?.show(true); redraw();
  }
  /** Hod kroz grad: posjetilac preuzme crtača. Tvrđava pri tome oživi, a svijetla vrata i dalje otvaraju snimljena mjesta. */
  let hinting = 0;
  addEventListener('popstate', () => { explore(false); if (films?.on || pending) { back = pending = null; unfilm(); view(current, true); } }); // „Izlaz“ završava i hod i snimak, da ne troše grafiku iza početne
  async function explore(on) {
    const button = $('explore');
    if (!on) {
      if (!explorer?.on) return; explorer.stop(); clearTimeout(hinting); $('hint').hidden = true;
      flight = null; foot = false; feet(false); fov = camera.fov; control.enabled = Number(blend.value) <= 0; tell(); lens(); redraw(); return;
    }
    if (explorer?.on || button.disabled) return;
    button.disabled = true; button.textContent = 'Spremam…';
    try {
      if (films.on) unfilm(); pending = back = null; setArt(0); circling = false; $('circle').setAttribute('aria-pressed', false);
      if (!morning()) document.querySelector('button[data-light=jutro]').click(); // snimljeno je jutro
      const [m] = await Promise.all([import('./film/istrazi.js'), live ? wake() : enliven(true), whole]);
      hurry(true);
      explorer ??= window.kljuc.explorer = await (asked ??= import('./film/unutra.js').then((u) => u.unutra({ renderer, past, stone, scene, camera })).catch((e) => { console.warn(e); return null; }) // bez soba se i dalje može hodati, samo su vrata zatvorena
        .then((rooms) => m.istrazi({ past, camera, ground, people: life?.people, river: past.river, host: root, rooms, changed: tell })).catch((e) => { asked = null; throw e; }));
      const at = m.SPOTS[current] ? current : m.nearest(control.target.x, -control.target.z);
      flight = null; intro = false; feet(false); current = at; press(at); caption(VIEWS[at]); $('blend-box').hidden = true;
      explorer.start(at, calm ? 0 : undefined); control.enabled = false;
      $('hint').hidden = false; hinting = setTimeout(() => { $('hint').hidden = true; }, 14000);
    } catch (e) { console.warn(e); status.hidden = false; status.textContent = 'Hod se nije učitao. Pokušaj ponovo.'; setTimeout(() => { status.hidden = true; }, 5000); }
    hurry(false); button.disabled = false; button.textContent = 'Istraži grad'; tell(); redraw();
  }
  /** Klik na vrata. Zapamti se odakle je posjetilac došao, da ga „Nazad u model“ vrati na isto mjesto. */
  function step(name) {
    if (!morning()) document.querySelector('button[data-light=jutro]').click(); // snimljeno je jutro
    const was = spot(); setArt(0); if (small) films.load(name).catch(() => {});
    if (roaming() && name !== 'tvrdjava') { // iz hoda pravo u snimak; poslije njega se nastavlja s istog mjesta
      const f = films.frame(name); explorer.pause(); $('hint').hidden = true; if (!f) { pending = name; arrive(); return; }
      const b = new T.Vector3(...f.from), far = camera.position.distanceTo(b);
      flight = { t: 0, a: camera.position.clone(), b, ta: control.target.clone(), tb: new T.Vector3(...f.to), fa: camera.fov, fb: f.fov, ca: 0, cb: 0, lift: far > 60 ? 8 : 0, time: calm ? 0.01 : Math.min(3, 0.9 + far / 40) }; pending = name; return;
    }
    if (name === 'tvrdjava') {
      const k = (v) => VIEWS[v].krug, far = (v) => Math.hypot(k(v)[0] - control.target.x, k(v)[2] - control.target.y, -k(v)[1] - control.target.z);
      if (!VIEWS[current].krug) { view(Object.keys(VIEWS).filter(k).sort((a, b) => far(a) - far(b))[0]); }
      back = was; enliven(true); if (!calm) orbit(true); return;
    }
    const v = Object.keys(VIEWS).find((k) => VIEWS[k].film === name), f = films.frame(name), eye = f ? new T.Vector3(...f.from) : place(VIEWS[v].from, VIEWS[v].abs), there = camera.position.distanceTo(eye) < 0.3;
    view(v); back = was; pending = name;
    if (there) flight = null;
    else if (f && flight) Object.assign(flight, { b: eye, tb: new T.Vector3(...f.to), fb: f.fov, cb: 0 });
    else if (f) { camera.position.copy(eye); control.target.set(...f.to); fov = f.fov; lens(); }
    if (!flight) arrive();
  }
  /** Jedan klik vraća na isto mjesto u modelu. */
  function home() {
    const p = back, film = films.on; back = pending = null;
    if (explorer?.on) { if (film) { unfilm(); explorer.resume(); control.enabled = false; } else { explore(false); enliven(false); } return; }
    if (film) unfilm(); else enliven(false);
    if (!p) return;
    if (p.name !== current) { const v = VIEWS[p.name]; current = p.name; caption(v); for (const b of document.querySelectorAll('button[data-view]')) b.setAttribute('aria-pressed', b.dataset.view === (v.kod ?? current)); $('blend-box').hidden = current !== 'logor'; }
    const far = camera.position.distanceTo(p.from);
    flight = { t: 0, a: camera.position.clone(), b: p.from, ta: control.target.clone(), tb: p.to, fa: fov, fb: p.fov, ca: camp, cb: p.camp, lift: far > 60 ? Math.min(50, far * 0.12) : 0, time: calm ? 0.01 : Math.min(3.2, 1.1 + far / 120) }; redraw();
  }
  if (films) {
    $('back').onclick = home;
    const eye = (n, up) => () => { const e = films.eye(n), a = (films.FILMS[n].az + films.FILMS[n].start.yaw * 57.3) * Math.PI / 180; return [e[0] + Math.sin(a) * 5, e[1] + up, e[2] - Math.cos(a) * 5]; };
    const heart = () => { const k = VIEWS[current].krug ?? VIEWS.zrak.krug; return [k[0], k[2] + 9, -k[1]]; };
    gates = ulazi({ host: wrap, camera, open: (name) => { ask(); step(name); }, places: [
      { name: 'logor', label: 'Uđi u logor', near: 110, at: eye('logor', 0.4), load: () => films.load('logor') },
      { name: 'sokak', label: 'Uđi u sokak', near: 75, at: eye('sokak', 0.4), load: () => films.load('sokak') },
      { name: 'crkva', label: 'Priđi crkvi', near: 80, at: eye('crkva', 0.4), load: () => films.load('crkva') },
      { name: 'tabor', label: 'Uđi u dvorište', near: 80, at: eye('tabor', 0.4), load: () => films.load('tabor') },
      { name: 'dvor', label: 'Uđi u tvrđavu', near: 80, at: eye('dvor', 0.4), load: () => films.load('dvor') },
      { name: 'soba', label: 'Uđi u sobu', near: 62, at: () => { const e = films.eye('soba'); return [e[0], e[1] + 1, e[2]]; }, load: () => films.load('soba') },
      { name: 'tvrdjava', label: 'Oživi tvrđavu', near: 270, at: heart, load: wake },
    ].filter((p) => !small || p.name !== 'tvrdjava').map((p) => (small ? { ...p, load: async () => {} } : p)) });
  }
  // Na telefonu natpis pokriva donji dio ekrana, pa vrata stoje iznad njega.
  let free = null, freeAt = -1e9;
  const room = (now) => { if (small && now - freeAt > 400) { freeAt = now; const c = document.querySelector('.caption'), box = wrap.getBoundingClientRect(), y = (c.offsetHeight ? c : document.querySelector('.dock')).getBoundingClientRect().top; free = { edge: true, side: 84, top: 130, bottom: Math.min(box.height * 0.62, Math.max(110, box.bottom - y + 92)) }; } return free; };
  /** Vrata se nude samo u prizoru 1530, dok posjetilac ne putuje i nije već unutra. Broj kaže koliko dalje se vide: s pogleda kojem mjesto pripada vide se izdaleka, jer snimak nema svoje dugme. */
  const offered = (n) => era === '1530' && !(roaming() && explorer.hero.inside && n !== 'soba') && !flight && !films.on && !pending && Number(blend.value) === 0 && !intro && (n !== 'tvrdjava' || !live) && (small ? (n === current || VIEWS[n]?.kod === current ? 2 : 0) : VIEWS[n]?.kod === current && !live ? 2 : 1); // na telefonu samo vrata odabranog pogleda
  const ease = (t) => t * t * (3 - 2 * t);
  // Kruženje oko cijele tvrđave ili oko jednog njenog dijela. Putanja je za svaki pogled zadana (krug: istok, sjever, visina, poluprečnik, koliko iznad), da kamera ne prolazi kroz zidove.
  function orbit(on) {
    circling = on; $('circle').setAttribute('aria-pressed', on);
    const k = VIEWS[current].krug;
    if (!on || !k || era !== '1530') return;
    feet(false);
    const to = new T.Vector3(k[0], k[2], -k[1]), out = camera.position.clone().sub(to).setY(0).setLength(k[3]);
    flight = { t: 0, a: camera.position.clone(), b: to.clone().add(out).setY(k[2] + k[4]), ta: control.target.clone(), tb: to, fa: fov, fb: 50, ca: camp, cb: 0, lift: 0, time: 1.6 };
    const far = flight.a.distanceTo(flight.b); flight.lift = far > 60 ? Math.min(70, far * 0.16) : 0; flight.time = Math.min(4.2, 1.6 + far / 180);
  }
  const spin = (dt) => {
    if (!circling || explorer?.on || flight || held || era !== '1530' || !VIEWS[current].krug || !control.enabled || films?.on) return;
    camera.position.sub(control.target).applyAxisAngle(UP, dt * Math.PI * 2 / 75).add(control.target); redraw();
  };
  if (!simple && !small) {
    $('circle').hidden = false; $('circle').onclick = () => orbit(!circling);
    $('explore').hidden = false; $('explore').onclick = () => { if (explorer?.on) { explore(false); } else explore(true); };
    renderer.domElement.addEventListener('pointerdown', () => { held = true; }); for (const n of ['pointerup', 'pointercancel']) addEventListener(n, () => { held = false; });
  }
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
    lost = false; clock.reset(); renderer.domElement.style.visibility = '';
    status.hidden = true;
    if (era === '1530') past?.light(document.querySelector('button[data-light][aria-pressed=true]').dataset.light, scene);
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
      if (flight.t === 1) { flight = null; arrive(); }
      dirty = true;
    }
    walk(dt); spin(dt);
    if (roaming()) { explorer.step(dt); control.enabled = false; control.target.set(...explorer.behind.to); }
    if (stone?.tick(dt)) redraw();
    if (gates) { camera.updateMatrixWorld(); gates.update(offered, room(now)); }
    if (films?.covers) return; // snimak prekriva model, pa se model ne crta
    if (!roaming()) follow(dt);
    // Kamera ne smije pod teren.
    const floor = ground(camera.position.x, -camera.position.z) + 1.5;
    if (!roaming() && camera.position.y < floor) { camera.position.y = floor; camera.lookAt(control.target); }
    if (!simple) sharpness(now, ms);
    // Voda, dim i ptice traže stalno crtanje; na mobitelu i slabijoj grafici rjeđe.
    const alive = era === '1530' && past && !calm;
    if (dirty || (alive && now - drawn > restGap(clock.cost(), { small, weak: ratio < full * 0.9, away: !document.hasFocus(), covered: !document.body.classList.contains('entered') }))) {
      if (alive) { past.animate(now / 1000); life?.animate(now / 1000, explorer?.visitor); explorer?.animate(now / 1000); if (live) hum?.hear(Math.atan2(control.target.x - camera.position.x, camera.position.z - control.target.z)); }
      dirty = false; drawn = now;
      if (era === '1530') past?.detail(camera);
      clock.start(); renderer.render(scene, camera); clock.stop();
    }
  })();

  status.hidden = true;
  document.body.classList.add('ready');
  const whole = Promise.resolve(past?.later?.()).then(redraw).catch((e) => console.warn('Logor:', e));
  const enter = $('enter');
  enter.disabled = false;
  enter.textContent = simple ? 'Otvori prikaz' : 'Zakorači u 1530.';
  enter.onclick = () => {
    explore(false);
    document.body.classList.add('entered');
    screen.enter();
    if (!simple && !calm) {
      const v = VIEWS.logor, back = place(v.from).add(new T.Vector3(9, 2.2, -9.5));
      setArt(100);
      camera.position.copy(back);
      go(v);
      flight.time = 5; flight.lift = 0; intro = true;
      const t0 = performance.now();
      (function fade(now = performance.now()) {
        if (!intro) return;
        const k = Math.min(1, (now - t0) / 3200);
        setArt(100 * (1 - ease(k)));
        if (k < 1) requestAnimationFrame(fade); else intro = false;
      })();
    }
    setTimeout(() => { if (!document.body.classList.contains('entered')) return; $('intro').hidden = true; document.querySelector('button[data-view=logor]').focus({ preventScroll: true }); }, calm ? 0 : 900);
  };
  // Za provjeru iz konzole.
  window.kljuc = { get ratio() { return [ratio, used, full]; }, get cost() { return clock.cost(); }, scene, camera, control, renderer, grid, films, gates, whole, step, home, tap, view, setEra, setArt, past, today, VIEWS };
}

start().catch((error) => {
  console.error(error);
  status.hidden = false;
  status.textContent = 'Prizor se nije učitao. Provjeri internet vezu i osvježi stranicu.';
});
