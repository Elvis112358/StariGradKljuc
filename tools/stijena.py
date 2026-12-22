"""Oblik krečnjačke stijene: ravne plohe sa oštrim ivicama, pukotine i police.

Isti oblik koriste teren (tools/build_1530_terrain.py) i stijene u Blenderu
(tools/build_1530_model.py), pa se spoj ne vidi. Oblik je izmišljen po izgledu
stijene na fotografijama; nije izmjeren.
"""
import numpy as np


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _hash(i, j, k, seed):
    """Tri slučajna broja 0–1 po ćeliji."""
    h = (i * 73856093 ^ j * 19349663 ^ k * 83492791 ^ seed * 2654435761) & 0xFFFFFFFF
    out = []
    for m in (0x9E3779B1, 0x85EBCA77, 0xC2B2AE3D):
        h = ((h ^ (h >> 15)) * m) & 0xFFFFFFFF
        h ^= h >> 13
        out.append((h & 0xFFFFFF) / 0xFFFFFF)
    return out


def facets(p, cell, seed, stretch=(1.0, 1.0, 1.0)):
    """Lomljene plohe: visina nagnute ravni u svojoj ćeliji i udaljenost od ivice (0 = pukotina)."""
    q = p / (cell * np.asarray(stretch))
    base = np.floor(q).astype(np.int64)
    f1 = np.full(len(q), 9.0)
    f2 = f1.copy()
    value = np.zeros(len(q))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                c = base + (i, j, k)
                a, b, d = _hash(c[:, 0], c[:, 1], c[:, 2], seed)
                off = q - c - np.stack([a, b, d], 1)
                dist = np.sqrt((off**2).sum(1))
                u, v, w = _hash(c[:, 0], c[:, 1], c[:, 2], seed + 17)
                lean = off[:, 0] * (u - .5) * 1.5 + off[:, 1] * (v - .5) * 1.5 + off[:, 2] * (w - .5) * 1.5 + (a + b + d) / 3 - .5
                near = dist < f1
                f2 = np.where(near, f1, np.minimum(f2, dist))
                value = np.where(near, lean, value)
                f1 = np.where(near, dist, f1)
    return value, f2 - f1


def noise3(p, scale, seed):
    q = p / scale
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    total = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                total = total + w * _hash(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, seed)[0]
    return total


def relief(p, scale=1.0):
    """Pomak duž normale (m) i udubljenost (0–1) za tačke [istok, sjever, visina]."""
    p = np.asarray(p, float)
    warp = np.stack([noise3(p, 9 * scale, s) - .5 for s in (201, 202, 203)], 1) * 5 * scale
    big, e1 = facets(p + warp, 7.5 * scale, 11, (1, 1, 1.45))
    mid, e2 = facets(p + warp * .6, 3.0 * scale, 23, (1, 1, 1.25))
    small, e3 = facets(p + warp * .3, 1.25 * scale, 37)
    cleft = 1 - smooth(0, .13, e1)
    crack = 1 - smooth(0, .12, e2)
    # Slojevi krečnjaka: police nagnute prema istoku, prekinute šumom.
    lay = (p[:, 2] + p[:, 0] * .12 - p[:, 1] * .07) / (4.4 * scale) + noise3(p, 14 * scale, 210) * 1.6
    shelf = np.abs(lay % 1 - .5) * 2
    d = big * 2.6 + mid * 1.05 + small * .34 - cleft * 1.5 - crack * .42 + (smooth(.1, .9, shelf) - .5) * .8
    hollow = np.clip(.42 - big * .35 - mid * .5 - small * .35 + cleft * .5 + crack * .3, 0, 1)
    return d * scale, hollow
