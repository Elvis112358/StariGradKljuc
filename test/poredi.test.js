import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { compare } from '../tools/poredi.mjs';

test('poređenje služi raniju verziju iz Git istorije i sadašnju iz foldera', async () => {
  const server = (await compare('HEAD')).listen(0, '127.0.0.1');
  await new Promise((r) => server.once('listening', r));
  const get = (path) => fetch(`http://127.0.0.1:${server.address().port}${path}`);
  try {
    assert.match(await (await get('/')).text(), /Izmjeri razliku/);
    for (const side of ['prije', 'sada']) assert.match(await (await get(`/${side}/`)).text(), /<body/);
    assert.equal(await (await get('/sada/app.js')).text(), await readFile(new URL('../public/app.js', import.meta.url), 'utf8'));
    for (const bad of ['/sada/../server.js', '/sada/%2e%2e/package.json', '/drugo/app.js', '/prije/nema.js']) assert.equal((await get(bad)).status, 404, bad);
  } finally { server.close(); }
});
