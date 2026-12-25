/**
 * Život na tvrđavi poslije klika na vrata: zastave na vjetru, čavke oko kula i ljudi (ljudi.js).
 * Zastave su bez znakova i zamišljene; crvena na Taboru je ista kao u modelu, samo se ovdje pokreće.
 */
import * as T from 'three';
import { ljudi } from './ljudi.js';

/** Vrh kule: istok, sjever, visina; visina koplja, dužina i širina platna, boja. */
const FLAGS = [
  [70.47, -47.66, 25.5, 3.4, 2.7, 1.05, 0x24407a], [146.2, -88.48, 24.4, 2.2, 1.5, 0.62, 0x24407a],
  [131.17, -57.62, 11.5, 2.5, 1.9, 0.78, 0x24407a], [187.05, -78.32, 9.6, 2.5, 1.9, 0.78, 0x24407a],
  [12.42, -11.8, 18.1, 2.9, 2.2, 1.15, 0x8c1d1a],
];
const WIND = new T.Vector2(0.95, 0.32).normalize();

function flags(time) {
  const g = new T.Group(), wood = new T.MeshStandardMaterial({ color: 0x5b4630, roughness: 0.9 });
  for (const [k, [e, n, y, high, long, wide, color]] of FLAGS.entries()) {
    const pole = new T.Mesh(new T.CylinderGeometry(0.028, 0.045, high, 7), wood); pole.position.set(e, y + high / 2, -n); pole.castShadow = false;
    const tip = new T.Mesh(new T.ConeGeometry(0.055, 0.22, 6), wood); tip.position.set(e, y + high + 0.1, -n);
    const cloth = new T.PlaneGeometry(1, 1, 26, 8), uv = cloth.attributes.uv, m = new T.MeshStandardMaterial({ color, roughness: 0.92, side: T.DoubleSide });
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, { uTime: time, uSize: { value: new T.Vector3(long, wide, k * 1.7) }, uWind: { value: WIND } });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        uniform float uTime; uniform vec3 uSize; uniform vec2 uWind; varying vec2 vCloth;
        // Platno: talas ide od koplja prema kraju i raste, a slobodni kraj malo pada kad vjetar popusti.
        vec3 fly(vec2 q){
          float t = uTime + uSize.z, gust = .72 + .28 * sin(t * .43) * sin(t * .19 + 1.), u = q.x, a = u * uSize.x;
          float w = (sin(a * 3.1 - t * 6.2 + q.y * .9) * .13 + sin(a * 5.7 - t * 9.1 - q.y * 1.7) * .045) * u * (1.4 - .4 * gust) * min(1., uSize.x * .6);
          float drop = (1. - gust) * a * a * .30 + .05 * a, half_ = uSize.y * .5 * (1. - .42 * u);
          return vec3(uWind.x * a * (.90 + .10 * gust) - uWind.y * w, q.y * 2. * half_ - drop, uWind.y * a * (.90 + .10 * gust) + uWind.x * w);
        }`).replace('#include <beginnormal_vertex>', `vec2 cq = vec2(uv.x, uv.y - .5); vCloth = uv;
        vec3 c0 = fly(cq), cu = fly(cq + vec2(.02, 0.)) - c0, cv = fly(cq + vec2(0., .04)) - c0; vec3 objectNormal = normalize(cross(cu, cv));`)
        .replace('#include <begin_vertex>', 'vec3 transformed = c0;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vCloth;').replace('#include <map_fragment>', `
        if (vCloth.x > .72 && abs(vCloth.y - .5) < (vCloth.x - .72) * .95) discard; // lastin rep
        diffuseColor.rgb *= .86 + .14 * sin(vCloth.x * 140.) * sin(vCloth.y * 70.); diffuseColor.rgb *= 1. - .35 * smoothstep(.05, 0., vCloth.x);`)
        .replace('#include <opaque_fragment>', 'outgoingLight += diffuseColor.rgb * .10; // platno propušta svjetlo\n#include <opaque_fragment>');
    };
    uv.needsUpdate = true;
    const c = new T.Mesh(cloth, m); c.position.set(e, y + high - wide * 0.55, -n); c.frustumCulled = false; g.add(pole, tip, c);
  }
  return g;
}

/** Čavke: jato koje kruži oko kula, poneka zaroni niz stijenu. Sve se računa na grafici. */
function birds(time) {
  // tijelo i krila od dva zgloba; aWing: 0 tijelo, 1 zglob, 2 vrh
  const P = [], W = [], tri = (...v) => { for (const [x, y, z, w] of v) { P.push(x, y, z); W.push(w); } };
  const nose = [0, 0, 0.24, 0], tail = [0, 0, -0.24, 0], l = [-0.045, 0.02, 0.03, 0], r = [0.045, 0.02, 0.03, 0], low = [0, -0.05, 0.04, 0];
  tri(nose, l, r); tri(l, tail, r); tri(nose, low, l); tri(nose, r, low); tri(l, low, tail); tri(r, tail, low); tri([0, 0, -0.16, 0], [-0.06, 0, -0.33, 0], [0.06, 0, -0.33, 0]);
  for (const s of [-1, 1]) {
    const a = [s * 0.03, 0.01, 0.11, 0], b = [s * 0.03, 0.01, -0.09, 0], c = [s * 0.19, 0.01, 0.13, 1], d = [s * 0.19, 0.01, -0.08, 1], e = [s * 0.36, 0.01, 0.02, 2], f = [s * 0.34, 0.01, -0.07, 2];
    tri(a, b, c); tri(b, d, c); tri(c, d, e); tri(d, f, e);
  }
  const g = new T.InstancedBufferGeometry(), N = 46, A = new Float32Array(N * 4), B = new Float32Array(N * 4), rnd = (k) => { const x = Math.sin(k * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); };
  const homes = [[71, 24, 48, 13, 0.36], [146, 20, 86, 15, 0.3], [184, 6, 77, 13, 0.24], [118, 14, 58, 26, 0.1]];
  for (let i = 0; i < N; i++) {
    let pick = rnd(i), h = homes[0]; for (const q of homes) { h = q; if ((pick -= q[4]) < 0) break; }
    A.set([h[0], h[1] + (rnd(i + 90) - 0.35) * 9, h[2], h[3] * (0.65 + rnd(i + 50) * 1.1)], i * 4);
    B.set([rnd(i + 7) * 6.283, (0.32 + rnd(i + 21) * 0.2) * (rnd(i + 33) < 0.72 ? 1 : -1), 0.85 + rnd(i + 64) * 0.35, rnd(i + 77)], i * 4);
  }
  g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('aWing', new T.Float32BufferAttribute(W, 1));
  g.setAttribute('aHome', new T.InstancedBufferAttribute(A, 4)); g.setAttribute('aFly', new T.InstancedBufferAttribute(B, 4)); g.instanceCount = N;
  const m = new T.MeshBasicMaterial({ color: 0x0d0d12, side: T.DoubleSide });
  m.onBeforeCompile = (s) => {
    s.uniforms.uTime = time;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
      attribute float aWing; attribute vec4 aHome, aFly; uniform float uTime;
      vec3 path(float t){
        float a = aFly.x + t * aFly.y * (9. / aHome.w + .35), wob = sin(t * .23 + aFly.x * 3.), r = aHome.w * (1. + .28 * sin(t * .17 + aFly.w * 9.));
        float dive = pow(max(0., sin(t * .11 + aFly.w * 40.)), 12.) * 9.;
        return aHome.xyz + vec3(cos(a) * r + wob * 3., sin(t * .31 + aFly.w * 20.) * 2.6 - dive, sin(a) * r * .8 + sin(t * .19 + aFly.x) * 4.);
      }`).replace('#include <begin_vertex>', `
        vec3 at = path(uTime), go = path(uTime + .08) - at, before = at - path(uTime - .25);
        vec3 f = normalize(go), sideways = normalize(cross(vec3(0., 1., 0.), f)); float turn = clamp(dot(normalize(go) - normalize(before), sideways) * 2.2, -.9, .9);
        vec3 up = normalize(cross(f, sideways) + sideways * turn); sideways = normalize(cross(up, f));
        float beat = uTime * (8.5 + aFly.w * 3.) + aFly.x * 5., glide = smoothstep(.1, .5, sin(uTime * .7 + aFly.w * 30.)), flap = mix(sin(beat), .22, glide) * .75;
        vec3 q = position; float s1 = sign(q.x), reach = abs(q.x);
        if (aWing > .5) { float in_ = min(reach, .19), out_ = max(0., reach - .19), a1 = flap, a2 = flap * .9 + mix(cos(beat) * .45, -.12, glide); q.x = s1 * (in_ * cos(a1) + out_ * cos(a2)); q.y += in_ * sin(a1) + out_ * sin(a2); }
        vec3 transformed = at + (sideways * q.x + up * q.y + f * q.z) * aFly.z * smoothstep(7., 16., distance(cameraPosition, at));`);
  };
  const mesh = new T.Mesh(g, m); mesh.frustumCulled = false;
  return mesh;
}

export async function zivot({ group, model, sun, ground, camera }) {
  const time = { value: 0 }, all = new T.Group(); all.visible = false;
  all.add(flags(time), birds(time)); group.add(all);
  const still = []; model.traverse((o) => { if (o.isMesh && /^tabor_crvena/.test(o.name)) still.push(o); });
  const people = await ljudi({ sun, model, ground, camera }).catch((e) => { console.warn(e); return null; });
  if (people) all.add(people.group);
  return {
    group: all, people,
    show(on) { all.visible = on; for (const o of still) o.visible = !on; },
    animate(t) { if (all.visible) { time.value = t % 3600; people?.animate(t); } },
  };
}
