"""Kitchen, first floor, built to the approved 3D: beige mica shutters, black profiles, breakfast counter. Only the slab stone and dado tile change.
python kitchen.py OUT.png WIDTH SAMPLES --shades DIR [--view 1|2|3] [--option 1|2|3|4] [--crop L B R T] [--save FILE.blend]
View 1: from the lobby, as the approved 3D; 2: slab and dado at the hob, from the site photo's side; 3: down on the counter corner.
Options, one stone on slab and dado: 1 Orobico Bruno; 2 coffee-brown granite; 3 black granite; 4 Essence Beige. The dark stones stop under the wall units, with paint above;
--full carries them up the wall and over the pier, as in the approved 3D.
Mixed pairs: 5 black granite / Montalto Beige; 6 coffee-brown granite / Forno Ivory; 7 greige quartz / Vertino Crema; 8 ivory quartz / Monarch Beige; 9 greige quartz / Orobico Bruno;
10 coffee-brown granite / Cantera Brown.
--dado STONE [--slab STONE] picks any swatch in DIR instead (800 mm high slabs); one stone goes on both unless a slab is named. --half stops the dado under the wall units.
DIR holds the client's own swatches of the makers' stones, one whole tile each (essence_beige.png and so on); they are not part of this repository.
Feet, on the floor plan's axes: x across the house, y to the rear, z up. Heights, windows, column, beam and counter depth were solved from the site photos."""
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from site_room import CUT, FT, add_bevels, bp, bpy, finish, lamp, lux, match_camera, render, smooth_turned, start  # noqa: F401
from luxury import Zone, place, puff

ARG = sys.argv
OPT = int(ARG[ARG.index("--option") + 1]) if "--option" in ARG else 1
X0, X1, REAR, SX = 17.375, 33.625, 64.875, 31.625            # side walls, window wall, front line of the right-hand counter
FRONT = REAR - 2.0                                            # front line of the hob counter
SILL, HEAD, CEIL, BEAM = 2.94, 7.61, 9.85, 9.30
SLAB0, SLAB1, KICK = 2.73, 2.84, 0.36
WINDOWS = ((23.45, 25.55), (30.0, 32.05))
DOOR = (20.2, 22.6)
MADE = os.path.join(os.environ.get("TMPDIR", "/tmp"), "kitchen_maps")
SHADES = ARG[ARG.index("--shades") + 1] if "--shades" in ARG else "shades"
SLABS = {1: ("orobico_bruno_top", 4.8, 0.26), 2: ("coffee", 1.0, 0.13), 3: ("blackg", 1.0, 0.30), 4: ("essence_beige_top", 4.8, 0.12),
         5: ("blackg", 1.0, 0.30), 6: ("coffee", 1.0, 0.13), 7: ("quartz", 2.2, 0.16), 8: ("ivoryq", 2.2, 0.16),
         9: ("quartz", 2.2, 0.16), 10: ("coffee", 1.0, 0.13)}
TILES = {"essence_beige": (1.2, 2.4), "orobico_bruno": (0.8, 2.4),            # height and length laid flat, metres
         "montalto_beige": (0.8, 1.6), "forno_ivory": (0.8, 1.6), "vertino_crema": (0.6, 1.2), "cantera_brown": (0.6, 1.2), "monarch_beige": (0.8, 1.6)}
DADOS = {1: ("orobico_bruno", 4.8, 0.26), 2: ("coffee", 1.0, 0.13), 3: ("blackg", 1.0, 0.30), 4: ("essence_beige", 4.8, 0.12),
         5: ("montalto_beige", 4.8, 0.10), 6: ("forno_ivory", 4.8, 0.30), 7: ("vertino_crema", 4.8, 0.38), 8: ("monarch_beige", 4.8, 0.10),
         9: ("orobico_bruno", 4.8, 0.26), 10: ("cantera_brown", 4.8, 0.40)}
if "--dado" in ARG:
    OPT, stone = 0, ARG[ARG.index("--dado") + 1]
    top = ARG[ARG.index("--slab") + 1] if "--slab" in ARG else stone
    TILES[stone] = TILES[top] = (0.8, 2.4)
    DADOS[0], SLABS[0] = (stone, 4.8, 0.13), (top + "_top", 4.8, 0.13)
DARK = "--half" in ARG or OPT in (1, 2, 3, 9, 10) and "--full" not in ARG
CAMS = {                                                      # position, yaw, pitch, focal length in pixels of a 1280 wide picture
    1: ((27.5, 42.3, 4.9), 0.0, -0.035, 790), 2: ((24.6, 55.3, 5.35), -0.62, -0.20, 800), 3: ((29.0, 58.6, 6.1), -0.50, -0.52, 900)}

LOOKS = {
    "mica": ((1, 1, 1), 0.48, 0, f"{MADE}/mica", 0.5), "gola": ((0.012, 0.012, 0.012), 0.38, 0.5), "frame": ((0.014, 0.013, 0.013), 0.35, 0.6),
    "tinted": ((0.022, 0.019, 0.017), 0.04, 0, None, 1, None, dict(alpha=0.55)), "pane": ((0.9, 0.95, 0.94), 0.0, 0, None, 1, None, dict(alpha=0.07)),
    "wall": ((0.66, 0.60, 0.51), 0.85), "ceil": ((0.78, 0.755, 0.71), 0.9), "walnutc": ((0.17, 0.115, 0.08), 0.5),
    "slabs": ((1, 1, 1), SLABS[OPT][2], 0, f"{MADE}/{SLABS[OPT][0]}", SLABS[OPT][1], None, dict(coat=0.0 if OPT in (1, 3, 5) else 0.15)),
    "slabr": ((1, 1, 1), SLABS[OPT][2], 0, f"{MADE}/{SLABS[OPT][0]}" + "_r" * SLABS[OPT][0].endswith("_top"), SLABS[OPT][1], None, dict(coat=0.0 if OPT in (1, 3, 5) else 0.15)),
    "dado": ((1, 1, 1), DADOS[OPT][2], 0, f"{MADE}/{DADOS[OPT][0]}", DADOS[OPT][1], None, dict(coat=0.0 if OPT in (1, 3, 6, 7, 9, 10) else 0.15)),
    "strip": ((1.0, 0.80, 0.56), 1, 0, None, 1, None, dict(glow=9)), "sky": ((0.90, 0.95, 1.0), 1, 0, None, 1, None, dict(glow=1.9)),
    "hob": ((0.006, 0.006, 0.007), 0.05), "steelb": ((0.20, 0.195, 0.19), 0.30, 1), "seat": ((0.62, 0.57, 0.49), 0.8, 0, None, 1, "linen_n", dict(sheen=0.2)),
    "pan": ((0.030, 0.036, 0.034), 0.35), "lime": ((0.22, 0.30, 0.035), 0.42), "bowl": ((0.045, 0.043, 0.040), 0.5), "board": ((0.34, 0.19, 0.095), 0.5),
    "bottle": ((0.020, 0.045, 0.018), 0.06), "clay": ((0.60, 0.50, 0.40), 0.7), "note": ((0.010, 0.012, 0.016), 0.04), "stripv": ((1.0, 0.80, 0.56), 1, 0, None, 1, None, dict(glow=5)),
}


# --- stones and tiles -------------------------------------------------------
def cloud(rng, n, scale, octaves=5, stretch=(1, 1)):
    """Tileable soft noise, about -1 to 1."""
    out, amp = np.zeros((n, n)), 1.0
    for k in range(octaves):
        s = scale / 2 ** k
        if s < 0.7:
            break
        g = gaussian_filter(rng.standard_normal((n, n)), (s * stretch[0], s * stretch[1]), mode="wrap")
        out += amp * g / g.std()
        amp *= 0.55
    return out / out.std() / 2


def warp(a, rng, n, push, scale):
    dy, dx = cloud(rng, n, scale, 4) * push, cloud(rng, n, scale, 4) * push
    y, x = np.mgrid[:n, :n]
    return map_coordinates(a, (y + dy, x + dx), order=1, mode="grid-wrap")


def blend(base, colour, amount):
    return base + (np.array(colour, float) - base) * np.clip(amount, 0, 1)[..., None]


def veins(rng, n, scale, width, stretch=(1, 1), push=60):
    a = warp(cloud(rng, n, scale, 3, stretch), rng, n, push, scale * 0.5)
    return np.exp(-np.abs(a) / width) * np.clip(0.55 + 0.6 * cloud(rng, n, scale, 2), 0, 1)


def maps():
    """The stones, drawn once: nothing here copies a maker's design."""
    os.makedirs(MADE, exist_ok=True)
    n = 2048

    def save(name, a, joints=()):
        for axis, at, w, tone in joints:
            i = [slice(None), slice(None)]
            i[axis] = slice(max(0, at), at + w)
            a[tuple(i)] = a[tuple(i)] * tone
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(f"{MADE}/{name}.jpg", quality=95)

    flat = lambda c: np.ones((n, n, 1)) * np.array(c, float)  # noqa: E731
    want = {SLABS[OPT][0], "mica"}
    if "mica" in want:                                       # fine linen weave of the chosen laminate
        r = np.random.default_rng(3)
        w = gaussian_filter(r.standard_normal((n, n)), (0.8, 16), mode="wrap") + gaussian_filter(r.standard_normal((n, n)), (16, 0.8), mode="wrap")
        save("mica", flat((206, 197, 178)) * (1 + 0.017 * (w / w.std())[..., None]))
    # catalogue stones: whole sheets laid flat on a 4.8 m square, turned or mirrored so the picture does not visibly repeat
    for name in dict.fromkeys((DADOS[OPT][0], SLABS[OPT][0].removesuffix("_top"))):
        if name not in TILES:
            continue
        big, (th, tl) = 4096, TILES[name]
        across, rows = round(4.8 / tl), round(4.8 / th)
        im = Image.open(f"{SHADES}/{name}.png").convert("RGB")
        im = im.rotate(90, expand=True) if im.height > im.width else im
        w, h = im.size
        w, h = (w, round(w * th / tl)) if h > w * th / tl else (round(h * tl / th), h)
        x, y = np.linspace(0, big, across + 1).astype(int), np.linspace(0, big, rows + 1).astype(int)
        r = np.random.default_rng(9)
        grain = r.normal(0, 1.5, (big, big, 1)) + 1.6 * cloud(r, big, 5, 3)[..., None]              # the swatches are softer than the stone
        for top in (False, True):
            a = np.zeros((big, big, 3))
            for i in range(across):
                for j in range(rows):
                    t = im.crop((0, 0, w, h)).resize((x[i + 1] - x[i], y[j + 1] - y[j]), Image.LANCZOS)
                    fx, fy = (i % 2, j % 2) if top or "borghini" in name else ((i + j) % 2, (j // 2 + i) % 2)             # the counter runs on without a visible join
                    t = t.transpose(Image.FLIP_LEFT_RIGHT) if fx else t
                    a[y[j]:y[j + 1], x[i]:x[i + 1]] = np.asarray(t.transpose(Image.FLIP_TOP_BOTTOM) if fy else t, float)
            a = a * (0.93 if a.mean() > 225 else 1) + grain                                         # printed white is brighter than any stone
            if top:
                save(name + "_top", a)
                save(name + "_top_r", np.rot90(a))                                                      # for counters running to the rear
                continue
            for k in x[:-1]:
                a[:, k:k + 3] *= 0.84
            for k in y[:-1]:
                a[k:k + 3] *= 0.84
            save(name, np.roll(a, -round(SLAB1 * FT / 4.8 * big) - 2, 0))                           # the first course starts on the counter
    for name, seed, base, light_c, vein, k in (("quartz", 31, (181, 173, 161), (201, 194, 183), (126, 113, 99), 0.62), ("ivoryq", 37, (222, 213, 197), (232, 225, 212), (178, 150, 116), 0.50)):
        if name in want:
            r = np.random.default_rng(seed)
            a = blend(flat(base), light_c, 0.5 + 0.6 * cloud(r, n, 160, 5))
            a = blend(a, vein, veins(r, n, 230, 0.05, (0.9, 1.5), 120) * k)
            a = blend(a, vein, veins(r, n, 90, 0.05, (0.9, 1.5), 60) * k * 0.45)
            save(name, a + r.normal(0, 1.8, (n, n, 1)))
    if "blackg" in want:
        r = np.random.default_rng(41)
        a = blend(flat((22, 21, 21)), (36, 35, 34), 0.5 + 0.5 * cloud(r, n, 9, 4))
        for c, lim, s in (((92, 88, 84), 1.15, 2.6), ((58, 54, 51), 0.85, 3.6)):
            a = blend(a, c, np.clip(cloud(r, n, s, 2) - lim, 0, 1) * 2.2)
        save("blackg", a)
    if "coffee" in want:
        r = np.random.default_rng(43)
        a = blend(flat((58, 39, 29)), (84, 58, 42), 0.5 + 0.5 * cloud(r, n, 12, 4))
        a = blend(a, (30, 21, 17), np.clip(cloud(r, n, 7, 3) - 0.25, 0, 1) * 1.7)
        a = blend(a, (138, 102, 74), np.clip(cloud(r, n, 5, 3) - 0.78, 0, 1) * 1.7)
        save("coffee", a)


# --- joinery ----------------------------------------------------------------
def fronts(z, face, at, runs, z0, z1, key="mica", gap=0.010, out=0.065):
    """Flush shutters: face S looks to the lobby (at = y), face W looks to the store (at = x), E the other way."""
    for a, b in runs:
        a, b = a + gap, b - gap
        if face == "S":
            z.box(a, at - out, z0 + gap, b, at, z1 - gap, key)
        else:
            s = -1 if face == "W" else 1
            z.box(at + s * out, a, z0 + gap, at, b, z1 - gap, key)


def clad(z, x0, y0, z0, x1, y1, z1):
    """Stone, with paint above the wall-unit line where the stone is dark."""
    cut = min(z1, max(z0, 4.95)) if DARK else z1
    if cut > z0:
        z.box(x0, y0, z0, x1, y1, cut, "dado")
    if z1 > cut:
        z.box(x0, y0, cut, x1, y1, z1, "wall")


def shell(z):
    z.box(10, 38, -0.3, 40, REAR + 0.5, 0, "floor")
    wall, w = REAR + 0.4, WINDOWS
    for a, b, lo, hi in ((X0 - 0.4, DOOR[0], 0, CEIL), (DOOR[0], DOOR[1], HEAD, CEIL), (DOOR[1], w[0][0], 0, CEIL), (w[0][0], w[0][1], 0, SILL), (w[0][0], w[0][1], HEAD, CEIL),
                         (w[0][1], w[1][0], 0, CEIL), (w[1][0], w[1][1], 0, SILL), (w[1][0], w[1][1], HEAD, CEIL), (w[1][1], X1 + 0.4, 0, CEIL)):
        clad(z, a, REAR, lo, b, wall, hi)
    clad(z, X1, FRONT - 9.2, SLAB1, X1 + 0.4, REAR, CEIL)                                     # side wall over the right-hand counter
    z.box(X1 + 0.02, 40, 0, X1 + 0.4, REAR, CEIL, "wall")
    clad(z, X0 - 0.4, 40, 0, X0, REAR, CEIL)
    clad(z, 32.49, REAR - 0.67, SLAB1, X1, REAR, CEIL)                                        # columns
    clad(z, X0, REAR - 0.67, SLAB1, X0 + 1.0, REAR, CEIL)
    z.box(X0, REAR - 0.62, 9.24, X1, REAR, CEIL, "ceil")                                            # beam over the windows
    for (a, b), lo in ((w[0], SILL), (w[1], SILL), (DOOR, 0)):
        for x0, x1, z0, z1 in ((a, a + 0.13, lo, HEAD), (b - 0.13, b, lo, HEAD), (a, b, lo, lo + 0.13), (a, b, HEAD - 0.13, HEAD)):
            z.box(x0, REAR - 0.03, z0, x1, REAR + 0.22, z1, "frame")
        z.box(a, REAR + 0.10, lo, b, REAR + 0.12, HEAD, "pane")
        z.box(a - 0.3, REAR + 0.9, lo - 0.3, b + 0.3, REAR + 0.92, HEAD + 0.3, "sky")
    # ceiling: flat border, raised centre with a cove, and the beam as built
    a, b, c, d = 24.3, 32.3, 55.9, 63.6
    for x0, y0, x1, y1 in ((10, 38, 40, c), (10, d, 40, REAR), (10, c, a, d), (b, c, 40, d)):
        z.box(x0, y0, CEIL, x1, y1, CEIL + 0.16, "ceil")
    z.box(a - 1, c - 1, CEIL + 0.62, b + 1, d + 1, CEIL + 0.75, "ceil")
    for x0, y0, x1, y1 in ((a - .5, c - .5, a - .4, d + .5), (b + .4, c - .5, b + .5, d + .5), (a - .5, c - .5, b + .5, c - .4), (a - .5, d + .4, b + .5, d + .5)):
        z.box(x0, y0, CEIL + 0.16, x1, y1, CEIL + 0.62, "ceil")
    for x0, y0, x1, y1 in ((a - .38, c - .3, a - .32, d + .3), (b + .32, c - .3, b + .38, d + .3), (a - .3, c - .38, b + .3, c - .32), (a - .3, d + .32, b + .3, d + .38)):
        z.box(x0, y0, CEIL + 0.17, x1, y1, CEIL + 0.21, "strip")
    z.box(10, 51.67, BEAM, X1, 54.7, CEIL, "ceil")
    for x in (24.6, 27.5, 30.4):
        for y in (47.2, 53.2):
            top = BEAM if y > 51.67 else CEIL
            z.turned(x, y, [(0.17, top - 0.012), (0.17, top)], "white", 24)
            z.turned(x, y, [(0.12, top - 0.016), (0.12, top - 0.012)], "spot", 24)


def base_run(z, face, at, runs, drawers=()):
    """Base units with the black profile under the slab; drawer units have a second profile half way."""
    lo, hi = runs[0][0], runs[-1][1]
    s = {"S": None, "W": -1, "E": 1}[face]

    def bar(a, b, z0, z1, d0, d1, key):
        if s is None:
            z.box(a, at + d0, z0, b, at + d1, z1, key)
        else:
            z.box(at - s * d0, a, z0, at - s * d1, b, z1, key)
    bar(lo, hi, KICK, SLAB0, 0.02, 1.6, "gola")
    bar(lo, hi, 0, KICK, 0.16, 0.24, "gola")
    for i, r in enumerate(runs):
        if i in drawers:
            fronts(z, face, at, [r], KICK, 1.50)
            fronts(z, face, at, [r], 1.60, SLAB0 - 0.11)
        else:
            fronts(z, face, at, [r], KICK, SLAB0 - 0.11)


def kitchen(z):
    # hob counter under the windows, then the long counter on the right
    base_run(z, "S", FRONT, [(23.3, 26.0), (26.0, 30.0), (30.0, 31.6)], (0, 1, 2))
    base_run(z, "W", SX, [(53.8, 56.3), (56.3, 57.75), (57.75, 60.6), (60.6, 62.85)], (2,))
    z.box(23.27, FRONT - 0.09, SLAB0, X1, REAR, SLAB1, "slabs")
    z.box(SX - 0.09, 53.8, SLAB0, X1, FRONT - 0.09, SLAB1, "slabr")
    z.box(23.27, FRONT, 0, 23.33, REAR, SLAB0, "mica")
    # hob, hood and its cabinet between the windows
    z.box(26.75, FRONT + 0.32, SLAB1, 29.35, FRONT + 1.62, SLAB1 + 0.025, "hob")
    for x, y, r in ((27.35, 63.85, 0.24), (28.05, 63.5, 0.17), (28.75, 63.85, 0.24)):
        z.turned(x, y, [(r, SLAB1 + 0.025), (r, SLAB1 + 0.07), (r * .5, SLAB1 + 0.08)], "black", 24)
        for t in range(4):
            c, s = math.cos(t * math.pi / 2 + .78), math.sin(t * math.pi / 2 + .78)
            z.rod((x + c * r * .5, y + s * r * .5, SLAB1 + 0.115), (x + c * r * 1.5, y + s * r * 1.5, SLAB1 + 0.115), 0.016, "black", 6)
            z.rod((x + c * r * 1.5, y + s * r * 1.5, SLAB1 + 0.02), (x + c * r * 1.5, y + s * r * 1.5, SLAB1 + 0.12), 0.014, "black", 6)
    for x, h in ((27.35, 0.42), (28.75, 0.30)):
        y, b = 63.85, SLAB1 + 0.13
        z.turned(x, y, [(0.36, b), (0.39, b + 0.03), (0.39, b + h), (0.40, b + h + 0.02), (0.30, b + h + 0.07), (0.04, b + h + 0.10), (0.05, b + h + 0.15), (0.02, b + h + 0.17)], "pan", 36)
        for q in (-1, 1):
            z.soft(x + q * 0.38, y - 0.09, b + h - 0.10, x + q * 0.50, y + 0.09, b + h - 0.05, "pan", 0.02, 2)
    z.box(26.75, 63.72, 5.62, 29.35, REAR, 5.90, "frame")
    z.box(26.72, 63.40, 5.62, 29.38, 63.74, 5.72, "hob")
    fronts(z, "S", 63.80, [(26.85, 28.05), (28.05, 29.25)], 5.92, 9.22)
    z.box(26.86, 63.80, 5.92, 29.24, REAR, 9.22, "mica")
    z.box(27.0, 63.95, 5.605, 29.1, 64.0, 5.615, "strip")
    # dark glass wall units on the right, light along the shelf edge and under them
    g0, g1, gx, u0, u1 = 4.95, 9.20, X1 - 1.15, 53.85, REAR - 0.68
    z.box(gx + 0.06, u0, g0, X1, u1, g0 + 0.06, "frame")
    z.box(gx + 0.06, u0, g1 - 0.06, X1, u1, g1, "frame")
    z.box(X1 - 0.05, u0, g0, X1 - 0.02, u1, g1, "walnutc")
    n = 7
    for i in range(n + 1):
        y = u0 + (u1 - u0) * i / n
        z.box(gx, y - 0.045, g0, gx + 0.06, y + 0.045, g1, "frame")
        if i < n:
            z.box(gx + 0.02, y, g0, gx + 0.035, y + (u1 - u0) / n, g1, "tinted")
            z.box(X1 - 0.08, y + 0.43, g0 + 0.1, X1 - 0.05, y + 0.46, g1 - 0.1, "stripv")
    for h in (g0, g1 - 0.08):
        z.box(gx - 0.002, u0, h, gx + 0.06, u1, h + 0.08, "frame")
    for h in (6.35, 7.75):
        z.box(gx + 0.12, u0, h, X1 - 0.05, u1, h + 0.05, "walnutc")
        rng = np.random.default_rng(int(h * 10))
        for y in np.arange(u0 + 0.5, u1 - 0.3, 0.62):
            r, t = rng.uniform(.12, .20), rng.uniform(.25, .62)
            z.turned(X1 - 0.55, y, [(r * .8, h + 0.05), (r, h + 0.10), (r, h + t), (r * .6, h + t + 0.05)], ("clay", "ceramic", "board")[int(rng.integers(3))], 18)
    z.box(gx + 0.30, u0 + 0.1, g0 - 0.012, gx + 0.36, u1 - 0.1, g0 - 0.002, "strip")
    # tall ovens, fridge, glass pantry, lofts over them
    top = 9.28
    z.box(SX, 51.95, KICK, X1, 53.8, top, "mica")
    fronts(z, "W", SX, [(51.95, 53.8)], KICK, 1.55)
    fronts(z, "W", SX, [(51.95, 53.8)], 5.80, top)
    for lo, hi in ((1.60, 3.62), (3.70, 5.74)):
        z.soft(SX - 0.08, 52.0, lo, SX + 0.1, 53.75, hi, "hob", 0.02, 2)
        z.box(SX - 0.083, 52.12, lo + 0.18, SX - 0.081, 53.63, hi - 0.42, "note")
        z.rod((SX - 0.20, 52.2, hi - 0.34), (SX - 0.20, 53.55, hi - 0.34), 0.03, "steelb", 12)
        for y in (52.2, 53.55):
            z.rod((SX - 0.20, y, hi - 0.34), (SX - 0.06, y, hi - 0.34), 0.022, "steelb", 8)
        z.box(SX - 0.084, 52.72, hi - 0.20, SX - 0.081, 53.03, hi - 0.10, "white")
    for a, b in ((48.95, 50.05), (50.09, 51.88)):
        z.soft(SX - 0.28, a, 0.10, X1 - 0.1, b, 6.25, "steelb", 0.035, 3)
    z.box(SX - 0.3, 50.045, 0.2, SX - 0.1, 50.095, 6.2, "black")
    z.box(SX - 0.05, 48.9, 6.32, X1, 51.95, CEIL, "mica")
    fronts(z, "W", SX - 0.05, [(48.9, 50.42), (50.42, 51.95)], 6.32, CEIL - 0.02)
    z.box(X1 - 0.06, 46.5, 0, X1, 48.86, 8.0, "walnutc")
    z.box(SX, 46.42, 0, X1, 46.5, 8.0, "frame")
    z.box(SX - 0.02, 48.84, 0, X1, 48.92, 8.0, "frame")
    for h in (0.05, 1.4, 2.8, 4.2, 5.6, 7.9):
        z.box(SX + 0.12, 46.5, h, X1, 48.86, h + 0.05, "walnutc")
    for h0, h1 in ((0, 0.12), (7.9, 8.02)):
        z.box(SX - 0.04, 46.42, h0, SX + 0.04, 48.92, h1, "frame")
    for y in (46.42, 47.64, 48.84):
        z.box(SX - 0.04, y, 0, SX + 0.04, y + 0.08, 8.0, "frame")
    z.box(SX - 0.01, 46.5, 0.1, SX + 0.005, 48.86, 7.95, "tinted")
    z.box(X1 - 0.12, 47.7, 0.2, X1 - 0.08, 47.78, 7.8, "stripv")
    fronts(z, "W", SX - 0.05, [(46.42, 47.66), (47.66, 48.9)], 8.03, CEIL - 0.02)
    z.box(SX - 0.05, 46.42, 8.03, X1, 48.9, CEIL, "mica")
    # breakfast counter: slab folded down to the floor at the free end
    a, b, c, d = 23.25, 27.8, 51.55, 53.45
    z.box(a, c, SLAB1 - 0.10, b, d, SLAB1 + 0.10, "slabs")
    z.box(b - 0.20, c, 0, b, d, SLAB1 - 0.10, "slabs")
    z.box(a, c + 0.36, KICK, b - 0.20, d - 0.06, SLAB1 - 0.10, "mica")
    z.box(a, c + 0.44, 0, b - 0.20, d - 0.16, KICK, "gola")
    # clad pier and the dark glass partition of the wash area
    z.box(22.35, 51.55, 0, a, 53.45, BEAM, "wall" if DARK else "dado")
    for x in (13.0, 17.4, 22.27):
        z.box(x, 51.72, 0, x + 0.10, 51.84, BEAM, "frame")
    for h in (0, BEAM - 0.1):
        z.box(13, 51.72, h, 22.35, 51.84, h + 0.1, "frame")
    z.box(13, 51.77, 0, 22.3, 51.79, BEAM, "tinted")
    # wash-area counter seen past the pier
    base_run(z, "E", 19.4, [(55.2, 57.6), (57.6, 60.0), (60.0, 62.4), (62.4, REAR)], ())
    z.box(X0, 55.1, SLAB0, 19.49, REAR, SLAB1, "slabr")
    z.box(X0, 55.2, 4.95, X0 + 1.1, REAR - 0.68, 9.2, "mica")
    z.box(X0 + 0.7, 55.3, 4.938, X0 + 0.76, REAR - 0.8, 4.948, "strip")


def props(z):
    top = SLAB1 + 0.10
    cx, cy = 26.0, 52.4
    z.turned(cx, cy, [(0.16, top), (0.18, top + 0.02), (0.42, top + 0.13), (0.55, top + 0.24), (0.52, top + 0.24), (0.38, top + 0.15), (0.05, top + 0.06)], "bowl", 48, caps=False)
    for dx, dy, dz in ((-.2, -.06, .24), (.03, -.18, .24), (.22, .03, .25), (.0, .14, .25), (-.24, .16, .27), (.05, -.01, .38), (-.12, .05, .37), (.95, -.1, .13), (.70, .22, .13)):
        r = 0.13
        z.turned(cx + dx, cy + dy, [(r * math.sin(t), top + dz + (0 if abs(dx) > .5 else .02) - r * math.cos(t)) for t in np.linspace(0.02, math.pi - 0.02, 14)], "lime", 22, 1.12)
    for x in (24.35, 26.65):                                                                        # stools
        y = 50.75
        z.turned(x, y, [(0.02, 1.98), (0.50, 1.98), (0.56, 2.04), (0.56, 2.20), (0.50, 2.28), (0.02, 2.30)], "seat", 44)
        z.turned(x, y, [(0.50, 1.94), (0.50, 1.98)], "frame", 40)
        for t in range(4):
            p, q = math.cos(t * math.pi / 2 + .78), math.sin(t * math.pi / 2 + .78)
            z.rod((x + p * .44, y + q * .44, 1.95), (x + p * .60, y + q * .60, 0.03), 0.024, "frame", 10)
        for r, h in ((0.60, 0.03), (0.52, 0.95)):
            ring = [(x + r * math.cos(t), y + r * math.sin(t), h) for t in np.linspace(0, 2 * math.pi, 41)]
            for u, v in zip(ring, ring[1:]):
                z.rod(u, v, 0.022, "frame", 8)
    b = SLAB1
    z.soft(33.36, 60.2, b, 33.44, 61.1, b + 1.25, "board", 0.03, 2)
    z.soft(33.26, 60.75, b, 33.33, 61.5, b + 0.95, "walnutc", 0.03, 2)
    for x, y, h, key in ((32.9, 62.6, 1.05, "bottle"), (33.05, 62.2, 0.85, "clay"), (32.75, 62.25, 0.55, "ceramic"), (33.1, 57.3, 0.50, "clay"), (33.1, 56.9, 0.38, "ceramic")):
        z.turned(x, y, [(0.13, b), (0.14, b + 0.03), (0.14, b + h * 0.62), (0.05, b + h * 0.76), (0.045, b + h)], key, 24)
    for x, h in ((24.0, 0.55), (24.3, 0.42)):
        z.turned(x, 64.35, [(0.11, b), (0.13, b + 0.04), (0.13, b + h * 0.8), (0.08, b + h)], "clay", 24)
    place(z, 1, "plant.table", 30.55, 64.1, SLAB1, 20, 0.85)


def lights(sc, view):
    warm, day = (1, 0.84, 0.66), (0.93, 0.965, 1.0)
    for a, b in WINDOWS:
        lamp(sc, "AREA", ((a + b) / 2, REAR + 0.5, 5.3), 70, day, 0.6, 1.4, (0, -1, -0.15))
    lamp(sc, "AREA", (21.4, REAR + 0.5, 4.2), 70, day, 0.7, 2.2, (0, -1, -0.1))
    lamp(sc, "AREA", (28.3, 59.75, CEIL + 0.5), 55, warm, 2.2, 2.2, (0, 0, -1))
    lamp(sc, "AREA", (27.0, 47.0, CEIL - 0.05), 60, (1, 0.90, 0.78), 3.0, 1.6, (0, 0, -1))
    lamp(sc, "AREA", (20.5, 59.0, CEIL - 0.05), 25, warm, 1.0, 2.0, (0, 0, -1))
    lamp(sc, "AREA", (X1 - 0.75, 59.0, 4.92), 15, warm, 0.05, 3.1, (0.25, 0, -1))
    lamp(sc, "AREA", (28.05, 64.0, 5.58), 5, warm, 0.7, 0.05, (0, 0.2, -1))
    lamp(sc, "AREA", (18.1, 59.5, 4.90), 9, warm, 0.05, 2.6, (-0.2, 0, -1))
    for x in (24.6, 27.5, 30.4):
        for y in (47.2, 53.2):
            lamp(sc, "SPOT", (x, y, (BEAM if y > 51.67 else CEIL) - 0.06), 22, warm, 0.03, aim=(0, 0, -1), spot=80, blend=0.9)
    if view == 1:
        lamp(sc, "AREA", (27.5, 41.5, 7.5), 45, (1, 0.93, 0.84), 2.5, 1.5, (0, 1, -0.25))
    w = bpy.data.worlds.new("House")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 0.95, 0.88, 1), 0.10


if __name__ == "__main__":
    out, width, samples = ARG[1], int(ARG[2]), int(ARG[3])
    view = int(ARG[ARG.index("--view") + 1]) if "--view" in ARG else 1
    maps()
    sc = start("Kitchen", LOOKS)
    add_bevels()
    z = Zone("Kitchen")
    z.turned = smooth_turned(z.turned)
    shell(z)
    kitchen(z)
    props(z)
    finish(sc, [z])
    lights(sc, view)
    pos, yaw, pitch, f = CAMS[view]
    c, s, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    fw, r = np.array([-s * cp, c * cp, sp]), np.array([c, s, 0])
    match_camera(sc, (pos, (r, -np.cross(r, fw), fw), f), width, round(width * (0.60 if view == 1 else 0.66)))
    if "--save" in ARG:
        bpy.ops.wm.save_as_mainfile(filepath=ARG[ARG.index("--save") + 1], compress=True)
    if samples >= 24:
        q = sc.cycles
        q.denoising_input_passes, q.denoising_prefilter, q.denoising_quality = "RGB_ALBEDO_NORMAL", "ACCURATE", "HIGH"
    if "--crop" in ARG:
        k = ARG.index("--crop")
        r = sc.render
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = (float(v) for v in ARG[k + 1:k + 5])
    sc.view_settings.use_white_balance, sc.view_settings.white_balance_temperature = True, 5600
    render(sc, out, samples, -0.85)
