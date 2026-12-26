// Prizor iz 1530: teren, stijene, šuma, Sana, nebo i model iz Blendera.
// Porijeklo i pouzdanost svakog elementa: docs/REKONSTRUKCIJA-1530.md
import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { clusters, distanceToLine, pieces, thin, used, valley } from './geo.js';

const UV_SCALE = 256; // tools/build_1530_model.py dijeli UV istim brojem

const between = (d, at, cols, u, v, stride = 1, k = 0) => {
  const i = at * stride + k, j = (at + cols) * stride + k;
  return (d[i] * (1 - u) + d[i + stride] * u) * (1 - v) + (d[j] * (1 - u) + d[j + stride] * u) * v;
};

/** Visine oko tvrđave: gusta mreža od 3 m, a uz zidove i stijene fina. Ista interpolacija kao u Blender skripti. */
export class Patch {
  constructor(meta, buffer, fine = []) {
    this.meta = meta;
    this.fine = fine; // [{ west, north, cols, rows, step, data }]
    this.data = Float32Array.from(new Int16Array(buffer), (v) => v * meta.scale);
    this.east = meta.west + (meta.size - 1) * meta.step;
    this.south = meta.north - (meta.size - 1) * meta.step;
  }

  has(e, n) { return e >= this.meta.west && e <= this.east && n <= this.meta.north && n >= this.south; }

  y(e, n) {
    for (const q of this.fine) {
      const c = (e - q.west) / q.step, r = (q.north - n) / q.step;
      if (c >= 0 && r >= 0 && c < q.cols - 1 && r < q.rows - 1) return between(q.data, (r | 0) * q.cols + (c | 0), q.cols, c % 1, r % 1, 4, 1) / 100;
    }
    const { west, north, step, size } = this.meta, max = size - 1.001;
    const c = Math.min(max, Math.max(0, (e - west) / step)), r = Math.min(max, Math.max(0, (north - n) / step));
    return between(this.data, (r | 0) * size + (c | 0), size, c % 1, r % 1);
  }
}

export const hash = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
export function noise(x, y) {
  const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j;
  const u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return T.MathUtils.lerp(T.MathUtils.lerp(hash(i, j), hash(i + 1, j), u), T.MathUtils.lerp(hash(i, j + 1), hash(i + 1, j + 1), u), v);
}
const step = T.MathUtils.smoothstep;

function texture(loader, name, { repeat, color = true, aniso = 4, folder = '' } = {}) {
  const t = loader.load(`tex/${folder}${name}.webp`);
  t.wrapS = t.wrapT = T.RepeatWrapping;
  if (repeat) t.repeat.set(repeat, repeat);
  if (color) t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = aniso;
  return t;
}

/** Smjer i boja sunca birani su da se vidi reljef; nisu izračunati za 30. august. Isti uglovi su u SUNS u tools/build_1530_model.py. */
export const LIGHT = {
  jutro: { az: 128, el: 39, sun: 0xffe3bd, power: 3.6, top: 0x3f6fa8, mid: 0xa9c4d6, low: 0xe9e2cf, env: 0.8, fog: 0xc3d0d2, exposure: 0.95 },
  zalazak: { az: 296, el: 15, sun: 0xffa562, power: 3.9, top: 0x33507f, mid: 0xb9a3a0, low: 0xffc184, env: 1.0, fog: 0xd9b596, exposure: 0.98 },
};

/** Šum se čita iz gotove tabele: jedan uzorak umjesto četiri računanja sinusa. */
export const NOISE = `
  uniform sampler2D tNoise;
  float n2(vec2 p){ vec2 i = floor(p), f = p - i; return textureLod(tNoise, (i + f*f*(3.-2.*f) + .5) / 256., 0.).r; }`;

/** Sunce kao u Blenderu (SUNS u tools/build_1530_model.py): `uSun` je osvijetljenost, `uPhase` 0 jutro, 1 zalazak. */
export const baked = { uSun: { value: new T.Color() }, uPhase: { value: 0 }, tNoise: { value: null }, tSky: { value: null } };
/** Svjetlo izračunato u Blenderu: x je otvorenost prema nebu, y i z korijen sunca odbijenog od okoline ujutro i u zalazak. */
export const BAKED = (v) => `
  float bounce = mix(${v}.y * ${v}.y, ${v}.z * ${v}.z, uPhase);
  reflectedLight.indirectDiffuse *= ${v}.x;
  reflectedLight.indirectSpecular *= ${v}.x * ${v}.x;
  reflectedLight.indirectDiffuse += bounce * uSun * BRDF_Lambert(diffuseColor.rgb);`;

/**
 * Gruba površina vidi nebo potpuno zamućeno. Zato se ono jednom upiše u malu kocku i čita jednim uzorkom,
 * umjesto da se za svaku tačku na ekranu miješa iz četiri.
 */
export function softSky(s) {
  s.uniforms.tSky = baked.tSky;
  s.fragmentShader = s.fragmentShader.replace('#include <envmap_physical_pars_fragment>', `
    #ifdef USE_ENVMAP
    uniform samplerCube tSky;
    vec3 softSky(vec3 n){ return textureLod(tSky, inverseTransformDirection(n, viewMatrix), 0.).rgb * envMapIntensity; }
    vec3 getIBLIrradiance(const in vec3 normal){ return PI * softSky(normal); }
    vec3 getIBLRadiance(const in vec3 viewDir, const in vec3 normal, const in float roughness){ return softSky(normalize(mix(reflect(-viewDir, normal), normal, roughness * roughness))); }
    #endif`);
}

/** Slike koje grafika izračuna jednom, a materijali poslije samo čitaju. */
export function prepared(renderer) {
  const scene = new T.Scene(), eye = new T.Camera(), quad = new T.Mesh(new T.PlaneGeometry(2, 2));
  quad.frustumCulled = false; scene.add(quad);
  const table = new T.WebGLRenderTarget(256, 256, { wrapS: T.RepeatWrapping, wrapT: T.RepeatWrapping, minFilter: T.LinearFilter, format: T.RedFormat, depthBuffer: false });
  const random = new T.ShaderMaterial({ vertexShader: 'void main(){ gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: `void main(){
    vec2 p = floor(gl_FragCoord.xy); p -= 256. * step(128., p);
    gl_FragColor = vec4(fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453)); }` });
  const cube = new T.WebGLCubeRenderTarget(16, { type: T.HalfFloatType, minFilter: T.LinearFilter, depthBuffer: false }), camera = new T.CubeCamera(0.1, 10, cube), room = new T.Scene();
  const blur = new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, uniforms: { envMap: { value: null } },
    vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec3 vD; uniform sampler2D envMap;
      #include <common>
      #include <cube_uv_reflection_fragment>
      void main(){ gl_FragColor = vec4(textureCubeUV(envMap, normalize(vD), 1.).rgb, 1.); }` });
  room.add(new T.Mesh(new T.BoxGeometry(2, 2, 2), blur));
  baked.tNoise.value = table.texture; baked.tSky.value = cube.texture;
  return {
    noise() {
      const was = renderer.getRenderTarget();
      quad.material = random; renderer.setRenderTarget(table); renderer.render(scene, eye); renderer.setRenderTarget(was);
    },
    sky(env) { // iste mjere zapisa kao u WebGLProgram.js
      const h = env.height, mip = Math.log2(h) - 2;
      blur.defines = { ENVMAP_TYPE_CUBE_UV: 1, CUBEUV_TEXEL_WIDTH: 1 / (3 * Math.max(2 ** mip, 112)), CUBEUV_TEXEL_HEIGHT: 1 / h, CUBEUV_MAX_MIP: `${mip}.0` };
      blur.uniforms.envMap.value = env.texture; camera.update(renderer, room);
    },
  };
}

export const toSun = ({ az, el }) => {
  const a = az * T.MathUtils.DEG2RAD, h = el * T.MathUtils.DEG2RAD;
  return new T.Vector3(Math.sin(a) * Math.cos(h), Math.sin(h), -Math.cos(a) * Math.cos(h));
};

/** Izmaglica je gušća u dolini i svjetlija prema suncu. Negativna gustina znači zalazak: tako se smjer sunca prenosi bez novih uniformi. */
function valleyFog() {
  // Vatra u logoru obasjava krug od 14 m; izvan njega se njeno svjetlo ne računa.
  T.ShaderChunk.lights_fragment_begin = T.ShaderChunk.lights_fragment_begin.replace(/RE_Direct\(/, 'if ( directLight.visible ) RE_Direct(');
  const v = (d) => `vec3(${d.toArray().map((x) => x.toFixed(4))})`;
  T.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\n varying float vFogDepth; varying vec3 vFogRay;\n#endif';
  T.ShaderChunk.fog_vertex = '#ifdef USE_FOG\n vFogDepth = -mvPosition.z; vFogRay = mvPosition.xyz * mat3(viewMatrix);\n#endif';
  T.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
    uniform vec3 fogColor; varying float vFogDepth; varying vec3 vFogRay;
    #ifdef FOG_EXP2
      uniform float fogDensity;
    #else
      uniform float fogNear, fogFar;
    #endif
  #endif`;
  T.ShaderChunk.fog_fragment = `#ifdef USE_FOG
    #ifdef FOG_EXP2
      float fogWay = length(vFogRay), fogLow = clamp((-40. - (cameraPosition.y + vFogRay.y * .5)) / 140., 0., 1.);
      float fogFactor = 1. - exp(-pow(abs(fogDensity) * fogWay * (1. + 1.1 * fogLow), 1.35));
      float fogSun = pow(max(dot(vFogRay / fogWay, fogDensity > 0. ? ${v(toSun(LIGHT.jutro))} : ${v(toSun(LIGHT.zalazak))}), 0.), 7.);
      gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor * (1. + fogSun * (fogDensity > 0. ? vec3(.55, .42, .2) : vec3(.75, .38, .08))), fogFactor);
    #else
      gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor, smoothstep(fogNear, fogFar, vFogDepth));
    #endif
  #endif`;
}

/** Trava, zemlja, stijena i šumsko tlo miješaju se po maski i nagibu. Bez maske i granica (`crag`) to je sama stijena, za modele iz Blendera. */
function groundMaterial(tex, { forest = null, mask = null, bounds = new T.Vector4(0, 0, 1, 1), small, crag = false }) {
  const m = new T.MeshStandardMaterial({ roughness: 0.96, metalness: 0, vertexColors: crag, side: crag ? T.DoubleSide : T.FrontSide });
  m.defines = { ...m.defines, ...(small && { LAKO: 1 }), ...(crag && { LITICA: 1 }) }; // na telefonu manje uzoraka teksture: teren izdaleka ispuni cijeli ekran
  m.onBeforeCompile = (s) => {
    softSky(s);
    Object.assign(s.uniforms, baked, {
      tGrass: { value: tex.grass }, tEarth: { value: tex.earth }, tRock: { value: tex.rock }, tRockN: { value: tex.rockN }, tGrassN: { value: tex.grassN },
      tForest: { value: forest }, tMask: { value: mask }, uBounds: { value: bounds }, uMask: { value: mask ? 1 : 0 },
    });
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
        #ifndef LITICA
        attribute float hollow; attribute vec3 lit;
        #endif
        varying float vHollow; varying vec3 vW, vWN, vLit;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vW = (modelMatrix * vec4(position, 1.)).xyz; vWN = mat3(modelMatrix) * normal;
        #ifdef LITICA
        vHollow = color.a; vLit = color.rgb;
        #else
        vHollow = hollow; vLit = lit;
        #endif`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vW, vWN, vLit; varying float vHollow;
        uniform sampler2D tGrass, tEarth, tRock, tForest, tMask, tRockN, tGrassN; uniform vec4 uBounds; uniform float uMask, uPhase; uniform vec3 uSun;
        ${NOISE}
        float gBump, gRock, gFar; vec3 gN, gTilt;`)
      .replace('#include <color_fragment>', '')
      .replace('#include <map_fragment>', `
        vec2 p = vec2(vW.x, -vW.z), uv = (p - uBounds.xy) / uBounds.zw;
        vec3 N = normalize(vWN), flat3 = normalize(cross(dFdx(vW), dFdy(vW))); if (!gl_FrontFacing) N = -N;
        if (dot(flat3, N) < 0.) flat3 = -flat3;
        gN = N; gTilt = vec3(0.);
        float far = smoothstep(120., 800., length(vViewPosition)); gFar = far;
        float wob = (n2(p / 3.) - .5) * .35 + (n2(p / .7) - .5) * .2, slope = 1. - N.y;
        #ifdef LITICA
        vec4 k = vec4(0.);
        float r = 1.;
        #else
        vec4 k = uMask > .5 ? texture2D(tMask, uv) : vec4(0.);
        float r = max(smoothstep(.35, .7, k.g + wob), smoothstep(.27, .4, slope + wob * .25));
        #endif
        r *= 1. - smoothstep(.84, .95, N.y + wob * .3) * .62;
        gRock = r;
        N = gN = normalize(mix(N, flat3, .42 * r * (1. - far))); // lomljene plohe ostaju oštre
        // Tri mjerila, svako drukčije okrenuto, da se slika trave ne ponavlja u redovima.
        vec3 grass = texture2D(tGrass, p / 8.).rgb, wide = texture2D(tGrass, mat2(.8, .6, -.6, .8) * p / 37.).rgb;
        float patchy = n2(p / 71.) * .5 + n2(p / 23.) * .3 + n2(p / 7.) * .2;
        grass = mix(mix(grass, wide, .4), vec3(.142, .128, .064) * (.7 + .6 * patchy), far * .8);
        float dry = n2(p / 58. + 4.) * .55 + n2(p / 17.) * .45;
        grass *= mix(vec3(.86, .86, .60), vec3(1.62, 1.30, .86), dry) * (.78 + .44 * patchy);
        vec3 earth = texture2D(tEarth, p / 4.).rgb, rock = vec3(.4);
        earth = mix(vec3(dot(earth, vec3(.34))), earth, .6);
        vec3 q = vW / 6.4, qx = dFdx(q), qy = dFdy(q);
        if (r > .01) {
          vec3 b = pow(abs(N), vec3(5.)); b /= b.x + b.y + b.z;
          rock = vec3(0.); vec3 t;
          if (b.x > .03) {
            rock += b.x * textureGrad(tRock, q.zy, qx.zy, qy.zy).rgb;
            #ifndef LAKO
            t = textureGrad(tRockN, q.zy, qx.zy, qy.zy).xyz * 2. - 1.; gTilt += b.x * vec3(0., t.y, t.x);
            #endif
          }
          if (b.z > .03) {
            rock += b.z * textureGrad(tRock, q.xy, qx.xy, qy.xy).rgb;
            #ifndef LAKO
            t = textureGrad(tRockN, q.xy, qx.xy, qy.xy).xyz * 2. - 1.; gTilt += b.z * vec3(t.x, t.y, 0.);
            #endif
          }
          if (b.y > .03) {
            rock += b.y * textureGrad(tRock, q.xz, qx.xz, qy.xz).rgb;
            #ifndef LAKO
            t = textureGrad(tRockN, q.xz, qx.xz, qy.xz).xyz * 2. - 1.; gTilt += b.y * vec3(t.x, 0., t.y);
            #endif
          }
          vec3 rock2 = textureGrad(tRock, vec2(q.x - q.z * .7, q.y + (q.x + q.z) * .25) * .15 + .37, vec2(qx.x - qx.z * .7, qx.y) * .15, vec2(qy.x - qy.z * .7, qy.y) * .15).rgb;
          float stain = n2(vec2(p.x * .35 + p.y * .21, vW.y * .05)) * .6 + n2(p / 19. + vW.y * .05) * .4;
          rock = mix(rock, rock2, .2 + .4 * far) * (.62 + .7 * rock2.g) * mix(vec3(.70, .72, .72), vec3(1.10, 1.05, .97), stain);
          rock *= mix(1.16, .42, smoothstep(.42, .95, vHollow));
          float moss = smoothstep(.5, .85, N.y + (n2(p / 1.7) - .5) * .7) * smoothstep(.45, .7, n2(p / 7. + 3.));
          rock = mix(rock, vec3(.105, .12, .045) * (.6 + rock.g), moss * .6);
        }
        #ifdef LITICA
        vec3 c = mix(grass, rock, r);
        #else
        float f = texture2D(tForest, uv).r;
        vec3 floorC = mix(earth * vec3(.52, .55, .4), grass * .5, n2(p / 6.));
        float canopy = mix(n2(p / 9.) * .6 + n2(p / 4.) * .4, n2(p / 83.) * .6 + n2(p / 29.) * .4, far);
        vec3 leaves = mix(vec3(.020, .036, .016), vec3(.066, .088, .034), canopy);
        vec3 c = mix(grass, mix(floorC, leaves, max(far, 1. - uMask)), smoothstep(.3, .6, f));
        c = mix(c, earth * vec3(1.16, 1.0, .74), clamp(k.b * (.5 + wob) , 0., 1.));
        c = mix(c, rock, r);
        float way = smoothstep(.3, .75, k.r + wob * .6);
        c = mix(c, earth * vec3(1.16, 1.13, 1.06), way * (.75 + .25 * n2(p / .9)));
        gRock *= 1. - way;
        #endif
        diffuseColor.rgb = c;
        gBump = dot(c, vec3(.33)) * (1. - far) * (1. - .8 * (1. - abs(2. * r - 1.)));`)
      .replace('#include <normal_fragment_maps>', `
        #ifndef LAKO
        vec3 tg = texture2D(tGrassN, p / 9.).xyz * 2. - 1.;
        gTilt = mix(vec3(tg.x, 0., -tg.y) * .9, gTilt * 1.05, gRock) * (1. - gFar * .75);
        normal = normalize((viewMatrix * vec4(gN + gTilt, 0.)).xyz);
        #else
        vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition);
        vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx);
        float det = dot(dpx, r1);
        vec3 gr = sign(det) * (dFdx(gBump) * r1 + dFdy(gBump) * r2);
        normal = normalize(abs(det) * normal - gr * .35);
        #endif`)
      .replace('#include <aomap_fragment>', BAKED('vLit') + 'reflectedLight.directSpecular *= .35;');
  };
  return m;
}

/** Ista mreža bez tačaka koje poslije razrjeđivanja niko ne koristi; telefonu to čuva memoriju. */
function packed(g) {
  const names = Object.keys(g.attributes), { index, arrays } = used(g.index.array, names.map((n) => ({ array: g.attributes[n].array, size: g.attributes[n].itemSize }))), out = new T.BufferGeometry();
  names.forEach((n, i) => out.setAttribute(n, new T.BufferAttribute(arrays[i], g.attributes[n].itemSize, g.attributes[n].normalized)));
  return out.setIndex(new T.BufferAttribute(index, 1));
}

export function gridGeometry(size, span, x0, z0, height) {
  const g = new T.PlaneGeometry(span, span, size - 1, size - 1).rotateX(-Math.PI / 2);
  g.translate(x0 + span / 2, 0, z0 + span / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, height(p.getX(i), -p.getZ(i), i));
  g.computeVertexNormals();
  g.deleteAttribute('uv');
  g.setAttribute('hollow', new T.BufferAttribute(new Uint8Array(p.count).fill(128), 1, true));
  g.setAttribute('lit', new T.BufferAttribute(new Uint8Array(p.count * 4).map((_, i) => (i % 4 ? 0 : 237)), 4, true)); // kao rub fine mreže
  return g;
}

/** Sitni reljef stijene oko tvrđave i Ljubice i njegovo svjetlo; zapis opisuju tools/build_1530_terrain.py i build_1530_model.py. */
export function insetGeometry({ west, north, cols, rows, step, data: d }, light) {
  const g = new T.PlaneGeometry(1, 1, cols - 1, rows - 1), p = g.attributes.position, hollow = new Uint8Array(p.count), lit = new Uint8Array(p.count * 4);
  for (let i = 0; i < p.count; i++) {
    p.setXYZ(i, west + (i % cols) * step + d[i * 4] / 100, d[i * 4 + 1] / 100, -north + ((i / cols) | 0) * step - d[i * 4 + 2] / 100);
    hollow[i] = (d[i * 4 + 3] * 255) / 1000;
    lit.set([light[i * 3], light[i * 3 + 1], light[i * 3 + 2]], i * 4);
  }
  g.computeVertexNormals();
  g.deleteAttribute('uv');
  g.setAttribute('hollow', new T.BufferAttribute(hollow, 1, true));
  g.setAttribute('lit', new T.BufferAttribute(lit, 4, true));
  return g;
}

/** Polja grube mreže koja pokriva sitna. */
export function punch(meta, insets) {
  return (c, r) => {
    const e = meta.west + (c + 0.5) * meta.step, s = meta.north - (r + 0.5) * meta.step;
    return insets.some((q) => e > q.west && e < q.west + (q.cols - 1) * q.step && s < q.north && s > q.north - (q.rows - 1) * q.step);
  };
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
    for (let i = 0; i < 780; i++) {
      const a = rand() * 6.28, r = Math.sqrt(rand()) * (92 + 28 * Math.sin(a * 5 + 1));
      blob(128 + Math.cos(a) * r, 128 + Math.sin(a) * r, 4 + rand() * 5, 2 + rand() * 2.6, rand() * 3, 17 + (i / 780) * 20 + rand() * 12, 76);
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
    for (let i = 0; i < 150; i++) {
      const x = 14 + rand() * 228, h = 70 + rand() * 176, b = (rand() - 0.5) * 90, hue = 54 + rand() * 34, l = 26 + rand() * 24;
      const fade = g.createLinearGradient(0, 256, 0, 256 - h);
      fade.addColorStop(0, `hsl(${hue} 26% ${l * 0.45}%)`); fade.addColorStop(1, `hsl(${hue} 34% ${l}%)`);
      g.strokeStyle = fade;
      g.lineWidth = 1.6 + rand() * 1.8;
      g.beginPath(); g.moveTo(x, 256); g.quadraticCurveTo(x, 256 - h * 0.6, x + b, 256 - h); g.stroke();
    }
  }
  const t = new T.CanvasTexture(c);
  t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/** Skup kartica s normalama od sredine krošnje, da svjetlo pada kao na puni volumen. */
function cards(list, centre, plain = false) {
  const pos = [], nor = [], uv = [], col = [], idx = [];
  const deep = Math.max(...list.map(({ o, v }) => o.clone().add(v).distanceTo(centre)));
  for (const { o, u, v, n } of list) {
    const at = pos.length / 3;
    for (const [a, b] of [[-1, 0], [1, 0], [1, 1], [-1, 1]]) {
      const p = o.clone().addScaledVector(u, a).addScaledVector(v, b);
      pos.push(...p);
      nor.push(...(n || p.clone().sub(centre).normalize()));
      uv.push((a + 1) / 2, b);
      const lightness = plain ? 1 : 0.42 + 0.38 * Math.min(1, p.distanceTo(centre) / deep) + 0.32 * T.MathUtils.clamp(p.y, 0, 1); // dno i unutrašnjost krošnje su u sjeni
      col.push(lightness, lightness, lightness);
    }
    idx.push(at, at + 1, at + 2, at, at + 2, at + 3);
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new T.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  g.setAttribute('color', new T.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  return g;
}

const V = (x, y, z) => new T.Vector3(x, y, z);

function foliage(map, alphaTest = 0.45) {
  const m = new T.MeshStandardMaterial({ map, alphaTest, side: T.DoubleSide, roughness: 1, vertexColors: true });
  m.onBeforeCompile = (s) => {
    softSky(s);
    s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>',
      T.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0') + `
      diffuseColor.rgb *= mix(.24, 1., smoothstep(-.25, .45, dot(normal, normalize(vViewPosition)))); // osunčana druga strana krošnje se odavde ne vidi`)
      .replace('#include <aomap_fragment>', 'reflectedLight.directSpecular = vec3(0.);'); // lišće nema odsjaj; kad je sunce iza njega, sjalo je narandžasto
  };
  return m;
}

/** Krošnje od kartica. Izdaleka je dovoljno manje kartica, a svaka je veća. */
function crowns(count, tiers, around) {
  const leaf = [], fir = [], grow = Math.sqrt(30 / count) * 0.94, spread = 6 / around;
  for (let i = 0; i < count; i++) { // bukva, visina 1
    const a = i * 2.4, h = (i + 0.5) / count, r = 0.27 * Math.sin(Math.PI * Math.min(1, h * 0.86 + 0.12)) * (1.1 - grow * 0.1);
    const o = V(Math.cos(a) * r, 0.3 + h * 0.56, Math.sin(a) * r), s = (0.15 + hash(i, 3) * 0.06) * grow;
    const u = V(-Math.sin(a), (hash(i, 1) - 0.5) * 0.8, Math.cos(a)).normalize().multiplyScalar(s);
    const v = V(-Math.cos(a) * 0.45, 0.8, -Math.sin(a) * 0.45).normalize().multiplyScalar(s * 2);
    leaf.push({ o: o.addScaledVector(v, -0.5), u, v });
  }
  for (let t = 0; t < tiers; t++) { // smrča
    const y = 0.16 + (t * 0.84) / tiers, r = 0.24 * (1 - t / (tiers * 1.075));
    for (let k = 0; k < around; k++) {
      const a = (k + (t % 2) / 2) * ((Math.PI * 2) / around) + hash(t, k) * 0.3, d = V(Math.cos(a), 0, Math.sin(a));
      fir.push({ o: V(0, y + 0.1, 0), u: V(-d.z, 0, d.x).multiplyScalar(r * 0.62 * spread), v: d.clone().multiplyScalar(r).add(V(0, -0.1 * (8 / tiers) - r * 0.12, 0)), n: d.clone().add(V(0, 0.9, 0)).normalize() });
    }
  }
  return { leaf: cards(leaf, V(0, 0.5, 0)), fir: cards(fir, V(0, 0.3, 0)) };
}

function treeKinds() {
  const quad = [0, 1].map((k) => ({ o: V(0, 0, 0), u: k ? V(0, 0, 0.42) : V(0.42, 0, 0), v: V(0, 1, 0) }));
  const tuft = [0, 1, 2].map((k) => ({ o: V(0, -0.05, 0), u: V(Math.cos(k * 1.05), 0, Math.sin(k * 1.05)).multiplyScalar(0.5), v: V(0, 1, 0), n: V(0, 1, 0) }));
  const trunk = new T.CylinderGeometry(0.012, 0.024, 0.55, 6, 1, true).translate(0, 0.2, 0);
  return { ...crowns(30, 8, 6), away: crowns(14, 6, 4), quad: cards(quad, V(0, 0.2, 0)), tuft: cards(tuft, V(0, 0, 0), true), trunk };
}

/** Drveće i trava u grupama po mjestu: grupa iza kamere se ne crta. */
function scatter(points, geometry, material, tint, { limit = 300, order = 2 } = {}) {
  const o = new T.Object3D(), c = new T.Color();
  return clusters(Float32Array.from(points.flatMap(([e, n]) => [e, 0, n])), limit).map((list) => {
    const mesh = new T.InstancedMesh(geometry, material, list.length);
    list.forEach((p, i) => {
      const [e, n, y, w, h, a] = points[p];
      o.position.set(e, y, -n); o.rotation.y = a; o.scale.set(w, h, w); o.updateMatrix();
      mesh.setMatrixAt(i, o.matrix);
      if (tint) mesh.setColorAt(i, tint(c, hash(e, n), hash(n, e)));
    });
    mesh.renderOrder = order;
    return mesh;
  });
}

const inTwo = (meshes, away, distance) => meshes.map((m) => { m.userData.detail = { full: m.geometry, away, distance }; return m; });

/** Velika mreža u dijelovima koji dijele iste tačke; crtaju se samo oni u kadru. */
export function divide(geometry, limit = 9000) {
  const p = geometry.attributes.position;
  if (!geometry.index || geometry.index.count / 3 <= limit) return [geometry];
  let xyz = p.array;
  if (p.isInterleavedBufferAttribute || p.normalized) { // model iz Blendera ima sažete koordinate
    xyz = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) { xyz[i * 3] = p.getX(i); xyz[i * 3 + 1] = p.getY(i); xyz[i * 3 + 2] = p.getZ(i); }
  }
  return pieces(geometry.index.array, xyz, limit).map(({ index, low, high }) => {
    const g = new T.BufferGeometry();
    for (const [name, a] of Object.entries(geometry.attributes)) g.setAttribute(name, a);
    g.setIndex(new T.BufferAttribute(p.count > 65535 ? index : new Uint16Array(index), 1));
    g.boundingBox = new T.Box3(new T.Vector3(...low), new T.Vector3(...high));
    g.boundingSphere = g.boundingBox.getBoundingSphere(new T.Sphere());
    return g;
  });
}

// ---------- nebo ----------

function skyDome() {
  const m = new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, fog: false,
    uniforms: { uTop: { value: new T.Color() }, uMid: { value: new T.Color() }, uLow: { value: new T.Color() }, uSun: { value: new T.Color() }, uDir: { value: new T.Vector3() }, uTime: { value: 0 }, tNoise: baked.tNoise },
    vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec3 vD; uniform vec3 uTop, uMid, uLow, uSun, uDir; uniform float uTime;
      ${NOISE}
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
  mesh.renderOrder = 9; // zadnje: računa se samo gdje se nebo stvarno vidi
  return mesh;
}

/** Sana cijelom dolinom: [istok, sjever, nivo, polovina širine] na svakih 25 m. Voda ide malo pod obalu, pa rub crta samo tlo. */
function water(sana) {
  const curve = new T.CatmullRomCurve3(sana.map(([e, n, y]) => V(e, y, -n)), false, 'centripetal'), last = sana.length - 1, N = last * 3, pos = [], uv = [], idx = [];
  const up = V(0, 1, 0), p = V(), s = V(), before = V();
  let way = 0;
  for (let i = 0; i <= N; i++) {
    const t = i / 3, a = Math.min(last - 1, t | 0), W = T.MathUtils.lerp(sana[a][3], sana[a + 1][3], t - a) + 9;
    curve.getPoint(i / N, p); curve.getTangent(i / N, s).cross(up).normalize();
    if (i) way += p.distanceTo(before);
    before.copy(p);
    for (const k of [-1, 1]) { pos.push(p.x + s.x * k * W, p.y, p.z + s.z * k * W); uv.push((k * W) / 9, way / 9); }
    if (i) { const a = i * 2; idx.push(a - 2, a - 1, a, a - 1, a + 1, a); }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  const S = 128, d = new Uint8Array(S * S * 4), waves = Array.from({ length: 22 }, (_, i) => [Math.round((hash(i, 1) - 0.5) * 16), Math.round((hash(i, 2) - 0.5) * 16) || 1, hash(i, 3) * 6.28]);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    let dx = 0, dy = 0;
    for (const [a, b, f] of waves) { const c = Math.cos(((a * x + b * y) / S) * 2 * Math.PI + f) / Math.hypot(a, b); dx += a * c; dy += b * c; }
    d.set([128 + dx * 14, 128 + dy * 14, 240, 255], (y * S + x) * 4);
  }
  const nm = new T.DataTexture(d, S, S);
  nm.wrapS = nm.wrapT = T.RepeatWrapping;
  nm.magFilter = T.LinearFilter; nm.minFilter = T.LinearMipmapLinearFilter; nm.generateMipmaps = true;
  nm.needsUpdate = true;
  const m = new T.MeshStandardMaterial({ color: 0x2c4a33, roughness: 0.1, metalness: 0, normalMap: nm, normalScale: new T.Vector2(0.3, 0.3), transparent: true, opacity: 0.95, side: T.DoubleSide });
  m.onBeforeCompile = (s) => { // Nisko nad vodom ogleda se druga obala, a ne nebo.
    s.uniforms.uSun = baked.uSun;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uSun;').replace('#include <aomap_fragment>', `
      vec3 eye = normalize(vViewPosition), mirror = inverseTransformDirection(reflect(-eye, normal), viewMatrix);
      float open = smoothstep(.03, .34, mirror.y);
      reflectedLight.indirectSpecular *= open;
      reflectedLight.indirectSpecular += (1. - open) * pow(1. - saturate(dot(eye, normal)), 3.) * vec3(.010, .017, .013) * uSun;`);
  };
  const mesh = new T.Mesh(g, m);
  mesh.receiveShadow = true;
  return mesh;
}

export function smokeTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 2, 32, 32, 31);
  r.addColorStop(0, 'rgba(255,255,255,.55)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  return new T.CanvasTexture(c);
}

// ---------- materijali modela ----------
/** Zid nije svuda jednake boje: pjege, kišni tragovi i svjetlo iz Blendera. `wear` je koliko se to vidi. */
function weathered(m, wear) {
  m.onBeforeCompile = (s) => {
    if (m.roughness > 0.9) softSky(s);
    Object.assign(s.uniforms, baked, { uWear: { value: wear } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = (modelMatrix * vec4(position, 1.)).xyz;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vW; uniform vec3 uSun; uniform float uPhase, uWear;${NOISE}`)
      .replace('#include <color_fragment>', `
        float along = vW.x * .9 - vW.z * .8;
        float spots = n2(vec2(along * .28, vW.y * .33)) * .6 + n2(vec2(along * 1.3, vW.y * 1.1)) * .4;
        float rain = n2(vec2(along * 2.1, vW.y * .13)) * .65 + n2(vec2(along * .7 + 9., vW.y * .06)) * .35;
        vec3 tone = mix(vec3(.66, .66, .64), vec3(1.16, 1.12, 1.04), spots * .55 + rain * .45);
        diffuseColor.rgb *= vColor.a * mix(vec3(1.), tone, uWear);`)
      .replace('#include <aomap_fragment>', BAKED('vColor'));
  };
  return m;
}

export function modelMaterials(loader, small, tex) {
  const loaded = {}; // isti malter koristi dvanaest materijala; u memoriji smije biti jednom
  const shared = (name, options) => (loaded[name] ??= texture(loader, name, options)), folder = small ? 'lako/' : '';
  const both = { side: T.DoubleSide };
  const make = (name, map, color, extra = {}, wear = 0.3) => {
    const m = new T.MeshStandardMaterial({ color, roughness: 0.93, vertexColors: true, ...extra });
    if (map) {
      m.map = shared(map, { repeat: UV_SCALE, aniso: small ? 4 : 8, folder });
      if (map !== 'zemlja') m.normalMap = shared(map + '_n', { repeat: UV_SCALE, color: false, aniso: small ? 1 : 4, folder });
      m.normalScale.setScalar(map === 'kamen' || map === 'bedem' ? 1.1 : /platno/.test(name) ? 0.2 : 0.9);
    }
    return [name, weathered(m, wear)];
  };
  // Brvna i slama imaju svoj snimak samo na računaru; telefon ih boji preko dasaka.
  const wood = (name, map, color, phone, wear) => (small ? make(name, 'daske', phone, both, wear) : make(name, map, color, both, wear));
  return Object.fromEntries([
    make('kamen', 'kamen', 0xffffff, both, 0.9), make('bedem', 'bedem', 0xffffff, both, 1), make('simla', 'simla', 0xf4f1ea, both, 0.7), make('crijep', 'crijep', 0xc9b4a4, both, 0.9), make('zemlja', 'zemlja', 0x9a8468, both), make('tesan', 'malter', 0xc3bba9, both, 0.8), make('malter', 'malter', 0xffffff, both, 0.4),
    make('sindra', 'sindra', 0xfff8ee, both, 0.6), make('daske', 'daske', 0xe2ddd0, both), wood('greda', 'brvno', 0xcfc3b4, 0xc4b19c, 0.3), make('vrata', 'daske', 0x9a7c5e, both),
    wood('brvno', 'brvno', 0xd6d2ca, 0xb3a996, 0.6), wood('brvno2', 'brvno', 0xb4a796, 0x9b8264, 0.5), wood('celo', 'brvno', 0xe2cfb4, 0xc0a47e, 0.3), make('glina', 'zemlja', 0xa98a66, both), make('lonac', 'zemlja', 0x8c6650, both, 0.2), wood('slama', 'slama', 0xf2ead8, 0xd9c48f, 0.6),
    make('zar', null, 0x3a1206, { emissive: 0xff5a14, emissiveIntensity: 1.6 }),
    make('sjena', null, 0x2a231c, both), make('mrak', null, 0x0b0908, both), make('gvozdje', null, 0x33312f, { metalness: 0.6, roughness: 0.55 }),
    make('platno', 'malter', 0xfff6e0), make('platno2', 'malter', 0xc0a070), make('platnoin', 'malter', 0x9c8c70),
    make('zlato', null, 0xb98f3e, { metalness: 0.75, roughness: 0.34 }), make('crvena', null, 0x8c2a20), make('zelena', null, 0x46592f), make('plava', null, 0x344a68),
    make('hlace', null, 0x6d2620), make('carape', null, 0xb3a283), make('prsluk', null, 0x7c5a26), make('kosulja', null, 0xe6dcc6), make('cipele', null, 0x2c2019),
    make('koza', null, 0xb98264), make('brada', null, 0x4a3220), make('kapa', null, 0x2b2422), make('pero', null, 0xe9e0cc), make('pojas', null, 0x3f2c1d),
    make('konj', null, 0x5b3a22), make('konj2', null, 0x8b8078), make('griva', null, 0x1d1612),
    ['litica', groundMaterial(tex, { small, crag: true })],
  ]);
}

/** Dva paketa: računar dobija punu mrežu i teksture, telefon isti grad u lakšoj verziji (nastavak „-lako“). */
export async function loadDetail(insets, small) {
  const end = small ? '-lako' : '';
  const read = async (url) => { const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`); return r.arrayBuffer(); };
  return Promise.all(insets.map(async (q) => {
    const [data, light] = await Promise.all([read(`data/stijena-${q.name}${end}.bin`), read(`data/svjetlo-${q.name}${end}.bin`)]);
    const size = small ? { cols: (q.cols + 1) / 2, rows: (q.rows + 1) / 2, step: q.step * 2 } : {};
    return { ...q, ...size, data: new Int16Array(data), light: new Uint8Array(light) };
  }));
}

export async function buildScene1530({ grid, patchMeta, patchBuffer, marks, renderer, small }) {
  valleyFog();
  const [fine, { sana }] = await Promise.all([loadDetail(patchMeta.insets, small), fetch('data/daljina1530.json').then((r) => r.json())]), patch = new Patch(patchMeta, patchBuffer, fine), far = valley(grid, sana, { ...patchMeta, east: patch.east, south: patch.south });
  const loader = new T.TextureLoader(), group = new T.Group();
  const ground = (e, n) => (patch.has(e, n) ? patch.y(e, n) : far.y(e, n));
  const river = patchMeta.river, near = river.map(([e, n]) => [e, n]);
  const fort = [[-30, 5], [10, 1], [40, -28], [72, -50], [110, -60], [150, -72], [188, -78]];
  const open = [[[60, 200], [98, 104], [160, 128], [180, 176]], [[416, 232], [318, 150], [204, 88], [136, 6]], [[-108, 122], [-30, 60]]];
  const density = (e, n) => {
    const range = Math.hypot(e - 150, n - 60), near3 = range < 900, wild = 0.12 * step(range, 600, 1000); // dalje od grada nije krčeno
    let d = step(noise(e / 130 + 7, n / 130 + 3) * 0.65 + noise(e / 42, n / 42) * 0.35, 0.3 - wild, 0.52 - wild) * step(far.shore(e, n), 9, 26);
    if (!near3) return d;
    d *= step(distanceToLine([e, n], fort), 75, 150);
    d *= step(distanceToLine([e, n], near), 34, 70);
    d *= step(distanceToLine([e, n], [[-104, 118], [-128, 136]]), 20, 60);
    for (const l of open) d *= step(distanceToLine([e, n], l), 38, 85);
    return d * step(Math.hypot(e - 470, n - 296), 45, 80);
  };

  const folder = small ? 'lako/' : '', tex = {
    grass: texture(loader, 'trava', { aniso: small ? 2 : 8, folder }), earth: texture(loader, 'zemlja', { aniso: small ? 1 : 4, folder }), rock: texture(loader, 'stijena', { aniso: small ? 2 : 4, folder }),
    ...(!small && { rockN: texture(loader, 'stijena_n', { color: false }), grassN: texture(loader, 'trava_n', { color: false }) }),
  };
  const mask = await loader.loadAsync('data/mask1530.png');
  mask.colorSpace = T.NoColorSpace;
  mask.flipY = false;
  const pspan = (patchMeta.size - 1) * patchMeta.step, half = grid.meta.half;
  // Redovi idu od sjevera ka jugu; zato je visina u granicama negativna.
  const forestP = dataTexture(151, (u, v) => density(patchMeta.west + u * pspan, patchMeta.north - v * pspan));
  const forestC = dataTexture(301, (u, v) => density(-half + u * 2 * half, half - v * 2 * half));

  const nearGround = groundMaterial(tex, { forest: forestP, mask, bounds: new T.Vector4(patchMeta.west, patchMeta.north, pspan, -pspan), small });
  for (const geometry of [thin(gridGeometry(patchMeta.size, pspan, patchMeta.west, -patchMeta.north, (e, n, i) => patch.data[i]), patchMeta.size, patchMeta.size, 0.12, { hole: punch(patchMeta, fine) }),
    ...fine.map((q) => thin(insetGeometry(q, q.light), q.cols, q.rows, 0.04))]) {
    for (const part of divide(geometry)) {
      const mesh = new T.Mesh(part, nearGround);
      mesh.receiveShadow = mesh.castShadow = true;
      mesh.renderOrder = 1;
      group.add(mesh);
    }
  }
  // Gruba mreža se spušta ispod fine tek jedno polje unutar ruba, inače uz rub ostane pukotina.
  const cell = far.meta.step, inside = (e, n, d) => e > patchMeta.west + d && e < patch.east - d && n < patchMeta.north - d && n > patch.south + d;
  const coarse = divide(packed(thin(gridGeometry(far.meta.size, 2 * half, -half, -half, (e, n, i) => far.data[i] - (inside(e, n, cell) ? 70 : inside(e, n, 0) ? 1.5 : 0)), far.meta.size, far.meta.size, 3, { bend: 0.2, most: 8, fine: (c, r) => far.shore(c * cell - half, half - r * cell) < 22 })));
  const farGround = groundMaterial(tex, { forest: forestC, bounds: new T.Vector4(-half, half, 2 * half, -2 * half), small });
  for (const part of coarse) {
    const mesh = new T.Mesh(part, farGround);
    mesh.renderOrder = 3;
    group.add(mesh);
  }

  // Brda iza ruba podataka: samo silueta u izmaglici, da horizont ne bude odsječen.
  const rim = new T.Mesh(new T.CylinderGeometry(6500, 4100, 1, 96, 1, true), new T.MeshStandardMaterial({ color: 0x55643f, roughness: 1, side: T.DoubleSide }));
  const rp = rim.geometry.attributes.position;
  for (let i = 0; i < rp.count; i++) {
    const a = Math.atan2(rp.getZ(i), rp.getX(i));
    rp.setY(i, i < rp.count / 2 ? 120 + 190 * noise(Math.cos(a) * 4 + 9, Math.sin(a) * 4 + 9) + 60 * noise(Math.cos(a) * 14 + 40, Math.sin(a) * 14 + 40) : -160);
  }
  rim.geometry.computeVertexNormals();
  rim.renderOrder = 4;
  group.add(rim);

  const stream = water(sana);
  group.add(stream);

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
  for (let i = 0; i < (small ? 1100 : 3000); i++) { // žbunje na raskrčenoj padini
    const e = -200 + hash(i, 11) * 640, n = -170 + hash(i, 12) * 560, s = 0.7 + hash(i, 13) ** 2 * 2.8;
    if (distanceToLine([e, n], near) < 19 || distanceToLine([e, n], fort) < 17 || Math.hypot(e - 466, n - 296) < 22) continue;
    if (distanceToLine([e, n], [[416, 232], [318, 150], [236, 146], [204, 88], [165, 48], [150, 10], [130, -34]]) < 14 || (e > 82 && e < 196 && n > 92 && n < 206) || noise(e / 30, n / 30) < 0.42) continue;
    bushes.push([e, n, ground(e, n) - s * 0.42, s * 1.5, s * 1.35, i]);
  }
  for (let i = 0; i < (small ? 2600 : 11000); i++) { // trava oko logora
    const a = i * 2.39996, r = 2.2 + 44 * Math.pow(i / (small ? 2600 : 11000), 0.62), e = 470 + Math.cos(a) * r, n = 298 + Math.sin(a) * r;
    const worn = Math.hypot(e - 474.9, n - 293.5) < 3.4 || Math.hypot(e - 471.8, n - 299) < 1 || Math.hypot(e - 462.6, n - 296.8) < 1.6 || noise(e / 2.2, n / 2.2) < 0.34;
    if (worn || distanceToLine([e, n], near) < 17) continue;
    const s = 0.2 + hash(i, 4) ** 2 * 0.42;
    tufts.push([e, n, ground(e, n), s * 1.25, s * (0.7 + hash(i, 5) * 0.6), i]);
  }
  for (let i = 0; i < (small ? 700 : 2600); i++) { // trava uz bedeme i u dvorištu
    const e = -45 + hash(i, 21) * 245, n = -95 + hash(i, 22) * 135;
    if (distanceToLine([e, n], fort) > 32 || noise(e / 4, n / 4) < 0.45 || Math.abs(ground(e + 2, n) - ground(e - 2, n)) + Math.abs(ground(e, n + 2) - ground(e, n - 2)) > 1.7) continue;
    const s = 0.25 + hash(i, 23) * 0.4;
    tufts.push([e, n, ground(e, n), s * 1.5, s, i]);
  }
  const leafMat = foliage(leafTexture('list')), firMat = foliage(leafTexture('grana'));
  const green = (c, a, b) => c.setHSL(0.13 + a * 0.07, 0.24 + b * 0.12, 0.30 + b * 0.16);
  const dark = (c, a, b) => c.setHSL(0.17 + a * 0.06, 0.14, 0.42 + b * 0.18);
  const trunkMat = new T.MeshStandardMaterial({ color: 0x4b3b2b, roughness: 1 });
  const trees = [...inTwo(scatter(leafy, kinds.leaf, leafMat, green), kinds.away.leaf, 170), ...inTwo(scatter(firs, kinds.fir, firMat, dark), kinds.away.fir, 170), ...scatter([...leafy, ...firs], kinds.trunk, trunkMat),
    ...inTwo(scatter(bushes, kinds.leaf, leafMat, green), kinds.away.leaf, 60)];
  for (const m of trees) m.castShadow = m.receiveShadow = true;
  const farAway = { limit: 1500, order: 5 };
  group.add(...trees, ...scatter(farLeaf, kinds.quad, foliage(leafTexture('krosnja'), 0.4), green, farAway), ...scatter(farFir, kinds.quad, foliage(leafTexture('jela'), 0.4), dark, farAway));
  const grass = scatter(tufts, kinds.tuft, foliage(leafTexture('trava'), 0.35), (c, a, b) => c.setRGB(1.75 + a * 0.35, 1.2 + b * 0.25, 0.6), { limit: 1500 });
  for (const m of grass) m.receiveShadow = true;
  group.add(...grass);

  // Model iz Blendera
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`data/kljuc1530${small ? '-lako' : ''}.glb`);
  const mats = modelMaterials(loader, small, tex), missing = new Set(), large = [];
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const m = mats[o.material.name];
    if (m) o.material = m; else missing.add(o.material.name);
    o.castShadow = o.receiveShadow = true;
    large.push(o);
  });
  for (const o of large) {
    const [first, ...rest] = divide(o.geometry);
    o.geometry = first;
    for (const part of rest) { const copy = o.clone(false); copy.geometry = part; o.parent.add(copy); }
  }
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
  const pmrem = new T.PMREMGenerator(renderer), ready = prepared(renderer);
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
    const l = LIGHT[name];
    dir.copy(toSun(l));
    for (const s of [sky, envSky]) {
      const u = s.material.uniforms;
      u.uTop.value.set(l.top); u.uMid.value.set(l.mid); u.uLow.value.set(l.low); u.uSun.value.set(l.sun); u.uDir.value.copy(dir);
    }
    sun.color.set(l.sun); sun.intensity = l.power;
    baked.uSun.value.copy(sun.color).multiplyScalar(l.power); baked.uPhase.value = name === 'jutro' ? 0 : 1;
    fog.color.set(l.fog); fog.density = Math.abs(fog.density) * (name === 'jutro' ? 1 : -1);
    renderer.toneMappingExposure = l.exposure;
    env?.dispose();
    ready.noise();
    env = pmrem.fromScene(envScene, 0.02, 1, 20000);
    ready.sky(env);
    scene.environment = env.texture;
    scene.environmentIntensity = l.env;
    shade();
  }

  /** Daleko drveće ima manje, a većih kartica. Razmak od 8 % sprečava da se na granici stalno mijenja. */
  const changing = trees.filter((m) => m.userData.detail);
  function detail(camera) {
    for (const m of changing) {
      if (!m.boundingSphere) m.computeBoundingSphere();
      const { full, away, distance } = m.userData.detail, { center, radius } = m.boundingSphere;
      m.geometry = camera.position.distanceTo(center) - radius > distance * (m.geometry === away ? 0.92 : 1) ? away : full;
    }
  }

  function animate(t) {
    sky.material.uniforms.uTime.value = t;
    stream.material.normalMap.offset.set(Math.sin(t * 0.1) * 0.05, -t * 0.09);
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
  return { group, patch, ground, light, shade, animate, detail, fog, model: gltf.scene };
}
