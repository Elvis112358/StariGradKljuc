"""Zajedničko za pano.py i slojevi_glume.py: učitavanje, naknadno izračunati dijelovi i boja. Moraju biti isti, inače se vidi rub."""
import numpy as np
import OpenEXR


def load(p):
    f = OpenEXR.File(p, separate_channels=True)
    return {k: v.pixels for q in f.parts for k, v in q.channels.items()}


def patch(ch, parts):
    """Naknadno izračunat dio slike: datoteka@x0,y0, udio širine i visine cijele panorame. Boja se na rubu pretapa."""
    for q in parts:
        name, at = q.split("@")
        x0, y0 = map(float, at.split(","))
        W = ch["ViewLayer.Depth.Z"].shape[1]
        i, j = round(x0 * W), round(y0 * W / 2)
        for key, v in load(name).items():
            if key not in ch:
                continue
            h, w = v.shape
            u, t = np.meshgrid(np.minimum(np.arange(w), np.arange(w)[::-1]), np.minimum(np.arange(h), np.arange(h)[::-1]))
            m = np.minimum(np.minimum(u, t) / 6., 1.) if "Combined" in key else 1.
            ch[key] = np.array(ch[key])
            ch[key][j:j + h, i:i + w] = ch[key][j:j + h, i:i + w] * (1 - m) + v * m
    return ch


def tone(c, ev):
    x = np.maximum(c * 2 ** ev, 0) @ np.array([[.90, .07, .03], [.05, .90, .05], [.03, .09, .88]], "f4").T * .78
    y = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14)
    l = (y * np.array([.2126, .7152, .0722], "f4")).sum(-1, keepdims=True)
    return .012 + .985 * np.clip(l + (y - l) * .98, 0, 1) ** (1 / 2.2)
