import { ear, want } from './uho.js';

/** Zvuk mjesta, napravljen u pregledniku (bez snimaka): rijeka, vjetar u krošnjama i pucketanje vatre, svaki sa svoje strane.
 *  Na tvrđavi se tome dodaju čavke i ptice, lepršanje zastava i posao u dvorištu (čekić i sjekira). */
export function zvuk({ river = 0, fire = 0, mix = [1, 1, 1], birds = 0, flags = 0, work = 0 }) { // mix: jačina rijeke, vatre i vjetra
  const ac = ear(), playing = [], me = {}, out = ac.createGain(); out.gain.value = 0; out.connect(ac.destination);
  const loop = (seconds, make) => { const b = ac.createBuffer(1, ac.sampleRate * seconds, ac.sampleRate), d = b.getChannelData(0); make(d); const n = d.length, f = Math.floor(ac.sampleRate * 0.5); for (let i = 0; i < f; i++) { const k = i / f; d[i] = d[i] * Math.sqrt(k) + d[n - f + i] * Math.sqrt(1 - k); } const s = ac.createBufferSource(); s.buffer = b; s.loop = true; s.loopEnd = (n - f) / ac.sampleRate; s.start(); playing.push(s); return s; };
  const pink = (d) => { let a = 0, b = 0, c = 0; for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; a = 0.997 * a + w * 0.03; b = 0.963 * b + w * 0.075; c = 0.57 * c + w * 0.25; d[i] = (a + b + c + w * 0.05) * 0.9; } };
  const filter = (type, f, q = 0.7) => { const x = ac.createBiquadFilter(); x.type = type; x.frequency.value = f; x.Q.value = q; return x; };
  const line = (...n) => n.reduce((a, b) => (a.connect(b), b));
  const wave = (param, f, k) => { const o = ac.createOscillator(), g = ac.createGain(); o.frequency.value = f; g.gain.value = k; o.connect(g).connect(param); o.start(); playing.push(o); };
  // rijeka: dubok šum i žubor od mnogo kratkih mjehurića
  const rp = ac.createStereoPanner(), rg = ac.createGain(); rg.gain.value = 0.34 * mix[0]; line(rg, rp, out);
  const low = filter('bandpass', 420, 0.5), lg = ac.createGain(); lg.gain.value = 0.9; line(loop(7, pink), low, lg, rg); wave(lg.gain, 0.13, 0.18);
  const bub = loop(9, (d) => { for (let k = 0; k < 9 * 85; k++) { const at = Math.floor(Math.random() * (d.length - 5000)), f = 380 + Math.random() ** 2 * 1500, n = 700 + Math.random() * 2600, g = 0.03 + Math.random() ** 3 * 0.16; for (let i = 0; i < n; i++) { const e = Math.sin(Math.PI * i / n) ** 2; d[at + i] += Math.sin(2 * Math.PI * f * (1 + i / n * 0.35) * i / ac.sampleRate) * e * g; } } });
  const bg = ac.createGain(); bg.gain.value = 0.55; line(bub, filter('lowpass', 2300), bg, rg);
  // vjetar u lišću
  const wg = ac.createGain(); wg.gain.value = 0.075 * mix[2]; const wf = filter('bandpass', 1500, 0.4); line(loop(8, pink), wf, wg, out); wave(wg.gain, 0.071, 0.035 * mix[2]); wave(wg.gain, 0.19, 0.02 * mix[2]); wave(wf.frequency, 0.05, 500);
  // vatra: tiho hučanje i nepravilno pucketanje
  const fp = ac.createStereoPanner(), fg = ac.createGain(); fg.gain.value = 0.2 * mix[1]; line(fg, fp, out);
  const hum = ac.createGain(); hum.gain.value = 0.35; line(loop(5, pink), filter('lowpass', 260), hum, fg);
  line(loop(11, (d) => { let t = 0; while (t < d.length - 3000) { t += Math.floor(-Math.log(Math.random()) * ac.sampleRate * (Math.random() < 0.3 ? 0.02 : 0.19)); const n = 60 + Math.random() * 420, g = 0.15 + Math.random() ** 4 * 0.85; for (let i = 0; i < n && t + i < d.length; i++) d[t + i] += (Math.random() * 2 - 1) * Math.exp(-i / n * 6) * g; } }), filter('highpass', 900), fg);
  const spread = (gain, pan, ...n) => { const g = ac.createGain(), q = ac.createStereoPanner(); g.gain.value = gain; q.pan.value = pan; line(...n, g, q, out); return q; };
  const put = (d, at, n, f) => { for (let i = 0; i < n && at + i < d.length; i++) d[at + i] += f(i / ac.sampleRate, i / n); };
  if (birds) {
    // čavke: kratko, hrapavo „kja“ koje pada; poneka se javi dva ili tri puta zaredom
    const caw = (d, at, f0, g) => { let ph = 0; put(d, at, ac.sampleRate * (0.085 + Math.random() * 0.05), (t, k) => { const f = f0 * (1.12 - 0.45 * k + 0.12 * Math.sin(k * 3.1)); ph += 2 * Math.PI * f / ac.sampleRate; const e = Math.min(1, k * 14) * (1 - k) ** 1.4; return (Math.sin(ph) + 0.55 * Math.sin(2 * ph + 0.6) + 0.35 * Math.sin(3 * ph) + (Math.random() - 0.5) * 0.7) * e * g * (0.8 + 0.2 * Math.sin(t * 2 * Math.PI * 95)); }); };
    const flock = (seconds, many) => loop(seconds, (d) => { for (let k = 0; k < many; k++) { let at = Math.random() * (d.length - ac.sampleRate * 1.6) | 0; const f = 820 + Math.random() * 420, g = 0.05 + Math.random() ** 2.5 * 0.3; for (let n = 1 + (Math.random() * 3 | 0); n--;) { caw(d, at, f, g); at += ac.sampleRate * (0.17 + Math.random() * 0.2) | 0; } } });
    // sitne ptice u žbunju ispod zidova
    const song = loop(29, (d) => { for (let k = 0; k < 15; k++) { let at = Math.random() * (d.length - ac.sampleRate * 2.5) | 0; const f0 = 2900 + Math.random() * 1900, g = 0.03 + Math.random() ** 2 * 0.09, trill = Math.random() < 0.5; for (let n = 3 + (Math.random() * 6 | 0); n--;) { const f = f0 * (0.85 + Math.random() * 0.35), bend = (Math.random() - 0.5) * 0.5; let ph = 0; put(d, at, ac.sampleRate * (trill ? 0.045 : 0.1), (t, k2) => { ph += 2 * Math.PI * f * (1 + bend * k2) / ac.sampleRate; return Math.sin(ph) * Math.sin(Math.PI * k2) ** 2 * g; }); at += ac.sampleRate * (trill ? 0.075 : 0.16 + Math.random() * 0.08) | 0; } } });
    spread(0.42 * birds, -0.45, flock(19, 9), filter('bandpass', 1900, 0.5)); spread(0.34 * birds, 0.5, flock(23, 8), filter('bandpass', 1700, 0.5)); spread(0.5 * birds, 0.15, song, filter('highpass', 1500));
  }
  if (flags) { // platno: tupi udari koji dolaze u naletima
    const cloth = loop(13, (d) => { let t = 0; while (t < d.length - 9000) { const calm = 0.5 + 0.5 * Math.sin(t / ac.sampleRate * 0.97) * Math.sin(t / ac.sampleRate * 0.41 + 1); t += ac.sampleRate * (0.075 + Math.random() * 0.07 + calm * 0.05) | 0; const g = (1 - calm * 0.75) * (0.3 + Math.random() * 0.7); let y = 0; put(d, t, 1500 + Math.random() * 1600, (_, k) => { y += (Math.random() * 2 - 1 - y) * 0.16; return y * Math.min(1, k * 18) * Math.exp(-k * 5.5) * g; }); } });
    spread(0.5 * flags, 0.1, cloth, filter('lowpass', 900));
  }
  let wp = null;
  if (work) { // kovač u podgrađu i cijepanje drva, izdaleka i s odjekom od stijene
    const job = loop(31, (d) => {
      const ting = (at, g) => { for (const [f, a, q] of [[1870, 1, 9], [3120, 0.6, 13], [4630, 0.35, 19], [760, 0.3, 24]]) put(d, at, ac.sampleRate * 0.55, (t) => Math.sin(2 * Math.PI * f * t) * Math.exp(-t * q) * a * g); }, chop = (at, g) => { let y = 0; put(d, at, ac.sampleRate * 0.16, (t) => { y += (Math.random() * 2 - 1 - y) * 0.35; return (y * 1.6 + Math.sin(2 * Math.PI * 170 * t)) * Math.exp(-t * 38) * g; }); };
      const echo = (f, at, g) => { f(at, g); f(at + ac.sampleRate * 0.31 | 0, g * 0.22); f(at + ac.sampleRate * 0.55 | 0, g * 0.09); }, s = ac.sampleRate;
      for (const from of [1.2, 14.5]) for (let k = 0; k < 7; k++) { const at = s * (from + k * 0.62 + Math.random() * 0.05) | 0; echo(ting, at, 0.10 * (0.7 + Math.random() * 0.5)); if (k % 2) ting(at + s * 0.19 | 0, 0.035); }
      for (let k = 0; k < 6; k++) echo(chop, s * (7.4 + k * 2.6 + Math.random() * 0.5) | 0, 0.16 + Math.random() * 0.08);
    });
    wp = spread(0.5 * work, 0, job, filter('lowpass', 3400));
  }
  const side = (yaw, at) => Math.sin(at - yaw), front = (yaw, at) => 0.75 + 0.25 * Math.cos(at - yaw);
  return {
    hear(yaw) { rp.pan.value = side(yaw, river) * 0.6; fp.pan.value = side(yaw, fire) * 0.8; rg.gain.value = 0.34 * mix[0] * front(yaw, river); fg.gain.value = 0.2 * mix[1] * front(yaw, fire); if (wp) wp.pan.value = side(yaw, fire) * 0.7; },
    set(on) { want(me, on); out.gain.cancelScheduledValues(ac.currentTime); out.gain.setTargetAtTime(on ? 0.9 : 0, ac.currentTime, on ? 1.1 : 0.25); },
    /** Snimak je otišao: njegov zvuk se gasi, a izlaz ostaje otvoren za sljedeći. */
    end() { want(me, false); for (const s of playing) s.stop(); out.disconnect(); },
    out,
  };
}
