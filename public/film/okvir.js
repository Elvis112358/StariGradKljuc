/** Zajednički okvir živih snimaka: jedan trokut preko ekrana, okretanje mišem, dodirom i tipkama, kamera „u ruci“ i oštrina prema brzini računara. */
export function compile(gl, vs, fs) {
  const p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); gl.attachShader(p, x); }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  return p;
}
export const places = (gl, prog, names) => Object.fromEntries(names.map((n) => [n, gl.getUniformLocation(prog, n)]));
export const picture = async (url) => { const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`); return createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); };

/**
 * Korak u stranu: ista panorama, ali svaka njena tačka stoji na svojoj udaljenosti, pa se bliže stvari pomjere više od daljih.
 * `depth` je izraz koji iz položaja na slici (0 do 1) daje udaljenost u metrima.
 */
const NX = 1000, NY = 760, CELL = 1.25 * Math.PI * 2 / 3072; // mreža pokriva samo ono što je u kadru, gusto kao slika udaljenosti
export const steps = (head, depth, light) => `#version 300 es
#define NET ${NX}., ${NY}.
#define CELL ${CELL}
layout(location=0) in vec2 p; out vec2 q; out vec3 vDir; out float vFar; flat out float ${light};
uniform vec4 uLook; uniform vec3 uStep; ${head}
void main(){ ${light} = measure(); if (uStep == vec3(0.)) { q = p; vDir = vec3(0.); vFar = 0.; gl_Position = vec4(p, 0., 1.); return; }
  vec2 cell = vec2(NET) , mid = floor(vec2(uLook.x, uLook.y) / CELL + .5); vec2 g = (mid + (p - .5) * vec2(cell.x, -cell.y)) * CELL; float a = g.x, e = clamp(g.y, -1.5707, 1.5707); vec2 at = vec2(a / 6.2831853 + .5, .5 - e / 3.14159265); vec3 d = vec3(sin(a) * cos(e), sin(e), -cos(a) * cos(e)); vFar = ${depth}; vec3 w = d * vFar - uStep;
  float cy = cos(uLook.x), sy = sin(uLook.x), cp = cos(uLook.y), sp = sin(uLook.y); vec3 f = vec3(sy * cp, sp, -cy * cp), r = vec3(cy, 0., sy), u = cross(r, f); float z = dot(w, f);
  vDir = d; gl_Position = vec4(dot(w, r) / uLook.z / uLook.w, dot(w, u) / uLook.z, z - .1, z); q = z > .01 ? gl_Position.xy / z : vec2(0.); }`;

export function okvir(canvas, { start, low = -0.40, top = 0.95, wide = 72, draw }) {
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance' });
  if (!gl) throw new Error('Preglednik nema WebGL 2.');
  const tri = gl.createVertexArray(); gl.bindVertexArray(tri); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  // mreža za korak u stranu, napravi se tek kad zatreba
  let net = null;
  const grid = () => { const v = new Float32Array((NX + 1) * (NY + 1) * 2), f = new Uint32Array(NX * NY * 6); let i = 0; for (let y = 0; y <= NY; y++) for (let x = 0; x <= NX; x++) { v[i++] = x / NX; v[i++] = y / NY; } i = 0; for (let y = 0; y < NY; y++) for (let x = 0; x < NX; x++) { const a = y * (NX + 1) + x, b = a + NX + 1; f[i++] = a; f[i++] = b; f[i++] = a + 1; f[i++] = a + 1; f[i++] = b; f[i++] = b + 1; }
    net = gl.createVertexArray(); gl.bindVertexArray(net); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, f, gl.STATIC_DRAW); };
  const aniso = gl.getExtension('EXT_texture_filter_anisotropic'), most = gl.getParameter(gl.MAX_TEXTURE_SIZE);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  const set = (unit, img, mips, clamp = false) => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
    if (img.data) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, img.width, img.height, 0, gl.RGBA, gl.UNSIGNED_BYTE, img.data); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, clamp ? gl.CLAMP_TO_EDGE : gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, img.data ? gl.REPEAT : gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    if (mips) { gl.generateMipmap(gl.TEXTURE_2D); if (aniso) gl.texParameteri(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4); } return t; };
  /** Mala slika odmah, a velika kad stigne; preveliku smanjuje na ono što grafika prima. */
  const sharpen = async (unit, old, url, clamp) => { let big = await picture(url); if (big.width > most) big = await createImageBitmap(big, { resizeWidth: most, resizeHeight: Math.round(big.height * most / big.width), resizeQuality: 'high', premultiplyAlpha: 'none' }); set(unit, big, true, clamp); if (old) gl.deleteTexture(old); big.close(); };
  // šum: jedan kanal gladak (talasi, vjetar), drugi zrno
  const N = 256, noise = new Uint8Array(N * N * 4); let seed = 1530; const rnd = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
  for (let i = 0; i < N * N; i++) { noise[i * 4] = rnd() * 255; noise[i * 4 + 1] = (rnd() + rnd() + rnd()) / 3 * 255; }
  let yaw = start.yaw, pitch = start.pitch, fov = start.fov, ty = yaw, tp = pitch, tf = fov, drag = null, last = performance.now(), t = 0, stop = false, ratio = Math.min(devicePixelRatio || 1, 2), slow = 0, seen = 0, moved = 0, rest = false, touched = 0; const step = [0, 0, 0];
  const size = () => { const w = Math.round(canvas.clientWidth * ratio), h = Math.round(canvas.clientHeight * ratio); if (w && h && (canvas.width !== w || canvas.height !== h)) { canvas.width = w; canvas.height = h; } };
  const tilt = (a) => Math.min(top, Math.max(low, a));
  canvas.style.touchAction = 'none';
  // Telefon: dva prsta zumiraju, a platno se ne smije mijenjati dok je prst na ekranu, jer to zna oboriti stranicu.
  const coarse = matchMedia('(pointer: coarse)').matches, fingers = new Map(); let pinch = null;
  const spread = () => { const [a, b] = [...fingers.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; }, widest = () => (canvas.clientWidth < canvas.clientHeight ? Math.max(wide, 90) : wide);
  for (const n of ['pointerup', 'pointercancel']) canvas.addEventListener(n, (e) => { fingers.delete(e.pointerId); pinch = null; });
  canvas.addEventListener('pointerdown', (e) => { fingers.set(e.pointerId, [e.clientX, e.clientY]); if (fingers.size === 2) { pinch = [spread(), tf]; drag = null; } if (fingers.size > 1) return; drag = [e.clientX, e.clientY, ty, tp]; moved = 0; touched = performance.now(); canvas.setPointerCapture(e.pointerId); canvas.classList.add('drag'); });
  canvas.addEventListener('pointermove', (e) => { if (fingers.has(e.pointerId)) fingers.set(e.pointerId, [e.clientX, e.clientY]); if (pinch && fingers.size === 2) { tf = Math.min(widest(), Math.max(22, pinch[1] * pinch[0] / spread())); touched = performance.now(); return; } if (!drag) return; const k = (tf * Math.PI / 180) / canvas.clientHeight; moved = Math.max(moved, Math.hypot(e.clientX - drag[0], e.clientY - drag[1])); ty = drag[2] - (e.clientX - drag[0]) * k; tp = tilt(drag[3] + (e.clientY - drag[1]) * k); });
  /** Smjer u kojem je tačka ekrana, u radijanima: skretanje i nagib. */
  const aim = (x, y) => { const h = Math.tan(fov * Math.PI / 360), sx = (x / canvas.clientWidth * 2 - 1) * h * canvas.clientWidth / canvas.clientHeight, sy = (1 - y / canvas.clientHeight * 2) * h, c = Math.cos(pitch), s = Math.sin(pitch), f = c - s * sy, u = s + c * sy; return [yaw + Math.atan2(sx, f), Math.atan2(u, Math.hypot(f, sx))]; };
  for (const n of ['pointerup', 'pointercancel']) canvas.addEventListener(n, (e) => { if (drag && n === 'pointerup' && moved < 6) api.click?.(...aim(e.clientX, e.clientY)); drag = null; canvas.classList.remove('drag'); });
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); tf = Math.min(widest(), Math.max(22, tf * Math.exp(e.deltaY * 0.0009))); }, { passive: false });
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function frame(now) {
    if (stop) return;
    requestAnimationFrame(frame); if (rest) { last = now; return; }
    const gap = now - last, dt = Math.min(0.1, gap / 1000), full = Math.min(devicePixelRatio || 1, 2); last = now; if (!still) t += dt;
    // oštrina prema stvarnoj brzini ovog računara
    if (document.visibilityState === 'visible' && gap < 400) { slow += (gap - slow) * 0.05; if (++seen > 90 && !(coarse && fingers.size)) { if (slow > (coarse ? 40 : 27) && ratio > 0.6) { ratio *= 0.85; seen = 0; } else if (!coarse && slow < 17.4 && ratio < full * 0.98) { ratio = Math.min(full, ratio * 1.08); seen = -300; } } }
    size();
    const k = 1 - Math.exp(-dt * 13); yaw += (ty - yaw) * k; pitch += (tp - pitch) * k; fov += (tf - fov) * k;
    // jedva primjetno ljuljanje, kao kamera u ruci
    const by = still ? 0 : (Math.sin(t * 0.61) * 0.5 + Math.sin(t * 1.37 + 1) * 0.3 + Math.sin(t * 2.9) * 0.08) * 0.0021 * fov / 56, bp = still ? 0 : (Math.sin(t * 0.73 + 2) * 0.5 + Math.sin(t * 1.61) * 0.25 + Math.sin(t * 3.3) * 0.07) * 0.0017 * fov / 56;
    gl.viewport(0, 0, canvas.width, canvas.height);
    const off = Math.hypot(...step) > 0.004; draw({ t, dt, still, step: off ? step : [0, 0, 0], look: [yaw + by, pitch + bp, Math.tan(fov * Math.PI / 360), canvas.width / canvas.height], width: canvas.width, height: canvas.height, triangle() {
      if (!off) { gl.disable(gl.DEPTH_TEST); gl.bindVertexArray(tri); gl.drawArrays(gl.TRIANGLES, 0, 3); return; }
      if (!net) grid(); gl.enable(gl.DEPTH_TEST); gl.clearColor(0.03, 0.03, 0.03, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.bindVertexArray(net); gl.drawElements(gl.TRIANGLES, NX * NY * 6, gl.UNSIGNED_INT, 0); gl.disable(gl.DEPTH_TEST);
    } });
    api.hear?.(yaw);
  }
  const api = { sharp: false, hear: null, click: null, look: (a, b, c) => { ty = a; tp = b; tf = c ?? tf; }, get state() { return { yaw, pitch, fov, ratio, slow }; }, step, aim, sync: (a, b, c) => { yaw = ty = a; pitch = tp = tilt(b); fov = tf = c; }, get touched() { return touched; }, lead(a, b, k) { ty += Math.atan2(Math.sin(a - ty), Math.cos(a - ty)) * k; tp += (tilt(b) - tp) * k; },
    turn: (a, b) => { touched = performance.now(); ty += a; tp = tilt(tp + b); }, pause: (v) => { rest = v; }, stop: () => { stop = true; gl.getExtension('WEBGL_lose_context')?.loseContext(); } };
  return { gl, api, set, sharpen, noise: { data: noise, width: N, height: N }, begin: () => requestAnimationFrame(frame) };
}
