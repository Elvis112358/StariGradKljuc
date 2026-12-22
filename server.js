import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
const page = await readFile(new URL('./index.html', import.meta.url));
createServer((_, response) => {
  response.writeHead(200, {'Content-Type':'text/html; charset=utf-8'});
  response.end(page);
}).listen(Number(process.env.PORT || 3000), '0.0.0.0');
