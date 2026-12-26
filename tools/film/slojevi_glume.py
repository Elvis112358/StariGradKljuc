"""Od slika iz gluma.py pravi pokret koji se ponavlja u snimku.
  slojevi_glume.py osnova.exr mjesto(-prazno.exr i -000.exr) slike(-NNN.exr) izlaz/ime x0,y0,x1,y1 mx0,my0 ekspozicija trajanje [dijelovi kao za pano.py]
Prvi okvir je kadar= slika, drugi početak kadra= mjesta, oboje u udjelima pune panorame.
Daje ime.webp (sve slike u mreži, providne oko lika), ime.json (gdje stoji) i ime-osnova.exr: dio panorame s prvom slikom i sjenom, za pano.py."""
import glob, json, sys
import cv2, numpy as np, OpenEXR
from PIL import Image
from ton import load, patch, tone

base, place, frames, out = sys.argv[1:5]
x0, y0, x1, y1 = map(float, sys.argv[5].split(","))
mx, my = map(float, sys.argv[6].split(","))
ev, seconds, cols, L = float(sys.argv[7]), float(sys.argv[8]), 12, "ViewLayer."


rgb = lambda c: np.stack([c[L + "Combined." + k] for k in "RGB"], -1).astype("f4")
who = lambda c: np.rint(c[L + "Object Index.X"]) == 9
files = sorted(glob.glob(f"{frames}-[0-9][0-9][0-9].exr"))
all_, seen, depth = [], None, None
for f in files:
    c = load(f)
    k, z = who(c), np.where(who(c), c[L + "Depth.Z"], 1e9).astype("f4")
    seen, depth = (k, z) if seen is None else (seen | k, np.minimum(depth, z))
    all_.append(rgb(c))
h, w = seen.shape
W = round(w / (x1 - x0))  # širina pune panorame u kojoj su slike računate

# providnost: svuda gdje se lik u nekoj slici pojavi, malo šire, s mekim rubom
wide = cv2.dilate(seen.astype("u1"), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
alpha = cv2.GaussianBlur(wide.astype("f4"), (0, 0), 1.2)
alpha[alpha < .01] = 0
ys, xs = np.where(alpha > 0)
pad = 2
a0, b0, a1, b1 = max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + 1 + pad, w), min(ys.max() + 1 + pad, h)
assert a0 > 0 and b0 > 0 and a1 < w and b1 < h, "lik izlazi iz kadra"
a1 += -(a1 - a0) % 4 if a1 + (-(a1 - a0) % 4) <= w else 0
b1 += -(b1 - b0) % 4 if b1 + (-(b1 - b0) % 4) <= h else 0
tw, th, a0, b0 = int(a1 - a0), int(b1 - b0), int(a0), int(b0)

# mjesto u osnovnoj panorami, sa sjenom i prvom slikom
B = patch(load(base), sys.argv[9:])
P = B[L + "Depth.Z"].shape[1]
pa, pb = load(f"{place}-prazno.exr"), load(f"{place}-000.exr")
ph, pw = pa[L + "Depth.Z"].shape
i, j = round(mx * P), round(my * P / 2)
cut = {k: np.array(v[j:j + ph, i:i + pw]) for k, v in B.items()}
lum = lambda c: rgb(c).mean(-1)
shade = cv2.GaussianBlur(lum(pb) * ~who(pb) + lum(pa) * who(pb), (0, 0), .6) / np.maximum(cv2.GaussianBlur(lum(pa), (0, 0), .6), 1e-4)
shade = np.clip(shade, .15, 1)
shade = 1 - (1 - shade) * np.clip((.93 - shade) / .12, 0, 1)  # samo sjena, bez zrna; sjena nogu je na ravnom tlu široka jednu tačku
soft = cv2.GaussianBlur(cv2.dilate(who(pb).astype("u1"), np.ones((3, 3), "u1")).astype("f4"), (0, 0), .7)
# svi položaji lika, u razmjeru osnovne panorame: tu je udaljenost njegova, da se pri koraku u stranu pomjera u komadu
gx, gy = np.meshgrid(((i + np.arange(pw) + .5) / P - x0) * W, ((j + np.arange(ph) + .5) / (P / 2) - y0) * W / 2)
at = lambda m, mode: cv2.remap(m, gx.astype("f4") - .5, gy.astype("f4") - .5, mode, borderValue=0)
body = at(wide.astype("f4"), cv2.INTER_LINEAR) > .4
near = cv2.erode(depth, np.ones((9, 9), "u1"))
far = at(near, cv2.INTER_NEAREST)
for k in "RGB":
    n = L + "Combined." + k
    cut[n] = (cut[n] * shade * (1 - soft) + pb[n] * soft).astype(B[n].dtype)
zn, xn = L + "Depth.Z", L + "Object Index.X"
cut[zn] = np.where(body, far, cut[zn]).astype(B[zn].dtype)
cut[xn] = np.where(body, 9, cut[xn]).astype(B[xn].dtype)
OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {k: np.ascontiguousarray(v) for k, v in cut.items()}).write(f"{out}-osnova.exr")

# isti sjaj koji pano.py dodaje cijeloj slici
glow = cv2.GaussianBlur(np.minimum(rgb(cut), 8), (0, 0), P / 160, borderType=cv2.BORDER_REPLICATE)
glow = cv2.resize(glow[glow.shape[0] // 2, glow.shape[1] // 2][None, None], (w, h))
rows = -(-len(files) // cols)
sheet = np.zeros((rows * th, cols * tw, 4), "f4")
for n, c in enumerate(all_):
    t = tone(c * .95 + glow * .05, ev)
    t = np.clip(t + (t - cv2.GaussianBlur(t, (0, 0), W / 6144 * 1.1)) * .45, 0, 1)
    r, q = divmod(n, cols)
    sheet[r * th:(r + 1) * th, q * tw:(q + 1) * tw] = np.dstack([t, alpha])[b0:b1, a0:a1]
Image.fromarray((sheet * 255 + .5).astype("u1")).save(f"{out}.webp", quality=88, method=6, exact=True)
json.dump(dict(gdje=[x0 + a0 / W, y0 + b0 / (W / 2), tw / W, th / (W / 2)], mreza=[cols, rows], slika=len(files), trajanje=seconds, velicina=[tw, th]), open(f"{out}.json", "w"))
print(len(files), "slika", tw, th, "mreža", sheet.shape)
