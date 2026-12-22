/**
 * Let za uvodni video: dron od Ljubice u zalazak, preko Tabora i oko tvrđave do ulaza, pa niz stazu u logor u sumrak.
 * Ovdje su samo putanja, tempo i svjetlo; snima ga tools/uvod.html, a stranica pušta gotov video.
 *
 * Kadar: [mjesto na putu, kamera [istok, sjever, visina od h0], cilj [istok, sjever, visina], vidni ugao].
 */
export const PATH = [
  [0, [-138, 131, 101], [-99, 115, 84], 52],
  [4.5, [-112, 92, 93], [-20, 22, 22], 50],
  [9, [-50, 46, 44], [60, -38, 6], 48],
  [12.5, [-2, -8, 28], [84, -54, 6], 50],
  [16.5, [52, -104, 34], [106, -64, 0], 54],
  [21, [148, -150, 34], [134, -72, -4], 52],
  [25.5, [232, -108, 14], [122, -62, -1], 50],
  [30, [192, -18, 2], [130, -56, -7], 54],
  [34, [108, -17, -8], [113, -52, -9], 56],
  [38, [111, 28, -17], [110, -44, -10], 54],
  [42, [122, 118, -27], [112, 8, -26], 54],
  [46, [166, 194, -52], [124, 84, -42], 52],
  [49.5, [252, 214, -76], [138, 56, -44], 52],
  [52.5, [352, 246, -120], [200, 100, -74], 53],
  [55, [432, 285, -157], [330, 186, -112], 54],
  [57, [463, 299, -171.5], [420, 254, -150], 56],
];
export const CAMP = 59.5; // zadnji kadar je pogled „Logor“ iz app.js, da se drvorez poklopi

/** [sekunda videa, mjesto na putu]: sporo kod Ljubice, osmougaone i istočne kule, ulaza i podgrađa, a između brzo. */
export const TEMPO = [[0, 0.8], [1.4, 2.6], [2.9, 9.2], [3.6, 12], [4.7, 14.6], [6.2, 21], [7.2, 24.6], [8.2, 31], [9.3, 34], [10.4, 43.5], [11.6, 47.8], [13.5, CAMP]];
export const LONG = 14.6, FPS = 30;

/** Svjetlo po sekundama: `el` je visina sunca, `lamp` baklje i prozori, `hemi` svjetlo s neba. Sve je pretpostavka. */
export const EVENING = [
  { t: 0, el: 11, sun: 0xffa562, power: 3.9, top: 0x33507f, mid: 0xb9a3a0, low: 0xffc184, env: 1, hemi: 0.95, fog: 0xd9b596, exposure: 0.98, lamp: 0 },
  { t: 5, el: 6, sun: 0xff9c62, power: 3.2, top: 0x2a4274, mid: 0xa98793, low: 0xffa765, env: 0.9, hemi: 0.85, fog: 0xc59a88, exposure: 1.04, lamp: 0.3 },
  { t: 9.3, el: 1.5, sun: 0xff8a4e, power: 1.3, top: 0x233c6e, mid: 0x8f7c88, low: 0xf4a06a, env: 0.95, hemi: 0.85, fog: 0x9c8a90, exposure: 1.15, lamp: 0.85 },
  { t: 13.5, el: -1.5, sun: 0xff8a50, power: 0, top: 0x233f70, mid: 0x86808f, low: 0xf6a468, env: 1.1, hemi: 1.15, fog: 0x8f8a98, exposure: 1.28, lamp: 1 },
];

/** Kubna kriva kroz sve tačke: brzina i ubrzanje se nigdje ne lome, a na kraju se kamera umiri. */
export function curve(ts, ys) {
  const n = ts.length, h = ts.slice(1).map((t, i) => t - ts[i]), s = h.map((d, i) => (ys[i + 1] - ys[i]) / d);
  const a = [0], b = [1], c = [0], r = [0];
  for (let i = 1; i < n - 1; i++) { a[i] = h[i - 1]; b[i] = 2 * (h[i - 1] + h[i]); c[i] = h[i]; r[i] = 6 * (s[i] - s[i - 1]); }
  a[n - 1] = h[n - 2]; b[n - 1] = 2 * h[n - 2]; c[n - 1] = 0; r[n - 1] = -6 * s[n - 2];
  for (let i = 1; i < n; i++) { const m = a[i] / b[i - 1]; b[i] -= m * c[i - 1]; r[i] -= m * r[i - 1]; }
  const M = [];
  for (let i = n - 1; i >= 0; i--) M[i] = (r[i] - (i < n - 1 ? c[i] * M[i + 1] : 0)) / b[i];
  return (t) => {
    if (t >= ts[n - 1]) return ys[n - 1];
    let i = 0;
    while (i < n - 2 && t > ts[i + 1]) i++;
    const u = t - ts[i], v = ts[i + 1] - t, d = h[i];
    return (M[i] * v ** 3 + M[i + 1] * u ** 3) / (6 * d) + (ys[i] / d - (M[i] * d) / 6) * v + (ys[i + 1] / d - (M[i + 1] * d) / 6) * u;
  };
}

/** Kriva koja nikad ne ide unazad (Fritsch–Carlson): za tempo, da ubrzanja budu meka. */
export function forward(ts, ys) {
  const n = ts.length, h = ts.slice(1).map((t, i) => t - ts[i]), s = h.map((d, i) => (ys[i + 1] - ys[i]) / d), m = [s[0]];
  for (let i = 1; i < n - 1; i++) { const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / s[i - 1] + b / s[i]); }
  m[n - 1] = 0;
  return (t) => {
    if (t >= ts[n - 1]) return ys[n - 1];
    let i = 0;
    while (i < n - 2 && t > ts[i + 1]) i++;
    const u = (t - ts[i]) / h[i], u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * ys[i] + (u3 - 2 * u2 + u) * h[i] * m[i] + (3 * u2 - 2 * u3) * ys[i + 1] + (u3 - u2) * h[i] * m[i + 1];
  };
}

/** `last` je kadar „Logor“: { from, to, fov } u istim koordinatama. */
export function route(last) {
  const keys = [...PATH, [CAMP, last.from, last.to, last.fov]], ts = keys.map((k) => k[0]), place = forward(...[0, 1].map((i) => TEMPO.map((p) => p[i])));
  const all = [0, 1, 2].map((i) => curve(ts, keys.map((k) => k[1][i]))), aim = [0, 1, 2].map((i) => curve(ts, keys.map((k) => k[2][i]))), fov = curve(ts, keys.map((k) => k[3]));
  return (t) => { const s = place(t); return { from: all.map((f) => f(s)), to: aim.map((f) => f(s)), fov: fov(s) }; };
}

/**
 * Zadnji kadar pretvara u pozadinu početne: sumrak potamni, a stari grad i logorska vatra ostanu svijetli (odluka vlasnika).
 * `px` je RGBA od donjeg reda, kako ga daje WebGL; vraća se od gornjeg. `wide` je verzija za računar, gdje se zna mjesto grada, vatre i šatora.
 */
export function dusk(px, w, h, wide) {
  const out = new Uint8ClampedArray(w * h * 4), step = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const bump = (x, y, cx, cy, rx, ry) => Math.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)), PAGE = [16 / 255, 44 / 255, 46 / 255];
  const warm = new Float32Array(w * h);
  for (let i = 0; i < warm.length; i++) warm[i] = step(0.1, 0.4, (px[i * 4] - px[i * 4 + 2]) / 255) * step(0.25, 0.6, px[i * 4] / 255);
  for (let row = 0; row < h; row++) for (let col = 0; col < w; col++) {
    const x = col / w, y = row / h, i = (h - 1 - row) * w + col, o = (row * w + col) * 4, c = [px[i * 4] / 255, px[i * 4 + 1] / 255, px[i * 4 + 2] / 255], l = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    let near = 0; // topla svjetla, malo omekšana da nemaju oštar rub
    for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) near += warm[Math.min(h - 1, Math.max(0, h - 1 - row + a)) * w + Math.min(w - 1, Math.max(0, col + b))] / 9;
    // Oko grada i vatre je i okolina malo svjetlija, da se izdvoje iz tame.
    const town = wide ? step(0.43, 0.45, x) * step(0.645, 0.63, x) * step(0.2, 0.23, y) * step(0.31, 0.285, y) : step(0.1, 0.14, x) * step(0.8, 0.7, x) * step(0.24, 0.27, y) * step(0.38, 0.35, y);
    const rock = wide ? bump(x, y, 0.535, 0.29, 0.13, 0.11) : bump(x, y, 0.45, 0.33, 0.4, 0.09), fire = wide ? bump(x, y, 0.655, 0.79, 0.085, 0.085) : bump(x, y, 0.72, 0.6, 0.24, 0.07);
    const dim = 0.25 + 0.17 * rock + 0.2 * fire - (wide ? 0.07 * step(0.33, 0.2, x) * step(0.18, 0.4, y) : 0);
    const hide = wide ? 0.85 * step(0.33, 0.36, x) * step(0.5, 0.47, x) * step(0.66, 0.7, y) : 0; // čovjek koji pokazuje ne viri iza teksta
    const k = Math.min(1, near * Math.max(1.3 * fire, town)), light = [1.16, 1, 0.74], cool = [0.9, 1, 1], noise = (Math.random() - 0.5) * 1.4;
    for (let j = 0; j < 3; j++) {
      let v = (l + (c[j] - l) * 0.72) * dim * cool[j] + PAGE[j] * 0.36;
      v += (PAGE[j] * 0.5 - v) * hide;
      out[o + j] = (v * (1 - k) + c[j] * light[j] * k) * 255 + noise;
    }
    out[o + 3] = 255;
  }
  return out;
}
