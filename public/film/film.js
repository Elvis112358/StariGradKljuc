/**
 * Snimljena mjesta u modelu. Kroz model se ide slobodno u 3D-u; kad posjetilac klikne vrata nekog mjesta (ulaz.js),
 * prizor se pretopi u snimak izračunat praćenjem svjetla, s istog mjesta i u istom smjeru. U snimku se može okretati i napraviti koji korak, a dugme vraća u model.
 */
import { FILMS } from './mjesta.js';

const rad = Math.PI / 180, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

/** `keep` je koliko snimaka smije stajati u memoriji; `widen` širi vidni ugao na uspravnom ekranu. */
export function filmed({ host, camera, control, ground, changed, dropped, keep = 3, widen = (fov) => fov, lost }) {
  const ready = new Map(), opened = new Set(); let on = null, shown = 0, wanted = null, sound = null, loud = true;
  const eye = (f) => { const [e, n, up] = f.eye; return [e, f.abs ? up : ground(e, n) + up, -n]; };

  /** Učita snimak unaprijed; vraća isto obećanje svaki put. */
  function load(name) {
    if (ready.has(name)) return ready.get(name);
    const f = FILMS[name], canvas = document.createElement('canvas');
    canvas.className = 'film'; canvas.tabIndex = 0; canvas.setAttribute('aria-label', f.label);
    canvas.addEventListener('webglcontextlost', () => { if (!opened.has(name)) return; ready.delete(name); opened.delete(name); dropped?.(name); lost?.(on?.name === name); canvas.remove(); }); // telefon je uzeo grafiku: posjetilac se vraća u model
    const job = (async () => {
      const make = f.inside ? (await import('./soba.js')).soba : (await import('./snimak.js')).snimak;
      host.append(canvas);
      const api = await make(canvas, { low: -0.55, ...f, folder: `film/${f.folder}` });
      api.pause(true); api.canvas = canvas; api.eye = eye(f); api.f = f; api.name = name; opened.add(name);
      api.click = (yaw, pitch) => { f.click?.(api, yaw, pitch); };
      return api;
    })();
    ready.set(name, job);
    job.catch((e) => { console.error(e); ready.delete(name); canvas.remove(); canvas.getContext('webgl2')?.getExtension('WEBGL_lose_context')?.loseContext(); }); // preglednik dopušta samo nekoliko platna, pa se neuspjelo odmah pusti
    // Slabija grafika ne drži više od tri snimka odjednom, a telefon samo jedan.
    if (ready.size > keep) { const old = [...ready.keys()].find((k) => k !== name && k !== on?.name); if (old) { const gone = ready.get(old); ready.delete(old); opened.delete(old); gone.then((a) => { a.stop(); a.canvas.remove(); }).catch(() => {}); dropped?.(old); } }
    return job;
  }
  const outward = (api, yaw, pitch) => { const a = api.f.az * rad + yaw, c = Math.cos(pitch), [x, y, z] = place(api); return [[x, y, z], [Math.sin(a) * c, Math.sin(pitch), -Math.cos(a) * c]]; };
  /** Gdje posjetilac stoji u modelu, uz korake koje je napravio u snimku. */
  function place(api) { const a = api.f.az * rad, [x, y, z] = api.eye, [sx, sy, sz] = api.step; return [x + sx * Math.cos(a) - sz * Math.sin(a), y + sy, z + sx * Math.sin(a) + sz * Math.cos(a)]; }

  /** Početni kadar mjesta u modelu: odatle se model pretopi u snimak bez skoka. Prostorije nemaju takav kadar, u njih se ulazi kroz zid. */
  function frame(name) { const f = FILMS[name]; if (f.inside) return null; const p = eye(f), a = f.az * rad + f.start.yaw, c = Math.cos(f.start.pitch) * 30; return { from: p, to: [p[0] + Math.sin(a) * c, p[1] + Math.sin(f.start.pitch) * 30, p[2] - Math.cos(a) * c], fov: f.start.fov }; }

  /** Pretopi prizor u snimak. `same` zadržava smjer kamere, inače se uzima početni kadar mjesta. */
  async function enter(name) {
    wanted = name;
    let api; try { api = await load(name); } catch { return false; }
    if (wanted !== name || on === api) return false;
    const d = control.target.clone().sub(camera.position).normalize();
    if (api.f.inside) api.sync(api.f.start.yaw, api.f.start.pitch, widen(api.f.start.fov));
    else api.sync(wrap(Math.atan2(d.x, -d.z) - api.f.az * rad), Math.asin(d.y), camera.fov);
    api.step.fill(0); api.pause(false); on = api; shown = performance.now();
    requestAnimationFrame(() => requestAnimationFrame(() => { api.canvas.classList.add('on'); api.canvas.focus({ preventScroll: true }); }));
    document.body.classList.add('snimak'); hear(api); changed?.(name);
    return true;
  }

  /** Vrati kameru modela tačno u kadar snimka i pretopi nazad. */
  function leave() {
    wanted = null; if (!on) return false;
    const api = on, { yaw, pitch, fov } = api.state; on = null;
    const [p, d] = outward(api, yaw, pitch);
    if (!api.f.inside) { camera.position.set(...p); control.target.set(p[0] + d[0] * 30, p[1] + d[1] * 30, p[2] + d[2] * 30); }
    api.canvas.classList.remove('on'); setTimeout(() => { if (on !== api) api.pause(true); }, 1000);
    document.body.classList.remove('snimak'); sound?.set(false); changed?.(null);
    return fov;
  }

  async function hear(api) {
    if (!api.f.sound) { sound?.set(false); return; }
    try { const { zvuk } = await import('./zvuk.js'); if (on !== api) return; sound?.context.close(); sound = zvuk(api.f.sound); sound.set(loud); api.hear = sound.hear; } catch (e) { console.warn(e); }
  }

  /** Korak u snimku, u metrima u smjeru gledanja. Vraća false kad se izađe iz kruga u kojem snimak vrijedi. */
  function walk(ahead, side) {
    const { yaw } = on.state, s = on.step, x = s[0] + Math.sin(yaw) * ahead + Math.cos(yaw) * side, z = s[2] - Math.cos(yaw) * ahead + Math.sin(yaw) * side;
    if (Math.hypot(x, z) > on.f.reach) return false;
    s[0] = x; s[2] = z; return true;
  }
  /** Najbliže snimljeno mjesto na `m` metara od kamere. */
  function near(p, m) { let best = null; for (const [name, f] of Object.entries(FILMS)) { if (f.inside) continue; const e = eye(f), d = Math.hypot(e[0] - p.x, e[1] - p.y, e[2] - p.z); if (d < m) { m = d; best = name; } } return best; }
  document.addEventListener('visibilitychange', () => { if (sound) document.hidden ? sound.context.suspend() : sound.context.resume(); });
  return {
    load, enter, leave, walk, near, frame, eye: (name) => eye(FILMS[name]), FILMS, get on() { return on; }, ready: (name) => !!FILMS[name] && opened.has(name),
    /** Snimak u potpunosti prekriva model, pa model ne treba crtati. */
    get covers() { return !!on && performance.now() - shown > 1100; },
    set loud(v) { loud = v; if (on?.f.sound) sound?.set(v); }, get loud() { return loud; },
  };
}
