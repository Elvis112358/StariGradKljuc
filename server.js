import { createHash } from 'node:crypto';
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
    cache.set(path, { body, zipped: await compress(body), mark: createHash('sha256').update(body).digest('base64url').slice(0, 22) });
  }
  return cache.get(path);
}

export const server = createServer(async (request, response) => {
  try {
    const { pathname } = new URL(request.url, 'http://localhost');
    const path = resolve(root, '.' + decodeURIComponent(pathname === '/' ? '/index.html' : pathname));
    const type = types[extname(path)];
    if (!path.startsWith(root + sep) || !type) throw new Error('not found');
    const { body, zipped, mark } = await load(path);
    const useGzip = type !== 'video/mp4' && /\bgzip\b/.test(request.headers['accept-encoding'] ?? '');
    // Preglednik pita je li datoteka ista; ako jeste, dobije samo 304 i ne preuzima je ponovo.
    const etag = `"${mark}${useGzip ? '-gz' : ''}"`, shared = { 'Cache-Control': 'no-cache', ETag: etag, Vary: 'Accept-Encoding' };
    const known = request.headers['if-none-match']?.split(',').map((t) => t.trim().replace(/^W\//, ''));
    if (known?.some((t) => t === etag || t === '*')) return response.writeHead(304, shared).end();
    // Safari pušta video samo ako server zna poslati dio datoteke.
    const [, from, to] = (type === 'video/mp4' && (request.headers['if-range'] ?? etag) === etag && request.headers.range?.match(/^bytes=(\d+)-(\d*)$/)) || [];
    if (from !== undefined) {
      const first = Number(from), last = Math.min(to ? Number(to) : Infinity, body.length - 1);
      if (first > last) return response.writeHead(416, { 'Content-Range': `bytes */${body.length}` }).end();
      return response.writeHead(206, { ...shared, 'Content-Type': type, 'Accept-Ranges': 'bytes', 'Content-Range': `bytes ${first}-${last}/${body.length}`, 'Content-Length': last - first + 1 }).end(body.subarray(first, last + 1));
    }
    response.writeHead(200, {
      ...shared,
      'Content-Type': type,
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
