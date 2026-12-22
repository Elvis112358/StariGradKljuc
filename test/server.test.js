import assert from 'node:assert/strict';
import { once } from 'node:events';
import { request } from 'node:http';
import { after, test } from 'node:test';

process.env.PORT = '39417';
const { server } = await import('../server.js');
if (!server.listening) await once(server, 'listening');
after(() => { server.closeAllConnections(); server.close(); });

// Sirovi http jer fetch sam normalizuje "..".
const get = (path) => new Promise((done, fail) => {
  request({ port: 39417, path }, (r) => { r.resume(); r.on('end', () => done(r)); }).on('error', fail).end();
});

test('služi stranicu i podatke', async () => {
  for (const [path, type] of [['/', 'text/html'], ['/app.js', 'text/javascript'], ['/style.css', 'text/css'], ['/data/terrain.bin', 'application/octet-stream'],
    ['/data/kljuc1530.glb', 'model/gltf-binary'], ['/data/kljuc1530-lako.glb', 'model/gltf-binary'], ['/tex/lako/bedem.webp', 'image/webp'], ['/data/mask1530.png', 'image/png'], ['/knjiga.html', 'text/html']]) {
    const r = await get(path);
    assert.equal(r.statusCode, 200, path);
    assert.match(r.headers['content-type'], new RegExp(type));
  }
});

test('ne izlazi iz public/', async () => {
  for (const path of ['/../package.json', '/%2e%2e/package.json', '/..%5cserver.js', '/nema.js', '/%zz']) {
    assert.equal((await get(path)).statusCode, 404, path);
  }
});
