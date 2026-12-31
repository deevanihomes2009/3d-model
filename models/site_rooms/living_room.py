"""First-floor living area: the sofa wall finished with raised arch mouldings, globe wall lights and one large picture.
python living_room.py OUT.png WIDTH SAMPLES [--save FILE.blend]

Sizes were read from the site photo and checked against the plan. X runs along the sofa wall from the children's-room corner,
Y towards that wall (0 = its face), Z up, all in feet. Kept as built: the long rounded ceiling tray and its inner ring, the
three hanging points, the black slot and downlight holes, the raised strip of ceiling along the sofa wall, black skirting.
Kept from the plan: three 3-seat sofas round a centre table, a side table at each end, planters towards the dining side."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from site_room import FT, add_bevels, bpy, finish, lamp, lux, match_camera, render, start
from luxury import Zone, pillow, place, puff
from mathutils.geometry import tessellate_polygon

HC, HI = 9.79, 10.35                       # false ceiling; ceiling of the strip along the sofa wall
END, RET, GAP = 13.9, 0.52, 2.35           # end of the sofa wall, step back beyond it, width of that strip
LONG, DEEP = 27.0, 19.625
TRAY, RING = (2.6, -16.6, 25.0, -4.4, 2.1), (4.0, -15.2, 23.6, -5.8, 1.8)
MADE = os.path.join(os.environ.get("TMPDIR", "/tmp"), "living_room_maps")

LOOKS = {
    "wall": ((0.69, 0.625, 0.545), 0.72), "mould": ((0.71, 0.645, 0.565), 0.5), "ceil": ((0.80, 0.755, 0.69), 0.85),
    "groove": ((0.16, 0.14, 0.12), 0.8), "blackm": ((0.012, 0.011, 0.010), 0.38, 0.3), "stoneb": ((0.022, 0.020, 0.019), 0.55),
    "skirt": ((1, 1, 1), 0.16, 0, "marquina", 1.8, None, dict(coat=0.3)),
    "opal": ((1.0, 0.80, 0.56), 0.3, 0, None, 1, None, dict(glow=5.5)), "strip": ((1.0, 0.70, 0.42), 1, 0, None, 1, None, dict(glow=7)),
    "track": ((1.0, 0.78, 0.52), 1, 0, None, 1, None, dict(glow=22)),
    "sofa": ((1, 1, 1), 0.92, 0, "linen_ivory", 0.24, "linen_n", dict(sheen=0.35)), "boucle": ((1, 1, 1), 0.95, 0, "boucle_ivory", 0.2, "boucle_n", dict(sheen=0.35)),
    "throw": ((1, 1, 1), 0.95, 0, "linen_grey", 0.16, "linen_n", dict(sheen=0.4)),
    "olive": ((0.115, 0.15, 0.062), 0.55), "olive2": ((0.18, 0.215, 0.105), 0.6), "twig": ((0.12, 0.085, 0.05), 0.8),
    "bowl": ((0.52, 0.47, 0.40), 0.75), "page": ((0.80, 0.77, 0.70), 0.7), "cover": ((0.74, 0.70, 0.62), 0.5),
}


def noise(h, w, power, rng):
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(w) * w, np.fft.fftfreq(h) * h))
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((h, w))) / np.maximum(f, 1) ** power).real
    return (a - a.mean()) / a.std()


def maps():
    """Our own picture (abstract forms in rust, black and bone) and the carved rug."""
    os.makedirs(MADE, exist_ok=True)
    rng = np.random.default_rng(4)
    w, h = 1100, 1600
    im = Image.new("RGB", (w * 2, h * 2), (150, 52, 24))
    d = ImageDraw.Draw(im)
    ink, bone, clay = (22, 18, 17), (228, 212, 186), (196, 96, 48)
    d.ellipse((1180, 260, 1840, 920), fill=clay)
    d.pieslice((260, 1500, 1960, 4300), 180, 360, fill=ink)                         # a dark hill of a vessel
    d.rounded_rectangle((820, 760, 1240, 1800), 200, fill=ink)
    d.ellipse((600, 520, 1300, 1080), fill=ink)
    d.rectangle((300, 2030, 1920, 2440), fill=bone)
    for i in range(5):
        d.ellipse((370 + i * 310, 2075, 590 + i * 310, 2395), fill=ink)
    d.pieslice((420, 2620, 1000, 3420), 180, 360, fill=bone)
    d.pieslice((1180, 2620, 1760, 3420), 180, 360, fill=(150, 52, 24))
    d.ellipse((1340, 1230, 1560, 1480), fill=bone)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im, float)
    wob = noise(h, w, 1.8, rng) * 2.2
    yy, xx = np.mgrid[0:h, 0:w]
    a = a[np.clip(yy + wob, 0, h - 1).astype(int), np.clip(xx + wob[::-1], 0, w - 1).astype(int)]
    a = a * (1 + 0.07 * noise(h, w, 1.3, rng) + 0.05 * noise(h, w, 0.2, rng))[..., None]
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(f"{MADE}/art.png")
    # rug 9' x 10': ribs that sweep round quarter circles, straight ribs in the spare corner
    s = 200
    w, h = 9 * s, 10 * s
    y, x = np.mgrid[0:h, 0:w] / s
    x, y = x + noise(h, w, 2, rng) * 0.012, y + noise(h, w, 2, rng) * 0.012
    r1, r2, r3 = np.hypot(x - 0.0, y - 10), np.hypot(x - 9, y - 4.2), np.hypot(x - 0, y - 0.0)
    f = np.where(r1 < 6.4, r1, np.where((r2 < 5.0) & (y > 4.2 - 5), r2, np.where(r3 < 4.0, r3, y + 0.03)))
    rib = np.clip(0.5 + 1.1 * np.cos(2 * np.pi * f / 0.2), 0, 1)
    edge = np.minimum(np.minimum(np.abs(r1 - 6.4), np.where(r1 > 6.4, np.abs(r2 - 5.0), 9)), 9) < 0.03
    rib = np.where(edge, 0, rib)
    pile = noise(h, w, 0.35, rng)
    hgt = rib * 0.75 + 0.12 * pile
    c = np.array((126, 108, 90)) + (np.array((214, 199, 178)) - np.array((126, 108, 90))) * rib[..., None]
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
    z.box(-1, -DEEP - 1, -0.3, LONG + 1, 2.5, 0, "floor")
    z.box(-0.4, 0, 0, END, 0.6 + RET, 11, "wall")                                    # sofa wall
    z.box(END, RET, 0, LONG + 0.4, 0.6 + RET, 11, "wall")
    z.box(END, -0.05, 9.4, LONG, RET, 11, "wall")                                    # beam over the planters
    z.box(-0.4, -DEEP + 6.25, 0, 0, 0, 11, "wall")                                   # children's room wall
    z.box(-6, -DEEP - 0.4, 0, LONG, -DEEP, 11, "wall")
    z.box(-6, -DEEP, 0, -5.6, 0, 11, "wall")
    z.box(LONG, -DEEP, 0, LONG + 0.4, 1, 11, "wall")
    for q in ((0, -0.035, END, 0), (0, -DEEP + 6.25, 0.035, 0), (END, RET - 0.035, LONG, RET), (END, -0.0, END + 0.035, RET)):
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
    z.box(-0.2, -GAP - 1.0, HI, LONG, 0.6, HI + 0.1, "ceil")
    z.box(0, -GAP - 0.06, HC, LONG, -GAP, HC + 0.2, "ceil")
    z.box(0, -GAP - 0.14, HC + 0.1, LONG, -GAP - 0.09, HC + 0.14, "strip")
    # black slot with four lit lengths, downlights, where the holes are cut
    z.box(9.2, -3.27, HC - 0.012, 16.4, -3.13, HC + 0.01, "blackm")
    for x in (9.9, 11.9, 13.9, 15.5):
        for k in range(6):
            z.turned(x + k * 0.085, -3.2, [(0.001, HC - 0.016), (0.03, HC - 0.016)], "track", 12, caps=False)
        lamp(sc, "SPOT", (x + 0.2, -3.2, HC - 0.05), 42, size=0.03, spot=60, aim=(0, 0.42, -1))
    for x, y in ((1.0, -11.0), (1.3, -3.4), (5.5, -3.4), (20.3, -3.3), (26.0, -10.4), (5.5, -17.6), (12, -17.6)):
        z.turned(x, y, [(0.10, HC - 0.012), (0.14, HC - 0.012), (0.14, HC), (0.10, HC)], "blackm", 24, caps=False)
        z.turned(x, y, [(0.001, HC - 0.004), (0.10, HC - 0.004)], "track", 20, caps=False)
        lamp(sc, "SPOT", (x, y, HC - 0.06), 40, size=0.03, spot=62, aim=(0, 0.25 if y > -4 else 0, -1))


def mould(b, x0, x1, top, r, lo=0.27, n=14):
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
    b.at()
    b.add(v, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(P) - 1) for j in range(m - 1)], "mould", True)


def ball(b, x, y, z, r, key, n=28):
    b.turned(x, y, [(max(r * math.sin(a), 1e-4), z - r * math.cos(a)) for a in np.linspace(0, math.pi, n // 2)], key, n, caps=False)


def wall_light(b, sc, x):
    b.at()
    b.rod((x, -0.24, 3.55), (x, -0.24, 7.35), 0.026, "blackm", 12)
    b.rod((x, -0.24, 4.05), (x, 0, 4.05), 0.022, "blackm", 10)
    b.rod((x, -0.05, 4.05), (x, 0, 4.05), 0.1, "blackm", 24)
    b.rod((x, -0.052, 4.05), (x, -0.049, 4.05), 0.1, "blackm", 24)
    for h in (6.85, 5.9):
        ball(b, x, -0.24, h, 0.235, "opal")
        lamp(sc, "POINT", (x, -0.5, h), 4.2, (1, 0.74, 0.47), 0.07)


def sofa_wall(z, sc):
    for x0, x1, r in ((0.6, 5.85, 0.85), (6.4, 8.05, 0.8), (8.6, 10.25, 0.8), (10.8, 13.35, 0.85)):
        mould(z, x0, x1, 9.05, r)
    for x in (7.225, 9.425):
        wall_light(z, sc, x)
    a, c, lo, hi = 1.62, 4.83, 3.35, 7.95                                           # the picture, 3'-2" x 4'-7"
    for q in ((a - 0.05, lo - 0.05, a, hi + 0.05), (c, lo - 0.05, c + 0.05, hi + 0.05), (a, lo - 0.05, c, lo), (a, hi, c, hi + 0.05)):
        z.box(q[0], -0.14, q[1], q[2], -0.01, q[3], "blackm")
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
    sofa(z, 6.55, -1.72, 7.3, 2.95, "S", cushions=((-2.35, "v_rust", (1.65, 1.35), 0.05, 0.0), (-1.55, "boucle", (1.4, 1.2), -0.06, 0.28)), seed=1)
    sofa(z, 1.65, -7.6, 7.0, 2.95, "E", cushions=((2.2, "v_rust", (1.5, 1.3), -0.05, 0.0), (-2.3, "boucle", (1.45, 1.25), 0.05, 0.0)), seed=40)
    sofa(z, 12.35, -7.0, 6.6, 2.95, "W", cushions=((-2.1, "boucle", (1.5, 1.3), 0.05, 0.0),), seed=80)
    # rug under the group
    sheet(sc, "Rug", [(2.6, -12.3, 0.055), (11.6, -12.3, 0.055), (11.6, -2.3, 0.055), (2.6, -2.3, 0.055)], picture_material("Rug", f"{MADE}/rug.png", 0.97, f"{MADE}/rug_h.png"))
    z.at()
    z.box(2.6, -12.3, 0, 11.6, -2.3, 0.05, "bowl")
    # centre table with a vase of olive, a book and a bowl; a side table at each end of the sofa
    round_table(z, 6.9, -7.3, 1.65, 1.2, 0.72)
    vase(z, 6.2, -6.85, 1.2, 1.05)
    twigs(z, 6.2, -6.85, 2.0, 3)
    z.soft(6.85, -8.15, 1.2, 7.95, -7.35, 1.33, "cover", 0.012, 2)
    z.box(6.87, -8.13, 1.225, 7.96, -7.37, 1.305, "page")
    z.soft(6.95, -8.07, 1.33, 7.85, -7.43, 1.43, "v_rust", 0.012, 2)
    z.turned(7.4, -7.75, [(0.001, 1.43), (0.14, 1.43), (0.3, 1.56), (0.36, 1.68), (0.34, 1.68), (0.27, 1.58), (0.001, 1.5)], "bowl", 40, caps=False)
    round_table(z, 1.45, -1.45, 0.78, 1.65, 0.32)
    round_table(z, 11.55, -1.5, 0.78, 1.65, 0.32)
    vase(z, 11.55, -1.5, 1.65, 0.85)
    twigs(z, 11.55, -1.5, 2.3, 8, 11, 1.5)
    z.soft(1.1, -1.85, 1.65, 1.85, -1.25, 1.75, "cover", 0.012, 2)
    z.turned(1.5, -1.55, [(0.001, 1.75), (0.1, 1.75), (0.2, 1.84), (0.24, 1.93), (0.22, 1.93), (0.001, 1.8)], "bowl", 32, caps=False)
    # planters along the recess towards the dining side
    z.soft(END + 0.25, -0.95, 0, 21.4, RET - 0.06, 1.35, "stoneb", 0.03, 2)
    for i, x in enumerate((15.0, 16.9, 18.8, 20.6)):
        place(z, 1, ("plant.floor-tall", "plant.floor-02")[i % 2], x, -0.25, 1.0, 70 * i, 0.95)


def hanging(z, sc):
    """The three points in the high panel, and the wire that drops by the corner side table."""
    for x in (4.2, 12.3, 20.2):
        y, top = -10.1, HC + 1.18
        z.at()
        z.turned(x, y, [(0.22, top - 0.06), (0.22, top)], "blackm", 28)
        z.rod((x, y, 7.75), (x, y, top), 0.022, "blackm", 10)
        for i, h in enumerate((8.75, 8.3, 7.85)):
            a = 0.5 + i * 2.1
            p, q = (x + 0.85 * math.cos(a), y + 0.85 * math.sin(a), h), (x - 0.85 * math.cos(a), y - 0.85 * math.sin(a), h)
            z.rod(p, q, 0.02, "blackm", 10)
            ball(z, p[0], p[1], h, 0.25, "opal")
            ball(z, q[0], q[1], h, 0.18, "opal")
        lamp(sc, "POINT", (x, y, 8.0), 34, (1, 0.80, 0.57), 0.3)
    x, y = 1.45, -1.3
    z.rod((x, y, 5.35), (x, y, HI), 0.008, "blackm", 6)
    z.turned(x, y, [(0.13, HI - 0.05), (0.13, HI)], "blackm", 24)
    z.rod((x, y, 5.22), (x, y, 5.5), 0.045, "blackm", 14)
    ball(z, x, y, 5.0, 0.27, "opal")
    lamp(sc, "POINT", (x, y - 0.5, 5.0), 7, (1, 0.74, 0.47), 0.08)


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
    warm = (1, 0.73, 0.46)
    lamp(sc, "AREA", (13.8, -4.2, HC + 0.5), 10, warm, 6.5, 0.1, (0, 0, 1))
    lamp(sc, "AREA", (7, -GAP - 0.1, HC + 0.2), 26, warm, 4.2, 0.06, (0, 0.8, 0.25))                  # wash from behind the ceiling edge
    lamp(sc, "AREA", (13.8, -10.5, HC + 1.1), 90, (1, 0.86, 0.70), 5.4, 2.4, (0, 0, -1))              # high panel, lit by its coves
    lamp(sc, "AREA", (24.5, -13.5, 6.0), 210, (1, 0.90, 0.78), 2.2, 2.0, (-1, 0.55, -0.12))           # daylight from the dining side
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
    z, soft = Zone("Room"), Zone("Furniture")
    building(z, sc)
    sofa_wall(z, sc)
    hanging(z, sc)
    furniture(soft, sc)
    finish(sc, [z, soft])
    if "--plain" not in sys.argv:
        throw(sc, [bpy.data.objects["Furniture"]])
    lights(sc)
    # the photo's side of the room, a few steps closer, with the phone held level
    a = math.radians(24.5)
    fwd, right, down = (-math.sin(a), math.cos(a), 0), (math.cos(a), math.sin(a), 0), (0, 0, -1)
    cam = match_camera(sc, ((14.2, -18.9, 4.7), (right, down, fwd), 940), width, round(width * 0.75))
    cam.data.shift_y = 0.03
    if "--save" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--save") + 1], compress=True)
    render(sc, out, samples, 0.1)
