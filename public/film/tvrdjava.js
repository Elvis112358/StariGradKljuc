/** Snimljena tvrđava: ista mreža kao u modelu, a na njoj svjetlo i kamen izračunati unaprijed (tools/film/peci.py).
 *  Zato se može obilaziti sa svih strana. Vrijedi za jutarnje svjetlo; u zalazak ostaje model iz svijet1530.js. */
import * as T from 'three';
import { compressed, done } from './sazmi.js';

const DIR = 'film/tvrdjava/';

export async function picture(url, { renderer, aniso, fine = false }) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const blob = await r.blob(), seven = fine && renderer.extensions.has('EXT_texture_compression_bptc'), small = seven || renderer.extensions.has('WEBGL_compressed_texture_s3tc');
  let t;
  if (small) { const levels = await compressed(blob, seven); t = new T.CompressedTexture(levels, levels[0].width, levels[0].height, seven ? T.RGBA_BPTC_Format : T.RGB_S3TC_DXT1_Format); t.onUpdate = () => { t.mipmaps.length = 0; t.onUpdate = null; }; } else {
    const im = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    t = new T.Texture(im); t.flipY = false; t.generateMipmaps = true; t.onUpdate = () => { im.close(); t.onUpdate = null; };
  }
  t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = aniso; t.needsUpdate = true;
  return t;
}

/** Boja je već obasjana, pa se crta bez svjetala; ostaju izmaglica i ton kao u ostatku prizora. */
function surface({ map, mask, near, rock, range, gain, zone, lod, wave }) {
  const m = new T.MeshBasicMaterial({ side: T.DoubleSide });
  if (zone?.rub) { m.transparent = true; m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -6; m.defines = { RUB: zone.rub.toFixed(1) }; }
  if (near) m.defines = { ...m.defines, OSTRO: lod.toFixed(2) };
  if (rock) m.defines = { ...m.defines, STIJENA: rock[1].toFixed(2), JACINA: rock[2].toFixed(2) };
  if (wave) { m.defines = { ...m.defines, TALAS: 1 }; Object.assign(m, { polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -8 }); }
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uWave: wave, tBaked: { value: map }, tOther: { value: mask }, tNear: { value: near }, tRock: { value: rock?.[0] }, uRange: { value: range }, uGain: gain, uZone: { value: new T.Vector4(...(zone?.okvir ?? [0, 0, 0, 0])) } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vBaked; varying vec3 vPlace; attribute vec2 baked;\n#ifdef OSTRO\nvarying vec2 vTile; attribute vec2 tile;\n#endif').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBaked = baked; vPlace = (modelMatrix * vec4(position, 1.)).xyz;\n#ifdef OSTRO\nvTile = tile * float(PONAVLJANJE);\n#endif');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vBaked; varying vec3 vPlace; uniform vec4 uZone; uniform sampler2D tBaked; uniform float uRange; uniform vec3 uGain;\n#ifdef OSTRO\nvarying vec2 vTile; uniform sampler2D tNear, tOther;\nvec3 crisp(vec2 q) { vec3 a = (texture2D(tNear, q).rgb + .02) / (textureLod(tNear, q, OSTRO).rgb + .02); return mix(vec3(dot(a, vec3(.3, .6, .1))), a, .35); }\n#endif\n#ifdef STIJENA\nprecision highp sampler2DArray; uniform sampler2DArray tRock;\n#endif\n#ifdef TALAS\nuniform vec4 uWave;\n#endif')
      .replace('#include <map_fragment>', `vec3 light = texture2D(tBaked, vBaked).rgb; diffuseColor.rgb = light * light * uRange * uGain;
      #ifdef OSTRO
        // Izbliza je ispečena slika mekana: sitno se dodaje iz snimka istog kamena, na istom mjestu.
        diffuseColor.rgb *= clamp(mix(crisp(vTile), crisp(vTile + vec2(.37, .43)), step(.5, texture2D(tOther, vBaked).r)), .35, 2.4);
      #endif
      #ifdef STIJENA
        // Na stijeni zrno krečnjaka iz tla prizora; samo svjetlina, pa mahovina i trava zadržavaju boju.
        vec3 face = pow(abs(normalize(cross(dFdx(vPlace), dFdy(vPlace)))), vec3(4.)), grain = vPlace / STIJENA; face /= face.x + face.y + face.z;
        vec3 rough = face.x * texture(tRock, vec3(grain.zy, 3.)).rgb + face.y * texture(tRock, vec3(grain.xz, 3.)).rgb + face.z * texture(tRock, vec3(grain.xy, 3.)).rgb;
        diffuseColor.rgb *= clamp(pow(dot(rough, vec3(.33)) / dot(textureLod(tRock, vec3(.5, .5, 3.), 10.).rgb, vec3(.33)), JACINA), .45, 1.9);
      #endif
      #ifdef TALAS
        // Snimljeni kamen se širi preko modela od klika prema van; na čelu je topla svijetla ivica.
        float ahead = distance(vPlace, uWave.xyz) - uWave.w + sin(vPlace.x * 1.7 + vPlace.y * 2.3) * .5 + sin(vPlace.z * 2.9 - vPlace.y) * .3;
        if (ahead > 0.) discard;
        diffuseColor.rgb += vec3(1.5, .82, .28) * (exp(ahead * 1.6) * .9 + exp(ahead * .22) * .12);
      #endif
      #ifdef RUB
        vec2 side = min(vec2(vPlace.x - uZone.x, -vPlace.z - uZone.z), vec2(uZone.y - vPlace.x, uZone.w + vPlace.z));
        diffuseColor.a = smoothstep(0., RUB, min(side.x, side.y));
        if (diffuseColor.a < .01) discard;
      #endif`);
  };
  return m;
}

/** Mreže jednog snimljenog dijela: iz niza brojeva u `buffer`, po jedna za svaku sliku i svaki snimak kamena. Vraća [mreža, materijal, materijal za pretapanje]. */
export function piece({ name, q, buffer, maps, masks, group, layers, gain, wave }) {
  const photos = {}, W = 7, mine = [];
  group.traverse((m) => { const t = m.isMesh && m.material.map, n = t && /([a-z]+)\.webp/.exec(t.image?.src ?? '')?.[1]; if (n) photos[n] = t; });
  const count = q.dijelovi.reduce((s, p) => s + p.tacaka, 0), s = q.korak;
  let at = 0, from = Math.ceil(count * W * 2 / 4) * 4;
  for (const p of q.dijelovi) {
    const v = new T.InterleavedBuffer(new Uint16Array(buffer, at, p.tacaka * W), W), g = new T.BufferGeometry(), near = photos[p.snimak];
    g.setAttribute('position', new T.InterleavedBufferAttribute(v, 3, 0)); g.setAttribute('baked', new T.InterleavedBufferAttribute(v, 2, 3, true)); g.setAttribute('tile', new T.InterleavedBufferAttribute(v, 2, 5, true));
    g.setIndex(new T.BufferAttribute(new Uint32Array(buffer, from, p.trouglova * 3), 1));
    at += p.tacaka * W * 2; from += p.trouglova * 12;
    // Klesani kamen na uglovima ima isto zrno kao stijena, samo sitnije.
    const look = { map: maps[p.slika], mask: masks[p.slika] ?? null, near, rock: q.umjesto.okvir ? [layers.col, 2.6, 0.9] : p.snimak === 'malter' && p.metara === 2 ? [layers.col, 1.1, 0.7] : null, range: q.raspon, gain, zone: q.umjesto, lod: near ? Math.log2(near.image.width / (p.metara * q.gustoca)) : 0 }, m = surface(look), moving = wave ? surface({ ...look, wave }) : m;
    for (const x of new Set([m, moving])) x.defines = { ...x.defines, PONAVLJANJE: q.ponavljanje.toFixed(5) };
    const mesh = new T.Mesh(g, m);
    // Mreža je u metrima istok, sjever, visina; prizor ima visinu gore, a sjever prema -z.
    mesh.matrix.set(s, 0, 0, q.od[0], 0, 0, s, q.od[2], 0, -s, 0, -q.od[1], 0, 0, 0, 1);
    mesh.matrixAutoUpdate = false; mesh.name = `${name}-${p.slika}`;
    g.computeBoundingSphere(); mine.push([mesh, m, moving]);
  }
  return mine;
}

const GHOST = new T.MeshBasicMaterial({ colorWrite: false, depthWrite: false });

/** Plohe modela koje snimak zamjenjuje idu u poseban predmet: ne vide se, ali i dalje bacaju sjenu i hvataju klik. */
function replaced(model, { ime, krug, dio, okvir = dio, rub = 0 }) {
  const like = new RegExp(`^(${ime})`), out = [], v = new T.Vector3(), c = new T.Vector3(), found = [];
  model.traverse((o) => { if (!o.isMesh) return; for (let q = o; q && q !== model; q = q.parent) if (like.test(q.name)) { found.push(o); return; } });
  for (const o of found) {
    const { index, attributes: { position: p } } = o.geometry, inside = [], rest = [];
    o.updateWorldMatrix(true, false);
    for (let i = 0; i < index.count; i += 3) {
      c.set(0, 0, 0);
      for (let k = 0; k < 3; k++) c.add(v.fromBufferAttribute(p, index.getX(i + k)));
      c.multiplyScalar(1 / 3).applyMatrix4(o.matrixWorld);
      const e = c.x, n = -c.z, hit = krug ? Math.hypot(e - krug[0], n - krug[1]) < krug[2] : okvir ? e > okvir[0] + rub && e < okvir[1] - rub && n > okvir[2] + rub && n < okvir[3] - rub : true;
      (hit ? inside : rest).push(index.getX(i), index.getX(i + 1), index.getX(i + 2));
    }
    if (!inside.length) continue;
    const cut = (list) => { const g = new T.BufferGeometry(); for (const [n, a] of Object.entries(o.geometry.attributes)) g.setAttribute(n, a); g.setIndex(list); g.boundingSphere = o.geometry.boundingSphere; return g; };
    if (rest.length) { const copy = o.clone(false); copy.geometry = cut(rest); o.parent.add(copy); o.geometry = cut(inside); }
    out.push([o, o.material]);
  }
  return out;
}

export async function tvrdjava({ renderer, group, layers, scene, camera, redraw }) {
  const info = await (await fetch(`${DIR}tvrdjava.json`)).json(), gain = { value: new T.Vector3(2, 2, 2) }, all = new T.Group(), old = [], wave = { value: new T.Vector4(0, 0, 0, 0) }, skins = [];
  all.visible = false; group.add(all);
  let run = null;
  const o = { renderer, aniso: Math.min(8, renderer.capabilities.getMaxAnisotropy()) };
  const load = async ([name, q]) => {
    const all3 = (end) => Promise.all(Array.from({ length: q.slika }, (_, k) => picture(`${DIR}${name}-${k}${end}.webp`, o)));
    const [buffer, maps, masks] = await Promise.all([fetch(`${DIR}${name}.bin`).then((r) => { if (!r.ok) throw new Error(`${name}: ${r.status}`); return r.arrayBuffer(); }), all3(''), q.maska ? all3('-m') : []]);
    const mine = piece({ name, q, buffer, maps, masks, group, layers, gain, wave });
    for (const t of [...maps, ...masks]) renderer.initTexture(t);
    const box = new T.Group(); box.add(...mine.map((s) => s[0]));
    for (const k of [1, 2]) { for (const s of mine) s[0].material = s[k]; await renderer.compileAsync(box, camera, scene).catch(() => {}); } // da prvi klik ne zastane
    while (run) await new Promise((ok) => setTimeout(ok, 300)); // usred pretapanja se ništa ne dodaje
    const was = replaced(group, q.umjesto);
    old.push(...was); skins.push(...mine); all.add(box);
    for (const s of mine) s[0].material = s[1];
    if (all.visible) for (const [o] of was) o.material = GHOST;
  };
  const parts = Object.entries(info), later = parts.filter(([, q]) => q.umjesto.kasnije);
  await Promise.all(parts.filter(([, q]) => !q.umjesto.kasnije).map(load));
  // Ljubica i podgrađe stižu poslije tvrđave, jedno po jedno, da prvi klik ne čeka na njih.
  const rest = (async () => { for (const p of later) await load(p).catch((e) => console.warn(e)); done(); redraw?.(); })();
  const show = (on) => { all.visible = on; for (const [o, m] of old) o.material = on ? GHOST : m; for (const s of skins) s[0].material = s[1]; };
  show(false);
  return {
    group: all, gain, rest, get shown() { return all.visible; },
    show(on) { run = null; show(on); },
    /** Pretopi model u snimak (ili nazad) u krugu koji se širi od `from`. */
    reveal(on, from) {
      if (on === all.visible && !run) return;
      wave.value.set(...from, wave.value.w); for (const [o, m] of old) o.material = m; for (const s of skins) s[0].material = s[2]; all.visible = true;
      run = { on, t: run ? 1 - run.t : 0, time: on ? 3.4 : 1.3 };
    },
    /** Vraća true dok traje pretapanje. */
    tick(dt) {
      if (!run) return false;
      run.t = Math.min(1, run.t + dt / run.time); const k = run.on ? run.t : 1 - run.t; wave.value.w = 330 * k ** 1.9;
      if (run.t === 1) { const { on } = run; run = null; show(on); }
      return true;
    },
  };
}
