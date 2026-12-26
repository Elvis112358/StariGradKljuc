// Prizor 1530. za računar: snimljeni materijali, cijeli tok Sane, planine, šuma, trava i logor.
// Tvrđava, podgrađe i Ljubica su isti model kao u scene1530.js; telefon i dalje koristi scene1530.js.
// Porijeklo i pouzdanost: docs/REKONSTRUKCIJA-1530.md
import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { clusters, distanceToLine, thin } from './geo.js';
import { BAKED, LIGHT, NOISE, Patch, baked, divide, gridGeometry, hash, insetGeometry, loadDetail, modelMaterials, noise, prepared, punch, smokeTexture, softSky, toSun } from './scene1530.js';

const { smoothstep: step, lerp, clamp } = T.MathUtils;
const V = (x, y, z) => new T.Vector3(x, y, z);
const TEX = 'tex/svijet/';

/** Boje i jačina svjetla uz snimljeno nebo. `turn` je mjesto sunca na snimku. */
const DAY = {
  jutro: { sky: 'nebo-jutro', turn: 0.5968, gain: 0.62, seen: 0.27, sun: 0xffdfb4, power: 5.6, env: 0.80, haze: [0.50, 0.60, 0.72], warm: [0.75, 0.55, 0.30], exposure: 1.0 },
  zalazak: { sky: 'nebo-zalazak', turn: 0.6119, gain: 0.55, seen: 0.36, sun: 0xffa25a, power: 5.9, env: 0.80, haze: [0.52, 0.50, 0.54], warm: [1.15, 0.55, 0.16], exposure: 1.05 },
};

/** Zajedničko svim materijalima ovog prizora. */
const world = { tCover: { value: null }, tShade: { value: null }, uTime: { value: 0 }, uSunDir: { value: V(0, 1, 0) }, uTilt: { value: 0 }, uDug: { value: new T.Vector4(0, 0, 1, 0) }, uDugSize: { value: V(0, 0, 0) } };

// ---------- vazduh i ton ----------
function air() {
  const C = T.ShaderChunk;
  C.lights_fragment_begin = C.lights_fragment_begin.replace(/RE_Direct\(/, 'if ( directLight.visible ) RE_Direct(') // vatra obasjava samo krug oko sebe
    .replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight );\n#ifdef DALEKO\n directLight.color *= farSun;\n#endif');
  C.fog_pars_vertex = '#ifdef USE_FOG\n varying float vFogDepth; varying vec3 vFogRay;\n#endif';
  C.fog_vertex = '#ifdef USE_FOG\n vFogDepth = -mvPosition.z; vFogRay = mvPosition.xyz * mat3(viewMatrix);\n#endif';
  C.fog_pars_fragment = `#ifdef USE_FOG
    uniform vec3 fogColor; varying float vFogDepth; varying vec3 vFogRay;
    #ifdef FOG_EXP2
      uniform float fogDensity;
    #else
      uniform float fogNear, fogFar;
    #endif
  #endif`;
  const v = (a) => `vec3(${[...a].map((x) => x.toFixed(4))})`, one = (n) => v(toSun(LIGHT[n]));
  // Plava se svjetlost u vazduhu rasipa više od crvene, pa daleka brda plave, a prema suncu se izmaglica zagrije.
  C.fog_fragment = `#ifdef USE_FOG
    #ifdef FOG_EXP2
      float fgWay = length(vFogRay), fgDay = step(0., fogDensity); vec3 fgRay = vFogRay / fgWay;
      float fgLow = clamp((-60. - (cameraPosition.y + vFogRay.y * .5)) / 130., 0., 1.);
      vec3 fgGone = exp(-pow(vec3(fgWay * abs(fogDensity) * (1. + mix(.9, 1.7, fgDay) * fgLow)), vec3(1.12)) * vec3(.80, 1., 1.30));
      float fgSun = max(dot(fgRay, mix(${one('zalazak')}, ${one('jutro')}, fgDay)), 0.);
      vec3 fgGlow = mix(${v(DAY.zalazak.warm)}, ${v(DAY.jutro.warm)}, fgDay) * (pow(fgSun, 5.) * .55 + pow(fgSun, 32.) * .5);
      gl_FragColor.rgb = gl_FragColor.rgb * fgGone + (fogColor + fgGlow) * (1. - fgGone);
    #else
      gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor, smoothstep(fogNear, fogFar, vFogDepth));
    #endif
  #endif`;
  // AgX čuva boju u jakom svjetlu, kao film; malo kontrasta i boje vraća se poslije.
  C.tonemapping_pars_fragment = C.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', `vec3 CustomToneMapping( vec3 color ) {
    color = pow(max(AgXToneMapping(color), 0.), vec3(1.22)) * 1.16;
    return max(mix(vec3(dot(color, vec3(.2126, .7152, .0722))), color, 1.12), 0.);
  }`);
}

/** Izvan karte sjena vrijedi sunce izračunato unaprijed za cijelu dolinu (tools/build_1530_daljina.py). */
const FARSUN = `
  uniform sampler2D tShade; uniform float uPhase;
  vec3 shade(vec2 p){ vec3 s = texture2D(tShade, p / 6000. + .5).rgb; return vec3(mix(s.r, s.g, uPhase), s.b, 0.); }
  float unseen(){
    #if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
      vec3 c = vDirectionalShadowCoord[0].xyz / vDirectionalShadowCoord[0].w; vec2 b = min(c.xy, 1. - c.xy);
      return 1. - smoothstep(.0, .02, min(b.x, b.y));
    #else
      return 1.;
    #endif
  }`;

/** Prolaz kapije iskopan u padini (public/film/unutra.js): tu nema tla ni trave dok posjetilac hoda. */
const DUG = `uniform vec4 uDug; uniform vec3 uDugSize;
  bool dug(vec2 w){ vec2 q = w - uDug.xy; float u = dot(q, uDug.zw), v = dot(q, vec2(-uDug.w, uDug.z)); return abs(v) < uDugSize.x && u > -uDugSize.y && u < uDugSize.z; }
  bool dugNear(vec2 w){ vec2 q = w - uDug.xy; return uDugSize.x > 0. && abs(dot(q, vec2(-uDug.w, uDug.z))) < uDugSize.x + .7 && dot(q, uDug.zw) > -1. && dot(q, uDug.zw) < uDugSize.z + 1.2; }`;

// ---------- slike ----------
async function pixels(url, size) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const im = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const w = size || im.width, h = size || im.height, g = new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true });
  g.drawImage(im, 0, 0, w, h);
  im.close();
  return { data: g.getImageData(0, 0, w, h).data, width: w, height: h };
}

function finish(t, srgb, aniso, mips = true) {
  t.wrapS = t.wrapT = T.RepeatWrapping;
  t.magFilter = T.LinearFilter; t.minFilter = mips ? T.LinearMipmapLinearFilter : T.LinearFilter; t.generateMipmaps = mips;
  t.anisotropy = aniso; t.unpackAlignment = 1;
  if (srgb) t.colorSpace = T.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

const LAYER = { trava: 0, livada: 1, put: 2, stijena: 3, lom: 4, sljunak: 5, listinac: 6, kamenjar: 7, lisce: 8, cetina: 9 };
/** Svi slojevi tla u dvije teksture: boja s visinom i normala. */
async function layers() {
  const names = ['trava', 'livada', 'put', 'stijena', 'lom', 'sljunak', 'listinac', 'kamenjar', 'krosnje-lisce', 'krosnje-cetina'], S = 1024, n = S * S;
  const col = new Uint8Array(n * 4 * names.length), nor = new Uint8Array(n * 2 * names.length);
  await Promise.all(names.map(async (name, k) => {
    const [a, b] = await Promise.all([pixels(`${TEX}${name}.webp`, S), pixels(`${TEX}${name}_n.webp`, S)]), o = k * n;
    // Slika ide od gornjeg reda, a tekstura od donjeg.
    for (let y = 0; y < S; y++) for (let x = 0, i = (S - 1 - y) * S * 4, j = o + y * S; x < S; x++, i += 4, j++) {
      col[j * 4] = a.data[i]; col[j * 4 + 1] = a.data[i + 1]; col[j * 4 + 2] = a.data[i + 2]; col[j * 4 + 3] = b.data[i + 2];
      nor[j * 2] = b.data[i]; nor[j * 2 + 1] = b.data[i + 1];
    }
  }));
  const A = new T.DataArrayTexture(col, S, S, names.length), B = new T.DataArrayTexture(nor, S, S, names.length);
  B.format = T.RGFormat;
  return { col: finish(A, true, 6), nor: finish(B, false, 4) };
}

/** Atlas slika drveća iz osam uglova i s dvije visine; prozirnost je u posebnoj slici, da je sažimanje ne ošteti. */
async function atlas(name) {
  const [c, a, n] = await Promise.all(['', '_a', '_n'].map((e) => pixels(`${TEX}${name}${e}.webp`)));
  for (let i = 0; i < a.data.length; i += 4) c.data[i + 3] = a.data[i];
  const make = (p, srgb) => { const t = finish(new T.DataTexture(p.data, p.width, p.height), srgb, 2); t.wrapS = t.wrapT = T.ClampToEdgeWrapping; return t; };
  return { col: make(c, true), nor: make(n, false) };
}

async function picture(url, srgb = false, mips = true, aniso = 4) {
  const p = await pixels(url);
  return finish(new T.DataTexture(p.data, p.width, p.height), srgb, aniso, mips);
}

// ---------- tlo ----------
/** Trava, put, šljunak, listinac, krečnjak i daleke krošnje miješaju se po maski, nagibu, vodi i pokrovu. `kind`: blizu, dolina, planine ili litica. */
function soil(tex, { mask = null, bounds = new T.Vector4(0, 0, 1, 1), kind = 'blizu', worn = null }) {
  const crag = kind === 'litica';
  const m = new T.MeshStandardMaterial({ roughness: 1, metalness: 0, vertexColors: crag, side: crag ? T.DoubleSide : T.FrontSide });
  m.defines = { ...m.defines, [kind.toUpperCase()]: 1, ...(!crag && { DALEKO: 1 }) };
  m.onBeforeCompile = (s) => {
    softSky(s);
    Object.assign(s.uniforms, baked, world, { tCol: { value: tex.col }, tNor: { value: tex.nor }, tMask: { value: mask }, uBounds: { value: bounds }, ...(worn && { tWorn: { value: worn.map }, uWorn: { value: worn.box } }) });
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
        precision highp sampler2DArray;
        varying vec3 vW, vWN, vLit; varying float vHollow;
        uniform sampler2DArray tCol, tNor; uniform sampler2D tMask, tCover; uniform vec4 uBounds; uniform vec3 uSun;
        #ifdef BLIZU
        uniform sampler2D tWorn; uniform vec4 uWorn;
        #endif
        ${DUG}
        ${NOISE}
        vec3 gN, gTilt, gLit; float gWet, farSun, gAll; vec3 gC;
        // Sloj odozgo: udio raste s visinom same površine, pa trava viri između kamenja a ne preko njega.
        void put(float id, float w, float size, float bump, vec2 p, vec2 dx, vec2 dy){
          if (w < .015) return;
          vec4 c = textureGrad(tCol, vec3(p / size, id), dx / size, dy / size);
          w *= .06 + c.a * c.a * 1.4; w = w * w * 6. + w;
          vec2 t = textureGrad(tNor, vec3(p / size, id), dx / size, dy / size).xy * 2. - 1.;
          gC += c.rgb * w; gTilt += vec3(t.x, 0., -t.y) * bump * w; gAll += w;
        }
        vec4 cliff(float id, vec3 q, vec3 qx, vec3 qy, vec3 b, inout vec3 tilt){
          vec4 c = vec4(0.); vec2 t;
          if (b.x > .04) { c += b.x * textureGrad(tCol, vec3(q.zy, id), qx.zy, qy.zy); t = textureGrad(tNor, vec3(q.zy, id), qx.zy, qy.zy).xy * 2. - 1.; tilt += b.x * vec3(0., t.y, t.x); }
          if (b.z > .04) { c += b.z * textureGrad(tCol, vec3(q.xy, id), qx.xy, qy.xy); t = textureGrad(tNor, vec3(q.xy, id), qx.xy, qy.xy).xy * 2. - 1.; tilt += b.z * vec3(t.x, t.y, 0.); }
          if (b.y > .04) { c += b.y * textureGrad(tCol, vec3(q.xz, id), qx.xz, qy.xz); t = textureGrad(tNor, vec3(q.xz, id), qx.xz, qy.xz).xy * 2. - 1.; tilt += b.y * vec3(t.x, 0., t.y); }
          return c;
        }`)
      .replace('#include <lights_pars_begin>', '#include <lights_pars_begin>')
      .replace('void main() {', `${FARSUN}\nvoid main() {`)
      .replace('#include <color_fragment>', '')
      .replace('#include <map_fragment>', `
        #if defined(BLIZU) || defined(LITICA)
        if (dug(vW.xz)) discard;
        #endif
        vec2 p = vec2(vW.x, -vW.z), px = dFdx(p), py = dFdy(p);
        vec3 N = normalize(vWN), flat3 = normalize(cross(dFdx(vW), dFdy(vW))); if (!gl_FrontFacing) N = -N;
        if (dot(flat3, N) < 0.) flat3 = -flat3;
        float away = length(vViewPosition), far = smoothstep(60., 700., away);
        gTilt = vec3(0.); gC = vec3(0.); gAll = 0.; gWet = 0.;
        float n1 = n2(p / 71.), n3 = n2(p / 17.), n4 = n2(p / 5.3), n5 = n2(p / 1.3);
        float wob = (n4 - .5) * .3 + (n5 - .5) * .25, slope = 1. - N.y;
        vec4 k = vec4(0.); vec4 cover = vec4(0.);
        #ifdef BLIZU
          k = texture2D(tMask, (p - uBounds.xy) / uBounds.zw);
        #endif
        #if defined(BLIZU) || defined(DOLINA)
          cover = texture2D(tCover, p / 6000. + .5); // R šuma, G četinari, B njive, A udaljenost od vode u 64 m
        #endif
        #ifdef PLANINE
          float high = smoothstep(500., 1050., vW.y + (n2(p / 900.) - .5) * 500.);
          cover = vec4(smoothstep(.34, .5, n2(p / 1900. + 3.) * .55 + n2(p / 520.) * .45 + slope * .9) * (1. - high * .8), smoothstep(150., 600., vW.y + 300. * n2(p / 700.)), 0., 1.);
        #endif
        #ifdef LITICA
          float r = 1.;
        #else
          float r = max(smoothstep(.35, .7, k.g + wob), smoothstep(.27, .40, slope + wob * .22));
          #ifndef BLIZU
            r = smoothstep(.36, .52, slope + wob * .2);
          #endif
        #endif
        r *= 1. - smoothstep(.84, .95, N.y + wob * .3) * .7;
        N = gN = normalize(mix(N, flat3, .38 * r * (1. - far)));
        float bank = cover.a * 64., wood = smoothstep(.35, .62, cover.r + wob * .4);
        float wayTo = smoothstep(.3, .72, k.r + wob * .7);
        #ifdef BLIZU
          vec2 wq = (p - uWorn.xy) / uWorn.zw;
          if (wq.x > 0. && wq.y > 0. && wq.x < 1. && wq.y < 1.) wayTo = max(wayTo, smoothstep(.2, .7, texture2D(tWorn, wq).r + wob * .5));
        #endif
        #ifdef LITICA
          wood = 0.; bank = 64.;
        #endif
        #if defined(PLANINE)
          float beyond = 1.;
        #else
          float beyond = smoothstep(1350., 1750., length(p - vec2(190., 110.)));
        #endif
        float soilW = 1. - r;
        // Suhe i vlažne pruge, da livada ne bude jednobojan tepih
        float dry = n1 * .5 + n3 * .3 + n2(p / 240.) * .35;
        vec3 lawn = mix(vec3(1.08, .94, .56), vec3(1.74, 1.36, .76), smoothstep(.22, .80, dry)) * (.78 + .34 * n4);
        if (soilW > .01) {
          float open = soilW * (1. - wayTo);
          float gravel = (1. - smoothstep(1.5, 5.5, bank + wob * 9.)) * open * (1. - smoothstep(.03, .085, slope)), field = open - gravel;
          float wooded = wood * field; field -= wooded;
          float stony = smoothstep(.12, .30, slope + (n3 - .5) * .26) * smoothstep(.45, .7, n4 * .6 + n1 * .4) * field * .45;
          float bare = max(clamp(k.b * (.55 + wob), 0., 1.), (1. - smoothstep(1., 5., bank + wob * 12.)) * .8) * field; field -= stony + bare * .8;
          vec2 p2 = mat2(.8, .6, -.6, .8) * p, x2 = mat2(.8, .6, -.6, .8) * px, y2 = mat2(.8, .6, -.6, .8) * py;
          put(0., field * (1. - far * .8) * (.35 + n3), 2.3, .9, p, px, py);
          put(1., field * (.25 + far * .5 + .5 * n1), 11., .8, p, px, py);
          put(1., field * (.15 + far), 37., .5, p2, x2, y2);
          // Visoka trava raste u busenima: vrhovi su zlatni, a između je sjena. Oblik daju same fotografije livade, jer im je razlika svijetlog i tamnog pojačana; krupni busen se vidi tek izdaleka.
          float dot1 = max(length(px), length(py)), tuft = (n5 - .5) * mix(.25, .75, smoothstep(.03, .18, dot1)) * (1. - smoothstep(.35, 1.2, dot1));
          float bright = clamp(dot(gC, vec3(.2126, .7152, .0722)) / max(gAll, 1e-4) / .128, .25, 2.6); tuft += (bright - 1.) * 1.05;
          lawn *= mix(vec3(.60, .63, .65), vec3(1.42, 1.29, 1.00), clamp(tuft + .5, 0., 1.)) * mix(1., bright, .45);
          gC *= lawn; gC = mix(vec3(dot(gC, vec3(.3, .6, .1))), gC, .82) * .92;
          put(7., stony, 9., 1., p, px, py);
          vec3 grown = gC; put(2., soilW * wayTo + bare, 3.1, 1., p, px, py); gC = grown + (gC - grown) * vec3(.96, 1.03, .92);
          put(5., gravel, 2.6, 1.1, p, px, py);
          float near = wooded * (1. - beyond);
          put(6., near * .55, 3.2, 1., p, px, py);
          vec3 before = gC; put(0., near * (.35 + .5 * n3), 2.9, .9, p2, x2, y2); gC = before + (gC - before) * vec3(.55, .72, .60); // podrast
          if (wooded * beyond > .01) { // krošnje odozgo, tamo gdje se drveće više ne crta pojedinačno
            float c = wooded * beyond, fir = smoothstep(.35, .65, cover.g + wob * .6);
            put(8., c * (1. - fir) * .6, 62., 1.6, p, px, py); put(8., c * (1. - fir) * .6, 151., 1.3, p2, x2, y2);
            put(9., c * fir * .6, 55., 1.6, p, px, py); put(9., c * fir * .6, 139., 1.3, p2, x2, y2);
          }
          gC /= max(gAll, 1e-4); gTilt /= max(gAll, 1e-4);
          gC *= mix(vec3(1.), mix(vec3(.82, .92, .80), vec3(1.25, 1.16, .92), n2(p / 330.) * .6 + n1 * .4), wooded * beyond);
          gC *= 1. - .55 * near * (1. - far * .4); // ispod krošnji je mračno
          gWet = (1. - smoothstep(2.2, 4.6, bank + wob * 3.)) * soilW; gC *= 1. - .55 * gWet;
          gC *= mix(1., mix(1.12, .62, smoothstep(.42, .9, vHollow)), .8);
        }
        if (r > .01) {
          vec3 b = pow(abs(N), vec3(6.)); b /= b.x + b.y + b.z;
          vec3 q = vW / 7.3 + vec3(0., (n1 - .5) * .15, 0.), qx = dFdx(vW) / 7.3, qy = dFdy(vW) / 7.3, tilt = vec3(0.), t2 = vec3(0.);
          vec4 a = cliff(3., q, qx, qy, b, tilt), c = cliff(4., q.zyx * .27 + .31, qx.zyx * .27, qy.zyx * .27, b.zyx, t2);
          float deep = smoothstep(.42, .95, vHollow);
          vec3 rock = a.rgb * (.55 + .9 * c.a) * mix(vec3(1.), c.rgb * 3.1, .55);
          // Krečnjak: sive kišne pruge, okerasti prelomi i lišajevi na osunčanim policama
          float streak = n2(vec2(p.x * .55 + p.y * .43, vW.y * .045)) * .6 + n2(vec2(p.x * 1.9 - p.y * 1.6, vW.y * .12)) * .4;
          rock *= mix(vec3(.60, .63, .66), vec3(1.12, 1.07, .99), smoothstep(.2, .75, streak));
          rock = mix(rock, rock * vec3(1.22, 1.0, .70), smoothstep(.62, .85, n2(vec2(p.x * .13 - p.y * .1, vW.y * .16)) * .7 + n4 * .3) * .7) * vec3(.60, .58, .56);
          rock *= mix(1.22, .30, deep);
          float ledge = smoothstep(.45, .85, N.y + (n5 - .5) * .7 + (a.a - .5) * .3) * smoothstep(.40, .68, n4 * .5 + n3 * .5);
          rock = mix(rock, vec3(.085, .098, .034) * (.5 + 1.2 * a.a), ledge * .75);
          rock = mix(rock, vec3(.22, .21, .12) * (.4 + a.a), smoothstep(.70, .82, n5 * .6 + a.a * .4) * .25);
          gC = mix(gC, rock, r); gTilt = mix(gTilt, (tilt * 1.25 + t2 * .8), r);
        }
        diffuseColor.rgb = gC;
        gLit = vLit;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(1., .38, gWet);')
      .replace('#include <normal_fragment_maps>', `
        normal = normalize((viewMatrix * vec4(normalize(gN + gTilt * (1. - far * .55)), 0.)).xyz);
        #ifdef DALEKO
          vec3 sv = vec3(1., 1., 0.);
          #ifndef PLANINE
            sv = shade(p); float un = unseen();
            farSun = mix(1., sv.x, un); gLit.x *= mix(1., sv.y, un);
          #else
            farSun = 1.;
          #endif
        #endif`)
      .replace('#include <aomap_fragment>', BAKED('gLit') + 'reflectedLight.directSpecular *= .25 + gWet;');
  };
  return m;
}

// ---------- sjene i nebo u vlastitim materijalima ----------
const LIT = {
  vertex: `
    #include <common>
    #include <fog_pars_vertex>
    #include <shadowmap_pars_vertex>
`,
  shadow: `
    vec3 transformedNormal = normalMatrix * vec3(0., 1., 0.); vec4 worldPosition = vec4(world, 1.);
    #include <shadowmap_vertex>`,
  fragment: `
    #include <common>
    #include <packing>
    #include <fog_pars_fragment>
    #include <bsdfs>
    #include <lights_pars_begin>
    #include <shadowmap_pars_fragment>
    #include <shadowmask_pars_fragment>
    uniform samplerCube tSky; uniform vec3 uSun, uSunDir; uniform float envGain;
    vec3 ambient(vec3 n){ return textureLod(tSky, n, 0.).rgb * envGain; }
    ${FARSUN}`,
};
const envGain = { value: 1 };
const own = (extra) => ({ ...T.UniformsUtils.merge([T.UniformsLib.lights, T.UniformsLib.fog]), ...baked, ...world, envGain, ...extra });

// ---------- drveće ----------
const FACE = `
  attribute vec4 aAt, aVar; attribute vec2 corner;
  uniform vec4 uKind[6]; uniform float uRows, uTime;
  varying vec4 vUv; varying vec3 vRight, vUp, vBack, vAt; varying vec4 vPass;
  // aAt: mjesto i visina; aVar: vrsta, okret, ton, širina
  vec3 card(vec3 eyeDir){
    vec4 k = uKind[int(aVar.x + .5)]; float s = aAt.w / k.x, wide = s * aVar.w;
    vec3 back = normalize(eyeDir);
    float turn = atan(-back.z, back.x) - aVar.y, a = turn / 6.2831853 * 8., i = floor(a), f = smoothstep(.25, .75, a - i);
    vec2 flat2 = normalize(back.xz + 1e-5); vRight = vec3(flat2.y, 0., -flat2.x); vBack = back; vUp = cross(back, vRight);
    float el = step(.40 + fract(aVar.y * 7.3) * .12, back.y), row = aVar.x * 2. + el;
    vec2 q = corner * .5 + .5;
    vUv = vec4((mod(i, 8.) + q.x) / 8., (row + 1. - q.y) / uRows, (mod(i + 1., 8.) + q.x) / 8., f);
    float co = cos(aVar.y), si = sin(aVar.y); vec2 off = vec2(k.z * co - k.w * si, k.z * si + k.w * co) * wide;
    vec3 mid = aAt.xyz + vec3(off.x, k.x * .5 * s, -off.y);
    float sway = sin(uTime * 1.3 + aAt.x * .05 + aAt.z * .07) * .012 + sin(uTime * 2.7 + aAt.x) * .005;
    return mid + (vRight * (corner.x + sway * q.y * q.y * 2.) * wide + vUp * corner.y * s) * k.y * .5;
  }`;

function treeMaterials(tex, kinds, rows) {
  const uKind = { value: Array.from({ length: 6 }, (_, i) => { const k = kinds[i] || kinds[0]; return new T.Vector4(k.h, k.size, k.cx, k.cy); }) };
  const uniforms = own({ uKind, uRows: { value: rows }, tLeaf: { value: tex.col }, tLeafN: { value: tex.nor } });
  const pick = `uniform sampler2D tLeaf, tLeafN; varying vec4 vUv;
    float cover(float a){ vec2 d = fwidth(vUv.xy) * vec2(textureSize(tLeaf, 0)); return a * (1. + max(0., log2(max(d.x, d.y))) * .28); }`;
  const main = new T.ShaderMaterial({ uniforms, lights: true, fog: true, side: T.DoubleSide, alphaToCoverage: true, defines: { DALEKO: 1 },
    vertexShader: `${LIT.vertex}\n${FACE}\n${DUG}
      void main(){
        vec3 world = card(cameraPosition - (aAt.xyz + vec3(0., aAt.w * .5, 0.))); vAt = world; vPass = vec4(aVar.z, corner, aAt.w);
        vec4 mvPosition = viewMatrix * vec4(world, 1.); gl_Position = dugNear(aAt.xz) ? vec4(2., 2., 2., 1.) : projectionMatrix * mvPosition;
        ${LIT.shadow}
        #include <fog_vertex>
      }`,
    fragmentShader: `${LIT.fragment}\n${pick} varying vec3 vRight, vUp, vBack, vAt; varying vec4 vPass;
      void main(){
        vec4 a = texture2D(tLeaf, vUv.xy), b = texture2D(tLeaf, vUv.zy), c = mix(a, b, vUv.w);
        float al = cover(c.a); al = (al - .42) / max(fwidth(al), .12) + .5; if (al < .05) discard;
        vec3 n3 = mix(texture2D(tLeafN, vUv.xy).xyz, texture2D(tLeafN, vUv.zy).xyz, vUv.w);
        vec2 t = n3.xy * 2. - 1., ball = vPass.yz * vec2(1.1, .8) + vec2(0., .15);
        t = t * .62 + ball * .62; vec3 n = normalize(vRight * t.x + vUp * t.y + vBack * sqrt(max(.08, 1. - dot(t, t))));
        float up = vPass.z * .5 + .5, ao = pow(n3.z, 1.9) * mix(.28, 1.05, smoothstep(.1, .85, up));
        vec3 lig = uSunDir, view = normalize(cameraPosition - vAt);
        vec2 at = vec2(vAt.x, -vAt.z); vec3 sv = shade(at); float un = unseen();
        float sun = mix(getShadowMask(), sv.x, un);
        float day = max(0., dot(n, lig) * .82 + .18), through = pow(max(0., dot(-view, lig)), 3.) * .55 + .12;
        vec3 tone = mix(vec3(.52, .62, .50), vec3(1.02, .88, .58), vPass.x * vPass.x);
        vec3 leaf = mix(vec3(dot(c.rgb, vec3(.3, .6, .1))), c.rgb, .86) * tone, col = leaf * uSun * RECIPROCAL_PI * sun * (day * (.18 + .82 * ao) + through * ao * vec3(1.0, 1.12, .45));
        col += leaf * (ambient(normalize(n + vec3(0., .35, 0.))) * ao + vec3(.018, .022, .008) * uSun * .5 * sun) * mix(.7, 1.15, sv.y);
        gl_FragColor = vec4(col, clamp(al, 0., 1.));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        #include <fog_fragment>
      }` });
  const depth = new T.ShaderMaterial({ uniforms, side: T.DoubleSide,
    vertexShader: `#include <common>\n${FACE} uniform vec3 uSunDir; void main(){ vec3 w = card(uSunDir) - uSunDir * aAt.w * .16; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); }`,
    fragmentShader: `#include <common>\n#include <packing>\n${pick} void main(){ if (texture2D(tLeaf, vUv.xy).a < .4) discard; gl_FragColor = packDepthToRGBA(gl_FragCoord.z); }` });
  return { main, depth };
}

/** Drveće u grupama po mjestu; svako je slika okrenuta prema kameri, a svjetlo se računa po normalama lišća. */
function plant(list, mats, limit, shadows) {
  const corner = new T.BufferAttribute(new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), 2);
  return clusters(Float32Array.from(list.flatMap(([x, y, z]) => [x, y, z])), limit).map((ids) => {
    const g = new T.InstancedBufferGeometry(), at = new Float32Array(ids.length * 4), vary = new Float32Array(ids.length * 4), box = new T.Box3(), p = V();
    ids.forEach((id, i) => { const q = list[id]; at.set(q.slice(0, 4), i * 4); vary.set(q.slice(4, 8), i * 4); box.expandByPoint(p.set(q[0], q[1], q[2])); box.expandByPoint(p.setY(q[1] + q[3])); });
    g.setAttribute('position', new T.BufferAttribute(new Float32Array(12), 3));
    g.setAttribute('corner', corner); g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('aAt', new T.InstancedBufferAttribute(at, 4)); g.setAttribute('aVar', new T.InstancedBufferAttribute(vary, 4));
    g.instanceCount = ids.length;
    g.boundingBox = box.expandByScalar(4); g.boundingSphere = box.getBoundingSphere(new T.Sphere());
    const mesh = new T.Mesh(g, mats.main);
    mesh.customDepthMaterial = mats.depth;
    mesh.castShadow = shadows; mesh.receiveShadow = true;
    return mesh;
  });
}

// ---------- trava ----------
/** Busen od savijenih vlati. `seg` je broj pregiba. */
function sod(blades, seg, width, spread) {
  const pos = [], side = [], idx = [];
  for (let b = 0; b < blades; b++) {
    const a = b * 2.39996, r = spread * Math.sqrt((b + 0.5) / blades), x = Math.cos(a) * r, z = Math.sin(a) * r;
    const lean = 0.18 + hash(b, 2) * 0.55, dir = a + (hash(b, 3) - 0.5) * 2.2, h = 0.45 + hash(b, 4) * 0.55, face = hash(b, 5) * 6.28, at = pos.length / 3;
    for (let i = 0; i <= seg; i++) {
      const t = i / seg, w = width * (1 - t ** 1.6) * (0.7 + 0.6 * hash(b, 6)), bend = lean * t * t * h;
      for (const k of i === seg ? [0] : [-1, 1]) {
        pos.push(x + Math.cos(dir) * bend + Math.cos(face) * w * k, h * t * (1 - lean * 0.25 * t), z + Math.sin(dir) * bend + Math.sin(face) * w * k);
        side.push(t, hash(b, 7), k * 0.5, dir);
      }
      if (i < seg - 1) { const o = at + i * 2; idx.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } else if (i === seg - 1) { const o = at + i * 2; idx.push(o, o + 1, o + 2); }
    }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('aBlade', new T.Float32BufferAttribute(side, 4)); g.setIndex(idx);
  return g;
}

function grassMaterial() {
  return new T.ShaderMaterial({ uniforms: own({}), lights: true, fog: true, side: T.DoubleSide, defines: { DALEKO: 1 },
    vertexShader: `${LIT.vertex} attribute vec4 aBlade, aAt, aVar; uniform float uTime; ${NOISE} ${DUG} varying vec3 vC, vN, vAt; varying float vT;
      void main(){
        float t = aBlade.x, c = cos(aVar.x), s = sin(aVar.x), end = 1. - smoothstep(48., 76., distance(cameraPosition, aAt.xyz)); vec3 q = position * vec3(aVar.y, aAt.w * end, aVar.y);
        float ripe = smoothstep(.24, .50, aAt.w), ear = ripe * step(.42, aBlade.y) * smoothstep(.5, .74, t) * (1. - smoothstep(.8, 1., t)); // klas na visokim vlatima
        q.xz += vec2(-sin(aBlade.w), cos(aBlade.w)) * aBlade.z * ear * .013;
        vec3 world = aAt.xyz + vec3(q.x * c - q.z * s, q.y, q.x * s + q.z * c);
        world.y += dot(aVar.zw, world.xz - aAt.xz); // busen prati nagib
        vec2 p = vec2(world.x, -world.z);
        float gust = n2(p / 9. + uTime * vec2(.9, .35)) - .45, flutter = sin(uTime * 5. + aBlade.y * 20. + aAt.x * 3.) * .12;
        world.xz += (vec2(.8, -.5) * gust + flutter) * t * t * aAt.w * .55;
        vec3 view = normalize(cameraPosition - world); float dir = aBlade.w + aVar.x;
        vN = normalize(vec3(cos(dir) * .55 + aBlade.z * sin(dir), .9, sin(dir) * .55 - aBlade.z * cos(dir)));
        float dry = n2(p / 71.) * .5 + n2(p / 17.) * .3 + n2(p / 240.) * .35;
        vec3 green = mix(vec3(.128, .122, .026), vec3(.250, .192, .054), smoothstep(.20, .75, dry));
        vC = mix(green, vec3(.33, .25, .085), step(.80, aBlade.y + dry * .12) * .85) * (.7 + .6 * fract(aBlade.y * 7.7));
        vC = mix(vC, vec3(.41, .275, .068) * (.7 + .5 * fract(aBlade.y * 13.1)), ripe * (.10 + .62 * t) * smoothstep(.1, .6, fract(aBlade.y * 5.3) + .35));
        vC *= mix(.8, 1.25, t); vT = t; vAt = world;
        vec4 mvPosition = viewMatrix * vec4(world, 1.); gl_Position = dug(aAt.xz) ? vec4(2., 2., 2., 1.) : projectionMatrix * mvPosition;
        ${LIT.shadow}
        #include <fog_vertex>
      }`,
    fragmentShader: `${LIT.fragment} varying vec3 vC, vN, vAt; varying float vT;
      void main(){
        vec3 n = normalize(vN), view = normalize(cameraPosition - vAt), sv = shade(vec2(vAt.x, -vAt.z)); float un = unseen();
        float sun = mix(getShadowMask(), sv.x, un), far = smoothstep(8., 42., distance(cameraPosition, vAt)), ao = mix(mix(.22, .82, far), 1., smoothstep(0., .8, vT));
        float day = max(0., dot(n, uSunDir) * .75 + .2), through = pow(max(0., dot(-view, uSunDir)), 2.) * .9 * vT;
        vec3 h = normalize(view + uSunDir); float shine = pow(max(0., dot(n, h)), 24.) * .10 * vT;
        vec3 col = vC * (uSun * RECIPROCAL_PI * sun * (day * ao + through * vec3(1.1, 1.15, .4)) + ambient(vec3(n.x * .3, 1., n.z * .3)) * ao) + shine * uSun * RECIPROCAL_PI * sun;
        gl_FragColor = vec4(col, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        #include <fog_fragment>
      }` });
}

/** Ono što leži na gaženoj zemlji: oblutci i rasuta slama. Jedan komad pokriva oko pola metra. */
function debris(straws, stones, round) {
  const pos = [], nor = [], tint = [], idx = [];
  const spot = (k, m) => { const a = hash(k, m) * 6.283, r = 0.55 * Math.sqrt(hash(k, m + 1)); return [Math.cos(a) * r, Math.sin(a) * r]; };
  for (let k = 0; k < straws; k++) {
    const [x, z] = spot(k, 31), a = hash(k, 33) * 6.283, l = 0.04 + hash(k, 34) * 0.10, w = 0.0016 + hash(k, 35) * 0.0014, at = pos.length / 3, dx = Math.cos(a), dz = Math.sin(a), lift = 0.004 + hash(k, 36) * 0.012, up = hash(k, 37) * 0.018;
    for (const [i, j] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) { pos.push(x + dx * l * i - dz * w * j, lift + (i > 0 ? up : 0), z + dz * l * i + dx * w * j); nor.push(0, 1, 0); tint.push(1, hash(k, 38)); }
    idx.push(at, at + 1, at + 2, at + 1, at + 3, at + 2);
  }
  const ball = new T.IcosahedronGeometry(1, round);
  for (let k = 0; k < stones; k++) {
    const [x, z] = spot(k, 41), r = 0.007 + 0.026 * hash(k, 43) ** 3, turn = hash(k, 44) * 6.283, c = Math.cos(turn), q = Math.sin(turn), wide = 1.1 + hash(k, 45) * 0.6, P = ball.attributes.position;
    for (let i = 0; i < P.count; i++) {
      const u = P.getX(i), v = P.getY(i), w = P.getZ(i), bump = 1 + 0.22 * (hash(Math.round(u * 9) + k * 7, Math.round(w * 9 + v * 31)) - 0.5), a = u * r * wide * bump, b = w * r * bump;
      pos.push(x + a * c - b * q, r * 0.18 + v * r * 0.62 * bump, z + a * q + b * c); nor.push(u * c - w * q, v * 1.4, u * q + w * c); tint.push(0, hash(k, 46)); idx.push(pos.length / 3 - 1);
    }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('aSide', new T.Float32BufferAttribute(nor, 3)); g.setAttribute('aTint', new T.Float32BufferAttribute(tint, 2)); g.setIndex(idx);
  return g;
}

function debrisMaterial() {
  return new T.ShaderMaterial({ uniforms: own({}), lights: true, fog: true, side: T.DoubleSide, defines: { DALEKO: 1 },
    vertexShader: `${LIT.vertex} attribute vec3 aSide; attribute vec2 aTint; attribute vec4 aAt, aVar; ${NOISE} ${DUG} varying vec3 vC, vN, vAt;
      void main(){
        float c = cos(aVar.x), s = sin(aVar.x), end = 1. - smoothstep(17., 27., distance(cameraPosition, aAt.xyz)), sits = aTint.x > .5 ? step(aTint.y, aAt.w) : 1.;
        vec3 q = position * end * sits; q.xz /= max(end * sits, .001); q.xz *= step(.001, end * sits);
        vec3 world = aAt.xyz + vec3(q.x * c - q.z * s, q.y, q.x * s + q.z * c);
        world.y += dot(aVar.zw, world.xz - aAt.xz) + .012;
        vN = normalize(vec3(aSide.x * c - aSide.z * s - aVar.z * .7, aSide.y, aSide.x * s + aSide.z * c - aVar.w * .7)); vAt = world;
        float odd = fract(aTint.y * 9.7 + aVar.x);
        vC = aTint.x > .5 ? mix(vec3(.36, .27, .125), vec3(.60, .49, .27), odd) : mix(vec3(.20, .165, .12), vec3(.47, .425, .35), odd * odd);
        vec4 mvPosition = viewMatrix * vec4(world, 1.); gl_Position = dug(aAt.xz) ? vec4(2., 2., 2., 1.) : projectionMatrix * mvPosition;
        ${LIT.shadow}
        #include <fog_vertex>
      }`,
    fragmentShader: `${LIT.fragment} varying vec3 vC, vN, vAt;
      void main(){
        vec3 n = normalize(vN); vec3 sv = shade(vec2(vAt.x, -vAt.z)); float sun = mix(getShadowMask(), sv.x, unseen());
        gl_FragColor = vec4(vC * (uSun * RECIPROCAL_PI * sun * max(0., dot(n, uSunDir)) + ambient(n) * (.55 + .45 * n.y)), 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        #include <fog_fragment>
      }` });
}

const GRASS = () => ({ REACH: 78, FULL: 1500, mat: grassMaterial(), parts: ['aBlade'], lods: [[13, sod(20, 4, 0.0058, 0.2), 1], [32, sod(12, 3, 0.0095, 0.24), 0.7], [78, sod(8, 2, 0.019, 0.3), 0.36]] });
const DEBRIS = () => ({ REACH: 27, FULL: 230, mat: debrisMaterial(), parts: ['aSide', 'aTint'], lods: [[9, debris(26, 13, 1), 1], [27, debris(16, 8, 0), 0.75]] });

/** Trava raste oko kamere, a isto tako i sitnice na gaženoj zemlji: polja se prave kad im se priđe, a s udaljenošću imaju manje i šire vlati. */
function meadow(grows, ground, high, { REACH, FULL, mat, parts, lods }) {
  const SIDE = 9, group = new T.Group(), tiles = new Map(), last = lods.length - 1;
  function tile(i, j) {
    const at = [], vary = [];
    let seed = (Math.imul(i, 73856093) ^ Math.imul(j, 19349663)) >>> 0; // svaka ploča svoj niz: bez pravilnih redova u travi
    const rand = () => { seed = (seed + 0x6d2b79f5) >>> 0; let t = Math.imul(seed ^ (seed >>> 15), seed | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    for (let k = 0; k < FULL; k++) {
      const a = rand(), b = rand(), e = (i + a) * SIDE, n = (j + b) * SIDE, w = grows(e, n);
      if (w < 0.06 || rand() > w * 1.6) continue;
      const y = ground(e, n), gx = (ground(e + 0.4, n) - y) / 0.4, gz = (ground(e, n - 0.4) - y) / 0.4;
      if (Math.hypot(gx, gz) > 1.1) continue;
      const h = high(e, n, w, rand());
      at.push(e, y - 0.015, -n, h); vary.push(rand() * 6.283, 0.75 + rand() * 0.6, clamp(gx, -1.1, 1.1), clamp(gz, -1.1, 1.1));
    }
    if (!at.length) return null;
    const A = new T.InstancedBufferAttribute(new Float32Array(at), 4), B = new T.InstancedBufferAttribute(new Float32Array(vary), 4), count = at.length / 4;
    const sphere = new T.Sphere(V((i + 0.5) * SIDE, at[1], -(j + 0.5) * SIDE), SIDE * 0.95);
    const forms = lods.map(([, base]) => { const g = new T.InstancedBufferGeometry(); g.index = base.index; g.setAttribute('position', base.attributes.position); for (const part of parts) g.setAttribute(part, base.attributes[part]); g.setAttribute('aAt', A); g.setAttribute('aVar', B); g.boundingSphere = sphere; return g; });
    const mesh = new T.Mesh(forms[0], mat);
    mesh.receiveShadow = true; mesh.userData = { forms, count, sphere };
    group.add(mesh);
    return mesh;
  }
  function follow(camera, budget) {
    const { x, y, z } = camera.position, ci = Math.floor(x / SIDE), cj = Math.floor(-z / SIDE), R = Math.ceil(REACH / SIDE), t0 = performance.now();
    if (y - ground(x, -z) > REACH) { group.visible = false; return true; }
    group.visible = true;
    const want = [];
    for (let i = -R; i <= R; i++) for (let j = -R; j <= R; j++) { const d = Math.hypot(i, j); if (d <= R) want.push([d, ci + i, cj + j]); }
    want.sort((a, b) => a[0] - b[0]);
    const now = new Set(); let done = true;
    for (const [, i, j] of want) {
      const key = `${i},${j}`;
      if (!tiles.has(key)) { if (performance.now() - t0 > budget) { done = false; continue; } tiles.set(key, tile(i, j)); }
      now.add(key);
      const m = tiles.get(key); if (!m) continue;
      const { forms, count, sphere } = m.userData, d = Math.max(0, camera.position.distanceTo(sphere.center) - SIDE * 0.5);
      const l = d < lods[0][0] ? 0 : d < lods[1][0] ? 1 : last, share = lods[l][2] * (l === 2 ? 1 - step(d, 45, REACH) : 1);
      m.geometry = forms[l]; m.geometry.instanceCount = Math.round(count * share); m.visible = m.geometry.instanceCount > 0;
    }
    for (const [key, m] of tiles) if (!now.has(key)) {
      if (m) m.visible = false;
      if (tiles.size > 700) { if (m) { group.remove(m); for (const f of m.userData.forms) f.dispose(); } tiles.delete(key); }
    }
    return done;
  }
  return { group, follow };
}

// ---------- voda ----------
function ripples() {
  const S = 256, d = new Uint8Array(S * S * 4), waves = Array.from({ length: 46 }, (_, i) => { const f = 2 + 26 * hash(i, 9) ** 1.7, a = hash(i, 1) * 6.283; return [Math.round(Math.cos(a) * f), Math.round(Math.sin(a) * f) || 1, hash(i, 3) * 6.283]; });
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    let dx = 0, dy = 0;
    for (const [a, b, f] of waves) { const w = Math.hypot(a, b), c = Math.cos(((a * x + b * y) / S) * 6.283185 + f) / w ** 0.75; dx += (a / w) * c * 1.5; dy += (b / w) * c * 1.5; }
    d.set([128 + dx * 36, 128 + dy * 36, 255, 255], (y * S + x) * 4);
  }
  return finish(new T.DataTexture(d, S, S), false, 4);
}

/** Sana cijelim tokom kroz dolinu. Dubina raste od obale, a boja je od šljunka na dnu do zelene u matici. */
function water(sana, tex, ground) {
  const curve = new T.CatmullRomCurve3(sana.map(([e, n, y]) => V(e, y, -n)), false, 'centripetal'), last = sana.length - 1, per = 5, cross = [-1, -0.8, -0.5, 0, 0.5, 0.8, 1], REACH = 9;
  const pos = [], info = [], flow = [];
  let way = 0; const before = V(), p = V(), s = V(), up = V(0, 1, 0);
  for (let i = 0; i <= last * per; i++) {
    const t = i / per, a = Math.min(last - 1, t | 0), half = lerp(sana[a][3], sana[a + 1][3], t - a) + REACH;
    curve.getPoint(t / last, p); curve.getTangent(t / last, s);
    if (i) way += p.distanceTo(before);
    before.copy(p);
    const d = s.clone().setY(0).normalize(); s.cross(up).normalize();
    for (const k of cross) { pos.push(p.x + s.x * k * half, p.y, p.z + s.z * k * half); info.push(k * half, half - REACH, way); flow.push(d.x, d.z); }
  }
  const W = cross.length, geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geometry.setAttribute('aRiver', new T.Float32BufferAttribute(info, 3)); geometry.setAttribute('aFlow', new T.Float32BufferAttribute(flow, 2));
  const group = new T.Group(), uniforms = own({ tWave: { value: ripples() }, tCol: { value: tex.col } }), rows = 26 * per, probes = [];
  const fragmentShader = `${LIT.fragment} precision highp sampler2DArray; ${NOISE}
    varying vec3 vRiver, vAt; varying vec2 vFlow; uniform sampler2D tWave; uniform sampler2DArray tCol; uniform samplerCube tMirror; uniform float uTime;
    vec2 wave(vec2 q){ return texture2D(tWave, q).xy * 2. - 1.; }
    void main(){
      vec2 p = vec2(vAt.x, -vAt.z), q = vec2(vRiver.x, vRiver.z); float edge = vRiver.y - abs(vRiver.x) + (n2(p / 5.) - .5) * 3.;
      float mid = clamp(1. - abs(vRiver.x) / (vRiver.y + 4.), 0., 1.), speed = .35 + mid * .9;
      float away = length(cameraPosition - vAt), calm = 1. / (1. + away * .006);
      // Dvije faze: slika talasa putuje nizvodno i ne rasteže se
      float c = uTime * .22, f1 = fract(c), f2 = fract(c + .5), mixf = abs(f1 * 2. - 1.);
      vec2 a = q / 7. - vec2(0., f1 * speed), b = q / 7. - vec2(0., f2 * speed) + .37;
      vec2 w = mix(wave(a) + wave(a * 3.1 + .2) * .8, wave(b) + wave(b * 3.1 + .2) * .8, mixf);
      float riffle = smoothstep(.52, .78, n2(q / vec2(9., 21.)) * .6 + n2(q / vec2(3., 7.)) * .4);
      w = (w * (.045 + .10 * riffle) + wave(q / 31. - vec2(0., uTime * .012)) * .035) * mix(.35, 1., calm);
      vec2 dn = vFlow, ac = vec2(-vFlow.y, vFlow.x); vec2 tilt = ac * w.x + dn * w.y;
      vec3 n = normalize(vec3(tilt.x, 1., tilt.y)), view = normalize(cameraPosition - vAt), sv = shade(p); float un = unseen(), sun = mix(getShadowMask(), sv.x, un);
      float depth = max(0., 1.75 * (1. - exp(-max(0., edge + 4.) * .16))), path = depth / max(.35, view.y * .75 + .25) + depth;
      vec2 bedUv = p + view.xz * vec2(1., -1.) * -depth * .55 + tilt * depth * 2.2;
      vec3 bed = texture(tCol, vec3(bedUv / 3.4, 5.)).rgb * vec3(.80, .84, .62);
      vec3 lightIn = uSun * RECIPROCAL_PI * max(0., uSunDir.y + .12) * sun + ambient(vec3(0., 1., 0.)) * sv.y;
      vec3 keep = exp(-path * vec3(.62, .37, .56)), body = vec3(.030, .049, .025);
      vec3 under = (bed * keep + body * (1. - keep) * 1.5) * lightIn;
      vec3 r = reflect(-view, n); r.y = abs(r.y) + .012;
      vec3 mirror = textureCube(tMirror, vec3(-r.x, r.yz)).rgb;
      float fres = .02 + .98 * pow(1. - max(dot(n, view), 0.), 5.); fres *= mix(1., .72, smoothstep(40., 500., away));
      vec3 h = normalize(view + uSunDir); float glint = pow(max(dot(n, h), 0.), mix(900., 220., smoothstep(20., 400., away))) * 26.;
      vec3 col = mix(under, mirror, fres) + uSun * glint * fres * sun * 1.6;
      float foam = riffle * smoothstep(.45, .95, w.x * 4. + n2(q / vec2(.35, .8) - vec2(0., uTime * 1.6)) * .9) * smoothstep(1.4, .5, depth) * calm;
      col = mix(col, vec3(.62) * lightIn, foam * .5);
      gl_FragColor = vec4(col, smoothstep(.0, .35, depth));
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      #include <fog_fragment>
    }`;
  for (let from = 0; from < last * per; from += rows) {
    const g = new T.BufferGeometry(), idx = [], to = Math.min(last * per, from + rows);
    for (const [k, a] of Object.entries(geometry.attributes)) g.setAttribute(k, a);
    for (let i = from; i < to; i++) for (let k = 0; k < W - 1; k++) { const a = i * W + k; idx.push(a, a + W, a + 1, a + 1, a + W, a + W + 1); }
    g.setIndex(idx);
    g.boundingBox = new T.Box3(); for (const i of idx) g.boundingBox.expandByPoint(p.fromArray(pos, i * 3));
    g.boundingSphere = g.boundingBox.getBoundingSphere(new T.Sphere());
    const centre = ((from + to) >> 1) * W + (W >> 1), probe = { at: V().fromArray(pos, centre * 3).add(V(0, 1.6, 0)), target: null, mesh: null };
    const m = new T.ShaderMaterial({ uniforms: { ...uniforms, tMirror: { value: null } }, lights: true, fog: true, transparent: true, fragmentShader, defines: { DALEKO: 1 }, side: T.DoubleSide,
      vertexShader: `${LIT.vertex} attribute vec3 aRiver; attribute vec2 aFlow; varying vec3 vRiver, vAt; varying vec2 vFlow;
        void main(){ vec3 world = position; vRiver = aRiver; vFlow = aFlow; vAt = world; vec4 mvPosition = viewMatrix * vec4(world, 1.); gl_Position = projectionMatrix * mvPosition;
          ${LIT.shadow}
          #include <fog_vertex>
        }` });
    probe.mesh = new T.Mesh(g, m);
    probe.mesh.receiveShadow = true; probe.mesh.renderOrder = 6;
    group.add(probe.mesh); probes.push(probe);
  }
  const mid = V(330, -180, -60);
  probes.sort((a, b) => a.at.distanceTo(mid) - b.at.distanceTo(mid));
  /** Odraz obala i neba snimi se s vode, za svaki dio toka posebno; udaljeni dijelovi koriste najbliži snimak. */
  function reflect(renderer, scene) {
    const own = probes.slice(0, 7); group.visible = false;
    for (const q of own) {
      q.target ??= new T.WebGLCubeRenderTarget(256, { type: T.HalfFloatType, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter });
      const c = new T.CubeCamera(1, 30000, q.target); c.position.copy(q.at); c.update(renderer, scene);
      q.mesh.material.uniforms.tMirror.value = q.target.texture;
    }
    for (const q of probes.slice(7)) q.mesh.material.uniforms.tMirror.value = own.reduce((a, b) => (a.at.distanceTo(q.at) < b.at.distanceTo(q.at) ? a : b)).target.texture;
    group.visible = true;
  }
  return { group, reflect };
}

// ---------- nebo ----------
function skyDome() {
  const m = new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false,
    uniforms: { tSkyMap: { value: null }, uTurn: { value: 0 }, uGain: { value: 1 }, uSunC: { value: new T.Color() }, uSunDir: world.uSunDir, uHaze: { value: new T.Color() }, uDisc: { value: 1 } },
    vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 q = projectionMatrix * vec4(mat3(modelViewMatrix) * position, 1.); gl_Position = q.xyww; }',
    fragmentShader: `varying vec3 vD; uniform sampler2D tSkyMap; uniform float uTurn, uGain, uDisc; uniform vec3 uSunC, uSunDir, uHaze;
      void main(){
        vec3 d = normalize(vD); float el = asin(clamp(d.y, -1., 1.)) * 57.29578;
        vec2 uv = vec2(fract(atan(d.x, -d.z) / 6.2831853 - uTurn), (90. - max(el, .15)) / (90. * 1032. / 1024.));
        vec3 c = textureLod(tSkyMap, uv, 0.).rgb; c *= c * 8. * uGain;
        float s = max(dot(d, uSunDir), 0.);
        c += uSunC * (pow(s, 9.) * .045 + pow(s, 120.) * .16 + pow(s, 1400.) * .9 + uDisc * smoothstep(.99992, .99997, s) * 30.);
        c = mix(uHaze, c, smoothstep(-1.5, 3.5, el));
        gl_FragColor = vec4(c, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
  const mesh = new T.Mesh(new T.SphereGeometry(100, 48, 24), m);
  mesh.frustumCulled = false; mesh.renderOrder = 5;
  return mesh;
}

// ---------- prizor ----------
export async function buildSvijet1530({ patchMeta, patchBuffer, marks, renderer }) {
  air();
  const get = async (url, as = 'arrayBuffer') => { const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`); return r[as](); };
  const loader = new T.TextureLoader(), group = new T.Group();
  const read = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const [fine, meta, midBuffer, farBuffer, tex, leaves, shrubs, trees, coverPx, shadePx, maskPx, skies, gltf, ledges, groves] = await Promise.all([
    loadDetail(patchMeta.insets, false), get('data/daljina1530.json', 'json'), get('data/dolina1530.bin'), get('data/planine1530.bin'), layers(), atlas('drvece'), atlas('grmlje'), get(`${TEX}drvece.json`, 'json'),
    pixels('data/pokrov1530.png'), picture('data/svjetlo1530.png'), pixels('data/mask1530.png'),
    Promise.all(['jutro', 'zalazak'].map((n) => picture(`${TEX}${DAY[n].sky}.webp`, false, false, 1))),
    read.loadAsync('data/kljuc1530.glb'), get('film/tvrdjava/bilje.json', 'json'), get('data/stabla1530.json', 'json'),
  ]);
  const patch = new Patch(patchMeta, patchBuffer, fine);
  const grid = (q, buffer) => { const d = Float32Array.from(new Int16Array(buffer), (v) => v * q.scale); return { ...q, d, y(e, n) {
    const c = clamp((e + q.half) / q.step, 0, q.size - 1.001), r = clamp((q.half - n) / q.step, 0, q.size - 1.001), i = (r | 0) * q.size + (c | 0), u = c % 1, v = r % 1;
    return (d[i] * (1 - u) + d[i + 1] * u) * (1 - v) + (d[i + q.size] * (1 - u) + d[i + q.size + 1] * u) * v; } }; };
  const valley = grid(meta.dolina, midBuffer), range = grid(meta.planine, farBuffer), sana = meta.sana, half = valley.half;
  const ground = (e, n) => (patch.has(e, n) ? patch.y(e, n) : Math.abs(e) < half && Math.abs(n) < half ? valley.y(e, n) : range.y(e, n));

  // Gdje raste šuma: oko tvrđave, podgrađa i logora ostaje krčevina kao i dosad.
  const near = patchMeta.river.map(([e, n]) => [e, n]);
  const fort = [[-30, 5], [10, 1], [40, -28], [72, -50], [110, -60], [150, -72], [188, -78]];
  const open = [[[60, 200], [98, 104], [160, 128], [180, 176]], [[416, 232], [318, 150], [204, 88], [136, 6]], [[-108, 122], [-30, 60]]];
  const px = (img, e, n, k) => { const c = clamp(((e + 3000) / 6000) * (img.width - 1), 0, img.width - 1), r = clamp(((3000 - n) / 6000) * (img.height - 1), 0, img.height - 1); return img.data[(Math.round(r) * img.width + Math.round(c)) * 4 + k] / 255; };
  function density(e, n) {
    const range = Math.hypot(e - 150, n - 60), wild = px(coverPx, e, n, 0);
    if (range > 900) return wild;
    let d = step(noise(e / 130 + 7, n / 130 + 3) * 0.65 + noise(e / 42, n / 42) * 0.35, 0.3, 0.52);
    d *= step(distanceToLine([e, n], fort), 75, 150) * step(distanceToLine([e, n], near), 30, 62) * step(distanceToLine([e, n], [[-104, 118], [-128, 136]]), 20, 60);
    for (const l of open) d *= step(distanceToLine([e, n], l), 38, 85);
    d *= step(Math.hypot(e - 470, n - 296), 45, 80);
    return lerp(d, wild, step(range, 650, 900));
  }
  // Pokrov i udaljenost od vode u jednoj slici za teren.
  const C = coverPx.width, cover = new Uint8Array(C * C * 4), axis = sana.filter((_, i) => i % 2 === 0);
  const bank = new Float32Array(C * C).fill(64);
  for (let i = 1; i < sana.length; i++) for (let t = 0; t < 1; t += 0.2) {
    const e = lerp(sana[i - 1][0], sana[i][0], t), n = lerp(sana[i - 1][1], sana[i][1], t), h = lerp(sana[i - 1][3], sana[i][3], t), c0 = Math.round((e + 3000) / 10), r0 = Math.round((3000 - n) / 10);
    for (let r = Math.max(0, r0 - 9); r <= Math.min(C - 1, r0 + 9); r++) for (let c = Math.max(0, c0 - 9); c <= Math.min(C - 1, c0 + 9); c++) {
      const d = Math.hypot(c * 10 - 3000 - e, 3000 - r * 10 - n) - h, k = r * C + c;
      if (d < bank[k]) bank[k] = d;
    }
  }
  for (let r = 0; r < C; r++) for (let c = 0; c < C; c++) {
    const i = r * C + c, e = c * 10 - 3000, n = 3000 - r * 10, o = ((C - 1 - r) * C + c) * 4;
    cover[o] = 255 * density(e, n); cover[o + 1] = coverPx.data[i * 4 + 1]; cover[o + 2] = coverPx.data[i * 4 + 2]; cover[o + 3] = clamp(bank[i], 0, 64) * 3.98;
  }
  world.tCover.value = finish(new T.DataTexture(cover, C, C), false, 2, false);
  // Slika svjetla ide od sjevera, a tekstura od juga.
  const sp = shadePx.image, row = C * 4, turned = new Uint8Array(sp.data.length);
  for (let r = 0; r < C; r++) turned.set(sp.data.subarray(r * row, (r + 1) * row), (C - 1 - r) * row);
  world.tShade.value = finish(new T.DataTexture(turned, C, C), false, 2, false);
  shadePx.dispose();
  const maskAt = (e, n, k) => { const span = (patchMeta.size - 1) * patchMeta.step, c = Math.round(((e - patchMeta.west) / span) * (maskPx.width - 1)), r = Math.round(((patchMeta.north - n) / span) * (maskPx.height - 1)); return c < 0 || r < 0 || c >= maskPx.width || r >= maskPx.height ? 0 : maskPx.data[(r * maskPx.width + c) * 4 + k] / 255; };

  // Teren: 900 m oko tvrđave na 3 m (uz zidove 0,5 m), dolina na 10 m, planine do 24 km na 120 m.
  const mask = await loader.loadAsync('data/mask1530.png');
  mask.colorSpace = T.NoColorSpace; mask.flipY = false;
  const pspan = (patchMeta.size - 1) * patchMeta.step;
  const add = (geometry, material, order, shadows, name = '') => { for (const part of divide(geometry)) { const m = new T.Mesh(part, material); m.name = name; m.receiveShadow = true; m.castShadow = shadows; m.renderOrder = order; group.add(m); } };
  // Ugažena staza od obale kroz logor i gola mjesta oko vatre i šatora: iste linije kao na snimljenom mjestu (CAMPWAY i WORN u film.py)
  const pressed = [[474.9, 293.5, 3.2], [482, 301, 2.9], [477, 312, 2.7], [486, 288, 2.7], [471.8, 299, 0.9], [462.6, 296.8, 2.1], [464.2, 298, 0.8], [461, 295.4, 0.9], [453.6, 296.6, 3.2], [485, 294.5, 1.4], [470, 296, 2.2]];
  const trail = [[[473, 344], [468.6, 330], [465.4, 319], [464.4, 309], [462.8, 300]], [[464.4, 309], [458.5, 303], [452, 298]], [[474.4, 299.6], [470, 296.2], [466.4, 297.4], [462.8, 299.4]]];
  const [W0, W1, S0, S1] = [432, 503, 266, 352], worn = (e, n) => {
    if (e < W0 || e > W1 || n < S0 || n > S1) return 0;
    const d = Math.min(...trail.map((l) => distanceToLine([e, n], l))) + (noise(e / 1.3 + 3, n / 1.3) - 0.5) * 0.9 + (noise(e / 0.37, n / 0.37 + 8) - 0.5) * 0.35;
    let w = 1 - step(d, 0.55, 1.25);
    for (const [a, b, r] of pressed) w = Math.max(w, 1 - step(Math.hypot(e - a, n - b), r * 0.5, r * 1.5));
    return w;
  };
  const cols = (W1 - W0) * 5, rows = (S1 - S0) * 5, wear = new Uint8Array(cols * rows);
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) wear[j * cols + i] = 255 * worn(W0 + (i + 0.5) / 5, S0 + (j + 0.5) / 5);
  const wearMap = new T.DataTexture(wear, cols, rows, T.RedFormat); wearMap.unpackAlignment = 1; wearMap.magFilter = T.LinearFilter; wearMap.minFilter = T.LinearFilter; wearMap.needsUpdate = true;
  const nearGround = soil(tex, { mask, worn: { map: wearMap, box: new T.Vector4(W0, S0, W1 - W0, S1 - S0) }, bounds: new T.Vector4(patchMeta.west, patchMeta.north, pspan, -pspan) });
  for (const g of [thin(gridGeometry(patchMeta.size, pspan, patchMeta.west, -patchMeta.north, (e, n, i) => patch.data[i]), patchMeta.size, patchMeta.size, 0.12, { hole: punch(patchMeta, fine) }), ...fine.map((q) => thin(insetGeometry(q, q.light), q.cols, q.rows, 0.04))]) add(g, nearGround, 1, true, 'tlo');
  const inside = (e, n, d) => e > patchMeta.west + d && e < patch.east - d && n < patchMeta.north - d && n > patch.south + d;
  add(thin(gridGeometry(valley.size, 2 * half, -half, -half, (e, n, i) => {
    const out = Math.max(Math.abs(e), Math.abs(n)), crown = 11 * step(Math.hypot(e - 190, n - 110), 1400, 1700) * step(cover[(((C - 1 - ((i / C) | 0)) * C) + (i % C)) * 4], 100, 170);
    return valley.d[i] + crown * step(half - out, 0, 60) - (inside(e, n, valley.step) ? 70 : inside(e, n, 0) ? 1.5 : 0) - (out > half - 1 ? 60 : 0);
  }), valley.size, valley.size, 0.7, { bend: 0.09 }), soil(tex, { kind: 'dolina' }), 3, false);
  const hills = gridGeometry(range.size, 2 * range.half, -range.half, -range.half, (e, n, i) => range.d[i]), keep = [], old = hills.index.array, N = range.size, edge = half / range.step - 1;
  for (let i = 0; i < old.length; i += 3) {
    const far = [0, 1, 2].some((k) => { const v = old[i + k]; return Math.abs((v % N) - (N - 1) / 2) > edge || Math.abs(((v / N) | 0) - (N - 1) / 2) > edge; });
    if (far) keep.push(old[i], old[i + 1], old[i + 2]);
  }
  hills.setIndex(keep);
  add(hills, soil(tex, { kind: 'planine' }), 4, false);

  // Šuma
  const list = [], bush = [], cx = 190, cn = 110, reach = 1750;
  const [K0, K1] = [trees.drvece, trees.grmlje];
  for (let gap = 7.2, e = cx - reach; e < cx + reach; e += gap) for (let n = cn - reach; n < cn + reach; n += gap) {
    const a = hash(e, n), b = hash(n + 5, e), x = e + (a - 0.5) * gap * 1.2, y = n + (b - 0.5) * gap * 1.2, range = Math.hypot(x - cx, y - cn);
    if (range > reach || Math.abs(x) > 2990 || Math.abs(y) > 2990) continue;
    const d = density(x, y);
    if (d < 0.35 + hash(e + 3, n) * 0.4) {
      if (d > 0.12 && a > 0.25) bush.push([x, ground(x, y) - 0.2, -y, 1.2 + b * 2.6, b > 0.5 ? 1 : 0, a * 40, hash(x, 3), 1.1 + a * 0.6]); // rub šume
      continue;
    }
    if (range > 950 && b < 0.3) continue;
    const slope = Math.hypot(ground(x + 4, y) - ground(x - 4, y), ground(x, y + 4) - ground(x, y - 4)) / 8;
    if (slope > 1.05 + a * 0.3) continue;
    const g = px(coverPx, x, y, 1), conifer = noise(x / 90 + 50, y / 90) * 0.7 + (b - 0.5) * 0.4 + g * 0.35 > 0.62, far = range > 950 ? 1.18 : 1;
    const edge = step(d, 0.4, 0.9), h = (conifer ? 13 + a * 12 : 8 + b * 9) * (0.62 + 0.38 * edge) * far, kind = conifer ? (b > 0.45 ? 4 : 5) : a > 0.64 ? 0 : a > 0.34 ? 2 : 1; // lipa, hrast, bukva, vrba, dvije jele
    list.push([x, ground(x, y) - 0.35, -y, h, kind, a * 40, hash(x, y) * 0.8 + 0.1 * noise(x / 60, y / 60), (conifer ? 1.35 : 1.12) * (0.85 + b * 0.4)]);
  }
  const paths = [[416, 232], [318, 150], [236, 146], [204, 88], [165, 48], [150, 10], [130, -34]];
  for (let i = 0; i < 5200; i++) { // žbunje na raskrčenoj padini
    const e = -200 + hash(i, 11) * 660, n = -170 + hash(i, 12) * 620, big = hash(i, 13);
    if (distanceToLine([e, n], near) < 20 || distanceToLine([e, n], fort) < 17 || Math.hypot(e - 466, n - 296) < 24 || distanceToLine([e, n], paths) < 12 || (e > 82 && e < 196 && n > 92 && n < 206) || noise(e / 30, n / 30) < 0.45) continue;
    if (Math.abs(ground(e + 1.5, n) - ground(e - 1.5, n)) > 3.4) continue;
    bush.push([e, ground(e, n) - 0.12, -n, 0.5 + big ** 2.4 * 2.7, big > 0.4 ? 0 : 1, i, hash(i, 14), 1.1 + hash(i, 15) * 0.7]);
  }
  for (const [e, n, , h] of sana) for (const side of [-1, 1]) for (let k = 0; k < 2; k++) { // grmlje uz vodu
    const a = hash(e + k * 3, n * side), b = hash(n + k, e * side), ang = a * 6.283, r = h + 5 + b * 7, x = e + Math.cos(ang) * r, y = n + Math.sin(ang) * r;
    if (Math.hypot(e - cx, n - cn) > 1900 || distanceToLine([x, y], axis.filter((q) => Math.hypot(q[0] - x, q[1] - y) < 160)) < h + 4 || Math.hypot(x - 466, y - 296) < 30 || a < 0.35) continue;
    bush.push([x, ground(x, y) - 0.2, -y, 1.2 + b * 2.4, k, a * 40, b, 1.4]);
  }
  // gajevi, stabla po livadama i vrbe uz vodu: isti popis kao na snimljenim mjestima (lipa, hrast, bukva, vrba, po dva uzorka)
  for (const [e, n, h, kind, wide] of groves) if (Math.abs(e) < 2990 && Math.abs(n) < 2990) list.push([e, ground(e, n) - 0.25, -n, h, kind >> 1, hash(e, n) * 40, 0.25 + 0.5 * hash(n, e), wide]);
  for (const [e, n, y, h, kind, turn, tone, wide] of ledges) bush.push([e, y - 0.08, -n, h, kind, turn, tone, wide]); // žbunje na policama stijene, isto kao u snimljenoj površini
  const wood = treeMaterials(leaves, K0, 2 * K0.length), scrub = treeMaterials(shrubs, K1, 2 * K1.length);
  const cast = (q) => q[0] > -330 && q[0] < 760 && q[2] < 470 && q[2] > -640;
  for (const [items, mats, limit] of [[list, wood, 700], [bush, scrub, 500]]) {
    for (const m of [...plant(items.filter(cast), mats, limit, true), ...plant(items.filter((q) => !cast(q)), mats, limit * 2, false)]) { m.renderOrder = 2; group.add(m); }
  }

  // Trava oko kamere
  const wide = sana.filter(([e, n]) => patch.has(e, n)), shore = (e, n) => { // udaljenost od ruba vode, u metrima
    let best = 1e9;
    for (let i = 1; i < wide.length; i++) {
      const [a, b, , h] = wide[i - 1], [c, d, , k] = wide[i], x = c - a, y = d - b, t = clamp(((e - a) * x + (n - b) * y) / (x * x + y * y), 0, 1);
      best = Math.min(best, Math.hypot(e - a - x * t, n - b - y * t) - h - (k - h) * t);
    }
    return best;
  };
  const grows = (e, n) => {
    if (!patch.has(e, n)) return distanceToLine([e, n], axis.filter((q) => Math.hypot(q[0] - e, q[1] - n) < 90)) < 30 ? 0 : 1 - density(e, n);
    let w = 1 - step(maskAt(e, n, 0), 0.2, 0.55) - step(maskAt(e, n, 1), 0.3, 0.6) - 0.3 * maskAt(e, n, 2);
    w *= step(shore(e, n), 1, 3.4) * (1 - 0.85 * step(px({ data: cover, width: C, height: C }, e, -n, 0), 0.4, 0.7));
    w *= 1 - step(worn(e, n), 0.1, 0.7);
    if (Math.hypot(e - 468, n - 297) < 16) w *= 0.5 + 0.5 * step(noise(e / 2.6, n / 2.6), 0.25, 0.5); // utabano oko logora
    return clamp(w, 0, 1);
  };
  // Uz put i dvorišta niko ne kosi i ne gazi, pa je tamo trava najviša
  const verge = (e, n) => { let m = 0; for (const [a, b] of [[2.6, 0], [-2.6, 0], [0, 2.6], [0, -2.6], [4.5, 4.5], [-4.5, 4.5], [4.5, -4.5], [-4.5, -4.5]]) m = Math.max(m, patch.has(e + a, n + b) ? maskAt(e + a, n + b, 0) : 0); return step(m, 0.25, 0.7); };
  const high = (e, n, w, r) => {
    // Zakrenuto i iskrivljeno, da se u travi ne vide redovi mreže iz koje šum dolazi.
    const we = e + 5 * noise(n / 4.3 + 71, e / 5.1), wn = n + 5 * noise(e / 4.7 + 13, n / 3.9 + 29), a = we * 0.8 + wn * 0.6, b = wn * 0.8 - we * 0.6, c = we * 0.32 - wn * 0.95, d = wn * 0.32 + we * 0.95;
    const tall = noise(a / 6 + 3, b / 6) * 0.55 + noise(c / 1.9 + 40, d / 2.3) * 0.45, tuft = noise(c / 1.7, d / 1.7 + 9);
    const camp = Math.hypot(e - 468, n - 297), grazed = Math.max((1 - step(Math.max(Math.abs(e - 136) - 50, Math.abs(n - 152) - 52), -4, 12)) * (1 - 0.55 * step(noise(e / 6 + 2, n / 6 + 31), 0.56, 0.7)), 1.25 * (1 - step(Math.hypot(e, n - 4), 17, 21))); // u naselju i kod crkve pase stoka, a dvorište Tabora gazi posada, kao na snimcima
    const uncut = step(camp, 3.5, 7) * (1 - step(camp, 45, 80)), wild = Math.max(verge(e, n), uncut, 0.75 * step(noise(d / 13 + 11, c / 13), 0.48, 0.72) * step(camp, 15, 26));
    return (0.13 + 0.30 * tall * tall + 0.13 * r + wild * (0.12 + 0.62 * tuft * tuft) * (0.5 + 0.7 * r) + uncut * (0.10 + 0.24 * r)) * (0.45 + 0.55 * w) * (1 - 0.58 * grazed);
  };
  const lawn = meadow(grows, ground, high, GRASS());
  const trodden = (e, n) => (patch.has(e, n) ? Math.max(step(maskAt(e, n, 0), 0.3, 0.7), step(worn(e, n), 0.3, 0.8), 0.35 * step(maskAt(e, n, 2), 0.3, 0.8)) * 0.62 * (1 - step(maskAt(e, n, 1), 0.3, 0.6)) : 0);
  const loose = meadow(trodden, ground, (e, n) => 0.12 + 0.88 * maskAt(e, n, 2) * step(noise(e / 2.2 + 7, n / 2.2), 0.3, 0.75), DEBRIS());
  lawn.group.renderOrder = loose.group.renderOrder = 0;
  group.add(lawn.group, loose.group);

  // Sana
  const river = water(sana, tex, ground);
  group.add(river.group);

  // Tvrđava i podgrađe: isti model iz Blendera
  const mats = modelMaterials(loader, false, {}), missing = new Set(), large = [];
  mats.litica = soil(tex, { kind: 'litica' }); mats.zar = embers();
  gltf.scene.children.filter((o) => /^(likovi|logor)_/.test(o.name)).forEach((o) => o.removeFromParent()); // zamjenjuje ih logor1530.glb
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const m = mats[o.material.name];
    if (m) o.material = m; else missing.add(o.material.name);
    o.castShadow = o.receiveShadow = true;
    large.push(o);
  });
  for (const o of large) { const [first, ...rest] = divide(o.geometry); o.geometry = first; for (const part of rest) { const copy = o.clone(false); copy.geometry = part; o.parent.add(copy); } }
  if (missing.size) console.warn('Materijali bez postavki:', [...missing]);
  group.add(gltf.scene);
  /** Ljudi, konji i šatori u logoru: 8 MB koji stižu tek kad je prizor spreman, dok ga još prekriva početna. */
  const later = async () => { const camp = await read.loadAsync('data/logor1530.glb'); group.add(encampment(camp.scene, tex)); sun.shadow.needsUpdate = true; mirrored = null; };

  // Dim iz dimnjaka i vatra
  const puffs = [], smoke = smokeTexture();
  for (const [k, [e, n, y]] of [...marks.dim, marks.vatra].entries()) {
    const fire = k === marks.dim.length;
    for (let i = 0; i < 14; i++) {
      const s = new T.Sprite(new T.SpriteMaterial({ map: smoke, color: fire ? 0xb9b4ae : 0xc9c6c2, transparent: true, depthWrite: false }));
      s.userData = { e, n, y: y + (fire ? 0.9 : 0), t: i / 14, k, size: fire ? 0.45 : 1 }; s.renderOrder = 8;
      puffs.push(s); group.add(s);
    }
  }
  const glow = new T.PointLight(0xff7a2c, 14, 14, 1.8);
  glow.position.set(marks.vatra[0], marks.vatra[2] + 0.7, -marks.vatra[1]);
  group.add(glow);
  /** Vatra najbliža posjetiocu: unutar kula to je baklja, a inače logorska vatra. Jedno svjetlo, da se materijali ne prave ponovo. */
  const home = glow.position.clone(); let strong = 14;
  const lamp = (at) => { if (at) glow.position.set(at[0], at[1], at[2]); else glow.position.copy(home); strong = at ? at[3] : 14; };
  /** Iskopaj prolaz kapije (okvir iz otvori.json) ili ga zatrpaj. */
  const dig = (d) => { if (d) { world.uDug.value.set(d[0], d[1], d[2], d[3]); world.uDugSize.value.set(d[4], d[5], d[6]); } else world.uDugSize.value.setScalar(0); };
  const flame = fire(); flame.position.copy(glow.position).setY(marks.vatra[2] + 0.12); group.add(flame);

  const wing = new T.BufferGeometry();
  wing.setAttribute('position', new T.Float32BufferAttribute([0, 0, 0.18, 0, 0, -0.18, 0.75, 0, -0.1, 0, 0, 0.18, -0.75, 0, -0.1, 0, 0, -0.18], 3));
  const birds = new T.Group(), birdMat = new T.MeshBasicMaterial({ color: 0x14131a, side: T.DoubleSide });
  for (let i = 0; i < 9; i++) birds.add(new T.Mesh(wing.clone(), birdMat));
  group.add(birds);

  // Nebo i svjetlo
  const sky = skyDome(), sun = new T.DirectionalLight(), envScene = new T.Scene(), envSky = skyDome();
  envScene.add(envSky); envSky.material.uniforms.uDisc.value = 0;
  const pmrem = new T.PMREMGenerator(renderer), ready = prepared(renderer);
  sun.castShadow = true; sun.shadow.mapSize.setScalar(4096); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.12; sun.shadow.autoUpdate = false;
  group.add(sky, sun, sun.target);
  const dir = world.uSunDir.value, fog = new T.FogExp2(0xffffff, 0.00016);
  let env, focus = [[215, 0, 95], 330], mirrored = null, holder = null;

  function shade([c, r] = focus) {
    focus = [c, r];
    sun.target.position.set(c[0], c[1], -c[2]);
    sun.position.copy(sun.target.position).addScaledVector(dir, 900);
    Object.assign(sun.shadow.camera, { left: -r, right: r, top: r, bottom: -r, near: 100, far: 1900 });
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.needsUpdate = true;
  }

  function light(name, scene) {
    const l = DAY[name];
    renderer.toneMapping = T.CustomToneMapping; renderer.toneMappingExposure = l.exposure;
    dir.copy(toSun(LIGHT[name]));
    fog.color.setRGB(...l.haze); fog.density = name === 'jutro' ? 0.00023 : -0.00016; // predznak kaže doba dana; ujutro u dolini stoji izmaglica
    for (const s of [sky, envSky]) {
      const u = s.material.uniforms;
      u.tSkyMap.value = skies[name === 'jutro' ? 0 : 1]; u.uTurn.value = LIGHT[name].az / 360 - l.turn; u.uGain.value = s === sky ? l.seen : l.gain; u.uSunC.value.set(l.sun); u.uHaze.value.copy(fog.color);
    }
    sun.color.set(l.sun); sun.intensity = l.power;
    baked.uSun.value.copy(sun.color).multiplyScalar(l.power); baked.uPhase.value = name === 'jutro' ? 0 : 1;
    env?.dispose();
    ready.noise();
    env = pmrem.fromScene(envScene, 0.02, 1, 20000);
    ready.sky(env);
    scene.environment = env.texture; scene.environmentIntensity = envGain.value = l.env;
    shade();
    holder = scene; mirrored = null;
  }

  function detail(camera) {
    if (mirrored !== baked.uPhase.value && holder) { // odraz se snima s cijelom dolinom u sjenama
      mirrored = baked.uPhase.value;
      const was = focus, puffsOn = puffs.map((s) => (s.visible = false)); lawn.group.visible = loose.group.visible = false; flame.visible = false;
      shade([[290, 120, -90], 420]); river.reflect(renderer, holder); shade(was);
      puffs.forEach((s) => { s.visible = !puffsOn[0]; }); flame.visible = true;
    }
    lawn.follow(camera, 9); loose.follow(camera, 3);
  }

  function animate(t) {
    world.uTime.value = t % 3600;
    for (const s of puffs) {
      const { e, n, y, k, size } = s.userData, u = (s.userData.t + t * 0.045) % 1;
      s.position.set(e + u * u * 15 * size + Math.sin(t * 0.5 + u * 7 + k) * u * 1.4, y + u * 17 * size, -n + u * 5 * size);
      s.scale.setScalar((0.7 + u * 7) * size);
      s.material.opacity = 0.3 * Math.min(1, u * 9) * (1 - u) ** 1.4;
    }
    glow.intensity = strong * (1 + 0.22 * Math.sin(t * 13) + 0.14 * Math.sin(t * 23.7));
    birds.children.forEach((b, i) => {
      const a = t * (0.13 + i * 0.006) + i * 0.9, r = 34 + i * 6, p = b.geometry.attributes.position;
      b.position.set(170 + Math.cos(a) * r, 26 + i * 3 + Math.sin(t * 0.4 + i) * 3, 62 + Math.sin(a) * r); b.rotation.y = -a;
      const flap = Math.sin(t * 7 + i * 2) * 0.3 * (Math.sin(t * 0.6 + i) > 0 ? 1 : 0.15);
      p.setY(2, flap); p.setY(4, flap); p.needsUpdate = true;
    });
  }
  animate(0);
  return { group, patch, dig, lamp, river: sana, trees: list.filter(([x, , z]) => Math.abs(x - 150) < 700 && Math.abs(z + 60) < 700), ground, light, shade, animate, detail, later, fog, layers: tex, model: gltf.scene, sun: dir, solid: () => { const m = []; gltf.scene.traverse((o) => { if (o.isMesh) m.push(o); }); return m; }, far: 42000 };
}

/** Žar u kovačnici: tamno ugljevlje, među komadima se vidi usijano, i polako tinja. */
function embers() {
  const m = new T.MeshStandardMaterial({ color: 0x0b0706, emissive: 0xff3a08, roughness: 1 });
  m.onBeforeCompile = (s) => {
    s.uniforms.uTime = world.uTime;
    s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec2 vCoal;\nvoid main() {\n  vCoal = (modelMatrix * vec4(position, 1.)).xz;');
    s.fragmentShader = s.fragmentShader.replace('void main() {', 'varying vec2 vCoal; uniform float uTime;\nvoid main() {').replace('#include <emissivemap_fragment>', /* glsl */`
      vec2 ec = vCoal * 27.0, ef = fract(ec); ec = floor(ec); float coal = 9.0, own = 0.0;
      for (int i = 0; i < 9; i++) { vec2 g = vec2(float(i % 3) - 1.0, float(i / 3) - 1.0), h = fract(sin(vec2(dot(ec + g, vec2(127.1, 311.7)), dot(ec + g, vec2(269.5, 183.3)))) * 43758.5); float q = length(g + h - ef); if (q < coal) { coal = q; own = h.x; } }
      totalEmissiveRadiance *= 0.03 + 0.22 * own * own + 2.2 * smoothstep(0.42, 0.95, coal) * (0.8 + 0.2 * sin(uTime * 1.7 + own * 40.0));`);
  };
  return m;
}

/** Logor: likovi, konji, šatori i oprema. Četvrti kanal boje po vrhu je zaklonjenost neba. */
function encampment(scene, tex) {
  const TILE = 64, dull = { platno: 0.35, vuna: 0.9, barsun: 0.7, lan: 0.5, kozac: 0.8, drvo: 1, kora: 1, stijena: 1 };
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const m = o.material, name = m.name, cloth = /^(platno|vuna|barsun|lan)$/.test(name);
    m.side = /^(predmet|koza|dlaka|staklo|gvozdje|kora|drvo)/.test(name) ? T.FrontSide : T.DoubleSide;
    for (const t of [m.map, m.normalMap]) if (t) { t.anisotropy = 8; if (name in dull) { t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(TILE, TILE); } }
    if (m.normalMap && name in dull) m.normalScale.setScalar(dull[name]);
    if (name === 'zar') Object.assign(m, { color: new T.Color(0x0b0706), emissive: new T.Color(0xff3a08), vertexColors: false });
    const hair = name === 'kosa' || name === 'dlaka';
    if (name.startsWith('obrva')) Object.assign(m, { transparent: true, alphaTest: 0, depthWrite: false });
    m.onBeforeCompile = (s) => {
      s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', /* glsl */`
        #ifdef USE_COLOR_ALPHA
          float shut = vColor.a; diffuseColor.rgb *= vColor.rgb * mix(0.62, 1.0, shut);
        #else
          float shut = 1.0;
        #endif`)
        // zaklonjena mjesta gube svjetlo neba, ne i sunce
        .replace('#include <aomap_fragment>', /* glsl */`
          float open = shut * shut * (3.0 - 2.0 * shut);
          reflectedLight.indirectDiffuse *= open; reflectedLight.indirectSpecular *= open;
          ${hair ? 'reflectedLight.indirectSpecular *= 0.12; reflectedLight.directSpecular *= 0.6;' : ''}
          ${cloth ? 'reflectedLight.directDiffuse += diffuseColor.rgb * pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), 3.0) * 0.10 * open * irradianceEdge();' : ''}`)
        .replace('#include <emissivemap_fragment>', name === 'zar' ? /* glsl */`
          vec2 ec = vGrain * 26.0, ef = fract(ec); ec = floor(ec); float coal = 9.0;
          for (int i = 0; i < 9; i++) { vec2 g = vec2(float(i % 3) - 1.0, float(i / 3) - 1.0), h = fract(sin(vec2(dot(ec + g, vec2(127.1, 311.7)), dot(ec + g, vec2(269.5, 183.3)))) * 43758.5); coal = min(coal, length(g + h - ef)); }
          totalEmissiveRadiance *= 0.02 + 1.7 * smoothstep(0.35, 0.95, coal) * (1.0 - smoothstep(0.15, 0.42, length(vGrain)));` : '#include <emissivemap_fragment>')
        .replace('void main() {', /* glsl */`varying vec2 vGrain;\n${cloth ? 'vec3 irradianceEdge() { return directionalLights[0].color; }\n' : ''}void main() {`);
      s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec2 vGrain;\nvoid main() {\n  vGrain = position.xz;');
    };
    m.customProgramCacheKey = () => `logor-${cloth ? 'tkanina' : hair ? 'dlaka' : name === 'zar' ? 'zar' : ''}`;
    o.castShadow = !/^(zar|obrva|oko)/.test(name); o.receiveShadow = true;
  });
  return scene;
}

/** Plamen: šum koji se penje kroz tri ukrštene ploče. */
export function fire() {
  const m = new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending, uniforms: { uTime: world.uTime, tNoise: baked.tNoise },
    vertexShader: 'varying vec2 vUv; varying float vK; void main(){ vUv = uv; vK = position.z * 7. + position.x; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec2 vUv; varying float vK; uniform float uTime; ${NOISE}
      void main(){
        vec2 q = vec2(vUv.x * 5. + floor(vK) * 3., vUv.y * 4. - uTime * 3.4); float n = n2(q) * .6 + n2(q * 2.3 + 5.) * .4;
        float x = abs(vUv.x - .5 + (n - .5) * .34 * vUv.y) * 2., body = 1. - x * x * 2.6 - vUv.y * 1.05 + (n - .42) * 1.25;
        float a = smoothstep(.0, .5, body) * smoothstep(0., .10, vUv.y);
        gl_FragColor = vec4(mix(vec3(1.5, .24, .02), vec3(2.6, 1.35, .38), smoothstep(.25, .95, body)) * a, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
  const g = new T.Group();
  for (let i = 0; i < 3; i++) { const p = new T.Mesh(new T.PlaneGeometry(0.8, 0.95).translate(0, 0.45, 0), m); p.rotation.y = (i * Math.PI) / 3; p.renderOrder = 9; g.add(p); }
  return g;
}
