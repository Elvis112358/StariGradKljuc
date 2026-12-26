/**
 * Prizor pretvoren u ono po čemu se hoda: zidovi, stepenice i podovi iz modela, stijena i tlo iz istih mreža koje se crtaju.
 * Pravi se u pregledniku kad posjetilac prvi put krene hodati, pa se uz model ne preuzima ništa novo.
 */
import * as T from 'three';
import { Relief, Solids, Walker, within } from './prohod.js';

const ROCK = /^(doksat|gromade|stijena|litica)/, NOTHING = /mrak|sjena|crvena/, ROOF = /slama|simla|sindra|crijep/;
const part = (o) => { let q = o, s = `${o.material?.name ?? ''} ${o.name}`; while ((q = q.parent) && q.name) s += ` ${q.name}`; return s; };

/** Tačke mreže u koordinatama prizora. */
function flat(o) {
  o.updateWorldMatrix(true, false);
  const p = o.geometry.attributes.position, xyz = new Float32Array(p.count * 3), v = new T.Vector3();
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); xyz[i * 3] = v.x; xyz[i * 3 + 1] = v.y; xyz[i * 3 + 2] = v.z; }
  const index = o.geometry.index?.array ?? Uint32Array.from({ length: p.count }, (_, i) => i);
  return { xyz, index, name: part(o) };
}
const soft = (k) => { const q = Math.min(1, Math.max(0, k)); return q * q * (3 - 2 * q); };
const rest = () => new Promise((ok) => setTimeout(ok));

/** river: [istok, sjever, visina vode, pola širine]; open: okviri prolaza; extra: mreže koje postoje samo dok se hoda. */
export async function worldToWalk({ past, river, open = [], extra = [], camp = [], bounds = { west: -200, east: 215, north: -215, south: 135 } }) {
  const relief = new Relief((x, z) => past.ground(x, -z), bounds), parts = [], soil = [];
  past.group.traverse((o) => { if (o.isMesh && o.name === 'tlo') soil.push(o); });
  for (const o of soil) relief.add(flat(o));
  await rest();
  for (const o of extra) parts.push({ ...flat(o), stand: true, own: true });
  for (const o of past.solid()) {
    const q = flat(o); if (NOTHING.test(q.name)) continue;
    if (ROCK.test(q.name.trim())) relief.add(q); else parts.push({ ...q, stand: !ROOF.test(q.name) });
  }
  for (const o of camp) parts.push({ ...flat(o), stand: false }); // šatori, konji i ljudi u logoru
  await rest();
  const solids = new Solids().build(parts, open.filter((d) => !d[9]));

  // Sana se može pregaziti: voda je na plićaku do pojasa, a hod je u njoj sporiji.
  const near = river.filter(([e, n]) => Math.abs(e - 200) < 700 && Math.abs(n - 100) < 700);
  const water = (x, z) => {
    let best = Infinity, y = 0;
    for (let i = 1; i < near.length; i++) {
      const [ax, an, ay, aw] = near[i - 1], [bx, bn, by, bw] = near[i], ex = bx - ax, ez = an - bn, L = ex * ex + ez * ez; if (L > 3600) continue;
      const k = Math.min(1, Math.max(0, ((x - ax) * ex + (z + an) * ez) / L)), d = Math.hypot(x - ax - ex * k, z + an - ez * k) - aw - (bw - aw) * k;
      if (d < best) { best = d; y = ay + (by - ay) * k; }
    }
    return { out: best, y };
  };
  const hole = (x, y, z) => open.some((d) => d[9] && within(d, x, y, z));
  const ground = (x, z) => {
    const g = relief.y(x, z); if (x < 150 || x > 520) return open.length && hole(x, g, z) ? -1e6 : g;
    const w = water(x, z); if (w.out > 6) return g;
    const t = soft((2 - w.out) / 3); return g + (w.y - 0.3 - 0.65 * Math.min(1, Math.max(0, -w.out / 5)) - g) * t;
  };
  return { solids, relief, ground, water, walker: (closed) => new Walker(solids, ground, closed) };
}
