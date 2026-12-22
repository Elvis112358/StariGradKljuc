/**
 * Snima uvodni video iz 3D prizora: npm run uvod, zatim http://localhost:3200. Traži ffmpeg (u PATH-u ili FFMPEG=putanja).
 * Stranica crta sliku po sliku i šalje ih ovdje; rezultat je u public/uvod/, a snimak bez gubitka u privremenom folderu.
 */
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdir, readFile, stat, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { extname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = (p) => fileURLToPath(new URL(p, import.meta.url)), root = resolve(here('../public')), out = join(root, 'uvod'), raw = join(tmpdir(), 'kljuc-uvod');
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.mp4': 'video/mp4' };
/** Mjere videa. Snima se veće, pa se smanji: slika je mirnija, a datoteka manja. `still` je pozadina početne, koja se na računaru prikazuje uvećana. */
export const SIZES = { racunar: { w: 1920, h: 960, to: '1600:800', crf: 27, still: { w: 2560, h: 1280 } }, telefon: { w: 1080, h: 1980, to: '720:1320', crf: 28, still: { w: 1080, h: 1980 } } };

function ffmpeg(args) {
  const p = spawn(process.env.FFMPEG || 'ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...args], { stdio: ['pipe', 'inherit', 'inherit'] });
  p.stdin.on('error', () => {});
  p.done = once(p, 'exit').then(([code]) => { if (code) throw new Error(`ffmpeg: ${code}`); });
  p.done.catch(() => {});
  return p;
}
/** Video se iz boje stranice pojavi sam, jer je stranica tada zauzeta učitavanjem prizora. */
async function encode(name) {
  const { to, crf } = SIZES[name], file = join(out, `${name}.mp4`);
  await mkdir(out, { recursive: true });
  await ffmpeg(['-i', join(raw, `${name}.mkv`), '-vf', `fade=t=in:d=0.6:color=0x102c2e,scale=${to}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p`, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'veryslow', '-profile:v', 'high', '-crf', crf, '-g', '90', '-movflags', '+faststart', '-an', file]).done;
  return (await stat(file)).size;
}
async function body(request) { const parts = []; for await (const c of request) parts.push(c); return Buffer.concat(parts); }

let film = null;
const server = createServer(async (request, response) => {
  const url = new URL(request.url, 'http://localhost'), send = (code, type, b) => response.writeHead(code, { 'Content-Type': type, 'Cache-Control': 'no-store' }).end(b);
  try {
    if (request.method === 'POST') {
      const [, what, name] = url.pathname.split('/'), size = SIZES[name];
      if (!size) throw new Error('nepoznat video');
      if (what === 'pozadina') { const b = await body(request); await mkdir(out, { recursive: true }); await writeFile(join(out, `${name}.webp`), b); return send(200, types['.json'], JSON.stringify({ bytes: b.length })); }
      if (what === 'pocni') {
        await mkdir(raw, { recursive: true });
        film = ffmpeg(['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${size.w}x${size.h}`, '-r', url.searchParams.get('fps'), '-i', '-', '-vf', 'vflip', '-c:v', 'libx264rgb', '-preset', 'ultrafast', '-crf', '4', join(raw, `${name}.mkv`)]);
      } else if (what === 'slika') { if (!film.stdin.write(await body(request))) await once(film.stdin, 'drain'); }
      else if (what === 'kraj') { film.stdin.end(); await film.done; return send(200, types['.json'], JSON.stringify({ bytes: await encode(name) })); }
      else throw new Error('nepoznato');
      return send(200, types['.json'], '{}');
    }
    if (url.pathname === '/') return send(200, types['.html'], await readFile(here('./uvod.html')));
    if (url.pathname === '/uvod-let.js') return send(200, types['.js'], await readFile(here('./uvod-let.js')));
    if (url.pathname === '/mjere.json') return send(200, types['.json'], JSON.stringify(SIZES));
    const path = resolve(root, '.' + decodeURIComponent(url.pathname)), type = types[extname(path)];
    if (!path.startsWith(root + sep) || !type) throw new Error('nema');
    send(200, type, await readFile(path));
  } catch (e) { send(request.method === 'POST' ? 500 : 404, 'text/plain; charset=utf-8', String(e.message)); }
});

if (process.argv[2] === 'kodiraj') for (const name of Object.keys(SIZES)) console.log(name, `${((await encode(name)) / 1e6).toFixed(2)} MB`); // samo ponovo smanji zadnje snimke
else server.listen(Number(process.env.PORT || 3200), '127.0.0.1', () => console.log('Snimanje uvoda: http://localhost:3200'));
