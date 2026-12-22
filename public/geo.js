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
