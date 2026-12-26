// Lokalni sistem u metrima. Izvod i ograničenja: docs/GEODATA.md
//   ENU:      e = istok, n = sjever, h = visina (EGM2008)
//   Three.js: x = e, y = h − h0, z = −n   (bez vertikalnog preuveličavanja)
export const ORIGIN = { lat: 44.53768, lon: 16.78582 };

const A = 6378137, E2 = 0.0066943799901413165, RAD = Math.PI / 180;
const phi = ORIGIN.lat * RAD, s2 = Math.sin(phi) ** 2;
const N0 = A / Math.sqrt(1 - E2 * s2);
const M0 = (A * (1 - E2)) / (1 - E2 * s2) ** 1.5;

/** WGS84 → {e, n}. Red drugog stepena; unutar 3 km odstupa od tmerc projekcije manje od 0,5 m. */
export function toLocal(lat, lon) {
  const dp = (lat - ORIGIN.lat) * RAD, dl = (lon - ORIGIN.lon) * RAD;
  const e = N0 * Math.cos(phi) * dl - M0 * Math.sin(phi) * dp * dl;
  const n = M0 * dp + (N0 * Math.sin(phi) * Math.cos(phi) * dl * dl) / 2;
  return { e, n };
}

export const toScene = (e, n, h, h0) => [e, h - h0, -n];

export class HeightGrid {
  constructor(meta, buffer) {
    const view = new DataView(buffer);
    if (view.byteLength !== meta.size ** 2 * 2) throw new Error('Neispravna veličina mreže visina');
    this.meta = meta;
    this.h0 = meta.origin.h;
    this.data = Float32Array.from({ length: meta.size ** 2 }, (_, i) => view.getInt16(i * 2, true) * meta.scale);
  }

  /**
   * Apsolutna visina; izvan mreže vraća rubnu vrijednost. Interpolira po istim trouglovima
   * kao PlaneGeometry (dijagonala SI–JZ), da objekti leže tačno na prikazanoj površini.
   */
  heightAt(e, n) {
    const { size, step, half } = this.meta, max = size - 1;
    const clamp = (v) => Math.min(max, Math.max(0, v));
    const c = clamp((e + half) / step), r = clamp((half - n) / step);
    const c0 = Math.min(max - 1, Math.floor(c)), r0 = Math.min(max - 1, Math.floor(r));
    const u = c - c0, v = r - r0, d = this.data, i = r0 * size + c0;
    const nw = d[i], ne = d[i + 1], sw = d[i + size], se = d[i + size + 1];
    return u + v <= 1 ? nw + (ne - nw) * u + (sw - nw) * v : se + (sw - se) * (1 - u) + (ne - se) * (1 - v);
  }

  slopeAt(e, n, d = 20) {
    return Math.atan(Math.hypot(
      this.heightAt(e + d, n) - this.heightAt(e - d, n),
      this.heightAt(e, n + d) - this.heightAt(e, n - d)) / (2 * d));
  }

  y(e, n) { return this.heightAt(e, n) - this.h0; }
}

/**
 * Dolina za telefon: postojeća mreža od 20 m prevedena na `step` metara, sa koritom Sane usječenim po osi, nivou i širini
 * iz daljina1530.json. Isto usijecanje radi tools/build_1530_daljina.py za računar, pa telefon ne preuzima posebnu mrežu.
 * `sana` je niz [istok, sjever, nivo vode, polovina širine]; `patch` je kvadrat finog terena, u kojem korito već postoji.
 */
export function valley(grid, sana, patch, step = 10) {
  const { half } = grid.meta, size = (2 * half) / step + 1, d = new Float32Array(size * size), away = new Float32Array(size * size).fill(1e4), at = new Float32Array(size * size), wide = new Float32Array(size * size), REACH = 130;
  const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const cell = (v) => Math.min(size - 1, Math.max(0, v));
  for (let i = 1; i < sana.length; i++) {
    const [ax, ay, ah, aw] = sana[i - 1], [bx, by, bh, bw] = sana[i], dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy || 1;
    const c0 = cell(Math.floor((Math.min(ax, bx) - REACH + half) / step)), c1 = cell(Math.ceil((Math.max(ax, bx) + REACH + half) / step)), r0 = cell(Math.floor((half - Math.max(ay, by) - REACH) / step)), r1 = cell(Math.ceil((half - Math.min(ay, by) + REACH) / step));
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) {
      const e = c * step - half, n = half - r * step, t = Math.min(1, Math.max(0, ((e - ax) * dx + (n - ay) * dy) / L)), far = Math.hypot(e - ax - t * dx, n - ay - t * dy), k = r * size + c;
      if (far < away[k]) { away[k] = far; at[k] = ah + (bh - ah) * t; wide[k] = aw + (bw - aw) * t; }
    }
  }
  for (let r = 0; r < size; r++) for (let c = 0; c < size; c++) {
    const e = c * step - half, n = half - r * step, k = r * size + c, h = grid.y(e, n), far = away[k], w = wide[k];
    d[k] = h;
    if (far > REACH) continue;
    const out = Math.max(patch.west - e, e - patch.east, n - patch.north, patch.south - n), bed = at[k] - 1.7 + 3.3 * smooth(w - 3, w + 7, far);
    const cut = bed + (Math.max(h, at[k] + 0.8) - bed) * smooth(w + 5, w + 105, far) ** 0.8;
    d[k] = h + (cut - h) * Math.max(smooth(0, 90, out), smooth(w + 15, w + 4, far)); // uz fini teren vrijedi mreža na koju se on naslanja, samo se korito ne prekida
  }
  const made = Object.assign(Object.create(HeightGrid.prototype), { meta: { ...grid.meta, size, step }, h0: 0, data: d });
  /** Udaljenost od ruba vode, u metrima; daleko od rijeke je samo velik broj. */
  made.shore = (e, n) => { const k = cell(Math.round((half - n) / step)) * size + cell(Math.round((e + half) / step)); return away[k] - wide[k]; };
  return made;
}

/** Izbacuje tačke koje nijedan trougao ne koristi: razrijeđena mreža ih ima nekoliko puta više nego što treba. */
export function used(index, attributes) {
  const count = attributes[0].array.length / attributes[0].size, to = new Int32Array(count).fill(-1), from = [], next = new Uint32Array(index.length);
  for (let i = 0; i < index.length; i++) { const k = index[i]; if (to[k] < 0) { to[k] = from.length; from.push(k); } next[i] = to[k]; }
  return { index: next, arrays: attributes.map(({ array, size }) => { const a = new array.constructor(from.length * size); from.forEach((k, i) => { for (let j = 0; j < size; j++) a[i * size + j] = array[k * size + j]; }); return a; }) };
}

export function insidePolygon([x, y], ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

export function distanceToLine([x, y], line) {
  let best = Infinity;
  for (let i = 1; i < line.length; i++) {
    const [ax, ay] = line[i - 1], dx = line[i][0] - ax, dy = line[i][1] - ay;
    const t = Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)));
    best = Math.min(best, Math.hypot(x - ax - t * dx, y - ay - t * dy));
  }
  return best;
}

/**
 * Ravno tlo crta većim poljima (do `most` × `most`), a lomljenu stijenu punom mrežom. Polje se širi samo ako mu
 * visina, nagib i svjetlo odstupaju neprimjetno, a gdje je `fine` ostaje puna mreža. Rub polja prolazi kroz sve tačke koje koriste susjedi, pa nema pukotina.
 */
export function thin(g, cols, rows, tolerance, { bend = 0.05, hole = () => false, most = 4, fine = null } = {}) {
  const w = cols - 1, h = rows - 1, { position, normal, lit } = g.attributes, corner = new Uint8Array(cols * rows), leaves = [], index = [];
  const checks = [[position.array, 3, tolerance], [normal.array, 3, bend], [lit.array, 4, 14]];
  const flat = (c, r, s) => {
    // Uz ivicu mreže i uz rupu ostaje puna gustoća: tu se nastavlja druga mreža.
    for (let y = r - 1; y <= r + s; y++) for (let x = c - 1; x <= c + s; x++) if (x < 0 || y < 0 || x >= w || y >= h || hole(x, y)) return false;
    if (fine) for (let y = r; y <= r + s; y++) for (let x = c; x <= c + s; x++) if (fine(x, y)) return false;
    const q = [r * cols + c, r * cols + c + s, (r + s) * cols + c, (r + s) * cols + c + s];
    for (const [a, n, limit] of checks) for (let y = 0; y <= s; y++) for (let x = 0; x <= s; x++) for (let k = 0; k < n; k++) {
      const u = x / s, v = y / s;
      const even = (a[q[0] * n + k] * (1 - u) + a[q[1] * n + k] * u) * (1 - v) + (a[q[2] * n + k] * (1 - u) + a[q[3] * n + k] * u) * v;
      if (Math.abs(a[((r + y) * cols + c + x) * n + k] - even) > limit) return false;
    }
    return true;
  };
  const split = (c, r, s) => {
    if (c >= w || r >= h) return;
    if (s > 1 && !flat(c, r, s)) { const t = s / 2; split(c, r, t); split(c + t, r, t); split(c, r + t, t); split(c + t, r + t, t); return; }
    if (s === 1 && hole(c, r)) return;
    leaves.push([c, r, s]);
    for (const [x, y] of [[c, r], [c + s, r], [c, r + s], [c + s, r + s]]) corner[y * cols + x] = 1;
  };
  for (let r = 0; r < h; r += most) for (let c = 0; c < w; c += most) split(c, r, most);
  for (const [c, r, s] of leaves) {
    const a = r * cols + c, b = a + s * cols;
    if (s === 1) { index.push(a, b, a + 1, b, b + 1, a + 1); continue; }
    const ring = [], add = (i) => corner[i] && ring.push(i), mid = a + (s / 2) * cols + s / 2;
    for (let k = 0; k < s; k++) add(a + k * cols);
    for (let k = 0; k < s; k++) add(b + k);
    for (let k = 0; k < s; k++) add(b + s - k * cols);
    for (let k = 0; k < s; k++) add(a + s - k);
    ring.forEach((i, k) => index.push(mid, i, ring[(k + 1) % ring.length]));
  }
  g.setIndex(index);
  return g;
}

/** Dijeli tačke (x, y, z redom u `mid`) na prostorne grupe od najviše `limit`; vraća redne brojeve po grupi, poredane kao na ulazu. */
export function clusters(mid, limit) {
  const n = mid.length / 3, order = new Uint32Array(n), spare = new Uint32Array(n), out = [];
  for (let i = 0; i < n; i++) order[i] = i;
  const cut = (from, to) => {
    let axis = 0, size = -1, at = 0;
    for (let k = 0; k < 3; k++) {
      let low = Infinity, high = -Infinity, sum = 0;
      for (let i = from; i < to; i++) { const v = mid[order[i] * 3 + k]; if (v < low) low = v; if (v > high) high = v; sum += v; }
      if (high - low > size) { size = high - low; axis = k; at = sum / (to - from); }
    }
    if (to - from > limit && size > 0) {
      let a = from, b = 0;
      for (let i = from; i < to; i++) { const t = order[i]; if (mid[t * 3 + axis] < at) order[a++] = t; else spare[b++] = t; }
      order.set(spare.subarray(0, b), a);
      if (a > from && b) { cut(from, a); cut(a, to); return; }
    }
    out.push(order.slice(from, to));
  };
  if (n) cut(0, n);
  return out;
}

/** Trouglovi mreže podijeljeni po prostoru, da se ne crta ono što je iza kamere; `xyz` su koordinate tačaka. Uz svaki dio ide i njegov okvir. */
export function pieces(index, xyz, limit) {
  const mid = new Float32Array(index.length);
  for (let t = 0; t < index.length; t += 3) for (let k = 0; k < 3; k++) mid[t + k] = (xyz[index[t] * 3 + k] + xyz[index[t + 1] * 3 + k] + xyz[index[t + 2] * 3 + k]) / 3;
  return clusters(mid, limit).map((list) => {
    const part = new Uint32Array(list.length * 3), low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < part.length; i++) {
      const p = part[i] = index[list[(i / 3) | 0] * 3 + (i % 3)];
      for (let k = 0; k < 3; k++) { const v = xyz[p * 3 + k]; if (v < low[k]) low[k] = v; if (v > high[k]) high[k] = v; }
    }
    return { index: part, low, high };
  });
}
