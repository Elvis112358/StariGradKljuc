/**
 * Kamera iza crtača. Prati ga sama dok hoda: uzbrdo se spusti i gleda uvis, prema gradu, a nizbrdo se digne i otvori dolinu.
 * Nikad ne prolazi kroz zid ni kroz tlo. Bez grafike, da se može provjeriti u testu.
 * Uglovi: yaw je smjer pogleda na kompasu (0 sjever, 90° istok), pitch je nagib (pozitivno gleda nadolje).
 */
import { wrap } from './susret.js';

const ease = (rate, dt) => 1 - Math.exp(-rate * dt), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const EYES = 1.5, BESIDE = 0.45, ROOM = 0.26, FLAT = 0.15, UNDER = 0.075, INDOORS = 2.5; // UNDER: pogled malo ispod, da lik stoji iznad dugmadi

export class Behind {
  /** ray(ox, oy, oz, dx, dy, dz, far) vraća udaljenost do zida, ground(x, z) visinu tla. */
  constructor({ ray, ground }) { Object.assign(this, { ray, ground, yaw: 0, pitch: FLAT, want: 4.2, dist: 4.2, idle: 9, slope: 0, high: null, at: [0, 0, 0], to: [0, 0, 0], lifted: 0 }); }

  /** Posjetilac sam okreće pogled; kamera se poslije toga neko vrijeme ne miješa. */
  turn(yaw, pitch) { this.yaw = wrap(this.yaw + yaw); this.pitch = clamp(this.pitch + pitch, -0.75, 1.25); this.idle = 0; }
  zoom(k) { this.want = clamp(this.want * k, 1.3, 11); }
  /** Stani odmah iza lika koji gleda u smjeru `yaw`. */
  reset(yaw) { this.yaw = wrap(yaw); this.pitch = FLAT; this.idle = 9; this.high = null; this.dist = this.want; this.slope = 0; this.lifted = 0; }

  /** hero: { x, y, z, yaw, moving: 0..1, climbing, inside } u koordinatama prizora; u sobi je kamera bliže i ne gleda tlo ispod kule. */
  step(dt, hero) {
    const { x, z } = hero; this.idle += dt;
    this.high = this.high === null || Math.abs(hero.y - this.high) > 2.5 ? hero.y : this.high + (hero.y - this.high) * ease(9, dt); // stepenice ne tresu sliku
    // Nagib puta ispred i iza lika, u smjeru pogleda
    const sx = Math.sin(this.yaw), sz = -Math.cos(this.yaw), flat = !hero.inside;
    const rise = flat ? (this.ground(x + sx * 7, z + sz * 7) - this.ground(x - sx * 3, z - sz * 3)) / 10 : 0, near = Math.abs(this.ground(x, z) - hero.y) < 1.5;
    this.slope += ((near ? clamp(Math.atan(rise), -0.6, 0.75) : 0) - this.slope) * ease(1.4, dt);
    if (hero.moving > 0.05 && this.idle > 1.5) {
      const rel = wrap(hero.yaw - this.yaw), soft = Math.min(1, (this.idle - 1.5) / 1.5);
      if (Math.abs(rel) < 2.5) this.yaw = wrap(this.yaw + clamp(rel, -0.9, 0.9) * dt * 1.5 * hero.moving * soft); // kad ide prema kameri, slika se ne okreće
      const aim = hero.climbing ? 0.05 : FLAT - this.slope * (this.slope > 0 ? 0.72 : 0.55);
      this.pitch += (aim - this.pitch) * ease(1.1 * soft, dt);
    }
    const cx = Math.sin(this.yaw), cz = -Math.cos(this.yaw), pivot = [x, this.high + EYES, z];
    // Kad bi kamera ušla u padinu iza lika, podigne se koliko treba.
    let pitch = this.pitch + this.lifted, d; const want = flat ? this.want : Math.min(this.want, INDOORS);
    const place = (p, far) => { const c = Math.cos(p), s = Math.sin(p), side = BESIDE * Math.min(1, far / 3); return [-cx * c * far - cz * side, s * far, -cz * c * far + cx * side]; };
    const under = (p, far) => { const o = place(p, far); let worst = 0; for (let k = 1; k <= 6; k++) { const t = k / 6, g = this.ground(pivot[0] + o[0] * t, pivot[2] + o[2] * t) + 0.3; worst = Math.max(worst, g - pivot[1] - o[1] * t); } return worst; };
    const reach = (p) => { const o = place(p, want), L = Math.hypot(...o), n = o.map((v) => v / L), up = [0, 1, 0], right = [-cz, 0, cx]; let best = L; for (const [a, b] of [[0, 0], [0.2, 0], [-0.2, 0], [0, 0.16], [0, -0.16]]) best = Math.min(best, this.ray(pivot[0] + right[0] * a, pivot[1] + b * up[1], pivot[2] + right[2] * a, ...n, L + ROOM) - ROOM); return Math.max(0.25, best); };
    let lift = 0; d = Math.min(want, reach(this.pitch));
    if (near && flat) while (lift < 1.1 && under(this.pitch + lift, d) > 0) lift += 0.05;
    this.lifted += (lift - this.lifted) * ease(lift > this.lifted ? 10 : 2.5, dt);
    pitch = Math.min(1.35, this.pitch + this.lifted); d = Math.min(want, reach(pitch));
    this.dist = d < this.dist ? d : this.dist + (d - this.dist) * ease(3, dt); // zid je primakne odmah, a otvoren prostor je pusti polako
    const o = place(pitch, this.dist); this.at = pivot.map((v, i) => v + o[i]);
    const floor = near && flat ? this.ground(this.at[0], this.at[2]) + 0.22 : -Infinity; if (this.at[1] < floor) this.at[1] = floor;
    const c = Math.cos(pitch + UNDER), s = Math.sin(pitch + UNDER); this.to = [this.at[0] + cx * c * 6, this.at[1] - s * 6 + Math.min(0, this.at[1] - pivot[1] - o[1]), this.at[2] + cz * c * 6];
    return this;
  }
}
