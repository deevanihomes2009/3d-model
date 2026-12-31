"""First-floor living area: the sofa wall finished with raised arch mouldings, globe wall lights and one large picture.
python living_room.py OUT.png WIDTH SAMPLES [--garden | --tv | --corner 1..4] [--brown] [--plain] [--save FILE.blend]
Views: the sofa wall, the planters and dining table (--garden), the TV wall (--tv); --brown is the second colour scheme.

Sizes were read from the site photo and checked against the plan. X runs along the sofa wall from the children's-room corner,
Y towards that wall (0 = its face), Z up, all in feet. Kept as built: the long rounded ceiling tray and its inner ring, the
three hanging points, the black slot and downlight holes, the raised strip of ceiling along the sofa wall, black skirting.
Over the planters the slab is cut out (dashed on the plan): a shaft brings daylight down on to them. It starts at the
middle of the 2'-0" column that closes the sofa wall, after the mouldings end.
Kept from the plan: three 3-seat sofas round a centre table, a side table at each end, planters towards the dining side."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter
from site_room import FT, add_bevels, bpy, finish, lamp, lux, match_camera, render, start
from luxury import Zone, pillow, place, puff
from mathutils.geometry import tessellate_polygon

HC, HI = 9.79, 10.06                       # false ceiling; ceiling of the strip along the sofa wall
END, RET, GAP = 13.9, 0.52, 2.35           # end of the sofa wall, step back beyond it, width of that strip
LONG, DEEP = 27.0, 19.625
COL, OUT = (END - 2.0, END), 0.13           # RCC column closing the sofa wall, 2'-0" wide on the plan, and how far its finish stands out
CUT = (sum(COL) / 2, LONG)                  # cut-out in the slab, 3'-0" deep: as built it runs from the middle of that column to the bedroom wall (14'-4 1/2"; the plan draws 7'-7 1/2"), open to daylight above
ROOF = 21.5
KIT = (23.2, 26.6, 8.0)                    # opening towards the kitchen in the TV wall: from, to, height
TRAY, RING = (2.6, -16.6, 25.0, -4.4, 2.1), (4.0, -15.2, 23.6, -5.8, 1.8)
MADE = os.path.join(os.environ.get("TMPDIR", "/tmp"), "living_room_maps")

BROWN = "--brown" in sys.argv               # second colour scheme: brown sofas, oak veneer, coffee laminate, picture in earth tones
SOFA = (0.155, 0.088, 0.056) if BROWN else (0.455, 0.545, 0.365)
HILLS = (((226, 176, 156), (238, 212, 192)), ((46, 124, 128), (128, 178, 172)), ((222, 164, 62), (236, 200, 132)), ((190, 84, 52), (222, 146, 112)), ((30, 54, 88), (74, 104, 136))) if BROWN else \
        (((190, 204, 164), (216, 218, 192)), ((156, 178, 126), (200, 208, 170)), ((108, 134, 88), (166, 184, 134)), ((184, 158, 118), (212, 196, 164)), ((58, 82, 56), (112, 136, 92)))
LOOKS = {
    "lam": ((0.090, 0.048, 0.029) if BROWN else (0.325, 0.400, 0.245), 0.42), "lamc": ((0.60, 0.53, 0.43), 0.45),
    "ven": ((1, 1, 1), 0.34, 0, "oak" if BROWN else "walnut", 1.25, "oak_n" if BROWN else "walnut_n", dict(coat=0.15)),
    "halo": ((1.0, 0.74, 0.46), 1, 0, None, 1, None, dict(glow=7)),
    "wall": ((0.565, 0.515, 0.455), 0.72), "mould": ((0.575, 0.525, 0.465), 0.5), "ceil": ((0.67, 0.63, 0.575), 0.85),
    "groove": ((0.16, 0.14, 0.12), 0.8), "blackm": ((0.012, 0.011, 0.010), 0.38, 0.3), "stoneb": ((0.022, 0.020, 0.019), 0.55),
    "skirt": ((1, 1, 1), 0.16, 0, "marquina", 1.8, None, dict(coat=0.3)),
    "opal": ((1.0, 0.85, 0.66), 0.3, 0, None, 1, None, dict(glow=2.4)), "strip": ((1.0, 0.78, 0.55), 1, 0, None, 1, None, dict(glow=9)),
    "track": ((1.0, 0.86, 0.68), 1, 0, None, 1, None, dict(glow=22)),
    "sofa": ((1, 1, 1), 0.92, 0, "linen_ivory", 0.24, "linen_n", dict(sheen=0.35)), "boucle": ((1, 1, 1), 0.95, 0, "boucle_ivory", 0.2, "boucle_n", dict(sheen=0.35)),
    "throw": ((1, 1, 1), 0.95, 0, "linen_grey", 0.16, "linen_n", dict(sheen=0.4)),
    "olive": ((0.115, 0.15, 0.062), 0.55), "olive2": ((0.18, 0.215, 0.105), 0.6), "twig": ((0.12, 0.085, 0.05), 0.8),
    "blade": ((0.10, 0.19, 0.045), 0.5), "soil": ((0.045, 0.032, 0.022), 0.95),
    "trav": ((0.47, 0.385, 0.29), 0.6), "travp": ((0.55, 0.47, 0.375), 0.5),
    "bronze": ((0.42, 0.29, 0.15), 0.28, 1), "darkbz": ((0.10, 0.075, 0.05), 0.42, 0.85), "clay": ((0.43, 0.27, 0.165), 0.85), "dry": ((0.50, 0.38, 0.25), 0.9),
    "amber": ((1.0, 0.80, 0.52), 0.12, 0, None, 1, None, dict(glow=2.0)),
    "onyx": ((1, 1, 1), 0.2, 0, "onyx", 1.6, None, dict(glow=0.55)), "bowl": ((0.52, 0.47, 0.40), 0.75), "page": ((0.80, 0.77, 0.70), 0.7), "cover": ((0.74, 0.70, 0.62), 0.5),
}


def tint(key, colour):
    """Shade a fabric scan towards a colour."""
    import build_plan as bp
    nt = bp.M[key].node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    x = nt.nodes.new("ShaderNodeMix")
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs[0].default_value = 1
    src = b.inputs["Base Color"].links[0].from_socket
    nt.links.new(src, x.inputs[6])
    x.inputs[7].default_value = (*colour, 1)
    nt.links.new(x.outputs[2], b.inputs["Base Color"])


def noise(h, w, power, rng):
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(w) * w, np.fft.fftfreq(h) * h))
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((h, w))) / np.maximum(f, 1) ** power).real
    return (a - a.mean()) / a.std()


def maps():
    """Our own picture (layered hills in ivory, sage and gold) and the carved rug."""
    os.makedirs(MADE, exist_ok=True)
    rng = np.random.default_rng(4)
    w, h = 1100, 1600                                                                # layered hills, mist and a gold sun
    yy, xx = np.mgrid[0:h, 0:w] / w
    a = np.array((222, 212, 192.0)) + (np.array((196, 186, 162.0)) - (222, 212, 192)) * np.clip(yy / 0.7, 0, 1)[..., None]
    grain, wash = noise(h, w, 0.25, rng), noise(h, w, 1.7, rng)
    gold = np.array((186, 138, 66.0)) * (1 + 0.16 * noise(h, w, 1.1, rng))[..., None]
    r = np.hypot(xx - 0.64, yy - 0.40)
    a = np.where((r < 0.185)[..., None], gold, a)
    a = np.where((np.abs(r - 0.225) < 0.0022)[..., None], gold, a)
    for (c0, c1), (base, slope, amp, freq, ph) in zip(HILLS, ((0.56, -0.10, 0.07, 3.1, 0.3), (0.70, 0.16, 0.08, 2.7, 2.2), (0.86, -0.20, 0.09, 3.6, 4.0), (1.06, 0.13, 0.10, 2.4, 1.2), (1.19, -0.16, 0.08, 3.3, 5.0))):
        line = base + slope * (xx - 0.5) + amp * np.sin(freq * xx + ph) + 0.012 * np.sin(11 * xx + ph)
        t = np.clip((yy - line) / 0.36, 0, 1)[..., None]
        body = np.array(c0, float) * (1 - t) + np.array(c1, float) * t
        a = np.where((yy > line)[..., None], body * (1 + 0.045 * wash)[..., None], a)
        a = np.where((np.abs(yy - line) < 0.0032 + 0.0012 * np.sin(9 * xx + ph))[..., None], gold, a)
    a = a * (1 + 0.035 * grain + 0.03 * wash)[..., None]
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)).save(f"{MADE}/art.png")
    # second picture, for the dining wall: overlapping pebbles and arches in the same colours
    w, h = 1700, 1000
    yy, xx = np.mgrid[0:h, 0:w] / h
    b = np.zeros((h, w, 3)) + (232, 220, 200)
    wash = noise(h, w, 1.6, rng)
    for cx, cy, rx, ry, c in ((0.42, 0.62, 0.30, 0.40, (224, 178, 158)), (0.95, 0.40, 0.26, 0.26, (222, 164, 62)), (1.30, 0.70, 0.30, 0.44, (46, 124, 128)), (0.70, 0.80, 0.24, 0.30, (190, 84, 52)),
                              (1.12, 0.92, 0.22, 0.26, (30, 54, 88)), (0.22, 0.25, 0.10, 0.10, (150, 104, 70)), (1.52, 0.26, 0.09, 0.09, (190, 84, 52))):
        r = (np.abs((xx - cx) / rx) ** 2.3 + np.abs((yy - cy) / ry) ** 2.3) ** (1 / 2.3) + 0.02 * wash
        k = np.clip((1 - r) / 0.012, 0, 1)[..., None] * 0.93
        b = b * (1 - k) + np.array(c, float) * (1 + 0.07 * wash)[..., None] * k
        b = np.where((np.abs(r - 1.07) < 0.006)[..., None], (186, 138, 66), b)
    b = b * (1 + 0.035 * noise(h, w, 0.25, rng))[..., None]
    Image.fromarray(b.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)).save(f"{MADE}/art_b.png")
    # rug 9' x 10': ribs that sweep round quarter circles, straight ribs in the spare corner
    s = 200
    w, h = 9 * s, 10 * s
    y, x = np.mgrid[0:h, 0:w] / s
    x, y = x + noise(h, w, 2, rng) * 0.012, y + noise(h, w, 2, rng) * 0.012
    r1, r2, r3 = np.hypot(x - 0.0, y - 10), np.hypot(x - 9, y - 4.2), np.hypot(x - 0, y - 0.0)
    f = np.where(r1 < 6.4, r1, np.where((r2 < 5.0) & (y > 4.2 - 5), r2, np.where(r3 < 4.0, r3, y + 0.03)))
    rib = np.clip(0.5 + 0.9 * np.cos(2 * np.pi * f / 0.155), 0, 1)
    edge = np.minimum(np.minimum(np.abs(r1 - 6.4), np.where(r1 > 6.4, np.abs(r2 - 5.0), 9)), 9) < 0.03
    rib = np.where(edge, 0, rib)
    pile = noise(h, w, 0.35, rng)
    hgt = rib * 0.75 + 0.12 * pile
    c = np.array((148, 134, 119)) + (np.array((186, 173, 157)) - np.array((148, 134, 119))) * rib[..., None]
    c = c * (1 + 0.075 * pile + 0.03 * noise(h, w, 1.6, rng))[..., None]
    Image.fromarray(c.clip(0, 255).astype(np.uint8)).save(f"{MADE}/rug.png")
    Image.fromarray(((hgt - hgt.min()) / np.ptp(hgt) * 255).astype(np.uint8)).save(f"{MADE}/rug_h.png")


def picture_material(name, file, rough, height=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(file)
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if height:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(height)
        t.image.colorspace_settings.name = "Non-Color"
        u = nt.nodes.new("ShaderNodeBump")
        u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = 0.9, 0.009
        nt.links.new(t.outputs[0], u.inputs["Height"])
        nt.links.new(u.outputs[0], b.inputs["Normal"])
        b.inputs["Sheen Weight"].default_value = 0.4
    return m


def sheet(sc, name, pts, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([[v * FT for v in p] for p in pts], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


# --- the building ---------------------------------------------------------------------------
def rounded(r, n=12):
    x0, y0, x1, y1, k = r
    return [(cx + k * math.cos(a + math.pi / 2 * i / n), cy + k * math.sin(a + math.pi / 2 * i / n))
            for cx, cy, a in ((x1 - k, y0 + k, -math.pi / 2), (x1 - k, y1 - k, 0), (x0 + k, y1 - k, math.pi / 2), (x0 + k, y0 + k, math.pi)) for i in range(n + 1)]


def grow(r, d):
    return (r[0] - d, r[1] - d, r[2] + d, r[3] + d, r[4] + d)


def slab(b, outer, hole, z, key):
    """Flat ceiling facing down, with a hole."""
    loops = [[(*p, z) for p in outer]] + ([[(*p, z) for p in hole]] if hole else [])
    pts = [p for q in loops for p in q]
    b.at()
    tri = [t for t in tessellate_polygon(loops)]
    fix = []
    for i, j, k in tri:
        a, c, d = pts[i], pts[j], pts[k]
        up = (c[0] - a[0]) * (d[1] - a[1]) - (c[1] - a[1]) * (d[0] - a[0]) > 0
        fix.append((k, j, i) if up else (i, j, k))
    b.add(pts, fix, key)


def band(b, path, z0, z1, key, smooth=True):
    n = len(path)
    b.at()
    b.add([(*p, z) for z in (z0, z1) for p in path], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], key, smooth)


def building(z, sc):
    z.at()
    z.box(-7, -DEEP - 8, -0.3, LONG + 1, 2.5, 0, "floor")
    z.box(-0.4, 0, 0, END, 0.6 + RET, 11, "wall")                                    # sofa wall
    z.box(END, RET, 0, LONG + 0.4, 0.6 + RET, ROOF, "wall")
    # the column, plain; its far half carries on up the cut-out
    q = [(COL[0], 0), (COL[1] + 0.015, 0), (COL[1] + 0.015, ROOF), (CUT[0], ROOF), (CUT[0], HI + 0.05), (COL[0], HI + 0.05)]
    z.add([(x, y, h) for y in (-OUT, RET + 0.05) for x, h in q], [tuple(range(6)), tuple(range(6, 12))[::-1]] + [(k, 6 + k, 6 + (k + 1) % 6, (k + 1) % 6) for k in range(6)], "mould")
    z.box(COL[0] - 0.03, -0.012, 0, COL[0], 0, HI, "groove")
    z.box(14.85, 0.2, 9.55, LONG, RET, 10.3, "wall")                                 # beam across the recess
    # the cut-out: shaft walls up to the glass, clear of the false ceiling
    z.box(CUT[0] - 0.4, -GAP, HI + 0.05, CUT[0], RET, ROOF, "wall")
    z.box(CUT[1], -GAP, 11, CUT[1] + 0.4, RET, ROOF, "wall")
    z.box(CUT[0] - 0.4, -GAP - 0.4, HC + 0.2, CUT[1] + 0.4, -GAP, ROOF, "wall")
    z.box(CUT[0], 0, 11, END, RET, ROOF, "wall")
    for i in range(1, 9):
        x = CUT[0] + (CUT[1] - CUT[0]) * i / 9
        z.box(x - 0.05, -GAP, ROOF - 0.3, x + 0.05, RET, ROOF, "blackm")
    z.box(-7, -DEEP - 1, 11.2, CUT[0] - 0.3, 1.5, 11.3, "ceil")                       # slab of the floor above, round the opening
    z.box(CUT[1] + 0.3, -DEEP - 1, 11.2, LONG + 1, 1.5, 11.3, "ceil")
    z.box(CUT[0] - 0.4, -DEEP - 1, 11.2, CUT[1] + 0.4, -GAP - 0.3, 11.3, "ceil")
    z.box(-0.4, -DEEP + 6.25, 0, 0, 0, 11, "wall")                                   # children's room wall
    z.box(-6, -DEEP - 0.4, 0, KIT[0], -DEEP, 11, "wall")
    z.box(KIT[0], -DEEP - 0.4, KIT[2], KIT[1], -DEEP, 11, "wall")                    # opening towards the kitchen
    z.box(KIT[1], -DEEP - 0.4, 0, LONG + 0.4, -DEEP, 11, "wall")
    z.box(-6, -DEEP + 6.25, 0, -0.2, -DEEP + 6.65, 11, "wall")                       # passage side of the children's room
    z.box(-6, -DEEP, 0, -5.6, 0, 11, "wall")
    z.box(LONG, -DEEP, 0, LONG + 0.4, 1, 11, "wall")
    for q in ((0, -0.035, COL[0], 0), (COL[0], -OUT - 0.035, END + 0.05, -OUT), (0, -DEEP + 6.25, 0.035, 0), (END, RET - 0.035, LONG, RET), (END, -OUT - 0.035, END + 0.05, RET)):
        z.box(q[0], q[1], 0, q[2], q[3], 0.27, "skirt")
    # ceiling: flat border, raised deck, hanging ring, highest panel inside it
    edge = [(-6, -DEEP), (LONG, -DEEP), (LONG, -GAP), (-0.0, -GAP), (-0.0, -DEEP + 6.25), (-6, -DEEP + 6.25)]
    slab(z, edge, rounded(TRAY), HC, "ceil")
    deck, low, top = HC + 0.78, HC + 0.26, HC + 1.18
    for r, lo, hi in ((TRAY, HC, HC + 0.3), (RING, low, low + 0.3)):
        p = rounded(r)
        band(z, p, lo, hi, "ceil")
        band(z, rounded(grow(r, -0.004)), lo + 0.12, lo + 0.145, "groove")
        slab(z, rounded(grow(r, 0.12)), p, hi, "ceil")
        band(z, rounded(grow(r, 0.10)), hi + 0.005, hi + 0.04, "strip")
    slab(z, rounded(grow(TRAY, 1.0)), rounded(grow(RING, 0.42)), deck, "ceil")
    band(z, rounded(grow(TRAY, 1.0)), HC, deck, "ceil")
    band(z, rounded(grow(RING, 0.42)), low, top, "ceil")
    band(z, rounded(grow(RING, 0.424)), low + 0.12, low + 0.145, "groove")
    slab(z, rounded(grow(RING, 0.42)), rounded(RING), low, "ceil")
    slab(z, rounded(grow(RING, 0.42)), None, top, "ceil")
    # strip along the sofa wall: higher, its edge hides a light that washes the wall
    z.box(-0.2, -GAP - 0.4, HI, CUT[0], 0.6, HI + 0.1, "ceil")
    z.box(0, -GAP - 0.06, HC, LONG, -GAP, HC + 0.2, "ceil")
    z.box(0, -GAP - 0.02, HC + 0.17, CUT[0], -GAP + 0.03, HC + 0.2, "strip")
    # black slot with four lit lengths, downlights, where the holes are cut
    z.box(9.2, -3.27, HC - 0.012, 16.4, -3.13, HC + 0.01, "blackm")
    for x in (9.9, 11.9, 13.9, 15.5):
        for k in range(6):
            z.turned(x + k * 0.085, -3.2, [(0.001, HC - 0.016), (0.03, HC - 0.016)], "track", 12, caps=False)
        lamp(sc, "SPOT", (x + 0.2, -3.2, HC - 0.05), 30, (1, 0.87, 0.71), size=0.03, spot=60, aim=(0, 0.42, -1))
    for x, y in ((1.0, -11.0), (1.3, -3.4), (5.5, -3.4), (20.3, -3.3), (26.0, -10.4), (5.5, -17.6), (12, -17.6)):
        z.turned(x, y, [(0.10, HC - 0.012), (0.14, HC - 0.012), (0.14, HC), (0.10, HC)], "blackm", 24, caps=False)
        z.turned(x, y, [(0.001, HC - 0.004), (0.10, HC - 0.004)], "track", 20, caps=False)
        lamp(sc, "SPOT", (x, y, HC - 0.06), 26, (1, 0.87, 0.71), size=0.03, spot=62, aim=(0, 0.25 if y > -4 else 0, -1))


def mould(b, x0, x1, top, r, lo=0.27, n=14, at=()):
    """Raised double bead that runs up from the skirting and turns over in a round-shouldered arch."""
    r = min(r, (x1 - x0) / 2 - 0.02)
    path = [(x0, lo)] + [(x0 + r - r * math.cos(a), top - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, n)]
    path += [(x1 - r + r * math.sin(a), top - r + r * math.cos(a)) for a in np.linspace(0, math.pi / 2, n)] + [(x1, lo)]
    prof = [(0, 0), (0, 0.035)] + [(0.045 - 0.045 * math.cos(a), 0.035 + 0.05 * math.sin(a)) for a in np.linspace(0.2, math.pi - 0.2, 6)]
    prof += [(0.095, 0.03), (0.15, 0.03)] + [(0.18 - 0.03 * math.cos(a), 0.03 + 0.028 * math.sin(a)) for a in np.linspace(0.2, math.pi - 0.2, 5)] + [(0.212, 0.0)]
    P = np.array(path)
    T = np.gradient(P, axis=0)
    T[0], T[-1] = (0, 1), (0, -1)
    T[1], T[-2] = (0, 1), (0, -1)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.stack([T[:, 1], -T[:, 0]], 1)                                             # points inwards
    m = len(prof)
    v = [(p[0] + q[0] * d, -h, p[1] + q[1] * d) for p, q in zip(P, N) for d, h in prof]
    b.at(*at)
    b.add(v, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(P) - 1) for j in range(m - 1)], "mould", True)


def ball(b, x, y, z, r, key, n=28):
    b.turned(x, y, [(max(r * math.sin(a), 1e-4), z - r * math.cos(a)) for a in np.linspace(0, math.pi, n // 2)], key, n, caps=False)


def wall_light(b, sc, x):
    b.at()
    b.rod((x, -0.24, 3.55), (x, -0.24, 7.35), 0.026, "bronze", 12)
    b.rod((x, -0.24, 4.05), (x, 0, 4.05), 0.022, "bronze", 10)
    b.rod((x, -0.05, 4.05), (x, 0, 4.05), 0.1, "bronze", 24)
    b.rod((x, -0.052, 4.05), (x, -0.049, 4.05), 0.1, "bronze", 24)
    for h in (6.85, 5.9):
        ball(b, x, -0.24, h, 0.235, "opal")
        lamp(sc, "POINT", (x, -0.5, h), 4.2, (1, 0.82, 0.62), 0.07)


def sofa_wall(z, sc):
    for x0, x1, r in ((0.5, 5.0, 0.85), (5.5, 6.95, 0.7), (7.45, 8.9, 0.7), (9.4, 11.5, 0.85)):
        mould(z, x0, x1, 9.05, r)
    for x in (6.225, 8.175):
        wall_light(z, sc, x)
    a, c, lo, hi = 1.15, 4.35, 3.35, 7.95                                           # the picture, 3'-2" x 4'-7"
    for q in ((a - 0.05, lo - 0.05, a, hi + 0.05), (c, lo - 0.05, c + 0.05, hi + 0.05), (a, lo - 0.05, c, lo), (a, hi, c, hi + 0.05)):
        z.box(q[0], -0.14, q[1], q[2], -0.01, q[3], "gold")
    sheet(sc, "Picture", [(a, -0.1, lo), (c, -0.1, lo), (c, -0.1, hi), (a, -0.1, hi)], picture_material("Picture", f"{MADE}/art.png", 0.75))
    lamp(sc, "SPOT", ((a + c) / 2, -2.6, HC - 0.02), 45, (1, 0.84, 0.66), 0.05, aim=(0, 0.52, -0.9), spot=48, blend=0.9)


# --- furniture ------------------------------------------------------------------------------
def cushion(b, x0, y0, z0, x1, y1, z1, key, e=7.0, n=22, crease=0.02, seed=0, lean=0.0, crown=0.0):
    """Upholstered cushion with a soft crown and light creases."""
    r = np.random.default_rng(seed)
    k = Zone("tmp", False)
    puff(k, x0, y0, z0, x1, y1, z1, key, e, n)
    v = np.array(k.v)
    c, h = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]), np.array([x1 - x0, y1 - y0, z1 - z0]) / 2
    q = (v - c) / h
    d = sum(np.sin(v @ r.normal(0, 3.2, 3) + r.uniform(0, 6)) for _ in range(5)) / 5
    v += q * (crease * d)[:, None]
    thin = int(h.argmin())
    o = [i for i in range(3) if i != thin]
    v[:, thin] += np.sign(q[:, thin]) * crown * (1 - q[:, o[0]] ** 2).clip(0) * (1 - q[:, o[1]] ** 2).clip(0)
    v[:, 1] += lean * (v[:, 2] - z0)
    b.add([tuple(p) for p in v], k.f, key, True)


def sofa(b, cx, cy, w, d, face, seats=3, cushions=(), seed=0):
    """Slim-armed sofa on thin black legs. Local -y is the front."""
    b.at(cx, cy, 0, face)
    k, h, arm = w / 2, d / 2, 0.42
    for x in (-k + 0.25, k - 0.25):
        for y in (-h + 0.25, h - 0.25):
            b.rod((x, y, 0), (x, y, 0.5), 0.045, "blackm", 12)
    cushion(b, -k + 0.05, -h + 0.06, 0.45, k - 0.05, h - 0.03, 0.98, "sofa", 16, 14, 0.004, seed)
    for s in (-1, 1):
        a, c = sorted((s * k, s * (k - arm)))
        cushion(b, a, -h, 0.45, c, h, 2.08, "sofa", 11, 16, 0.006, seed + 3 + s)
    cushion(b, -k + 0.1, h - 0.45, 0.5, k - 0.1, h, 2.45, "sofa", 14, 14, 0.006, seed + 7)
    s = (w - 2 * arm) / seats
    for i in range(seats):
        u = -k + arm + i * s
        cushion(b, u + 0.012, -h - 0.05, 0.97, u + s - 0.012, h - 0.42, 1.55, "sofa", 9, 22, 0.012, seed + 10 + i, crown=0.05)
        cushion(b, u + 0.015, h - 1.02, 1.5, u + s - 0.015, h - 0.36, 2.86, "sofa", 6, 22, 0.022, seed + 20 + i, lean=0.13, crown=0.07)
    for u, kind, size, roll, out in cushions:
        pillow(b, u, h - 1.24 - out, 1.56 + size[1] / 2, size[0], size[1], 0.52, kind, 0.3, 0.0, roll, 20)


def twigs(b, x, y, z, seed=0, n=13, reach=1.55):
    """Olive branches in a vase."""
    r = np.random.default_rng(seed)
    for i in range(n):
        a, up = r.uniform(0, 2 * math.pi), r.uniform(0.75, 1.25)
        out = r.uniform(0.35, 1.0)
        pts = [np.array([x, y, z])]
        d = np.array([math.cos(a) * out * 0.6, math.sin(a) * out * 0.6, up])
        for _ in range(7):
            d = d + r.normal(0, 0.10, 3) + np.array([0, 0, -0.045])
            pts.append(pts[-1] + d / np.linalg.norm(d) * reach / 7 * up)
        for p, q in zip(pts, pts[1:]):
            b.rod(tuple(p), tuple(q), 0.011, "twig", 5)
            t = (q - p) / np.linalg.norm(q - p)
            for _ in range(4):
                o = p + (q - p) * r.uniform(0, 1)
                s = np.cross(t, r.normal(0, 1, 3))
                s /= np.linalg.norm(s)
                f = t * 0.65 + s * 0.8 + np.array([0, 0, 0.05])
                f /= np.linalg.norm(f)
                g = np.cross(f, s + r.normal(0, 0.4, 3))
                g /= np.linalg.norm(g)
                m, L, wd = np.cross(f, g), r.uniform(0.16, 0.27), r.uniform(0.028, 0.042)
                v = [o, o + f * L * 0.35 + g * wd + m * 0.008, o + f * L * 0.7 + g * wd * 0.8 + m * 0.008, o + f * L, o + f * L * 0.7 - g * wd * 0.8 + m * 0.008, o + f * L * 0.35 - g * wd + m * 0.008]
                b.add([tuple(k) for k in v], [(0, 1, 2, 3), (0, 3, 4, 5)], "olive" if r.random() < 0.65 else "olive2")


def vase(b, x, y, z, s=1.0):
    b.turned(x, y, [(0.001, z), (0.24 * s, z), (0.31 * s, z + 0.08 * s), (0.33 * s, z + 0.4 * s), (0.31 * s, z + 0.62 * s), (0.2 * s, z + 0.74 * s), (0.17 * s, z + 0.8 * s), (0.19 * s, z + 0.9 * s),
                    (0.16 * s, z + 0.9 * s), (0.14 * s, z + 0.78 * s), (0.001, z + 0.7 * s)], "stoneb", 36, caps=False)


def round_table(b, x, y, r, h, base):
    b.at()
    b.turned(x, y, [(0.001, h - 0.13), (r - 0.05, h - 0.13), (r, h - 0.09), (r, h - 0.03), (r - 0.03, h), (0.001, h)], "stoneb", 72, caps=False)
    b.turned(x, y, [(0.001, 0), (base - 0.03, 0), (base, 0.03), (base, h - 0.13)], "stoneb", 48, caps=False)


def furniture(z, sc):
    sofa(z, 6.55, -1.72, 7.3, 2.95, "S", cushions=((-2.35, "v_teal" if BROWN else "v_gold", (1.65, 1.35), 0.05, 0.0), (-1.55, "boucle", (1.4, 1.2), -0.06, 0.28)), seed=1)
    sofa(z, 1.65, -7.6, 7.0, 2.95, "E", cushions=((2.2, "v_gold", (1.5, 1.3), -0.05, 0.0), (-2.3, "boucle", (1.45, 1.25), 0.05, 0.0)), seed=40)
    sofa(z, 11.95, -7.0, 6.6, 2.95, "W", cushions=((-2.1, "boucle", (1.5, 1.3), 0.05, 0.0),), seed=80)
    # rug under the group
    sheet(sc, "Rug", [(2.6, -12.3, 0.055), (11.6, -12.3, 0.055), (11.6, -2.3, 0.055), (2.6, -2.3, 0.055)], picture_material("Rug", f"{MADE}/rug.png", 0.97, f"{MADE}/rug_h.png"))
    z.at()
    z.box(2.6, -12.3, 0, 11.6, -2.3, 0.05, "bowl")
    # centre table with a vase of olive, a book and a bowl; a side table at each end of the sofa
    round_table(z, 6.9, -7.3, 1.65, 1.2, 0.72)
    jar(z, 6.25, -6.75, 1.2, 1.0, False)
    twigs(z, 6.25, -6.75, 1.75, 3, 11, 1.45)
    jar(z, 6.95, -6.45, 1.2, 0.95, True)
    z.soft(6.85, -8.15, 1.2, 7.95, -7.35, 1.33, "cover", 0.012, 2)
    z.box(6.87, -8.13, 1.225, 7.96, -7.37, 1.305, "page")
    z.soft(6.95, -8.07, 1.33, 7.85, -7.43, 1.43, "v_rust" if BROWN else "v_emerald", 0.012, 2)
    z.turned(7.4, -7.75, [(0.001, 1.43), (0.14, 1.43), (0.3, 1.56), (0.36, 1.68), (0.34, 1.68), (0.27, 1.58), (0.001, 1.5)], "bowl", 40, caps=False)
    round_table(z, 1.45, -1.45, 0.78, 1.65, 0.32)
    round_table(z, 11.05, -1.5, 0.78, 1.65, 0.32)
    clay_arch(z, 11.0, -1.5, 1.65, 1.15, 0.35, 5)
    z.soft(1.1, -1.85, 1.65, 1.85, -1.25, 1.75, "cover", 0.012, 2)
    z.turned(1.5, -1.55, [(0.001, 1.75), (0.1, 1.75), (0.2, 1.84), (0.24, 1.93), (0.22, 1.93), (0.001, 1.8)], "bowl", 32, caps=False)
    planter(z, sc)
    # the near side of the dining table, where the plan has it
    z.at()
    z.soft(17.3, -11.8, 2.36, 20.9, -6.1, 2.5, "calacatta", 0.05, 3)
    for y in (-10.4, -7.5):
        z.turned(19.1, y, [(0.62, 0), (0.62, 0.1), (0.42, 0.14), (0.36, 1.2), (0.5, 2.36)], "stoneb", 40)
    for y in (-7.2, -8.95, -10.7):
        dining_chair(z, 16.55, y, 0)
        dining_chair(z, 21.65, y, math.pi)
    boat(z, 19.1, -8.95, 2.5)


def tube(b, pts, r, key, n=16, closed=False, flat=None):
    """Skin swept along a path. r: one radius or one per point; flat: (sideways, upright) half sizes per point for a cushion-like section."""
    P = np.array(pts, float)
    m = len(P)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    R = np.broadcast_to(np.asarray(r, float), (m,)) if flat is None else None
    v = []
    u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < 0.9 else (0, 1, 0))
    for k in range(m):
        if flat is not None:
            u = np.cross(T[k], (0, 0, 1))
        u = u - T[k] * (u @ T[k])
        u /= np.linalg.norm(u)
        w = np.cross(u, T[k])
        for i in range(n):
            c, q = math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)
            if flat is None:
                e = P[k] + (u * c + w * q) * R[k]
            else:
                e = P[k] + u * math.copysign(abs(c) ** 0.55, c) * flat[k][0] + w * math.copysign(abs(q) ** 0.55, q) * flat[k][1]
            v.append(tuple(e))
    g = m if closed else m - 1
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) % m * n + (i + 1) % n, (k + 1) % m * n + i) for k in range(g) for i in range(n)]
    if not closed:
        f += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    b.add(v, f, key, True)


def dining_chair(b, x, y, turn):
    """Curved cream chair held in a bent bronze tube, facing the table; turn 0 looks along +x."""
    b.at()
    c, q = math.cos(turn), math.sin(turn)
    at = lambda u, v, h: (x + u * c - v * q, y + u * q + v * c, h)
    # seat
    n, rows = 48, 14
    v = []
    for k in range(rows + 1):
        t = -math.pi / 2 + math.pi * k / rows
        r, h = 0.80 * math.cos(t) ** 0.35 if 0 < k < rows else 0.0, 1.38 + 0.20 * math.copysign(abs(math.sin(t)) ** 0.7, math.sin(t))
        for i in range(n):
            a = 2 * math.pi * i / n
            e = (abs(math.cos(a)) ** 2.6 + abs(math.sin(a)) ** 2.6) ** (-1 / 2.6)
            v.append(at(r * e * math.cos(a), r * e * math.sin(a), h))
    b.add(v, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(rows) for i in range(n)], "boucle", True)
    # wrap-around back, low at the arms and higher behind
    A = np.linspace(math.radians(62), math.radians(298), 41)
    s = np.sin((A - A[0]) / (A[-1] - A[0]) * math.pi)
    pts = [at(0.80 * math.cos(a), 0.84 * math.sin(a), 1.98 + 0.17 * w ** 1.4) for a, w in zip(A, s)]
    e = np.clip(np.minimum(np.arange(41), 40 - np.arange(41)) / 4, 0, 1)
    b_flat = [(0.02 + 0.095 * math.sqrt(1 - (1 - k) ** 2), 0.03 + (0.20 + 0.24 * w ** 1.4) * math.sqrt(1 - (1 - k) ** 2)) for k, w in zip(e, s)]
    tube(b, pts, None, "boucle", 28, flat=b_flat)
    # bronze tube round the outside, coming down as the front legs
    B = np.linspace(math.radians(52), math.radians(308), 41)
    rail = [at(0.98 * math.cos(a), 1.0 * math.sin(a), 1.84) for a in B]
    x0, y0 = 0.98 * math.cos(B[0]), math.sin(B[0])
    down = [at(x0 + 0.10 * (1 - math.cos(t)), y0 - 0.13 * math.sin(t), 1.84 - 0.16 * (1 - math.cos(t))) for t in np.linspace(math.pi / 2, 0.2, 7)]
    foot = lambda k: at(x0 + 0.14, (y0 - 0.12) * k, 0)
    left = [foot(1)] + down
    right = [at(x0 + 0.10 * (1 - math.cos(t)), -(y0 - 0.13 * math.sin(t)), 1.84 - 0.16 * (1 - math.cos(t))) for t in np.linspace(0.2, math.pi / 2, 7)] + [foot(-1)]
    tube(b, left + rail + right, 0.042, "bronze", 14)
    for a in (math.radians(142), math.radians(218)):
        b.rod(at(0.98 * math.cos(a), math.sin(a), 1.84), at(1.02 * math.cos(a), 0.9 * math.sin(a), 0), 0.04, "bronze", 14)
    # ring under the seat
    tube(b, [at(0.66 * math.cos(a), 0.66 * math.sin(a), 1.17) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.03, "bronze", 10, True)
    for a in (0.72, -0.72, 2.45, -2.45):
        b.rod(at(0.66 * math.cos(a), 0.66 * math.sin(a), 1.17), at(0.80 * math.cos(a), 0.88 * math.sin(a), 1.17), 0.026, "bronze", 10)


def boat(b, x, y, z, L=1.35):
    """Black carved boat bowl with a ball resting in it, set along the table."""
    n, k = 60, 15
    v = []
    for side in (0, 1):
        for i in range(n + 1):
            t = -1 + 2 * i / n
            half = 0.36 * (1 - abs(t) ** 2.1) ** 0.8 + 0.004
            keel, rim = 0.03 + 0.62 * abs(t) ** 2.4, 0.27 + 0.42 * abs(t) ** 2.2
            for j in range(k):
                a = -1 + 2 * j / (k - 1)
                d = 0.016 * math.sin(9 * t * 3.1 + 5 * a) * math.sin(13 * a + 7 * t)                   # tool marks
                w = max(half - 0.035 * side, 0.001)
                v.append((x + a * w * (1 + d), y + t * L * (1 - 0.02 * side), z + (keel + 0.05 * side) + (rim - keel - 0.05 * side) * abs(a) ** 2.2 + d * (0 if j in (0, k - 1) else 1)))
    m = (n + 1) * k
    f = [(s * m + i * k + j, s * m + (i + 1) * k + j, s * m + (i + 1) * k + j + 1, s * m + i * k + j + 1) for s in (0, 1) for i in range(n) for j in range(k - 1)]
    f += [(i * k + j, (i + 1) * k + j, m + (i + 1) * k + j, m + i * k + j) for i in range(n) for j in (0, k - 1)]
    b.at()
    b.add(v, f, "stoneb", True)
    ball(b, x, y + 0.42, z + 0.34, 0.2, "stoneb", 28)


def clay_arch(b, x, y, z, s=1.0, turn=0.0, seed=0):
    """Arched clay vase with dry grasses."""
    b.at()
    c, q = math.cos(turn), math.sin(turn)
    P = [(-0.3, 0.02), (-0.31, 0.2)] + [(-0.3 * math.cos(t), 0.36 + 0.24 * math.sin(t)) for t in np.linspace(0, math.pi, 15)] + [(0.31, 0.2), (0.3, 0.02)]
    r = [0.15, 0.17] + [0.165 + 0.03 * math.sin(t) for t in np.linspace(0, math.pi, 15)] + [0.17, 0.15]
    tube(b, [(x + u * s * c, y + u * s * q, z + h * s) for u, h in P], np.array(r) * s, "clay", 26)
    b.turned(x, y, [(h_r * s, z + h * s) for h_r, h in ((0.17, 0.68), (0.115, 0.82), (0.08, 0.93), (0.085, 1.04), (0.06, 1.04), (0.05, 0.9))], "clay", 26, caps=False)
    g = np.random.default_rng(seed)
    for _ in range(17):
        a, o, L = g.uniform(0, 2 * math.pi), g.uniform(0.15, 0.75), g.uniform(0.8, 1.35) * s
        pts = [np.array([x + o * L * t ** 1.6 * math.cos(a), y + o * L * t ** 1.6 * math.sin(a), z + 0.98 * s + L * t * (1 - 0.18 * o * t)]) for t in np.linspace(0, 1, 8)]
        for i, (u, w) in enumerate(zip(pts, pts[1:])):
            b.rod(tuple(u), tuple(w), 0.006, "dry", 5)
            for _ in range(0 if i < 3 else 7):
                e = u + (w - u) * g.uniform()
                d = (w - u) / np.linalg.norm(w - u) + g.normal(0, 0.45, 3)
                e2 = e + d * g.uniform(0.05, 0.10)
                k = np.cross(d, g.normal(0, 1, 3))
                k *= 0.011 / np.linalg.norm(k)
                b.add([tuple(e), tuple((e + e2) / 2 + k), tuple(e2), tuple((e + e2) / 2 - k)], [(0, 1, 2, 3)], "dry")


def jar(b, x, y, z, s, tall):
    """Two-tone bronze jar with a dark textured band."""
    p = ((0.20, 0), (0.22, 0.02), (0.22, 0.13), (0.215, 0.14), (0.215, 0.48), (0.22, 0.49), (0.21, 0.6), (0.15, 0.72), (0.08, 0.79), (0.07, 0.9), (0.10, 0.96), (0.085, 0.96), (0.055, 0.88)) if tall else \
        ((0.31, 0), (0.33, 0.02), (0.33, 0.12), (0.325, 0.13), (0.325, 0.42), (0.33, 0.43), (0.31, 0.56), (0.24, 0.66), (0.15, 0.70), (0.14, 0.70), (0.13, 0.62))
    b.at()
    for a, c, key in ((0, 4, "bronze"), (3, 5, "darkbz"), (4, len(p), "bronze")):
        b.turned(x, y, [(r * s, z + h * s) for r, h in p[a:c]], key, 44, caps=False)


def ribbed(b, path, z0, z1, key, pitch=0.13, depth=0.05):
    """Reeded skin along an open path on the floor; outside is to the right of travel."""
    P = np.array(path)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = round(L[-1] / pitch)
    u = np.linspace(0, L[-1], n * 8 + 1)
    x, y = np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1])
    t = np.stack([np.gradient(x, u), np.gradient(y, u)], 1)
    t /= np.linalg.norm(t, axis=1)[:, None]
    o = depth * np.abs(np.sin(np.pi * u / L[-1] * n)) ** 0.7
    x, y = x + t[:, 1] * o, y - t[:, 0] * o
    m = len(u)
    b.at()
    b.add([(a, c, h) for h in (z0, z1) for a, c in zip(x, y)], [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], key, True)


def bow(x0, x1, yf, yb, r, n=10):
    """Front outline with rounded ends, left to right."""
    q = np.linspace(0, math.pi / 2, n)
    return [(x0, yb)] + [(x0 + r - r * math.cos(a), yf + r - r * math.sin(a)) for a in q] + [(x1 - r + r * math.sin(a), yf + r - r * math.cos(a)) for a in q] + [(x1, yb)]


def prism(b, path, z0, z1, key):
    n = len(path)
    b.at()
    b.add([(*p, z) for z in (z0, z1) for p in path], [tuple(range(n, 2 * n)), tuple(range(n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], key)


def grass(b, x, y, z, r, seed, n=70, high=1.0):
    """A clump of arching blades."""
    g = np.random.default_rng(seed)
    for _ in range(n):
        a, L, lean = g.uniform(0, 2 * math.pi), high * g.uniform(0.6, 1.1), g.uniform(0.25, 1.15)
        o = np.array([x + r * g.normal(0, 0.35), y + r * g.normal(0, 0.35), z])
        d, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        v = []
        for k in range(6):
            t = k / 5
            c = o + d * lean * L * t ** 1.7 * 0.75 + np.array([0, 0, L * (t - 0.42 * lean * t ** 2.4)])
            w = 0.022 * (1 - t ** 2.5) + 0.002
            v += [c - side * w, c + side * w]
        b.add([tuple(p) for p in v], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(5)], "olive" if g.random() < 0.5 else "blade", True)


def trailing(b, x, y, z, seed, drop):
    """A strand that creeps over the edge of the stone and hangs."""
    g = np.random.default_rng(seed)
    pts = [np.array([x, y + 0.45, z + 0.05]), np.array([x + 0.03, y + 0.12, z + 0.13]), np.array([x + 0.05, y - 0.10, z + 0.02])]
    while pts[0][2] - pts[-1][2] < drop:
        pts.append(pts[-1] + np.array([g.normal(0, 0.035), g.normal(-0.004, 0.012), -0.11]))
    for p, q in zip(pts, pts[1:]):
        b.rod(tuple(p), tuple(q), 0.008, "olive", 5)
        for _ in range(3):
            o = p + (q - p) * g.uniform()
            f = np.array([g.normal(0, 1), -abs(g.normal(0.5, 0.5)), g.normal(-0.2, 0.5)])
            f /= np.linalg.norm(f)
            s = np.cross(f, (0, 0, 1.0))
            s /= max(np.linalg.norm(s), 1e-3)
            L = g.uniform(0.07, 0.13)
            v = [o, o + f * L * 0.45 + s * L * 0.42, o + f * L, o + f * L * 0.45 - s * L * 0.42]
            b.add([tuple(k) for k in v], [(0, 1, 2, 3)], "blade")


def planter(z, sc):
    """Indoor garden under the cut-out: ribbed stone trough with rounded ends, a raised tier, a fluted stone wall and layered planting."""
    g = np.random.default_rng(12)
    x0, x1, yf, yb = END + 0.12, 20.75, -2.22, RET - 0.1
    prism(z, bow(x0 + 0.16, x1 - 0.16, yf + 0.16, 0, 0.62), 0, 0.2, "blackm")                       # recessed plinth with a glow
    prism(z, bow(x0 + 0.10, x1 - 0.10, yf + 0.10, 0, 0.66), 0.165, 0.195, "strip")
    prism(z, bow(x0, x1, yf, yb, 0.75), 0.2, 1.36, "trav")
    ribbed(z, bow(x0, x1, yf, yb, 0.75), 0.24, 1.36, "trav")
    prism(z, bow(x0 - 0.06, x1 + 0.06, yf - 0.06, yb, 0.79), 0.2, 0.245, "gold")
    # stone rim, open in the middle
    out, inn = bow(x0 - 0.08, x1 + 0.08, yf - 0.08, yb, 0.82), bow(x0 + 0.17, x1 - 0.17, yf + 0.17, yb, 0.62)
    n = len(out)
    for a, c, f in ((out, inn, 1.5),):
        z.add([(*p, h) for h in (1.36, f) for q in (a, c) for p in q],
              [k for i in range(n - 1) for k in ((2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i), (i, i + 1, 2 * n + i + 1, 2 * n + i), (n + i + 1, n + i, 3 * n + i, 3 * n + i + 1))], "travp")
    prism(z, inn, 1.36, 1.42, "soil")
    # raised tier at the back
    tx, ty, th = 15.6, -0.78, 2.25
    prism(z, bow(tx, x1 - 0.05, ty, yb, 0.5), 1.4, th - 0.1, "trav")
    ribbed(z, bow(tx, x1 - 0.05, ty, yb, 0.5), 1.42, th - 0.1, "trav")
    prism(z, bow(tx - 0.06, x1, ty - 0.06, yb, 0.54), th - 0.1, th, "travp")
    prism(z, bow(tx + 0.12, x1 - 0.17, ty + 0.12, yb, 0.4), th, th + 0.012, "soil")
    # fluted stone wall behind, from the planter to the beam
    m = 26
    w = (LONG - 6.0 - END - 0.04) / m
    v, f = [], []
    for i in range(m):
        k = len(v)
        v += [(END + 0.04 + w * (i + 0.5 - 0.47 * math.cos(math.pi * j / 8)), RET - 0.03 - 0.09 * math.sin(math.pi * j / 8), h) for h in (1.36, 9.55) for j in range(9)]
        f += [(k + j, k + j + 1, k + j + 10, k + j + 9) for j in range(8)]
    z.at()
    z.add(v, f, "travp", True)
    z.box(END + 0.02, RET - 0.034, 1.36, 21.0, RET - 0.028, 9.55, "groove")
    # pebbles and three stone spheres
    for i in range(900):
        x, y = g.uniform(x0 + 0.3, x1 - 0.3), g.uniform(yf + 0.3, ty + 0.05 if i % 7 else yb - 0.1)
        top = th + 0.01 if x > tx + 0.15 and y > ty + 0.15 else 1.42
        if x > tx - 0.1 and ty - 0.12 < y < ty + 0.14:
            continue
        r = g.uniform(0.035, 0.085)
        z.turned(x, y, [(0.001, top - r * 0.3), (r * 0.8, top - r * 0.1), (r, top + r * 0.25), (r * 0.7, top + r * 0.6), (0.001, top + r * 0.72)], ("bowl", "page", "travp")[i % 3], 9, g.uniform(0.75, 1.1), g.uniform(0.75, 1.1), caps=False)
    for x, y, r in ((14.75, -1.62, 0.36), (15.42, -1.78, 0.23), (17.75, -1.72, 0.29)):
        ball(z, x, y, 1.42 + r * 0.94, r, "travp", 40)
    # planting: tall at the back, broad leaves in the middle, grasses and trailers at the front
    for i, (x, y, s) in enumerate(((16.35, -0.12, 1.75), (18.25, 0.02, 2.05), (20.0, -0.12, 1.75))):
        place(z, 1, "plant.floor-tall", x, y, th - 1.72 * s, 95 * i + 30, s)
    for i, (x, y, s, h) in enumerate(((14.75, -0.55, 1.75, 1.42), (16.35, -1.35, 1.15, 1.42), (17.3, -0.25, 1.0, th), (18.75, -1.4, 1.25, 1.42), (20.1, -1.35, 1.1, 1.42), (19.2, -0.25, 1.0, th))):
        place(z, 1, "plant.floor-02", x, y, h - 1.08 * s, 63 * i + 15, s)
    z.at()
    for i, (x, y, h) in enumerate(((14.3, -1.25, 1.05), (15.75, -1.3, 1.15), (17.15, -1.6, 1.0), (18.2, -1.35, 1.1), (19.5, -1.65, 1.0), (20.45, -1.7, 0.9), (15.85, -0.45, 0.9))):
        grass(z, x, y, th if y > -0.6 else 1.42, 0.35, i, 75, h)
    for i in range(16):
        x = 14.95 + i * 0.36 + g.uniform(-0.1, 0.1)
        trailing(z, x, yf - 0.06, 1.5, i, g.uniform(0.25, 0.75))
    for x in (14.35, 16.0, 17.6, 19.4):                                                              # small uplights grazing the flutes
        lamp(sc, "SPOT", (x, -0.35, 2.4 if x > tx else 1.55), 9, (1, 0.86, 0.68), 0.03, aim=(0, 0.16, 1), spot=60)


def bubbles():
    """Crackled amber glass, bright inside, darker veins."""
    import build_plan as bp
    nt = bp.M["amber"].node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    c, v, r = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeValToRGB")
    v.feature, v.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 42
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = 0.0, (0.20, 0.085, 0.022, 1)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = 0.16, (1.0, 0.60, 0.27, 1)
    nt.links.new(c.outputs["Object"], v.inputs["Vector"])
    nt.links.new(v.outputs["Distance"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], b.inputs["Emission Color"])
    nt.links.new(r.outputs["Color"], b.inputs["Base Color"])


def unpot():
    """Takes the nursery pots off the plants, which grow straight out of the planter."""
    import bmesh
    for me in {o.data for o in bpy.data.objects if "/ plant." in o.name}:
        off = []
        for i, m in enumerate(me.materials):
            h = [me.vertices[v].co.z / FT for f in me.polygons if f.material_index == i for v in f.vertices]
            if h and "leaves" not in m.name and max(h) < 1.9:
                off.append(i)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in off], context="FACES")
        bm.to_mesh(me)
        bm.free()
        print("unpot", me.name, [m.name for m in me.materials], off, len(me.polygons))


def tv_wall(z, sc):
    """The TV unit as the carpenter has built it (12'-11" long), finished in veneer and laminate.
    u runs from the shelf end to the arch end, d out from the wall; seen from the sofas u goes left to right."""
    X0, L, D, top = 15.4, 12.9, 0.85, HC
    W = lambda u, d: (X0 - u, -DEEP + d)
    local = lambda: z.at(X0, -DEEP, 0, "N")
    led = 1.92                                                                                      # top of the low units

    def sheet_uv(pts, d, key, grain=True):                                                           # flat face, grain running up
        k = 1 / (1.25 / FT)
        z.add([(u, -d, h) for u, h in pts], [tuple(range(len(pts)))], key, False, [[(u * k, h * k) if grain else (h * k, u * k) for u, h in pts]])

    def board(pts, d0, d1, key):                                                                     # outline in elevation, given thickness
        n = len(pts)
        z.add([(u, -d, h) for d in (d1, d0) for u, h in pts], [tuple(range(n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], key)

    def round_rect(a, b, lo, hi, r, n=10):
        q = np.linspace(0, math.pi / 2, n)
        return [(x + r * math.cos(t + o), y + r * math.sin(t + o)) for x, y, o in ((b - r, hi - r, 0), (a + r, hi - r, math.pi / 2), (a + r, lo + r, math.pi), (b - r, lo + r, 1.5 * math.pi)) for t in q]
    local()
    # back panel in veneer, brass lines on the joints, an arch cut out of it
    s0, ac, ar, spring = 1.55, 10.98, 1.08, 7.35
    joints = [s0, 3.9, 6.25, 8.6]
    for a, b in zip(joints, joints[1:] + [ac - ar - 0.13]):
        sheet_uv([(a, led), (b, led), (b, top), (a, top)], D, "ven")
    arc = [(ac + (ar + 0.13) * math.cos(t), spring + (ar + 0.13) * math.sin(t)) for t in np.linspace(math.pi, 0, 41)]
    for (a, h), (b, k) in zip(arc, arc[1:]):
        sheet_uv([(a, h), (b, k), (b, top), (a, top)], D, "ven")
    sheet_uv([(ac + ar + 0.13, led), (L, led), (L, top), (ac + ar + 0.13, top)], D, "ven")
    for u in joints[1:]:
        z.box(u - 0.012, -D - 0.006, led, u + 0.012, -D + 0.01, top, "gold")
    z.box(L - 0.03, -D, led, L, 0, top, "ven")
    z.box(s0, -D, led, s0 + 0.04, 0, top, "ven")
    # the arch: brass edge, cream laminate lining with a reeded back, light tucked round it
    inner = [(ac - ar, led)] + [(ac + ar * math.cos(t), spring + ar * math.sin(t)) for t in np.linspace(math.pi, 0, 41)] + [(ac + ar, led)]
    outer = [(ac - ar - 0.13, led)] + arc + [(ac + ar + 0.13, led)]
    n = len(inner)
    z.add([(u, -D - 0.02, h) for q in (outer, inner) for u, h in q] + [(u, -D + 0.02, h) for u, h in outer], [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)] + [(k, k + 1, 2 * n + k + 1, 2 * n + k) for k in range(n - 1)], "gold", True)
    z.add([(u, -d, h) for d in (D + 0.02, 0.08) for u, h in inner], [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], "lamc", True)
    ring = [(ac + (u - ac) * 0.985, h if h < spring else spring + (h - spring) * 0.985) for u, h in inner]
    z.add([(u, -d, h) for d in (0.20, 0.13) for u, h in ring], [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], "halo")
    m = 16
    v, f = [], []
    for i in range(m):
        k, c, w = len(v), ac - ar + 2 * ar * (i + 0.5) / m, 2 * ar / m * 0.48
        hi = spring + math.sqrt(max(ar ** 2 - (c - ac) ** 2, 0)) + 0.05
        v += [(c - w * math.cos(math.pi * j / 6), -0.08 - 0.05 * math.sin(math.pi * j / 6), h) for h in (led, hi) for j in range(7)]
        f += [(k + j, k + j + 1, k + j + 8, k + j + 7) for j in range(6)]
    z.add(v, f, "lamc", True)
    # raised TV board in the sofa colour, floating on light, and the TV
    a, b, lo, hi = 2.3, 9.35, 2.6, 6.65
    board(round_rect(a + 0.05, b - 0.05, lo + 0.05, hi - 0.05, 0.28), D, D + 0.10, "led")
    board(round_rect(a, b, lo, hi, 0.32), D + 0.12, D + 0.24, "lam")
    board(round_rect(a - 0.018, b + 0.018, lo - 0.018, hi + 0.018, 0.33), D + 0.13, D + 0.17, "gold")
    c, w, h = (a + b) / 2, 5.7, 3.25                                                                 # 75 inch
    y = (lo + hi) / 2
    z.soft(c - w / 2, -D - 0.40, y - h / 2, c + w / 2, -D - 0.24, y + h / 2, "blackm", 0.02, 2)
    z.box(c - w / 2 + 0.03, -D - 0.403, y - h / 2 + 0.04, c + w / 2 - 0.03, -D - 0.399, y + h / 2 - 0.03, "screen")
    # open shelves at the left end, lit from under each shelf
    z.box(0, -0.10, led, s0, 0, top, "lam")
    for h in (4.45, 6.3, 8.15):
        z.box(0, -D + 0.02, h - 0.09, s0, -0.10, h, "ven")
        z.box(0, -D + 0.008, h - 0.09, s0, -D + 0.02, h, "gold")
        z.box(0.06, -0.20, h - 0.105, s0 - 0.03, -0.15, h - 0.092, "halo")
    z.box(0, -D + 0.02, top - 0.10, s0, -0.1, top, "ven")
    z.box(0.06, -0.20, top - 0.115, s0 - 0.03, -0.15, top - 0.102, "halo")
    # low units: rounded end, seven drawers, floating over a line of light
    DC, r = 1.5, 0.42
    q = np.linspace(0, math.pi / 2, 12)
    plan = lambda e, tail=L: [W(-e, 0)] + [W(-e + (r + e) * (1 - math.cos(t)), DC + e - (r + e) * (1 - math.sin(t))) for t in q] + [W(tail + e, DC + e), W(tail + e, 0)]
    prism(z, plan(0), 0.52, 1.84, "ven")
    prism(z, plan(0.05, L - 0.04), 1.84, led, "ven")
    prism(z, plan(-0.35), 0.44, 0.52, "groove")
    prism(z, plan(-0.34), 0.485, 0.50, "opal")
    ribbed(z, [W(0, 0.05)] + [W(r * (1 - math.cos(t)), DC - r * (1 - math.sin(t))) for t in q], 0.54, 1.82, "ven", 0.10, 0.035)
    local()
    n = 7
    for i in range(n):
        a, b = r + (L - r) * i / n, r + (L - r) * (i + 1) / n
        z.soft(a + 0.012, -DC - 0.06, 0.55, b - 0.012, -DC + 0.02, 1.70, "lam", 0.012, 2)
        z.box(a + 0.012, -DC - 0.045, 1.715, b - 0.012, -DC + 0.01, 1.735, "gold")
    # things on show
    z.at()
    for u, d, h, kind in ((0.5, 0.5, 8.15, 0), (1.05, 0.45, 8.15, 1), (0.55, 0.5, 4.45, 2), (1.12, 0.45, 6.3, 3)):
        x, y = W(u, d)
        if kind == 0:
            jar(z, x, y, h, 0.85, False)
        elif kind == 1:
            jar(z, x, y, h, 0.95, True)
        elif kind == 2:
            vase(z, x, y, h, 0.95)
        else:
            z.turned(x, y, [(0.001, h), (0.12, h), (0.26, h + 0.12), (0.3, h + 0.26), (0.28, h + 0.26), (0.001, h + 0.08)], "bowl", 32, caps=False)
    for k, (w, key) in enumerate(((0.72, "cover"), (0.66, "lam"), (0.6, "bowl"))):                       # books
        x, y = W(0.45, 0.45)
        z.soft(x - w / 2, y - 0.28, 6.3 + k * 0.1, x + w / 2, y + 0.28, 6.395 + k * 0.1, key, 0.012, 2)
        x, y = W(1.0, 0.6)
        z.soft(x - w / 2, y - 0.3, led + k * 0.1, x + w / 2, y + 0.3, led + 0.095 + k * 0.1, key, 0.012, 2)
    ball(z, *W(1.0, 0.6), led + 0.45, 0.16, "bronze", 28)
    clay_arch(z, *W(ac - 0.05, 0.66), led, 1.55, 0.25, 9)
    # main door beside the shelves and the flush door past the arch, in the same veneer
    for a, b, hi, leaves in ((17.25, 22.4, 7.9, 2), (-0.9, 1.75, 7.0, 1)):
        z.box(a - 0.18, -DEEP, 0, b + 0.18, -DEEP + 0.05, hi + 0.18, "ven")
        w = (b - a) / leaves
        for i in range(leaves):
            z.box(a + i * w + 0.012, -DEEP, 0.03, a + (i + 1) * w - 0.012, -DEEP + 0.09, hi, "ven")
            x = a + i * w + (w - 0.3 if i == 0 else 0.3)
            z.rod((x, -DEEP + 0.2, 3.0), (x, -DEEP + 0.2, 4.6 if leaves == 2 else 3.5), 0.03, "bronze", 12)
        if leaves == 2:
            for x in (a + 0.45, a + w - 0.6, a + w + 0.6, b - 0.45):
                z.box(x - 0.01, -DEEP + 0.085, 0.03, x + 0.01, -DEEP + 0.095, hi, "gold")
    for u in (2.2, 5.8, 9.4):
        lamp(sc, "SPOT", (*W(u, 3.6), HC - 0.04), 55, (1, 0.87, 0.72), 0.05, aim=(0, -0.55, -0.9), spot=62, blend=0.9)


def rest_of_room(z, sc):
    """What the other corners of the room show: children's-room wall, dining end wall, pooja, passage doors, a look into the kitchen lobby."""
    # wall behind the side sofa: arch mouldings and a set of round panels in veneer, lacquer and brass
    e = (0, 0, 0, "E")
    for a, b in ((-12.7, -10.8), (-10.3, -4.9), (-4.4, -2.5)):
        mould(z, a, b, 9.05, 0.85, at=e)
    z.at(*e)
    for u, h, r, key in ((-8.75, 5.75, 0.78, "lam"), (-7.25, 6.45, 0.62, "ven"), (-7.3, 4.95, 0.60, "lamc"), (-6.05, 5.65, 0.52, "bronze"), (-6.0, 6.9, 0.30, "v_teal" if BROWN else "lam")):
        n = 56
        for d0, d1, q, k in ((0, 0.09, r, key), (0, 0.075, r + 0.022, "gold")):
            c = [(u + q * math.cos(2 * math.pi * i / n), h + q * math.sin(2 * math.pi * i / n)) for i in range(n)]
            z.add([(x, -d, y) for d in (d1, d0) for x, y in c], [tuple(range(n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], k)
    z.at()
    lamp(sc, "SPOT", (3.0, -7.3, HC - 0.04), 40, (1, 0.87, 0.72), 0.05, aim=(-0.62, 0, -0.85), spot=60, blend=0.9)
    # dining end wall: wide picture between two narrow arches, bedroom door
    e = (LONG, 0, 0, "W")
    for a, b in ((3.6, 4.95), (5.4, 10.4), (10.85, 12.2)):
        mould(z, a, b, 9.05, 0.67 if b - a < 2 else 0.85, at=e)
    z.at(*e)
    a, c, lo, hi = 5.95, 9.85, 3.7, 6.0
    for q in ((a - 0.05, lo - 0.05, a, hi + 0.05), (c, lo - 0.05, c + 0.05, hi + 0.05), (a, lo - 0.05, c, lo), (a, hi, c, hi + 0.05)):
        z.box(q[0], -0.14, q[1], q[2], -0.01, q[3], "gold")
    for u in (4.275, 11.525):
        z.rod((u, -0.2, 4.2), (u, -0.2, 7.3), 0.02, "bronze", 10)
        z.rod((u, -0.2, 4.7), (u, 0, 4.7), 0.02, "bronze", 10)
        for h in (6.15, 6.85):
            ball(z, u, -0.2, h, 0.16, "opal")
        lamp(sc, "POINT", (LONG - 0.5, -u, 6.5), 5, (1, 0.82, 0.62), 0.12)
    z.at()
    sheet(sc, "Dining picture", [(LONG - 0.1, -a, lo), (LONG - 0.1, -c, lo), (LONG - 0.1, -c, hi), (LONG - 0.1, -a, hi)], picture_material("Dining picture", f"{MADE}/art_b.png", 0.75))
    lamp(sc, "SPOT", (LONG - 2.6, -7.9, HC - 0.03), 45, (1, 0.87, 0.72), 0.05, aim=(0.55, 0, -0.85), spot=60, blend=0.9)
    # flush veneer doors: bedroom, master bedroom at the end of the passage, children's room
    def leaf(at, a, b):
        z.at(*at)
        z.box(a - 0.18, -0.05, 0, b + 0.18, 0, 7.2, "ven")
        z.box(a, -0.09, 0.03, b, 0, 7.02, "ven")
        z.box(a - 0.012, -0.055, 0, a, 0, 7.03, "groove")
        z.box(b, -0.055, 0, b + 0.012, 0, 7.03, "groove")
        z.rod((a + 0.3, -0.2, 3.1), (a + 0.3, -0.2, 3.7), 0.03, "bronze", 12)
    leaf(e, 13.35, 16.25)
    leaf((-5.6, 0, 0, "E"), -16.9, -13.9)
    leaf((0, -DEEP + 6.25, 0, "S"), -3.9, -0.8)
    z.at()
    for q in ((LONG - 0.035, -13.15, LONG, -3.0), (LONG - 0.035, -DEEP, LONG, -16.45), (15.45, -DEEP, 17.05, -DEEP + 0.035), (22.6, -DEEP, KIT[0], -DEEP + 0.035), (1.95, -DEEP, 2.45, -DEEP + 0.035)):
        z.box(q[0], q[1], 0, q[2], q[3], 0.27, "skirt")
    # opening towards the kitchen: veneer lining, wash basin with a lit round mirror beyond
    a, b, hi = KIT
    for q in ((a - 0.12, 0, a, hi), (b, 0, b + 0.12, hi), (a - 0.12, hi, b + 0.12, hi + 0.12)):
        z.box(q[0], -DEEP - 0.44, q[1], q[2], -DEEP + 0.06, q[3], "ven")
    y = -DEEP - 5.4
    z.box(20, y - 0.3, 0, LONG + 3, y, 9.4, "wall")
    z.box(20, y, 9.2, LONG + 3, -DEEP - 0.4, 9.4, "ceil")
    z.box(21.6, y, 0, 22, -DEEP - 0.4, 9.4, "wall")
    z.box(LONG + 1, y, 0, LONG + 1.4, -DEEP - 0.4, 9.4, "wall")
    m = (a + b) / 2
    z.soft(m - 1.7, y, 1.5, m + 1.7, y + 1.7, 2.7, "lam", 0.03, 2)
    z.soft(m - 1.75, y, 2.7, m + 1.75, y + 1.76, 2.82, "calacatta", 0.02, 2)
    z.turned(m, y + 0.9, [(0.3, 2.82), (0.55, 2.98), (0.62, 3.24), (0.58, 3.24), (0.5, 3.0), (0.001, 2.9)], "lamc", 40, caps=False)
    for r, d, k in ((1.2, 0.05, "halo"), (1.12, 0.10, "gold"), (1.08, 0.11, "mirror")):
        c = [(m + r * math.cos(2 * math.pi * i / 60), 5.3 + r * math.sin(2 * math.pi * i / 60)) for i in range(60)]
        z.add([(x, y + d, h) for x, h in c], [tuple(range(60))], k)
    lamp(sc, "SPOT", (m, y + 2.4, 9.1), 60, (1, 0.86, 0.70), 0.05, aim=(0, -0.3, -1), spot=95)
    pooja(z, sc)
    # table laid for eight
    for x, yy in [(x, v) for x in (17.95, 20.25) for v in (-7.2, -8.95, -10.7)] + [(19.1, -6.75), (19.1, -11.15)]:
        z.turned(x, yy, [(0.001, 2.505), (0.50, 2.505), (0.52, 2.53), (0.50, 2.535), (0.001, 2.52)], "gold", 44, caps=False)
        z.turned(x, yy, [(0.001, 2.535), (0.28, 2.535), (0.43, 2.575), (0.43, 2.585), (0.28, 2.55), (0.001, 2.55)], "ceramic", 44, caps=False)
        z.turned(x, yy, [(0.10, 2.55), (0.22, 2.60), (0.25, 2.70), (0.235, 2.70), (0.2, 2.62), (0.001, 2.57)], "lam", 36, caps=False)
    dining_chair(z, 19.1, -12.75, math.pi / 2)
    dining_chair(z, 19.1, -5.15, -math.pi / 2)
    z.at()


def pooja(z, sc):
    """Pooja alcove past the planters, 5'-7" x 3'-0" on the plan: white marble shrine before a glowing onyx back, veneer sides."""
    z.at(-24.5, .75, 0, "W")                                                                          # plan axes
    top = 9.5
    for y in (45.65, 51.32):
        z.box(.24, y, 0, 3.75, y + 0.12, top, "ven")
        for i in range(7):
            z.box(0.9 + i * 0.44, y - 0.02, 0, 0.93 + i * 0.44, y + 0.14, top, "gold")
    z.box(.24, 45.77, 0, .30, 51.32, top, "onyx")
    z.soft(.3, 46.3, 0, 2.7, 50.8, 2.3, "calacatta", 0.03, 2)
    z.box(2.66, 46.35, 1.1, 2.72, 50.75, 1.14, "gold")
    z.soft(.3, 46.2, 2.3, 2.85, 50.9, 2.42, "calacatta", 0.03, 2)
    z.soft(.6, 47.3, 2.42, 2.3, 49.8, 2.85, "calacatta", 0.03, 2)
    for y in (46.7, 50.4):
        z.turned(1.7, y, [(0.2, 2.42), (0.2, 2.52), (0.13, 2.6), (0.12, 5.2), (0.22, 5.32), (0.22, 5.42)], "calacatta", 28)
        z.turned(1.7, y, [(0.21, 2.5), (0.21, 2.54)], "gold", 28)
    z.box(.6, 46.4, 5.42, 2.4, 50.7, 5.62, "calacatta")
    z.box(2.38, 46.4, 5.48, 2.43, 50.7, 5.54, "gold")
    z.turned(1.6, 48.55, [(1.0, 5.62), (1.06, 5.85), (0.95, 6.2), (0.62, 6.55), (0.22, 6.8), (0.06, 6.95)], "calacatta", 36, 0.72, 1.35)
    z.turned(1.6, 48.55, [(0.10, 6.93), (0.17, 7.08), (0.10, 7.24), (0.02, 7.42)], "gold", 24)
    z.turned(1.5, 48.55, [(0.3, 2.85), (0.42, 3.0), (0.46, 3.25), (0.3, 3.5), (0.17, 3.6), (0.24, 3.72)], "gold", 28)
    z.turned(1.5, 48.55, [(0.13, 3.7), (0.2, 3.9), (0.12, 4.15), (0.02, 4.3)], "clay", 18)
    for y in (47.0, 50.1):
        z.turned(2.4, y, [(0.13, 2.42), (0.03, 2.5), (0.03, 2.95), (0.15, 3.02), (0.13, 3.08)], "gold", 18)
        z.turned(2.4, y, [(0.035, 3.06), (0.045, 3.14), (0.005, 3.28)], "track", 10)
    z.at()
    lamp(sc, "SPOT", (48.55 - 24.5, -2.0, 9.9), 9, (1, 0.84, 0.64), 0.05, aim=(0, 0.35, -1), spot=75)


def hanging(z, sc):
    """The three points in the high panel, and the wire that drops by the corner side table."""
    g = np.random.default_rng(3)
    for x in (4.2, 12.3, 20.2):
        y, top, h = -10.1, HC + 1.18, 8.25
        z.at()
        z.turned(x, y, [(0.26, top - 0.09), (0.28, top - 0.07), (0.28, top)], "bronze", 36)
        ring = [(x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), h) for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)]
        tube(z, ring, 0.045, "bronze", 14, True)
        for k in range(4):
            a = math.pi * (k / 2 + 0.25)
            z.rod((x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), h), (x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), top - 0.08), 0.009, "bronze", 6)
        for k in range(15):                                                                          # bubbles in three tiers round the ring
            a, tier = 2 * math.pi * k / 15 + 0.1, (0.0, 0.30, -0.30)[k % 3]
            o, d = 0.62 + (0.40 if k % 3 == 0 else 0.22), 0.2 if k % 3 == 0 else 0.175
            p, e = (x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), h), (x + o * math.cos(a), y + o * math.sin(a), h + tier)
            z.rod(p, e, 0.032, "bronze", 10)
            ball(z, e[0], e[1], e[2], 0.075, "bronze", 14)
            ball(z, e[0] + 0.12 * math.cos(a), e[1] + 0.12 * math.sin(a), e[2] + tier * 0.25, d, "amber", 28)
        lamp(sc, "POINT", (x, y, h - 0.1), 12, (1, 0.82, 0.60), 0.3)
    x, y = 1.45, -1.3
    z.rod((x, y, 5.35), (x, y, HI), 0.008, "bronze", 6)
    z.turned(x, y, [(0.13, HI - 0.05), (0.13, HI)], "bronze", 24)
    z.rod((x, y, 5.22), (x, y, 5.5), 0.045, "bronze", 14)
    ball(z, x, y, 5.0, 0.27, "opal")
    lamp(sc, "POINT", (x, y - 0.5, 5.0), 7, (1, 0.82, 0.62), 0.08)


def throw(sc, over):
    """A knitted throw let fall over the sofa arm: real cloth simulation."""
    n, m, w, h = 64, 84, 2.5, 4.3
    c = np.array([9.55, -2.25, 3.35])
    v = [((c[0] + (j / m - 0.5) * h) * FT, (c[1] + (i / n - 0.5) * w + 0.10 * math.sin(j * 0.13)) * FT, (c[2] + 0.02 * math.sin(i * 1.3) * math.cos(j * 0.7)) * FT) for j in range(m + 1) for i in range(n + 1)]
    f = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(m) for i in range(n)]
    me = bpy.data.meshes.new("Throw")
    me.from_pydata(v, [], f)
    uv = me.uv_layers.new(name="UVMap").data
    for p in me.polygons:
        for li, vi in zip(p.loop_indices, p.vertices):
            uv[li].uv = (vi % (n + 1) / n * w * FT / 0.16, vi // (n + 1) / m * h * FT / 0.16)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    import build_plan as bp
    me.materials.append(bp.M["throw"])
    o = bpy.data.objects.new("Throw", me)
    sc.collection.objects.link(o)
    for q in over:
        q.modifiers.new("Hit", "COLLISION")
        q.collision.thickness_outer, q.collision.cloth_friction = 0.006, 25
    k = o.modifiers.new("Cloth", "CLOTH")
    s = k.settings
    s.quality, s.mass, s.bending_stiffness, s.tension_stiffness, s.air_damping = 6, 0.35, 0.6, 12, 2
    k.collision_settings.distance_min, k.collision_settings.use_self_collision, k.collision_settings.self_distance_min = 0.006, True, 0.005
    k.point_cache.frame_end = 70
    for fr in range(1, 71):
        sc.frame_set(fr)
    dg = bpy.context.evaluated_depsgraph_get()
    done = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = done
    for q in over:
        q.modifiers.clear()
    fr = Zone("Fringe", False)
    r = np.random.default_rng(2)
    co = np.array([p.co[:] for p in done.vertices]) / FT
    for j, step in ((0, 1), (m, -1)):
        for i in range(0, n + 1):
            p, q = co[j * (n + 1) + i], co[(j + step) * (n + 1) + i]
            d = (p - q) / max(np.linalg.norm(p - q), 1e-6)
            e = p + d * 0.05 + r.normal(0, 0.02, 3) + (0, 0, -0.17 if d[2] < -0.3 else 0.0)
            fr.rod(tuple(p), tuple(e), 0.013, "throw", 5)
    fr.done(sc.collection)
    t = o.modifiers.new("Knit", "SOLIDIFY")
    t.thickness = 0.005
    u = o.modifiers.new("Smooth", "SUBSURF")
    u.levels = u.render_levels = 1


def lights(sc):
    warm = (1, 0.82, 0.62)
    lamp(sc, "AREA", (13.8, -4.2, HC + 0.5), 14, warm, 6.5, 0.1, (0, 0, 1))
    lamp(sc, "AREA", (7, -GAP - 0.1, HC + 0.2), 15, warm, 4.2, 0.06, (0, 0.8, 0.25))                  # wash from behind the ceiling edge
    lamp(sc, "AREA", (13.8, -10.5, HC + 1.1), 16, (1, 0.91, 0.80), 5.4, 2.4, (0, 0, -1))              # high panel, lit by its coves
    lamp(sc, "AREA", (25.5, -8.5, 5.2), 105, (1, 0.93, 0.84), 1.6, 1.8, (-1, 0.22, -0.10))           # daylight from the dining side
    lamp(sc, "AREA", (sum(CUT) / 2, -0.95, ROOF - 0.6), 1100, (0.90, 0.96, 1.0), 4.0, 0.75, (0, 0.04, -1))
    s = bpy.data.lights.new("Sun", "SUN")                                                             # a slant of sun down the shaft
    s.energy, s.angle, s.color = 15, 0.02, (1, 0.94, 0.84)
    o = bpy.data.objects.new("Sun", s)
    from mathutils import Vector
    o.rotation_euler = Vector((-0.24, 0.085, -1)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    w = bpy.data.worlds.new("House")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 0.92, 0.82, 1), 0.05


if __name__ == "__main__":
    out, width, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    maps()
    sc = start("Living area", LOOKS)
    add_bevels()
    for k, c in (("ven", (0.60, 0.63, 0.66) if BROWN else (1.15, 1.5, 1.6)), ("throw", (1.0, 0.88, 0.75)), ("sofa", SOFA), ("boucle", (0.80, 0.75, 0.68)), ("v_gold", (0.62, 0.56, 0.50))):
        tint(k, c)
    bubbles()
    z, soft = Zone("Room"), Zone("Furniture")
    building(z, sc)
    sofa_wall(z, sc)
    hanging(z, sc)
    corner = int(sys.argv[sys.argv.index("--corner") + 1]) if "--corner" in sys.argv else 0
    rest_of_room(z, sc)
    if corner or "--garden" in sys.argv or "--tv" in sys.argv:                                                  # the sofa-wall camera stands where the TV unit is
        tv_wall(z, sc)
    furniture(soft, sc)
    finish(sc, [z, soft])
    unpot()
    if "--plain" not in sys.argv:
        throw(sc, [bpy.data.objects["Furniture"]])
    lights(sc)
    if "--tv" in sys.argv:                                                                            # evening scene the other way: soft light from the sofa side
        lamp(sc, "AREA", (9, -9.0, 8.2), 95, (1, 0.90, 0.78), 9, 1.2, (0, -1, -0.12))
    if corner:
        lamp(sc, "AREA", (13.5, -10.2, 9.3), 140, (1, 0.90, 0.79), 15, 6.5, (0, 0, -1))
    # the photo's side of the room, a few steps closer, with the phone held level
    view = "garden" if "--garden" in sys.argv else "tv" if "--tv" in sys.argv else "room"
    eye, look = {1: ((0.45, -3.0, 6.1), (17.5, -11.6)), 2: ((26.3, -4.9, 6.0), (8.0, -13.2)), 3: ((26.3, -18.9, 6.0), (8.5, -4.6)), 4: ((0.6, -17.5, 6.0), (16.4, -3.9))}.get(corner, ((0, 0, 0), (0, 1)))
    a = math.radians(dict(room=13, garden=-16, tv=180)[view]) if not corner else math.atan2(-(look[0] - eye[0]), look[1] - eye[1])
    rot = ((math.cos(a), math.sin(a), 0), (0, 0, -1), (-math.sin(a), math.cos(a), 0))
    VIEWS = dict(room=((13.2, -19.3, 5.1), rot, 800), garden=((13.9, -16.6, 5.2), rot, 900), tv=((8.6, -0.7, 5.2), rot, 1010))
    cam = match_camera(sc, (eye, rot, 690) if corner else VIEWS[view], width, round(width * 0.75))
    cam.data.shift_y = -0.075 if corner else dict(room=0.015, garden=0.035, tv=-0.045)[view]
    if "--save" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--save") + 1], compress=True)
    render(sc, out, samples, {2: 0.1, 3: -0.05}.get(corner, 0.2))
