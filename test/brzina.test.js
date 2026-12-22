import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextRatio, restGap, stopwatch } from '../public/brzina.js';

test('u mirovanju prizor ne uzima više od pola grafike', () => {
  for (const cost of [4, 12, 30, 60, 110]) assert.ok(cost / restGap(cost) <= 0.5, `${cost} ms`);
  assert.equal(restGap(null, { weak: true }), 80);
  assert.ok(restGap(2, { small: true }) >= 32);
  assert.ok(restGap(40, { away: true }) >= 320);
  assert.equal(restGap(40, { covered: true }), 1000);
});

test('oštrina u pokretu se smiri na najvećoj koju grafika stigne', () => {
  // Trošak: 8 ms za geometriju i `pixels` ms za punu oštrinu.
  for (const [pixels, from, to] of [[5, 1.25, 1.25], [45, 0.6, 0.9], [200, 0.6, 0.6]]) {
    let r = 1.25; const last = [];
    for (let i = 0; i < 200; i++) { r = nextRatio(r, 8 + pixels * (r / 1.25) ** 2, { least: 0.6, full: 1.25, measured: true }); if (i > 180) last.push(r); }
    assert.ok(r >= from && r <= to, `${pixels}: ${r}`);
    assert.ok(Math.max(...last) - Math.min(...last) < 1e-9, 'ne smije treperiti');
  }
});

test('bez mjerača trošak je nepoznat, a s njim se čita tek kad je gotov', () => {
  assert.equal(stopwatch({ getExtension: () => null }).cost(), null);
  let ready = false, open = 0, asked = 0;
  const gl = { QUERY_RESULT: 1, QUERY_RESULT_AVAILABLE: 2, getExtension: () => { asked++; return { TIME_ELAPSED_EXT: 3, GPU_DISJOINT_EXT: 4 }; }, isContextLost: () => false, createQuery: () => ({}), deleteQuery() {}, beginQuery() { open++; }, endQuery() { open--; }, getParameter: () => false, getQueryParameter: (q, what) => (what === 2 ? ready : 21e6) };
  const w = stopwatch(gl);
  w.start(); w.stop(); w.start(); // drugi put ne počinje dok prvi ne završi
  assert.equal(open, 0);
  assert.equal(w.cost(), null);
  ready = true;
  assert.equal(w.cost(), 21);
  w.reset();
  assert.equal(w.cost(), null);
  assert.equal(asked, 2, 'novi kontekst traži dodatak ponovo');
});
