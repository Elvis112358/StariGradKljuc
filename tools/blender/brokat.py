"""Brokat za kraljev ogrtač: naš crtež lisnatog uzorka u šiljastoj mreži, kakav se tkao sredinom 15. stoljeća.
  python -I brokat.py <izlaz>   ->  brokat.png, brokat_n.png"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT, W, H, K = Path(sys.argv[1]), 768, 1152, 2
OUT.mkdir(parents=True, exist_ok=True)
im = Image.new("L", (W * K, H * K), 0)
d = ImageDraw.Draw(im)
P = lambda x, y: (x * W * K, y * H * K)


def leaf(cx, cy, k, up=1):
    """Šiljat režnjast list s plodom u sredini."""
    side = [(0, .235), (.035, .19), (.10, .175), (.085, .135), (.155, .10), (.125, .06), (.165, .01), (.115, -.02), (.125, -.075), (.07, -.085), (.045, -.14), (.018, -.165), (.014, -.24), (0, -.24)]
    pts = [(x, y) for x, y in side] + [(-x, y) for x, y in reversed(side)]
    def soft(q):  # zaobljeni režnjevi (Chaikin)
        for _ in range(3):
            q = [w for a, b in zip(q, q[1:] + q[:1]) for w in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))]
        return q
    draw = lambda q, f: d.polygon([P(cx + x * k, cy - y * k * .67 * up) for x, y in q], fill=f)
    draw(soft(pts), 255)
    draw(soft([(x * .74, y * .74 + .008) for x, y in pts[:len(side) - 3] + pts[len(side) + 3:]]), 0)
    core = [(.052 * math.cos(t) * (1 + .12 * math.cos(6 * t)), .02 + .085 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40)]
    draw(core, 255)
    for i in range(-2, 3):
        for j in range(-3, 4):
            x, y = i * .020 + (j % 2) * .010, .02 + j * .021
            if (x / .043) ** 2 + ((y - .02) / .070) ** 2 < 1:
                draw([(x + .006 * math.cos(t), y + .007 * math.sin(t)) for t in np.linspace(0, 6.3, 9)], 0)
    for s in (-1, 1):  # žile u režnjevima
        for y0, x1, y1 in ((.10, .085, .125), (.045, .115, .085), (-.02, .118, .012), (-.065, .085, -.055)):
            a, b = P(cx + s * .055 * k, cy - (y0 - .01) * k * .67 * up), P(cx + s * x1 * k, cy - y1 * k * .67 * up)
            d.line([a, b], fill=255, width=int(5 * K * k))


for ox, oy in ((0, 0), (1, 0), (.5, .5), (0, 1), (1, 1)):
    leaf(ox, oy, 1.62)
# talasaste trake mreže s lozicom
for s in (-1, 1):
    for base in (-.5, .5, 1.5):
        line = [P(base + s * (.25 + .215 * math.cos(2 * math.pi * (t - .5))), t) for t in np.linspace(-.1, 1.1, 240)]
        d.line(line, fill=255, width=22 * K, joint="curve")
        d.line(line, fill=0, width=10 * K, joint="curve")
        for i in range(0, 240, 9):
            x, y = line[i]
            d.ellipse([x - 4 * K, y - 4 * K, x + 4 * K, y + 4 * K], fill=255)
m = np.asarray(im.resize((W, H), Image.LANCZOS), "f4") / 255
y, x = np.mgrid[0:H, 0:W]
thread = .5 + .5 * np.sin(y * math.pi / 2.0 + (x // 3 % 2) * math.pi)  # zlatna nit poprijeko
pile = np.random.default_rng(3).normal(0, 1, (H, W))
pile = np.asarray(Image.fromarray((np.clip(pile * .12 + .5, 0, 1) * 255).astype("u1")).filter(ImageFilter.GaussianBlur(1.2)), "f4") / 255 - .5
red = np.array([148, 28, 20.]) * (1 + pile[..., None] * 1.3)
gold = np.array([204, 158, 72.]) * (.70 + .36 * thread[..., None]) * (1 + pile[..., None] * .8)
Image.fromarray(np.clip(red * (1 - m[..., None]) + gold * m[..., None], 0, 255).astype("u1")).save(OUT / "brokat.png")
h = np.asarray(Image.fromarray((m * 255).astype("u1")).filter(ImageFilter.GaussianBlur(2)), "f4") / 255 * -2.4 + thread * m * .5 + pile * 1.2  # somot je viši od zlata
gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .8, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .8
n = np.dstack([-gx, gy, np.ones_like(h)])
n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype("u1")).save(OUT / "brokat_n.png")
