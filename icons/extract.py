#!/usr/bin/env python3
"""Cut the pixel-art icons out of a 2x screenshot of an icon strip on a flat
gray background, and save each as a 32x32 transparent PNG (icon0.png, ...).

usage: extract.py screenshot.png outdir
Needs ImageMagick (magick).
"""
import os, subprocess, sys

shot, outdir = sys.argv[1], sys.argv[2]
W, H = [int(v) for v in subprocess.run(["magick", "identify", "-format", "%w %h", shot],
                                       capture_output=True, text=True, check=True).stdout.split()]
W, H = W // 2, H // 2
raw = subprocess.run(["magick", shot, "-alpha", "off", "-sample", "%dx%d!" % (W, H),
                      "-depth", "8", "rgb:-"], capture_output=True, check=True).stdout
BG = tuple(raw[0:3])

def clean(p):
    r, g, b = p
    if r == g == b and BG[0] < r < 192:      # hover halo around an icon
        return BG
    if g > b > r and b >= 3:                 # teal "running" dots under icons
        return BG
    return p

px = [[clean(tuple(raw[(y * W + x) * 3:(y * W + x) * 3 + 3])) for x in range(W)] for y in range(H)]

def runs(flags):
    out, i = [], 0
    while i < len(flags):
        if flags[i]:
            s = i
            while i < len(flags) and flags[i]:
                i += 1
            out.append((s, i))
        else:
            i += 1
    return out

comps = []
for c in runs([any(px[y][x] != BG for y in range(H)) for x in range(W)]):
    if comps and c[0] - comps[-1][1] <= 2:   # parts of one icon
        comps[-1] = (comps[-1][0], c[1])
    else:
        comps.append(c)

os.makedirs(outdir, exist_ok=True)
n, S = 0, 32
for a, b in comps:
    if b - a < 6:                            # separator line
        continue
    t, bt = max(runs([any(px[y][x] != BG for x in range(a, b)) for y in range(H)]),
                key=lambda r: r[1] - r[0])
    w, h = b - a, bt - t
    crop = [[px[t + j][a + i] for i in range(w)] for j in range(h)]
    alpha = [[255] * w for _ in range(h)]
    # only background connected to the edge becomes transparent
    stack = [(i, j) for i in range(w) for j in (0, h - 1)] + [(i, j) for j in range(h) for i in (0, w - 1)]
    while stack:
        i, j = stack.pop()
        if 0 <= i < w and 0 <= j < h and alpha[j][i] and crop[j][i] == BG:
            alpha[j][i] = 0
            stack += [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]
    ox, oy = (S - w) // 2, (S - h) // 2
    buf = bytearray(S * S * 4)
    for j in range(h):
        for i in range(w):
            if 0 <= i + ox < S and 0 <= j + oy < S:
                r, g, bl = crop[j][i]
                if (r, g, bl) == BG:         # enclosed background: use the bar's gray
                    r = g = bl = 192
                o = ((j + oy) * S + i + ox) * 4
                buf[o:o + 4] = bytes((r, g, bl, alpha[j][i]))
    path = os.path.join(outdir, "icon%d.png" % n)
    subprocess.run(["magick", "-size", "%dx%d" % (S, S), "-depth", "8", "rgba:-", path],
                   input=bytes(buf), check=True)
    print(path, "%dx%d" % (w, h))
    n += 1
