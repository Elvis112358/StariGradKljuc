"""Render poprsja -> slika na dasci: sažeti potezi, laneno-voštan lak, pukotine, oguljen ugao, tanak zlatan rub.  Alfa = visina boje."""
import sys, cv2, numpy as np
from PIL import Image
src, out = sys.argv[1:3]; a = np.asarray(Image.open(src).convert("RGBA"), "f4") / 255; h, w = a.shape[:2]; rng = np.random.default_rng(1461)
c = a[..., :3]; al = a[..., 3:] * (0 if len(sys.argv) > 3 else 1)  # treći argument: ista daska bez kralja
def nz(size, seed, oct=4):
    r = np.random.default_rng(seed); o = 0; k = 1.; t = 0
    for i in range(oct): s = max(2, size / 2 ** i); o = o + k * cv2.resize(r.random((int(h / s) + 3, int(w / s) + 3)).astype("f4"), (w, h), interpolation=cv2.INTER_CUBIC); t += k; k *= .5
    return o / t
bg = np.array([.105, .125, .085], "f4") * (.75 + .5 * nz(260, 1))[..., None] * (1.35 - .7 * np.hypot((np.mgrid[0:h, 0:w][1] / w - .42), (np.mgrid[0:h, 0:w][0] / h - .35))[..., None]); c = c * al + bg * (1 - al)
u = (np.clip(c, 0, 1) * 255).astype("u1")
for _ in range(2): u = cv2.bilateralFilter(u, 9, 26, 7)
k = cv2.stylization(u, sigma_s=9, sigma_r=.22); u = cv2.addWeighted(u, .74, k, .26, 0).astype("f4") / 255
# potezi tempere: sitno šrafiranje u pravcu oblika
g = cv2.cvtColor((u * 255).astype("u1"), cv2.COLOR_RGB2GRAY).astype("f4") / 255; gx, gy = cv2.Sobel(cv2.GaussianBlur(g, (0, 0), 9), cv2.CV_32F, 1, 0), cv2.Sobel(cv2.GaussianBlur(g, (0, 0), 9), cv2.CV_32F, 0, 1); th = np.arctan2(gy, gx) + np.pi / 2
n = rng.random((h, w)).astype("f4"); yy, xx = np.mgrid[0:h, 0:w].astype("f4"); acc = np.zeros((h, w), "f4")
for t in range(-9, 10): acc += cv2.remap(n, xx + np.cos(th) * t, yy + np.sin(th) * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
acc = (acc / 19 - .5) * 2.2; u = u * (1 + .20 * acc[..., None]); lum = u.mean(-1, keepdims=True); u = lum + (u - lum) * .92
lev = np.clip(u, 0, 1); lev = .055 + lev ** 1.02 * .86; varnish = np.array([1.03, .90, .64], "f4"); u = lev * varnish * (.90 + .16 * nz(300, 5))[..., None]
# zlatni rub
d = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]) / w; gold = (d > .030) & (d < .040); wob = nz(40, 8); u[gold] = (np.array([.72, .52, .20]) * (.7 + .5 * wob[gold][:, None])); u[d <= .030] = u[d <= .030] * .55 + np.array([.10, .045, .03]) * .45
# pukotine: granice Voronojevih polja, dvije veličine
def cracks(m, seed, wd):
    p = np.random.default_rng(seed).random((m, 2)) * [w, h]; img = np.full((h, w), 255, "u1"); q = np.stack([xx + 14 * (nz(60, seed + 1) - .5) * 2, yy + 14 * (nz(60, seed + 2) - .5) * 2], -1); from scipy.spatial import cKDTree; dd, _ = cKDTree(p).query(q.reshape(-1, 2), k=2, workers=2); e = (dd[:, 1] - dd[:, 0]).reshape(h, w); return np.clip(1 - e / wd, 0, 1)
cr = np.maximum(cracks(3400, 3, 1.5) * np.clip(nz(200, 11) * 2.6 - 1.05, 0, 1) * .8, cracks(330, 4, 1.7) * .75); u = u * (1 - .50 * cr[..., None])
# oguljen donji ugao i pokoja mrlja: vidi se kreda i drvo
peel = np.clip(1.25 - np.hypot((w - xx) / w / .30, (h - yy) / h / .17) + (nz(46, 21) - .5) * 1.5, 0, 1); peel = np.clip((peel - .30) * 22, 0, 1); inner = np.clip((np.clip(1.25 - np.hypot((w - xx) / w / .30, (h - yy) / h / .17) + (nz(46, 21) - .5) * 1.5, 0, 1) - .55) * 18, 0, 1)
spot = np.clip((nz(26, 31, 3) - .87) * 30, 0, 1) * np.clip((nz(190, 33) - .5) * 5, 0, 1); peel = np.maximum(peel, spot); wood = np.array([.33, .215, .125]) * (.75 + .5 * nz(30, 41)[..., None]); chalk = np.array([.66, .57, .42]) * (.85 + .3 * nz(20, 42)[..., None])
u = u * (1 - peel[..., None]) + (chalk * (1 - inner[..., None]) + wood * inner[..., None]) * peel[..., None]
hgt = np.clip(.62 + .25 * acc - .5 * cr - .45 * peel - .15 * inner, 0, 1); Image.fromarray((np.dstack([np.clip(u, 0, 1), hgt]) * 255 + .5).astype("u1")).save(out); Image.fromarray((np.clip(u, 0, 1) * 255).astype("u1")).save(out.replace(".png", "-boja.png"))
