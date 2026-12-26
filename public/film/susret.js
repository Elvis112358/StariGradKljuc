/**
 * Kako se ljudi ponašaju kad im posjetilac priđe kao crtač: okrenu glavu, zastanu, pozdrave i nastave svojim putem; straža na kapiji ga prvo zaustavi.
 * Bez grafike, da se može provjeriti u testu. Uglovi su kao na kompasu: 0 je sjever, 90° istok.
 */
const TAU = Math.PI * 2;
export const wrap = (a) => a - TAU * Math.round(a / TAU);
const ease = (from, to, rate, dt) => from + (to - from) * (1 - Math.exp(-rate * dt));
export const frame = (c, share) => { const f = (share - Math.floor(share)) * c.slika, i = Math.min(c.slika - 1, Math.floor(f)); return [c.od + i, c.od + (i + 1) % c.slika, f - i]; };
/** Pokret koji se odigra jednom: na kraju ostaje zadnja slika. */
const once = (c, share) => { const f = Math.min(0.9999, Math.max(0, share)) * (c.slika - 1), i = Math.floor(f); return [c.od + i, c.od + i + 1, f - i]; };

const SEES = 7, GREETS = 2.7, AGAIN = 50;
/** Straža na kapiji: gdje stane pred posjetioca, odakle ga vidi i koliko ga drži. */
export const GATE = { stand: [112.35, -49.75], from: 6.2, holds: 4.2 };

export class Meeting {
  constructor(actor, plan, clips) { Object.assign(this, { actor, plan, clips, held: 0, stop: 0, turn: 0, head: 0, side: 0, greets: -1, rest: 0, gate: actor.gate ? 0 : -1, held_: 0, step: 0 }); }

  /** Smije li posjetilac kroz kapiju. */
  get shut() { return this.gate >= 0 && this.gate < 3; }

  /** hero: { p: [istok, sjever, visina], v: brzina } ili ništa. */
  at(t, dt, hero) {
    const { actor, clips } = this, q = this.plan(t - this.held);
    if (!hero && this.stop < 0.01 && Math.abs(this.head) < 0.01) { this.stop = this.head = this.turn = 0; return this.gate > 0 ? this.guard(q, t, dt, hero) : q; }
    if (this.gate >= 0) return this.guard(q, t, dt, hero);
    const [e, n, y] = q.p, de = hero ? hero.p[0] - e : 0, dn = hero ? hero.p[1] - n : 0, far = hero && Math.abs(hero.p[2] - y) < 2.4 ? Math.hypot(de, dn) : Infinity, rel = far < SEES ? wrap(Math.atan2(de, dn) - q.yaw) : 0;
    this.rest = Math.max(0, this.rest - dt);
    if (this.greets < 0 && far < GREETS && !this.rest && clips.pozdrav) this.greets = 0;
    if (this.greets >= 0) { this.greets += dt / clips.pozdrav.trajanje; if (this.greets >= 1) { this.greets = -1; this.rest = AGAIN; } }
    const waits = this.greets >= 0 || (far < 1.25 && !!actor.path);
    this.stop = Math.min(1, Math.max(0, this.stop + (waits ? dt : -dt) / 0.45));
    if (actor.path) this.held += dt * this.stop; // dok pozdravlja, njegov put čeka
    // Na zemlji se skloni u stranu; na bedemu nema kuda.
    const aside = far < 1.5 && actor.dark === 1 && actor.path ? 0.45 : 0, left = Math.sin(rel) > 0 ? -1 : 1;
    this.side = ease(this.side, aside * left, 3, dt);
    this.turn = ease(this.turn, this.greets >= 0 ? Math.min(1.5, Math.max(-1.5, rel)) : 0, 3.2, dt);
    this.look(far < SEES && Math.abs(rel) < 2.1 ? rel - this.turn : 0, dt);
    const s = this.stop * this.stop * (3 - 2 * this.stop), out = { ...q, p: [e + Math.cos(q.yaw) * this.side, n - Math.sin(q.yaw) * this.side, y], yaw: q.yaw + this.turn, head: this.head };
    if (s > 0 && clips.pozdrav) Object.assign(out, { a: once(clips.pozdrav, Math.max(0, this.greets)), b: [q.a[0]], k: 1 - s });
    return out;
  }

  look(want, dt) { this.head = ease(this.head, Math.min(1.15, Math.max(-1.15, want)), 4.5, dt); }

  /** 0 čeka, 1 staje pred posjetioca, 2 drži ga, 3 pozdravi i pusti, 4 vraća se na svoje mjesto. */
  guard(q, t, dt, hero) {
    const { clips, actor } = this, [e, n, y] = q.p, far = hero ? Math.hypot(hero.p[0] - GATE.stand[0], hero.p[1] - GATE.stand[1]) : Infinity;
    if (this.gate === 0 && far < GATE.from && hero.p[2] - y < 2.5) { this.gate = 1; this.held_ = 0; }
    this.held_ += dt;
    if (this.gate === 1 && this.held_ > 1.1) { this.gate = 2; this.held_ = 0; }
    if (this.gate === 2 && this.held_ > GATE.holds) { this.gate = 3; this.held_ = 0; }
    if (this.gate === 3 && this.held_ > clips.pozdrav.trajanje) { this.gate = 4; this.held_ = 0; }
    const out = this.gate === 1 || this.gate === 2 || this.gate === 3 ? 1 : 0, was = this.step;
    this.step = out ? Math.min(1, this.step + dt / 1.1) : Math.max(0, this.step - dt / 1.8);
    const u = this.step * this.step * (3 - 2 * this.step), p = [e + (GATE.stand[0] - e) * u, n + (GATE.stand[1] - n) * u, actor.path ? y : this.ground?.(e + (GATE.stand[0] - e) * u, n + (GATE.stand[1] - n) * u) ?? y];
    const to = hero && far < 14 ? Math.atan2(hero.p[0] - p[0], hero.p[1] - p[1]) : q.yaw, moving = this.step !== was && this.step > 0.02 && this.step < 0.98, way = Math.atan2(GATE.stand[0] - e, GATE.stand[1] - n) + (out ? 0 : Math.PI);
    this.turn = ease(this.turn, wrap((moving ? way : out ? to : q.yaw) - q.yaw), 5, dt);
    this.look(far < 9 ? wrap(to - q.yaw - this.turn) : 0, dt);
    const long = Math.hypot(GATE.stand[0] - e, GATE.stand[1] - n), clip = moving && clips.hod ? frame(clips.hod, (u * long) / clips.hod.korak) : this.gate === 2 ? frame(clips.stoj, this.held_ / clips.stoj.trajanje) : this.gate === 3 ? once(clips.pozdrav, this.held_ / clips.pozdrav.trajanje) : q.a;
    if (this.last !== this.gate + (moving ? 0.5 : 0)) { this.before = this.shown ?? q.a[0]; this.last = this.gate + (moving ? 0.5 : 0); this.fade = 1; }
    this.fade = Math.max(0, (this.fade ?? 0) - dt / 0.35); this.shown = clip[0];
    return { ...q, p, yaw: q.yaw + this.turn, head: this.head, a: clip, b: [this.before], k: this.fade };
  }
}
