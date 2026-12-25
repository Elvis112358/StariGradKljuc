import assert from 'node:assert/strict';
import { once } from 'node:events';
import { request } from 'node:http';
import { after, test } from 'node:test';

process.env.PORT = '39417';
const { server } = await import('../server.js');
if (!server.listening) await once(server, 'listening');
after(() => { server.closeAllConnections(); server.close(); });

// Sirovi http jer fetch sam normalizuje "..".
const get = (path, headers = {}) => new Promise((done, fail) => {
  request({ port: 39417, path, headers }, (r) => { r.size = 0; r.on('data', (b) => { r.size += b.length; }); r.on('end', () => done(r)); }).on('error', fail).end();
});

test('služi stranicu i podatke', async () => {
  for (const [path, type] of [['/', 'text/html'], ['/app.js', 'text/javascript'], ['/style.css', 'text/css'], ['/data/terrain.bin', 'application/octet-stream'],
    ['/data/kljuc1530.glb', 'model/gltf-binary'], ['/data/kljuc1530-lako.glb', 'model/gltf-binary'], ['/tex/lako/bedem.webp', 'image/webp'], ['/data/mask1530.png', 'image/png'], ['/knjiga.html', 'text/html'], ['/cinjenice.html', 'text/html'], ['/hronologija/A01.webp', 'image/webp']]) {
    const r = await get(path);
    assert.equal(r.statusCode, 200, path);
    assert.match(r.headers['content-type'], new RegExp(type));
  }
});

test('video šalje cijeli ili u dijelovima, kako traži Safari', async () => {
  const all = await get('/uvod/racunar.mp4'), part = await get('/uvod/racunar.mp4', { Range: 'bytes=0-1' }), rest = await get('/uvod/racunar.mp4', { Range: 'bytes=1000-' });
  assert.equal(all.statusCode, 200);
  assert.equal(all.headers['content-type'], 'video/mp4');
  assert.equal(Number(all.headers['content-length']), all.size);
  assert.equal(part.statusCode, 206);
  assert.equal(part.size, 2);
  assert.equal(part.headers['content-range'], `bytes 0-1/${all.size}`);
  assert.equal(rest.size, all.size - 1000);
  assert.equal((await get('/uvod/racunar.mp4', { Range: `bytes=${all.size}-` })).statusCode, 416);
});

test('ponovna posjeta ne preuzima datoteku koja se nije promijenila', async () => {
  for (const headers of [{}, { 'Accept-Encoding': 'gzip' }]) for (const path of ['/', '/app.js', '/data/kljuc1530.glb', '/uvod/racunar.mp4']) {
    const first = await get(path, headers), tag = first.headers.etag;
    assert.match(tag, /^"[^"]+"$/, path);
    for (const known of [tag, `W/${tag}`, `"staro", ${tag}`]) {
      const again = await get(path, { ...headers, 'If-None-Match': known });
      assert.equal(again.statusCode, 304, `${path} ${known}`);
      assert.equal(again.size, 0);
      assert.equal(again.headers.etag, tag);
      assert.equal(again.headers['cache-control'], 'no-cache');
    }
    const changed = await get(path, { ...headers, 'If-None-Match': '"staro"' });
    assert.equal(changed.statusCode, 200, path);
    assert.equal(changed.size, first.size);
  }
});

test('sabijena i nesabijena datoteka imaju različite oznake', async () => {
  assert.notEqual((await get('/app.js')).headers.etag, (await get('/app.js', { 'Accept-Encoding': 'gzip' })).headers.etag);
});

test('dio videa se nastavlja samo ako je video isti', async () => {
  const all = await get('/uvod/racunar.mp4'), Range = 'bytes=0-1';
  assert.equal((await get('/uvod/racunar.mp4', { Range })).headers.etag, all.headers.etag);
  assert.equal((await get('/uvod/racunar.mp4', { Range, 'If-Range': all.headers.etag })).statusCode, 206);
  const other = await get('/uvod/racunar.mp4', { Range, 'If-Range': '"staro"' });
  assert.equal(other.statusCode, 200);
  assert.equal(other.size, all.size);
});

test('ne izlazi iz public/', async () => {
  for (const path of ['/../package.json', '/%2e%2e/package.json', '/..%5cserver.js', '/nema.js', '/%zz']) {
    assert.equal((await get(path)).statusCode, 404, path);
  }
});
