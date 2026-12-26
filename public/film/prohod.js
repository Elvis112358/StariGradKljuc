/**
 * Kuda se može hodati: tlo i trouglovi modela, razvrstani po poljima od jednog metra.
 * Bez grafike, da se može provjeriti u testu. Koordinate su kao u prizoru: x istok, y visina, z = −sjever.
 */
const CRACK = [[0.04, 0], [-0.04, 0], [0, 0.04], [0, -0.04]];
export const BODY = { wide: 0.27, tall: 1.72, step: 0.5, drop: 1.0 };

/** Okvir otvora (vrata, prolaz): model unutar njega se ne crta i ne smeta. [x, z, smjer x, smjer z, pola širine, naprijed, nazad, dno, vrh] */
export const within = (b, x, y, z) => {
  const u = (x - b[0]) * b[2] + (z - b[1]) * b[3], v = (x - b[0]) * -b[3] + (z - b[1]) * b[2];
  return Math.abs(v) <= b[4] && u >= -b[5] && u <= b[6] && y >= b[7] && y <= b[8];
};

/** Ono što od trougla ostane kad se iz njega izreže okvir. Vrh je [x, y, z, ...ostalo]; ostalo se računa po istoj mjeri. Vraća null kad ga okvir ne dira. */
export function carve(tri, box) {
  const side = (p) => { const u = (p[0] - box[0]) * box[2] + (p[2] - box[1]) * box[3], v = (p[0] - box[0]) * -box[3] + (p[2] - box[1]) * box[2]; return [box[4] - v, v + box[4], u + box[5], box[6] - u, p[1] - box[7], box[8] - p[1]]; };
  let cur = tri.map((p) => [p, side(p)]); const rest = [];
  for (let k = 0; k < 6; k++) if (cur.every(([, s]) => s[k] <= 1e-6)) return null;
  for (let k = 0; k < 6; k++) {
    const into = [], out = [];
    for (let i = 0; i < cur.length; i++) {
      const a = cur[i], b = cur[(i + 1) % cur.length], ha = a[1][k], hb = b[1][k];
      if (ha >= 0) into.push(a); if (ha <= 0) out.push(a);
      if ((ha > 0 && hb < 0) || (ha < 0 && hb > 0)) { const t = ha / (ha - hb), mix = (p, q) => p.map((v, j) => v + (q[j] - v) * t), m = [mix(a[0], b[0]), mix(a[1], b[1])]; m[1][k] = 0; into.push(m); out.push(m); }
    }
    if (into.length < 3) return null;
    if (out.length > 2) rest.push(out);
    cur = into;
  }
  return rest.flatMap((q) => q.slice(2).map((_, i) => [q[0][0], q[i + 1][0], q[i + 2][0]]));
}
/** Isto za više okvira redom. */
export function carved(tri, boxes) {
  let list = null;
  for (const b of boxes) { const next = []; let cut = false; for (const t of list ?? [tri]) { const r = carve(t, b); if (r) { cut = true; next.push(...r); } else next.push(t); } if (cut) list = next; }
  return list;
}
/** Koji okviri mogu dodirnuti trougao: brza provjera po uspravnom kvadru oko okvira. */
export const reachOf = (boxes) => {
  const q = boxes.map((b) => { const w = Math.max(b[5], b[6]) + b[4]; return [b[0] - w, b[0] + w, b[7], b[8], b[1] - w, b[1] + w]; });
  return (x0, x1, y0, y1, z0, z1) => { let hit = null; for (let i = 0; i < q.length; i++) { const c = q[i]; if (x1 > c[0] && x0 < c[1] && y1 > c[2] && y0 < c[3] && z1 > c[4] && z0 < c[5]) (hit ??= []).push(boxes[i]); } return hit; };
};

/** Trouglovi u jednom nizu, a uz svako polje popis onih koji ga dodiruju. Dio s `stand: false` (krov) smeta, ali se po njemu ne hoda. */
export class Solids {
  constructor(cell = 1) { this.cell = cell; this.soup = new Float32Array(0); this.count = 0; }

  /** parts: [{ xyz, index }] u koordinatama prizora; doors: okviri otvora, izrežu se iz svega osim dijelova s `own` (sobe iza tih vrata). */
  build(parts, doors = []) {
    let n = 0; for (const p of parts) n += p.index.length / 3;
    const near = reachOf(doors), spare = [];
    if (doors.length) parts = parts.map((p) => {
      if (p.own) return p;
      const keep = [], { xyz, index } = p, xs = [];
      for (let i = 0; i < index.length; i += 3) {
        const [a, b, c] = [index[i] * 3, index[i + 1] * 3, index[i + 2] * 3], lo = (o) => Math.min(xyz[a + o], xyz[b + o], xyz[c + o]), hi = (o) => Math.max(xyz[a + o], xyz[b + o], xyz[c + o]);
        const hit = near(lo(0), hi(0), lo(1), hi(1), lo(2), hi(2)), left = hit && carved([a, b, c].map((o) => [xyz[o], xyz[o + 1], xyz[o + 2]]), hit);
        if (left) xs.push(...left.flat(2)); else keep.push(index[i], index[i + 1], index[i + 2]);
      }
      if (xs.length) { spare.push({ xyz: xs, index: Uint32Array.from({ length: xs.length / 3 }, (_, i) => i), stand: p.stand }); n += xs.length / 9; }
      return { ...p, index: keep };
    }).concat(spare);
    const s = new Float32Array(n * 9), firm = new Uint8Array(n); let k = 0;
    let west = Infinity, east = -Infinity, north = Infinity, south = -Infinity;
    for (const { xyz, index, stand = true } of parts) for (let i = 0; i < index.length; i += 3) {
      const a = index[i] * 3, b = index[i + 1] * 3, c = index[i + 2] * 3;
      for (const [j, o] of [[0, a], [3, b], [6, c]]) {
        const x = s[k + j] = xyz[o], z = s[k + j + 2] = xyz[o + 2]; s[k + j + 1] = xyz[o + 1];
        if (x < west) west = x; if (x > east) east = x; if (z < north) north = z; if (z > south) south = z;
      }
      firm[k / 9] = stand ? 1 : 0; k += 9;
    }
    this.firm = firm; this.soup = s; this.count = k / 9;
    if (!this.count) return this;
    this.west = west; this.north = north; this.cols = Math.floor((east - west) / this.cell) + 1; this.rows = Math.floor((south - north) / this.cell) + 1;
    const first = new Uint32Array(this.cols * this.rows + 1), each = (f) => {
      for (let t = 0; t < k; t += 9) {
        const c0 = this.col(Math.min(s[t], s[t + 3], s[t + 6])), c1 = this.col(Math.max(s[t], s[t + 3], s[t + 6])), r0 = this.row(Math.min(s[t + 2], s[t + 5], s[t + 8])), r1 = this.row(Math.max(s[t + 2], s[t + 5], s[t + 8]));
        for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) f(r * this.cols + c, t);
      }
    };
    each((q) => { first[q + 1]++; });
    for (let q = 0; q < first.length - 1; q++) first[q + 1] += first[q];
    const list = new Uint32Array(first.at(-1)), at = first.slice();
    each((q, t) => { list[at[q]++] = t; });
    this.first = first; this.list = list; this.seen = new Uint32Array(this.count); this.turn = 0;
    return this;
  }

  col(x) { return Math.min(this.cols - 1, Math.max(0, Math.floor((x - this.west) / this.cell))); }
  row(z) { return Math.min(this.rows - 1, Math.max(0, Math.floor((z - this.north) / this.cell))); }

  /** Svaki trougao čije polje dodiruje zadani pravougaonik, po jednom. */
  around(x0, z0, x1, z1, f) {
    if (!this.count || x1 < this.west || z1 < this.north || x0 > this.west + this.cols * this.cell || z0 > this.north + this.rows * this.cell) return;
    const turn = ++this.turn, c1 = this.col(x1), r1 = this.row(z1);
    for (let r = this.row(z0); r <= r1; r++) for (let c = this.col(x0); c <= c1; c++) {
      const q = r * this.cols + c;
      for (let i = this.first[q]; i < this.first[q + 1]; i++) { const t = this.list[i]; if (this.seen[t / 9] !== turn) { this.seen[t / 9] = turn; f(t); } }
    }
  }

  /** Visina svih ploha tačno iznad ili ispod tačke; `flat` traži da se po plohi može stajati. */
  levels(x, z, f) {
    const s = this.soup;
    this.around(x, z, x, z, (t) => {
      const ax = s[t], az = s[t + 2], bx = s[t + 3] - ax, bz = s[t + 5] - az, cx = s[t + 6] - ax, cz = s[t + 8] - az, d = bx * cz - bz * cx;
      if (Math.abs(d) < 1e-9) return;
      const px = x - ax, pz = z - az, u = (px * cz - pz * cx) / d, v = (bx * pz - bz * px) / d;
      if (u < -1e-5 || v < -1e-5 || u + v > 1.00001) return;
      const by = s[t + 4] - s[t + 1], cy = s[t + 7] - s[t + 1], nx = by * cz - bz * cy, nz = bx * cy - by * cx;
      f(s[t + 1] + u * by + v * cy, this.firm[t / 9] ? Math.abs(d) / Math.hypot(d, nx, nz) : 0);
    });
  }

  /** Najviša ploha po kojoj se može stajati, a nije viša od `top`. */
  floor(x, z, top) { let best = -Infinity; this.levels(x, z, (y, flat) => { if (flat > 0.62 && y <= top && y > best) best = y; }); return best; }

  /** Najniža prepreka iznad `from`. */
  ceiling(x, z, from) { let best = Infinity; this.levels(x, z, (y) => { if (y >= from && y < best) best = y; }); return best; }

  /** Istisne uspravan valjak iz zidova. Vraća [x, z, koliko je ostalo zarobljeno]. */
  push(x, z, low, high, wide) {
    const s = this.soup, poly = new Float64Array(24), next = new Float64Array(24); let deep = 0;
    for (let round = 0; round < 4; round++) {
      let bx = 0, bz = 0, worst = 0;
      this.around(x - wide, z - wide, x + wide, z + wide, (t) => {
        const y0 = s[t + 1], y1 = s[t + 4], y2 = s[t + 7];
        if ((y0 <= low && y1 <= low && y2 <= low) || (y0 >= high && y1 >= high && y2 >= high)) return;
        let n = 3; for (let i = 0; i < 9; i++) poly[i] = s[t + i];
        n = cut(poly, n, next, low, 1); n = cut(next, n, poly, high, -1);
        if (n < 2) return;
        let near = Infinity, cx = 0, cz = 0, area = 0, inside = true, sign = 0;
        for (let i = 0; i < n; i++) {
          const a = i * 3, b = ((i + 1) % n) * 3, ax = poly[a], az = poly[a + 2], ex = poly[b] - ax, ez = poly[b + 2] - az, L = ex * ex + ez * ez;
          const k = L ? Math.min(1, Math.max(0, ((x - ax) * ex + (z - az) * ez) / L)) : 0, qx = ax + ex * k, qz = az + ez * k, d = (x - qx) ** 2 + (z - qz) ** 2;
          if (d < near) { near = d; cx = qx; cz = qz; }
          const side = ex * (z - az) - ez * (x - ax); area += poly[a] * poly[b + 2] - poly[b] * poly[a + 2];
          if (Math.abs(side) > 1e-9) { if (!sign) sign = Math.sign(side); else if (sign !== Math.sign(side)) inside = false; }
        }
        near = Math.sqrt(near);
        const covered = inside && Math.abs(area) > 1e-4, over = covered ? near + wide : wide - near;
        if (over <= 1e-4 || over <= worst || near < 1e-7) { if (near < 1e-7 && wide > worst) worst = wide; return; }
        const k = (covered ? -1 : 1) / near; worst = over; bx = (x - cx) * k; bz = (z - cz) * k;
      });
      deep = worst;
      if (worst <= 1e-3 || (!bx && !bz)) break;
      x += bx * worst; z += bz * worst;
    }
    return [x, z, deep];
  }

  /** Koliko daleko se vidi od tačke u smjeru, najviše `far`. */
  ray(ox, oy, oz, dx, dy, dz, far) {
    if (!this.count) return far;
    const s = this.soup; let best = far;
    const hit = (t) => {
      const ax = s[t], ay = s[t + 1], az = s[t + 2], e1x = s[t + 3] - ax, e1y = s[t + 4] - ay, e1z = s[t + 5] - az, e2x = s[t + 6] - ax, e2y = s[t + 7] - ay, e2z = s[t + 8] - az;
      const px = dy * e2z - dz * e2y, py = dz * e2x - dx * e2z, pz = dx * e2y - dy * e2x, det = e1x * px + e1y * py + e1z * pz;
      if (Math.abs(det) < 1e-10) return;
      const tx = ox - ax, ty = oy - ay, tz = oz - az, u = (tx * px + ty * py + tz * pz) / det; if (u < 0 || u > 1) return;
      const qx = ty * e1z - tz * e1y, qy = tz * e1x - tx * e1z, qz = tx * e1y - ty * e1x, v = (dx * qx + dy * qy + dz * qz) / det; if (v < 0 || u + v > 1) return;
      const d = (e2x * qx + e2y * qy + e2z * qz) / det; if (d > 1e-4 && d < best) best = d;
    };
    const len = Math.hypot(dx, dz), n = Math.max(1, Math.ceil((far * len) / this.cell));
    for (let i = 0; i < n; i++) {
      const a = (far * i) / n, b = (far * (i + 1)) / n; if (a > best) break;
      this.around(Math.min(ox + dx * a, ox + dx * b), Math.min(oz + dz * a, oz + dz * b), Math.max(ox + dx * a, ox + dx * b), Math.max(oz + dz * a, oz + dz * b), hit);
    }
    return best;
  }
}

/** Dio mnogougla iznad (`way` 1) ili ispod (−1) zadane visine. */
function cut(from, n, to, level, way) {
  let m = 0;
  for (let i = 0; i < n; i++) {
    const a = i * 3, b = ((i + 1) % n) * 3, ha = (from[a + 1] - level) * way, hb = (from[b + 1] - level) * way;
    if (ha >= 0) { to[m++] = from[a]; to[m++] = from[a + 1]; to[m++] = from[a + 2]; }
    if ((ha > 0 && hb < 0) || (ha < 0 && hb > 0)) { const k = ha / (ha - hb); to[m++] = from[a] + (from[b] - from[a]) * k; to[m++] = level; to[m++] = from[a + 2] + (from[b + 2] - from[a + 2]) * k; }
  }
  return m / 3;
}

/** Vrh stijene i tla iz istih trouglova koji se crtaju: police i komadi koji strše preko visinske mreže tako nose tijelo. */
export class Relief {
  constructor(base, { west, east, north, south, step = 0.25 }) { Object.assign(this, { base, west, north, step }); this.cols = Math.round((east - west) / step) + 1; this.rows = Math.round((south - north) / step) + 1; this.top = new Float32Array(this.cols * this.rows).fill(-Infinity); }

  add({ xyz, index }) {
    const { west, north, step, cols, rows, top } = this;
    for (let i = 0; i < index.length; i += 3) {
      const a = index[i] * 3, b = index[i + 1] * 3, c = index[i + 2] * 3, ax = xyz[a], az = xyz[a + 2], bx = xyz[b] - ax, bz = xyz[b + 2] - az, cx = xyz[c] - ax, cz = xyz[c + 2] - az, d = bx * cz - bz * cx;
      if (Math.abs(d) < 1e-9) continue;
      const c0 = Math.max(0, Math.ceil((ax + Math.min(0, bx, cx) - west) / step)), c1 = Math.min(cols - 1, Math.floor((ax + Math.max(0, bx, cx) - west) / step)), r0 = Math.max(0, Math.ceil((az + Math.min(0, bz, cz) - north) / step)), r1 = Math.min(rows - 1, Math.floor((az + Math.max(0, bz, cz) - north) / step));
      for (let r = r0; r <= r1; r++) for (let k = c0; k <= c1; k++) {
        const px = west + k * step - ax, pz = north + r * step - az, u = (px * cz - pz * cx) / d, v = (bx * pz - bz * px) / d;
        if (u < -1e-4 || v < -1e-4 || u + v > 1.0001) continue;
        const y = xyz[a + 1] + u * (xyz[b + 1] - xyz[a + 1]) + v * (xyz[c + 1] - xyz[a + 1]), q = r * cols + k; if (y > top[q]) top[q] = y;
      }
    }
    return this;
  }

  y(x, z) {
    const c = (x - this.west) / this.step, r = (z - this.north) / this.step;
    if (c < 0 || r < 0 || c >= this.cols - 1 || r >= this.rows - 1) return this.base(x, z);
    const i = (r | 0) * this.cols + (c | 0), u = c % 1, v = r % 1, t = this.top, y = (t[i] * (1 - u) + t[i + 1] * u) * (1 - v) + (t[i + this.cols] * (1 - u) + t[i + this.cols + 1] * u) * v;
    return Number.isFinite(y) ? y : this.base(x, z);
  }
}

/**
 * Tijelo koje hoda: ne prolazi kroz zidove, penje se uz stepenice i stijenu, i ne pada s bedema.
 * ground(x, z) je visina tla; closed(x, z, y) kaže da se tu ne može (voda, rub prizora, ljudi).
 */
export class Walker {
  constructor(solids, ground, closed = () => false) { Object.assign(this, { solids, ground, closed, x: 0, y: 0, z: 0, rock: false, climbing: false, face: [0, -1], lift: 0 }); }

  /** Na čemu se stoji kad je tijelo na visini y. */
  under(x, z, y) {
    const g = this.ground(x, z); let f = this.solids.floor(x, z, y + BODY.step);
    if (f < y - 0.3 && g < y - 0.3) for (const [a, b] of CRACK) f = Math.max(f, this.solids.floor(x + a, z + b, y + BODY.step)); // stopalo ne propada kroz spoj dvije daske
    return f >= g - 0.05 ? { y: f, rock: false } : { y: g, rock: true };
  }

  put(x, z, y) { this.x = x; this.z = z; const u = this.under(x, z, y ?? this.ground(x, z)); this.y = u.y; this.rock = u.rock; this.climbing = false; return this; }

  /** Pomjeri se za (dx, dz); `lift` je koliko se u ovom koraku smije popeti ili spustiti uz strmu stijenu. Vraća pređeni put. */
  move(dx, dz, lift = Infinity) {
    const L = Math.hypot(dx, dz), sx = this.x, sy = this.y, sz = this.z; this.lift = lift; this.climbing = false;
    const over = this.y - this.under(this.x, this.z, this.y).y;
    if (over > 0.03 && (L < 1e-6 || dx * this.face[0] + dz * this.face[1] <= 0)) { // visi na stijeni: bez poteza miruje, a u stranu ili nazad se spušta
      this.climbing = true; if (L > 1e-6) this.y -= Math.min(over, lift);
      return Math.abs(this.y - sy);
    }
    if (L < 1e-6) return 0;
    const n = Math.ceil(L / 0.12);
    for (let i = 0; i < n && this.lift > 0; i++) if (!this.try(dx / n, dz / n)) {
      if (this.climbing) break;
      if (!this.try(dx / n, 0) && !this.try(0, dz / n)) break; // zid ukoso: klizi se uz njega
    }
    return Math.hypot(this.x - sx, this.y - sy, this.z - sz);
  }

  try(dx, dz) {
    if (Math.abs(dx) + Math.abs(dz) < 1e-7) return false;
    const { solids, y } = this; let x = this.x + dx, z = this.z + dz, deep;
    const foot = Math.max(y, this.under(x, z, y).y);
    [x, z, deep] = solids.push(x, z, foot + BODY.step, foot + BODY.tall, BODY.wide);
    if (deep > 0.04 || (x - this.x) * dx + (z - this.z) * dz <= 0) return false;
    const to = this.under(x, z, y), rise = to.y - y, run = Math.hypot(x - this.x, z - this.z);
    if (this.closed(x, z, to.y)) return false;
    if (solids.ceiling(x, z, Math.max(y, to.y) + 0.5) < Math.max(y, to.y) + BODY.tall) return false;
    if (to.rock && rise > Math.max(0.1, run)) { // strma stijena: prvo uvis, pa naprijed
      this.climbing = true; this.face = [dx / Math.hypot(dx, dz), dz / Math.hypot(dx, dz)];
      if (rise > this.lift) { this.y += this.lift; this.lift = 0; return false; }
      this.lift -= rise;
    } else if (!to.rock && rise > BODY.step) return false;
    else if (rise < -Math.max(0.1, run)) {
      if (!to.rock || !this.rock) { if (-rise > BODY.drop) return false; } else { // niz stijenu: leđima prema dolini
        this.climbing = true; this.face = [-dx / Math.hypot(dx, dz), -dz / Math.hypot(dx, dz)];
        const down = Math.min(-rise, this.lift); this.lift -= down; this.x = x; this.z = z; this.y = y - down; return down === -rise;
      }
    }
    this.x = x; this.y = to.y; this.z = z; this.rock = to.rock;
    return true;
  }
}
