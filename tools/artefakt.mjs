// Pravi samostalnu stranicu samo s prizorom, za pregled prije spajanja na `main`. Računar dobija pun prizor, telefon lakši.
//   node tools/artefakt.mjs <izlaz> <folder paketa three 0.170> [racunar.webp telefon.webp]
// Biblioteka ide uz stranicu, jer stranica za pregled ne smije učitavati s esm.sh.
import fs from 'node:fs';
import path from 'node:path';

const [out, three, wide, tall] = process.argv.slice(2), root = path.join(import.meta.dirname, '../public');
if (!out || !three) throw new Error('Upotreba: node tools/artefakt.mjs <izlaz> <three> [racunar.webp telefon.webp]');
if (JSON.parse(fs.readFileSync(path.join(three, 'package.json'), 'utf8')).version !== '0.170.0') throw new Error('Treba three 0.170.0, ista verzija kao na stranici.');
const put = (name, data) => { const to = path.join(out, name); fs.mkdirSync(path.dirname(to), { recursive: true }); fs.writeFileSync(to, data); };
const copy = (name, from = path.join(root, name)) => put(name, fs.readFileSync(from));
const change = (text, pairs) => pairs.reduce((t, [a, b]) => { if (!(a instanceof RegExp ? a.test(t) : t.includes(a))) throw new Error(`Nema više: ${a}`); return t.replace(a, () => b); }, text);

for (const f of ['brzina.js', 'geo.js', 'kamera.js', 'layers.js', 'scene1530.js', 'svijet1530.js', 'uvod.js', 'style.css', 'klutsch-1531.jpg']) copy(f);
for (const dir of ['data', 'tex', 'tex/lako', 'tex/svijet', 'film', ...fs.readdirSync(path.join(root, 'film'), { withFileTypes: true }).filter((f) => f.isDirectory()).map((f) => `film/${f.name}`)]) for (const f of fs.readdirSync(path.join(root, dir), { withFileTypes: true })) if (f.isFile()) copy(`${dir}/${f.name}`);
for (const f of ['loaders/GLTFLoader.js', 'controls/OrbitControls.js', 'libs/meshopt_decoder.module.js', 'utils/BufferGeometryUtils.js']) copy(`three/addons/${f}`, path.join(three, 'examples/jsm', f));
copy('three/three.module.js', path.join(three, 'build/three.module.js')); copy('three/LICENSE.txt', path.join(three, 'LICENSE'));
copy('uvod/racunar.webp', wide); copy('uvod/telefon.webp', tall);

// Uzak prozor na računaru i dalje dobija pun prizor.
put('app.js', change(fs.readFileSync(path.join(root, 'app.js'), 'utf8'), [['small = phone.matches', "small = matchMedia('(pointer:coarse)').matches && !matchMedia('(any-pointer:fine)').matches"], [/ <a href="cinjenice\.html#podgradje">Više o tome<\/a>\./g, ''], [/<a href="knjiga\.html">(.*?)<\/a>/g, 'putopisu']]));
put('index.html', change(fs.readFileSync(path.join(root, 'index.html'), 'utf8'), [
  ['<!doctype html>', '<!DOCTYPE html>'],
  [/<title>.*?<\/title>/, `<title>Ključ na Sani, 1530. Novi prizor</title>
<meta name="claude:search" content="Interactive 3D scene of the medieval fortress Ključ above the river Sana in 1530, seen from a riverside camp. The visitor enters the scene, looks around, moves between ten viewpoints and switches between morning and sunset light or today's terrain. Photographic ground, rock, forest, grass, water and sky, with people, horses and tents by a fire. In Bosnian, for desktop computers.">`],
  ['<link rel="stylesheet" href="hronologija.css">', ''],
  ['https://esm.sh/three@0.170.0/examples/jsm/', './three/addons/'], ['https://esm.sh/three@0.170.0', './three/three.module.js'],
  [/<script>\/\* Tekst koji[\s\S]*?<\/script>\s*/, ''], [/<script>\/\* Uvodni video[\s\S]*?<\/script>\s*/, ''],
  [/<header class="top">[\s\S]*?<\/header>/, '<header class="top"><span class="brand">Ključ na Sani</span></header>'],
  [/<div id="film">[\s\S]*?<\/div>\s*<script>if[\s\S]*?<\/script>/, ''],
  [/<section id="vrijeme">[\s\S]*?<\/section>/, ''],
  [/<script type="module" src="uvod\.js">[\s\S]*<\/body>/, `<script type="module">
{
  // Prizor na računaru ima oko 45 MB, a na telefonu oko 9: dok se učitava, dugme pokazuje koliko je stiglo, a ako nešto zapne, stranica kaže šta.
  const enter = document.getElementById('enter'), say = (e) => { console.warn(e); if (document.body.classList.contains('ready')) return; const s = document.getElementById('status'); s.hidden = false; s.textContent = 'Prizor se nije učitao. Provjeri internet vezu i osvježi stranicu.'; };
  addEventListener('error', (e) => say(e.message || e.target?.src || 'greška'), true); addEventListener('unhandledrejection', (e) => say(e.reason));
  const all = matchMedia('(pointer:coarse)').matches && !matchMedia('(any-pointer:fine)').matches ? 50 : 66;
  const tick = setInterval(() => {
    if (document.body.classList.contains('ready')) return clearInterval(tick);
    const n = performance.getEntriesByType('resource').filter((r) => /\\.(js|bin|glb|webp|png|json)(\\?|$)/.test(r.name) && r.responseEnd).length;
    enter.textContent = n < all ? \`Učitavanje prizora… \${Math.floor(n / all * 100)} %\` : 'Priprema prizora…';
  }, 300);
  import('./app.js').catch(say);
}
</script></body>`],
]));
const list = fs.readdirSync(out, { recursive: true, withFileTypes: true }).filter((f) => f.isFile());
console.log(`${list.length} datoteka, ${(list.reduce((s, f) => s + fs.statSync(path.join(f.parentPath, f.name)).size, 0) / 1e6).toFixed(1)} MB`);
