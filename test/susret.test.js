import { test } from 'node:test';
import assert from 'node:assert/strict';
import { GATE, Meeting, wrap } from '../public/film/susret.js';
import { schedule } from '../public/film/raspored.js';

const clips = { stoji: { od: 0, slika: 24, trajanje: 9, korak: 0 }, hod: { od: 24, slika: 32, trajanje: 1.1, korak: 1.2 }, pozdrav: { od: 56, slika: 28, trajanje: 2.6, korak: 0 }, stoj: { od: 84, slika: 16, trajanje: 4, korak: 0 } };
const play = (m, seconds, hero, from = 0, dt = 1 / 30) => { const out = []; for (let t = 0; t < seconds; t += dt) out.push(m.at(from + t, dt, hero?.(t))); return out; };

test('bez posjetioca se lik ponaša tačno po rasporedu', () => {
  const a = { who: 'zena', path: [[0, 0, 0], [10, 0, 0]], rest: [2, 2], dark: 1 }, plan = schedule(a, clips), m = new Meeting(a, plan, clips);
  for (const t of [0, 1.3, 5, 11.7]) assert.deepEqual(m.at(t, 1 / 30, null), plan(t));
});

test('lik pored kojeg se prođe zastane, okrene se, pozdravi jednom i nastavi istim putem', () => {
  const a = { who: 'zena', path: [[0, 0, 0], [30, 0, 0]], rest: [2, 2], dark: 1 }, plan = schedule(a, clips), m = new Meeting(a, plan, clips);
  const out = play(m, 14, () => ({ p: [6, 1.6, 0], v: 0 }));
  const greeted = out.filter((q) => q.a[0] >= 56 && q.a[0] < 84 && q.k < 0.5);
  assert.ok(greeted.length > 45 && greeted.length < 110, `pozdrav traje ${greeted.length} slika`);
  assert.ok(Math.max(...out.map((q) => Math.abs(q.head ?? 0))) > 0.3, 'glava se okreće');
  assert.ok(m.held > 1.5 && m.held < 4.5, `put je čekao ${m.held.toFixed(1)} s`);
  for (let i = 1; i < out.length; i++) assert.ok(Math.hypot(out[i].p[0] - out[i - 1].p[0], out[i].p[1] - out[i - 1].p[1]) < 0.09, 'ne skače');
  assert.ok(out.at(-1).p[0] > 9, 'nastavio je dalje');
});

test('glava se ne okreće preko ramena', () => {
  const a = { who: 'zena', at: [0, 0, 0], look: 0 }, m = new Meeting(a, schedule(a, clips), clips);
  for (const q of play(m, 5, (t) => ({ p: [Math.sin(t) * 3, Math.cos(t) * 3, 0], v: 1 }))) assert.ok(Math.abs(q.head) <= 1.16);
});

test('straža na kapiji zaustavi, zadrži nekoliko sekundi, pozdravi i pusti', () => {
  const a = { who: 'straza2', at: [110.7, -51, -15], look: 318, gate: true }, m = new Meeting(a, schedule(a, clips), clips), hero = () => ({ p: [GATE.stand[0] - 2.5, GATE.stand[1] + 2.8, -15], v: 0 });
  assert.equal(m.shut, true);
  const out = play(m, 4, hero); assert.equal(m.shut, true);
  const q = out.at(-1), to = Math.atan2(hero().p[0] - q.p[0], hero().p[1] - q.p[1]);
  assert.ok(Math.hypot(q.p[0] - GATE.stand[0], q.p[1] - GATE.stand[1]) < 0.05, 'stoji pred posjetiocem'); assert.ok(Math.abs(wrap(q.yaw - to)) < 0.15, 'gleda u njega'); assert.ok(q.a[0] >= 84, 'drži ruku ispruženu');
  play(m, 9, hero, 4); assert.equal(m.shut, false);
  const back = play(m, 4, hero, 13).at(-1); assert.ok(Math.hypot(back.p[0] - 110.7, back.p[1] + 51) < 0.05, 'vratio se na svoje mjesto');
});
