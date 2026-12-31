"""Flat wallpaper sheet from a photo of the sample book: python -I wallpaper.py PHOTO.jpg OUT.png

Each motif is straightened, freed of the photo's light and laid out again in the half-drop repeat. The photo itself is not kept in the repository.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PPF = 241                                    # pixels per foot
SIZE = (3222, 2292)                          # 13'-4" x 9'-6" of wall, edge to edge
# outline in the photo, foot of the motif, its top, slope of its level line, width and height in feet of the straightened patch
MOTIFS = dict(
    copper=([(0, 800), (30, 780), (60, 725), (120, 650), (180, 618), (225, 622), (245, 690), (240, 800), (190, 860), (70, 950), (40, 945), (0, 880)], (62, 940), (197, 632), -0.30, 1.02, 1.15),
    mustard=([(358, 748), (385, 640), (380, 600), (425, 535), (490, 465), (540, 470), (585, 508), (597, 600), (585, 670), (520, 725), (400, 760)], (450, 742), (515, 474), -0.27, 1.06, 1.12),
    silver=([(258, 592), (285, 535), (305, 470), (345, 418), (385, 388), (425, 390), (446, 425), (444, 480), (425, 525), (330, 582)], (322, 580), (402, 395), -0.36, 1.02, 1.10),
    frame=([(300, 1050), (330, 860), (395, 830), (405, 838), (430, 868), (405, 1030), (335, 1092)], (334, 1084), (396, 836), 0.03, 0.44, 0.92))


def motif(photo, outline, foot, top, slope, wide, high):
    h, w = photo.shape[:2]
    m = Image.new("L", (w, h))
    ImageDraw.Draw(m).polygon(outline, fill=255)
    x0, y0, x1, y1 = [int(v) for v in (max(min(p[0] for p in outline) - 6, 0), min(p[1] for p in outline) - 6, min(max(p[0] for p in outline) + 7, w), max(p[1] for p in outline) + 7)]
    a, k = photo[y0:y1, x0:x1], np.asarray(m, float)[y0:y1, x0:x1] / 255
    yy, xx = np.mgrid[y0:y1, x0:x1]
    u, v = (xx - x0) / (x1 - x0) - 0.5, (yy - y0) / (y1 - y0) - 0.5
    B = np.stack([np.ones_like(u), u, v, u * v, u * u, v * v], -1).reshape(-1, 6)
    lum, use = a.mean(-1), k.reshape(-1) > 0
    use &= lum.reshape(-1) > np.percentile(lum[k > 0], 45)
    P = a.reshape(-1, 3)
    for _ in range(8):                                                                # colour of the bare paper, by dropping whatever is not paper
        c = np.linalg.lstsq(B[use], P[use], rcond=None)[0]
        d = np.abs(P - B @ c).max(1)
        use = (d < 9) & (k.reshape(-1) > 0)
    paper = (B @ c).reshape(a.shape)
    ratio = (a / paper).clip(0.03, 1.01)
    grey = ratio.mean(-1, keepdims=True)
    ratio = (grey + (ratio - grey) * 1.25).clip(0.02, 1.02)                           # the phone picture is a little flat
    ink = np.clip((np.abs(ratio - 1).max(-1) - 0.045) / 0.07, 0, 1)
    soft = np.asarray(Image.fromarray((k * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), float) / 255
    out = np.dstack([ratio * 200, ink * soft * 255]).clip(0, 255).astype(np.uint8)
    # straighten: foot to top becomes upright, the level line becomes level
    W, H = round(wide * PPF), round(high * PPF)
    up = np.array(top, float) - foot
    reach = max(p[0] for p in outline) - min(p[0] for p in outline)
    lev = np.array((1, slope)) * reach * 0.94
    o = np.array(foot, float) - (x0, y0) + up * 1.03 - lev * 0.5
    dn = -up * 1.08
    im = Image.fromarray(out, "RGBA").transform((W, H), Image.AFFINE, (lev[0] / W, dn[0] / H, o[0], lev[1] / W, dn[1] / H, o[1]), Image.BICUBIC)
    return im.filter(ImageFilter.UnsharpMask(3, 90, 2))


def sheet(photo):
    rng = np.random.default_rng(3)
    w, h = SIZE
    M = {k: motif(photo, *v) for k, v in MOTIFS.items()}
    lay, alpha = np.ones((h, w, 3)), np.zeros((h, w))
    names, dx, dy = ("copper", "mustard", "silver"), 1.06 * PPF, 2.12 * PPF
    for i in range(-1, 15):
        for j in range(-1, 7):
            cy = j * dy + (i % 2) * dy / 2
            for name, y in ((names[(i // 2 + (i % 2) * 2 + j) % 3], cy), ("frame", cy + dy / 2)):
                im = M[name]
                x, y = round(i * dx + 0.45 * dx - im.width / 2), round(y - im.height / 2)
                a0, b0, a1, b1 = max(x, 0), max(y, 0), min(x + im.width, w), min(y + im.height, h)
                if a0 >= a1 or b0 >= b1:
                    continue
                p = np.asarray(im, float)[b0 - y:b1 - y, a0 - x:a1 - x]
                t = p[..., 3:] / 255
                lay[b0:b1, a0:a1] = lay[b0:b1, a0:a1] * (1 - t) + p[..., :3] / 200 * t
    pearl = np.array((233, 226, 211.0)) * (1 + 0.012 * rng.standard_normal((h, w)))[..., None]
    return Image.fromarray((pearl * lay).clip(0, 255).astype(np.uint8)), M


if __name__ == "__main__":
    im, M = sheet(np.asarray(Image.open(sys.argv[1]).convert("RGB"), float))
    im.save(sys.argv[2])
