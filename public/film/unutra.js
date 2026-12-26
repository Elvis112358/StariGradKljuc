/**
 * Unutrašnjost za hod kroz grad: prolaz ulazne kapije i tri glavne kule (tools/unutra_1530.py), sa svjetlom izračunatim unaprijed.
 * Postoji samo dok posjetilac hoda. Tada se vrata otvore: zatvorena dna otvora nestanu iz snimljenih zidova, a tlo iz prolaza kapije.
 */
import * as T from 'three';
import { done } from './sazmi.js';
import { piece, picture } from './tvrdjava.js';
import { carved, reachOf, within } from './prohod.js';
import { fire } from '../svijet1530.js';

const DIR = 'film/unutra/', SIZE = { ognjiste: 0.62, zar: 0.3, baklja: 0.3, svijeca: 0.055 }, LIGHT = { ognjiste: 9, zar: 6, baklja: 6, svijeca: 2 };

/** Snimljena mreža s izrezanim otvorima; na rezu se nove tačke računaju iz starih, pa se slika ne pomjeri. Vraća null kad u njoj nema otvora. */
function opened(mesh, doors) {
  const g = mesh.geometry, data = g.attributes.position.data, W = data.stride, old = data.array, index = g.index.array, m = mesh.matrix.elements, s = m[0], near = reachOf(doors), keep = [], fresh = [];
  const place = (i) => { const o = i * W; return [old[o] * s + m[12], old[o + 2] * s + m[13], m[14] - old[o + 1] * s]; };
  let cut = false;
  for (let i = 0; i < index.length; i += 3) {
    const ids = [index[i], index[i + 1], index[i + 2]], [a, b, c] = ids.map(place), lo = (k) => Math.min(a[k], b[k], c[k]), hi = (k) => Math.max(a[k], b[k], c[k]);
    const hit = near(lo(0), hi(0), lo(1), hi(1), lo(2), hi(2)), left = hit && carved([a, b, c].map((p, k) => [...p, ...old.subarray(ids[k] * W, ids[k] * W + W)]), hit);
    if (!left) { keep.push(...ids); continue; }
    cut = true;
    for (const t of left) for (const p of t) { keep.push((old.length + fresh.length) / W); for (let k = 0; k < W; k++) fresh.push(Math.round(p[3 + k])); }
  }
  if (!cut) return null;
  const all = new Uint16Array(old.length + fresh.length); all.set(old); all.set(fresh, old.length);
  const v = new T.InterleavedBuffer(all, W), out = new T.BufferGeometry();
  for (const [name, q] of Object.entries(g.attributes)) out.setAttribute(name, new T.InterleavedBufferAttribute(v, q.itemSize, q.offset, q.normalized));
  out.setIndex(new T.BufferAttribute(Uint32Array.from(keep), 1)); out.boundingSphere = g.boundingSphere;
  return [mesh, g, out];
}

export async function unutra({ renderer, past, stone, scene, camera }) {
  const get = async (name, how) => { const r = await fetch(`${DIR}${name}`); if (!r.ok) throw new Error(`${name}: ${r.status}`); return r[how](); };
  const [{ otvori, vatre, portret, sobe }, info] = await Promise.all([get('otvori.json', 'json'), get('unutra.json', 'json')]), q = info.unutra;
  const o = { renderer, fine: true, aniso: Math.min(8, renderer.capabilities.getMaxAnisotropy()) }, gain = { value: new T.Vector3(2, 2, 2) };
  const [buffer, king, ...maps] = await Promise.all([get('unutra.bin', 'arrayBuffer'), new T.TextureLoader().loadAsync('film/kula/portret.webp').catch(() => null), ...Array.from({ length: q.slika }, (_, k) => picture(`${DIR}unutra-${k}.webp`, o))]);
  const all = new T.Group(); all.name = 'unutra'; all.visible = false;
  const walls = piece({ name: 'unutra', q, buffer, maps, masks: [], group: past.group, layers: past.layers, gain }).map(([mesh]) => mesh);
  all.add(...walls);
  if (king) { // portret kralja u glavnoj kuli visi i kad se u nju uđe pješke
    king.colorSpace = T.SRGBColorSpace; king.anisotropy = o.aniso;
    for (const [a, b, c, d] of portret) {
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([...a, ...b, ...c, ...d], 3)); g.setAttribute('uv', new T.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2)); g.setIndex([0, 1, 2, 0, 2, 3]);
      all.add(new T.Mesh(g, new T.MeshBasicMaterial({ map: king, side: T.DoubleSide, color: new T.Color(0.62, 0.56, 0.48) })));
    }
  }
  const flames = vatre.map(([x, z, y, kind]) => { const f = fire(); f.scale.setScalar(SIZE[kind]); f.position.set(x, y - SIZE[kind] * 0.45, z); all.add(f); return { f, x, y, z, kind }; });
  past.group.add(all);
  done();
  for (const t of maps) renderer.initTexture(t);
  await renderer.compileAsync(all, camera, scene).catch(() => {});

  const doors = otvori.filter((d) => !d[9]), dug = otvori.find((d) => d[9]); let shut = null;
  /** Otvori ili zatvori vrata u snimljenim zidovima. Ljubica i podgrađe nemaju otvora, pa ih se ne dira. */
  function doorsOpen(on) {
    if (on) { shut ??= stone.group.children.flatMap((b) => b.children).map((m) => opened(m, doors)).filter(Boolean); } for (const [m, was, cut] of shut ?? []) m.geometry = on ? cut : was;
  }
  const room = (x, y, z) => sobe.some((s) => within(s, x, y, z));
  return {
    open: otvori, extra: walls, room,
    show(on) { all.visible = on; doorsOpen(on); past.dig(on ? dug : null); if (!on) past.lamp(null); },
    /** Plamen u blizini gori, a najbliži obasja i samog crtača. */
    step(hero) {
      let best = null, near = 7;
      for (const q of flames) { const d = Math.hypot(q.x - hero.x, q.y - hero.y - 1.2, q.z - hero.z); q.f.visible = d < 26; if (hero.inside && d < near) { near = d; best = q; } }
      past.lamp(best && [best.x, best.y, best.z, LIGHT[best.kind]]);
    },
  };
}
