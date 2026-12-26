/**
 * Živi snimak: panorama izračunata praćenjem svjetla (tools/blender/film.py), a voda, trava, krošnje, oblaci,
 * vatra, dim i ptice se pomjeraju uživo. Jedan crtež preko cijelog ekrana, pa radi i na slabijoj grafici.
 */
import { compile, places, picture, okvir, steps } from './okvir.js';

const VERT = steps(`uniform sampler2D tScene, tMask; uniform float uHigh;
  // Oko se privikava: gledanje prema svijetlom nebu malo zatamni sliku, kao na kameri.
  float measure(){ float s = 0.; for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) { vec2 u = vec2(uLook.x / 6.2831853 + .5 + float(i) * .05, (.5 - uLook.y / 3.14159265 + float(j) * .05) / uHigh);
    vec4 c = textureLod(tScene, u, 7.); s += mix(.62, dot(c.rgb, vec3(.3, .6, .1)), c.a); }
    return clamp(pow(.44 / max(s / 9., .08), .32), .86, 1.2); }
  float far(vec2 u){ u.y /= uHigh; if (u.y > 1.) return 60000.; ivec2 n = textureSize(tMask, 0); return .1 * exp2(texelFetch(tMask, ivec2(int(fract(u.x) * float(n.x)), min(int(u.y * float(n.y)), n.y - 1)), 0).r * 19.); }`, 'far(at)', 'vLight');
const FRAG = `#version 300 es
precision highp float;
in vec2 q; in vec3 vDir; in float vFar; flat in float vLight; out vec4 o;
uniform sampler2D tScene, tSky, tMask, tNoise, tLoop;
uniform vec4 uLook;            // skretanje, nagib, tan(pola visine), odnos stranica
uniform float uTime, uHigh, uSkyHigh, uAz, uGrain, uLevel;
uniform vec3 uFire, uSmokeWind; uniform vec2 uPix, uFloor; uniform vec4 uBirds[7]; uniform vec4 uFlags[4];
uniform vec4 uLoop, uGrid; // pokret koji se ponavlja: gdje je u panorami; mreža slika, koja je na redu i koliko ih je
const float PI = 3.14159265;
float nz(vec2 p){ return textureLod(tNoise, p / 256., 0.).r; }
float fbm(vec2 p){ return nz(p) * .55 + nz(p * 2.13 + 7.7) * .29 + nz(p * 4.31 + 3.1) * .16; }
vec4 nearby(vec2 u){ ivec2 n = textureSize(tMask, 0), k = ivec2(floor(u * vec2(n) - .5)); vec4 v; for (int i = 0; i < 4; i++) { ivec2 a = k + ivec2(i & 1, i >> 1); v[i] = texelFetch(tMask, ivec2((a.x + n.x) % n.x, clamp(a.y, 0, n.y - 1)), 0).r; } return v; }
// sjena oblaka na jednoj tački maske; miješaju se četiri susjedne, pa je rub gladak i preko ivice brda. Na dalekim planinama nema sjena: udaljenost je tamo zapisana u koracima od nekoliko stotina metara, pa bi bile iz kocki
float shade(ivec2 k, ivec2 n, vec3 d){ k.x = (k.x + n.x) % n.x; float r = .1 * exp2(texelFetch(tMask, clamp(k, ivec2(0), n - 1), 0).r * 19.); vec2 g = d.xz * r;
  return r > 3600. ? 0. : smoothstep(.46, .66, fbm(g * .0052 + vec2(uTime * .021, -uTime * .012))) * smoothstep(25., 90., r) * smoothstep(3600., 1400., r) * .85; }
vec2 toUv(vec3 d){ return vec2(atan(d.x, -d.z) / (2. * PI) + .5, .5 - asin(clamp(d.y, -1., 1.)) / PI); }
float away(vec2 u){ u.y /= uHigh; if (u.y > 1.) return 60000.; ivec2 n = textureSize(tMask, 0); return .1 * exp2(texelFetch(tMask, ivec2(int(fract(u.x) * float(n.x)), clamp(int(u.y * float(n.y)), 0, n.y - 1)), 0).r * 19.); }
vec4 scene(vec2 uv, vec2 dx, vec2 dy){ return uv.y > uHigh ? vec4(0.) : textureGrad(tScene, vec2(uv.x, uv.y / uHigh), vec2(dx.x, dx.y / uHigh), vec2(dy.x, dy.y / uHigh)); }
vec3 heaven(vec2 uv, vec2 dx, vec2 dy){ float v = min(uv.y, uSkyHigh - .002) / uSkyHigh; float up = clamp((.5 - uv.y) * 2., 0., 1.);
  // oblaci plove, viši brže od onih na horizontu
  vec2 k = vec2(uv.x + uTime * 4.5e-5, v); k += (vec2(nz(uv * vec2(1100., 700.) + uTime * .05), nz(uv * vec2(1100., 700.) + 90. - uTime * .04)) - .5) * .0016 * up;
  return textureGrad(tSky, k, vec2(dx.x, dx.y / uSkyHigh), vec2(dy.x, dy.y / uSkyHigh)).rgb; }
vec4 still(float n, vec2 k, float lod){ n = mod(n, uGrid.w); vec2 cell = vec2(mod(n, uGrid.x), floor(n / uGrid.x)); return textureLod(tLoop, (cell + k) / uGrid.xy, lod); }
vec3 whole(vec3 d, vec2 dx, vec2 dy){ vec2 u = toUv(d); vec4 c = scene(u, dx, dy); return mix(heaven(u, dx, dy), c.rgb, c.a); }
void main(){
  float cy = cos(uLook.x), sy = sin(uLook.x), cp = cos(uLook.y), sp = sin(uLook.y);
  vec3 f = vec3(sy * cp, sp, -cy * cp), r = vec3(cy, 0., sy), u = cross(r, f);
  vec2 s = q * vec2(uLook.w, 1.) * uLook.z; float rim = dot(q, q);
  vec3 d = vDir == vec3(0.) ? normalize(f + r * s.x + u * s.y) : normalize(vDir);
  // iza ivice bližeg predmeta otvori se dio koji panorama ne vidi: tu se produži ono što je iza, a ne sam predmet
  if (vDir != vec3(0.)) { vec2 g = toUv(d); float z = away(g), best = z; if (min(vFar, z) < 90. && abs(log(vFar / z)) > .05) { vec2 to = g; for (int i = 0; i < 8; i++) { float t = float(i) * .785398; for (int j = 1; j < 4; j++) { vec2 k = g + vec2(cos(t), sin(t) * 2.) * float(j) * .0006; float y = away(k); if (y > best * 1.03) { best = y; to = k; } } } float a = (to.x - .5) * 2. * PI, e = (.5 - to.y) * PI; d = vec3(sin(a) * cos(e), sin(e), -cos(a) * cos(e)); } }
  vec2 uv = toUv(d); float pix = 2. * uLook.z * uPix.y / PI; vec2 dx = vec2(pix * .5 / max(.25, sqrt(1. - d.y * d.y)), 0.), dy = vec2(0., pix);
  vec2 mu = vec2(uv.x, uv.y / uHigh); vec4 m = uv.y > uHigh ? vec4(0., 0., 0., 1.) : textureLod(tMask, mu, 0.); float body = clamp((1. - m.a) * 2., 0., 1.);
  float dist = .1 * exp2((uv.y > uHigh ? 0. : texelFetch(tMask, ivec2(fract(mu.x) * vec2(textureSize(tMask, 0)).x, mu.y * vec2(textureSize(tMask, 0)).y), 0).r) * 19.); vec3 at = d * dist;
  // vjetar: naleti putuju preko livade, a vlati i krošnje se povijaju prema tome koliko su blizu
  float gust = fbm(at.xz * .09 + vec2(-uTime * .75, uTime * .3)), rough = nz(at.xz * 1.9 + vec2(uTime * 1.7, 3.)) - .5;
  float near = m.g > .75 ? .16 : .035, amp = m.g * near * (.35 + 1.5 * gust) / max(dist, 1.6) / PI;
  // na ivici dva predmeta (šator i trava iza njega) ništa se ne pomjera, inače se ivica iskrza
  vec4 ring = uv.y > uHigh ? vec4(0.) : nearby(mu); float edge = max(max(ring.x, ring.y), max(ring.z, ring.w)) - min(min(ring.x, ring.y), min(ring.z, ring.w)), calm = 1. - smoothstep(.012, .03, edge); amp *= calm;
  vec2 lean = vec2(sin(uTime * (m.g > .75 ? 1.3 : 2.3) + fbm(at.xz * .35) * 9.) * .6 + rough * 1.4, (rough + sin(uTime * 1.9 + at.x * .7) * .3) * .35) * amp;
  vec2 to = uv + lean; if (m.g > .02) { vec4 there = textureLod(tMask, vec2(to.x, to.y / uHigh), 0.); to = mix(uv, to, smoothstep(.02, .3, there.g) * (1. - smoothstep(.010, .025, m.r - there.r))); }
  // zastave na šatorima: talas ide od koplja prema kraju platna
  for (int i = 0; i < 4; i++) { vec4 z = uFlags[i]; if (z.w <= 0.) continue; float x = (z.x - (uv.x - .5) * 2. * PI) / z.z, y = ((.5 - uv.y) * PI - z.y) / z.w; if (x > -.05 && x < 1.5 && abs(y) < 2.) {
    float k = smoothstep(0., .8, x) * smoothstep(1.5, 1.15, x) * smoothstep(2., 1.3, abs(y)); float w = sin(x * 7.5 - uTime * 6.3) * .6 + sin(x * 12.6 - uTime * 9.1 + 1.) * .25 + (nz(vec2(uTime * .8, float(i) * 9.)) - .5) * 1.2; to = uv + vec2(cos(x * 7.5 - uTime * 6.3) * z.z * .035 / (2. * PI), w * z.w * .30 / PI) * k; } }
  // ljudi i konji se jedva primjetno njišu i dišu, svako u svom ritmu
  if (body > .05) { float ph = nz(at.xz * .4) * 40., up = clamp(at.y - uFloor.x + uFloor.y * at.z, 0., 2.); to = uv + vec2(sin(uTime * .83 + ph) * .6 + sin(uTime * 1.9 + ph * 1.7) * .25, sin(uTime * 1.45 + ph) * .35 + .1) * body * calm * up * .0085 / max(dist, 1.) / PI; }
  vec4 c = scene(to, dx, dy); vec3 col = c.rgb;
  // čovjek koji se zaista kreće: slike izračunate jedna po jedna, a između dvije se pretapa
  if (uLoop.z > 0.) { vec2 k = (uv - uLoop.xy) / uLoop.zw; if (all(greaterThan(k, vec2(0.))) && all(lessThan(k, vec2(1.)))) {
    vec2 px = vec2(textureSize(tLoop, 0)) / uGrid.xy; float lod = clamp(log2(max(dy.y / uLoop.w * px.y, 1.)), 0., 2.); vec2 rim2 = exp2(lod) * .5 / px; k = clamp(k, rim2, 1. - rim2);
    float n = floor(uGrid.z); vec4 a = mix(still(n, k, lod), still(n + 1., k, lod), uGrid.z - n); col = mix(col, a.rgb, a.a); } }
  float nearFire = length(at - uFire); if (nearFire < 6.) col *= 1. + vec3(.42, .20, .06) * exp(-nearFire * .75) * (nz(vec2(uTime * 11., 2.)) + nz(vec2(uTime * 27., 9.)) - .7);
  col *= 1. + m.g * (gust - .5) * .22 * smoothstep(120., 8., dist);
  // sjene oblaka idu preko padina
  if (c.a > .02) { ivec2 n = textureSize(tMask, 0); vec2 k = mu * vec2(n) - .5, e = fract(k); ivec2 b = ivec2(floor(k));
    float cl = mix(mix(shade(b, n, d), shade(b + ivec2(1, 0), n, d), e.x), mix(shade(b + ivec2(0, 1), n, d), shade(b + ivec2(1, 1), n, d), e.x), e.y); col *= mix(vec3(1.), vec3(.66, .70, .78), cl); }
  // voda: odraz panorame na talasima koji teku, preko izračunate slike dna
  if (m.b > .01 && d.y < -.0005) {
    float t = uLevel / d.y; vec2 w = d.xz * t, flow = vec2(.62, .78); w = vec2(dot(w, flow), dot(w, vec2(-flow.y, flow.x)));
    float e = .05 + t * .0035, foot = t * t * pix * PI / -uLevel, w1 = 1. - smoothstep(.2, .9, foot), w2 = 1. - smoothstep(.06, .28, foot), w3 = 1. - smoothstep(.8, 3.4, foot); vec2 p1 = vec2(w.x * .55 - uTime * .75, w.y * 1.15), p2 = vec2(w.x * 1.7 - uTime * 1.25, w.y * 3.1 + uTime * .2), p3 = vec2(w.x * .16 - uTime * .3, w.y * .42);
    #define H(o) (nz(p1 + (o) * vec2(.55, 1.15)) * .55 * w1 + nz(p2 + (o) * vec2(1.7, 3.1)) * .2 * w2 + nz(p3 + (o) * vec2(.16, .42)) * .55 * w3)
    float h0 = H(vec2(0.)); vec2 g = vec2(H(vec2(e, 0.)) - h0, H(vec2(0., e)) - h0) / e * .062;
    vec3 n = normalize(vec3(-(g.x * flow.x - g.y * flow.y), 1., -(g.x * flow.y + g.y * flow.x)));
    vec3 rf = reflect(d, n); rf.y = abs(rf.y) + .004; float fr = .02 + .98 * pow(1. - clamp(dot(-d, n), 0., 1.), 5.);
    vec3 re = whole(normalize(rf), dx * (2. + 3. * (1. - w1)), dy * (2. + 14. * (1. - w1))), bed = mix(col, vec3(.075, .265, .215), .55);
    float leaf = clamp(re.g * 1.15 - re.b, 0., .5) * 2.; re *= mix(vec3(1.), vec3(.56, .68, .70), leaf);  // obala se u vodi vidi tamnija i zelenija nego što jeste
    vec3 wet = sqrt(mix(bed * bed, re * re, clamp(fr * 1.25, 0., 1.)));
    float glint = smoothstep(.60, .86, nz(p1 * .9 + 3.) * .6 + nz(p3 * 2.3 + 8.) * .5) * (.35 + .65 * w1); wet += vec3(.62, .72, .80) * glint * mix(.045, .20 * smoothstep(.5, .8, nz(p2 * vec2(1.3, 2.2) + 5.)), w2);
    col = mix(col, wet, m.b * .9);
  }
  col = mix(heaven(uv, dx, dy), col, c.a);
  // vatra i dim stoje na svom mjestu u prostoru, pa ih zaklanja ono što je ispred
  float fd = length(uFire.xz); vec2 fh = uFire.xz / fd; float along = dot(d.xz, fh);
  if (along > .2) { float t = fd / along; vec3 h = d * t - uFire; float side = dot(h.xz, vec2(-fh.y, fh.x)), hgt = h.y;
    if (abs(side) < 9. && hgt > -.3 && hgt < 26. && dist > fd - .55) {
      float x = side / .52, y = hgt / 1.05; vec2 k = vec2(side * 5., hgt * 4.2 - uTime * 5.2); float n = fbm(k) * .7 + fbm(k * 2.1 + 11.) * .3;
      float tongue = 1. - abs(x + (n - .5) * .9 * y) * (1. + y * .8) - y * 1.02 + (n - .46) * 1.5; float a = smoothstep(.04, .5, tongue) * smoothstep(-.02, .10, hgt);
      vec3 hot = mix(vec3(1., .33, .05), vec3(1., .86, .48), smoothstep(.2, .85, tongue)); col = 1. - (1. - col) * (1. - hot * a * .92);
      col += vec3(1., .42, .12) * .10 * exp(-dot(vec2(side, hgt - .3), vec2(side, hgt - .3)) * 1.3) * (.8 + .3 * nz(vec2(uTime * 9., 4.)));
      float rise = hgt - .5, bend = rise * rise * .028 + sin(rise * .5 - uTime * .7) * .12 * rise * .3, wide = .22 + rise * .17; float sx = (side - bend) / wide;
      if (rise > 0.) { vec2 z = vec2(side * 1.1 - bend, rise * .75 - uTime * .85) / (1. + rise * .035); float puff = fbm(z * 1.7) * .6 + fbm(z * 3.9 + 5.) * .4; float den = exp(-sx * sx * 1.6) * smoothstep(.30, .72, puff + .12) * smoothstep(0., .9, rise) * smoothstep(24., 5., rise);
        col = mix(col, vec3(.70, .71, .73), den * .42); }
    } }
  for (int i = 0; i < 7; i++) { vec4 b = uBirds[i]; vec3 e = b.xyz; float L = length(e); e /= L; float cs = dot(d, e); if (cs > .9990 && c.a < .5) { vec3 bx = normalize(vec3(-e.z, 0., e.x)); vec2 k = vec2(dot(d, bx), d.y - e.y * cs) * L / .95; float wing = abs(k.x), fl = b.w * (wing - .15) * (1.4 - wing * .5); float body = smoothstep(.13 - wing * .05, .06, abs(k.y - fl)) * smoothstep(1.05, .85, wing); col = mix(col, vec3(.10, .10, .12), body * .8); } }
  col *= vLight; col *= 1. - .17 * smoothstep(.35, 2.1, rim);
  col = mix(col, col * col * (3. - 2. * col), .22);
  vec2 g2 = gl_FragCoord.xy + floor(fract(uTime * 7.13) * 251.); float gr = textureLod(tNoise, g2 / 256., 0.).g + textureLod(tNoise, g2.yx / 256. + .37, 0.).g - 1.;
  col += gr * uGrain * (1. - .5 * dot(col, vec3(.33))); o = vec4(col, 1.);
}`;

export async function snimak(canvas, { folder, start, fire, level, floor = [level + 2.6, 0], flags = [], loop, ready }) {
  const birds = new Float32Array(28), cloth = new Float32Array(16); cloth.set(flags.flat());
  let info, at, prog, play = null, now = 0;
  const { gl, api, set, sharpen, noise, begin } = okvir(canvas, { start, draw({ t, look, step, width, height, triangle }) {
    now = t;
    for (let i = 0; i < 7; i++) { const a = t * (0.075 + i * 0.007) + i * 1.1, r = 26 + i * 7; birds[i * 4] = -78 + i * 6 + Math.cos(a) * r; birds[i * 4 + 1] = 62 + i * 4 + Math.sin(a * 1.7) * 5; birds[i * 4 + 2] = -104 + Math.sin(a) * r; birds[i * 4 + 3] = Math.sin(t * 8 + i * 2) * 0.45 * (Math.sin(t * 0.55 + i) > 0.1 ? 1 : 0.1) + 0.14; }
    for (const [i, n] of ['tScene', 'tSky', 'tMask', 'tNoise', 'tLoop'].entries()) gl.uniform1i(at[n], play ? i : Math.min(i, 3));
    if (play) { gl.uniform4f(at.uLoop, ...play.gdje); gl.uniform4f(at.uGrid, ...play.mreza, (t - play.from) / play.trajanje % 1 * play.slika, play.slika); }
    gl.uniform4f(at.uLook, ...look); gl.uniform3f(at.uStep, ...step); gl.uniform1f(at.uTime, t); gl.uniform1f(at.uHigh, info.visina); gl.uniform1f(at.uSkyHigh, info.nebo); gl.uniform1f(at.uGrain, 0.05); gl.uniform1f(at.uLevel, level); gl.uniform3f(at.uFire, ...fire); gl.uniform2f(at.uFloor, ...floor); gl.uniform2f(at.uPix, 1 / width, 1 / height); gl.uniform4fv(at.uBirds, birds); gl.uniform4fv(at.uFlags, cloth);
    triangle();
  } });
  prog = compile(gl, VERT, FRAG); gl.useProgram(prog); at = places(gl, prog, ['tScene', 'tSky', 'tMask', 'tNoise', 'tLoop', 'uLoop', 'uGrid', 'uLook', 'uStep', 'uTime', 'uHigh', 'uSkyHigh', 'uGrain', 'uLevel', 'uFire', 'uFloor', 'uPix', 'uBirds', 'uFlags']);
  set(3, noise, false);
  const [data, small, sky, mask] = await Promise.all([fetch(`${folder}/prizor.json`).then((r) => r.json()), picture(`${folder}/prizor-mali.webp`), picture(`${folder}/nebo.webp`), picture(`${folder}/maska.webp`)]);
  info = data; const first = set(0, small, true); set(1, sky, true); set(2, mask, false);
  ready?.(); begin();
  sharpen(0, first, `${folder}/prizor.webp`).then(() => { api.sharp = true; return loop && moving(); }).catch((e) => console.error(e));
  /** Pokret stigne poslije velike slike; ona već pokazuje njegov prvi kadar, pa nema skoka. */
  async function moving() { const [d, img] = await Promise.all([fetch(`${folder}/${loop}.json`).then((r) => r.json()), picture(`${folder}/${loop}.webp`)]); set(4, img, true, true); img.close(); play = { ...d, from: now }; api.moving = true; }
  return api;
}
