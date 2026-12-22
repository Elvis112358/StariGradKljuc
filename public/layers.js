import * as T from 'three';
import { distanceToLine, insidePolygon } from './geo.js';

const lambert = (color, extra) => new T.MeshLambertMaterial({ color, flatShading: true, ...extra });

/** Boje su ilustrativne (nagib i visina), nisu ortofoto. */
function groundTexture(grid, osm, maxSize) {
  const { size, half, step } = grid.meta;
  const base = document.createElement('canvas');
  base.width = base.height = size;
  const image = new ImageData(size, size);
  const low = [142, 158, 98], high = [98, 118, 76], rock = [188, 179, 158];
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      const e = c * step - half, n = half - r * step, at = (r * size + c) * 4;
      const steep = T.MathUtils.smoothstep(grid.slopeAt(e, n), 0.45, 0.85);
      const up = T.MathUtils.smoothstep(grid.heightAt(e, n), 260, 480);
      for (let k = 0; k < 3; k++) {
        image.data[at + k] = T.MathUtils.lerp(T.MathUtils.lerp(low[k], high[k], up), rock[k], steep);
      }
      image.data[at + 3] = 255;
    }
  }
  base.getContext('2d').putImageData(image, 0, 0);

  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = maxSize;
  const g = canvas.getContext('2d'), s = maxSize / (2 * half);
  // Čvorovi mreže su na rubu terena, a pikseli imaju centar: pomak za pola piksela.
  const cell = maxSize / (size - 1);
  g.drawImage(base, -cell / 2, -cell / 2, maxSize + cell, maxSize + cell);
  const trace = (points) => points.forEach(([e, n], i) => g[i ? 'lineTo' : 'moveTo']((e + half) * s, (half - n) * s));
  g.fillStyle = g.strokeStyle = '#3f7f96';
  g.lineJoin = g.lineCap = 'round';
  g.lineWidth = 22 * s;
  g.beginPath(); trace(osm.sana.en); g.stroke();
  g.beginPath();
  for (const ring of [...osm.sanaWater.outer, ...osm.sanaWater.inner]) { trace(ring); g.closePath(); }
  g.fill('evenodd');
  g.strokeStyle = '#7d705c';
  g.lineWidth = Math.max(1, 3 * s);
  for (const cliff of osm.cliffs) { g.beginPath(); trace(cliff); g.stroke(); }
  const texture = new T.CanvasTexture(canvas);
  texture.colorSpace = T.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

export function buildTerrain(grid, osm, { simple, textureSize }) {
  const { size, half } = grid.meta, segments = (size - 1) / (simple ? 5 : 1);
  const geometry = new T.PlaneGeometry(2 * half, 2 * half, segments, segments).rotateX(-Math.PI / 2);
  const p = geometry.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, grid.y(p.getX(i), -p.getZ(i)));
  geometry.computeVertexNormals();
  const group = new T.Group();
  group.name = 'terrain';
  group.add(new T.Mesh(geometry, simple
    ? lambert(0x9aa070)
    : new T.MeshLambertMaterial({ map: groundTexture(grid, osm, textureSize) })));
  if (simple) {
    const river = osm.sana.en.filter(([e, n]) => Math.max(Math.abs(e), Math.abs(n)) < half)
      .map(([e, n]) => new T.Vector3(e, grid.y(e, n) + 12, -n));
    group.add(new T.Line(new T.BufferGeometry().setFromPoints(river), new T.LineBasicMaterial({ color: 0x3f7f96, linewidth: 4 })));
  }
  return group;
}

/** Traka stalne širine po terenu; `rise` > 0 daje zid te visine. */
function strip(grid, points, width, rise, material) {
  const vertices = [], index = [];
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i], length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (!length) continue;
    const ox = (-(b[1] - a[1]) / length) * width / 2, oy = ((b[0] - a[0]) / length) * width / 2;
    const parts = Math.ceil(length / 8);
    for (let k = 0; k < parts; k++) {
      const at = vertices.length / 3;
      for (const t of [k / parts, (k + 1) / parts]) {
        const e = a[0] + (b[0] - a[0]) * t, n = a[1] + (b[1] - a[1]) * t, y = grid.y(e, n);
        for (const side of [-1, 1]) {
          for (const h of rise ? [-3, rise] : [-2, 1.2]) vertices.push(e + side * ox, y + h, -(n + side * oy));
        }
      }
      // 0–3: početak (lijevo dno/vrh, desno dno/vrh), 4–7: kraj
      for (const q of [[1, 3, 7, 5], [0, 1, 5, 4], [2, 6, 7, 3], [0, 2, 3, 1], [4, 5, 7, 6]]) {
        index.push(at + q[0], at + q[1], at + q[2], at + q[0], at + q[2], at + q[3]);
      }
    }
  }
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.Float32BufferAttribute(vertices, 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return new T.Mesh(geometry, material);
}

function label(text, e, n, y) {
  const canvas = document.createElement('canvas'), g = canvas.getContext('2d'), font = '600 40px system-ui';
  g.font = font;
  canvas.width = Math.ceil(g.measureText(text).width) + 40;
  canvas.height = 64;
  g.font = font;
  g.fillStyle = 'rgba(16,44,46,.85)';
  g.beginPath(); g.roundRect(0, 0, canvas.width, 64, 18); g.fill();
  g.fillStyle = '#f5e8cd';
  g.textBaseline = 'middle';
  g.fillText(text, 20, 34);
  const texture = new T.CanvasTexture(canvas);
  texture.colorSpace = T.SRGBColorSpace;
  const sprite = new T.Sprite(new T.SpriteMaterial({ map: texture, sizeAttenuation: false, depthTest: false, fog: false }));
  sprite.scale.set((0.036 * canvas.width) / 64, 0.036, 1);
  sprite.position.set(e, y, -n);
  sprite.renderOrder = 10;
  return sprite;
}

const centre = (ring) => ring.slice(1).reduce(
  (s, p) => [s[0] + p[0] / (ring.length - 1), s[1] + p[1] / (ring.length - 1)], [0, 0]);

/** Današnje stanje: tlocrti iz OSM-a kao oznake na tlu, bez tvrdnje o visini. */
export function buildMapped(grid, osm, { labels }) {
  const group = new T.Group();
  group.name = 'mapped';
  group.userData.confidence = 'confirmed';
  const outline = lambert(0xf3e3b8, { side: T.DoubleSide }), ruins = lambert(0x2f5d73, { side: T.DoubleSide });
  group.add(strip(grid, osm.walls.en, 2.5, 0, outline));
  for (const f of [...osm.towers, osm.gate, osm.ljubica]) group.add(strip(grid, f.en, 1.6, 0, ruins));
  if (labels) {
    const at = (text, [e, n], up) => group.add(label(text, e, n, grid.y(e, n) + up));
    at('Tvrđava Ključ', centre(osm.walls.en), 45);
    at('Kula Ljubica', centre(osm.ljubica.en), 35);
    at('Sana', osm.sana.en.reduce((a, b) => (Math.hypot(...a) < Math.hypot(...b) ? a : b)), 25);
  }
  return group;
}

function prism(grid, ring, height, material) {
  const heights = ring.map(([e, n]) => grid.y(e, n));
  const bottom = Math.min(...heights) - 2, top = Math.max(...heights) + height;
  const shape = new T.Shape(ring.map(([e, n]) => new T.Vector2(e, n)));
  const geometry = new T.ExtrudeGeometry(shape, { depth: top - bottom, bevelEnabled: false }).rotateX(-Math.PI / 2);
  const mesh = new T.Mesh(geometry, material);
  mesh.position.y = bottom;
  return { mesh, top };
}

/** Pretpostavljene visine, m. Nijedna nije izmjerena niti potvrđena izvorom. */
export const SPECULATIVE = { wall: 6, tower: 12, mainTower: 17, roof: 7, houses: 16 };

export function buildSpeculative(grid, osm, { simple }) {
  const group = new T.Group();
  group.name = 'speculative';
  group.userData.confidence = 'speculative';
  const see = { transparent: true, opacity: 0.85, side: T.DoubleSide };
  // SVGRenderer pogrešno osvjetljava dvostrane plohe (ispadnu crne), pa tamo bez svjetla.
  const paint = (color) => (simple ? new T.MeshBasicMaterial({ color }) : lambert(color, see));
  const stone = paint(0xd9a86c), roof = paint(0xc2603a), house = paint(0xe0bd8d);
  const addRoof = (e, n, y, radius, height, sides) => {
    const cone = new T.Mesh(new T.ConeGeometry(radius, height, sides), roof);
    cone.position.set(e, y + height / 2, -n);
    cone.rotation.y = Math.PI / 4;
    group.add(cone);
  };
  group.add(strip(grid, osm.walls.en, 1.8, SPECULATIVE.wall, stone));
  [...osm.towers, osm.ljubica].forEach((tower, i) => {
    const { mesh, top } = prism(grid, tower.en, i ? SPECULATIVE.tower : SPECULATIVE.mainTower, stone);
    group.add(mesh);
    const c = centre(tower.en), radius = Math.max(...tower.en.map((p) => Math.hypot(p[0] - c[0], p[1] - c[1])));
    addRoof(...c, top, radius, SPECULATIVE.roof, 8);
  });
  for (const [e, n] of housePositions(grid, osm)) {
    const y = grid.y(e, n), box = new T.Mesh(new T.BoxGeometry(8, 8, 7), house);
    box.position.set(e, y + 2, -n);
    group.add(box);
    addRoof(e, n, y + 6, 6.5, 4, 4);
  }
  return group;
}

/** Podgrađe ispod južnih bedema: smjer je iz odluke KONS-a, a broj i položaj kuća su izmišljeni. */
export function housePositions(grid, osm) {
  const ring = osm.walls.en, found = [];
  for (let n = -110; n > -330; n -= 17) {
    for (let e = -60; e <= 200; e += 23) {
      const p = [e + 9 * Math.sin(n * 1.7 + e), n + 6 * Math.sin(e * 2.3)];
      if (found.length >= SPECULATIVE.houses) return found;
      const d = distanceToLine(p, ring);
      if (insidePolygon(p, ring) || d < 45 || d > 200 || grid.slopeAt(...p) > 0.5) continue;
      if (found.every((q) => Math.hypot(p[0] - q[0], p[1] - q[1]) > 19)) found.push(p);
    }
  }
  return found;
}
