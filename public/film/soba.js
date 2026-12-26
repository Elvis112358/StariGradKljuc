/**
 * Soba u glavnoj kuli. Tri svjetla (dan, ognjište, svijeće) su izračunata zasebno, pa plamen stvarno treperi po zidovima.
 * Kralj izlazi iz portreta: boja se odvoji sa slike, složi u lik, lik priđe prozoru i vrati se u sliku.
 */
import { compile, places, picture, okvir, steps } from './okvir.js';

const VERT = steps(`uniform sampler2D tDay, tFire, tWax, tDepth; uniform vec2 uSpan; uniform vec3 uGlow;
  vec3 lin(vec3 v){ return (exp2(v * 17.3) - 1.) / 4000.; }
  // oko se privikava: prema prozoru se slika zatamni i vidi se dolina, prema zidu se otvori
  float measure(){ float s = 0., w = 0.; for (int i = -2; i < 3; i++) for (int j = -2; j < 3; j++) { vec2 u = vec2(uLook.x / 6.2831853 + .5 + float(i) * .032, (.5 - uLook.y / 3.14159265 + float(j) * .045 - uSpan.x) / uSpan.y); float k = exp(-float(i * i + j * j) * .22);
      vec3 c = lin(textureLod(tDay, u, 4.).rgb) * uGlow.x + lin(textureLod(tFire, u, 3.).rgb) + lin(textureLod(tWax, u, 3.).rgb); s += k * log2(dot(c, vec3(.3, .6, .1)) + .004); w += k; }
    return exp2(clamp(-s / w * .62 - .9, -3.6, 3.1)); }
  float far(vec2 u){ return max(.3, textureLod(tDepth, vec2(u.x, (u.y - uSpan.x) / uSpan.y), 0.).r * 8.); }`, 'far(at)', 'vEye');
const FRAG = `#version 300 es
precision highp float;
in vec2 q; in vec3 vDir; in float vFar; flat in float vEye; out vec4 o;
uniform sampler2D tDay, tFire, tWax, tDepth, tNoise, tKing, tKing2, tLess, tPaint;
uniform vec4 uLook; uniform vec2 uPix, uSpan; uniform float uTime, uGrain, uStir, uGone;
uniform vec3 uGlow, uFire, uFlame[3], uSun, uWinN, uWinC, uWinU;
uniform vec3 uPort[4];         // sredina, desno, gore, normala
uniform vec4 uKing[2]; uniform vec4 uCard[2]; // smjer lika (xyz) i pola visine; vidljivost, odnos, nagib, udaljenost
const float PI = 3.14159265;
vec3 lin(vec3 v){ return (exp2(v * 17.3) - 1.) / 4000.; }
float nz(vec2 p){ return textureLod(tNoise, p / 256., 0.).r; }
float fbm(vec2 p){ return nz(p) * .55 + nz(p * 2.13 + 7.7) * .29 + nz(p * 4.31 + 3.1) * .16; }
vec2 toUv(vec3 d){ return vec2(atan(d.x, -d.z) / (2. * PI) + .5, (.5 - asin(clamp(d.y, -1., 1.)) / PI - uSpan.x) / uSpan.y); }
vec4 king(sampler2D tex, vec3 d, vec4 k, vec4 c, float seed){
  if (c.x <= 0.) return vec4(0.);
  float z = dot(d, k.xyz); if (z < .5) return vec4(0.);
  vec3 rt = normalize(vec3(-k.z, 0., k.x)), up = cross(rt, k.xyz); vec2 s = vec2(dot(d, rt), dot(d, up)) / z / k.w;
  float h = clamp(s.y * .5 + .5, 0., 1.);
  s.x += (sin(uTime * .62 + seed) * .010 + sin(uTime * 1.43 + seed) * .004) * h; s.y += sin(uTime * 1.25 + seed) * .0035 * smoothstep(.45, .75, h);          // stoji i diše
  s.x += (fbm(vec2(s.x * 3. + seed, s.y * 2.2 - uTime * .32)) - .5) * .045 * (1. - h) * smoothstep(.0, .35, abs(s.x) * 1.4);                              // ogrtač se pri dnu polako talasa
  float melt = 1. - c.x; s += (vec2(fbm(s * 5. + uTime * .25), fbm(s * 5. + 40. - uTime * .22)) - .5) * .30 * melt * melt;
  vec2 uv = vec2(s.x / c.y * .5 + .5, .5 - s.y * .5); if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1.) return vec4(0.);
  vec2 e = uPix.yy * uLook.z / k.w; vec4 t = textureGrad(tex, uv, vec2(e.x / c.y, 0.), vec2(0., e.y));
  // boja se slaže po komadima, od grudi prema rubovima
  float grain = fbm(s * 9.) * .55 + fbm(s * 26. + 9.) * .25 + length(s - vec2(0., .25)) * .30, on = smoothstep(grain - .10, grain + .02, c.x * 1.32 - .12), rim = on * (1. - smoothstep(grain + .02, grain + .20, c.x * 1.32 - .12));
  float soft = t.a - textureGrad(tex, uv + vec2(.012 / c.y, .004), vec2(e.x * 6., 0.), vec2(0., e.y * 6.)).a * .5 - textureGrad(tex, uv - vec2(.012 / c.y, -.004), vec2(e.x * 6., 0.), vec2(0., e.y * 6.)).a * .5; vec3 col = t.rgb * t.rgb; col = col * .95 + vec3(1., .62, .24) * (rim * .55 * step(.02, melt) + max(soft, 0.) * .55);
  float thin = (.58 + .26 * fbm(s * 3.2 + vec2(0., uTime * .12)) + .04 * sin(uTime * 2.1 + s.y * 7.)) * smoothstep(-1., -.62, s.y + .12 * fbm(s * 4. + uTime * .2)) + .06; return vec4(col, t.a * on * thin);
}
void main(){
  float cy = cos(uLook.x), sy = sin(uLook.x), cp = cos(uLook.y), sp = sin(uLook.y);
  vec3 f = vec3(sy * cp, sp, -cy * cp), r = vec3(cy, 0., sy), u = cross(r, f); vec2 s = q * vec2(uLook.w, 1.) * uLook.z;
  vec3 d = vDir == vec3(0.) ? normalize(f + r * s.x + u * s.y) : normalize(vDir); vec2 uv = toUv(d); float pix = 2. * uLook.z * uPix.y / PI; vec2 dx = vec2(pix * .5 / max(.25, sqrt(1. - d.y * d.y)), 0.), dy = vec2(0., pix / uSpan.y);
  if (uv.y < 0. || uv.y > 1.) { o = vec4(vec3(.012, .010, .008), 1.); return; }
  // portret: kad se boja pokrene, slika teče u sebi; kad kralja nema, ostane prazna tamna daska
  vec3 paint = vec3(0.); float at = dot(uPort[0], uPort[3]) / dot(d, uPort[3]); vec3 h = d * at - uPort[0]; vec2 pp = vec2(dot(h, uPort[1]) / dot(uPort[1], uPort[1]), dot(h, uPort[2]) / dot(uPort[2], uPort[2])); float inside = at > 0. ? smoothstep(1., .985, abs(pp.x)) * smoothstep(1., .99, abs(pp.y)) : 0., live = 0.;
  if (inside > 0.) { vec2 w = (vec2(fbm(pp * 4. + vec2(0., -uTime * .5)), fbm(pp * 4. + 30. + vec2(uTime * .4, 0.))) - .5) * .34 * uStir * (1. - dot(pp, pp) * .4); vec2 k = clamp(pp + w, -1., 1.) * vec2(.5, -.5) + .5, g = vec2(1., -1.) * uLook.z * uPix.y / length(uPort[2]) * at; vec3 a = textureGrad(tPaint, k, vec2(g.x * 1.4, 0.), vec2(0., g.y)).rgb, b = textureGrad(tLess, k, vec2(g.x * 1.4, 0.), vec2(0., g.y)).rgb;
    float gone = smoothstep(.0, .35, uGone * 1.4 - (fbm(pp * 5. + 3.) * .75 + .3 * length(pp - vec2(0., .1)))); live = uStir * (1. - .6 * gone); vec3 c = mix(a * a, b * b, gone); vec2 mid = toUv(normalize(uPort[0]));
    float n = log2(float(textureSize(tDay, 0).x) * .0075), m = n - log2(float(textureSize(tDay, 0).x) / float(textureSize(tFire, 0).x)); paint = c * (lin(textureLod(tDay, mid, n).rgb) * uGlow.x + lin(textureLod(tFire, mid, m).rgb) * uGlow.y + lin(textureLod(tWax, mid, m).rgb) * uGlow.z) / .085; }
  vec3 day = lin(textureGrad(tDay, uv, dx, dy).rgb), fire = lin(textureGrad(tFire, uv, dx, dy).rgb), wax = lin(textureGrad(tWax, uv, dx, dy).rgb);
  fire /= 1. + dot(fire, vec3(.4, .5, .1)) * uGlow.y * vEye * 1.5;  // ložište ne izgori u jednu žutu mrlju
  day /= 1. + max(dot(day, vec3(.3, .6, .1)) * vEye - .5, 0.) * .35;  // sunčana mrlja na podu zadrži boju dasaka
  vec3 L = (day * uGlow.x + fire * uGlow.y + wax * uGlow.z); L = mix(L, paint * (1. + live * 1.2), inside);
  float dist = textureLod(tDepth, uv, 0.).r * 8.;
  // snop sunca kroz prozor, s prašinom
  float beam = 0., jit = fract(textureLod(tNoise, gl_FragCoord.xy / 256., 0.).g * 7. + fract(uTime * 3.7)); float sn = dot(uSun, uWinN), wide = length(uWinU);
  if (dot(d, normalize(uWinC)) > -.1) for (int i = 0; i < 16; i++) { float t = .8 + (float(i) + jit) * .28; if (t > dist) break; vec3 p = d * t; float k = dot(uWinC - p, uWinN) / sn; vec3 g = p + uSun * k - uWinC; float side = dot(g, uWinU) / (wide * wide); if (k > 0. && k < 5.5) beam += smoothstep(1., .72, abs(side)) * smoothstep(.62, .46, abs(g.y)) * (.55 + .9 * fbm(p.xz * 2.1 + vec2(p.y * 2.3 - uTime * .07, uTime * .05))); }
  L += vec3(1., .88, .70) * beam * .28 * .055 * uGlow.x;
  vec4 a = king(tKing, d, uKing[0], uCard[0], 0.), b = king(tKing2, d, uKing[1], uCard[1], 3.); vec4 K = a.a > b.a ? a : b;
  float open = vEye; L *= open; L = L * (1. - K.a) + K.rgb * K.a * .95;
  // ACES kriva, s blažim gornjim krajem da se kroz prozor vidi dolina
  float top = max(L.r, max(L.g, L.b)); L *= 1. / (1. + top * .10); L *= .92; vec3 c = clamp((L * (2.51 * L + .03)) / (L * (2.43 * L + .59) + .14), 0., 1.); c = pow(c, vec3(1. / 2.2));
  // plamen svijeća
  for (int i = 0; i < 3; i++) { float D = length(uFlame[i]); vec3 e = uFlame[i] / D; float z = dot(d, e); if (z < .9) continue; vec3 rt = normalize(vec3(-e.z, 0., e.x)); vec2 k = vec2(dot(d, rt), dot(d, cross(rt, e))) / z * D; float wob = (nz(vec2(uTime * 3.1, float(i) * 17.)) - .5) * (1. + 3. * uStir), tall = .034 * (1. + (nz(vec2(uTime * 5.3, float(i) * 31.)) - .5) * (.3 + uStir)); float y = k.y / tall; k.x -= wob * .010 * y * y; float body = .0062 * sqrt(clamp(y + .12, 0., 1.)) * (1. - clamp(y, 0., 1.)) * 1.7; float a = smoothstep(body + .0016, body - .0014, abs(k.x)) * step(-.12, y) * step(y, 1.);
    c = mix(c, mix(vec3(1., .62, .22), vec3(1., .95, .80), smoothstep(.0, .6, 1. - abs(k.x) / max(body, .0005)) * smoothstep(-.05, .3, y)), a * .96); float g = dot(k - vec2(0., tall * .4), k - vec2(0., tall * .4)); c += vec3(1., .55, .20) * (.20 * exp(-g * 900.) + .055 * exp(-g * 60.)) * (.85 + .3 * wob); }
  // vatra na ognjištu
  float fd = length(uFire.xz); vec2 fh = uFire.xz / fd; float along = dot(d.xz, fh); if (along > .2) { vec3 h2 = d * (fd / along) - uFire; float side = dot(h2.xz, vec2(-fh.y, fh.x)), hgt = h2.y; if (abs(side) < .7 && hgt > -.1 && hgt < 1.) { float x = side / .30, y = hgt / .56; float n = fbm(vec2(side * 13., hgt * 11. - uTime * 3.6)) * .7 + fbm(vec2(side * 27., hgt * 21. - uTime * 6.) + 11.) * .3; float tongue = 1. - abs(x + (n - .5) * .9 * y) * (1. + y * .8) - y * 1.02 + (n - .46) * 1.5; float a = smoothstep(.06, .5, tongue) * smoothstep(-.02, .06, hgt); vec3 hot = mix(vec3(1., .33, .05), vec3(1., .84, .46), smoothstep(.2, .85, tongue)); c = 1. - (1. - c) * (1. - hot * a * .85); c += vec3(1., .42, .12) * .10 * exp(-(side * side + (hgt - .12) * (hgt - .12)) * 9.); } }
  c *= 1. - .22 * smoothstep(.35, 2.1, dot(q, q)); vec2 g2 = gl_FragCoord.xy + floor(fract(uTime * 7.13) * 251.); float gr = textureLod(tNoise, g2 / 256., 0.).g + textureLod(tNoise, g2.yx / 256. + .37, 0.).g - 1.; c += gr * uGrain * (1. - .5 * dot(c, vec3(.33))); o = vec4(c, 1.);
}`;
// Zrnca boje: polaze s portreta, slože se u lik, prelaze do prozora i vraćaju se. Prašina u snopu ide istim crtežom.
const PVERT = `#version 300 es
layout(location=0) in vec3 aFrom; layout(location=1) in vec3 aTo; layout(location=2) in vec3 aThen; layout(location=3) in vec4 aCol; layout(location=4) in vec3 aCol2;
uniform vec4 uLook; uniform float uTime, uHeight; uniform vec3 uLeg; uniform vec3 uWindT; out vec4 vCol;
float sm(float a, float b, float x){ x = clamp((x - a) / (b - a), 0., 1.); return x * x * (3. - 2. * x); }
void main(){ float r = aCol.a; vec3 p, c = aCol.rgb; float a = 0., size = 1.;
  float k = clamp((uLeg.y * 1.7 - r * .7), 0., 1.), e = sm(0., 1., k); vec3 A = uLeg.x < .5 ? aFrom : uLeg.x < 1.5 ? aTo : aThen, B = uLeg.x < .5 ? aTo : uLeg.x < 1.5 ? aThen : aFrom;
  vec3 mid = (A + B) * .5 + vec3(sin(r * 40.), .45 + .35 * sin(r * 73.), cos(r * 57.)) * .38; p = mix(mix(A, mid, e), mix(mid, B, e), e); p += vec3(sin(uTime * 1.7 + r * 90.), sin(uTime * 1.3 + r * 50.), cos(uTime * 1.5 + r * 70.)) * .035 * sin(3.14159 * k);
  c = mix(aCol.rgb, aCol2, uLeg.x < .5 ? e : uLeg.x < 1.5 ? 1. : 1. - e); a = sm(0., .10, k) * (1. - sm(.86, 1., k)) * uLeg.z; size = .0052 + .0065 * fract(r * 17.);
  float cy = cos(uLook.x), sy = sin(uLook.x), cp = cos(uLook.y), sp = sin(uLook.y); vec3 f = vec3(sy * cp, sp, -cy * cp), rt = vec3(cy, 0., sy), up = cross(rt, f); float z = dot(p, f); if (z < .1 || a <= 0.) { gl_Position = vec4(2., 2., 2., 1.); gl_PointSize = 1.; vCol = vec4(0.); return; }
  gl_Position = vec4(dot(p, rt) / z / uLook.z / uLook.w, dot(p, up) / z / uLook.z, 0., 1.); gl_PointSize = clamp(size / z / uLook.z * uHeight * .5, 1.2, 14.); vCol = vec4(c, a); }`;
const PFRAG = `#version 300 es
precision mediump float; in vec4 vCol; out vec4 o; void main(){ vec2 k = gl_PointCoord * 2. - 1.; float d = dot(k, k); if (d > 1.) discard; o = vec4(vCol.rgb * 1.25 + .06, vCol.a * (1. - d * d)); }`;

const ease = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export const PRICA = 25;
const GAIN = [2.4, 2.4]; // vatra i svijeće prema dnevnom svjetlu

export async function soba(canvas, { folder, start, az: deg, at: eye, flames, hearth, sun, win, portrait, king, ready }) {
  const az = deg * Math.PI / 180, c0 = Math.cos(az), s0 = Math.sin(az), loc = ([x, y, z]) => { const a = x - eye[0], b = y - eye[1]; return [a * c0 - b * s0, z - eye[2], -(a * s0 + b * c0)]; }, dir = ([x, y, z]) => [x * c0 - y * s0, z, -(x * s0 + y * c0)];
  const F = flames.map(loc), FIRE = loc(hearth), P = [loc(portrait.at), dir(portrait.right).map((v) => v * portrait.w / 2), dir(portrait.up).map((v) => v * portrait.h / 2), dir(portrait.out)];
  const cards = king.map((k) => { const a = k.az * Math.PI / 180 - az, e = k.el * Math.PI / 180; return { dir: [Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)], ...k }; });
  const turnTo = king.map((k) => { const a = k.az * Math.PI / 180 - az; return Math.atan2(Math.sin(a), Math.cos(a)); });
  let info, at, prog, pp, pat, dust = null, count = 0, story = -1, sum = 0, began = 0; const seen = [0, 0];
  const { gl, api, set, sharpen, noise, begin } = okvir(canvas, { start, low: -0.55, top: 0.55, wide: 74, draw({ t, dt, still, look, step, width, height, triangle }) {
    if (story >= 0) { story += dt || 0.016; if (story > PRICA) { story = -1; api.done?.(); } }
    const T = story, on = T >= 0, stir = on ? ease(0, 2.2, T) * (1 - ease(4.6, 6, T)) + ease(20.6, 21.8, T) * (1 - ease(23.4, 24.8, T)) : 0, gone = on ? ease(2.4, 4.8, T) * (1 - ease(22.2, 24.2, T)) : 0;
    seen[0] = on ? ease(3.2, 5.8, T) * (1 - ease(11, 13, T)) : 0; seen[1] = on ? ease(12.4, 14.8, T) * (1 - ease(20.2, 22.2, T)) : 0;
    // pogled polako prati kralja do prozora i nazad; čim posjetilac sam okrene sliku, dalje gleda kuda on hoće
    if (on && !still && api.touched < began) { const to = T < 2.6 || T > 21.6 ? [api.portraitAt[0] - 0.06, -0.03] : T < 11.4 ? [turnTo[0], -0.05] : [turnTo[1] + 0.12, -0.03]; api.lead(...to, 1 - Math.exp(-(dt || 0.016) * 0.75)); }
    const leg = !on ? [0, 0, 0] : T < 7 ? [0, (T - 1.4) / 4.6, 1] : T < 16 ? [1, (T - 10.8) / 4.2, 1] : [2, (T - 20) / 4.2, 1]; if (leg[1] <= 0 || leg[1] >= 1) leg[2] = 0;
    const w = (f, k) => Math.sin(t * f) * 0.5 + Math.sin(t * f * 1.73 + k) * 0.3 + Math.sin(t * f * 3.1 + 2 * k) * 0.2; sum += ((Math.random() - 0.5) * 0.5 - sum) * Math.min(1, dt * 14);
    const glow = [1 + 0.05 * Math.sin(t * 0.11), GAIN[0] *(1 + (still ? 0 : 0.20 * w(5.3, 1) + sum * 0.7)), GAIN[1] * (1 + (still ? 0 : 0.05 * w(7.1, 2) + sum * 0.18 + stir * (0.35 * w(11, 3) - 0.18)))];
    gl.disable(gl.BLEND); gl.useProgram(prog);
    for (const [i, n] of ['tDay', 'tFire', 'tWax', 'tDepth', 'tNoise', 'tKing', 'tKing2', 'tLess', 'tPaint'].entries()) gl.uniform1i(at[n], i);
    gl.uniform4f(at.uLook, ...look); gl.uniform3f(at.uStep, ...step); gl.uniform2f(at.uPix, 1 / width, 1 / height); gl.uniform2f(at.uSpan, info.gore, info.visina); gl.uniform1f(at.uTime, t); gl.uniform1f(at.uGrain, 0.05); gl.uniform1f(at.uStir, stir); gl.uniform1f(at.uGone, gone); gl.uniform3f(at.uGlow, ...glow); gl.uniform3f(at.uFire, ...FIRE); gl.uniform3fv(at.uFlame, F.flat());
    gl.uniform3f(at.uSun, ...dir(sun)); gl.uniform3f(at.uWinN, ...dir(win.out)); gl.uniform3f(at.uWinC, ...loc(win.at)); gl.uniform3f(at.uWinU, ...dir(win.right).map((v) => v * win.w / 2)); gl.uniform3fv(at.uPort, P.flat());
    gl.uniform4fv(at.uKing, cards.flatMap((k) => [...k.dir, k.half])); gl.uniform4fv(at.uCard, cards.flatMap((k, i) => [seen[i], k.ratio, 0, k.far]));
    triangle();
    if (dust && leg[2] && !still) { gl.useProgram(pp); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(dust); gl.uniform4f(pat.uLook, ...look); gl.uniform1f(pat.uTime, t); gl.uniform1f(pat.uHeight, height); gl.uniform3f(pat.uLeg, ...leg); gl.drawArrays(gl.POINTS, 0, count); }
  } });
  prog = compile(gl, VERT, FRAG); at = places(gl, prog, ['tDay', 'tFire', 'tWax', 'tDepth', 'tNoise', 'tKing', 'tKing2', 'tLess', 'tPaint', 'uLook', 'uStep', 'uPix', 'uSpan', 'uTime', 'uGrain', 'uStir', 'uGone', 'uGlow', 'uFire', 'uFlame', 'uSun', 'uWinN', 'uWinC', 'uWinU', 'uPort', 'uKing', 'uCard']);
  pp = compile(gl, PVERT, PFRAG); pat = places(gl, pp, ['uLook', 'uTime', 'uHeight', 'uLeg']);
  set(4, noise, false);
  const file = (n) => picture(`${folder}/${n}.webp`);
  const [data, day, warm, wax, depth, less, whole] = await Promise.all([fetch(`${folder}/soba.json`).then((r) => r.json()), file('dan'), file('vatra'), file('svijece'), file('dubina'), file('prazan'), file('portret')]);
  info = data; set(0, day, true); set(1, warm, true); set(2, wax, true); set(3, depth, false); set(7, less, true, true); set(8, whole, true, true);
  const blank = { data: new Uint8Array(4), width: 1, height: 1 }; set(5, blank, false); set(6, blank, false);
  ready?.(); begin();
  Promise.all([file('pred'), file('prozor'), file('portret')]).then(async ([a, b, por]) => {
    set(5, a, true, true); set(6, b, true, true);
    // zrnca: boja sa slike i mjesto na liku, uzeti iz samih slika
    const read = (img, w) => { const h = Math.round(img.height * w / img.width), k = new OffscreenCanvas(w, h), g = k.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0, w, h); return { w, h, d: g.getImageData(0, 0, w, h).data }; };
    const A = read(a, 192), B = read(b, 192), R = read(por, 96), rows = [], N = 5200; let guard = 0;
    const onCard = (I, k) => { for (let n = 0; n < 400; n++) { const x = Math.random(), y = Math.random(), i = (Math.floor(y * I.h) * I.w + Math.floor(x * I.w)) * 4; if (I.d[i + 3] < 128) continue; const rt = [-k.dir[2], 0, k.dir[0]], l = Math.hypot(rt[0], rt[2]); rt[0] /= l; rt[2] /= l; const f = k.dir, up = [rt[1] * f[2] - rt[2] * f[1], rt[2] * f[0] - rt[0] * f[2], rt[0] * f[1] - rt[1] * f[0]], sx = (x * 2 - 1) * k.half * k.ratio, sy = (1 - y * 2) * k.half; return { p: [0, 1, 2].map((j) => (f[j] + rt[j] * sx + up[j] * sy) * k.far), c: [I.d[i] / 255, I.d[i + 1] / 255, I.d[i + 2] / 255] }; } return null; };
    while (rows.length < N && guard++ < N * 2) { const m = onCard(A, cards[0]), n = onCard(B, cards[1]); if (!m || !n) continue; const x = 0.12 + Math.random() * 0.76, y = 0.18 + Math.random() * 0.8, i = (Math.floor(y * R.h) * R.w + Math.floor(x * R.w)) * 4; rows.push([...[0, 1, 2].map((j) => P[0][j] + P[1][j] * (x * 2 - 1) + P[2][j] * (1 - y * 2)), ...m.p, ...n.p, R.d[i] / 255, R.d[i + 1] / 255, R.d[i + 2] / 255, Math.random(), ...m.c]); }
    dust = gl.createVertexArray(); gl.bindVertexArray(dust); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(rows.flat()), gl.STATIC_DRAW); let off = 0; for (const [i, n] of [3, 3, 3, 4, 3].entries()) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 64, off); off += n * 4; } count = rows.length; api.sharp = true;
  }).catch((e) => console.error(e));
  Object.assign(api, { done: null, awake: () => story >= 0, call(from = 0) { if (story < 0 && api.sharp) { story = from; began = performance.now() + 60; } }, at: (T) => { story = T; }, portraitAt: [Math.atan2(P[0][0], -P[0][2]), Math.atan2(P[0][1], Math.hypot(P[0][0], P[0][2]))] });
  return api;
}
