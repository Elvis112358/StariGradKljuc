import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { HeightGrid, toScene } from './geo.js';
import { buildMapped, buildSpeculative, buildTerrain } from './layers.js';

const root = document.getElementById('model'), wrap = document.getElementById('scene');
const status = document.getElementById('status');

async function get(url, kind) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response[kind]();
}

/** `?svg` u adresi prisilno uključuje rezervni prikaz, radi testiranja. */
async function createRenderer() {
  if (!new URLSearchParams(location.search).has('svg')) {
    try {
      return { renderer: new T.WebGLRenderer({ antialias: true }), simple: false };
    } catch (error) {
      console.warn('WebGL nije dostupan, koristi se SVG', error);
    }
  }
  const { SVGRenderer } = await import('three/addons/renderers/SVGRenderer.js');
  return { renderer: new SVGRenderer(), simple: true };
}

async function start() {
  const [meta, buffer, osm, { renderer, simple }] = await Promise.all([
    get('data/terrain.json', 'json'),
    get('data/terrain.bin', 'arrayBuffer'),
    get('data/osm.json', 'json'),
    createRenderer(),
  ]);
  const grid = new HeightGrid(meta, buffer);
  const small = matchMedia('(max-width:700px), (pointer:coarse)').matches;
  renderer.setPixelRatio?.(Math.min(devicePixelRatio || 1, small ? 1.5 : 2));
  root.append(renderer.domElement);

  const scene = new T.Scene(), sky = 0xdfe5df;
  scene.background = new T.Color(sky);
  if (!simple) scene.fog = new T.Fog(sky, 2500, 7500);
  scene.add(new T.HemisphereLight(0xfff8ea, 0x6e7466, 1.7));
  const sun = new T.DirectionalLight(0xffedcc, 2.2);
  sun.position.set(-600, 700, 500);
  scene.add(sun);

  const layers = {
    mapped: buildMapped(grid, osm, { labels: !simple }),
    speculative: buildSpeculative(grid, osm, { simple }),
  };
  scene.add(buildTerrain(grid, osm, { simple, textureSize: small ? 2048 : 4096 }), layers.mapped, layers.speculative);

  const camera = new T.PerspectiveCamera(43, 1, 2, 12000);
  const control = new OrbitControls(camera, renderer.domElement);
  control.enableDamping = true;
  control.minDistance = 40;
  control.maxDistance = 5000;
  control.maxPolarAngle = 1.5;

  let dirty = true;
  const redraw = () => { dirty = true; };
  // [istok, sjever, visina iznad tla] za kameru i za cilj.
  const views = {
    river: [[620, 420, 95], [70, -10, 0]],
    top: [[78, -60, 620], [78, -30, 0]],
    walls: [[-120, -190, 90], [70, -30, 5]],
    region: [[1500, -2300, 1300], [0, 0, 0]],
  };
  const place = ([e, n, up]) => toScene(e, n, grid.heightAt(e, n) + up, grid.h0);
  function view(name) {
    const [from, to] = views[name];
    control.target.set(...place(to));
    camera.position.set(...place(from));
    // Uspravan ekran ima uže vidno polje: odmakni kameru da obris stane.
    const pull = Math.min(1.8, Math.max(1, 1.25 / camera.aspect));
    camera.position.sub(control.target).multiplyScalar(pull).add(control.target);
    control.update();
    redraw();
  }
  function resize() {
    const w = root.clientWidth, h = root.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    redraw();
  }
  new ResizeObserver(resize).observe(root);
  control.addEventListener('change', () => {
    // Kamera ne smije pod teren.
    camera.position.y = Math.max(camera.position.y, grid.y(camera.position.x, -camera.position.z) + 8);
    redraw();
  });

  for (const box of document.querySelectorAll('[data-layer]')) {
    const apply = () => { layers[box.dataset.layer].visible = box.checked; redraw(); };
    box.onchange = apply;
    apply();
  }
  for (const button of document.querySelectorAll('[data-view]')) {
    button.onclick = () => {
      if (wrap.classList.contains('mode-art')) setMode('3d');
      resize();
      view(button.dataset.view);
    };
  }

  resize();
  view('river');
  status.hidden = true;
  (function frame() {
    requestAnimationFrame(frame);
    if (!root.clientWidth) return;
    control.update();
    // Crta se samo kad se nešto promijeni; štedi bateriju na mobitelu.
    if (dirty) { dirty = false; renderer.render(scene, camera); }
  })();
  // Za provjeru iz konzole.
  window.kljuc = { scene, camera, control, renderer, grid, view, layers };
}

function setMode(mode) {
  wrap.className = 'scene mode-' + mode;
  for (const b of document.querySelectorAll('[data-mode]')) b.setAttribute('aria-pressed', b.dataset.mode === mode);
}
for (const b of document.querySelectorAll('[data-mode]')) b.onclick = () => setMode(b.dataset.mode);

start().catch((error) => {
  console.error(error);
  status.hidden = false;
  status.textContent = 'Model se nije učitao. Provjeri internet vezu i osvježi stranicu.';
});
