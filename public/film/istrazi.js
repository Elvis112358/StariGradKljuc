/**
 * Istraživanje: posjetilac hoda kroz prizor kao crtač iz poslanstva. Zidovi ga zaustavljaju, uz stepenice i stijenu se penje, a kad zastane, crta.
 * Šta je podloga računa svijet-hoda.js, hod je u prohod.js, kamera u iza.js, a ponašanje ljudi u susret.js.
 */
import * as T from 'three';
import { BODY, within } from './prohod.js';
import { Behind } from './iza.js';
import { GATE, frame, wrap } from './susret.js';
import { ljudi } from './ljudi.js';
import { worldToWalk } from './svijet-hoda.js';

const SPEED = { hod: 1.6, trci: 4.4, uz: 0.95 }, FADE = 0.24, DRAWS = 9, RAD = Math.PI / 180;
/** Gdje crtač stane kad se pritisne dugme pogleda: [istok, sjever, kuda gleda na kompasu, visina ako nije na tlu]. „Iz zraka“ nema mjesta na zemlji. */
export const SPOTS = {
  logor: [471.68, 298.88, 224], podgradje: [153.4, 143.6, 196], kapija: [100, -34.5, 142], palata: [142.6, -63.4, 100], litica: [172.6, -71.4, 112],
  doksat: [139.6, -84.4, 100], kula: [87.4, -53.4, 288], zapad: [1.6, 8.6, 233], ljubica: [-94, 113.6, 303],
};
/** Vanjski otvor kapije: [x, z, smjer unutra, pola širine, naprijed, nazad, dno, vrh]. Dok straža drži posjetioca, tu se ne prolazi. */
const GATEWAY = [114.04, 51.48, 0.676, 0.737, 1.25, 0.9, 1.6, -17, -10];

/** Crtač koji stoji u logoru: [x, z, poluprečnik]. Dok posjetilac hoda kao on, u logoru ga nema, da ne budu dvojica. */
const HIMSELF = [471.68, -298.88, 0.75];
/** Popis trouglova mreže bez onih koji su cijeli u tom krugu; null ako ih nema. */
export function without(xyz, index, [x, z, r]) {
  const keep = [], out = (i) => Math.hypot(xyz[i * 3] - x, xyz[i * 3 + 2] - z) > r;
  for (let i = 0; i < index.length; i += 3) if (out(index[i]) || out(index[i + 1]) || out(index[i + 2])) keep.push(index[i], index[i + 1], index[i + 2]);
  return keep.length === index.length ? null : keep;
}

/** Koje mjesto je najbliže onome što posjetilac trenutno gleda. */
export const nearest = (e, n) => Object.entries(SPOTS).sort(([, a], [, b]) => Math.hypot(a[0] - e, a[1] - n) - Math.hypot(b[0] - e, b[1] - n))[0][0];

/** Stabla kroz koja se ne može: deblo prema visini stabla, po poljima od osam metara. */
function trunks(list) {
  const cells = new Map(), key = (x, z) => `${Math.floor(x / 8)},${Math.floor(z / 8)}`;
  for (const [x, y, z, h] of list) { const k = key(x, z); if (!cells.has(k)) cells.set(k, []); cells.get(k).push([x, z, 0.14 + h * 0.017, y]); }
  return (x, z, y, from) => {
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const [a, b, r, h] of cells.get(key(x + i * 8, z + j * 8)) ?? []) { const d = Math.hypot(x - a, z - b); if (d < r + BODY.wide && Math.abs(y - h) < 4 && d < Math.hypot(from.x - a, from.z - b)) return true; }
    return false;
  };
}

export async function istrazi({ past, camera, ground, people, river, host, rooms = null, changed = () => {} }) {
  const camp = []; past.group.traverse((o) => { if (o.isMesh && /^lik_(vuna|barsun|dlaka|platno|drvo|stijena|predmet)/.test(o.name)) camp.push(o); });
  const his = []; past.group.traverse((o) => {
    if (!o.isMesh || !/^lik_/.test(o.name)) return;
    o.updateWorldMatrix(true, false); const a = o.geometry.attributes.position, xyz = new Float32Array(a.count * 3), v = new T.Vector3();
    for (let i = 0; i < a.count; i++) v.fromBufferAttribute(a, i).applyMatrix4(o.matrixWorld).toArray(xyz, i * 3);
    const was = o.geometry.index, left = without(xyz, was.array, HIMSELF); if (left) { const g = o.geometry, now = new T.BufferAttribute(new was.array.constructor(left), 1); his.push((away) => g.setIndex(away ? now : was)); }
  });
  const away = (on) => { for (const f of his) f(on); };
  away(true);
  const state = { p: [0, 0, 0], yaw: 0, a: [0, 0, 0], b: [0], k: 0, head: 0, slope: [0, 0], hidden: false };
  const [world, body] = await Promise.all([worldToWalk({ past, river, open: rooms?.open, extra: rooms?.extra, camp }), ljudi({ sun: past.sun, model: past.model, ground, camera, cast: [{ who: 'crtac', plan: () => state, dark: 1 }] })]).catch((e) => { away(false); throw e; });
  state.clips = body.info.crtac.klipovi;
  const tree = trunks(past.trees ?? []), edge = past.patch, near = [];
  const walker = world.walker((x, z, y) => {
    if (x < edge.west + 14 || x > edge.east - 14 || -z > edge.north - 14 || -z < edge.south + 14) return true;
    for (const p of near) { const d = Math.hypot(p[0] - x, -p[1] - z); if (d < 0.52 && Math.abs(p[2] - y) < 1.6 && d < Math.hypot(p[0] - walker.x, -p[1] - walker.z)) return true; }
    if (people?.shut && within(GATEWAY, x, y, z)) return true;
    return tree(x, z, y, walker);
  });
  const behind = new Behind({ ray: (...a) => world.solids.ray(...a), ground: world.ground });
  const all = new T.Group(); all.add(body.group); all.visible = false; past.group.add(all);

  let on = false, paused = false, clip = 'stoji', phase = 0, last = [0], pace = 0, still = 0, high = 0, shaded = [1e9, 0], goal = null, stuck = 0, flight = null, greeting = 0;
  const keys = new Set(), hand = { run: false }, hero = { x: 0, y: 0, z: 0, yaw: 0, moving: 0, climbing: false };

  function play(name) {
    if (clip === name) return;
    last = [state.a[0]]; state.k = 1; if (!(/^(hod|trci)$/.test(clip) && /^(hod|trci)$/.test(name))) phase = 0; clip = name;
  }
  /** Postavi crtača na mjesto; kamera do njega doleti. */
  function put(e, n, look, y) {
    walker.put(e, -n, y); high = walker.y; state.yaw = hero.yaw = look * RAD; pace = 0; goal = null; still = 0; play('stoji'); pose(0); behind.reset(hero.yaw); behind.step(0, hero);
  }
  function fly(seconds) {
    const far = camera.position.distanceTo(new T.Vector3(...behind.at)), d = camera.getWorldDirection(new T.Vector3());
    flight = seconds === 0 || far < 0.2 ? null : { t: 0, a: camera.position.clone(), d, fov: camera.fov, lift: far > 60 ? Math.min(60, far * 0.14) : 0, time: seconds ?? Math.min(4, 1.2 + far / 130) };
  }
  function pose(dt) {
    Object.assign(hero, { x: walker.x, y: walker.y, z: walker.z, yaw: state.yaw, climbing: clip === 'penje', inside: !!rooms?.room(walker.x, walker.y + 0.1, walker.z) });
    high = Math.abs(walker.y - high) > 0.8 ? walker.y : high + (walker.y - high) * (1 - Math.exp(-16 * dt));
    state.p = [walker.x, -walker.z, high]; state.inside = hero.inside; body.sets[0].indoors(hero.inside);
    const d = 0.3, g = (x, z) => walker.under(x, z, walker.y).y, flat = Math.abs(walker.under(walker.x, walker.z, walker.y).y - walker.y) > 0.3;
    const sx = flat ? 0 : (g(walker.x + d, walker.z) - g(walker.x - d, walker.z)) / (2 * d), sz = flat ? 0 : (g(walker.x, walker.z + d) - g(walker.x, walker.z - d)) / (2 * d), soft = 1 - Math.exp(-10 * dt || -9);
    state.slope = [state.slope[0] + (Math.max(-1, Math.min(1, sx)) - state.slope[0]) * soft, state.slope[1] + (Math.max(-1, Math.min(1, sz)) - state.slope[1]) * soft];
  }

  /** Kuda se želi: tipke u odnosu na pogled, ili mjesto na koje je posjetilac kliknuo. */
  function wish() {
    let ahead = 0, aside = 0;
    for (const k of keys) { if (k === 'KeyW' || k === 'ArrowUp') ahead++; if (k === 'KeyS' || k === 'ArrowDown') ahead--; if (k === 'KeyA' || k === 'ArrowLeft') aside--; if (k === 'KeyD' || k === 'ArrowRight') aside++; }
    if (ahead || aside) { goal = null; return { yaw: behind.yaw + Math.atan2(aside, ahead), run: hand.run }; }
    if (!goal) return null;
    const dx = goal[0] - walker.x, dz = goal[1] - walker.z, far = Math.hypot(dx, dz);
    if (far < 0.35 || stuck > 0.7) { goal = null; stuck = 0; return null; }
    return { yaw: Math.atan2(dx, -dz), run: hand.run || goal[2] };
  }

  function move(dt) {
    const w = greeting > 0 ? null : wish(), wet = world.water(walker.x, walker.z), wading = walker.x > 150 && wet.out < 0.5;
    let top = 0;
    if (w) {
      const rel = wrap(w.yaw - state.yaw); state.yaw = wrap(state.yaw + rel * (1 - Math.exp(-(w.run ? 7 : 9) * dt)));
      const run = w.run && !wading, up = Math.max(0, state.slope[0] * Math.sin(state.yaw) - state.slope[1] * Math.cos(state.yaw));
      top = (run ? SPEED.trci : SPEED.hod) / (1 + up * (run ? 1.3 : 0.6)) * (wading ? 0.55 : 1) * Math.max(0.15, Math.cos(Math.min(1.5, Math.abs(rel))));
    }
    pace += (top - pace) * (1 - Math.exp(-(top > pace ? 7 : 11) * dt)); if (pace < 0.03) pace = 0;
    const x = walker.x, y = walker.y, z = walker.z, sx = Math.sin(state.yaw), sz = -Math.cos(state.yaw);
    walker.move(sx * pace * dt, sz * pace * dt, SPEED.uz * dt);
    const flat = Math.hypot(walker.x - x, walker.z - z), rise = walker.y - y; stuck = goal && flat < pace * dt * 0.25 && Math.abs(rise) < 1e-3 ? stuck + dt : 0;
    if (walker.climbing && w) { // licem uz stijenu, i kad silazi
      const face = Math.atan2(walker.face[0], -walker.face[1]); if (rise < 0) state.yaw = wrap(state.yaw + wrap(face - state.yaw) * (1 - Math.exp(-8 * dt)));
      play('penje'); phase += rise / state.clips.penje.korak; still = 0;
    } else if (pace > 0.12 && flat > 1e-5) {
      play(pace > 2.7 ? 'trci' : 'hod'); phase += flat / state.clips[clip].korak; still = 0;
    } else if (walker.climbing) { still = 0; if (clip !== 'penje') play('penje'); } else {
      still += dt; if (greeting <= 0) play(still > DRAWS && !wading ? 'crta' : 'stoji');
      phase += dt / state.clips[clip].trajanje;
    }
    if (greeting > 0) { greeting -= dt; if (greeting <= 0) play('stoji'); }
    hero.moving = Math.min(1, (flat / Math.max(dt, 1e-3)) / 1.2 + (walker.climbing ? 0.7 : 0)); hero.v = pace;
    state.a = clip === 'pozdrav' ? once(state.clips.pozdrav, phase) : frame(state.clips[clip], phase); state.b = last; state.k = Math.max(0, state.k - dt / FADE);
    // Glava prati pogled kamere dok stoji ili hoda
    const look = clip === 'crta' || clip === 'penje' ? 0 : wrap(behind.yaw - state.yaw); state.head += ((Math.abs(look) < 2 ? Math.max(-0.95, Math.min(0.95, look)) : 0) - state.head) * (1 - Math.exp(-4 * dt));
    pose(dt);
  }
  const once = (c, share) => { const f = Math.min(0.9999, share) * (c.slika - 1), i = Math.floor(f); return [c.od + i, c.od + i + 1, f - i]; };

  function look(dt) {
    behind.step(dt, hero);
    if (flight) {
      flight.t = Math.min(1, flight.t + dt / flight.time); const k = flight.t * flight.t * (3 - 2 * flight.t), to = new T.Vector3(...behind.at), aim = new T.Vector3(...behind.to).sub(to).normalize();
      camera.position.lerpVectors(flight.a, to, k); camera.position.y += Math.sin(Math.PI * k) * flight.lift; camera.lookAt(camera.position.clone().add(flight.d.clone().lerp(aim, k)));
      const g = ground(camera.position.x, -camera.position.z) + 1; if (flight.lift && camera.position.y < g) camera.position.y = g;
      lens(flight.fov + (55 - flight.fov) * k); if (flight.t === 1) flight = null;
    } else { camera.position.set(...behind.at); camera.lookAt(...behind.to); tight += ((hero.inside ? 13 : 0) - tight) * (1 - Math.exp(-3 * dt)); lens(55 + tight + 5 * Math.min(1, Math.max(0, pace - 1.6) / 2.6)); }
    state.hidden = !flight && behind.dist < 0.75;
    if (Math.hypot(walker.x - shaded[0], walker.z - shaded[1]) > 24) { shaded = [walker.x, walker.z]; past.shade([[walker.x, -walker.z, walker.y], 72]); }
  }
  let wide = 0, tight = 0; const lens = (v) => { if (Math.abs(v - wide) < 0.02) return; wide = v; camera.fov = v; camera.clearViewOffset(); camera.updateProjectionMatrix(); };

  // Pogled se okreće povlačenjem, točkić primiče, a kratak klik na tlo vodi crtača tamo.
  let grab = null; const canvas = host.querySelector('canvas'), ray = new T.Raycaster();
  const active = () => on && !paused && document.body.classList.contains('entered');
  canvas.addEventListener('pointerdown', (e) => { if (!active() || e.button > 2) return; grab = { x: e.clientX, y: e.clientY, far: 0, at: performance.now(), id: e.pointerId }; try { canvas.setPointerCapture(e.pointerId); } catch { /* pokazivač je već pušten */ } });
  canvas.addEventListener('pointermove', (e) => { if (!grab || !active()) return; const dx = e.clientX - grab.x, dy = e.clientY - grab.y; grab.x = e.clientX; grab.y = e.clientY; grab.far += Math.abs(dx) + Math.abs(dy); if (grab.far > 5) behind.turn(dx * 0.0042, dy * 0.0034); });
  canvas.addEventListener('pointerup', (e) => { const g = grab; grab = null; if (!g || !active() || e.button !== 0 || g.far > 5 || performance.now() - g.at > 450) return; const b = canvas.getBoundingClientRect(); ray.setFromCamera(new T.Vector2((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height), camera); send(ray.ray.origin, ray.ray.direction); });
  canvas.addEventListener('pointercancel', () => { grab = null; });
  canvas.addEventListener('wheel', (e) => { if (!active()) return; e.preventDefault(); behind.zoom(Math.exp(e.deltaY * 0.0011)); }, { passive: false });
  addEventListener('keydown', (e) => { if (!active() || e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return; if (e.key === 'Shift') hand.run = true; if (/^(Key[WASD]|Arrow(Up|Down|Left|Right))$/.test(e.code)) { keys.add(e.code); e.preventDefault(); } if (e.code === 'KeyE' && greeting <= 0 && pace < 0.3) greet(); }, true);
  addEventListener('keyup', (e) => { keys.delete(e.code); if (e.key === 'Shift') hand.run = false; }, true); addEventListener('blur', () => { keys.clear(); hand.run = false; });
  function greet() { play('pozdrav'); phase = 0; greeting = state.clips.pozdrav.trajanje; still = 0; }
  /** Klik: prva ploha ispod pokazivača, zid ili tlo. */
  function send(o, d) {
    let far = world.solids.ray(o.x, o.y, o.z, d.x, d.y, d.z, 400);
    for (let t = 0.5; t < far; t += Math.max(0.15, t * 0.01)) if (o.y + d.y * t < world.ground(o.x + d.x * t, o.z + d.z * t)) { far = t; break; }
    if (far >= 400) return; const x = o.x + d.x * far, z = o.z + d.z * far; goal = [x, z, Math.hypot(x - walker.x, z - walker.z) > 14]; stuck = 0;
  }

  return {
    get on() { return on; }, get paused() { return paused; }, world, walker, behind, state, hero, keys, hand, put, greet,
    /** Gdje je i kako hoda, da se ljudi mogu ponašati prema njemu. */
    get visitor() { return on && !paused ? { p: state.p, v: pace } : null; },
    start(place, seconds) { away(true); shaded = [1e9, 0]; on = true; paused = false; all.visible = true; rooms?.show(true); const s = SPOTS[place]; put(s[0], s[1], s[2], s[3]); fly(seconds); changed(); },
    go(place, seconds) { const s = SPOTS[place]; if (!s) return false; const far = Math.hypot(s[0] - walker.x, -s[1] - walker.z); paused = false; all.visible = true; put(s[0], s[1], s[2], s[3]); fly(far < 1 ? 0.8 : seconds); changed(); return true; },
    pause() { paused = true; keys.clear(); goal = null; pace = 0; changed(); },
    resume() { paused = false; fly(); changed(); },
    stop() { away(false); past.shade([[walker.x, -walker.z, walker.y], 72]); on = paused = false; all.visible = false; rooms?.show(false); keys.clear(); goal = null; changed(); },
    step(dt) { near.length = 0; if (people) for (const s of people.sets) for (const q of s.now) if (q && Math.hypot(q.p[0] - walker.x, -q.p[1] - walker.z) < 4) near.push(q.p); move(dt); look(dt); rooms?.step(hero); return true; },
    animate(t) { if (all.visible) body.animate(t); },
  };
}
