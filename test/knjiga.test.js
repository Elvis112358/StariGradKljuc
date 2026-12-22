import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { test } from 'node:test';
import { PAGES } from '../public/knjiga-tekst.js';

const file = (name) => existsSync(new URL(`../public/knjiga/${name}.webp`, import.meta.url));

test('knjiga ima sve 64 strane, svaku sa skenom', () => {
  for (let n = 1; n <= 64; n++) {
    assert.ok(PAGES[n], `strana ${n}`);
    assert.ok(file(`s${String(n).padStart(2, '0')}`), `sken ${n}`);
    if (PAGES[n].slika) assert.ok(file(`d${String(n).padStart(2, '0')}`), `drvorez ${n}`);
  }
});
