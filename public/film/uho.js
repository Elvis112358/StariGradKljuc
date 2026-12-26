/** Jedan izlaz zvuka za cijelu stranicu. iPhone zvuk pušta samo dok traje dodir, a snimak se učita tek poslije njega: zato se izlaz
 *  otvara na sam klik (`ask`), a ako ne krene ili ga telefon prekine, pokušava ponovo na sljedeći dodir. Greška zvuka nikad ne smeta prizoru. */
let ac = null, bound = false; const wanted = new Set();

export const ear = (Make = globalThis.AudioContext) => ac ??= new Make();
/** Pokreni izlaz; `true` kad stvarno svira. */
export async function start() { try { if (ac && ac.state !== 'running') await ac.resume(); } catch (e) { console.info('Zvuk još ne može krenuti:', e?.message); } return ac?.state === 'running'; }
/** Zove se u samom kliku kojim posjetilac otvara mjesto sa zvukom. */
export function ask(Make) {
  try { ear(Make); } catch (e) { console.info('Bez zvuka:', e?.message); return; }
  if (!bound && globalThis.document) {
    bound = true;
    for (const kind of ['touchend', 'pointerup', 'click', 'keydown']) addEventListener(kind, () => { if (wanted.size) start(); }, { capture: true, passive: true });
    document.addEventListener('visibilitychange', () => { if (document.hidden) ac.suspend().catch(() => {}); else if (wanted.size) start(); });
  }
  start();
}
/** Dok neko želi zvuk, svaki dodir provjerava da li još svira. */
export function want(who, on) { if (on) { wanted.add(who); if (ac?.state !== 'running') start(); } else wanted.delete(who); }
