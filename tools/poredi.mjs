/**
 * Poređenje dvije verzije prizora: ranija iz Git istorije, sadašnja iz foldera `public/`.
 *   npm run poredi              ranija = verzija objavljena 22.12.2026.
 *   npm run poredi -- <commit>  ranija = bilo koji commit ili grana
 */
import { execFile } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

const run = promisify(execFile), cwd = fileURLToPath(new URL('..', import.meta.url));
const git = async (...args) => (await run('git', args, { cwd, encoding: 'buffer', maxBuffer: 1 << 27 })).stdout;
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream' };

export async function compare(ref) {
  const commit = (await git('rev-parse', '--verify', `${ref}^{commit}`)).toString().trim(), old = new Map();
  const about = (await git('log', '-1', '--date=format:%d.%m.%Y. %H:%M', '--format=%h, %ad', commit)).toString().trim();
  return createServer(async (request, response) => {
    try {
      const path = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
      const [, side, file] = path.match(/^\/(prije|sada)\/([\w./-]*)$/) ?? [];
      let body, type = types['.html'];
      if (path === '/') body = (await readFile(new URL('./poredi.html', import.meta.url), 'utf8')).replace('{{ranija}}', about);
      else {
        const name = file || 'index.html';
        type = types[extname(name)];
        if (!side || !type || name.split('/').includes('..')) throw new Error('nema');
        if (side === 'sada') body = await readFile(new URL(`../public/${name}`, import.meta.url));
        else {
          if (!old.has(name)) old.set(name, git('show', `${commit}:public/${name}`));
          body = await old.get(name);
        }
      }
      response.writeHead(200, { 'Content-Type': type, 'Cache-Control': 'no-store' }).end(body);
    } catch {
      response.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }).end('Nije pronađeno');
    }
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT || 3100);
  (await compare(process.argv[2] || 'c92a63d')).listen(port, '127.0.0.1', () => console.log(`Poređenje: http://localhost:${port}`));
}
