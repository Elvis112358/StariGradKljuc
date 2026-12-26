/** Ko je gdje na oživljenoj tvrđavi i kako se kreće kroz vrijeme. Bez grafike, da se može provjeriti u testu. */
const WALK = 1.12; // sredina staze od vanjskog lica bedema

/** Staza po bedemu: tačke vanjskog lica (vanjska strana desno) i visina zubaca, kao u tools/build_1530_model.py. */
export function wallwalk(line, tops, from = 0, to = 1) {
  const n = line.length, dir = line.slice(1).map(([x, y], i) => { const a = x - line[i][0], b = y - line[i][1], l = Math.hypot(a, b); return [a / l, b / l]; });
  const pts = line.map(([x, y], i) => {
    const a = dir[Math.max(0, i - 1)], b = dir[Math.min(n - 2, i)]; let m = [a[1] + b[1], -a[0] - b[0]]; const l = Math.hypot(...m); m = m.map((v) => v / l);
    const k = WALK / Math.max(0.45, m[0] * a[1] - m[1] * a[0]); return [x - m[0] * k, y - m[1] * k, tops[i] - 1.95];
  });
  return part(pts, from, to);
}
/** Dio staze između dva udjela njene dužine. */
function part(pts, from, to) {
  const d = lengths(pts), L = d.at(-1), out = [along(pts, d, from * L)];
  pts.forEach((p, i) => { if (d[i] > from * L + 0.01 && d[i] < to * L - 0.01) out.push(p); });
  return [...out, along(pts, d, to * L)];
}
export function lengths(pts) { const d = [0]; for (let i = 1; i < pts.length; i++) d.push(d[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); return d; }
export function along(pts, d, s) {
  let i = 1; while (i < pts.length - 1 && d[i] < s) i++;
  const k = Math.min(1, Math.max(0, (s - d[i - 1]) / (d[i] - d[i - 1] || 1))); return pts[i].map((v, j) => pts[i - 1][j] + (v - pts[i - 1][j]) * k);
}

const front = [[180.2, -65.8], [146, -58.4], [134.6, -55.4]], upper = [[111.4, -53.9], [101, -54.9], [89.6, -52.2], [75.2, -45.4]];
const south = [[76.2, -51.4], [81, -58.2], [90.4, -64], [104, -65.6], [113.8, -64.7], [125.4, -70.5]];
/** ko; staza [istok, sjever, visina], ili jedno mjesto i smjer gledanja; koliko stoji na krajevima; pomak u vremenu; dužina sjene */
export const CAST = [
  { who: 'straza1', path: wallwalk(front, [-6.2, -5.4, -4.6], 0.08, 0.95), rest: [9, 13], shift: 5, dark: 0.3 },
  { who: 'straza2', path: wallwalk(upper, [-5.2, -3.6, -0.6, 4.2], 0.04, 0.93), rest: [12, 8], shift: 31, dark: 0.3 },
  { who: 'straza2', path: wallwalk(south, [2.6, 1.8, 1.6, 0.6, 0.2, -1.6], 0.14, 0.95), rest: [10, 15], shift: 12, dark: 0.3 },
  { who: 'straza1', path: wallwalk([[155, -83.6], [171.6, -84.6], [183, -84.4]], [-7.4, -7.6, -7.8], 0.05, 0.9), rest: [14, 9], shift: 44, dark: 0.3 },
  { who: 'straza1', at: [121.6, -51.9, -7.0], look: 20, shift: 3, dark: 0.3 },
  { who: 'straza2', at: [110.7, -51.0], look: 318, shift: 9, dark: 1, gate: true },
  { who: 'zena', path: [[149.2, -65.9], [145.5, -64.6], [138.5, -64.2], [131.5, -62.8]], rest: [11, 6], shift: 0, dark: 1 },
  { who: 'drvosjeca', at: [139.6, -61.0], look: 235, shift: 0, dark: 1, log: true },
  { who: 'vlastelin', path: [[147.2, -62.6], [141.5, -66.2], [132.5, -65.6], [129.2, -60.6]], rest: [16, 18], shift: 20, dark: 1 },
  { who: 'vojnik1', path: wallwalk([[13.2, -8], [13.6, 4.4], [10.2, 11.4]], [9.7, 8.2, 8.4], 0.12, 0.86), rest: [8, 11], shift: 7, dark: 0.3 },
  { who: 'vojnik2', path: wallwalk([[5, 15.6], [-2.2, 14.6], [-11.4, 13.4], [-19.6, 11.2], [-27.4, 10.4]], [8.7, 8.7, 8.9, 10, 11.4], 0.05, 0.97), rest: [10, 9], shift: 26, dark: 0.3 },
  { who: 'vojnik1', path: wallwalk([[-33.6, 1.4], [-25, -4.3], [-14.6, -13]], [12.8, 12.4, 12.1], 0.12, 0.9), rest: [12, 12], shift: 51, dark: 0.3 },
  { who: 'vojnik2', path: [[-6.5, 8.6], [0.5, 9.4], [7.5, 7.6]], rest: [15, 10], shift: 40, dark: 1 },  { who: 'subasa', at: [-5.2, 4.2], look: 233, shift: 4, dark: 1 },
  { who: 'vlastelinka', at: [101.2, -58.6], look: 69, shift: 2, dark: 1 },
  // Podgrađe: svako ima svoj posao i svoj put; visina se uzima s tla
  { who: 'kovac', at: [145.29, 136.83], look: 12.6, shift: 0, dark: 1 },
  { who: 'starica', at: [147.6, 151.6], look: 125, shift: 0, dark: 1 },
  { who: 'trgovac', at: [147.0, 139.6], look: 50, shift: 0, dark: 1 },
  { who: 'gradjanka', at: [148.4, 140.8], look: 229, shift: 5, dark: 1 },
  { who: 'dijete', path: [[146, 148.4], [150.5, 147.4], [150, 143.8], [143.5, 145.6]], rest: [5, 7], shift: 3, dark: 1 },
  { who: 'dijete', path: [[124, 140], [120.5, 144], [121.5, 149.5]], rest: [9, 4], shift: 17, dark: 1, dye: [0.82, 0.88, 1.0], size: 0.92 },
  { who: 'mladic', path: [[131.6, 128.4], [134, 136.8], [139.6, 142], [146, 143.6], [153, 144]], rest: [7, 8], shift: 12, dark: 1 },
  { who: 'kmet', path: [[168.5, 145.2], [160, 144.4], [152, 141.6], [142, 142.4]], rest: [12, 9], shift: 6, dark: 1 },
  { who: 'zena', path: [[110.4, 131.4], [114.6, 131.8], [122.4, 128.8], [129.4, 127.6]], rest: [10, 8], shift: 22, dark: 1, dye: [0.80, 0.84, 0.95] },
  { who: 'kmet', path: [[171, 163.6], [178, 167.4], [184, 173]], rest: [14, 11], shift: 40, dark: 1, dye: [0.92, 0.86, 0.78], size: 1.03 },
  { who: 'cobanin', path: [[196, 157.6], [208, 154.4], [222, 150]], rest: [20, 18], shift: 9, dark: 1 },
  { who: 'fratar', path: [[96.6, 178.4], [101, 171.4], [108, 162.4]], rest: [15, 12], shift: 30, dark: 1 },
];

/** Staza po tlu dobija tačku na svakih metar i po, da lik prati padinu. Staza sa zadanom visinom ostaje ista. */
export function dense(path) {
  return path.flatMap((p, i) => { const q = path[i + 1]; if (!q || p[2] !== undefined || q[2] !== undefined) return [p]; const k = Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 1.5); return Array.from({ length: k }, (_, j) => [p[0] + (q[0] - p[0]) * j / k, p[1] + (q[1] - p[1]) * j / k]); });
}

/** Raspored jednog lika kroz vrijeme: hoda do kraja staze, zastane, okrene se i vrati. Vraća mjesto, smjer i sliku pokreta. */
export function schedule(actor, clips) {
  const t0 = actor.shift ?? 0;
  if (actor.at) { const c = clips.stoji ?? clips.radi, yaw = actor.look * Math.PI / 180; return (t) => ({ p: actor.at, yaw, a: frame(c, t + t0), b: null, k: 0 }); }
  const { path, rest } = actor, d = lengths(path), L = d.at(-1), v = clips.hod.korak / clips.hod.trajanje * (actor.size ?? 1), go = L / v, all = 2 * go + rest[0] + rest[1], still = clips.stoji ?? clips.hod;
  const heading = (s, back) => { const a = along(path, d, Math.max(0, s - 0.45)), b = along(path, d, Math.min(L, s + 0.45)); return Math.atan2(b[0] - a[0], b[1] - a[1]) + (back ? Math.PI : 0); };
  return (t) => {
    let u = (t + t0) % all; const w = frame(clips.hod, t + t0), i = frame(still, t + t0);
    const mixAt = (inside, length) => Math.min(1, inside / 0.45, Math.max(0, (length - inside) / 0.45));
    if (u < go) return { p: along(path, d, u * v), yaw: heading(u * v, false), a: w, b: i, k: 1 - mixAt(u, go) };
    u -= go; const turn = (from, r) => from + Math.PI * smooth((u - r + 2.6) / 2.2);
    if (u < rest[1]) return { p: path.at(-1), yaw: turn(heading(L, false), rest[1]), a: i, b: null, k: 0 };
    u -= rest[1];
    if (u < go) return { p: along(path, d, L - u * v), yaw: heading(L - u * v, true), a: w, b: i, k: 1 - mixAt(u, go) };
    u -= go; return { p: path[0], yaw: turn(heading(0, true), rest[0]), a: i, b: null, k: 0 };
  };
}
const smooth = (x) => { const k = Math.min(1, Math.max(0, x)); return k * k * (3 - 2 * k); };
const frame = (c, t) => { const f = ((t / c.trajanje) % 1) * c.slika, i = Math.floor(f); return [c.od + i, c.od + (i + 1) % c.slika, f - i]; };
