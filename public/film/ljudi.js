/**
 * Ljudi na oživljenoj tvrđavi: straža na bedemima, posao u dvorištu i posada u Taboru.
 * Tijela i odjeća su isti kao na snimljenim mjestima (tools/blender/hod.py), a kosti se pomjeraju na grafici.
 * Ko je gdje piše u raspored.js.
 */
import * as T from 'three';
import { CAST, dense, schedule } from './raspored.js';
import { Meeting } from './susret.js';

const DIR = 'film/ljudi/', WHITE = [1, 1, 1];

const BONES = /* glsl */`
  attribute vec4 aBone, aPower, aShade; attribute float aCloth; attribute vec4 iAt, iClip, iLook, iMore; attribute vec3 iMix; uniform highp sampler2D tBones; uniform float uSize; uniform vec4 uNeck;
  mat3x4 one(float f, vec4 b, vec4 w){ mat3x4 m = mat3x4(0.); for (int i = 0; i < 4; i++) { if (w[i] <= 0.) continue; ivec2 q = ivec2(int(b[i] + .5) * 3, int(f + .5)); m += w[i] * mat3x4(texelFetch(tBones, q, 0), texelFetch(tBones, q + ivec2(1, 0), 0), texelFetch(tBones, q + ivec2(2, 0), 0)); } return m; }
  mat3x4 bones(){ vec4 b = aBone; mat3x4 a = one(iClip.x, b, aPower) * (1. - iMix.x) + one(iClip.y, b, aPower) * iMix.x; if (iMix.y > .001) a = a * (1. - iMix.y) + one(iClip.z, b, aPower) * iMix.y; return a; }
  vec3 around(vec3 v){ v = vec3(v.x, v.z, -v.y); float c = cos(iAt.w), s = sin(iAt.w); return vec3(c * v.x + s * v.z, v.y, -s * v.x + c * v.z); }
  // Glava se okreće oko vrata prema posjetiocu; vrat ide koliko je vezan za glavu.
  vec2 turned(vec2 v){ if (iMore.x == 0.) return v; float h = 0.; for (int i = 0; i < 4; i++) if (abs(aBone[i] - uNeck.w) < .5) h += aPower[i]; float c = cos(iMore.x * h), s = sin(iMore.x * h); return vec2(c * v.x + s * v.y, c * v.y - s * v.x); }
  vec3 stands(mat3x4 rig){ vec3 v = vec4(position * uSize, 1.) * rig; if (iMore.x != 0.) { vec2 o = (vec4(uNeck.xyz, 1.) * rig).xy; v.xy = turned(v.xy - o) + o; } return around(v) * iLook.w; }`;

/** Mreža lika: tačke, trouglovi i, kod lake mreže, kosti za svaku sliku pokreta. */
function person(info, buffer, bone) {
  const g = new T.InstancedBufferGeometry(), n = info.tacaka, S = info.dijelovi ? 28 : 24, wide = n > 65535;
  const i16 = new T.InterleavedBuffer(new Int16Array(buffer, 0, n * S / 2), S / 2), i8 = new T.InterleavedBuffer(new Int8Array(buffer, 0, n * S), S), u8 = new T.InterleavedBuffer(new Uint8Array(buffer, 0, n * S), S);
  g.setAttribute('position', new T.InterleavedBufferAttribute(i16, 3, 0, true)); g.setAttribute('normal', new T.InterleavedBufferAttribute(i8, 3, 8, true));
  g.setAttribute('aShade', new T.InterleavedBufferAttribute(u8, 4, 11, true)); g.setAttribute('aCloth', new T.InterleavedBufferAttribute(u8, 1, 15, true)); g.setAttribute('aBone', new T.InterleavedBufferAttribute(u8, 4, 16)); g.setAttribute('aPower', new T.InterleavedBufferAttribute(u8, 4, 20, true));
  if (info.dijelovi) g.setAttribute('uv', new T.InterleavedBufferAttribute(new T.InterleavedBuffer(new Uint16Array(buffer, 0, n * S / 2), S / 2), 2, 12, true));
  let at = n * S; const count = info.trouglova * 3; g.setIndex(new T.BufferAttribute(wide ? new Uint32Array(buffer, at, count) : new Uint16Array(buffer, at, count), 1)); at += Math.ceil(count * (wide ? 4 : 2) / 4) * 4;
  if (!bone) return { g };
  const bones = new T.DataTexture(new Float32Array(buffer, at, info.slika * info.kostiju * 12), info.kostiju * 3, info.slika, T.RGBAFormat, T.FloatType); bones.needsUpdate = true;
  return { g, bones };
}

/** Koža, tkanje, kosa i metal za lik izbliza. Slike su zajedničke za sve likove. */
const pictures = {};
async function picture(name, color) {
  return pictures[name] ??= new T.TextureLoader().loadAsync(`${DIR}${name}.webp`).then((t) => { t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; if (color) t.colorSpace = T.SRGBColorSpace; return t; });
}
const FEEL = { lan: [0.95, 0.5], vuna: [0.97, 0.9], barsun: [0.8, 0.7], kozac: [0.62, 0.8], kora: [0.95, 1], drvo: [0.8, 1], oko: [0.12, 0], kosa: [0.7, 0], gvozdje: [0.42, 0] };
async function surface([name, , , scale], have, share) {
  const kind = name.startsWith('obrva') ? 'obrva' : /^koza\d/.test(name) ? 'koza' : name, [rough, relief] = FEEL[kind] ?? [0.62, 0];
  const [map, normalMap] = await Promise.all([have.includes(name) ? picture(name, true) : null, relief && have.includes(`${name}_n`) ? picture(`${name}_n`) : null]);
  const m = new T.MeshStandardMaterial({ map, normalMap, roughness: rough, metalness: kind === 'gvozdje' ? 0.75 : 0, side: /^(koza|oko)$/.test(kind) ? T.FrontSide : T.DoubleSide, ...(kind === 'obrva' ? { transparent: true, depthWrite: false } : {}) });
  if (normalMap) m.normalScale.setScalar(relief);
  dress(m, { ...share, uTile: { value: scale } }, kind); return m;
}

/** Zajednički dio svih materijala: kosti, boja po tački i zaklonjenost neba. */
function dress(m, share, kind) {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, share);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${BONES}\nvarying vec4 vShade;${m.map ? '\nuniform float uTile;' : ''}`)
      .replace('#include <uv_vertex>', `#include <uv_vertex>\n${m.map ? 'vMapUv *= uTile;' : ''}${m.normalMap ? 'vNormalMapUv *= uTile;' : ''}`)
      .replace('#include <beginnormal_vertex>', 'mat3x4 rig = bones(); vShade = vec4(aShade.x, aShade.yzw * aShade.yzw * mix(vec3(1.), iLook.rgb, aCloth)); vec3 aim = normalize(vec4(normal, 0.) * rig); aim.xy = turned(aim.xy); vec3 objectNormal = around(aim);')
      .replace('#include <begin_vertex>', 'vec3 transformed = stands(rig) + iAt.xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vShade;')
      .replace('#include <map_fragment>', `${m.map ? '#include <map_fragment>\n' : ''}diffuseColor.rgb *= vShade.gba * mix(.62, 1., vShade.r);`)
      .replace('#include <aomap_fragment>', `float open = mix(.2, 1., vShade.r * vShade.r * (3. - 2. * vShade.r)); reflectedLight.indirectDiffuse *= open; reflectedLight.indirectSpecular *= open * ${kind === 'kosa' ? '.12; reflectedLight.directSpecular *= .6' : kind === 'oko' ? '1.' : '.5'};
        ${/^(lan|vuna|barsun)$/.test(kind) ? 'reflectedLight.directDiffuse += diffuseColor.rgb * pow(1. - saturate(dot(normal, normalize(vViewPosition))), 3.) * .10 * open * directionalLights[0].color;' : ''}`);
  };
  m.customProgramCacheKey = () => `ljudi-${kind}-${!!m.map}-${!!m.normalMap}`;
}

/** Ista mreža s manje trouglova za daljinu i sjenu: tačke u istoj kockici spoje se u jednu. */
function coarse(g, size, cell) {
  const p = g.attributes.position, seen = new Map(), to = new Uint32Array(p.count), k = size / cell, out = [], i = g.index.array;
  for (let j = 0; j < p.count; j++) { const key = `${Math.round(p.getX(j) * k)},${Math.round(p.getY(j) * k)},${Math.round(p.getZ(j) * k)}`; if (!seen.has(key)) seen.set(key, j); to[j] = seen.get(key); }
  const used = new Set();
  for (let j = 0; j < i.length; j += 3) {
    const a = to[i[j]], b = to[i[j + 1]], c = to[i[j + 2]]; if (a === b || b === c || a === c) continue;
    const key = [a, b, c].sort((x, y) => x - y).join(); if (used.has(key)) continue; used.add(key); out.push(a, b, c);
  }
  return new T.BufferAttribute(p.count > 65535 ? new Uint32Array(out) : new Uint16Array(out), 1);
}

/** Geometrija istog lika sa svojim popisom ljudi: blizu, daleko ili sjene. */
function crowd(g, index, room) {
  const q = new T.InstancedBufferGeometry(); q.setIndex(index); for (const k in g.attributes) q.setAttribute(k, g.attributes[k]);
  const list = [['iAt', 4], ['iClip', 4], ['iMix', 3], ['iLook', 4], ['iMore', 4]].map(([k, n]) => { const a = new T.InstancedBufferAttribute(new Float32Array(room * n), n); a.setUsage(T.DynamicDrawUsage); q.setAttribute(k, a); return a; });
  q.instanceCount = 0;
  return { q, clear() { q.instanceCount = 0; }, add(...v) { const i = q.instanceCount++; list.forEach((a, j) => a.set(v[j], i * a.itemSize)); }, done() { for (const a of list) a.needsUpdate = true; } };
}

let known = null;
/** `cast` je raspored; lik sa svojim `plan` (crtač kojim posjetilac hoda) sam kaže gdje je i šta radi. */
export async function ljudi({ sun, model, ground, camera, cast: all_ = CAST }) {
  const info = await (known ??= fetch(`${DIR}ljudi.json`).then((r) => r.json()).catch((e) => { known = null; throw e; })), group = new T.Group(), kinds = [...new Set(all_.map((a) => a.who))].filter((k) => info[k]), sets = [];
  const ahead = new T.Vector3(), ray = new T.Raycaster(), solid = []; model.traverse((o) => { if (o.isMesh) solid.push(o); });
  /** Visina poda: kamen, prag ili zemlja, šta je najviše ispod glave. */
  const floor = ([e, n, y]) => { if (y !== undefined) return y; const h = ground(e, n); ray.set(new T.Vector3(e, h + 2.4, -n), new T.Vector3(0, -1, 0)); ray.far = 3; const hit = ray.intersectObjects(solid, false)[0]; return Math.max(h, hit ? hit.point.y : -1e9); };
  await Promise.all(kinds.map(async (k) => {
    const r = await fetch(`${DIR}${k}.bin`); if (!r.ok) throw new Error(`${k}: ${r.status}`);
    const { g, bones } = person(info[k], await r.arrayBuffer(), true), cast = all_.filter((a) => a.who === k).map((a) => a.plan ? a : ({ ...a, ...(a.path ? { path: dense(a.path).map((p) => [p[0], p[1], floor(p)]) } : { at: [a.at[0], a.at[1], floor(a.at)] }) }));
    const near = crowd(g, g.index, cast.length), mid = crowd(g, coarse(g, info[k].mjera, 0.022), cast.length), far = crowd(g, coarse(g, info[k].mjera, 0.05), cast.length), under = crowd(g, mid.q.index, cast.length);
    const share = { tBones: { value: bones }, uSize: { value: info[k].mjera }, uNeck: { value: new T.Vector4(...info[k].vrat) } }, skin = new T.MeshStandardMaterial({ roughness: 0.86, side: T.DoubleSide }); dress(skin, share, 'daleko');
    for (const c of [near, mid, far]) { const body = new T.Mesh(c.q, skin); body.frustumCulled = false; body.receiveShadow = true; group.add(body); }
    const set = { cast, meet: cast.map((a) => { if (a.plan) return { at: (t) => a.plan(t, info[k].klipovi) }; const m = new Meeting(a, schedule(a, info[k].klipovi), info[k].klipovi); m.ground = ground; return m; }), now: [], near, mid, far, under, close: null };
    // Izbliza: ista osoba s tkanjem, kožom i kosom. Učitava se tek kad joj posjetilac priđe.
    let asked = false;
    set.approach = async () => {
      if (asked) return; asked = true;
      try {
        const q = info[k].blizu, [buffer, skins] = await Promise.all([fetch(`${DIR}${k}-blizu.bin`).then((x) => { if (!x.ok) throw new Error(x.status); return x.arrayBuffer(); }), Promise.all(q.dijelovi.map((d) => surface(d, info.slike, share)))]);
        const { g } = person(q, buffer), c = crowd(g, g.index, cast.length); q.dijelovi.forEach(([, from, count], i) => c.q.addGroup(from * 3, count * 3, i));
        const body = new T.Mesh(c.q, skins); body.frustumCulled = false; body.receiveShadow = true; group.add(body); set.close = c;
      } catch (e) { console.warn(`${k} izbliza:`, e); }
    };
    // Sjena na tlu: ista mreža spljoštena niz sunce. Uzima se tamnija od dvije boje, pa se ne udvostruči i ne vidi se tamo gdje je već hlad.
    const dark = new T.MeshBasicMaterial({ color: new T.Color().setRGB(0.27, 0.26, 0.23, T.SRGBColorSpace), toneMapped: false, fog: false, side: T.DoubleSide, transparent: true, depthWrite: false, blending: T.CustomBlending, blendEquation: T.MinEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
    dark.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, share, { uSun: { value: sun } });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${BONES}\nuniform vec3 uSun;`)
        .replace('#include <begin_vertex>', 'mat3x4 rig = bones(); vec3 transformed = stands(rig); vec2 slope = iMore.yz; transformed.xz -= uSun.xz * (transformed.y - dot(slope, transformed.xz)) / max(uSun.y - dot(slope, uSun.xz), .2) * iMix.z; transformed.y = dot(slope, transformed.xz) + .035; transformed += iAt.xyz;');
    };
    set.indoors = (on) => { if (on === set.within) return; set.within = on; if (on) dark.color.setRGB(0.1, 0.07, 0.045, T.SRGBColorSpace); else dark.color.setRGB(0.27, 0.26, 0.23, T.SRGBColorSpace); }; // u sobi nema sunca: sjena pada pod noge i topla je kao pod
    const shade = new T.Mesh(under.q, dark); shade.frustumCulled = false; shade.renderOrder = 1; group.add(shade);
    sets.push(set);
    for (const a of cast) if (a.log) { // panj ispred drvosječe
      const wood = new T.MeshStandardMaterial({ color: 0x6b4e33, roughness: 1 }), block = new T.Mesh(new T.CylinderGeometry(0.21, 0.24, 0.42, 14), wood), piece = new T.Mesh(new T.CylinderGeometry(0.07, 0.08, 0.34, 9), wood), y = a.look * Math.PI / 180;
      block.position.set(a.at[0] + Math.sin(y) * 1.02, a.at[2] + 0.2, -a.at[1] - Math.cos(y) * 1.02); piece.position.copy(block.position).setY(a.at[2] + 0.58); group.add(block, piece);
    }
  }));
  const lean = (p) => { const [e, n] = p, d = 0.35; return [(ground(e + d, n) - ground(e - d, n)) / (2 * d), (ground(e, n - d) - ground(e, n + d)) / (2 * d)]; };
  let was = null;
  return {
    group, sets, info,
    /** Gdje je ko u zadnjoj slici. */
    where: () => sets.flatMap(({ cast, now }) => cast.map((a, i) => ({ who: a.who, ...now[i] }))),
    /** Drži li straža posjetioca pred kapijom. */
    get shut() { return sets.some((s) => s.meet.some((m) => m.shut)); },
    animate(t, hero = null) {
      const dt = was === null ? 0 : Math.min(0.1, Math.max(0, t - was)); was = t;
      const eye = camera.position, close = Math.tan(camera.fov * Math.PI / 360) / Math.tan(Math.PI / 7.2); camera.getWorldDirection(ahead);
      for (const set of sets) {
        const { cast, meet, now, near, mid, far, under, close: full } = set, all = full ? [full, near, mid, far, under] : [near, mid, far, under];
        for (const c of all) c.clear();
        cast.forEach((a, i) => {
          const { p, yaw, a: f, b, k, head = 0, slope, hidden, inside } = now[i] = meet[i].at(t, dt, hero), x = p[0] - eye.x, y = p[2] - eye.y, z = -p[1] - eye.z, d = Math.hypot(x, y, z), seen = d * close;
          if (hidden || x * ahead.x + y * ahead.y + z * ahead.z < -4 || seen > 420) return; // iza kamere ili manji od nekoliko tačaka
          const v = [[p[0], p[2], -p[1], Math.PI - yaw], [f[0], f[1], b ? b[0] : 0, 0], [f[2], b ? k : 0, inside ? .15 : a.dark], [...(a.dye ?? WHITE), a.size ?? 1], [head, ...(inside ? [0, 0] : slope ?? (a.dark === 1 && seen < 60 ? lean(p) : [0, 0])), 0]];
          if (seen < 16) set.approach();
          (seen < 11 ? full ?? near : seen < 20 ? near : seen < 45 ? mid : far).add(...v); if (seen < 160) under.add(...v);
        });
        for (const c of all) c.done();
      }
    },
  };
}
