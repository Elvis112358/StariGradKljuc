/** Sjaj oko ljudi i predmeta koji imaju opis: topao rub i malo više svjetla na samom liku, nacrtano jednom po slici. */
const GOLD = '#ffcf7a';

/** Obris iz hronologija-obrisi.js kao glatka kriva. Što dodiruje rub slike produži se preko njega, da rub slike ne svijetli. */
export function outline(polys, w, h) {
  const path = new Path2D(); let x0 = w, y0 = h, x1 = 0, y1 = 0;
  for (const poly of polys) {
    const v = poly.split(' ').map(Number), p = [];
    for (let i = 0; i < v.length; i += 2) { const x = v[i], y = v[i + 1]; x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); p.push([x >= w - 2 ? w + 60 : x, y >= h - 2 ? h + 60 : y]); }
    const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], n = p.length;
    path.moveTo(...mid(p[n - 1], p[0])); p.forEach((a, i) => path.quadraticCurveTo(...a, ...mid(a, p[(i + 1) % n]))); path.closePath();
  }
  return { path, box: [x0, y0, Math.min(x1, w), Math.min(y1, h)], area: (x1 - x0) * (y1 - y0) };
}

/** Platno s osvijetljenim likom. Zamućenje ide preko sjene, jer `filter` na platnu nemaju svi preglednici. */
export function glow(img, { path, box }) {
  const pad = 34, x = Math.max(0, Math.floor(box[0] - pad)), y = Math.max(0, Math.floor(box[1] - pad)), w = Math.min(img.naturalWidth, Math.ceil(box[2] + pad)) - x, h = Math.min(img.naturalHeight, Math.ceil(box[3] + pad)) - y;
  const layer = (draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d')); return c; };
  // Zamućeno se crta u pola veličine: izgleda isto, a četiri puta je manje posla
  const soft = (blur, color) => { const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = Math.ceil(w / 2); c.height = Math.ceil(h / 2); g.shadowColor = color; g.shadowBlur = blur / 2; g.shadowOffsetX = 4000; g.setTransform(c.width / w, 0, 0, c.height / h, -x * c.width / w - 4000, -y * c.height / h); g.fillStyle = '#000'; g.fill(path); return c; };
  const body = soft(5, '#000'), wash = (g, mode, color, a) => { g.globalCompositeOperation = mode; g.globalAlpha = a; g.fillStyle = color; g.fillRect(0, 0, w, h); g.globalAlpha = 1; };
  const lit = layer((g) => { g.drawImage(img, x, y, w, h, 0, 0, w, h); wash(g, 'soft-light', '#fff4e2', 0.6); wash(g, 'color-dodge', '#3a342b', 0.6); g.globalCompositeOperation = 'destination-in'; g.drawImage(body, 0, 0, w, h); });
  const rim = layer((g) => { g.fillStyle = GOLD; g.fillRect(0, 0, w, h); g.globalCompositeOperation = 'destination-out'; g.drawImage(soft(9, '#000'), 0, 0, w, h); g.globalCompositeOperation = 'destination-in'; g.drawImage(body, 0, 0, w, h); });
  const halo = layer((g) => { g.drawImage(soft(30, GOLD), 0, 0, w, h); g.drawImage(soft(12, GOLD), 0, 0, w, h); g.globalCompositeOperation = 'destination-out'; g.drawImage(body, 0, 0, w, h); });
  const c = layer((g) => { g.globalAlpha = 1; g.drawImage(halo, 0, 0); g.globalAlpha = 1; g.drawImage(lit, 0, 0); g.globalCompositeOperation = 'lighter'; g.globalAlpha = 0.65; g.drawImage(rim, 0, 0); });
  c.className = 'glow'; c.at = [x, y];
  return c;
}
