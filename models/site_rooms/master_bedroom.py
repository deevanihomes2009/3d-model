"""Master bedroom, first floor front, finished over site photo 1.
python master_bedroom.py PHOTO VIEW.png OUT.png WIDTH SAMPLES      (VIEW.png: the photo prepared by view_outside.py)
What is already built is kept: ceiling panel with its two curved light troughs, light points, black granite frames and skirting,
window recess with its step, bedside switch boxes, opening to the dressing room, TV point on the right wall."""
import sys

import numpy as np
from site_room import CUT, FT, add_bevels, bp, bpy, finish, lamp, lux, match_camera, outside, render, start
from luxury import Zone, bed, picture, pillow, place, puff, rug  # noqa: F401

W, TOP = 12.625, 9.81                         # room width and ceiling
PL, PR, RR = 5.43, 6.34, 12.32                # pier, then the balcony opening
HD, REC, STEP = 7.63, 1.45, 0.22              # opening height, window recess, its step
WB, WT = 1.76, 7.58                           # window sill and head
BED = -6.34                                   # midway between the two switch boxes
BACK = -17.0
POSE = ((11.78, -18.41, 5.39), None, 911.6)

LOOKS = {
    "wall": ((0.79, 0.745, 0.67), 0.75), "stone": ((1, 1, 1), 0.16, 0, "marquina", 1.8, None, dict(coat=0.3)),
    "alu": ((0.018, 0.017, 0.016), 0.35, 0.7), "pane": ((0.9, 0.95, 0.94), 0.0, 0, None, 1, None, dict(alpha=0.07)),
    "strip": ((1.0, 0.70, 0.40), 1, 0, None, 1, None, dict(glow=9)), "cove": ((0.90, 0.88, 0.84), 0.9),
    "panelf": ((1, 1, 1), 0.85, 0, "linen_ivory", 0.27, "linen_n", dict(sheen=0.3)),
    "curtain": ((1, 1, 1), 0.85, 0, "linen_taupe", 0.27, "linen_n", dict(sheen=0.3)),
    "net": ((0.95, 0.94, 0.91), 0.9, 0, None, 1, None, dict(alpha=0.38)),
}


def shell(z):
    z.at()
    t = z.top
    t.at()

    def wall(x0, y0, z0, x1, y1, z1, key="wall"):
        if z0 < CUT:
            z.box(x0, y0, z0, x1, y1, min(z1, CUT), key)
        if z1 > CUT:
            t.box(x0, y0, max(z0, CUT), x1, y1, z1, key)
    hi = 10.6
    z.box(-6, -24, -0.3, W + 4, 0.5, 0, "floor")
    # left wall with the opening to the dressing room
    wall(-0.4, -11.56, 0, 0, REC + 0.4, hi)
    wall(-0.4, -14.45, 7.5, 0, -11.56, hi)
    wall(-0.4, -20, 0, 0, -14.45, hi)
    wall(W, -20, 0, W + 0.4, 0.4, hi)
    # window recess, pier, balcony opening
    wall(0, REC, STEP, PL, REC + 0.4, WB)
    wall(0, REC, WT, PL, REC + 0.4, hi)
    wall(0, REC - 0.35, 9.35, PL, REC, hi)
    z.box(0, 0, 0, PL, REC, STEP, "wall")
    wall(PL, 0, 0, PR, REC + 0.4, hi)
    wall(PR, 0, HD, RR, 0.4, hi)
    wall(RR, 0, 0, W, 0.4, hi)
    # black granite skirting, 3"
    for q in ((0, -11.56, 0.03, 0), (0, -0.03, PL, 0), (PL, -0.03, PR, 0), (W - 0.03, -20, W, 0), (RR, -0.03, W, 0)):
        z.box(q[0], q[1], 0, q[2], q[3], 0.25 if q[1] != -0.03 or q[0] else STEP, "stone")
    # granite frames
    f = 0.19
    for x0, x1, y0, y1, lo, up in ((PR, RR, -0.03, 0.42, 0, HD), (0.02, PL, REC - 0.03, REC + 0.4, WB, WT)):
        wall(x0, y0, lo, x0 + f, y1, up, "stone")
        wall(x1 - f, y0, lo, x1, y1, up, "stone")
        wall(x0, y0, up - f, x1, y1, up, "stone")
        if lo:
            wall(x0, y0 - 0.06, lo, x1, y1, lo + 0.13, "stone")
    z.box(PR + f, -0.02, 0, RR - f, 0.42, 0.02, "stone")
    # slim black sliding frames and glass
    for x0, x1, y, lo, up, n, open_ in ((PR + f, RR - f, 0.26, 0.02, HD - f, 2, ()), (0.02 + f, PL - f, REC + 0.2, WB + 0.13, WT - f, 2, ())):
        s = (x1 - x0) / n
        for i in range(n):
            a, c, d = x0 + i * s - (0.05 if i else 0), x0 + (i + 1) * s, 0.09 * (i % 2)
            for q in ((a, a + 0.12, lo, up), (c - 0.12, c, lo, up), (a, c, lo, lo + 0.14), (a, c, up - 0.12, up)):
                wall(q[0], y + d - 0.04, q[2], q[1], y + d + 0.04, q[3], "alu")
            if i not in open_:
                wall(a + 0.12, y + d - 0.005, lo + 0.14, c - 0.12, y + d + 0.005, up - 0.12, "pane")
    z.box(PR + f + (RR - PR) / 2 - 0.42, 0.18, 3.0, PR + f + (RR - PR) / 2 - 0.37, 0.3, 4.1, "gold")


def ceiling(z):
    """Flat panel with two vaulted light troughs, and a third slot along the TV wall."""
    t = z.top
    t.at()
    far, near = REC - 0.45, -20
    ends = (-0.55, -15.6)
    troughs = ((2.2, 3.1), (8.55, 9.45))
    slot = (11.6, 12.2)
    cuts = [0, *troughs[0], *troughs[1], slot[0]]
    for a, c in zip(cuts[::2], cuts[1::2]):
        t.box(a, near, TOP, c, 0, TOP + 0.12, "ceil")
    t.box(0, 0, TOP, PL, far, TOP + 0.12, "ceil")
    for a, c in troughs:
        for y0, y1 in ((ends[0], 0), (near, ends[1])):
            t.box(a, y0, TOP, c, y1, TOP + 0.12, "ceil")
        n, r, h = 14, (c - a) / 2, 0.42
        arc = [((a + c) / 2 - r * np.cos(np.pi * i / n), TOP + 0.12 + h * np.sin(np.pi * i / n)) for i in range(n + 1)]
        v = [(x, y, k) for y in (ends[1], ends[0]) for x, k in arc]
        t.add(v, [(i, n + 1 + i, n + 2 + i, i + 1) for i in range(n)], "cove", True)
        for j in (0, n + 1):
            t.add(v[j:j + n + 1], [tuple(range(n + 1))], "cove")
        for x in (a + 0.02, c - 0.05):
            t.box(x, ends[1] + 0.05, TOP + 0.1, x + 0.03, ends[0] - 0.05, TOP + 0.125, "strip")
    t.box(slot[0], near, TOP + 0.45, slot[1], 0, TOP + 0.5, "cove")
    t.box(slot[0] - 0.02, near, TOP + 0.12, slot[0], 0, TOP + 0.5, "ceil")
    t.box(slot[0] + 0.01, near, TOP + 0.1, slot[0] + 0.05, -0.1, TOP + 0.14, "strip")
    t.box(slot[1], near, TOP - 0.05, W, 0, TOP + 0.5, "ceil")
    # round downlights and the square / slim fittings, where the holes are cut
    for x, y in ((1.1, -1.5), (4.0, -1.58), (7.66, -1.79), (10.54, -1.81), (4.0, -13.2), (7.66, -13.2)):
        t.turned(x, y, [(0.10, TOP - 0.012), (0.145, TOP - 0.012), (0.145, TOP), (0.10, TOP)], "gold", 24, caps=False)
        t.turned(x, y, [(0.001, TOP - 0.003), (0.10, TOP - 0.003)], "spot", 20, caps=False)
        lamp(z.sc, "SPOT", (x, y, TOP - 0.06), 26, size=0.03, spot=64)
    for x, y in ((1.2, -6.03), (1.2, -10.33), (10.6, -6.16), (10.6, -10.12)):
        t.box(x - 0.09, y - 0.24, TOP - 0.012, x + 0.09, y + 0.24, TOP, "alu")
        for d in (-0.11, 0.11):
            t.turned(x, y + d, [(0.001, TOP - 0.015), (0.062, TOP - 0.015)], "spot", 16, caps=False)
        lamp(z.sc, "SPOT", (x, y, TOP - 0.06), 32, size=0.03, spot=58, aim=(-0.22 if x < 5 else 0.22, 0, -1))


def bed_side(z):
    """Walnut and ivory wall, bed, two tables, exactly between the switch boxes."""
    lo, hi = -11.3, -0.75
    m0, m1 = BED - 3.75, BED + 3.75
    b = z
    t = z.top

    def tall(x0, y0, z0, x1, y1, z1, key):
        for q, a, c in ((b, z0, min(z1, CUT)), (t, max(z0, CUT), z1)):
            if c > a:
                q.at().box(x0, y0, a, x1, y1, c, key)
    # reeded walnut left and right
    b.at(0.0, 0, 0, "E")                     # local x runs along +y, local -y points into the room
    for a, c in ((lo, m0), (m1, hi)):
        b.at()
        tall(0, a, 0.25, 0.09, c, TOP, "veneer")
        b.at(0.09, 0, 0, "E")
        lux.flutes(b, a, c, 0, 0.25, TOP, "veneer", 0.17, 0.07)
    b.at()
    for y in (lo, m0, m1, hi):
        tall(0, y - 0.025, 0.25, 0.2, y + 0.025, TOP, "gold")
    # soft ivory panels in the middle, light behind their edge
    tall(0, m0, 0.25, 0.04, m1, TOP, "veneer")
    n, rows = 3, (4.55, 7.12, 9.6)
    s = (m1 - m0 - 0.3) / n
    for i in range(n):
        for j in range(2):
            q = b if rows[j + 1] <= CUT + 0.2 else t
            q.at()
            puff(q, 0.03, m0 + 0.15 + i * s + 0.012, rows[j] + 0.012, 0.23, m0 + 0.15 + (i + 1) * s - 0.012, rows[j + 1] - 0.012, "panelf", 22, 10)
        if i:
            tall(0.03, m0 + 0.15 + i * s - 0.011, 4.5, 0.2, m0 + 0.15 + i * s + 0.011, 9.6, "gold")
    tall(0.03, m0 + 0.1, 7.109, 0.2, m1 - 0.1, 7.131, "gold")
    for y in (m0 + 0.06, m1 - 0.09):
        tall(0.05, y, 0.3, 0.08, y + 0.03, 9.7, "strip")
    b.at()
    bed(b, 0.22, BED - 3.05, 7.25, BED + 3.05, "E", "v_teal", "ivoryf")
    b.at()
    for y in (-10.43, -2.24):
        lux.side_table(b, 1, 0.12, y - 0.78, 1.55, y + 0.78, "E", light=False)
        lux.lamp(b, 1, 0.78, y, 1.71, 1.0)
        lamp(z.sc, "POINT", (0.78, y, 2.95), 13, (1, 0.72, 0.45), 0.05)
        b.at()
        b.soft(0.2, y - 0.38 if y < -5 else y + 0.12, 2.68 - 0.95 + 0.0, 0.0, y - 0.3, 1.74, "black", 0.01, 1) if False else None
        k = y + (1.02 if y < BED else -1.02)
        b.box(0.17, k - 0.17, 2.25, 0.2, k + 0.17, 2.5, "alu") if abs(k - BED) > 3.75 else None
    place(b, 1, "decor.vase-ceramic", 1.15, -2.72, 1.71, 40, 0.62)
    b.at()
    b.soft(0.95, -10.95, 1.71, 1.45, -10.55, 1.79, "v_rust", 0.02, 2)
    b.soft(0.98, -10.92, 1.79, 1.42, -10.58, 1.86, "linen", 0.02, 2)


def window_seat(z):
    b = z.at()
    b.box(0.03, 0.02, STEP, PL - 0.02, REC - 0.02, 1.28, "veneer")
    for i in range(3):
        a, c = 0.05 + i * (PL - 0.1) / 3, 0.05 + (i + 1) * (PL - 0.1) / 3
        b.box(a + 0.015, -0.03, STEP + 0.05, c - 0.015, 0.03, 1.2, "veneer")
        b.box((a + c) / 2 - 0.3, -0.055, 1.08, (a + c) / 2 + 0.3, -0.03, 1.11, "gold")
    b.box(0.03, -0.035, 1.21, PL - 0.02, REC, 1.28, "gold")
    puff(b, 0.04, -0.06, 1.27, PL - 0.03, REC - 0.02, 1.72, "ivoryf", 14, 14)
    for x, k, w, r in ((0.75, "v_teal", 1.35, 0.08), (1.75, "v_gold", 1.15, -0.1), (4.65, "v_teal", 1.3, -0.06)):
        pillow(b, x, REC - 0.42, 1.70 + w / 2, w, w, 0.5, k, 0.22, 0.0, r)
    # roman blind drawn up under the window head
    for i in range(4):
        puff(z.top, 0.16, REC - 0.20 - 0.025 * i, 7.28 - 0.06 * i, PL - 0.14, REC - 0.10, 7.62 - 0.02 * i, "curtain", 5, 10)


def cloth(z, u0, u1, y, amp, wave, key, lo=0.04, hi=TOP, seed=0):
    r = np.random.default_rng(seed)
    m = int((u1 - u0) / wave * 14)
    us = np.linspace(0, 1, m)
    ph = np.cumsum(1 + 0.35 * np.sin(us * 17 + r.uniform(0, 6)))
    ph = ph / ph[-1] * 2 * np.pi * (u1 - u0) / wave
    lev = np.linspace(lo, hi, 9)
    for q, a, c in ((z, 0, 5), (z.top, 5, 9)):
        q.at()
        v = []
        for k in range(a, c + (1 if c < 9 else 0)):
            h = lev[k]
            e = 0.85 + 0.25 * (1 - (h - lo) / (hi - lo))
            v += [(u0 + (u1 - u0) * s + 0.02 * np.sin(h * 0.9 + s * 9), y + amp * e * np.sin(p + 0.12 * np.sin(h * 0.6)), h) for s, p in zip(us, ph)]
        rows = len(v) // m
        q.add(v, [(k * m + i, k * m + i + 1, (k + 1) * m + i + 1, (k + 1) * m + i) for k in range(rows - 1) for i in range(m - 1)], key, True)


def curtains(z):
    cloth(z, PR - 0.62, PR + 0.72, -0.34, 0.13, 0.27, "curtain", seed=1)
    cloth(z, 11.12, W - 0.06, -0.34, 0.13, 0.27, "curtain", seed=2)
    cloth(z, PR + 0.35, PR + 1.75, -0.14, 0.05, 0.22, "net", seed=3)
    z.top.at().box(PR - 0.75, -0.40, TOP - 0.05, W, -0.28, TOP, "alu")


def tv_side(z):
    b, t = z, z.top
    lo, hi = -11.2, -1.5
    for q, a, c in ((b, 0.25, CUT), (t, CUT, TOP)):
        q.at().box(W - 0.07, lo, a, W, hi, c, "calacatta")
        for y in (lo, -9.6, -3.1, hi):
            q.box(W - 0.09, y - 0.02, a, W, y + 0.02, c, "gold")
    b.at()
    b.soft(W - 0.2, -9.05, 2.75, W - 0.09, -3.65, 5.75, "screen", 0.02, 2)
    b.soft(W - 1.12, -10.6, 0.75, W - 0.08, -2.1, 1.42, "veneer", 0.03, 2)
    b.soft(W - 1.16, -10.64, 1.42, W - 0.07, -2.06, 1.5, "calacatta", 0.02, 2)
    b.box(W - 0.9, -10.4, 0.70, W - 0.86, -2.3, 0.74, "strip")
    for i in range(1, 5):
        b.box(W - 1.128, -10.6 + i * 1.7 - 0.01, 0.78, W - 1.11, -10.6 + i * 1.7 + 0.01, 1.4, "gold")
    place(b, 1, "plant.table", W - 0.6, -2.75, 1.5, 30, 0.95)


def dressing(z):
    """What shows through the opening: walnut wardrobes, lit shelves."""
    b = z.at()
    b.box(-6, -20, 0.0, -5.6, -9, 9.5, "wall")
    b.box(-6, -9.4, 0, -0.4, -9, 9.5, "wall")
    b.box(-6, -20, 8.6, -0.4, -9, 8.7, "ceil")
    b.box(-6, -20, 0, -0.4, -19.6, 9.5, "wall")
    for i in range(5):
        y = -17.6 + i * 1.64
        b.box(-5.6, y, 0.1, -3.7, y + 1.62, 8.6, "veneer")
        b.box(-3.7, y + 0.012, 0.2, -3.62, y + 1.608, 8.5, "veneer")
        b.box(-3.62, y + 1.45, 0.2, -3.585, y + 1.49, 8.5, "gold")
    # opening lined in walnut
    for q in ((-0.42, -11.62, 0, 0.05, -11.45, 7.5), (-0.42, -14.56, 0, 0.05, -14.39, 7.5), (-0.42, -14.56, 7.42, 0.05, -11.45, 7.6)):
        b.box(*q, "veneer")
    lamp(z.sc, "AREA", (-2, -13, 8.4), 25, size=0.8, aim=(0, 0, -1))


def middle(z):
    b = z
    rug(b, 3.6, -11.2, 10.2, -1.6, 1)
    # two-ring pendant on the hook already in the ceiling
    x, y = 5.76, -7.7
    t = z.top
    lux.ring_light(t, x, y, 8.55, 0.72, 0.13)
    lux.ring_light(t, x, y, 7.75, 1.2, 0.13)
    t.at()
    t.turned(x, y, [(0.26, TOP - 0.1), (0.26, TOP)], "gold", 28)
    for r, k in ((0.76, 8.67), (1.25, 7.87)):
        for a in (0.4, 2.5, 4.6):
            t.rod((x + r * np.cos(a), y + r * np.sin(a), k), (x + 0.12 * np.cos(a), y + 0.12 * np.sin(a), TOP - 0.08), 0.007, "gold", 6)
    for r, k in ((0.72, 8.5), (1.2, 7.7)):
        lamp(z.sc, "POINT", (x, y, k), 26, (1, 0.80, 0.58), 0.25)
    lux.sofa(b, 2.9, BACK + 0.1, 7.6, BACK + 2.4, "N", 2, "taupef", "v_teal", "v_gold")


def lights(sc):
    day = (0.86, 0.94, 1.0)
    lamp(sc, "AREA", ((PR + RR) / 2, 1.0, 4.0), 430, day, 1.7, 2.2, (0, -1, -0.18))
    lamp(sc, "AREA", (PL / 2, REC + 1.0, 4.7), 230, day, 1.45, 1.6, (0, -1, -0.18))
    for x in (2.65, 9.0):                                                  # trough glow, helped along
        lamp(sc, "AREA", (x, -8.0, TOP + 0.13), 34, (1, 0.72, 0.45), 0.16, 4.4, (0, 0, 1))
    lamp(sc, "AREA", (11.9, -8.0, TOP + 0.3), 16, (1, 0.72, 0.45), 0.12, 4.6, (0, 0, -1))
    lamp(sc, "AREA", (7, -15.5, 9.3), 60, (1, 0.9, 0.78), 2.2, 1.2, (0, 0.35, -1))  # the rest of the house behind the camera
    w = bpy.data.worlds.new("Day")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.9, 0.95, 1.0, 1), 0.35


if __name__ == "__main__":
    pose, view, out, width, samples = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    from scipy.spatial.transform import Rotation
    x = np.load(pose)                                                     # from solve_camera.py
    sc = start("Master bedroom", LOOKS)
    add_bevels()
    z = Zone("Room")
    z.sc = z.top.sc = sc
    for part in (shell, ceiling, bed_side, window_seat, curtains, tv_side, dressing, middle):
        part(z)
    finish(sc, [z])
    cam = match_camera(sc, (x[:3], Rotation.from_rotvec(x[3:6]).as_matrix(), x[6] * 1000), width, round(width * 0.75))
    e = 7.0                                                              # balcony: floor, parapet, then the street far beyond
    outside(sc, cam, view, [((-4, 0.45, -0.05), (17, 0.45, -0.05), (17, e, -0.05), (-4, e, -0.05)), ((-4, e, -0.05), (17, e, -0.05), (17, e, 1.1), (-4, e, 1.1)),
                            ((-60, 40, -30), (70, 40, -30), (70, 40, 50), (-60, 40, 50))], 1.55)
    lights(sc)
    if "--save" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--save") + 1], compress=True)
    render(sc, out, samples, 0.15)
