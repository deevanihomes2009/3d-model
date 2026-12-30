"""Makes the finishes in lux/ : marbles, rugs and art are generated; woods and fabrics are CC0 scans from
Poly Haven (see lux/CREDITS.md), tinted here. python prep_lux.py FOLDER_WITH_SCANNED_MAPS"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import map_coordinates

SRC, OUT = sys.argv[1], os.path.join(os.path.dirname(os.path.abspath(__file__)), "lux")
rng = np.random.default_rng(11)


def noise(n, power, sx=1.0, sy=1.0, low=0):
    f = np.fft.fftfreq(n) * n
    fx, fy = np.meshgrid(f * sx, f * sy)
    r = np.hypot(fx, fy)
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * np.where(r > low, 1 / np.maximum(r, 1) ** power, 0)).real
    return (a - a.mean()) / a.std()


def warp(a, amount):
    n = a.shape[0]
    y, x = np.mgrid[0:n, 0:n].astype(float)
    return map_coordinates(a, [y + noise(n, 2.2) * amount, x + noise(n, 2.2) * amount], order=1, mode="wrap")


def mix(a, b, t):
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * np.clip(t, 0, 1)[..., None]


def save(a, name, q=90):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name + ".jpg"), quality=q)


def veins(n, width, power=1.9, bend=60, sx=1.0, sy=1.0):
    a = warp(noise(n, power, sx, sy), bend)
    return np.exp(-(a / width) ** 2)


def slab_joints(img, nx, ny, colour, px=3, half=0):
    n = img.shape[0]
    for j in range(ny):
        img[j * n // ny:j * n // ny + px] = colour
        for i in range(nx):
            x = (i * n // nx + (half if j % 2 else 0)) % n
            img[j * n // ny:(j + 1) * n // ny, x:x + px] = colour
    return img


def marbles():
    n = 2048
    haze = noise(n, 2.0) * 0.5 + 0.5
    mask = np.clip(noise(n, 2.4) * 0.7 + 0.35, 0, 1)
    c = mix((240, 237, 231), (222, 219, 214), haze)
    c = mix(c, (146, 143, 141), veins(n, 0.035, 2.0, 90, 1.5, 0.8) * mask * 0.85)
    c = mix(c, (186, 150, 98), veins(n, 0.02, 2.0, 80, 1.5, 0.8) * (1 - mask) * 0.8)
    c = mix(c, (176, 172, 168), veins(n, 0.02, 1.5, 40) * 0.28)
    save(c, "calacatta")
    c = mix((218, 202, 178), (192, 170, 140), noise(n, 1.9) * 0.45 + 0.5)
    c = mix(c, (238, 228, 210), veins(n, 0.05, 1.7, 60) * 0.6)
    c = mix(c, (140, 104, 68), veins(n, 0.016, 1.7, 60) * np.clip(noise(n, 2) + 0.35, 0, 1) * 0.75)
    # Four polished slabs, neighbours mirrored so the veins run through (book-matched)
    q = np.asarray(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).resize((n, n // 2), Image.LANCZOS)).astype(float)[:, :n // 2]
    top = np.concatenate([q, q[:, ::-1]], 1)
    save(slab_joints(np.concatenate([top, top[::-1]], 0), 2, 2, (150, 128, 98), 2), "ivory")
    c = mix((52, 34, 24), (84, 56, 38), noise(n, 1.7) * 0.4 + 0.45)
    c = mix(c, (190, 158, 122), veins(n, 0.018, 1.7, 70) * np.clip(noise(n, 2) + 0.4, 0, 1) * 0.8)
    save(c, "emperador")
    c = mix((22, 22, 24), (36, 36, 39), noise(n, 1.8) * 0.5 + 0.5)
    c = mix(c, (214, 206, 192), veins(n, 0.016, 2.0, 90) * np.clip(noise(n, 2.2) + 0.1, 0, 1) * 0.85)
    save(c, "marquina")
    c = mix((236, 184, 104), (250, 226, 176), noise(n, 2.0, 0.5, 2.0) * 0.5 + 0.5)
    c = mix(c, (170, 96, 36), veins(n, 0.06, 1.9, 120, 0.4, 2.0) * 0.6)
    save(c, "onyx")
    g = np.kron(rng.normal(0, 1, (n // 2, n // 2)), np.ones((2, 2)))
    c = mix((168, 162, 152), (148, 142, 133), noise(n, 1.3) * 0.4 + 0.5) + g[..., None] * 5
    c = slab_joints(c, 2, 4, (112, 107, 100), 5, n // 4)
    save(c, "paver")


def scans():
    def load(name, kind="col"):
        return Image.open(os.path.join(SRC, f"{name}.{kind}.png")).convert("RGB")

    def tinted(name, out, colour, contrast=1.0):
        a = np.asarray(load(name)).astype(float).mean(2)
        a = 1 + (a / a.mean() - 1) * contrast
        save(a[..., None] * np.array(colour), out)

    def graded(name, out, gain, sat=1.0):
        a = np.asarray(load(name)).astype(float)
        g = a.mean(2, keepdims=True)
        save((g + (a - g) * sat) * np.array(gain), out)
    graded("floor.oak-herringbone", "herringbone", (0.98, 0.94, 0.88), 0.95)
    graded("wall.walnut", "walnut", (0.60, 0.52, 0.46), 1.15)
    graded("wall.oak", "oak", (1.22, 1.16, 1.06), 0.9)
    graded("fabric.leather", "leather", (1.55, 1.45, 1.6), 0.95)
    for out, colour in dict(emerald=(18, 74, 58), navy=(24, 44, 82), rust=(158, 74, 36), teal=(22, 82, 92), sage=(116, 128, 92), gold=(190, 140, 58), plum=(88, 34, 48)).items():
        tinted("fabric.velvet", "velvet_" + out, colour, 1.3)
    for out, colour in dict(ivory=(232, 224, 210), taupe=(168, 150, 130), grey=(128, 126, 124), white=(240, 238, 233)).items():
        tinted("fabric.linen", "linen_" + out, colour, 1.2)
    tinted("floor.carpet-wool", "boucle_ivory", (228, 218, 200), 0.8)
    for name, out in (("floor.oak-herringbone", "herringbone"), ("wall.walnut", "walnut"), ("wall.oak", "oak"), ("fabric.velvet", "velvet"), ("fabric.linen", "linen"),
                      ("floor.carpet-wool", "boucle"), ("fabric.leather", "leather")):
        load(name, "nrm").save(os.path.join(OUT, out + "_n.jpg"), quality=92)


def rugs():
    """Hand-knotted look: abstract field, border lines, pile noise."""
    for k, (base, a, b, line) in enumerate((((214, 203, 184), (176, 156, 128), (120, 112, 100), (168, 128, 68)), ((206, 198, 186), (150, 152, 150), (60, 78, 96), (170, 130, 72)),
                                            ((210, 196, 178), (182, 118, 78), (110, 66, 46), (150, 104, 56)), ((216, 210, 192), (160, 166, 136), (96, 108, 82), (170, 140, 86)))):
        h, w = 1200, 900
        f1, f2 = (warp(noise(1200, 1.9), 60)[:h, :w] for _ in range(2))
        c = mix(base, a, (f1 > 0.35) * 0.55 + np.clip(f1, 0, 1) * 0.3)
        c = mix(c, b, np.exp(-((f2 - 0.2) / 0.06) ** 2) * 0.75)
        c = mix(c, line, np.exp(-((f1 + 0.4) / 0.025) ** 2) * 0.8)
        im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for m, t, col in ((0, 34, b), (46, 6, line), (62, 3, line)):
            d.rectangle((m, m, w - 1 - m, h - 1 - m), outline=tuple(col), width=t)
        c = np.asarray(im).astype(float) * (1 + rng.normal(0, 0.055, (h, w)))[..., None]
        save(c, f"rug{k}")


def art():
    for k, (bg, c1, c2, ink) in enumerate((((236, 230, 218), (24, 74, 74), (196, 148, 70), (40, 40, 42)), ((30, 44, 58), (210, 168, 92), (232, 226, 214), (18, 24, 32)),
                                           ((238, 232, 222), (176, 92, 54), (70, 60, 54), (196, 150, 80)), ((226, 220, 206), (120, 134, 104), (200, 158, 84), (60, 70, 58)))):
        n = 1024
        f, g, h = warp(noise(n, 2.3), 90), warp(noise(n, 2.3), 90), noise(n, 1.0)
        c = mix(bg, c1, 1 / (1 + np.exp(-(f - 0.25) * 22)) * (0.88 + 0.12 * h))
        c = mix(c, c2, 1 / (1 + np.exp(-(g - 0.75) * 30)) * (0.9 + 0.1 * h))
        c = mix(c, ink, np.exp(-((f - g) / 0.03) ** 2) * 0.7)
        c = mix(c, (214, 170, 88), np.exp(-((f - 0.25) / 0.035) ** 2))
        c *= (1 + noise(n, 0.3, 1, 0.15) * 0.025)[..., None]
        save(np.asarray(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).filter(ImageFilter.SHARPEN)), f"art{k}")


def beige_tile():
    """The one floor tile used in every room: 800 x 1600 mm polished beige, eight different faces, 2 mm joints."""
    n = 2048
    c = mix((221, 206, 183), (207, 189, 163), noise(n, 1.7) * 0.4 + 0.5)
    c = mix(c, (234, 222, 202), veins(n, 0.05, 1.7, 60) * 0.45)
    c = mix(c, (186, 160, 128), veins(n, 0.02, 1.8, 70) * np.clip(noise(n, 2) + 0.2, 0, 1) * 0.4)
    out = np.zeros_like(c)
    for i in range(4):
        for j in range(2):
            x, y = rng.integers(0, n - 512), rng.integers(0, n - 1024)
            out[j * 1024:(j + 1) * 1024, i * 512:(i + 1) * 512] = c[y:y + 1024, x:x + 512]
    save(slab_joints(out, 4, 2, (168, 150, 126), 2), "beige_tile")


def kids():
    """Children's room: calm shapes in sand and charcoal, and a rug with one coral block."""
    def wash(im, pts, colour, seed):
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(26)).point(lambda v: 255 if v > 127 else 0).filter(ImageFilter.GaussianBlur(1.2))
        a = np.asarray(m, float)[..., None] / 255 * (0.9 + 0.05 * noise(1024, 1.5)[..., None])
        return Image.fromarray(np.clip(np.asarray(im, float) * (1 - a + a * np.array(colour) / 255), 0, 255).astype(np.uint8))
    im = Image.fromarray(np.clip(np.array((240, 235, 227)) + noise(1024, 0.6)[..., None] * 1.5, 0, 255).astype(np.uint8))
    for pts, col in ((((330, 140), (560, 120), (590, 400), (350, 470)), (214, 193, 168)), (((480, 420), (760, 380), (780, 700), (520, 760)), (222, 203, 180)),
                     (((250, 560), (520, 520), (560, 880), (280, 900)), (208, 188, 164)), (((620, 150), (770, 190), (760, 370), (640, 340)), (66, 64, 64)),
                     (((300, 420), (450, 440), (430, 600), (290, 570)), (72, 70, 70))):
        im = wash(im, pts, col, 0)
    im.save(os.path.join(OUT, "artk.jpg"), quality=92)
    h, w = 1200, 900
    im = Image.new("RGB", (w, h), (232, 226, 216))
    d = ImageDraw.Draw(im)
    for i in range(5):
        d.rectangle((70, 800 + i * 66, 470, 834 + i * 66), fill=(58, 57, 58))
    d.rectangle((520, 640, 830, 1100), fill=(206, 190, 168))
    d.pieslice((330, 90, 830, 590), 90, 270, fill=(204, 104, 78))
    d.rectangle((600, 90, 830, 590), fill=(214, 200, 180))
    d.rectangle((70, 90, 270, 700), fill=(186, 180, 172))
    c = np.asarray(im).astype(float) * (1 + rng.normal(0, 0.05, (h, w)))[..., None]
    save(c, "rugk")


if __name__ == "__main__":
    marbles()
    scans()
    rugs()
    art()
    beige_tile()
    kids()
