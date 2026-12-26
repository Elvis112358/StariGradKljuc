/** Slike snimljene tvrđave dolaze kao webp (malo za preuzimanje), a grafici se predaju sažete u BC1:
 *  stranica od 4096 tačaka tako zauzima 11 MB memorije umjesto 85. Sažimanje radi u posebnoj niti, a gdje to nije dozvoljeno, ovdje u malim koracima. */

/** Boja u 16 bita. Crvena i plava imaju upola grublje korake od zelene, pa obično zaokruživanje sivo drvo u sjeni oboji ljubičasto ili zeleno.
 *  Od osam susjednih boja zato uzima onu koja čuva ton; greška ode u svjetlinu, gdje se ne vidi. */
function pack(r, g, b) {
  const R = Math.min(30, r * 31 / 255 | 0), G = Math.min(62, g * 63 / 255 | 0), B = Math.min(30, b * 31 / 255 | 0);
  let best = 1e9, out = 0;
  for (let k = 0; k < 8; k++) {
    const i = R + (k & 1), j = G + (k >> 1 & 1), l = B + (k >> 2), er = i * 255 / 31 - r, eg = j * 255 / 63 - g, eb = l * 255 / 31 - b;
    const light = .3 * er + .6 * eg + .1 * eb, warm = er - eg, cold = eb - eg, e = light * light + 2 * warm * warm + cold * cold;
    if (e < best) { best = e; out = i << 11 | j << 5 | l; }
  }
  return out;
}

/** Sažima jedan red blokova 4 × 4. Krajnje boje su uglovi raspona boja u bloku, po dijagonali koja prati boje. */
function* encode(px, w, h) {
  const out = new Uint16Array((Math.ceil(w / 4) * Math.ceil(h / 4)) * 4);
  let o = 0;
  for (let y = 0; y < h; y += 4) {
    for (let x = 0; x < w; x += 4) {
      let r0 = 255, g0 = 255, b0 = 255, r1 = 0, g1 = 0, b1 = 0, sr = 0, sg = 0, sb = 0;
      const at = (y * w + x) * 4;
      for (let j = 0; j < 4; j++) for (let i = 0, q = at + Math.min(j, h - 1 - y) * w * 4; i < 4; i++, q += (x + i < w) ? 4 : 0) {
        const r = px[q], g = px[q + 1], b = px[q + 2];
        if (r < r0) r0 = r; if (r > r1) r1 = r; if (g < g0) g0 = g; if (g > g1) g1 = g; if (b < b0) b0 = b; if (b > b1) b1 = b;
        sr += r; sg += g; sb += b;
      }
      const mr = sr >> 4, mg = sg >> 4, mb = sb >> 4;
      let crg = 0, cbg = 0;
      for (let j = 0; j < 4; j++) for (let i = 0, q = at + Math.min(j, h - 1 - y) * w * 4; i < 4; i++, q += (x + i < w) ? 4 : 0) { const g = px[q + 1] - mg; crg += (px[q] - mr) * g; cbg += (px[q + 2] - mb) * g; }
      const ir = (r1 - r0) >> 4, ig = (g1 - g0) >> 4, ib = (b1 - b0) >> 4;
      r0 += ir; r1 -= ir; g0 += ig; g1 -= ig; b0 += ib; b1 -= ib;
      if (crg < 0) { const t = r0; r0 = r1; r1 = t; }
      if (cbg < 0) { const t = b0; b0 = b1; b1 = t; }
      let a = pack(r1, g1, b1);
      let c = pack(r0, g0, b0);
      if (a === c) { out[o++] = a; out[o++] = c; out[o++] = 0; out[o++] = 0; continue; }
      if (a < c) { const t = a; a = c; c = t; }
      const ar = (a >> 11) * 255 / 31, ag = ((a >> 5) & 63) * 255 / 63, ab = (a & 31) * 255 / 31;
      const dr = (c >> 11) * 255 / 31 - ar, dg = ((c >> 5) & 63) * 255 / 63 - ag, db = (c & 31) * 255 / 31 - ab, k = 3 / (dr * dr + dg * dg + db * db);
      let lo = 0, hi = 0;
      for (let j = 0; j < 4; j++) for (let i = 0, q = at + Math.min(j, h - 1 - y) * w * 4; i < 4; i++, q += (x + i < w) ? 4 : 0) {
        const t = ((px[q] - ar) * dr + (px[q + 1] - ag) * dg + (px[q + 2] - ab) * db) * k + 0.5, s = t < 1 ? 0 : t < 2 ? 2 : t < 3 ? 3 : 1; // 0 a, 2 trećina, 3 dvije trećine, 1 c
        if (j < 2) lo |= s << ((j * 4 + i) * 2); else hi |= s << (((j - 2) * 4 + i) * 2);
      }
      out[o++] = a; out[o++] = c; out[o++] = lo; out[o++] = hi;
    }
    yield;
  }
  return out;
}

/** Isto u BC7 (način 6): dvaput više memorije, ali boja ima osam bita umjesto pet i šesnaest koraka u bloku umjesto četiri.
 *  Za sobe, gdje se u mraku na glatkom malteru svaki korak BC1 vidi kao kocka. */
export function* encode7(px, w, h) {
  const out = new Uint32Array(Math.ceil(w / 4) * Math.ceil(h / 4) * 4), step = new Uint8Array(16);
  let o = 0;
  for (let y = 0; y < h; y += 4) {
    for (let x = 0; x < w; x += 4) {
      let r0 = 255, g0 = 255, b0 = 255, r1 = 0, g1 = 0, b1 = 0, sr = 0, sg = 0, sb = 0;
      const at = (y * w + x) * 4;
      for (let j = 0; j < 4; j++) for (let i = 0, q = at + Math.min(j, h - 1 - y) * w * 4; i < 4; i++, q += (x + i < w) ? 4 : 0) {
        const r = px[q], g = px[q + 1], b = px[q + 2];
        if (r < r0) r0 = r; if (r > r1) r1 = r; if (g < g0) g0 = g; if (g > g1) g1 = g; if (b < b0) b0 = b; if (b > b1) b1 = b;
        sr += r; sg += g; sb += b;
      }
      const mr = sr / 16, mg = sg / 16, mb = sb / 16;
      let crg = 0, cbg = 0;
      for (let j = 0; j < 4; j++) for (let i = 0, q = at + Math.min(j, h - 1 - y) * w * 4; i < 4; i++, q += (x + i < w) ? 4 : 0) { const g = px[q + 1] - mg; crg += (px[q] - mr) * g; cbg += (px[q + 2] - mb) * g; }
      if (crg < 0) { const t = r0; r0 = r1; r1 = t; }
      if (cbg < 0) { const t = b0; b0 = b1; b1 = t; }
      // zadnji bit je zajednički za sve tri boje jednog kraja: uzima se onaj koji većini odgovara
      let p0 = (r0 & 1) + (g0 & 1) + (b0 & 1) > 1 ? 1 : 0, p1 = (r1 & 1) + (g1 & 1) + (b1 & 1) > 1 ? 1 : 0;
      let R0 = Math.min(127, (r0 - p0 + 1) >> 1), G0 = Math.min(127, (g0 - p0 + 1) >> 1), B0 = Math.min(127, (b0 - p0 + 1) >> 1), R1 = Math.min(127, (r1 - p1 + 1) >> 1), G1 = Math.min(127, (g1 - p1 + 1) >> 1), B1 = Math.min(127, (b1 - p1 + 1) >> 1);
      const ar = R0 * 2 + p0, ag = G0 * 2 + p0, ab = B0 * 2 + p0, dr = R1 * 2 + p1 - ar, dg = G1 * 2 + p1 - ag, db = B1 * 2 + p1 - ab, long = dr * dr + dg * dg + db * db, k = long ? 15 / long : 0;
      for (let j = 0, n = 0; j < 4; j++) for (let i = 0, q = at + Math.min(j, h - 1 - y) * w * 4; i < 4; i++, n++, q += (x + i < w) ? 4 : 0) {
        const t = ((px[q] - ar) * dr + (px[q + 1] - ag) * dg + (px[q + 2] - ab) * db) * k + 0.5;
        step[n] = t < 0 ? 0 : t > 15 ? 15 : t;
      }
      if (step[0] > 7) { // prvi korak ima samo tri bita, pa krajevi zamijene mjesta
        let t = R0; R0 = R1; R1 = t; t = G0; G0 = G1; G1 = t; t = B0; B0 = B1; B1 = t; t = p0; p0 = p1; p1 = t;
        for (let n = 0; n < 16; n++) step[n] = 15 - step[n];
      }
      let lo = p1 | step[0] << 1, hi = 0;
      for (let n = 1; n < 8; n++) lo |= step[n] << n * 4;
      for (let n = 0; n < 8; n++) hi |= step[n + 8] << n * 4;
      out[o++] = 64 | R0 << 7 | R1 << 14 | G0 << 21 | G1 << 28;
      out[o++] = G1 >> 4 | B0 << 3 | B1 << 10 | 127 << 17 | 127 << 24 | p0 << 31;
      out[o++] = lo; out[o++] = hi;
    }
    yield;
  }
  return out;
}

/** Upola manja slika, prosjek četiri tačke. */
function half(px, w, h) {
  const W = w >> 1, H = h >> 1, out = new Uint8Array(W * H * 4);
  for (let y = 0, o = 0; y < H; y++) for (let x = 0, a = y * 2 * w * 4; x < W; x++, a += 8, o += 4) for (let k = 0; k < 3; k++) out[o + k] = (px[a + k] + px[a + 4 + k] + px[a + w * 4 + k] + px[a + w * 4 + 4 + k] + 2) >> 2;
  return out;
}

async function shrink(blob, fine, pause) {
  const im = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  let w = im.width, h = im.height;
  const c = typeof OffscreenCanvas === 'undefined' ? Object.assign(document.createElement('canvas'), { width: w, height: h }) : new OffscreenCanvas(w, h), g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(im, 0, 0); im.close();
  let px = g.getImageData(0, 0, w, h).data;
  c.width = c.height = 1;
  const levels = [];
  for (;;) {
    const job = (fine ? encode7 : encode)(px, w, h);
    let step = job.next();
    while (!step.done) { if (pause) await pause(); step = job.next(); }
    levels.push({ data: new Uint8Array(step.value.buffer), width: w, height: h });
    if (w <= 4 || h <= 4) return levels;
    px = half(px, w, h); w >>= 1; h >>= 1;
  }
}

let slice = 6, busy = 0, broken = false, line = Promise.resolve();
const free = [], queue = [];
/** Tri slike odjednom gdje procesor ima dovoljno niti: hod čeka na osamnaest slika, pa je jedna po jedna trajalo tri puta duže. Više od tri ne, zbog memorije. */
const most = () => (!broken && (globalThis.navigator?.hardwareConcurrency ?? 1) > 4 ? 3 : 1);
/** Dok posjetilac čeka poslije klika, sažimanje smije uzeti više vremena po slici. */
export const hurry = (on) => { slice = on ? 28 : 6; };
export const compressed = (blob, fine = false) => new Promise((ok, no) => { queue.push([blob, fine, ok, no]); next(); });
function next() {
  while (queue.length && busy < most()) {
    const [blob, fine, ok, no] = queue.shift(); busy++;
    work(blob, fine).then(ok, no).finally(() => { busy--; next(); });
  }
}

async function work(blob, fine) {
  if (!broken) {
    let nit = null;
    try {
      nit = free.pop() ?? new Worker(URL.createObjectURL(new Blob([`${pack}\n${encode}\n${encode7}\n${half}\n${shrink}\nonmessage = (e) => shrink(...e.data).then((l) => postMessage(l, l.map((q) => q.data.buffer)), (x) => postMessage(String(x)));`], { type: 'text/javascript' })));
      const answer = await new Promise((ok, no) => { nit.onmessage = (e) => ok(e.data); nit.onerror = (e) => { e.preventDefault?.(); no(new Error('nit')); }; nit.postMessage([blob, fine]); });
      if (!Array.isArray(answer)) throw new Error(answer);
      free.push(nit); return answer;
    } catch (e) { broken = true; nit?.terminate(); }
  }
  // bez posebne niti slike idu strogo jedna po jedna, u malim koracima
  let t = performance.now();
  return (line = line.catch(() => {}).then(() => shrink(blob, fine, () => (performance.now() - t < slice ? null : new Promise((ok) => setTimeout(() => { t = performance.now(); ok(); }, 4))))));
}
/** Niti koje više nemaju posla se gase; one koje još rade ostaju dok ne završe. */
export const done = () => { while (free.length) free.pop().terminate(); };
