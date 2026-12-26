"""Od Cycles panorame pravi slike za stranicu.  pano.py prizor.exr nebo.exr izlaz [ekspozicija] [izmaglica]"""
import sys, os, json, math, numpy as np, OpenEXR, cv2
from PIL import Image
from ton import load, patch, tone as tone_
src, skyf, out = sys.argv[1:4]; ev = float(sys.argv[4]) if len(sys.argv) > 4 else 1.2; haze = float(sys.argv[5]) if len(sys.argv) > 5 else .7; os.makedirs(out, exist_ok=True)
ch = patch(load(src), sys.argv[6:]); L = "ViewLayer."  # iza izmaglice idu naknadno izračunati dijelovi: datoteka@x0,y0 (udio širine i visine cijele panorame)
c = np.stack([ch[L + "Combined." + k] for k in "RGB"], -1).astype("f4"); a = np.clip(ch[L + "Combined.A"], 0, 1).astype("f4"); z = ch[L + "Depth.Z"].astype("f4"); k = np.rint(ch[L + "Object Index.X"]).astype("u1"); h, w = a.shape; full = w // 2; del ch
s = load(skyf); sky = np.stack([s[q] for q in "RGB"], -1).astype("f4"); sky = np.minimum(sky, 40) * float(os.environ.get("SVOD", 1)); H = sky.shape[0]
# izmaglica ima boju neba pri horizontu u istom smjeru, pa se brda stapaju s nebom
hor = np.minimum(sky[int(H * .5 - H * .055):int(H * .5 - H * .012)], 3).mean(0); n = hor.shape[0]; ker = np.hanning(n // 6); ker /= ker.sum(); hor = np.stack([np.convolve(np.tile(hor[:, i], 3), ker, "same")[n:2 * n] for i in range(3)], -1); hor = cv2.resize(hor[None], (w, 1), interpolation=cv2.INTER_LINEAR)[0]
A = np.maximum(a, 1e-3)[..., None]; fg = c / A; z = np.where(z > 5e4, cv2.erode(z, np.ones((5, 5), "u1")), z); z = np.where((z > 5e4) & (a > .004), cv2.erode(z, np.ones((15, 15), "u1")), z); far = z > 5e4
# rub prema nebu: poluprozirna tačka uzima boju od punih susjeda, inače ostane tamna crta
solid = ((a > .985) & ~far).astype("f4"); W = cv2.GaussianBlur(solid, (0, 0), 1.6); near_c = np.stack([cv2.GaussianBlur(np.minimum(fg[..., i], 6) * solid, (0, 0), 1.6) for i in range(3)], -1) / np.maximum(W, 1e-4)[..., None]; t = (np.clip((.985 - a) * 1.6, 0, 1) * np.clip(W * 40, 0, 1))[..., None]; fg = fg * (1 - t) + near_c * t
d = np.where(far, 0, np.minimum(z, 40000)); T = np.exp(-d / (6200 / haze))[..., None] ** np.array([.8, .95, 1.22], "f4"); fg = fg * T + hor[None] * .92 * (1 - T)
mist = float(os.environ.get("MAGLA", 0))  # magla u dolini: gušća što je tačka niže; oko je na visini iz MAGLA_OKO iznad vode
if mist:
    up = np.sin(math.pi / 2 - (np.arange(h) + .5) / full * math.pi)[:, None]; H0, eye = 16., float(os.environ.get("MAGLA_OKO", 4.5)); run = np.where(far, 4000, np.minimum(z, 4000)); rise = up * run / H0
    dens = mist * math.exp(-eye / H0) * run * np.where(abs(rise) < 1e-3, 1, (1 - np.exp(-np.clip(rise, -8, 60))) / np.where(abs(rise) < 1e-3, 1, rise)); K = np.exp(-np.clip(dens, 0, 6))[..., None]; fg = fg * K + hor[None] * 1.02 * (1 - K)
tone = lambda c: tone_(c, ev)
def glow(c, r): q = cv2.GaussianBlur(cv2.resize(np.minimum(c, 8), (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), r / 8, borderType=cv2.BORDER_REPLICATE); return cv2.resize(q, (w, h), interpolation=cv2.INTER_CUBIC)
fg = np.where(a[..., None] < .004, hor[None], fg); fg = fg * .95 + glow(fg, w / 160) * .05
rgb = tone(fg); blur = cv2.GaussianBlur(rgb, (0, 0), w / 6144 * 1.1); rgb = np.clip(rgb + (rgb - blur) * .45, 0, 1)
im = Image.fromarray((np.dstack([rgb, a]) * 255 + .5).astype("u1")); 
for q_ in (86, 82, 78, 74):  # najviše 4 MB (npm test); gusta trava traži jače sažimanje
    im.save(f"{out}/prizor.webp", quality=q_, method=5, exact=True)
    if os.path.getsize(f"{out}/prizor.webp") < 3.9e6: break
im.resize((1536, round(1536 * h / w)), 3).save(f"{out}/prizor-mali.webp", quality=74, method=5, exact=True)
top = tone(sky[:H // 2 + H // 64] * .95 + .05 * cv2.GaussianBlur(sky[:H // 2 + H // 64], (0, 0), H / 60)); Image.fromarray((top * 255 + .5).astype("u1")).save(f"{out}/nebo.webp", quality=90, method=5)
mw, mh = w // 2, round(h / 2); near = cv2.resize(np.where(far, 1e5, z), (mw, mh), interpolation=cv2.INTER_NEAREST); ld = np.clip(np.log2(np.maximum(near, .1) / .1) / 19, 0, 1); part = lambda q: cv2.resize((q * a).astype("f4"), (mw, mh), interpolation=cv2.INTER_AREA)
sway = np.clip(part((k == 2) * .5 + (k == 3) * 1.), 0, 1); water = part(k == 1); body = part(k == 4)
Image.fromarray((np.dstack([ld, sway, water, 1 - body * .5]) * 255 + .5).astype("u1")).save(f"{out}/maska.webp", lossless=True, exact=True, method=5)
json.dump(dict(visina=h / full, nebo=(H // 2 + H // 64) / H, dubina=[.1, 19]), open(f"{out}/prizor.json", "w")); print({f: os.path.getsize(f"{out}/{f}") // 1024 for f in os.listdir(out)})
