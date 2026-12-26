"""Slojevi sobe za stranicu.  slojevi.py dan.exr vatra.exr svijece.exr boja.exr izlaz gore
Svjetlo je izračunato u manjoj slici, a boja materijala u punoj; ovdje se spoje, pa zid i drvo ostanu oštri.
Zapis je logaritamski: L = (2^(v*17.3) - 1) / 4000."""
import sys, os, json, numpy as np, OpenEXR, cv2
from PIL import Image
*src, bojap, out, gore = sys.argv[1:7]; os.makedirs(out, exist_ok=True)
def load(p): f = OpenEXR.File(p, separate_channels=True); return {k: v.pixels for q in f.parts for k, v in q.channels.items()}
rgb = lambda ch, n: np.stack([ch[f"ViewLayer.{n}.{k}"] for k in "RGB"], -1).astype("f4")
enc = lambda c: np.clip(np.log2(1 + 4000 * np.maximum(c, 0)) / 17.3, 0, 1)
B = load(bojap); alb = rgb(B, "Diffuse Color"); H, W = alb.shape[:2]; z = B["ViewLayer.Depth.Z"].astype("f4"); open_ = z > 50; alb = cv2.GaussianBlur(alb, (0, 0), .6)
# Kroz prozor se vidi snimljena dolina (prozor.exr s istog mjesta), u rasponu koji oko u sobi podnosi; horizont je malo podignut da se vidi i rijeka.
P = rgb(load(sys.argv[7]), "Combined"); PH, PW = P.shape[:2]; vv, uu = np.nonzero(open_); az = -39.54 + (uu / W - .5) * 360; el = 90 - (float(gore) + vv / (W / 2)) * 180
pu = ((((az - 270) / 360 + .5) % 1) * 2048 - .06 * 2048) ; az = 219.9 + (((az - 219.9 + 180) % 360) - 180) * 1.5; pu = (((az - 270) / 360 + .5) % 1) * 2048 - .06 * 2048; pv = ((90 - (el * 1.5 - 9.5)) / 180 - .10) * 1024
print("prozor az", az.min() % 360, az.max() % 360, "el", el.min(), el.max(), "px", pu.min(), pu.max(), pv.min(), pv.max(), PW, PH)
view = cv2.remap(P, pu.astype("f4")[None], pv.astype("f4")[None], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)[0]; view = np.maximum(view, 0); g = view.mean(-1, keepdims=True); view = np.maximum(g + (view - g) * 1.35, 0) ** 1.15; view = view * .19 / np.percentile(view, 90); VIEW = np.zeros_like(alb); VIEW[vv, uu] = view; print("boja", H, W)
for name, p in zip(("dan", "vatra", "svijece"), src):
    c = rgb(load(p), "Combined"); h, w = c.shape[:2]; k = 1. if name == "dan" else .5; tw, th = round(W * k), round(H * k)
    a = alb if k == 1 else cv2.resize(alb, (tw, th), interpolation=cv2.INTER_AREA); low = cv2.resize(cv2.resize(alb, (w, h), interpolation=cv2.INTER_AREA), (tw, th), interpolation=cv2.INTER_CUBIC)
    r = np.clip((a + .012) / (np.maximum(low, 0) + .012), .3, 3.2); up = np.maximum((np.exp2(np.clip(cv2.resize(enc(c), (tw, th), interpolation=cv2.INTER_CUBIC), 0, 1) * 17.3) - 1) / 4000, 0); o = cv2.resize(open_.astype("f4"), (tw, th), interpolation=cv2.INTER_AREA)[..., None]
    x = up * r * (1 - o) + (VIEW if name == 'dan' else 0);  # dolina kroz prozor je u filmskom rasponu, inače bi bila samo bijela
    e = enc(x); e = np.clip(e + (e - cv2.GaussianBlur(e, (0, 0), 1.2)) * .35 * (1 - o), 0, 1); im = Image.fromarray((e * 255 + .5).astype("u1")); im.save(f"{out}/{name}.webp", quality=95, method=4); print(name, c.shape, c.mean(), np.percentile(c, 99.5), c.max(), os.path.getsize(f"{out}/{name}.webp") // 1024)
z = cv2.resize(np.minimum(z, 60), (W // 4, H // 4), interpolation=cv2.INTER_NEAREST); Image.fromarray((np.clip(z / 8, 0, 1) * 255).astype("u1")).save(f"{out}/dubina.webp", lossless=True)
json.dump(dict(gore=float(gore), visina=H / (W / 2)), open(f"{out}/soba.json", "w"))
