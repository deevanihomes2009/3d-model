"""Children's room for two, first floor, finished over the site photos.
python childrens_room.py OUT.png WIDTH SAMPLES [--view 1|2|3|4] [--open] [--crop L B R T] [--save FILE.blend]
--open: the end shelf as a panel with three open shelves in richer oak; without it, the full-height shelf drawn on the site photo.
View 1: from the entry door (the marked photo); 2: just inside, towards the balcony; 3: from the balcony, towards the wardrobe; 4: the study wall straight on.
Feet: x along the study wall from the balcony, y = 0 on its face (the room is at y < 0), z up. Sizes and cameras were solved from the photos.
Kept as built: raised centre ceiling with its two coves, light points, wall step, black skirting and balcony frame, door places, six-door wardrobe with lofts."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from site_room import CUT, FT, add_bevels, bp, bpy, finish, lamp, lux, match_camera, render, start  # noqa: F401
from luxury import Zone, bed, mushroom_lamp, picture, puff, rug, side_table, study_chair, dried_flowers, place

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
CAMS = {                                       # position, yaw, pitch, roll, focal length in pixels of a 1280 wide photo
    1: ((14.75, -13.15, 5.1), 0.545, -0.010, 0.0, 800), 2: ((14.87, -13.09, 5.471), 0.784, -0.039, 0.0, 850),
    3: ((0.75, -4.6, 5.2), -1.60, -0.085, 0.0, 640), 4: ((6.4, -11.9, 5.0), 0.0, -0.035, 0.0, 760)}
MADE = os.path.join(os.environ.get("TMPDIR", "/tmp"), "childrens_room_maps")
OLIVE, CLAY, SAND, INK, PAPER = (112, 110, 82), (178, 122, 92), (214, 190, 158), (38, 42, 48), (238, 232, 221)

LOOKS = {
    "kolive": ((0.170, 0.160, 0.098), 0.45), "fabo": ((0.150, 0.143, 0.085), 0.90, 0, None, 1, "linen_n", dict(sheen=0.2)), "fabc": ((0.330, 0.175, 0.105), 0.90, 0, None, 1, "linen_n", dict(sheen=0.2)),
    "sand": ((0.500, 0.415, 0.315), 0.45), "felt": ((0.355, 0.285, 0.215), 0.95, 0, None, 1, "linen_n", dict(sheen=0.3)), "peg": ((0.690, 0.640, 0.555), 0.5), "hole": ((0.05, 0.045, 0.04), 0.9),
    "plan": ((1, 1, 1), 0.25, 0, f"{MADE}/plan", 1), "note1": ((0.72, 0.66, 0.55), 0.8), "note2": ((0.42, 0.24, 0.15), 0.8), "note3": ((0.24, 0.24, 0.15), 0.8),
    "space1": ((1, 1, 1), 0.8, 0, f"{MADE}/space1", 1), "space2": ((1, 1, 1), 0.8, 0, f"{MADE}/space2", 1),
    "wall": ((0.66, 0.615, 0.545), 0.85), "ceil": ((0.76, 0.73, 0.68), 0.9), "stone": ((0.013, 0.012, 0.012), 0.18, 0, None, 1, None, dict(coat=0.3)),
    "alu": ((0.018, 0.017, 0.016), 0.35, 0.7), "pane": ((0.9, 0.95, 0.94), 0.0, 0, None, 1, None, dict(alpha=0.07)),
    "matt": ((0.66, 0.625, 0.565), 0.42), "strip": ((1.0, 0.76, 0.50), 1, 0, None, 1, None, dict(glow=11)),
    "sky": ((0.86, 0.93, 1.0), 1, 0, None, 1, None, dict(glow=1.7)), "terrace": ((0.42, 0.38, 0.33), 0.7), "leafy": ((0.10, 0.17, 0.05), 0.7),
    "bk1": ((0.30, 0.13, 0.07), 0.6), "bk2": ((0.20, 0.19, 0.12), 0.6), "bk3": ((0.62, 0.56, 0.46), 0.6), "bk4": ((0.05, 0.05, 0.05), 0.6), "bk5": ((0.42, 0.29, 0.16), 0.6),
}


def posters():
    """Prints of our own for the bed wall, calm planets and orbits in the colours of the room, and the weekly planner of the study board."""
    os.makedirs(MADE, exist_ok=True)
    rng = np.random.default_rng(6)
    k = 1600
    sets = (([(800, 700, 330, CLAY), (1150, 1120, 120, OLIVE)], (800, 700, (480, 560))),
            ([(800, 700, 330, OLIVE), (430, 1130, 110, CLAY)], (800, 700, (480, 560))))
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
        for x, c in ((230, OLIVE), (620, CLAY)):                                                      # a column for each boy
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
    # bathroom door, flush in oak with a slim black frame
    y0, y1, h = BATH
    for q in ((y0 - 0.12, y0, 0, h), (y1, y1 + 0.12, 0, h), (y1, y0, h - 0.12, h)):
        z.box(-0.56, q[0], q[2], 0.03, q[1], q[3], "alu")
    z.box(-0.12, y1 + 0.12, 0.03, -0.03, y0 - 0.12, h - 0.12, "oak")
    z.rod((0.10, y0 - 0.38, 2.9), (0.10, y0 - 0.38, 3.9), 0.03, "black", 12)
    # entry: oak lining; the leaf is shut when seen from inside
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


def study(z):
    z.at()
    back = -0.02
    # low cabinets hung under the picture: white fronts, oak top
    a, b = LOWCAB
    z.box(a, -1.38, 0.85, b, back, 1.94, "matt")
    z.box(a, -1.50, 1.94, b, back, 2.04, "oak")
    n = 4
    s = (b - a) / n
    for i in range(n):
        x = a + i * s
        z.box(x + 0.012, -1.46, 0.86, x + s - 0.012, -1.38, 1.92, "kolive")
        z.rod((x + s / 2 - 0.34, -1.53, 1.74), (x + s / 2 + 0.34, -1.53, 1.74), 0.02, "black", 8)
        for u in (-0.3, 0.3):
            z.rod((x + s / 2 + u, -1.53, 1.74), (x + s / 2 + u, -1.45, 1.74), 0.014, "black", 6)
    # two floating desks with drawers in a thick front
    for (a, b), side in ((LEFT, -1), (RIGHT, 1)):
        z.at()
        z.soft(a, -2.12, DESK, b, back, DESK + 0.47, "oak", 0.015, 2)
        for u in (a + (b - a) / 3, a + (b - a) * 2 / 3):
            z.box(u - 0.006, -2.125, DESK + 0.02, u + 0.006, -2.115, DESK + 0.45, "black")
        for i in range(3):                                                                          # olive drawer fronts let into the oak
            q = (b - a) / 3
            z.box(a + i * q + (0.09 if i == 0 else 0.02), -2.135, DESK + 0.06, a + (i + 1) * q - (0.09 if i == 2 else 0.02), -2.10, DESK + 0.385, "kolive")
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
        z.rod((-0.15 * -side, 0, 1.42), (side * 0.85, -0.1, 1.46), 0.018, "black", 10)
        z.turned(side * 0.85, -0.1, [(0.13, 1.34), (0.13, 1.56), (0.001, 1.56)], "black", 24, caps=False)
        z.turned(side * 0.85, -0.1, [(0.001, 1.345), (0.115, 1.345)], "spot", 20, caps=False)
        z.at()
        z.remap["beige"] = "fabo" if side < 0 else "fabc"                                           # a chair colour for each boy
        study_chair(z, m, -3.05 if side < 0 else -3.15, "N")
        del z.remap["beige"]
    # pencil cup and notebook
    z.at(LEFT[0] + 0.45, -0.7, DESK + 0.47)
    z.turned(0, 0, [(0.13, 0), (0.14, 0.38), (0.12, 0.38), (0.11, 0.05)], "ceramic", 24, caps=False)
    for i, k in enumerate(("bk1", "black", "bk5", "bk2")):
        z.rod((0.03 * i - 0.05, 0.02, 0.05), (0.09 * i - 0.14, 0.05 - 0.03 * i, 0.62 + 0.03 * i), 0.012, k, 6)
    # the study board and what stands on the cabinet
    study_board(z)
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
    n, k = 13, 21
    v, f = [], []
    for i in range(n):
        for j in range(k):
            cx, cz = x0 + 0.17 + i * (m - x0 - 0.27) / (n - 1), lo + 0.18 + j * (hi - lo - 0.36) / (k - 1)
            f.append(tuple(len(v) + t for t in range(10)))
            v += [(cx + 0.020 * math.cos(t), -0.0865, cz + 0.020 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)[:-1]]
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
    z.turned(0, 0, [(0.10, 0), (0.12, 0.22), (0.10, 0.22), (0.09, 0.04)], "fabc", 24, caps=False)
    place(z, 1, "plant.table", x0 + 0.52, -0.30, 5.795, 40, 0.42)
    z.at(x0 + 1.05, -0.29, 5.795)
    z.turned(0, 0, [(0.11, 0), (0.15, 0.10), (0.14, 0.22), (0.07, 0.30)], "ceramic", 26)
    for x, key, seed in ((x0 + 0.37, "kolive", 3), (x0 + 0.67, "ceramic", 5)):                          # pencil cups
        z.at(x, -0.28, 4.095)
        z.turned(0, 0, [(0.11, 0), (0.115, 0.32), (0.095, 0.32), (0.09, 0.03)], key, 24, caps=False)
        r = np.random.default_rng(seed)
        for c in ("fabc", "black", "oak", "kolive", "sand"):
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
    for x, h, w, t, key, turn in ((0.12, 6.22, 0.42, 0.56, "note1", 2), (0.64, 6.34, 0.50, 0.42, "note2", -3), (0.14, 5.45, 0.52, 0.56, "note3", -2), (0.78, 5.42, 0.38, 0.62, "note1", 3), (0.70, 5.95, 0.30, 0.28, "linen", 5)):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        q = [(m + 0.05 + x + u * c - e * s, h + u * s + e * c) for u, e in ((0, 0), (w, 0), (w, t), (0, t))]
        z.add([(u, y, e) for y in (-0.094, -0.087) for u, e in q], [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], key)
        u, e = m + 0.05 + x + w / 2 * c - (t - 0.05) * s, h + w / 2 * s + (t - 0.05) * c
        z.rod((u, -0.092, e), (u, -0.13, e), 0.022, "black", 12)
    # planner under glass, a ledge with two markers
    a, b, c, d = m + 0.05, x1 - 0.07, lo + 0.07, 5.20
    z.add([(a, -0.08, c), (b, -0.08, c), (b, -0.08, d), (a, -0.08, d)], [(0, 1, 2, 3)], "plan", uv=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    z.box(a + 0.2, -0.26, lo + 0.07, b - 0.2, -0.14, lo + 0.095, "oak")
    for i, k in enumerate(("fabc", "kolive")):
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
    dried_flowers(z, m, -0.6, h3, 0.85)
    z.at()


def tall_shelf(z, back):
    """The one tall unit; ends at the wall step."""
    a, b, top = SHELF
    m = (a + b) / 2
    z.at()
    if OPEN:                                                   # oak back and one side up to the ceiling, three shelves
        z.box(b - 0.08, -1.40, 0, b, back, LOW, "oak")
        z.box(a, -0.09, 0, b - 0.08, back, LOW, "kolive")
        for h in (3.95, 5.1, 6.25):
            z.box(a - 0.02, -1.10, h, b - 0.08, -0.09, h + 0.07, "oak")
        vessels(z, m, 6.32, 5.17, 4.02)
        return
    deep = -1.2
    for x in (a, b - 0.08):
        z.box(x, deep, 0, x + 0.08, back, top, "oak")
    z.box(a + 0.08, -0.07, 0, b - 0.08, back, top - 0.08, "kolive")
    z.box(a + 0.08, deep, top - 0.08, b - 0.08, back, top, "oak")
    for h in (0.12, 1.1, 3.5, 4.6, 5.65, 6.7, 7.8):
        z.box(a + 0.08, deep + 0.02, h, b - 0.08, -0.07, h + 0.07, "oak")
        z.box(a + 0.12, -0.13, h - 0.012, b - 0.12, -0.10, h, "strip") if h > 3 else None
    books(z, a + 0.14, -0.2, 0.19, 3, 8, 0.72)
    books(z, a + 0.14, -0.2, 1.17, 5, 8, 0.7)
    books(z, a + 0.14, -0.2, 3.57, 8, 5, 0.78)
    z.at(m + 0.36, -0.55, 3.57)
    z.turned(0, 0, [(0.1, 0), (0.15, 0.1), (0.15, 0.22), (0.07, 0.34), (0.06, 0.42)], "ceramic", 28)
    z.at()
    books(z, a + 0.3, -0.2, 6.77, 13, 7, 0.75)
    vessels(z, m, 7.87, 5.72, 4.67)


def sleeping(z):
    z.at()
    c = 6.9
    a, b = c - 4.9, c + 4.9
    z.box(a, -W, 0.33, b, -W + 0.05, 4.9, "oak")                                                   # low oak panel behind the bed
    z.box(a, -W, 4.9, b, -W + 0.09, 4.97, "black")
    for x in np.linspace(a, b, 8)[1:-1]:
        z.box(x - 0.008, -W + 0.045, 0.33, x + 0.008, -W + 0.056, 4.9, "black")
    z.remap["gold"] = "oak"
    bed(z, c - 3, -W + 0.12, c + 3, -W + 6.27, "N", "fabo", "beige", "fabc")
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
    """As the carcass on site: six doors, lofts over them; muted olive doors, warm white lofts, oak finger pulls between pairs."""
    z.at()
    top, loft = LOW - 0.10, 7.62
    n, y0, y1 = 6, -OUT - 0.02, WY
    s = (y0 - y1) / n
    z.box(WX + 0.08, y1, 0.28, BACK, y0, top, "matt")
    z.box(WX + 0.16, y1 + 0.04, 0, BACK, y0, 0.28, "stone")
    z.box(WX + 0.1, y1, top, BACK, y0, LOW, "ceil")
    z.box(WX - 0.005, y1 - 0.07, 0, BACK, y1, top, "matt")                                           # finished end panel, seen from the entry
    for i in range(n):
        a = y1 + i * s
        for lo, hi in ((0.30, loft - 0.012), (loft + 0.012, top - 0.01)):
            z.box(WX, a + 0.010, lo, WX + 0.08, a + s - 0.010, hi, "kolive" if lo < 1 else "matt")
        e = a + s - 0.075 if i % 2 == 0 else a + 0.035
        z.box(WX - 0.03, e, 0.30, WX + 0.01, e + 0.045, loft - 0.012, "oak")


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
    lamp(sc, "AREA", (-0.75, (BALC[0] + BALC[1]) / 2, 4.2), 150, day, 1.85, 2.0, (1, 0, -0.10))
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
    lamp(sc, "AREA", (7.0, -6.5, HIGH - 0.1), 16, (1, 0.93, 0.85), 2.3, 3.2, (0, 0, -1))
    if view == 1:
        lamp(sc, "AREA", (14.8, -14.6, 7.5), 10, (1, 0.92, 0.82), 0.7, 0.7, (0, 1, -0.4))
    w = bpy.data.worlds.new("House")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 0.95, 0.88, 1), 0.10


if __name__ == "__main__":
    out, width, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    view = int(sys.argv[sys.argv.index("--view") + 1]) if "--view" in sys.argv else 1
    posters()
    sc = start("Children's room", LOOKS)
    add_bevels()
    tint("oak", (0.80, 0.75, 0.68) if OPEN else (0.90, 1.0, 1.16))                              # richer oak, or a lighter, less orange one
    tint("rugk", (0.97, 0.98, 0.95), 0.55)
    z = Zone("Children's room")
    z.remap = {"gold": "black", "veneer": "oak", "calacatta": "white"}
    shell(z, view)
    curtains(z, view)
    study(z)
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
