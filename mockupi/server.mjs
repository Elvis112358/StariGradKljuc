/** Server za prijedloge dizajna: /mockupi/ je ovaj folder, a sve ostalo je prava stranica iz public/. Samo za ovaj računar. */
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { extname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = fileURLToPath(new URL('.', import.meta.url)), site = resolve(here, '../public');
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.mp4': 'video/mp4' };

const swap = (text, pairs) => pairs.reduce((t, [from, to]) => { if (!t.includes(from)) throw new Error(`nema više: ${from}`); return t.replace(from, to); }, text);
const NAV = ['<a href="#o">Rekonstrukcija</a><a href="#historija">Historija</a><a href="knjiga.html">Knjiga iz 1531.</a>', (home) => `<a href="${home}#vrijeme">Kroz vrijeme</a><a href="knjiga.html">Knjiga iz 1531.</a><a href="cinjenice.html">Činjenice i izvori</a>`];
/** Prava početna, kakva jeste, s hronologijom umjesto dugog teksta ispod prizora. */
async function page() {
  const html = await readFile(resolve(site, 'index.html'), 'utf8'), from = html.indexOf('<section class="about" id="o">'), to = html.indexOf('</main>');
  return swap(html.slice(0, from) + '<section id="vrijeme"></section>\n' + html.slice(to), [
    [NAV[0], NAV[1]('')],
    ['<link rel="stylesheet" href="style.css">', `<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="mockupi/prizori.css">`],
    ['src="app.js"></script>', `src="app.js?prijedlog"></script><script type="module" src="mockupi/prizori.js"></script>`],
    ['<a class="brand" href="/">', '<a class="brand" href="prijedlog-1.html">'],
  ]);
}
/** Činjenice i izvori: isti tekst koji je danas ispod prizora, premješten na svoju stranicu. */
async function facts() {
  const html = await readFile(resolve(site, 'index.html'), 'utf8'), cut = (a, b) => html.slice(html.indexOf(a), html.indexOf(b));
  let n = 0;
  const about = cut('<section class="about" id="o">', '<section class="about" id="historija">'), history = cut('<section class="about" id="historija">', '</main>').replace(/<li><b>/g, () => `<li id="dogadjaj-${++n}"><b>`);
  return `<!doctype html><html lang="bs"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Činjenice i izvori: Ključ na Sani</title><link rel="icon" href="data:,"><link rel="stylesheet" href="style.css">
<style>.uvodno{max-width:820px;margin:auto;padding:112px 22px 40px}.uvodno h1{font-size:clamp(36px,5vw,60px);margin:0 0 14px}.uvodno p{font-size:18px;margin:0}.time li{scroll-margin-top:80px}.time li:target{background:#1d4042;box-shadow:-14px 0 0 #1d4042,14px 0 0 #1d4042}</style></head><body>
${cut('<header', '<main>').replace(NAV[0], NAV[1]('prijedlog-1.html')).replace('class="brand" href="/"', 'class="brand" href="prijedlog-1.html"')}<main><div class="uvodno"><h1>Činjenice i izvori</h1><p>Ovdje možeš provjeriti svaki podatak iz priče o Ključu: odakle je, koliko je siguran i šta je na slikama pretpostavka.</p></div>
${history}${about}</main><script type="module" src="menu.js"></script></body></html>`;
}
/** „Zakorači u 1530.“ i na računaru ide preko cijelog ekrana, a izlaz vraća početnu s dugmetom (danas je tako samo na telefonu). */
const script = async () => swap(await readFile(resolve(site, 'app.js'), 'utf8'), [
  ['if (phone.matches) screen.enter();', 'screen.enter();'],
  ["if (phone.matches) { // Prizor na telefonu", 'if (true) { // Prizor na telefonu'],
]);

createServer(async (request, response) => {
  const { pathname, search } = new URL(request.url, 'http://localhost'), name = decodeURIComponent(pathname);
  const send = (type, body) => { const b = Buffer.from(body); response.writeHead(200, { 'Content-Type': type, 'Cache-Control': 'no-cache', 'Content-Length': b.length }).end(b); };
  try {
    if (name === '/prijedlog-1.html') return send(types['.html'], await page());
    if (name === '/cinjenice.html') return send(types['.html'], await facts());
    if (name === '/app.js' && search === '?prijedlog') return send(types['.js'], await script());
    if (name === '/mockupi' || name === '/mockupi/') return response.writeHead(302, { Location: '/prijedlog-1.html' }).end();
    const mock = name.startsWith('/mockupi/'), base = mock ? resolve(here) : site;
    const path = resolve(base, '.' + (mock ? name.slice(8) : name).replace(/\/$/, '/index.html')), type = types[extname(path)];
    if (!path.startsWith(base + sep) || !type) throw new Error('nema');
    send(type, await readFile(path));
  } catch (e) { console.error(name, e.message); response.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }).end('Nije pronađeno'); }
}).listen(Number(process.env.PORT || 3300), '127.0.0.1', () => console.log('Prijedlozi: http://localhost:3300/mockupi/'));
