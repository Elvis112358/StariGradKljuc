// Prizor iz 1530: teren, stijene, šuma, Sana, nebo i model iz Blendera.
// Porijeklo i pouzdanost svakog elementa: docs/REKONSTRUKCIJA-1530.md
import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { distanceToLine } from './geo.js';

const UV_SCALE = 256; // tools/build_1530_model.py dijeli UV istim brojem

/** Gusta mreža visina oko tvrđave (3 m), ista interpolacija kao u Blender skripti. */
export class Patch {
  constructor(meta, buffer) {
    this.meta = meta;
    this.data = Float32Array.from(new Int16Array(buffer), (v) => v * meta.scale);
    this.east = meta.west + (meta.size - 1) * meta.step;
    this.south = meta.north - (meta.size - 1) * meta.step;
  }

  has(e, n) { return e >= this.meta.west && e <= this.east && n <= this.meta.north && n >= this.south; }

  y(e, n) {
    const { west, north, step, size } = this.meta, max = size - 1.001;
    const c = Math.min(max, Math.max(0, (e - west) / step)), r = Math.min(max, Math.max(0, (north - n) / step));
    const c0 = c | 0, r0 = r | 0, u = c - c0, v = r - r0, i = r0 * size + c0, d = this.data;
    return (d[i] * (1 - u) + d[i + 1] * u) * (1 - v) + (d[i + size] * (1 - u) + d[i + size + 1] * u) * v;
  }
}

const hash = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
function noise(x, y) {
  const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j;
  const u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return T.MathUtils.lerp(T.MathUtils.lerp(hash(i, j), hash(i + 1, j), u), T.MathUtils.lerp(hash(i, j + 1), hash(i + 1, j + 1), u), v);
}
const step = T.MathUtils.smoothstep;

function texture(loader, name, { repeat, color = true, aniso = 4 } = {}) {
  const t = loader.load(`tex/${name}.webp`);
  t.wrapS = t.wrapT = T.RepeatWrapping;
  if (repeat) t.repeat.set(repeat, repeat);
  if (color) t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = aniso;
  return t;
}

/** Trava, zemlja, stijena i šumsko tlo miješaju se po maski i nagibu. */
function groundMaterial(tex, forest, mask, bounds, small) {
  const m = new T.MeshStandardMaterial({ roughness: 0.96, metalness: 0 });
  if (small) m.defines = { ...m.defines, LAKO: 1 }; // na telefonu manje uzoraka teksture: teren izdaleka ispuni cijeli ekran
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, {
      tGrass: { value: tex.grass }, tEarth: { value: tex.earth }, tRock: { value: tex.rock },
      tForest: { value: forest }, tMask: { value: mask }, uBounds: { value: bounds }, uMask: { value: mask ? 1 : 0 },
    });
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float hollow; varying float vHollow; varying vec3 vW; varying vec3 vWN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = (modelMatrix * vec4(position, 1.)).xyz; vWN = normal; vHollow = hollow;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vW; varying vec3 vWN; varying float vHollow;
        uniform sampler2D tGrass, tEarth, tRock, tForest, tMask; uniform vec4 uBounds; uniform float uMask;
        float h1(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float n2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
          return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
        float gBump;`)
      .replace('#include <map_fragment>', `
        vec2 p = vec2(vW.x, -vW.z), uv = (p - uBounds.xy) / uBounds.zw;
        vec3 N = normalize(vWN), b = pow(abs(N), vec3(4.)); b /= b.x + b.y + b.z;
        float far = smoothstep(150., 900., length(vViewPosition));
        vec3 grass = mix(texture2D(tGrass, p / 5.).rgb, texture2D(tGrass, p / 37. + .3).rgb, mix(.4, .85, far));
        float dry = n2(p / 46.) * .6 + n2(p / 13.) * .4;
        grass *= mix(vec3(.82, .95, .72), vec3(1.38, 1.2, .86), dry);
        vec3 earth = texture2D(tEarth, p / 4.).rgb;
        vec3 rock = texture2D(tRock, vW.zy / 9.).rgb * b.x + texture2D(tRock, vW.xy / 9.).rgb * b.z + texture2D(tRock, p / 9.).rgb * b.y;
        #ifdef LAKO
        vec3 rock2 = texture2D(tRock, vec2(vW.x - vW.z * .7, vW.y + (vW.x + vW.z) * .4) / 47. + .37).rgb;
        #else
        vec3 rock2 = texture2D(tRock, vW.zy / 47. + .37).rgb * b.x + texture2D(tRock, vW.xy / 47. + .37).rgb * b.z + texture2D(tRock, p / 47.).rgb * b.y;
        #endif
        float stain = n2(vec2(p.x * .35 + p.y * .21, vW.y * .05)) * .6 + n2(p / 19. + vW.y * .05) * .4;
        rock = mix(rock, rock2, .25 + .45 * far) * (.62 + .62 * rock2.g) * mix(vec3(.70, .71, .70), vec3(1.04, 1.01, .95), stain);
        rock *= mix(1.12, .34, smoothstep(.42, .95, vHollow));
        float moss = smoothstep(.45, .8, N.y + (n2(p / 1.7) - .5) * .7) * smoothstep(.45, .7, n2(p / 7. + 3.));
        rock = mix(rock, vec3(.105, .12, .045) * (.6 + rock.g), moss * .7);
        vec4 k = uMask > .5 ? texture2D(tMask, uv) : vec4(0.);
        float slope = 1. - N.y, wob = (n2(p / 3.) - .5) * .35 + (n2(p / .7) - .5) * .2;
        float r = max(smoothstep(.35, .7, k.g + wob), smoothstep(.27, .4, slope + wob * .25));
        float ledge = smoothstep(.80, .92, N.y + wob * .3);
        r *= 1. - ledge * .75;
        float f = texture2D(tForest, uv).r;
        vec3 floorC = mix(earth * vec3(.52, .55, .4), grass * .5, n2(p / 6.));
        float canopy = n2(p / 9.) * .6 + n2(p / 4.) * .4;
        vec3 leaves = mix(vec3(.028, .052, .018), vec3(.115, .15, .05), canopy);
        vec3 c = mix(grass, mix(floorC, leaves, max(far, 1. - uMask)), smoothstep(.3, .6, f));
        c = mix(c, earth * 1.05, clamp(k.b * (.55 + wob) , 0., 1.));
        c = mix(c, rock, r);
        c = mix(c, earth * vec3(1.18, 1.12, 1.04), smoothstep(.3, .75, k.r + wob * .6));
        diffuseColor.rgb = c;
        gBump = dot(c, vec3(.33)) * mix(.9, 1.15, r) * (1. - far) * (1. - .8 * (1. - abs(2. * r - 1.)));`)
      .replace('#include <normal_fragment_maps>', `
        vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition);
        vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx);
        float det = dot(dpx, r1);
        vec3 gr = sign(det) * (dFdx(gBump) * r1 + dFdy(gBump) * r2);
        normal = normalize(abs(det) * normal - gr * .35);`);
  };
  return m;
}

function gridGeometry(size, span, x0, z0, height) {
  const g = new T.PlaneGeometry(span, span, size - 1, size - 1).rotateX(-Math.PI / 2);
  g.translate(x0 + span / 2, 0, z0 + span / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, height(p.getX(i), -p.getZ(i), i));
  g.computeVertexNormals();
  g.deleteAttribute('uv');
  g.setAttribute('hollow', new T.BufferAttribute(new Float32Array(p.count).fill(0.5), 1));
  return g;
}

/** Sitni reljef stijene (1 m) oko tvrđave i Ljubice; zapis opisuje tools/build_1530_terrain.py. */
function insetGeometry({ west, north, cols, rows }, buffer) {
  const d = new Int16Array(buffer), g = new T.PlaneGeometry(1, 1, cols - 1, rows - 1), p = g.attributes.position, hollow = new Float32Array(p.count);
  for (let i = 0; i < p.count; i++) {
    p.setXYZ(i, west + (i % cols) + d[i * 4] / 100, d[i * 4 + 1] / 100, -north + ((i / cols) | 0) - d[i * 4 + 2] / 100);
    hollow[i] = d[i * 4 + 3] / 1000;
  }
  g.computeVertexNormals();
  g.deleteAttribute('uv');
  g.setAttribute('hollow', new T.BufferAttribute(hollow, 1));
  return g;
}

/** Iz grube mreže uklanja polja koja pokriva sitna. */
function punch(g, meta, insets) {
  const n = meta.size - 1, index = g.index.array, keep = [];
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
    const e = meta.west + (c + 0.5) * meta.step, s = meta.north - (r + 0.5) * meta.step, at = (r * n + c) * 6;
    if (insets.some((q) => e > q.west && e < q.west + q.cols - 1 && s < q.north && s > q.north - q.rows + 1)) continue;
    for (let k = 0; k < 6; k++) keep.push(index[at + k]);
  }
  g.setIndex(keep);
  return g;
}

function dataTexture(size, fn) {
  const d = new Uint8Array(size * size * 4);
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      d.fill(255 * fn(c / (size - 1), r / (size - 1)), (r * size + c) * 4, (r * size + c) * 4 + 4);
    }
  }
  const t = new T.DataTexture(d, size, size);
  t.magFilter = t.minFilter = T.LinearFilter;
  t.needsUpdate = true;
  return t;
}

// ---------- drveće ----------
function leafTexture(kind) {
  const c = document.createElement('canvas'), S = c.width = c.height = 256, g = c.getContext('2d');
  let seed = kind.length * 7.3;
  const rand = () => { seed = (seed * 16807 + 0.137) % 2147.483; return hash(seed, seed * 1.7); };
  const blob = (x, y, a, b, rot, l, hue) => {
    g.fillStyle = `hsl(${hue + rand() * 18} ${24 + rand() * 14}% ${l}%)`;
    g.beginPath(); g.ellipse(x, y, a, b, rot, 0, 7); g.fill();
  };
  if (kind === 'list') {
    for (let i = 0; i < 520; i++) {
      const a = rand() * 6.28, r = Math.sqrt(rand()) * 112;
      blob(128 + Math.cos(a) * r, 128 + Math.sin(a) * r, 5 + rand() * 7, 3 + rand() * 4, rand() * 3, 20 + (i / 520) * 20 + rand() * 8, 78);
    }
  } else if (kind === 'grana') {
    for (let i = 0; i < 620; i++) {
      const t = rand(), w = (1 - t) * 96 + 8, x = (rand() * 2 - 1) * w;
      g.strokeStyle = `hsl(${96 + rand() * 24} ${24 + rand() * 14}% ${15 + rand() * 17}%)`;
      g.lineWidth = 3 + rand() * 2.5;
      g.beginPath(); g.moveTo(128 + x * 0.8, 12 + t * 210); g.lineTo(128 + x * 1.15, 30 + t * 222); g.stroke();
    }
  } else if (kind === 'krosnja') {
    g.fillStyle = '#4a3a28'; g.fillRect(121, 190, 14, 66);
    for (let i = 0; i < 900; i++) {
      const a = rand() * 6.28, r = Math.sqrt(rand()), y = 108 + Math.sin(a) * r * 100;
      blob(128 + Math.cos(a) * r * 96 * (1 - Math.max(0, y - 150) / 160), y, 6 + rand() * 7, 4 + rand() * 5, rand() * 3, 14 + (1 - y / 220) * 20 + rand() * 8, 80);
    }
  } else if (kind === 'jela') {
    g.fillStyle = '#3b2f22'; g.fillRect(123, 226, 10, 30);
    for (let i = 0; i < 1300; i++) {
      const t = Math.pow(rand(), 0.7), tier = (t * 9) % 1, w = t * 74 * (0.62 + 0.38 * tier) + 4, x = (rand() * 2 - 1) * w;
      g.strokeStyle = `hsl(${100 + rand() * 26} ${24 + rand() * 12}% ${11 + rand() * 15}%)`;
      g.lineWidth = 3 + rand() * 3;
      g.beginPath(); g.moveTo(128 + x * 0.85, 6 + t * 224); g.lineTo(128 + x * 1.1, 14 + t * 230); g.stroke();
    }
  } else {
    for (let i = 0; i < 90; i++) {
      const x = 20 + rand() * 216, h = 90 + rand() * 150, b = (rand() - 0.5) * 60;
      g.strokeStyle = `hsl(${62 + rand() * 26} ${30 + rand() * 18}% ${28 + rand() * 22}%)`;
      g.lineWidth = 2.5 + rand() * 3;
      g.beginPath(); g.moveTo(x, 256); g.quadraticCurveTo(x, 256 - h * 0.6, x + b, 256 - h); g.stroke();
    }
  }
  const t = new T.CanvasTexture(c);
  t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/** Skup kartica s normalama od sredine krošnje, da svjetlo pada kao na puni volumen. */
function cards(list, centre) {
  const pos = [], nor = [], uv = [], idx = [];
  for (const { o, u, v, n } of list) {
    const at = pos.length / 3;
    for (const [a, b] of [[-1, 0], [1, 0], [1, 1], [-1, 1]]) {
      const p = o.clone().addScaledVector(u, a).addScaledVector(v, b);
      pos.push(...p);
      nor.push(...(n || p.clone().sub(centre).normalize()));
      uv.push((a + 1) / 2, b);
    }
    idx.push(at, at + 1, at + 2, at, at + 2, at + 3);
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new T.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

const V = (x, y, z) => new T.Vector3(x, y, z);

function foliage(map, alphaTest = 0.45) {
  const m = new T.MeshStandardMaterial({ map, alphaTest, side: T.DoubleSide, roughness: 1 });
  m.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>',
      T.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'));
  };
  return m;
}

function treeKinds() {
  const leaf = [], fir = [];
  for (let i = 0; i < 30; i++) { // bukva, visina 1
    const a = i * 2.4, h = (i + 0.5) / 30, r = 0.27 * Math.sin(Math.PI * Math.min(1, h * 0.86 + 0.12));
    const o = V(Math.cos(a) * r, 0.3 + h * 0.56, Math.sin(a) * r), s = 0.15 + hash(i, 3) * 0.06;
    const u = V(-Math.sin(a), (hash(i, 1) - 0.5) * 0.8, Math.cos(a)).normalize().multiplyScalar(s);
    const v = V(-Math.cos(a) * 0.45, 0.8, -Math.sin(a) * 0.45).normalize().multiplyScalar(s * 2);
    leaf.push({ o: o.addScaledVector(v, -0.5), u, v });
  }
  for (let t = 0; t < 8; t++) { // smrča
    const y = 0.16 + t * 0.105, r = 0.24 * (1 - t / 8.6);
    for (let k = 0; k < 6; k++) {
      const a = (k + (t % 2) / 2) * (Math.PI / 3) + hash(t, k) * 0.3, d = V(Math.cos(a), 0, Math.sin(a));
      fir.push({ o: V(0, y + 0.1, 0), u: V(-d.z, 0, d.x).multiplyScalar(r * 0.62), v: d.clone().multiplyScalar(r).add(V(0, -0.1 - r * 0.12, 0)), n: d.clone().add(V(0, 0.9, 0)).normalize() });
    }
  }
  const quad = [0, 1].map((k) => ({ o: V(0, 0, 0), u: k ? V(0, 0, 0.42) : V(0.42, 0, 0), v: V(0, 1, 0) }));
  const tuft = [0, 1, 2].map((k) => ({ o: V(0, -0.05, 0), u: V(Math.cos(k * 1.05), 0, Math.sin(k * 1.05)).multiplyScalar(0.5), v: V(0, 1, 0), n: V(0, 1, 0) }));
  const trunk = new T.CylinderGeometry(0.012, 0.024, 0.55, 6).translate(0, 0.2, 0);
  return { leaf: cards(leaf, V(0, 0.5, 0)), fir: cards(fir, V(0, 0.3, 0)), quad: cards(quad, V(0, 0.2, 0)), tuft: cards(tuft, V(0, 0, 0)), trunk };
}

function scatter(points, geometry, material, tint) {
  const mesh = new T.InstancedMesh(geometry, material, points.length), o = new T.Object3D(), c = new T.Color();
  points.forEach(([e, n, y, w, h, a], i) => {
    o.position.set(e, y, -n); o.rotation.y = a; o.scale.set(w, h, w); o.updateMatrix();
    mesh.setMatrixAt(i, o.matrix);
    if (tint) mesh.setColorAt(i, tint(c, hash(e, n), hash(n, e)));
  });
  mesh.frustumCulled = false;
  return mesh;
}

// ---------- nebo ----------
export const LIGHT = {
  jutro: { az: 88, el: 27, sun: 0xffe3bd, power: 3.6, top: 0x3f6fa8, mid: 0xa9c4d6, low: 0xe9e2cf, env: 0.8, fog: 0xc3d0d2, exposure: 0.95 },
  zalazak: { az: 296, el: 13, sun: 0xffa562, power: 3.9, top: 0x33507f, mid: 0xb9a3a0, low: 0xffc184, env: 1.0, fog: 0xd9b596, exposure: 0.98 },
};

function skyDome() {
  const m = new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, fog: false,
    uniforms: { uTop: { value: new T.Color() }, uMid: { value: new T.Color() }, uLow: { value: new T.Color() }, uSun: { value: new T.Color() }, uDir: { value: new T.Vector3() }, uTime: { value: 0 } },
    vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec3 vD; uniform vec3 uTop, uMid, uLow, uSun, uDir; uniform float uTime;
      float h1(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float n2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
      float fbm(vec2 p){ float s = 0., a = .5; for (int i = 0; i < 6; i++) { s += a * n2(p); p = p * 2.03 + 7.1; a *= .5; } return s; }
      void main(){
        vec3 d = normalize(vD); float y = max(d.y, 0.), s = max(dot(d, uDir), 0.);
        vec3 c = mix(uLow, uMid, smoothstep(0., .22, y)); c = mix(c, uTop, smoothstep(.12, .75, y));
        c += uSun * (pow(s, 6.) * .16 + pow(s, 90.) * .5 + smoothstep(.9994, .9998, s) * 8.);
        vec2 q = d.xz / (y + .16) * 1.25 + vec2(uTime * .004, 0.);
        float w = fbm(q * 1.1 + fbm(q * 1.7) * .9), cover = smoothstep(.47, .78, w) * smoothstep(.02, .2, y);
        float lit = clamp(.5 + (w - fbm(q * 1.1 + uDir.xz * .16 + fbm(q * 1.7) * .9)) * 3., 0., 1.);
        c = mix(c, mix(uMid * .74, vec3(1.) * .55 + uSun * .55, lit), cover * .85);
        gl_FragColor = vec4(c, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const mesh = new T.Mesh(new T.SphereGeometry(9000, 48, 24), m);
  mesh.renderOrder = -1;
  return mesh;
}

function water(river, patch) {
  const pts = river.filter(([e, n]) => patch.has(e, n)).map(([e, n, y]) => V(e, y, -n));
  const curve = new T.CatmullRomCurve3(pts), N = 220, W = 23, pos = [], uv = [], idx = [];
  const len = curve.getLength(), up = V(0, 1, 0);
  for (let i = 0; i <= N; i++) {
    const p = curve.getPointAt(i / N), s = curve.getTangentAt(i / N).cross(up).normalize();
    for (const k of [-1, 1]) { pos.push(p.x + s.x * k * W, p.y, p.z + s.z * k * W); uv.push(((k + 1) * W) / 9, (i / N) * len / 9); }
    if (i) { const a = i * 2; idx.push(a - 2, a - 1, a, a - 1, a + 1, a); }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  const S = 128, d = new Uint8Array(S * S * 4), waves = Array.from({ length: 22 }, (_, i) => [Math.round((hash(i, 1) - 0.5) * 14), 1 + Math.round(hash(i, 2) * 9), hash(i, 3) * 6.28]);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    let dx = 0, dy = 0;
    for (const [a, b, f] of waves) { const c = Math.cos(((a * x + b * y) / S) * 2 * Math.PI + f) / Math.hypot(a, b); dx += a * c; dy += b * c; }
    d.set([128 + dx * 14, 128 + dy * 14, 240, 255], (y * S + x) * 4);
  }
  const nm = new T.DataTexture(d, S, S);
  nm.wrapS = nm.wrapT = T.RepeatWrapping;
  nm.magFilter = T.LinearFilter; nm.minFilter = T.LinearMipmapLinearFilter; nm.generateMipmaps = true;
  nm.needsUpdate = true;
  const mesh = new T.Mesh(g, new T.MeshStandardMaterial({ color: 0x2b7a6e, roughness: 0.2, metalness: 0, envMapIntensity: 0.55, normalMap: nm, normalScale: new T.Vector2(0.22, 0.22), transparent: true, opacity: 0.93, side: T.DoubleSide }));
  mesh.receiveShadow = true;
  return mesh;
}

function smokeTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 2, 32, 32, 31);
  r.addColorStop(0, 'rgba(255,255,255,.55)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  return new T.CanvasTexture(c);
}

// ---------- materijali modela ----------
function modelMaterials(loader, small) {
  const loaded = {}; // isti malter koristi dvanaest materijala; u memoriji smije biti jednom
  const shared = (name, options) => (loaded[name] ??= texture(loader, name, options));
  const make = (name, tex, color, extra = {}) => {
    const m = new T.MeshStandardMaterial({ color, roughness: 0.93, vertexColors: true, ...extra });
    if (tex) {
      m.map = shared(tex, { repeat: UV_SCALE, aniso: small ? 4 : 8 });
      if (tex !== 'zemlja') m.normalMap = shared(tex + '_n', { repeat: UV_SCALE, color: false });
      m.normalScale.set(0.9, 0.9);
    }
    return [name, m];
  };
  const both = { side: T.DoubleSide };
  return Object.fromEntries([
    make('kamen', 'kamen', 0xffffff, both), make('bedem', 'bedem', 0xffffff, both), make('simla', 'simla', 0xf4f1ea, both), make('zemlja', 'zemlja', 0x9a8468, both), make('tesan', 'malter', 0xc3c7cb, both), make('malter', 'malter', 0xffffff, both),
    make('sindra', 'sindra', 0xfff8ee, both), make('daske', 'daske', 0xe2ddd0, both), make('greda', 'daske', 0xc4b19c, both), make('vrata', 'daske', 0x9a7c5e, both),
    make('sjena', null, 0x2a231c, both), make('mrak', null, 0x0b0908, both), make('gvozdje', null, 0x33312f, { metalness: 0.6, roughness: 0.55 }),
    make('platno', 'malter', 0xfff6e0), make('platno2', 'malter', 0xc0a070), make('platnoin', 'malter', 0x9c8c70),
    make('crvena', 'malter', 0x9c2f22), make('zelena', 'malter', 0x4c6239), make('plava', 'malter', 0x3c5273),
    make('hlace', 'malter', 0x7a2b22), make('carape', 'malter', 0xc9b899), make('prsluk', 'malter', 0x8d6a2c), make('kosulja', 'malter', 0xf3ecdc),
    make('koza', null, 0xb98264), make('brada', null, 0x4a3220), make('kapa', null, 0x2b2422), make('pero', null, 0xe9e0cc), make('pojas', null, 0x3f2c1d),
    make('konj', null, 0x5b3a22), make('konj2', null, 0x8b8078), make('griva', null, 0x1d1612),
  ]);
}

export async function buildScene1530({ grid, patchMeta, patchBuffer, marks, renderer, small }) {
  const patch = new Patch(patchMeta, patchBuffer);
  const loader = new T.TextureLoader(), group = new T.Group();
  const ground = (e, n) => (patch.has(e, n) ? patch.y(e, n) : grid.y(e, n));
  const river = patchMeta.river, near = river.map(([e, n]) => [e, n]);
  const fort = [[-30, 5], [40, -36], [105, -60], [190, -77]];
  const open = [[[60, 200], [98, 104], [160, 128], [180, 176]], [[416, 232], [318, 150], [204, 88], [136, 6]], [[-108, 122], [-30, 60]]];
  const density = (e, n) => {
    const near3 = Math.hypot(e - 150, n - 60) < 900;
    let d = step(noise(e / 130 + 7, n / 130 + 3) * 0.65 + noise(e / 42, n / 42) * 0.35, 0.3, 0.52);
    if (!near3) return d;
    d *= step(distanceToLine([e, n], fort), 75, 150);
    d *= step(distanceToLine([e, n], near), 34, 70);
    d *= step(distanceToLine([e, n], [[-104, 118], [-128, 136]]), 20, 60);
    for (const l of open) d *= step(distanceToLine([e, n], l), 38, 85);
    return d * step(Math.hypot(e - 470, n - 296), 45, 80);
  };

  const tex = { grass: texture(loader, 'trava', { aniso: small ? 2 : 8 }), earth: texture(loader, 'zemlja', { aniso: small ? 1 : 4 }), rock: texture(loader, 'stijena', { aniso: small ? 2 : 4 }) };
  const mask = await loader.loadAsync('data/mask1530.png');
  mask.colorSpace = T.NoColorSpace;
  mask.flipY = false;
  const pspan = (patchMeta.size - 1) * patchMeta.step, half = grid.meta.half;
  // Redovi idu od sjevera ka jugu; zato je visina u granicama negativna.
  const forestP = dataTexture(151, (u, v) => density(patchMeta.west + u * pspan, patchMeta.north - v * pspan));
  const forestC = dataTexture(301, (u, v) => density(-half + u * 2 * half, half - v * 2 * half));

  const details = await Promise.all(patchMeta.insets.map((q) => fetch(`data/stijena-${q.name}.bin`).then((r) => {
    if (!r.ok) throw new Error(`${r.url}: ${r.status}`);
    return r.arrayBuffer();
  })));
  const nearGround = groundMaterial(tex, forestP, mask, new T.Vector4(patchMeta.west, patchMeta.north, pspan, -pspan), small);
  for (const geometry of [punch(gridGeometry(patchMeta.size, pspan, patchMeta.west, -patchMeta.north, (e, n, i) => patch.data[i]), patchMeta, patchMeta.insets),
    ...patchMeta.insets.map((q, i) => insetGeometry(q, details[i]))]) {
    const mesh = new T.Mesh(geometry, nearGround);
    mesh.receiveShadow = mesh.castShadow = true;
    group.add(mesh);
  }
  const inside = (e, n) => e > patchMeta.west + 1 && e < patch.east - 1 && n < patchMeta.north - 1 && n > patch.south + 1;
  const coarse = new T.Mesh(gridGeometry(grid.meta.size, 2 * half, -half, -half, (e, n) => grid.y(e, n) - (inside(e, n) ? 70 : 0)),
    groundMaterial(tex, forestC, null, new T.Vector4(-half, half, 2 * half, -2 * half), small));
  group.add(coarse);

  // Brda iza ruba podataka: samo silueta u izmaglici, da horizont ne bude odsječen.
  const rim = new T.Mesh(new T.CylinderGeometry(6500, 4100, 1, 96, 1, true), new T.MeshStandardMaterial({ color: 0x55643f, roughness: 1, side: T.DoubleSide }));
  const rp = rim.geometry.attributes.position;
  for (let i = 0; i < rp.count; i++) {
    const a = Math.atan2(rp.getZ(i), rp.getX(i));
    rp.setY(i, i < rp.count / 2 ? 120 + 190 * noise(Math.cos(a) * 4 + 9, Math.sin(a) * 4 + 9) + 60 * noise(Math.cos(a) * 14 + 40, Math.sin(a) * 14 + 40) : -160);
  }
  rim.geometry.computeVertexNormals();
  group.add(rim);

  const sana = water(river, patch);
  group.add(sana);

  // Šuma
  const kinds = treeKinds(), leafy = [], firs = [], farLeaf = [], farFir = [], bushes = [], tufts = [];
  const cx = 190, cn = 110, reach = small ? 1100 : 1700, gap = small ? 15 : 10.5;
  for (let e = cx - reach; e < cx + reach; e += gap) {
    for (let n = cn - reach; n < cn + reach; n += gap) {
      const a = hash(e, n), b = hash(n + 5, e), x = e + (a - 0.5) * gap * 1.1, y = n + (b - 0.5) * gap * 1.1;
      const range = Math.hypot(x - cx, y - cn);
      if (range > reach || density(x, y) < 0.35 + hash(e + 3, n) * 0.5) continue;
      const slope = Math.hypot(ground(x + 4, y) - ground(x - 4, y), ground(x, y + 4) - ground(x, y - 4)) / 8;
      if (slope > 1.05 + a * 0.3) continue;
      const conifer = noise(x / 90 + 50, y / 90) + (b - 0.5) * 0.5 > 0.56, close = range < (small ? 330 : 470);
      if (!close && range > 700 && b < 0.35) continue;
      const h = (conifer ? 14 + a * 11 : 10 + b * 8), w = h * (0.8 + hash(x, y) * 0.4);
      (close ? (conifer ? firs : leafy) : conifer ? farFir : farLeaf).push([x, y, ground(x, y) - 0.4, w, h, a * 6.28]);
    }
  }
  for (let i = 0; i < (small ? 500 : 1300); i++) { // žbunje na raskrčenoj padini
    const e = -200 + hash(i, 11) * 640, n = -170 + hash(i, 12) * 560, s = 1.2 + hash(i, 13) * 2.4;
    if (distanceToLine([e, n], near) < 19 || distanceToLine([e, n], fort) < 15 || Math.hypot(e - 466, n - 296) < 22) continue;
    if (distanceToLine([e, n], [[416, 232], [318, 150], [236, 146], [204, 88], [165, 48], [150, 10], [130, -34]]) < 14 || (e > 82 && e < 196 && n > 92 && n < 206) || noise(e / 30, n / 30) < 0.42) continue;
    bushes.push([e, n, ground(e, n) - s * 0.42, s * 1.5, s * 1.35, i]);
  }
  for (let i = 0; i < (small ? 1600 : 5200); i++) { // trava oko logora
    const a = i * 2.39996, r = 2.2 + 44 * Math.pow(i / (small ? 1600 : 5200), 0.62), e = 470 + Math.cos(a) * r, n = 298 + Math.sin(a) * r;
    const worn = Math.hypot(e - 474.9, n - 293.5) < 3.4 || Math.hypot(e - 471.8, n - 299) < 1 || Math.hypot(e - 462.6, n - 296.8) < 1.6 || noise(e / 2.2, n / 2.2) < 0.34;
    if (worn || distanceToLine([e, n], near) < 17) continue;
    const s = 0.22 + hash(i, 4) * 0.3;
    tufts.push([e, n, ground(e, n), s * 1.3, s, i]);
  }
  for (let i = 0; i < (small ? 700 : 2600); i++) { // trava uz bedeme i u dvorištu
    const e = -45 + hash(i, 21) * 245, n = -95 + hash(i, 22) * 135;
    if (distanceToLine([e, n], fort) > 32 || noise(e / 4, n / 4) < 0.45 || Math.abs(ground(e + 2, n) - ground(e - 2, n)) + Math.abs(ground(e, n + 2) - ground(e, n - 2)) > 1.7) continue;
    const s = 0.25 + hash(i, 23) * 0.4;
    tufts.push([e, n, ground(e, n), s * 1.5, s, i]);
  }
  const leafMat = foliage(leafTexture('list')), firMat = foliage(leafTexture('grana'));
  const green = (c, a, b) => c.setHSL(0.15 + a * 0.08, 0.22 + b * 0.16, 0.44 + b * 0.2);
  const dark = (c, a, b) => c.setHSL(0.22 + a * 0.06, 0.12, 0.5 + b * 0.2);
  const trunkMat = new T.MeshStandardMaterial({ color: 0x4b3b2b, roughness: 1 });
  const trees = [scatter(leafy, kinds.leaf, leafMat, green), scatter(firs, kinds.fir, firMat, dark), scatter([...leafy, ...firs], kinds.trunk, trunkMat),
    scatter(bushes, kinds.leaf, leafMat, green)];
  for (const m of trees) m.castShadow = m.receiveShadow = true;
  group.add(...trees, scatter(farLeaf, kinds.quad, foliage(leafTexture('krosnja'), 0.4), green), scatter(farFir, kinds.quad, foliage(leafTexture('jela'), 0.4), dark));
  const grass = scatter(tufts, kinds.tuft, foliage(leafTexture('trava'), 0.35), (c, a, b) => c.setHSL(0.17 + a * 0.05, 0.22, 0.7 + b * 0.22));
  grass.receiveShadow = true;
  group.add(grass);

  // Model iz Blendera
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('data/kljuc1530.glb');
  const mats = modelMaterials(loader, small), missing = new Set();
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const m = mats[o.material.name];
    if (m) o.material = m; else missing.add(o.material.name);
    o.castShadow = o.receiveShadow = true;
  });
  if (missing.size) console.warn('Materijali bez postavki:', [...missing]);
  group.add(gltf.scene);

  // Dim iz dimnjaka i vatra
  const puffs = [], smoke = smokeTexture();
  for (const [k, [e, n, y]] of [...marks.dim, marks.vatra].entries()) {
    const fire = k === marks.dim.length, count = small ? 7 : 12;
    for (let i = 0; i < count; i++) {
      const s = new T.Sprite(new T.SpriteMaterial({ map: smoke, color: fire ? 0xcfc8c0 : 0xdedad4, transparent: true, depthWrite: false }));
      s.userData = { e, n, y: y + (fire ? 0.8 : 0), t: i / count, k, size: fire ? 0.5 : 1 };
      puffs.push(s); group.add(s);
    }
  }
  const glow = new T.PointLight(0xff8a3c, 14, 14, 1.8);
  glow.position.set(marks.vatra[0], marks.vatra[2] + 0.7, -marks.vatra[1]);
  const flame = new T.Sprite(new T.SpriteMaterial({ map: smoke, color: 0xff9a3a, transparent: true, depthWrite: false, blending: T.AdditiveBlending }));
  flame.position.copy(glow.position).setY(marks.vatra[2] + 0.35);
  group.add(glow, flame);

  // Ptice nad liticom
  const wing = new T.BufferGeometry();
  wing.setAttribute('position', new T.Float32BufferAttribute([0, 0, 0.18, 0, 0, -0.18, 0.75, 0, -0.1, 0, 0, 0.18, -0.75, 0, -0.1, 0, 0, -0.18], 3));
  const birds = new T.Group(), birdMat = new T.MeshBasicMaterial({ color: 0x1b1a1a, side: T.DoubleSide });
  for (let i = 0; i < 9; i++) birds.add(new T.Mesh(wing.clone(), birdMat));
  group.add(birds);

  // Nebo i svjetlo
  const sky = skyDome(), sun = new T.DirectionalLight(), envScene = new T.Scene(), envSky = skyDome();
  envScene.add(envSky);
  const pmrem = new T.PMREMGenerator(renderer);
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(small ? 2048 : 4096);
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.12;
  sun.shadow.autoUpdate = false;
  group.add(sky, sun, sun.target, new T.HemisphereLight(0xdde6f2, 0x85775c, 0.95));
  const dir = new T.Vector3(), fog = new T.FogExp2(0xffffff, 0.00021);
  let env, focus = [[215, 0, 95], 330];

  function shade([c, r] = focus) {
    focus = [c, r];
    sun.target.position.set(c[0], c[1], -c[2]);
    sun.position.copy(sun.target.position).addScaledVector(dir, 900);
    Object.assign(sun.shadow.camera, { left: -r, right: r, top: r, bottom: -r, near: 100, far: 1900 });
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.needsUpdate = true;
  }

  function light(name, scene) {
    const l = LIGHT[name], az = l.az * T.MathUtils.DEG2RAD, el = l.el * T.MathUtils.DEG2RAD;
    dir.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
    for (const s of [sky, envSky]) {
      const u = s.material.uniforms;
      u.uTop.value.set(l.top); u.uMid.value.set(l.mid); u.uLow.value.set(l.low); u.uSun.value.set(l.sun); u.uDir.value.copy(dir);
    }
    sun.color.set(l.sun); sun.intensity = l.power;
    fog.color.set(l.fog);
    renderer.toneMappingExposure = l.exposure;
    env?.dispose();
    env = pmrem.fromScene(envScene, 0.02, 1, 20000);
    scene.environment = env.texture;
    scene.environmentIntensity = l.env;
    shade();
  }

  function animate(t) {
    sky.material.uniforms.uTime.value = t;
    sana.material.normalMap.offset.set(Math.sin(t * 0.1) * 0.05, -t * 0.09);
    for (const s of puffs) {
      const { e, n, y, k, size } = s.userData, u = (s.userData.t + t * 0.045) % 1;
      s.position.set(e + u * u * 15 * size + Math.sin(t * 0.5 + u * 7 + k) * u * 1.4, y + u * 17 * size, -n + u * 5 * size);
      s.scale.setScalar((0.8 + u * 7) * size);
      s.material.opacity = 0.42 * Math.min(1, u * 9) * (1 - u) ** 1.4;
    }
    const f = 1 + 0.22 * Math.sin(t * 13) + 0.14 * Math.sin(t * 23.7);
    glow.intensity = 14 * f; flame.scale.set(0.75 * f, 1.15 * f, 1);
    birds.children.forEach((b, i) => {
      const a = t * (0.13 + i * 0.006) + i * 0.9, r = 34 + i * 6, p = b.geometry.attributes.position;
      b.position.set(170 + Math.cos(a) * r, 26 + i * 3 + Math.sin(t * 0.4 + i) * 3, 62 + Math.sin(a) * r);
      b.rotation.y = -a;
      const flap = Math.sin(t * 7 + i * 2) * 0.3 * (Math.sin(t * 0.6 + i) > 0 ? 1 : 0.15);
      p.setY(2, flap); p.setY(4, flap); p.needsUpdate = true;
    });
  }
  animate(0);
  return { group, patch, ground, light, shade, animate, fog, model: gltf.scene };
}
