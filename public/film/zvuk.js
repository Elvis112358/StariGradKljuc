/** Zvuk mjesta, napravljen u pregledniku (bez snimaka): rijeka, vjetar u krošnjama i pucketanje vatre, svaki sa svoje strane. */
export function zvuk({ river = 0, fire = 0, mix = [1, 1, 1] }) { // mix: jačina rijeke, vatre i vjetra
  const ac = new AudioContext(), out = ac.createGain(); out.gain.value = 0; out.connect(ac.destination);
  const loop = (seconds, make) => { const b = ac.createBuffer(1, ac.sampleRate * seconds, ac.sampleRate), d = b.getChannelData(0); make(d); const n = d.length, f = Math.floor(ac.sampleRate * 0.5); for (let i = 0; i < f; i++) { const k = i / f; d[i] = d[i] * Math.sqrt(k) + d[n - f + i] * Math.sqrt(1 - k); } const s = ac.createBufferSource(); s.buffer = b; s.loop = true; s.loopEnd = (n - f) / ac.sampleRate; s.start(); return s; };
  const pink = (d) => { let a = 0, b = 0, c = 0; for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; a = 0.997 * a + w * 0.03; b = 0.963 * b + w * 0.075; c = 0.57 * c + w * 0.25; d[i] = (a + b + c + w * 0.05) * 0.9; } };
  const filter = (type, f, q = 0.7) => { const x = ac.createBiquadFilter(); x.type = type; x.frequency.value = f; x.Q.value = q; return x; };
  const line = (...n) => n.reduce((a, b) => (a.connect(b), b));
  const wave = (param, f, k) => { const o = ac.createOscillator(), g = ac.createGain(); o.frequency.value = f; g.gain.value = k; o.connect(g).connect(param); o.start(); };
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
  const side = (yaw, at) => Math.sin(at - yaw), front = (yaw, at) => 0.75 + 0.25 * Math.cos(at - yaw);
  return {
    hear(yaw) { rp.pan.value = side(yaw, river) * 0.6; fp.pan.value = side(yaw, fire) * 0.8; rg.gain.value = 0.34 * mix[0] * front(yaw, river); fg.gain.value = 0.2 * mix[1] * front(yaw, fire); },
    set(on) { ac.resume(); out.gain.cancelScheduledValues(ac.currentTime); out.gain.setTargetAtTime(on ? 0.9 : 0, ac.currentTime, on ? 1.1 : 0.25); },
    context: ac, out,
  };
}
