/** Koliko grafici stvarno treba za jednu sliku, u milisekundama. Gdje preglednik to ne mjeri (iPhone), `cost()` je null. */
export function stopwatch(gl) {
  const find = () => gl?.getExtension?.('EXT_disjoint_timer_query_webgl2');
  let ext = find(), query = null, state = 'free', cost = null;
  return {
    start() {
      if (!ext || state !== 'free' || gl.isContextLost()) return;
      query = gl.createQuery(); gl.beginQuery(ext.TIME_ELAPSED_EXT, query); state = 'open';
    },
    stop() { if (state === 'open') { gl.endQuery(ext.TIME_ELAPSED_EXT); state = 'waiting'; } },
    cost() {
      if (state === 'waiting' && gl.getQueryParameter(query, gl.QUERY_RESULT_AVAILABLE)) {
        if (!gl.getParameter(ext.GPU_DISJOINT_EXT)) { const ms = gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6; cost = cost === null ? ms : cost * 0.6 + ms * 0.4; }
        gl.deleteQuery(query); state = 'free';
      }
      return cost;
    },
    reset() { ext = find(); state = 'free'; cost = null; }, // nakon gubitka WebGL konteksta stari upiti ne vrijede, a dodatak se traži ponovo
  };
}

/** Oštrina u pokretu: manja kad grafika ne stiže, veća čim ima mjesta. `ms` je trošak slike, a gdje se ne mjeri razmak između slika. */
export function nextRatio(ratio, ms, { least, full, measured }) {
  const [slow, quick] = measured ? [26, 17] : [36, 19];
  if (ms > slow) return Math.max(least, ratio * 0.85);
  if (ms < quick) return Math.min(full, ratio * 1.04);
  return ratio;
}

/**
 * Razmak između slika u mirovanju. Voda, dim i ptice ne smiju uzeti više od pola grafike, a ni toliko
 * dok posjetilac radi u drugom prozoru (`away`) ili dok uvod prekriva prizor (`covered`).
 */
export function restGap(cost, { small, weak, away, covered } = {}) {
  if (covered) return 1000; // tek toliko da pristigle teksture budu spremne
  return Math.max(small ? 32 : 15, cost === null ? (weak ? 80 : 0) : Math.min(250, cost * 2)) * (away ? 4 : 1);
}
