/**
 * Ljudi na oživljenoj tvrđavi: straža na bedemima, posao u dvorištu i posada u Taboru.
 * Tijela i odjeća su isti kao na snimljenim mjestima (tools/blender/hod.py), a kosti se pomjeraju na grafici.
 * Ko je gdje piše u raspored.js. Raspored, lica i boje su zamišljeni.
 */
import * as T from 'three';
import { CAST, schedule } from './raspored.js';

const DIR = 'film/ljudi/';

const BONES = /* glsl */`
  attribute vec4 aBone, aPower, aShade; attribute vec4 iAt, iClip; attribute vec3 iMix; uniform highp sampler2D tBones; uniform float uSize;
  mat3x4 one(float f, vec4 b, vec4 w){ mat3x4 m = mat3x4(0.); for (int i = 0; i < 4; i++) { if (w[i] <= 0.) continue; ivec2 q = ivec2(int(b[i] + .5) * 3, int(f + .5)); m += w[i] * mat3x4(texelFetch(tBones, q, 0), texelFetch(tBones, q + ivec2(1, 0), 0), texelFetch(tBones, q + ivec2(2, 0), 0)); } return m; }
  mat3x4 bones(){ vec4 b = aBone; mat3x4 a = one(iClip.x, b, aPower) * (1. - iMix.x) + one(iClip.y, b, aPower) * iMix.x; if (iMix.y > .001) a = a * (1. - iMix.y) + one(iClip.z, b, aPower) * iMix.y; return a; }
  vec3 around(vec3 v){ v = vec3(v.x, v.z, -v.y); float c = cos(iAt.w), s = sin(iAt.w); return vec3(c * v.x + s * v.z, v.y, -s * v.x + c * v.z); }`;

function person(info, buffer) {
  const g = new T.InstancedBufferGeometry(), n = info.tacaka, S = 24, wide = n > 65535;
  const i16 = new T.InterleavedBuffer(new Int16Array(buffer, 0, n * 12), 12), i8 = new T.InterleavedBuffer(new Int8Array(buffer, 0, n * S), S), u8 = new T.InterleavedBuffer(new Uint8Array(buffer, 0, n * S), S);
  g.setAttribute('position', new T.InterleavedBufferAttribute(i16, 3, 0, true)); g.setAttribute('normal', new T.InterleavedBufferAttribute(i8, 3, 8, true));
  g.setAttribute('aShade', new T.InterleavedBufferAttribute(u8, 4, 11, true)); g.setAttribute('aBone', new T.InterleavedBufferAttribute(u8, 4, 16)); g.setAttribute('aPower', new T.InterleavedBufferAttribute(u8, 4, 20, true));
  let at = n * S; const count = info.trouglova * 3; g.setIndex(new T.BufferAttribute(wide ? new Uint32Array(buffer, at, count) : new Uint16Array(buffer, at, count), 1)); at += Math.ceil(count * (wide ? 4 : 2) / 4) * 4;
  const bones = new T.DataTexture(new Float32Array(buffer, at, info.slika * info.kostiju * 12), info.kostiju * 3, info.slika, T.RGBAFormat, T.FloatType); bones.needsUpdate = true;
  return { g, bones };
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
  const list = [['iAt', 4], ['iClip', 4], ['iMix', 3]].map(([k, n]) => { const a = new T.InstancedBufferAttribute(new Float32Array(room * n), n); a.setUsage(T.DynamicDrawUsage); q.setAttribute(k, a); return a; });
  q.instanceCount = 0;
  return { q, clear() { q.instanceCount = 0; }, add(...v) { const i = q.instanceCount++; list.forEach((a, j) => a.set(v[j], i * a.itemSize)); }, done() { for (const a of list) a.needsUpdate = true; } };
}

export async function ljudi({ sun, model, ground, camera }) {
  const info = await (await fetch(`${DIR}ljudi.json`)).json(), group = new T.Group(), kinds = [...new Set(CAST.map((a) => a.who))].filter((k) => info[k]), sets = [];
  const ahead = new T.Vector3(), ray = new T.Raycaster(), solid = []; model.traverse((o) => { if (o.isMesh) solid.push(o); });
  /** Visina poda: kamen, prag ili zemlja, šta je najviše ispod glave. */
  const floor = ([e, n, y]) => { if (y !== undefined) return y; const h = ground(e, n); ray.set(new T.Vector3(e, h + 2.4, -n), new T.Vector3(0, -1, 0)); ray.far = 3; const hit = ray.intersectObjects(solid, false)[0]; return Math.max(h, hit ? hit.point.y : -1e9); };
  await Promise.all(kinds.map(async (k) => {
    const r = await fetch(`${DIR}${k}.bin`); if (!r.ok) throw new Error(`${k}: ${r.status}`);
    const { g, bones } = person(info[k], await r.arrayBuffer()), cast = CAST.filter((a) => a.who === k).map((a) => ({ ...a, ...(a.path ? { path: a.path.map((p) => [p[0], p[1], floor(p)]) } : { at: [a.at[0], a.at[1], floor(a.at)] }) }));
    const near = crowd(g, g.index, cast.length), mid = crowd(g, coarse(g, info[k].mjera, 0.022), cast.length), far = crowd(g, coarse(g, info[k].mjera, 0.05), cast.length), under = crowd(g, mid.q.index, cast.length);
    const share = { tBones: { value: bones }, uSize: { value: info[k].mjera } };
    const skin = new T.MeshStandardMaterial({ roughness: 0.86, side: T.DoubleSide });
    skin.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, share);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${BONES}\nvarying vec4 vShade;`)
        .replace('#include <beginnormal_vertex>', 'mat3x4 rig = bones(); vShade = aShade; vec3 objectNormal = around(normalize(vec4(normal, 0.) * rig));')
        .replace('#include <begin_vertex>', 'vec3 transformed = around(vec4(position * uSize, 1.) * rig) + iAt.xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vShade;').replace('#include <map_fragment>', 'diffuseColor.rgb = vShade.gba * vShade.gba * mix(.62, 1., vShade.r);')
        .replace('#include <aomap_fragment>', 'float open = vShade.r * vShade.r * (3. - 2. * vShade.r); reflectedLight.indirectDiffuse *= open; reflectedLight.indirectSpecular *= open * .5;');
    };
    for (const c of [near, mid, far]) { const body = new T.Mesh(c.q, skin); body.frustumCulled = false; body.receiveShadow = true; group.add(body); }
    // Sjena na tlu: ista mreža spljoštena niz sunce. Uzima se tamnija od dvije boje, pa se ne udvostruči i ne vidi se tamo gdje je već hlad.
    const dark = new T.MeshBasicMaterial({ color: new T.Color().setRGB(0.27, 0.26, 0.23, T.SRGBColorSpace), toneMapped: false, fog: false, side: T.DoubleSide, transparent: true, depthWrite: false, blending: T.CustomBlending, blendEquation: T.MinEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
    dark.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, share, { uSun: { value: sun } });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${BONES}\nuniform vec3 uSun;`)
        .replace('#include <begin_vertex>', 'mat3x4 rig = bones(); vec3 transformed = around(vec4(position * uSize, 1.) * rig); transformed.xz -= uSun.xz / max(uSun.y, .2) * transformed.y * iMix.z; transformed.y = .035; transformed += iAt.xyz;');
    };
    const shade = new T.Mesh(under.q, dark); shade.frustumCulled = false; shade.renderOrder = 1; group.add(shade);
    sets.push({ cast, plan: cast.map((a) => schedule(a, info[k].klipovi)), near, mid, far, under });
    for (const a of cast) if (a.log) { // panj ispred drvosječe
      const wood = new T.MeshStandardMaterial({ color: 0x6b4e33, roughness: 1 }), block = new T.Mesh(new T.CylinderGeometry(0.21, 0.24, 0.42, 14), wood), piece = new T.Mesh(new T.CylinderGeometry(0.07, 0.08, 0.34, 9), wood), y = a.look * Math.PI / 180;
      block.position.set(a.at[0] + Math.sin(y) * 1.02, a.at[2] + 0.2, -a.at[1] - Math.cos(y) * 1.02); piece.position.copy(block.position).setY(a.at[2] + 0.58); group.add(block, piece);
    }
  }));
  return {
    group, where: (t) => sets.flatMap(({ cast, plan }) => cast.map((a, i) => ({ who: a.who, ...plan[i](t) }))),
    animate(t) {
      const eye = camera.position, close = Math.tan(camera.fov * Math.PI / 360) / Math.tan(Math.PI / 7.2); camera.getWorldDirection(ahead);
      for (const { cast, plan, near, mid, far, under } of sets) {
        for (const c of [near, mid, far, under]) c.clear();
        cast.forEach((a, i) => {
          const { p, yaw, a: f, b, k } = plan[i](t), x = p[0] - eye.x, y = p[2] - eye.y, z = -p[1] - eye.z, d = Math.hypot(x, y, z), seen = d * close;
          if (x * ahead.x + y * ahead.y + z * ahead.z < -4 || seen > 420) return; // iza kamere ili manji od nekoliko tačaka
          const v = [[p[0], p[2], -p[1], Math.PI - yaw], [f[0], f[1], b ? b[0] : 0, 0], [f[2], b ? k : 0, a.dark]];
          (seen < 11 ? near : seen < 45 ? mid : far).add(...v); if (seen < 160) under.add(...v);
        });
        for (const c of [near, mid, far, under]) c.done();
      }
    },
  };
}
