"""Children's room for two, first floor, finished over the site photos.
python childrens_room.py OUT.png WIDTH SAMPLES [--view 1|2|3|4|5] [--doors 1|2|3] [--open] [--crop L B R T] [--save FILE.blend]
Colours: ink blue, walnut, warm greige. --doors: 1 blue doors with a fluted walnut pair, 2 white with fluted blue arches, 3 framed walnut with a blue niche and band.
--open: the end shelf as a panel with three open shelves; without it, the full-height shelf drawn on the site photo.
View 1: from the entry door (the marked photo); 2: just inside, towards the balcony; 3: from the balcony, towards the wardrobe; 4: the study wall straight on; 5: the wardrobe.
Feet: x along the study wall from the balcony, y = 0 on its face (the room is at y < 0), z up. Sizes and cameras were solved from the photos.
Kept as built: raised centre ceiling with its two coves, light points, wall step, black skirting and balcony frame, door places, six-door wardrobe with lofts."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from site_room import CUT, FT, add_bevels, bp, bpy, finish, lamp, lux, match_camera, render, start  # noqa: F401
from luxury import Zone, bed, mushroom_lamp, picture, puff, rug, side_table, dried_flowers, place

W = 13.0                                       # study wall to bed wall
LOW, HIGH = 9.49, 10.45                        # lower ceilings at both ends, raised centre
C0, C1, B0, B1 = 2.50, 11.31, 2.10, 12.02      # lips of the lower ceilings, backs of the coves
STEP, OUT = 11.75, 0.15                        # the wall comes forward here
WX, WY, BACK = 15.03, -7.70, 16.95             # wardrobe front and end; wall behind it
DOOR = (13.11, 16.42, 7.6)                     # entry, in the bed wall
BALC = (-0.14, -6.49, 7.55)                    # balcony opening
BATH = (-7.72, -10.34, 7.45)
LEFT, RIGHT, LOWCAB, DESK = (1.0, 4.75), (8.05, STEP - 0.08), (3.2, 8.5), 2.1         # desks and cabinet from the marked photo
SHELF = (10.33, STEP, 9.0)
OPEN = "--open" in sys.argv
DOORS = int(sys.argv[sys.argv.index("--doors") + 1]) if "--doors" in sys.argv else 1
CAMS = {                                       # position, yaw, pitch, roll, focal length in pixels of a 1280 wide photo
    1: ((14.75, -13.15, 5.1), 0.545, -0.010, 0.0, 800), 2: ((14.87, -13.09, 5.471), 0.784, -0.039, 0.0, 850),
    3: ((0.75, -4.6, 5.2), -1.60, -0.085, 0.0, 640), 4: ((6.4, -11.9, 5.0), 0.0, -0.035, 0.0, 760),
    5: ((3.9, -6.25, 4.8), -1.50, -0.02, 0.0, 760)}
MADE = os.path.join(os.environ.get("TMPDIR", "/tmp"), "childrens_room_maps")
BLUE, RUST, SAND, INK, PAPER = (58, 76, 106), (160, 90, 62), (214, 190, 158), (38, 42, 48), (238, 232, 221)

LOOKS = {
    "oak": ((1, 1, 1), 0.46, 0, "walnut", 1.25, "walnut_n", dict(coat=0.05)),                      # walnut for all the joinery
    "wwhite": ((0.80, 0.775, 0.73), 0.42), "kblue": ((0.060, 0.084, 0.132), 0.50), "cream": ((0.60, 0.535, 0.445), 0.45), "bronze": ((0.40, 0.26, 0.135), 0.45, 0.55), "ball": ((0.26, 0.085, 0.030), 0.7),
    "fabb": ((0.050, 0.078, 0.135), 0.90, 0, None, 1, "linen_n", dict(sheen=0.2)), "fabc": ((0.215, 0.080, 0.042), 0.90, 0, None, 1, "linen_n", dict(sheen=0.2)),
    "throw": ((0.120, 0.062, 0.040), 0.95, 0, None, 1, "linen_n", dict(sheen=0.35)), "boucle": ((1, 1, 1), 0.95, 0, "boucle_ivory", 0.2, "boucle_n", dict(sheen=0.35)),
    "shade": ((1.0, 0.74, 0.46), 1, 0, None, 1, None, dict(glow=2.6)),
    "space1": ((1, 1, 1), 0.8, 0, f"{MADE}/space1", 1), "space2": ((1, 1, 1), 0.8, 0, f"{MADE}/space2", 1),
    "sand": ((0.500, 0.415, 0.315), 0.45), "felt": ((0.355, 0.285, 0.215), 0.95, 0, None, 1, "linen_n", dict(sheen=0.3)), "peg": ((0.052, 0.082, 0.146), 0.5), "hole": ((0.05, 0.045, 0.04), 0.9),
    "plan": ((1, 1, 1), 0.25, 0, f"{MADE}/plan", 1), "note1": ((0.72, 0.66, 0.55), 0.8), "note2": ((0.36, 0.15, 0.08), 0.8), "note3": ((0.085, 0.125, 0.205), 0.8),
    "space1": ((1, 1, 1), 0.8, 0, f"{MADE}/space1", 1), "space2": ((1, 1, 1), 0.8, 0, f"{MADE}/space2", 1),
    "wall": ((0.575, 0.515, 0.430), 0.85), "ceil": ((0.76, 0.73, 0.68), 0.9), "stone": ((0.013, 0.012, 0.012), 0.18, 0, None, 1, None, dict(coat=0.3)),
    "alu": ((0.018, 0.017, 0.016), 0.35, 0.7), "pane": ((0.9, 0.95, 0.94), 0.0, 0, None, 1, None, dict(alpha=0.07)),
    "matt": ((0.66, 0.625, 0.565), 0.42), "strip": ((1.0, 0.76, 0.50), 1, 0, None, 1, None, dict(glow=11)),
    "sky": ((0.86, 0.93, 1.0), 1, 0, None, 1, None, dict(glow=1.7)), "terrace": ((0.42, 0.38, 0.33), 0.7), "leafy": ((0.10, 0.17, 0.05), 0.7),
    "bk1": ((0.30, 0.13, 0.07), 0.6), "bk2": ((0.07, 0.10, 0.17), 0.6), "bk3": ((0.62, 0.56, 0.46), 0.6), "bk4": ((0.05, 0.05, 0.05), 0.6), "bk5": ((0.42, 0.29, 0.16), 0.6),
}


def posters():
    """Prints of our own for the bed wall, calm planets and orbits in the colours of the room, and the weekly planner of the study board."""
    os.makedirs(MADE, exist_ok=True)
    rng = np.random.default_rng(6)
    k = 1600
    sets = (([(800, 700, 330, RUST), (1150, 1120, 120, BLUE)], (800, 700, (480, 560))),
            ([(800, 700, 330, BLUE), (430, 1130, 110, RUST)], (800, 700, (480, 560))))
    for n, (discs, (cx, cy, rings)) in enumerate(sets, 1):
        im = Image.new("RGB", (k, k), PAPER)
        d = ImageDraw.Draw(im)
        for r in rings:
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=5)
        for x, y, r, c in discs:
            d.ellipse((x - r, y - r, x + r, y + r), fill=c)
        x, y, r, c = discs[0]                                                                       # soft bands across the big planet
        band = Image.new("RGB", (k, k), PAPER)
        band.paste(im)
        b = ImageDraw.Draw(band)
        for q, w in ((-0.45, 0.10), (-0.08, 0.20), (0.38, 0.12)):
            b.arc((x - 1.9 * r, y + (q - 1.05) * r, x + 1.9 * r, y + (q + 1.05) * r), 20, 160, fill=tuple(int(v * 0.6 + p * 0.4) for v, p in zip(c, SAND)), width=int(w * r))
        m = Image.new("L", (k, k), 0)
        ImageDraw.Draw(m).ellipse((x - r, y - r, x + r, y + r), fill=255)
        im.paste(band, (0, 0), m)
        for _ in range(26):
            x, y, r = rng.uniform(120, k - 120), rng.uniform(120, k - 120), rng.uniform(3, 8)
            d.ellipse((x - r, y - r, x + r, y + r), fill=INK)
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), float) * (1 + 0.02 * rng.standard_normal((k, k, 1)))
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(f"{MADE}/space{n}.jpg", quality=94)
    w, h = 1080, 1360
    im = Image.new("RGB", (w, h), (246, 243, 236))
    d = ImageDraw.Draw(im)
    big, small = (ImageFont.load_default(v) for v in (74, 38))
    d.text((60, 44), "THIS WEEK", font=big, fill=INK)
    for i, day in enumerate(("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")):
        y = 170 + i * 162
        d.line((60, y, w - 60, y), fill=(196, 188, 174), width=4)
        d.text((60, y + 22), day, font=small, fill=INK)
        for x, c in ((230, BLUE), (620, RUST)):                                                      # a column for each boy
            for r in range(1 + (i * 2 + x // 100) % 3):
                n = 180 + (i * 67 + r * 91 + x) % 150
                d.rounded_rectangle((x, y + 28 + r * 38, x + n, y + 50 + r * 38), 11, fill=tuple(int(v * 0.75 + 60) for v in c))
    im.save(f"{MADE}/plan.jpg", quality=94)


def tint(key, colour, sat=1.0):
    """Shade a wood or fabric scan towards a colour, or mute it."""
    nt = bp.M[key].node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    x = nt.nodes.new("ShaderNodeMix")
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs[0].default_value, x.inputs[7].default_value = 1, (*colour, 1)
    h = nt.nodes.new("ShaderNodeHueSaturation")
    next(i for i in h.inputs if i.name == "Saturation").default_value = sat
    nt.links.new(b.inputs["Base Color"].links[0].from_socket, next(i for i in h.inputs if i.type == "RGBA"))
    nt.links.new(h.outputs[0], x.inputs[6])
    nt.links.new(x.outputs[2], b.inputs["Base Color"])


def shell(z, view):
    z.at()
    z.box(-9, -24, -0.3, 22, 0.6, 0, "floor")
    z.box(-0.6, 0, 0, STEP, 0.5, HIGH, "wall")                                                      # study wall, and where it comes forward
    z.box(STEP, -OUT, 0, BACK + 0.4, 0.5, HIGH, "wall")
    y0, y1, h = BALC
    for a, b, lo, hi in ((0, y0, 0, HIGH), (y0, y1, h, HIGH), (y1, BATH[0], 0, HIGH), (BATH[0], BATH[1], BATH[2], HIGH), (BATH[1], -W - 0.5, 0, HIGH)):
        z.box(-0.55, b, lo, 0, a, hi, "wall")                                                       # wall to the balcony and bathroom
    x0, x1, h = DOOR
    for a, b, lo, hi in ((-0.55, x0, 0, HIGH), (x0, x1, h, HIGH), (x1, BACK + 0.4, 0, HIGH)):
        z.box(a, -W - 0.5, lo, b, -W, hi, "wall")                                                   # bed wall with the entry
    z.box(BACK, -W, 0, BACK + 0.4, 0, HIGH, "wall")
    # ceilings: lower at both ends, a lip in front of each cove, light behind it
    for a, b, lip, back in ((-0.55, B0, C0, B0), (B1, BACK + 0.4, C1, B1)):
        z.box(a, -W, LOW, b, 0, HIGH + 0.2, "ceil")
        s = lip + math.copysign(0.07, back - lip)
        for u, v, top in ((s, back, 0.10), (lip, s, 0.33)):
            z.box(min(u, v), -W, LOW, max(u, v), 0, LOW + top, "ceil")
        m = back + (0.10 if back < lip else -0.10)
        z.box(m - 0.05, -W + 0.05, LOW + 0.11, m + 0.05, -0.05, LOW + 0.14, "strip")
    z.box(B0 - 0.1, -W, HIGH, B1 + 0.1, 0, HIGH + 0.2, "ceil")
    for x, ys, top in ((2.8, (-0.95, -6.4, -11.65), HIGH), (9.8, (-1.3, -6.4, -11.65), HIGH), (1.45, (-1.8, -6.6, -11.4), LOW), (13.0, (-1.5, -6.55, -11.45), LOW)):
        for y in ys:
            z.turned(x, y, [(0.15, top - 0.012), (0.19, top - 0.012), (0.19, top)], "black" if top == HIGH else "white", 24, caps=False)
            z.turned(x, y, [(0.001, top - 0.005), (0.15, top - 0.005)], "spot", 20, caps=False)
    # black skirting
    for q in ((0, -0.05, STEP, 0), (STEP, -OUT - 0.05, WX, -OUT), (0, BATH[0], 0.05, y1 - 0.2), (0, -W, 0.05, BATH[1] - 0.15), (0, -W, x0 - 0.15, -W + 0.05), (BACK - 0.05, -W, BACK, WY)):
        z.box(q[0], q[1], 0, q[2], q[3], 0.33, "stone")
    # balcony door: black frame, two glass leaves
    f, h = 0.2, BALC[2]
    for q in ((y0 - f, y0, 0, h), (y1, y1 + f, 0, h), (y1, y0, h - f, h)):
        z.box(-0.58, q[0], q[2], 0.04, q[1], q[3], "stone")
    m = (y0 + y1) / 2
    for a, b, x in ((y1 + f, m + 0.1, -0.36), (m - 0.1, y0 - f, -0.26)):
        for q in ((a, a + 0.13, 0.03, h - f), (b - 0.13, b, 0.03, h - f), (a, b, 0.03, 0.18), (a, b, h - f - 0.13, h - f)):
            z.box(x - 0.05, q[0], q[2], x + 0.05, q[1], q[3], "alu")
        z.box(x - 0.01, a, 0.1, x + 0.01, b, h - f, "pane")
    # bathroom door, flush in walnut with a slim black frame
    y0, y1, h = BATH
    for q in ((y0 - 0.12, y0, 0, h), (y1, y1 + 0.12, 0, h), (y1, y0, h - 0.12, h)):
        z.box(-0.56, q[0], q[2], 0.03, q[1], q[3], "alu")
    z.box(-0.12, y1 + 0.12, 0.03, -0.03, y0 - 0.12, h - 0.12, "oak")
    z.rod((0.10, y0 - 0.38, 2.9), (0.10, y0 - 0.38, 3.9), 0.03, "black", 12)
    # entry: walnut lining; the leaf is shut when seen from inside
    x0, x1, h = DOOR
    for q in ((x0, x0 + 0.13, 0, h), (x1 - 0.13, x1, 0, h), (x0, x1, h - 0.13, h)):
        z.box(q[0], -W - 0.53, q[2], q[1], -W + 0.03, q[3], "oak")
    if view > 2:
        z.box(x0 + 0.13, -W - 0.16, 0.03, x1 - 0.13, -W - 0.05, h - 0.13, "oak")
        z.rod((x0 + 0.45, -W + 0.08, 2.9), (x0 + 0.45, -W + 0.08, 3.9), 0.03, "black", 12)
    # the balcony outside
    z.box(-6.2, -14, -0.2, -0.55, 3, -0.02, "terrace")
    z.box(-6.4, -14, 0, -6.2, 3, 0.7, "wall")
    for k in range(40):
        z.box(-6.33, -14 + k * 0.42, 0.7, -6.27, -13.94 + k * 0.42, 3.3, "alu")
    z.box(-6.38, -14, 3.3, -6.22, 3, 3.42, "alu")
    for y, name, turn, k in ((-1.0, "plant.floor-tall", 20, 1.15), (-2.6, "plant.floor-02", 90, 1.0), (-6.6, "plant.floor-tall", 200, 1.1), (-8.6, "plant.floor-02", 10, 1.1)):
        place(z, 1, name, -5.2, y, 0, turn, k)
    z.add([(-22, -45, -8), (-22, 40, -8), (-22, 40, 30), (-22, -45, 30)], [(0, 1, 2, 3)], "sky")


def curtains(z, view):
    """Heavy drapes parked at both sides of the balcony door, a sheer between, hung from the lower ceiling."""
    def sheet(a, b, x, wave, amp, key):
        n = max(6, int(abs(b - a) / wave * 12))
        u = np.linspace(a, b, n)
        d = x + amp * np.sin((u - a) * 2 * math.pi / wave) * (1 + 0.25 * np.sin(u * 3.7))
        z.at()
        z.add([(p, q, h) for h in (0.06, LOW) for p, q in zip(d, u)], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], key, True)
    sheet(-0.12, -0.72, 0.52, 0.30, 0.12, "drape")
    sheet(-6.15, -7.45, 0.52, 0.33, 0.14, "drape")
    if view != 3:                                              # that camera stands in the balcony door
        sheet(-0.3, -6.7, 0.24, 0.30, 0.05, "sheer")


def books(z, x, y, h, seed, n=7, tall=0.8):
    """A short row of books, spines to the room."""
    r = np.random.default_rng(seed)
    for _ in range(n):
        t, up, d = r.uniform(0.07, 0.15), r.uniform(0.75, 1.0) * tall, r.uniform(0.5, 0.68)
        z.box(x, y - d, h, x + t - 0.008, y, h + up, ("bk1", "bk2", "bk3", "bk4", "bk5", "linen", "bk3")[r.integers(7)])
        x += t
    return x


def rounded(turned):
    """Turned shapes with their profile eased through the given points; bends over 50 degrees stay crisp."""
    def go(cx, cy, profile, key, n=20, *more, **kw):
        p = [np.array(q, float) for q in profile]
        def soft(k):
            if not 0 < k < len(p) - 1:
                return False
            a, b = p[k] - p[k - 1], p[k + 1] - p[k]
            return a @ b > 0.64 * np.linalg.norm(a) * np.linalg.norm(b)
        out = [tuple(p[0])]
        for k in range(len(p) - 1):
            a, b = p[k], p[k + 1]
            if soft(k) or soft(k + 1):
                size = np.linalg.norm(b - a)
                way = [(p[j + 1] - p[j - 1]) / np.linalg.norm(p[j + 1] - p[j - 1]) * size if soft(j) else b - a for j in (k, k + 1)]
                for t in np.linspace(0, 1, 8)[1:-1]:
                    q = (2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * way[0] + (3 * t ** 2 - 2 * t ** 3) * b + (t ** 3 - t ** 2) * way[1]
                    out.append((max(0.001, q[0]), q[1]))
            out.append(tuple(b))
        turned(cx, cy, out, key, max(n, 64) if n > 16 else n, *more, **kw)
    return go


def ball(z, x, y, h, r, key, flat=(1, 1, 1), n=72):
    t, q = np.linspace(0, math.pi, n // 2 + 1), np.linspace(0, 2 * math.pi, n + 1)[:-1]
    z.at()
    v = [(x + r * flat[0] * math.sin(a) * math.cos(b), y + r * flat[1] * math.sin(a) * math.sin(b), h + r * flat[2] * math.cos(a)) for a in t for b in q]
    z.add(v, [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(len(t) - 1) for j in range(n)], key, True)


def ring_chair(z, x, y):
    """Bouclé chair with a ring back on round walnut legs, facing the desk."""
    z.at()
    for sx in (-1, 1):
        z.rod((x + sx * 0.60, y + 0.52, 0), (x + sx * 0.60, y + 0.52, 1.36), 0.085, "oak", 20)
        z.rod((x + sx * 0.52, y - 0.60, 0), (x + sx * 0.52, y - 0.76, 2.38), 0.085, "oak", 20)
        z.rod((x + sx * 0.60, y + 0.52, 1.26), (x + sx * 0.53, y - 0.68, 1.26), 0.055, "oak", 14)
    z.turned(x, y, [(0.001, 1.34), (0.62, 1.34), (0.76, 1.39), (0.82, 1.50), (0.80, 1.62), (0.68, 1.70), (0.4, 1.725), (0.001, 1.73)], "boucle", 48)
    n, k, R, r, lean = 48, 20, 0.52, 0.255, 0.13
    v = []
    for i in range(n):
        a = 2 * math.pi * i / n
        for j in range(k):
            b = 2 * math.pi * j / k
            w, d = R + r * math.cos(b), 0.80 * r * math.sin(b)
            u, h = w * math.cos(a), w * math.sin(a)
            v.append((x + u, y - 0.72 + d - h * lean, 2.52 + h + d * lean))
    z.add(v, [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(n) for j in range(k)], "boucle", True)


def toy_car(z, x, y, h):
    """Old racing car in cream."""
    ball(z, x, y, h + 0.17, 0.46, "cream", (1, 0.34, 0.30))
    ball(z, x - 0.14, y, h + 0.27, 0.16, "cream", (1.2, 0.7, 0.7))
    for u in (-0.27, 0.27):
        for s in (-1, 1):
            z.rod((x + u, y + s * 0.13, h + 0.12), (x + u, y + s * 0.21, h + 0.12), 0.12, "black", 28)
            z.rod((x + u, y + s * 0.20, h + 0.12), (x + u, y + s * 0.222, h + 0.12), 0.065, "steel", 20)
    z.rod((x + 0.03, y, h + 0.26), (x + 0.0, y, h + 0.38), 0.045, "black", 14)


def rocket(z, x, y, h, k=1.0):
    z.at()
    z.turned(x, y, [(r * k, h + q * k) for r, q in ((0.06, 0.12), (0.12, 0.16), (0.15, 0.34), (0.14, 0.54), (0.11, 0.66))], "cream", 28)
    z.turned(x, y, [(r * k, h + q * k) for r, q in ((0.111, 0.655), (0.07, 0.78), (0.001, 0.90))], "fabc", 28)
    for i in range(3):
        t = 0.5 + i * 2.094
        c, s = math.cos(t), math.sin(t)
        q = [(0.10, 0.42), (0.13, 0.16), (0.27, 0.0), (0.25, 0.16)]
        z.add([(x + k * (r * c - w * s), y + k * (r * s + w * c), h + k * e) for w in (-0.012, 0.012) for r, e in q], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7)], "kblue")


def skateboard(z, x, h, wall):
    """Hung upright between the shelf and the wardrobe, wheels to the room; stripes of our own."""
    n, w, r = 56, 0.34, 1.32
    v, mats = [], []
    for i in range(n + 1):
        t = -r + 2 * r * i / n
        e = max(0.0, abs(t) - (r - w))
        half = math.sqrt(max(0.0, w * w - e * e)) + 0.002
        y = wall - 0.20 - 0.9 * max(0.0, abs(t) - 0.86) ** 2 * -1
        v += [(x - half, y, h + t), (x + half, y, h + t), (x - half, y + 0.045, h + t), (x + half, y + 0.045, h + t)]
        u = t / r
        mats.append("fabc" if -0.18 < u < 0.02 else "cream" if 0.02 <= u < 0.12 or -0.28 < u <= -0.18 else "kblue")
    z.at()
    for i in range(n):
        q = v[4 * i:4 * i + 8]
        z.add(q, [(0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], mats[i])
    for s in (-1, 1):
        c = h + s * 0.74
        z.box(x - 0.10, wall - 0.27, c - 0.13, x + 0.10, wall - 0.20, c + 0.13, "steel")
        z.rod((x - 0.30, wall - 0.33, c), (x + 0.30, wall - 0.33, c), 0.035, "steel", 12)
        for u in (-1, 1):
            z.rod((x + u * 0.20, wall - 0.33, c), (x + u * 0.34, wall - 0.33, c), 0.095, "cream", 24)
        z.rod((x + s * 0.0 - 0.2, wall, c - 0.22), (x + 0.2, wall, c - 0.22), 0.02, "black", 8)
        for u in (-0.2, 0.2):
            z.rod((x + u, wall, c - 0.22), (x + u, wall - 0.20, c - 0.22), 0.02, "black", 8)


def study(z, view):
    z.at()
    back = -0.02
    # low cabinets hung under the picture: blue fronts, walnut top
    a, b = LOWCAB
    z.box(a, -1.38, 0.85, b, back, 1.94, "matt")
    z.box(a, -1.50, 1.94, b, back, 2.04, "oak")
    n = 4
    s = (b - a) / n
    for i in range(n):
        x = a + i * s
        z.box(x + 0.012, -1.46, 0.86, x + s - 0.012, -1.38, 1.92, "kblue")
        z.rod((x + s / 2 - 0.34, -1.53, 1.74), (x + s / 2 + 0.34, -1.53, 1.74), 0.02, "black", 8)
        for u in (-0.3, 0.3):
            z.rod((x + s / 2 + u, -1.53, 1.74), (x + s / 2 + u, -1.45, 1.74), 0.014, "black", 6)
    # two floating desks with drawers in a thick front
    for (a, b), side in ((LEFT, -1), (RIGHT, 1)):
        z.at()
        z.soft(a, -2.12, DESK, b, back, DESK + 0.47, "oak", 0.015, 2)
        for u in (a + (b - a) / 3, a + (b - a) * 2 / 3):
            z.box(u - 0.006, -2.125, DESK + 0.02, u + 0.006, -2.115, DESK + 0.45, "black")
        for i in range(3):                                                                          # long black pulls
            u = a + (i + 0.5) * (b - a) / 3
            z.box(u - 0.42, -2.16, DESK + 0.33, u + 0.42, -2.12, DESK + 0.36, "black")
        top, m = DESK + 0.47, (a + b) / 2 - 0.12 * (1 if side > 0 else -1) - (0.55 if side > 0 else 0)
        # laptop
        z.at(m, -1.15, top)
        z.soft(-0.55, -0.4, 0, 0.55, 0.36, 0.05, "steel", 0.02, 2)
        z.box(-0.48, -0.08, 0.05, 0.48, 0.28, 0.054, "black")
        for d, key in ((0.0, "screen"), (0.03, "steel")):
            z.add([(-0.55, 0.36 + d, 0.05), (0.55, 0.36 + d, 0.05), (0.55, 0.60 + d, 0.76), (-0.55, 0.60 + d, 0.76)], [(0, 1, 2, 3)], key)
        # reading lamp at the inner end, arm over the desk
        x = b - 0.42 if side < 0 else a + 0.42
        z.at(x, -0.6, top)
        z.turned(0, 0, [(0.24, 0), (0.24, 0.04), (0.02, 0.05), (0.02, 1.55)], "black", 28)
        z.rod((-0.15 * side, 0.02, 1.42), (side * 0.85, -0.1, 1.46), 0.018, "black", 10)
        z.turned(side * 0.85, -0.1, [(0.13, 1.34), (0.13, 1.56), (0.001, 1.56)], "black", 24, caps=False)
        z.turned(side * 0.85, -0.1, [(0.001, 1.345), (0.115, 1.345)], "spot", 20, caps=False)
        z.at()
        ring_chair(z, m, -2.25 if view == 5 else -2.95 if side < 0 else -3.05)                       # pushed in when the wardrobe is the subject
    # pencil cup and notebook
    z.at(LEFT[0] + 0.45, -0.7, DESK + 0.47)
    z.turned(0, 0, [(0.13, 0), (0.14, 0.38), (0.12, 0.38), (0.11, 0.05)], "ceramic", 24, caps=False)
    for i, k in enumerate(("bk1", "black", "bk5", "bk2")):
        z.rod((0.03 * i - 0.05, 0.02, 0.05), (0.09 * i - 0.14, 0.05 - 0.03 * i, 0.62 + 0.03 * i), 0.012, k, 6)
    # the study board and what stands on the cabinet
    study_board(z)
    skateboard(z, 13.35, 5.6, -OUT)
    z.box(5.05, -1.1, 2.04, 5.85, -0.45, 2.12, "matt")
    z.box(5.1, -1.05, 2.12, 5.8, -0.5, 2.19, "bk3")
    puff(z, 5.28, -0.92, 2.19, 5.62, -0.62, 2.36, "greige", 3)
    dried_flowers(z, 6.35, -0.75, 2.04, 1.0)
    mushroom_lamp(z, 1, 7.25, -0.75, 2.04)
    tall_shelf(z, back)


def study_board(z, x0=4.65, x1=8.35, lo=3.45, hi=7.10):
    """Working wall board: pegboard with small shelves, hooks and cups; felt pin-up panel; weekly planner; a light rail on top."""
    m = x0 + 2.25
    z.at()
    for q in ((x0, x0 + 0.07, lo, hi), (x1 - 0.07, x1, lo, hi), (m, m + 0.05, lo + 0.07, hi - 0.07), (x0 + 0.07, x1 - 0.07, lo, lo + 0.07), (x0 + 0.07, x1 - 0.07, hi - 0.07, hi), (m + 0.05, x1 - 0.07, 5.20, 5.25)):
        z.box(q[0], -0.14, q[2], q[1], 0, q[3], "oak")
    # pegboard
    z.box(x0 + 0.07, -0.085, lo + 0.07, m, -0.02, hi - 0.07, "peg")
    n, k = 11, 18
    v, f = [], []
    for i in range(n):
        for j in range(k):
            cx, cz = x0 + 0.17 + i * (m - x0 - 0.27) / (n - 1), lo + 0.18 + j * (hi - lo - 0.36) / (k - 1)
            f.append(tuple(len(v) + t for t in range(10)))
            v += [(cx + 0.032 * math.cos(t), -0.0865, cz + 0.032 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)[:-1]]
    z.add(v, f, "hole")

    def ledge(a, b, h):
        z.at()
        z.box(a, -0.50, h, b, -0.087, h + 0.045, "oak")
        for x in (a + 0.12, b - 0.12):
            z.rod((x, -0.09, h - 0.03), (x, -0.42, h - 0.03), 0.014, "black", 8)
    ledge(x0 + 0.2, x0 + 1.35, 5.75)
    ledge(x0 + 0.95, x0 + 2.1, 4.70)
    ledge(x0 + 0.2, x0 + 0.85, 4.05)
    books(z, x0 + 1.02, -0.10, 4.745, 21, 6, 0.55)
    z.at(x0 + 1.86, -0.29, 4.745)
    z.turned(0, 0, [(0.10, 0), (0.12, 0.22), (0.10, 0.22), (0.09, 0.04)], "cream", 24, caps=False)
    toy_car(z, x0 + 0.78, -0.30, 5.795)
    for x, key, seed in ((x0 + 0.37, "fabc", 3), (x0 + 0.67, "ceramic", 5)):                          # pencil cups
        z.at(x, -0.28, 4.095)
        z.turned(0, 0, [(0.11, 0), (0.115, 0.32), (0.095, 0.32), (0.09, 0.03)], key, 24, caps=False)
        r = np.random.default_rng(seed)
        for c in ("fabc", "black", "oak", "kblue", "sand"):
            a = r.uniform(0, 6.28)
            z.rod((0.03 * math.cos(a), 0.03 * math.sin(a), 0.04), (0.085 * math.cos(a), 0.085 * math.sin(a), r.uniform(0.48, 0.60)), 0.012, c, 6)
    # headphones and a set square on hooks
    cx, cz = x0 + 1.80, 6.42
    z.at()
    z.rod((cx, -0.09, cz + 0.33), (cx, -0.30, cz + 0.33), 0.018, "black", 10)
    t = np.linspace(0, math.pi, 25)
    for p, q in zip(t, t[1:]):
        z.rod((cx + 0.27 * math.cos(p), -0.2, cz + 0.30 * math.sin(p)), (cx + 0.27 * math.cos(q), -0.2, cz + 0.30 * math.sin(q)), 0.022, "black", 10)
    for s in (-1, 1):
        puff(z, cx + s * 0.27 - 0.055, -0.31, cz - 0.20, cx + s * 0.27 + 0.055, -0.09, cz + 0.06, "fabc", 3.5, 8)
    a = x0 + 1.02
    z.rod((a + 0.06, -0.09, 6.80), (a + 0.06, -0.17, 6.80), 0.016, "black", 8)
    tri, inn = ((a, 6.86), (a, 6.16), (a + 0.42, 6.16)), ((a + 0.075, 6.62), (a + 0.075, 6.235), (a + 0.30, 6.235))
    z.add([(x, y, h) for y in (-0.125, -0.105) for q in (tri, inn) for x, h in q], [(i, (i + 1) % 3, 3 + (i + 1) % 3, 3 + i) for i in range(3)] + [(9 + i, 9 + (i + 1) % 3, 6 + (i + 1) % 3, 6 + i) for i in range(3)], "oak")
    # felt panel with cards
    z.box(m + 0.05, -0.085, 5.25, x1 - 0.07, -0.02, hi - 0.07, "felt")
    for x, h, w, t, key, turn in ((0.12, 6.22, 0.42, 0.56, "note1", 2), (0.64, 6.34, 0.50, 0.42, "note2", -3), (0.14, 5.45, 0.52, 0.56, "note3", -2), (0.78, 5.42, 0.38, 0.62, "note1", 3)):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        q = [(m + 0.05 + x + u * c - e * s, h + u * s + e * c) for u, e in ((0, 0), (w, 0), (w, t), (0, t))]
        z.add([(u, y, e) for y in (-0.094, -0.087) for u, e in q], [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], key)
        u, e = m + 0.05 + x + w / 2 * c - (t - 0.05) * s, h + w / 2 * s + (t - 0.05) * c
        z.rod((u, -0.092, e), (u, -0.13, e), 0.022, "black", 12)
    # planner under glass, a ledge with two markers
    a, b, c, d = m + 0.05, x1 - 0.07, lo + 0.07, 5.20
    z.add([(a, -0.08, c), (b, -0.08, c), (b, -0.08, d), (a, -0.08, d)], [(0, 1, 2, 3)], "plan", uv=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    z.box(a + 0.2, -0.26, lo + 0.07, b - 0.2, -0.14, lo + 0.095, "oak")
    for i, k in enumerate(("fabc", "kblue")):
        z.rod((a + 0.32 + i * 0.36, -0.20, lo + 0.115), (a + 0.62 + i * 0.36, -0.20, lo + 0.115), 0.02, k, 10)
    # light rail
    z.box(x0 + 0.1, -0.34, hi + 0.03, x1 - 0.1, -0.02, hi + 0.075, "black")
    z.box(x0 + 0.16, -0.31, hi + 0.022, x1 - 0.16, -0.27, hi + 0.03, "strip")


def vessels(z, m, h1, h2, h3):
    """White pot, a bowl on books, a vase with dried flowers, on three shelves."""
    z.at(m, -0.65, h1)
    z.turned(0, 0, [(0.14, 0), (0.27, 0.12), (0.3, 0.28), (0.24, 0.45), (0.13, 0.52), (0.12, 0.56)], "ceramic", 32)
    z.at()
    z.box(m - 0.42, -0.95, h2, m + 0.42, -0.35, h2 + 0.08, "bk3")
    z.box(m - 0.38, -0.92, h2 + 0.08, m + 0.36, -0.38, h2 + 0.15, "matt")
    z.at(m, -0.65, h2 + 0.15)
    z.turned(0, 0, [(0.12, 0), (0.2, 0.04), (0.2, 0.3), (0.18, 0.3), (0.17, 0.06)], "ceramic", 28)
    if h3:
        dried_flowers(z, m, -0.6, h3, 0.85)
    z.at()


def tall_shelf(z, back):
    """The one tall unit; ends at the wall step."""
    a, b, top = SHELF
    m = (a + b) / 2
    z.at()
    if OPEN:                                                   # blue back and one side up to the ceiling, three shelves
        z.box(b - 0.08, -1.40, 0, b, back, LOW, "oak")
        z.box(a, -0.09, 0, b - 0.08, back, LOW, "kblue")
        for h in (3.95, 5.1, 6.25):
            z.box(a - 0.02, -1.10, h, b - 0.08, -0.09, h + 0.07, "oak")
        vessels(z, m, 6.32, 5.17, 4.02)
        return
    deep = -1.2
    for x in (a, b - 0.08):
        z.box(x, deep, 0, x + 0.08, back, top, "oak")
    z.box(a + 0.08, -0.07, 0, b - 0.08, back, top - 0.08, "kblue")
    z.box(a + 0.08, deep, top - 0.08, b - 0.08, back, top, "oak")
    levels = (0.12, 3.5, 4.6, 5.65, 6.7, 7.8, top - 0.08)
    for h, up in zip(levels, levels[1:]):
        z.box(a + 0.08, deep + 0.02, h, b - 0.08, -0.07, h + 0.07, "oak")
        for x in (a + 0.08, b - 0.105):                                                             # upright light lines in the back corners
            z.box(x, -0.10, h + 0.07, x + 0.025, -0.07, up, "strip")
    ball(z, m, -0.62, 0.19 + 0.39, 0.39, "ball")
    for tilt in (0, 1):                                                                             # seams
        q = np.linspace(0, 2 * math.pi, 41)
        ring = [(m + 0.391 * math.cos(t), -0.62 + 0.391 * math.sin(t) * (0.6 if tilt else 0.94), 0.58 + 0.391 * math.sin(t) * (0.8 if tilt else 0.34)) for t in q]
        for u, w in zip(ring, ring[1:]):
            z.rod(u, w, 0.007, "black", 6)
    books(z, a + 0.14, -0.2, 3.57, 8, 5, 0.78)
    z.at(m + 0.36, -0.55, 3.57)
    z.turned(0, 0, [(0.1, 0), (0.15, 0.1), (0.15, 0.22), (0.07, 0.34), (0.06, 0.42)], "ceramic", 28)
    z.at()
    books(z, a + 0.3, -0.2, 6.77, 13, 7, 0.75)
    vessels(z, m, 7.87, 5.72, None)
    rocket(z, m, -0.55, 4.68, 0.95)


def sleeping(z):
    z.at()
    c = 6.9
    a, b = c - 4.9, c + 4.9
    z.box(a, -W, 0.33, b, -W + 0.05, 4.9, "oak")                                                   # low walnut panel behind the bed
    z.box(a, -W, 4.9, b, -W + 0.09, 4.97, "black")
    for x in np.linspace(a, b, 8)[1:-1]:
        z.box(x - 0.008, -W + 0.045, 0.33, x + 0.008, -W + 0.056, 4.9, "black")
    z.remap["gold"] = "oak"
    bed(z, c - 3, -W + 0.12, c + 3, -W + 6.27, "N", "throw", "boucle", "fabb")
    z.remap["gold"] = "black"
    for x in (c - 4.05, c + 4.05):
        side_table(z, 1, x - 0.68, -W + 0.08, x + 0.68, -W + 1.55, "N", False)
        mushroom_lamp(z, 1, x, -W + 0.8, 1.71)
    rug(z, c - 4.4, -9.6, c + 4.4, -4.9, "k")
    for i, x in enumerate((c - 1.7, c + 1.7)):                                                       # a pair of small prints over the bed
        z.at(x, -W + 0.02, 0, "N")
        picture(z, 1.7, 2.2, f"space{i + 1}", 6.7, "black")
    z.at()


def wardrobe(z):
    """As the carcass on site: six doors, lofts over them. Three designs, see the top of this file."""
    z.at()
    top, loft, lo = LOW - 0.10, 7.62, 0.30
    n, y0, y1 = 6, -OUT - 0.02, WY
    s = (y0 - y1) / n
    niche = 1 if DOORS == 3 else None
    skin = "wwhite" if DOORS == 2 else "oak"
    for i in range(n):
        if i != niche:
            z.box(WX + 0.08, y1 + i * s, 0.28, BACK, y1 + (i + 1) * s, top, "stone")
    z.box(WX + 0.16, y1 + 0.04, 0, BACK, y0, 0.28, "stone")
    for i in range(1, n):
        if niche is None or i not in (niche, niche + 1):
            z.box(WX + 0.074, y1 + i * s - 0.02, 0.29, WX + 0.084, y1 + i * s + 0.02, top - 0.02, "black")      # dark joint behind the doors
    z.box(WX + 0.1, y1, top, BACK, y0, LOW, "ceil")
    z.box(WX - 0.005, y1 - 0.07, 0, BACK, y1, top, skin)                                             # finished end panel, seen from the entry

    def door(i, a, b, key, width=1):
        z.box(WX, y1 + i * s + 0.010, a + 0.012, WX + 0.08, y1 + (i + width) * s - 0.010, b - 0.012, key)

    def bar(y, a, b, key="black", w=0.045):
        z.box(WX - 0.10, y - w / 2, a, WX - 0.06, y + w / 2, b, key)
        for h in (a + 0.12, b - 0.16):
            z.box(WX - 0.07, y - w / 2, h, WX + 0.01, y + w / 2, h + 0.04, key)
    if DOORS == 1:
        for i in (0, 1, 4, 5):
            door(i, lo - 0.02, loft, "kblue")
            door(i, loft, top, "kblue")
        for i in (1, 5):
            for u in (-0.085, 0.085):
                bar(y1 + i * s + u, 2.55, 4.75)
        rng = np.random.default_rng(4)
        for i in (2, 3):                                                                            # walnut pair, slats of mixed width
            u, end = y1 + i * s + 0.012, y1 + (i + 1) * s - 0.012
            z.box(WX + 0.03, u, lo, WX + 0.08, end, top - 0.01, "oak")
            while u < end - 0.02:
                w = min(rng.choice((0.075, 0.12, 0.17)), end - u)
                for a, b in ((lo, loft - 0.012), (loft + 0.012, top - 0.01)):
                    z.box(WX - 0.012, u, a, WX + 0.04, u + w, b, "oak")
                u += w + 0.022
    elif DOORS == 2:
        R, crown = 0.90, 7.20
        for p in range(3):
            a, b = y1 + 2 * p * s + 0.010, y1 + 2 * (p + 1) * s - 0.010
            c = (a + b) / 2
            door(2 * p, loft, top, "wwhite")
            door(2 * p + 1, loft, top, "wwhite")
            spring, hi = crown - R, loft - 0.012
            z.box(WX, a, lo, WX + 0.07, c - R, hi, "wwhite")
            z.box(WX, c + R, lo, WX + 0.07, b, hi, "wwhite")
            t = np.linspace(math.pi, 0, 49)
            pts = [(c + R * math.cos(q), spring + R * math.sin(q)) for q in t]
            for (u0, h0), (u1, h1) in zip(pts, pts[1:]):
                z.add([(x, u, h) for x in (WX, WX + 0.07) for u, h in ((u0, h0), (u1, h1), (u1, hi), (u0, hi))], [(0, 3, 2, 1), (0, 1, 5, 4)], "wwhite")
            m = 16
            w = 2 * R / m
            for k in range(m):                                                                      # reeded blue in the arch
                u0, u1 = c - R + k * w + 0.006, c - R + (k + 1) * w - 0.006
                h0, h1 = (spring + math.sqrt(max(0, R * R - (u - c) ** 2)) + 0.03 for u in (u0, u1))
                z.add([(x, u, h) for x in (WX + 0.030, WX + 0.075) for u, h in ((u0, lo), (u1, lo), (u1, h1), (u0, h0))], [(0, 3, 2, 1), (0, 4, 7, 3), (1, 2, 6, 5)], "kblue")
            z.box(WX - 0.001, c - 0.006, crown, WX + 0.02, c + 0.006, hi, "black")
            for u in (-0.05, 0.05):
                z.box(WX - 0.07, c + u - 0.038, lo + 0.02, WX + 0.04, c + u + 0.038, 3.35, "bronze")
    else:
        band = (2.62, 3.02)
        for i in range(n):
            if i == niche:
                continue
            for a, b in ((lo - 0.02, band[0]), (band[1], loft), (loft, top)):
                door(i, a, b, "oak")
                u0, u1, h0, h1, f = y1 + i * s + 0.012, y1 + (i + 1) * s - 0.012, a + 0.014, b - 0.014, 0.11
                for q in ((u0, h0, u0 + f, h1), (u1 - f, h0, u1, h1), (u0 + f, h0, u1 - f, h0 + f), (u0 + f, h1 - f, u1 - f, h1)):
                    z.box(WX - 0.030, q[0], q[1], WX + 0.01, q[2], q[3], "oak")
            door(i, *band, "kblue")
        a, b = y1 + niche * s, y1 + (niche + 1) * s
        z.box(WX + 1.15, a, lo, WX + 1.2, b, top, "kblue")
        for u in (a, b - 0.06):
            z.box(WX - 0.05, u, lo - 0.02, WX + 1.15, u + 0.06, top, "kblue")
        m = (a + b) / 2
        for h in (lo - 0.02, 2.62, 4.35, 6.0, loft, top - 0.06):
            z.box(WX - 0.045, a, h, WX + 1.15, b, h + 0.06, "kblue")
        for h, up in ((0.34, 2.62), (2.68, 4.35), (4.41, 6.0), (6.06, loft)):
            z.box(WX + 1.11, a + 0.06, h, WX + 1.15, a + 0.085, up, "strip")
        dried_flowers(z, WX + 0.45, m, 6.06, 1.0)
        rocket(z, WX + 0.45, m, 4.42, 1.05)
        ball(z, WX + 0.5, m, 0.34 + 0.39, 0.39, "ball")
        z.at()
        for k in range(5):
            z.box(WX + 0.25 + 0.01 * k, m - 0.38 + k * 0.13, 2.68, WX + 0.85, m - 0.265 + k * 0.13, 3.42 + 0.05 * (k % 3), ("bk1", "linen", "bk2", "bk5", "linen")[k])


def fan(z):
    """Slim three-blade fan at the point left in the ceiling."""
    x, y, h = 6.2, -6.1, HIGH - 1.15
    z.at(x, y, 0)
    z.turned(0, 0, [(0.001, HIGH - 0.02), (0.2, HIGH - 0.02), (0.2, HIGH - 0.12), (0.05, HIGH - 0.2), (0.035, HIGH - 0.2), (0.035, h + 0.2), (0.16, h + 0.16), (0.3, h + 0.08), (0.32, h - 0.03), (0.2, h - 0.12), (0.001, h - 0.13)], "black", 40, caps=False)
    for k in range(3):
        t = 0.5 + k * 2 * math.pi / 3
        c, s = math.cos(t), math.sin(t)
        r = np.linspace(0.26, 2.15, 14)
        wd = 0.13 + 0.13 * np.sin(np.clip((r - 0.26) / 1.89, 0, 1) * math.pi * 0.62)
        v = []
        for lift in (0.0, 0.03):
            for q in (-1, 1):
                v += [(a * c - q * w * s, a * s + q * w * c, h + 0.0 + lift + 0.045 * q) for a, w in zip(r, wd)]
        m = len(r)
        f = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)] + [(2 * m + i, 3 * m + i, 3 * m + i + 1, 2 * m + i + 1) for i in range(m - 1)]
        f += [(i, 2 * m + i, 2 * m + i + 1, i + 1) for i in range(m - 1)] + [(m + i, m + i + 1, 3 * m + i + 1, 3 * m + i) for i in range(m - 1)]
        f += [(m - 1, 3 * m - 1, 4 * m - 1, 2 * m - 1)]
        z.add(v, f, "oak", False)
    z.at()


def lights(sc, view):
    warm, day = (1, 0.80, 0.58), (0.93, 0.965, 1.0)
    lamp(sc, "AREA", (-0.75, (BALC[0] + BALC[1]) / 2, 4.2), 210, day, 1.85, 2.0, (1, 0, -0.10))
    for x, aim in ((B0 + 0.15, 1), (B1 - 0.15, -1)):
        lamp(sc, "AREA", (x, -W / 2, LOW + 0.2), 15, warm, 0.05, 3.8, (0.6 * aim, 0, 1))
    for x, ys, top in ((2.8, (-0.95, -6.4, -11.65), HIGH), (9.8, (-1.3, -6.4, -11.65), HIGH), (13.0, (-1.5, -6.55, -11.45), LOW)):
        for y in ys:
            lamp(sc, "SPOT", (x, y, top - 0.05), 15, (1, 0.82, 0.62), 0.03, aim=(0, 0, -1), spot=85, blend=0.9)
    for x in (LEFT[1] - 0.42 - 0.85, RIGHT[0] + 0.42 + 0.85):
        lamp(sc, "SPOT", (x, -0.7, DESK + 1.78), 7, warm, 0.03, aim=(0, 0, -1), spot=120, blend=0.8)
    for p in ((7.25, -0.75, 3.0), (2.85, -W + 0.8, 2.65), (10.95, -W + 0.8, 2.65)):
        lamp(sc, "POINT", p, 5, warm, 0.10)
    for h in () if OPEN else (3.5, 4.6, 5.65, 6.7, 7.8):
        lamp(sc, "AREA", ((SHELF[0] + SHELF[1]) / 2, -0.2, h - 0.03), 1.1, warm, 0.34, 0.02, (0, -0.4, -1))
    lamp(sc, "AREA", (6.5, -0.29, 7.11), 4, warm, 1.0, 0.02, (0, 0.35, -1))                             # over the study board
    lamp(sc, "AREA", (7.0, -6.5, HIGH - 0.1), 5, (1, 0.93, 0.85), 2.3, 3.2, (0, 0, -1))
    if view == 1:
        lamp(sc, "AREA", (14.8, -14.6, 7.5), 10, (1, 0.92, 0.82), 0.7, 0.7, (0, 1, -0.4))
    w = bpy.data.worlds.new("House")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 0.95, 0.88, 1), 0.05


if __name__ == "__main__":
    out, width, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    view = int(sys.argv[sys.argv.index("--view") + 1]) if "--view" in sys.argv else 1
    posters()
    sc = start("Children's room", LOOKS)
    add_bevels()
    tint("oak", (1.80, 2.45, 2.95))                                                              # the browner walnut of the reference pictures
    tint("rugk", (0.80, 0.79, 0.77), 0.35)
    z = Zone("Children's room")
    z.turned = rounded(z.turned)
    z.remap = {"gold": "black", "veneer": "oak", "calacatta": "white"}
    shell(z, view)
    curtains(z, view)
    study(z, view)
    sleeping(z)
    wardrobe(z)
    fan(z)
    z.top.remap = dict(z.remap)
    finish(sc, [z])
    lights(sc, view)
    pos, yaw, pitch, roll, f = CAMS[view]
    c, s, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    fw, r = np.array([-s * cp, c * cp, sp]), np.array([c, s, 0])
    match_camera(sc, (pos, (r, -np.cross(r, fw), fw), f), width, round(width * 0.75))
    if "--save" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--save") + 1], compress=True)
    if samples >= 24:
        q = sc.cycles
        q.denoising_input_passes, q.denoising_prefilter, q.denoising_quality = "RGB_ALBEDO_NORMAL", "ACCURATE", "HIGH"
    if "--crop" in sys.argv:
        k = sys.argv.index("--crop")
        r = sc.render
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = (float(v) for v in sys.argv[k + 1:k + 5])
    sc.view_settings.use_white_balance, sc.view_settings.white_balance_temperature = True, 5900
    render(sc, out, samples, -0.25 if view == 3 else -0.05)
