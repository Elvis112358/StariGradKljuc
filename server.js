import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { gzip } from 'node:zlib';

const root = resolve(fileURLToPath(new URL('./public', import.meta.url)));
const compress = promisify(gzip);
const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.jpg': 'image/jpeg',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.glb': 'model/gltf-binary',
  '.bin': 'application/octet-stream',
  '.mp4': 'video/mp4',
};
const cache = new Map();

async function load(path) {
  if (!cache.has(path)) {
    const body = await readFile(path);
    cache.set(path, { body, zipped: await compress(body) });
  }
  return cache.get(path);
}

export const server = createServer(async (request, response) => {
  try {
    const { pathname } = new URL(request.url, 'http://localhost');
    const path = resolve(root, '.' + decodeURIComponent(pathname === '/' ? '/index.html' : pathname));
    const type = types[extname(path)];
    if (!path.startsWith(root + sep) || !type) throw new Error('not found');
    const { body, zipped } = await load(path);
    // Safari pušta video samo ako server zna poslati dio datoteke.
    const [, from, to] = (type === 'video/mp4' && request.headers.range?.match(/^bytes=(\d+)-(\d*)$/)) || [];
    if (from !== undefined) {
      const first = Number(from), last = Math.min(to ? Number(to) : Infinity, body.length - 1);
      if (first > last) return response.writeHead(416, { 'Content-Range': `bytes */${body.length}` }).end();
      return response.writeHead(206, { 'Content-Type': type, 'Cache-Control': 'no-cache', 'Accept-Ranges': 'bytes', 'Content-Range': `bytes ${first}-${last}/${body.length}`, 'Content-Length': last - first + 1 }).end(body.subarray(first, last + 1));
    }
    const useGzip = type !== 'video/mp4' && /\bgzip\b/.test(request.headers['accept-encoding'] ?? '');
    response.writeHead(200, {
      'Content-Type': type,
      'Cache-Control': 'no-cache',
      Vary: 'Accept-Encoding',
      ...(useGzip && { 'Content-Encoding': 'gzip' }),
      ...(type === 'video/mp4' && { 'Accept-Ranges': 'bytes', 'Content-Length': body.length }),
    });
    response.end(useGzip ? zipped : body);
  } catch {
    response.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    response.end('Nije pronađeno');
  }
});

server.listen(Number(process.env.PORT || 3000), '0.0.0.0');
