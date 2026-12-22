"""Slike za public/knjiga.html iz skena izdanja 1531 (NUK, dLib.si, javno vlasništvo).

Upotreba: python tools/build_knjiga.py <folder sa stranicama 01.jpg … 64.jpg> [broj strane …]
Stranice su slike izvučene iz PDF-a: https://www.dlib.si/details/URN:NBN:SI:DOC-K9CDG7OZ
Pišu se: sNN.webp (cijela strana), dNN.webp (drvorez bez natpisa, natpisi se ispisuju prevedeni u stranici).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SRC = Path(sys.argv[1])
OUT = Path(__file__).parent.parent / 'public' / 'knjiga'
OUT.mkdir(exist_ok=True)

# strana: (isječak, [mnogougao natpisa koji se prevodi]), u pikselima skena
CUTS = {
    1: ((120, 590, 1485, 1945), []),
    4: (None, []),
    9: ((103, 205, 1302, 1683), [[(640, 308), (800, 308), (800, 374), (640, 374)],
                                [(1070, 641), (1100, 641), (1250, 715), (1243, 762), (1210, 752), (1180, 726), (1110, 700), (1070, 668)],
                                [(925, 880), (980, 880), (1080, 915), (1083, 943), (925, 940)]]),
    11: ((45, 158, 1292, 2085), [[(118, 797), (330, 797), (330, 858), (118, 858)]]),
    13: ((145, 138, 1328, 2046), [[(700, 296), (925, 296), (925, 380), (700, 380)],
                                 [(940, 2036), (1328, 2034), (1328, 2046), (940, 2046)]]),
    16: ((390, 195, 1630, 1646), [[(900, 238), (1095, 238), (1095, 332), (900, 332)]]),
    19: ((85, 180, 1340, 1356), [[(229, 352), (283, 352), (283, 404), (238, 404)], [(380, 304), (535, 304), (535, 366), (380, 366)]]),
    27: ((105, 160, 1280, 2048), [[(507, 197), (896, 197), (892, 265), (507, 263)], [(985, 1441), (1122, 1470), (1122, 1520), (985, 1500)]]),
    31: ((120, 175, 1322, 2067), [[(268, 305), (590, 305), (598, 316), (640, 312), (650, 345), (640, 392), (268, 392)]]),
    48: ((430, 140, 1630, 2052), [[(464, 468), (674, 468), (674, 541), (464, 541)]]),
    55: ((115, 175, 1315, 1558), []),
}


def levels(a, lo, hi):
    return np.clip((a - lo) / (hi - lo), 0, 1) * 255


def inside(shape, poly):
    from PIL import ImageDraw
    m = Image.new('L', (shape[1], shape[0]))
    ImageDraw.Draw(m).polygon(poly, fill=255)
    return np.asarray(m) > 0


only = [int(a) for a in sys.argv[2:]]
for n in only or range(1, 65):
    page = np.asarray(Image.open(SRC / f'{n:02d}.jpg').convert('L')).astype(float)
    paper = np.percentile(page[150:-150, 150:-150], 60)
    # papir ide u bijelo, jer stranica sama daje boju papira
    scan = Image.fromarray(levels(page, 25, paper * 1.02).astype('uint8'))
    scan.resize((960, round(960 * scan.height / scan.width)), Image.LANCZOS).save(OUT / f's{n:02d}.webp', quality=38, method=6)
    if n not in CUTS:
        continue
    box, labels = CUTS[n]
    if n == 4:  # ukrašeno N; okvir se traži po gustoći crnog u gornjem lijevom uglu
        corner = page[60:560, 200:760] < paper * .55
        ys, xs = np.where(corner)
        left = 200 + np.percentile(xs, .5)
        dark = corner[:, :int(left - 200) + 300].mean(1)
        rows = np.where(dark > .25)[0]
        box = (int(left) - 8, 60 + rows[0] - 6, int(left) + 390, 60 + rows[0] + 382)
    for poly in labels:
        m = inside(page.shape, poly)
        page[m] = np.where(page[m] < paper * .93, paper, page[m])
    cut = levels(page, 30, paper * .9)[box[1]:box[3], box[0]:box[2]]
    Image.fromarray(cut.astype('uint8')).save(OUT / f'd{n:02d}.webp', quality=62, method=6)

print(sum(f.stat().st_size for f in OUT.iterdir()) // 1024, 'KB')
