"""Lik kralja -> boja slike: lagano sažeti potezi i topao lak; alfa ostaje.  lik_slika.py lik.exr izlaz.webp"""
import sys, numpy as np, OpenEXR, cv2
from PIL import Image
f = OpenEXR.File(sys.argv[1], separate_channels=True); ch = {k: v.pixels for q in f.parts for k, v in q.channels.items()}; c = np.stack([ch[k] for k in "RGB"], -1).astype("f4"); a = np.clip(ch["A"], 0, 1).astype("f4"); c = c / np.maximum(a, 1e-3)[..., None]
x = c * 1.5; y = np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2); solid = cv2.inpaint((y * 255).astype("u1")[..., ::-1], ((a < .5) & (cv2.dilate(a, np.ones((9, 9), "u1")) > .02)).astype("u1"), 3, cv2.INPAINT_TELEA)[..., ::-1].copy()
p = cv2.bilateralFilter(solid, 7, 20, 5); p = cv2.addWeighted(p, .75, cv2.stylization(p, sigma_s=8, sigma_r=.18), .25, 0).astype("f4") / 255; p = p * np.array([1.03, .95, .80]); im = Image.fromarray((np.dstack([np.clip(p, 0, 1), a]) * 255 + .5).astype("u1")); im.save(sys.argv[2], quality=88, method=5, exact=True); bg = Image.new("RGB", im.size, (38, 32, 26)); bg.paste(im, (0, 0), im); bg.save(sys.argv[1].replace(".exr", ".png")); print(im.size)
