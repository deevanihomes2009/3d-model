"""Furnished 3D floor plans of the villa: ground floor and first floor.

Run in Blender (Text Editor > Run Script). It makes its own scene, "Villa Floor Plans", and replaces
only that scene when run again.

Everything below is in feet, straight from the working plans dated 12-11-2025, and is converted to
metres at the end. x runs along the 34'-4 1/2" frontage, y runs into the plot, y = 0 is the front face
of the building; the plot starts at y = -10. Walls are cut at 7' (door-head height) so each floor can
be looked into; the part above the cut and the ceilings are separate objects.
"""
import json
import math
import os
import random

import bmesh
import bpy
import numpy as np

SCENE, FT, CUT = "Villa Floor Plans", 0.3048, 7.0
HERE = globals().get("HERE") or os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")
RISE = (0.5, 5.5 / 12)                       # risers: 21 x 6" and 25 x 5 1/2"
STOREY = (21 * RISE[0], 25 * RISE[1])        # 10'-6" and 11'-5 1/2"
SLAB = 5 / 12
random.seed(5)
rng = np.random.default_rng(5)


# --- finishes ---------------------------------------------------------------
def cloud(n, sx, sy, power=1.6):
    """Seamless noise 0..1; larger sx or sy stretches it that way."""
    fx, fy = np.meshgrid(np.fft.fftfreq(n) * n * sx, np.fft.fftfreq(n) * n * sy)
    amp = 1 / np.maximum(np.hypot(fx, fy), 1) ** power
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * amp).real
    a = (a - a.mean()) / a.std()
    return np.clip(0.5 + a * 0.2, 0, 1)


def blend(a, c0, c1):
    return np.array(c0) + (np.array(c1) - np.array(c0)) * a[..., None]


def joints(img, nx, ny, px, colour, stagger=False):
    n = img.shape[0]
    h, w = n // ny, n // nx
    for j in range(ny):
        img[j * h:j * h + px] = colour
        off = (w // 2) if stagger and j % 2 else 0
        for i in range(nx):
            x = (i * w + off) % n
            img[j * h:(j + 1) * h, x:x + px] = colour
    return img


def make_textures():
    os.makedirs(TEX, exist_ok=True)
    n, out = 1024, {}
    vein = np.clip(np.abs(cloud(n, 1.6, 0.8, 1.9) - 0.5) * 14, 0, 1) * 0.35 + cloud(n, 1, 1, 1.8) * 0.65
    out["marble"] = joints(blend(vein, (205, 197, 184), (232, 226, 215)), 2, 2, 2, (180, 172, 160))
    wood = np.zeros((n, n, 3))
    grain = blend(cloud(n, 2.2, 0.05, 1.1), (120, 82, 53), (172, 127, 87))
    rows = 8
    for j in range(rows):
        h = n // rows
        wood[j * h:(j + 1) * h] = np.roll(grain, rng.integers(n), 1)[j * h:(j + 1) * h] * rng.uniform(0.9, 1.07)
    for j in range(rows):
        wood[j * n // rows:j * n // rows + 2] = (84, 56, 37)
        x = rng.integers(n)
        wood[j * n // rows:(j + 1) * n // rows, x:x + 2] = (84, 56, 37)
    out["planks"] = wood
    out["veneer"] = blend(cloud(n, 0.05, 1.6, 1.1), (96, 62, 40), (152, 106, 70))
    out["oak"] = blend(cloud(n, 0.05, 1.6, 1.1), (178, 146, 108), (212, 184, 146))
    out["bathfloor"] = joints(blend(cloud(n, 1, 1, 0.9), (140, 141, 139), (168, 168, 164)), 4, 4, 4, (118, 118, 116))
    out["bathwall"] = joints(blend(cloud(n, 1, 1, 1.7), (206, 203, 196), (232, 230, 224)), 2, 4, 3, (184, 181, 174))
    out["parking"] = joints(blend(cloud(n, 1, 1, 0.8), (138, 135, 129), (166, 163, 156)), 4, 4, 5, (112, 109, 104))
    # Herringbone, as hatched on the balconies: bricks of 1 x 2 units, repeating every 4 units
    cells, k = 16, n // 16
    herring = np.zeros((n, n, 3))
    tone = {}
    for i in range(cells):
        for j in range(cells):
            c = (i - j) % 4
            brick, across = ((i - c, j, 0), True) if c < 2 else ((i, j + c - 3, 1), False)
            brick = (brick[0] % cells, brick[1] % cells, brick[2])
            t = tone.setdefault(brick, rng.uniform(0.86, 1.1))
            t = np.full((k, k, 3), (150, 144, 134)) * t
            g = (104, 99, 92)
            if across:
                t[:3], t[-1:] = g, g
                if c == 0:
                    t[:, :3] = g
                else:
                    t[:, -1:] = g
            else:
                t[:, :3], t[:, -1:] = g, g
                if c == 3:
                    t[-1:] = g
                else:
                    t[:3] = g
            herring[j * k:(j + 1) * k, i * k:(i + 1) * k] = t
    out["herringbone"] = herring
    out["granite"] = blend((rng.random((512, 512)) > 0.86) * rng.random((512, 512)), (34, 34, 36), (120, 118, 116))
    paths = {}
    for key, a in out.items():
        paths[key] = os.path.join(TEX, key + ".jpg")
        if os.path.exists(paths[key]):
            continue
        a = np.clip(a / 255, 0, 1).astype(np.float32)
        img = bpy.data.images.new("tex", a.shape[1], a.shape[0])
        img.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2], np.float32)])[::-1].ravel())
        img.filepath_raw, img.file_format = paths[key], "JPEG"
        img.save()
        bpy.data.images.remove(img)
    return paths


# key: (name, colour, roughness, metallic, texture, texture size in metres, opacity)
FINISH = {
    "wall": ("Wall paint - warm white", (0.80, 0.77, 0.71), 0.9, 0), "out": ("Outside paint - ivory", (0.72, 0.68, 0.60), 0.9, 0),
    "cutw": ("Wall, cut", (0.055, 0.055, 0.06), 0.8, 0), "cutc": ("RCC column, cut", (0.33, 0.045, 0.03), 0.8, 0),
    "ceil": ("Ceiling", (0.85, 0.84, 0.81), 0.9, 0), "slab": ("Concrete slab", (0.42, 0.41, 0.39), 0.9, 0),
    "marble": ("Vitrified floor tile, 2 x 2 ft", (1, 1, 1), 0.18, 0, "marble", 1.22), "planks": ("Wooden floor", (1, 1, 1), 0.42, 0, "planks", 1.4),
    "bathfloor": ("Anti-skid bath tile", (1, 1, 1), 0.6, 0, "bathfloor", 1.22), "bathwall": ("Bath wall tile", (1, 1, 1), 0.2, 0, "bathwall", 1.22),
    "herringbone": ("Herringbone balcony tile", (1, 1, 1), 0.7, 0, "herringbone", 1.6), "parking": ("Parking tile", (1, 1, 1), 0.7, 0, "parking", 1.6),
    "veneer": ("Walnut veneer", (1, 1, 1), 0.4, 0, "veneer", 1.0), "oak": ("Oak", (1, 1, 1), 0.45, 0, "oak", 1.0),
    "granite": ("Granite counter", (1, 1, 1), 0.12, 0, "granite", 0.5), "white": ("White laminate", (0.80, 0.79, 0.76), 0.35, 0),
    "ceramic": ("Sanitaryware", (0.86, 0.86, 0.85), 0.08, 0), "steel": ("Brushed steel", (0.56, 0.55, 0.53), 0.3, 1),
    "black": ("Black metal", (0.018, 0.018, 0.02), 0.4, 0.3), "screen": ("TV screen", (0.008, 0.009, 0.012), 0.08, 0),
    "beige": ("Sofa fabric - sand", (0.50, 0.42, 0.32), 0.95, 0), "grey": ("Sofa fabric - grey", (0.23, 0.24, 0.25), 0.95, 0),
    "blue": ("Fabric - deep blue", (0.045, 0.11, 0.19), 0.95, 0), "rust": ("Fabric - rust", (0.40, 0.13, 0.05), 0.95, 0),
    "green": ("Fabric - olive", (0.14, 0.17, 0.07), 0.95, 0), "linen": ("Bed linen", (0.82, 0.80, 0.76), 0.95, 0),
    "rug": ("Rug", (0.47, 0.43, 0.37), 1, 0), "rug2": ("Rug border", (0.24, 0.22, 0.20), 1, 0),
    "glass": ("Clear glass", (0.55, 0.68, 0.70), 0.05, 0, None, 1, 0.22), "mirror": ("Mirror", (0.75, 0.78, 0.79), 0.03, 1),
    "lamp": ("Lamp shade", (0.95, 0.80, 0.56), 0.8, 0), "leaf": ("Leaves", (0.06, 0.16, 0.03), 0.6, 0),
    "leaf2": ("Leaves - light", (0.13, 0.25, 0.05), 0.6, 0), "pot": ("Planter", (0.32, 0.16, 0.10), 0.8, 0),
    "base": ("Base", (0.62, 0.60, 0.56), 1, 0), "gold": ("Brass", (0.70, 0.45, 0.16), 0.3, 1), "water": ("Basin inside", (0.70, 0.74, 0.75), 0.1, 0)}


def make_materials(paths):
    mats = {}
    for key, spec in FINISH.items():
        name, colour, rough, metal = spec[:4]
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (*colour, 1)
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
        mat.diffuse_color = (*colour, 1)
        if len(spec) > 4 and spec[4]:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(paths[spec[4]], check_existing=True)
            uv = nt.nodes.new("ShaderNodeUVMap")
            uv.uv_map = "UVMap"
            nt.links.new(uv.outputs[0], t.inputs[0])
            nt.links.new(t.outputs[0], b.inputs["Base Color"])
        if len(spec) > 6:
            b.inputs["Alpha"].default_value = spec[6]
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
        mats[key] = mat
    return mats


# --- mesh builder -----------------------------------------------------------
class Build:
    """Collects geometry in feet; `at` places furniture by centre, facing N, S, E or W on the plan."""
    TURN = {"S": 0, "E": 1, "N": 2, "W": 3}

    def __init__(self, name):
        self.name, self.v, self.f, self.m, self.smooth, self.keys = name, [], [], [], [], []
        self.o, self.q = (0, 0, 0), 0

    def at(self, x=0, y=0, z=0, face="S"):
        self.o, self.q = (x, y, z), self.TURN[face]
        return self

    def add(self, verts, faces, key, smooth=False):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[self.q]
        n = len(self.v)
        ox, oy, oz = self.o
        self.v += [(ox + x * c - y * s, oy + x * s + y * c, oz + z) for x, y, z in verts]
        if key not in self.keys:
            self.keys.append(key)
        k = self.keys.index(key)
        self.f += [tuple(n + i for i in f) for f in faces]
        self.m += [k] * len(faces)
        self.smooth += [smooth] * len(faces)

    def box(self, x0, y0, z0, x1, y1, z1, key):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        self.add([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
                 [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], key)

    def soft(self, x0, y0, z0, x1, y1, z1, key, r=0.12, seg=3):
        """A box with rounded edges, for cushions, mattresses and sanitaryware."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = ((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0))
        r = min(r, 0.49 * min(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, affect="EDGES", profile=0.5)
        bm.verts.index_update()
        self.add([tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces], key, True)
        bm.free()

    def turned(self, cx, cy, profile, key, n=20, sx=1.0, sy=1.0, caps=True):
        """Lathe a (radius, height) profile; sx, sy squash it into an oval."""
        verts = [(cx + r * sx * math.cos(2 * math.pi * i / n), cy + r * sy * math.sin(2 * math.pi * i / n), z)
                 for r, z in profile for i in range(n)]
        faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
                 for k in range(len(profile) - 1) for i in range(n)]
        self.add(verts, faces, key, True)
        if caps:
            m = (len(profile) - 1) * n
            self.add(verts[:n] + verts[m:], [tuple(range(n))[::-1], tuple(range(n, 2 * n))], key)

    def rod(self, a, b, r, key, n=8):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        ring = [u * math.cos(2 * math.pi * i / n) * r + w * math.sin(2 * math.pi * i / n) * r for i in range(n)]
        self.add([tuple(p + q) for p in (a, b) for q in ring], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], key, True)

    def done(self, col, z=0.0):
        me = bpy.data.meshes.new(self.name)
        co = np.array(self.v, dtype=float) * FT
        me.from_pydata(co.tolist(), [], self.f)
        for k in self.keys:
            me.materials.append(M[k])
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", self.smooth)
        me.update()
        nl, nf = len(me.loops), len(me.polygons)
        lv, nr = np.empty(nl, int), np.empty(nf * 3)
        me.loops.foreach_get("vertex_index", lv)
        me.polygons.foreach_get("normal", nr)
        tot = np.array([len(f) for f in self.f])
        ax = np.repeat(np.abs(nr.reshape(-1, 3)).argmax(1), tot)
        size = np.repeat(np.array([(FINISH[k][5] if len(FINISH[k]) > 5 else 1.0) for k in self.keys])[self.m], tot)
        p = co[lv]
        uv = np.stack([np.where(ax == 0, p[:, 1], p[:, 0]), np.where(ax == 2, p[:, 1], p[:, 2])], 1) / size[:, None]
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
        ob = bpy.data.objects.new(self.name, me)
        ob.location.z = z * FT
        col.objects.link(ob)
        return ob


def solids(b, bands, finish_of, caps):
    """Walls as one clean skin. Each band is (z0, z1, wall rects, column rects, cut-outs)."""
    every = [r for band in bands for rs in band[2:5] for r in rs] + [r["rect"] for r in finish_of]
    xs, ys = (np.unique(np.round([r[i] for r in every for i in ij], 4)) for ij in ((0, 2), (1, 3)))
    cx, cy = (xs[1:] + xs[:-1]) / 2, (ys[1:] + ys[:-1]) / 2

    def mark(rects, value, grid):
        for r in rects:
            grid[np.ix_((cx > r[0]) & (cx < r[2]), (cy > r[1]) & (cy < r[3]))] = value

    room = np.full((len(cx), len(cy)), "out", dtype=object)
    for r in finish_of:
        mark([r["rect"]], r["wall"], room)
    grids = []
    for z0, z1, walls, cols, cuts in bands:
        g = np.zeros((len(cx), len(cy)), int)
        mark(walls, 1, g)
        mark(cuts, 0, g)
        mark(cols, 2, g)
        grids.append(g)
    for (z0, z1, *_), g, above, cap in zip(bands, grids, grids[1:] + [np.zeros_like(grids[0])], caps):
        for axis in (0, 1):
            for side in (-1, 1):
                gg, rr = (g, room) if axis == 0 else (g.T, room.T)
                a, t = (xs, ys) if axis == 0 else (ys, xs)
                for i in range(gg.shape[0]):
                    j = 0
                    while j < gg.shape[1]:
                        def face(j):
                            k = i + side
                            inside = 0 <= k < gg.shape[0]
                            return (rr[k, j] if inside else "out") if gg[i, j] and not (inside and gg[k, j]) else None
                        key, start = face(j), j
                        j += 1
                        if key is None:
                            continue
                        while j < gg.shape[1] and face(j) == key:
                            j += 1
                        p, u0, u1 = a[i + (side > 0)], t[start], t[j]
                        q = [(p, u0, z0), (p, u1, z0), (p, u1, z1), (p, u0, z1)]
                        if axis:
                            q = [(y, x, z) for x, y, z in q]
                        b.add(q, [(0, 1, 2, 3) if (side > 0) != bool(axis) else (3, 2, 1, 0)], key)
        for i in range(len(cx)):
            j = 0
            while j < len(cy):
                k, start = (g[i, j] if not above[i, j] else 0), j
                j += 1
                if not k:
                    continue
                while j < len(cy) and g[i, j] == k and not above[i, j]:
                    j += 1
                b.add([(xs[i], ys[start], z1), (xs[i + 1], ys[start], z1), (xs[i + 1], ys[j], z1), (xs[i], ys[j], z1)],
                      [(0, 1, 2, 3)], {1: "cutw", 2: "cutc"}[k] if cap == "cut" else cap)


def plate(b, rects, holes, z0, z1, top, under="slab"):
    """A floor slab with openings for stair, lift and shaft."""
    xs, ys = (np.unique([r[i] for r in rects + holes for i in ij]) for ij in ((0, 2), (1, 3)))
    cx, cy = (xs[1:] + xs[:-1]) / 2, (ys[1:] + ys[:-1]) / 2
    g = np.zeros((len(cx), len(cy)), bool)
    for rs, val in ((rects, True), (holes, False)):
        for r in rs:
            g[np.ix_((cx > r[0]) & (cx < r[2]), (cy > r[1]) & (cy < r[3]))] = val
    for i in range(len(cx)):
        for j in range(len(cy)):
            if not g[i, j]:
                continue
            x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
            if top:
                b.add([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(0, 1, 2, 3)], top)
            b.add([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], [(3, 2, 1, 0)], under)
            for di, dj, q in ((-1, 0, (x0, y1, x0, y0)), (1, 0, (x1, y0, x1, y1)), (0, -1, (x0, y0, x1, y0)), (0, 1, (x1, y1, x0, y1))):
                a, c = i + di, j + dj
                if not (0 <= a < len(cx) and 0 <= c < len(cy) and g[a, c]):
                    b.add([(q[0], q[1], z0), (q[2], q[3], z0), (q[2], q[3], z1), (q[0], q[1], z1)], [(0, 1, 2, 3)], "slab")


# --- doors and windows ------------------------------------------------------
def door(b, wall, a, c, hinge, swing, key="veneer"):
    """Leaf standing open as drawn. wall = ('x' or 'y', near, far) faces; a..c along it; swing = side it opens to."""
    ax, n0, n1 = wall
    f, t, h = 0.13, 0.13, CUT - 0.12

    def put(u0, v0, z0, u1, v1, z1, k):
        b.at().box(*((u0, v0, z0, u1, v1, z1) if ax == "y" else (v0, u0, z0, v1, u1, z1)), k)
    for u in (a, c - f):
        put(u, n0 - 0.04, 0, u + f, n1 + 0.04, CUT - 0.01, "veneer")
    put(a, n0 - 0.04, h, c, n1 + 0.04, CUT - 0.01, "veneer")
    face, out = (n1 + 0.04, 1) if swing > 0 else (n0 - 0.04, -1)
    u0 = a + f if hinge == "a" else c - f - t
    leaf = c - a - 2 * f
    put(u0, face, 0.04, u0 + t, face + out * leaf, h, key)
    e = face + out * (leaf - 0.25)
    put(u0 - 0.13, e - 0.2, 3.2, u0 + t + 0.13, e + 0.1, 3.27, "steel")


def window(b, wall, a, c, sill, leaves=2, curtain=0, frame="black"):
    """Glazing in an opening; curtain = side of the wall (-1 or 1) to hang one on."""
    ax, n0, n1 = wall
    m, f = (n0 + n1) / 2, 0.14

    def put(u0, v0, z0, u1, v1, z1, k):
        b.at().box(*((u0, v0, z0, u1, v1, z1) if ax == "y" else (v0, u0, z0, v1, u1, z1)), k)
    z0, z1 = sill + 0.01, CUT - 0.02
    for u in (a, c - f):
        put(u, m - 0.1, z0, u + f, m + 0.1, z1, frame)
    for z in (z0, z1 - f):
        put(a + f, m - 0.1, z, c - f, m + 0.1, z + f, frame)
    w = (c - a) / leaves
    for i in range(1, leaves):
        put(a + i * w - 0.06, m - 0.08, z0 + f, a + i * w + 0.06, m + 0.08, z1 - f, frame)
    put(a + f, m - 0.015, z0 + f, c - f, m + 0.015, z1 - f, "glass")
    if curtain:
        y = (n1 + 0.22) if curtain > 0 else (n0 - 0.22)
        for lo, hi in ((a - 0.2, a + (c - a) * 0.17), (c - (c - a) * 0.17, c + 0.2)):
            k = max(3, int((hi - lo) / 0.17))
            for i in range(k):
                u = lo + (hi - lo) * i / k
                put(u, y - 0.05 - 0.07 * (i % 2), max(0.08, sill - 0.5), u + (hi - lo) / k, y + 0.05 - 0.07 * (i % 2), CUT - 0.05, "linen")


# --- furniture (each faces S = towards the road before turning) ----------------
def rug(b, x0, y0, x1, y1):
    b.at().box(x0, y0, 0.05, x1, y1, 0.085, "rug2")
    b.at().box(x0 + 0.25, y0 + 0.25, 0.06, x1 - 0.25, y1 - 0.25, 0.10, "rug")


def sofa(b, x0, y0, x1, y1, face, seats, key="beige", cushion="blue"):
    w, d = (x1 - x0, y1 - y0) if face in "NS" else (y1 - y0, x1 - x0)
    b.at((x0 + x1) / 2, (y0 + y1) / 2, 0.05, face)
    arm, h, k = 0.42, d / 2, w / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(sx * (k - 0.25) - 0.06, sy * (h - 0.25) - 0.06, 0, sx * (k - 0.25) + 0.06, sy * (h - 0.25) + 0.06, 0.32, "veneer")
        b.soft(sx * k, -h, 0.3, sx * (k - arm), h, 1.95, key, 0.13)
    b.soft(-k + arm * 0.8, -h + 0.05, 0.3, k - arm * 0.8, h, 0.95, key, 0.06)
    b.soft(-k + arm * 0.8, h - 0.55, 0.6, k - arm * 0.8, h, 2.55, key, 0.15)
    s = (w - 2 * arm) / seats
    for i in range(seats):
        u = -k + arm + i * s
        b.soft(u + 0.02, -h - 0.02, 0.92, u + s - 0.02, h - 0.5, 1.45, key, 0.13)
        b.soft(u + 0.05, h - 0.95, 1.38, u + s - 0.05, h - 0.42, 2.62, key, 0.18)
    for u in ((-k + arm + 0.12, k - arm - 1.22) if seats > 1 else ()):
        b.soft(u, h - 1.25, 1.42, u + 1.1, h - 0.88, 2.45, cushion, 0.16)


def table(b, x0, y0, x1, y1, h=1.35, top="veneer", leg="black", shelf=False):
    b.at(0, 0, 0.09)
    b.soft(x0, y0, h - 0.12, x1, y1, h, top, 0.03, 2)
    for x in (x0 + 0.1, x1 - 0.22):
        for y in (y0 + 0.1, y1 - 0.22):
            b.box(x, y, 0, x + 0.12, y + 0.12, h - 0.12, leg)
    if shelf:
        b.box(x0 + 0.12, y0 + 0.12, 0.35, x1 - 0.12, y1 - 0.12, 0.42, leg)
    if h < 1.6:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        b.box(cx - 0.45, cy - 0.3, h, cx + 0.25, cy + 0.25, h + 0.08, "rust")
        b.turned(cx + 0.45, cy + 0.3, [(0.1, h), (0.2, h + 0.15), (0.16, h + 0.35), (0.09, h + 0.5)], "ceramic", 14)


def lamp(b, x, y, z):
    b.at(x, y, z)
    b.turned(0, 0, [(0.2, 0), (0.2, 0.05), (0.05, 0.1), (0.04, 0.75)], "gold", 14)
    b.turned(0, 0, [(0.36, 0.7), (0.26, 1.3)], "lamp", 18)


def side_table(b, x0, y0, x1, y1, light=True):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    b.at()
    b.box(x0 + 0.08, y0 + 0.08, 0.1, x1 - 0.08, y1 - 0.08, 1.55, "veneer")
    b.soft(x0, y0, 1.55, x1, y1, 1.67, "granite", 0.03, 2)
    if light:
        lamp(b, cx, cy, 1.67)


def bed(b, x0, y0, x1, y1, face, key="blue"):
    """Double bed; `face` is the way the foot points."""
    w, d = (x1 - x0, y1 - y0) if face in "NS" else (y1 - y0, x1 - x0)
    b.at((x0 + x1) / 2, (y0 + y1) / 2, 0.05, face)
    k, h = w / 2, d / 2
    b.box(-k + 0.15, -h + 0.25, 0, k - 0.15, h - 0.2, 0.3, "black")
    b.soft(-k, -h, 0.3, k, h, 0.85, "veneer", 0.05, 2)
    b.soft(-k - 0.05, h - 0.32, 0.2, k + 0.05, h, 3.7, "beige", 0.1)
    for i in range(1, 4):
        u = -k + w * i / 4
        b.box(u - 0.015, h - 0.345, 0.95, u + 0.015, h - 0.31, 3.6, "rug2")
    b.soft(-k + 0.1, -h + 0.1, 0.8, k - 0.1, h - 0.3, 1.55, "linen", 0.17)
    b.soft(-k + 0.02, -h + 0.02, 0.98, k - 0.02, h - 2.3, 1.72, "linen", 0.17)
    b.soft(-k - 0.01, -h - 0.01, 0.93, k + 0.01, -h + 2.1, 1.77, key, 0.18)
    for s in (-1, 1):
        u = s * w / 4
        b.soft(u - w * 0.21, h - 1.75, 1.55, u + w * 0.21, h - 0.42, 2.05, "linen", 0.2)
        b.soft(u - w * 0.15, h - 2.05, 1.62, u + w * 0.15, h - 1.35, 2.2, key, 0.2)


def wardrobe(b, x0, y0, x1, y1, face, key="oak", h=6.95):
    w, d = (x1 - x0, y1 - y0) if face in "NS" else (y1 - y0, x1 - x0)
    b.at((x0 + x1) / 2, (y0 + y1) / 2, 0.05, face)
    n = max(2, round(w / 1.9))
    b.box(-w / 2, -d / 2 + 0.07, 0, w / 2, d / 2, h, key)
    s = w / n
    for i in range(n):
        u = -w / 2 + i * s
        b.box(u + 0.02, -d / 2, 0.25, u + s - 0.02, -d / 2 + 0.07, h - 0.03, key)
        g = u + (s - 0.14 if i % 2 == 0 else 0.09)
        b.box(g, -d / 2 - 0.05, 2.8, g + 0.05, -d / 2, 4.2, "black")


def tv(b, x0, y0, x1, y1, face):
    w, d = (x1 - x0, y1 - y0) if face in "NS" else (y1 - y0, x1 - x0)
    b.at((x0 + x1) / 2, (y0 + y1) / 2, 0.05, face)
    b.box(-w / 2, d / 2 - 0.1, 0, w / 2, d / 2, 6.6, "veneer")
    b.soft(-w / 2, -d / 2, 0.55, w / 2, d / 2 - 0.1, 1.45, "white", 0.03, 2)
    n = max(2, round(w / 1.8))
    for i in range(1, n):
        b.box(-w / 2 + w * i / n - 0.01, -d / 2 - 0.01, 0.6, -w / 2 + w * i / n + 0.01, -d / 2 + 0.02, 1.4, "rug2")
    t = min(w * 0.82, 5.0)
    b.box(-t / 2, d / 2 - 0.28, 2.5, t / 2, d / 2 - 0.1, 2.5 + t * 0.565, "screen")


def chair(b, x, y, face, z=0.05):
    b.at(x, y, z, face)
    for sx in (-0.62, 0.52):
        for sy in (-0.62, 0.55):
            b.box(sx, sy, 0, sx + 0.1, sy + 0.1, 1.4 if sy < 0 else 2.95, "veneer")
    b.soft(-0.68, -0.68, 1.38, 0.68, 0.62, 1.62, "beige", 0.09, 2)
    b.soft(-0.64, 0.5, 1.95, 0.64, 0.68, 3.0, "beige", 0.08, 2)


def stool(b, x, y):
    b.at(x, y, 0.05)
    b.turned(0, 0, [(0.55, 0), (0.55, 0.05), (0.08, 0.1), (0.08, 2.1)], "steel", 18)
    b.turned(0, 0, [(0.5, 2.1), (0.62, 2.18), (0.62, 2.34), (0.5, 2.42)], "rust", 18)


def counter(b, x0, y0, x1, y1, face, key="white", h=2.85):
    """Base cabinets under a granite top, doors on the `face` side."""
    b.at()
    e = {"S": (0, -1), "N": (0, 1), "E": (1, 0), "W": (-1, 0)}[face]
    k = 0.12
    b.box(x0 + (k if e[0] < 0 else 0), y0 + (k if e[1] < 0 else 0), 0.3, x1 - (k if e[0] > 0 else 0), y1 - (k if e[1] > 0 else 0), h - 0.1, key)
    b.box(x0 + (0.3 if e[0] < 0 else 0), y0 + (0.3 if e[1] < 0 else 0), 0.05, x1 - (0.3 if e[0] > 0 else 0), y1 - (0.3 if e[1] > 0 else 0), 0.3, "black")
    b.box(x0, y0, h - 0.1, x1, y1, h, "granite")
    a0, a1 = (x0, x1) if e[1] else (y0, y1)
    n = max(1, round((a1 - a0) / 1.6))
    f = {"S": y0 + k, "N": y1 - k, "E": x1 - k, "W": x0 + k}[face]
    for i in range(n):
        u0, u1 = a0 + (a1 - a0) * i / n + 0.02, a0 + (a1 - a0) * (i + 1) / n - 0.02
        for lo, hi, m in ((0.33, h - 0.32, key), (h - 0.3, h - 0.27, "steel")):
            g = f + (e[0] + e[1]) * 0.05
            b.box(*((u0, f, lo, u1, g, hi) if e[1] else (f, u0, lo, g, u1, hi)), m)


def tap(b, x, y, z, dx, dy, h=0.9):
    b.at(x, y, z)
    b.rod((0, 0, 0), (0, 0, h), 0.045, "steel")
    b.rod((0, 0, h), (dx, dy, h), 0.04, "steel")
    b.rod((dx, dy, h), (dx, dy, h - 0.12), 0.035, "steel")


def sink(b, x0, y0, x1, y1, z, tx):
    b.at()
    b.box(x0, y0, z, x1, y1, z + 0.03, "steel")
    m = (y0 + y1) / 2
    for a, c in ((y0 + 0.12, m - 0.06), (m + 0.06, y1 - 0.12)):
        b.box(x0 + 0.12, a, z + 0.03, x1 - 0.12, c, z + 0.035, "black")
    tap(b, tx, m, z, 0.5 if tx < (x0 + x1) / 2 else -0.5, 0)


def basin(b, x0, y0, x1, y1, face, mirror=True):
    """Counter with a round basin; the wall is behind it."""
    counter(b, x0, y0, x1, y1, face, "veneer", 2.75)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = min(0.72, 0.42 * min(x1 - x0, y1 - y0))
    b.at(cx, cy, 2.75, face)
    b.turned(0, 0, [(r * 0.6, 0), (r, 0.42), (r * 0.93, 0.43), (r * 0.55, 0.14)], "ceramic", 24)
    b.turned(0, 0, [(r * 0.56, 0.12), (r * 0.56, 0.15)], "water", 20)
    w, d = (x1 - x0, y1 - y0) if face in "NS" else (y1 - y0, x1 - x0)
    b.rod((0, d / 2 - 0.12, 0), (0, d / 2 - 0.12, 0.85), 0.045, "steel")
    b.rod((0, d / 2 - 0.12, 0.85), (0, d / 2 - 0.55, 0.85), 0.04, "steel")
    if mirror:
        m = min(w * 0.42, 1.3)
        b.soft(-m, d / 2 - 0.06, 0.95, m, d / 2 - 0.01, 3.7, "mirror", 0.02, 1)


def wc(b, x, y, face):
    """Wall-hung closet with cistern panel; x, y is the middle of its back edge on the wall."""
    b.at(x, y, 0.05, face)
    b.soft(-0.75, -0.42, 0, 0.75, -0.01, 3.4, "white", 0.03, 2)
    b.box(-0.35, -0.45, 2.75, 0.35, -0.42, 3.1, "steel")
    b.turned(0, -1.25, [(0.36, 0.35), (0.56, 0.95), (0.62, 1.28)], "ceramic", 24, 1.0, 1.35)
    b.box(-0.45, -1.2, 0.5, 0.45, -0.42, 1.28, "ceramic")
    b.turned(0, -1.22, [(0.63, 1.28), (0.65, 1.34), (0.62, 1.42)], "white", 24, 1.0, 1.32)


def squat_pan(b, x, y):
    b.at(x, y, 0.05)
    b.soft(-0.95, -0.62, 0, 0.95, 0.62, 0.12, "ceramic", 0.05, 2)
    b.turned(0.05, 0, [(0.3, 0.121), (0.3, 0.13)], "water", 20, 2.0, 1.0)
    for s in (-1, 1):
        b.box(-0.35, s * 0.47 - 0.11, 0.12, 0.55, s * 0.47 + 0.11, 0.17, "ceramic")


def shower(b, x, y, face, glass=None):
    b.at(x, y, 0, face)
    b.rod((0, -0.08, 3.4), (0, -0.08, 6.7), 0.035, "steel")
    b.rod((0, -0.08, 6.7), (0, -1.1, 6.7), 0.035, "steel")
    b.turned(0, -1.1, [(0.42, 6.6), (0.42, 6.66)], "steel", 20)
    b.box(-0.3, -0.14, 3.35, 0.3, -0.01, 3.55, "steel")
    b.at()
    if glass:
        x0, y0, x1, y1 = glass
        b.box(x0, y0, 0.05, x1, y1, 6.6, "glass")
        b.box(x0 - 0.01, y0 - 0.02, 6.6, x1 + 0.01, y1 + 0.02, 6.68, "steel")


def shelves(b, x0, y0, x1, y1, face, things=True):
    b.at()
    for z in (1.2, 2.7, 4.2, 5.7):
        b.box(x0, y0, z, x1, y1, z + 0.08, "oak")
        n = int(max(x1 - x0, y1 - y0) / 0.75)
        for i in range(n if things else 0):
            if random.random() < 0.72:
                t, h = (i + 0.5) / n, random.uniform(0.45, 1.0)
                x, y = (x0 + (x1 - x0) * t, (y0 + y1) / 2) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2, y0 + (y1 - y0) * t)
                b.box(x - 0.27, y - 0.3, z + 0.08, x + 0.27, y + 0.3, z + 0.08 + h, random.choice(("white", "beige", "rust", "oak", "grey")))


def plant(b, x, y, z, h=2.6, pot=True, spread=1.0, n=16):
    b.at(x, y, z)
    if pot:
        b.turned(0, 0, [(0.38, 0), (0.55, 0.95), (0.48, 0.96), (0.46, 0.85)], "pot", 18)
        z0 = 0.85
    else:
        z0 = 0
    for i in range(n):
        t, lean, r = i * 2.4 + random.uniform(-0.3, 0.3), random.uniform(0.25, 1.0) * spread, random.uniform(0.7, 1.1)
        c, s, pts = math.cos(t), math.sin(t), []
        for k in range(7):
            u = k / 6
            out, up = lean * u * h * 0.55, z0 + h * r * (u - 0.45 * lean * u * u)
            wide = 0.24 * math.sin(math.pi * min(1, u * 0.9 + 0.1)) * h / 2.6
            pts += [(c * out - s * wide, s * out + c * wide, up), (c * out, s * out, up - 0.05), (c * out + s * wide, s * out - c * wide, up)]
        quads = [q for k in range(6) for q in ((3 * k, 3 * k + 1, 3 * k + 4, 3 * k + 3), (3 * k + 1, 3 * k + 2, 3 * k + 5, 3 * k + 4))]
        b.add(pts, quads + [f[::-1] for f in quads], "leaf" if i % 3 else "leaf2", True)


def railing(b, pts, h=3.3):
    b.at()
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        for z, r in ((h, 0.09), (h - 0.35, 0.05), (0.3, 0.05)):
            b.rod((xa, ya, z), (xb, yb, z), r, "steel" if r > 0.08 else "black")
        n = max(1, round(L / 0.42))
        for i in range(n + 1):
            x, y = xa + (xb - xa) * i / n, ya + (yb - ya) * i / n
            b.rod((x, y, 0), (x, y, h - (0 if i % 8 == 0 else 0.35)), 0.06 if i % 8 == 0 else 0.028, "black", 6)


def lift(b):
    x0, y0, x1, y1 = 28.375, 40.5, 33.625, 45.75
    b.at()
    b.box(x0 + 0.45, y0 + 0.3, 0.02, x1 - 0.3, y1 - 0.3, 0.08, "granite")
    for q in ((x0 + 0.45, y0 + 0.3, x1 - 0.3, y0 + 0.38), (x0 + 0.45, y1 - 0.38, x1 - 0.3, y1 - 0.3), (x1 - 0.38, y0 + 0.38, x1 - 0.3, y1 - 0.38)):
        b.box(q[0], q[1], 0.08, q[2], q[3], 6.9, "steel")
    b.box(x1 - 0.42, y0 + 1.2, 2.6, x1 - 0.38, y1 - 1.2, 6.5, "mirror")
    b.rod((x1 - 0.55, y0 + 0.8, 3), (x1 - 0.55, y1 - 0.8, 3), 0.05, "steel")
    for y in (41.4, 43.75):
        b.box(27.95, y, 0.05, 28.05, y + 0.25, 6.95, "steel")
    b.box(27.56, 44.3, 3.4, 27.625, 44.6, 4.1, "steel")


def stair(low, high, first, rise, extra):
    """One storey of the stair around its 5'-6" well. `first` = treads before the first corner,
    `extra` = treads on the last flight. Steps above the 7' cut go to the upper object."""
    T, x0, x1, y0, y1 = 11 / 12, 24.625, 30.125, 30.75, 36.25
    steps = [(x1 - T * (first - i), y1, x1 - T * (first - i - 1), 39.75) for i in range(first)]
    steps += [(x1, y1, 33.625, 39.75)] + [(x1, y1 - T * (i + 1), 33.625, y1 - T * i) for i in range(6)] + [(x1, 27.25, 33.625, y0)]
    steps += [(x1 - T * (i + 1), 27.25, x1 - T * i, y0) for i in range(6)] + [(21.125, 27.25, x0, y0)]
    steps += [(21.125, y0 + T * i, x0, y0 + T * (i + 1)) for i in range(extra)]
    for i, (a, c, d, e) in enumerate(steps):
        z = rise * (i + 1)
        b = low if z <= CUT + 0.01 else high
        b.at().box(a, c, z - rise - 0.32 if i else 0, d, e, z - 0.08, "wall")
        b.box(a - (0.05 if d - a < 1 else 0), c - (0.05 if e - c < 1 else 0), z - 0.08, d + (0.05 if d - a < 1 else 0), e + (0.05 if e - c < 1 else 0), z, "granite")
    # Handrail on the well side
    n = len(steps)
    path = [(x1 - T * (first - 0.5), y1 + 0.12, 1), (x1 + 0.12, y1 + 0.12, first + 1), (x1 + 0.12, y0 - 0.12, first + 8),
            (x0 - 0.12, y0 - 0.12, first + 15), (x0 - 0.12, y0 + T * (extra - 0.5), n)]
    for (xa, ya, na), (xb, yb, nb) in zip(path, path[1:]):
        k = max(2, nb - na)
        pts = [(xa + (xb - xa) * i / k, ya + (yb - ya) * i / k, rise * (na + (nb - na) * i / k)) for i in range(k + 1)]
        for p, q in zip(pts, pts[1:]):
            b = low if max(p[2], q[2]) <= CUT + 0.01 else high
            b.at().rod((p[0], p[1], p[2] + 3), (q[0], q[1], q[2] + 3), 0.075, "veneer")
            b.rod((q[0], q[1], q[2] - 0.05), (q[0], q[1], q[2] + 3), 0.035, "black", 6)


# --- the plans --------------------------------------------------------------
def R(floor, name, size, x0, y0, x1, y1, finish, wall="wall", view=None):
    return dict(floor=floor, name=name, size=size, rect=(x0, y0, x1, y1), finish=finish, wall=wall, view=view)


ROOMS = [
    R(0, "Parking", "19'-7½\" × 61'-10½\"", 0.75, -9.25, 20.375, 74.5, "parking", "out"),
    R(0, "Front garden strip", "13'-3\" × 5'-0\"", 20.375, -9.25, 33.625, -5, "parking", "out"),
    R(0, "Drawing room", "13'-3\" × 12'-1½\"", 20.375, -5, 33.625, 7.125, "marble"),
    R(0, "Bedroom (front)", "12'-10½\" × 13'-1½\"", 20.75, 7.5, 33.625, 20.625, "planks"),
    R(0, "Toilet (front)", "12'-10½\" × 5'-10½\"", 20.75, 21, 33.625, 26.875, "bathfloor", "bathwall"),
    R(0, "Shaft", "3'-9\" × 4'-0\"", 29.875, 19.375, 33.625, 23.375, "slab", "out"),
    R(0, "Staircase and lift lobby", "12'-6\" wide", 21.125, 27.25, 33.625, 45.75, "marble"),
    R(0, "Lift", "5'-3\" × 5'-3\"", 28.375, 40.5, 33.625, 45.75, "granite", "out"),
    R(0, "Store", "5'-9\" × 6'-0\"", 20.75, 46.5, 26.5, 52.5, "marble"),
    R(0, "Toilet (rear)", "6'-9\" × 6'-0\"", 26.875, 46.5, 33.625, 52.5, "bathfloor", "bathwall"),
    R(0, "Bedroom (rear)", "16'-3\" × 12'-0\"", 17.375, 52.875, 33.625, 64.875, "planks"),
    R(0, "Pantry", "8'-0\" × 4'-7½\"", 25.625, 65.25, 33.625, 69.875, "marble"),
    R(1, "Kids room", "13'-0\" × 17'-0\"", 0.75, 7, 13.75, 24.125, "planks"),
    R(1, "Kids balcony", "8'-9\" deep", 0, -1.75, 7.375, 6.625, "herringbone", "out"),
    R(1, "Master bedroom", "13'-0\" × 17'-0\"", 14.125, 0.375, 26.75, 19, "planks"),
    R(1, "Front balcony", "22'-0\" × 7'-4½\"", 12.375, -5.75, 34.375, 1.625, "herringbone", "out"),
    R(1, "Kids toilet", "6'-0\" × 9'-0\"", 7.75, -2.25, 13.75, 6.625, "bathfloor", "bathwall"),
    R(1, "Dressing", "6'-6\" × 9'-0\"", 27.125, 10, 33.625, 19, "planks"),
    R(1, "Master toilet", "6'-6\" × 9'-3\"", 27.125, 0.375, 33.625, 9.625, "bathfloor", "bathwall"),
    R(1, "Common toilet", "12'-6\" × 7'-6\"", 21.125, 19.375, 33.625, 26.875, "bathfloor", "bathwall"),
    R(1, "Shaft", "3'-9\" × 4'-0\"", 29.875, 19.375, 33.625, 23.5, None, "out"),
    R(1, "Lobby and dining", "19'-7½\" × 27'-0\"", 0.75, 24.5, 20.375, 51.5, "marble"),
    R(1, "Passage", "6'-3\" wide", 14.125, 19.375, 20.375, 24.5, "marble"),
    R(1, "Staircase", "12'-6\" × 12'-6\"", 21.125, 27.25, 33.625, 39.75, None),
    R(1, "Lift lobby", "6'-6\" wide", 21.125, 39.75, 27.625, 45.75, "marble"),
    R(1, "Lift", "5'-3\" × 5'-3\"", 28.375, 40.5, 33.625, 45.75, None, "out"),
    R(1, "Bedroom (rear)", "16'-3\" × 13'-0\"", 0.75, 51.875, 17, 64.875, "planks"),
    R(1, "Kitchen", "10'-4½\" × 18'-4½\"", 23.25, 46.5, 33.625, 64.875, "marble"),
    R(1, "Kitchen store", "5'-6\" × 9'-9\"", 17.375, 55.125, 22.875, 64.875, "marble"),
    R(1, "Kitchen passage", "", 17.375, 46.5, 23.25, 54.75, "marble"),
    R(1, "Rear balcony", "5'-0\" wide", 0, 65.25, 34.375, 70.25, "herringbone", "out")]

C_COMMON = [(0, 0, 1, 2), (20.375, 0, 21.375, 2), (33.375, 0, 34.375, 2),                    # C1 12" x 24"
            (0, 19, .75, 21), (20.375, 19, 21.125, 21), (33.625, 19, 34.375, 21), (0, 36.125, .75, 38.125),    # C2 9" x 24"
            (0, 64.5, 2, 65.25), (17, 63.75, 17.75, 65.25), (32.375, 64.5, 34.375, 65.25),
            (0, 51.5, .75, 53), (17, 51.5, 17.75, 53), (33.625, 51.5, 34.375, 53), (20.375, 45.75, 21.875, 46.5),  # C3 9" x 18"
            (33.625, 39.75, 34.375, 41.25), (20.375, 26.5, 21.125, 28), (33.625, 26.5, 34.375, 28)]
CORE = [(20.375, 26.5, 21.125, 46.5), (20.375, 26.875, 34, 27.25), (27.625, 39.75, 34, 40.5), (27.625, 39.75, 28.375, 46.5),
        (20.375, 45.75, 34, 46.5), (0, 0, .75, 65.25), (33.625, 0, 34.375, 65.25), (29.5, 19, 29.875, 23.75)]
WALLS = (CORE + [(20.375, 7.125, 20.75, 26.5), (20.375, 7.125, 34, 7.5), (20.375, 20.625, 29.875, 21), (29.5, 19, 34, 19.375),
                 (29.5, 23.375, 34, 23.75), (20.375, 46.5, 20.75, 52.5), (26.5, 46.5, 26.875, 52.5), (17, 52.5, 34, 52.875),
                 (17, 52.5, 17.375, 65.25), (17, 64.875, 34, 65.25), (25.25, 65.25, 25.625, 70.25), (25.25, 69.875, 34.375, 70.25),
                 (33.625, 65.25, 34.375, 70.25)],
         CORE + [(0, 64.875, 34.375, 65.25), (0, 51.5, 17.375, 51.875), (17, 51.5, 17.375, 65.25), (17.375, 54.75, 23.25, 55.125),
                 (22.875, 51.5, 23.25, 59.2), (20.375, 19, 21.125, 27.25), (29.5, 23.5, 34, 23.875), (13.75, 19, 34, 19.375),
                 (13.75, 1.625, 14.125, 24.5), (0, 24.125, 14.125, 24.5), (13.75, 1.625, 21, 2), (21, 0, 34, .375),
                 (26.75, 0, 27.125, 19.375), (0, 6.625, 14.125, 7), (7.375, -2.625, 7.75, 7), (7.375, -2.625, 14.125, -2.25),
                 (13.75, -2.625, 14.125, 2), (26.75, 9.625, 34, 10)])
# openings: (rect, sill)
OPEN = ([((20, 23.6, 21, 26.3), 0), ((20, 15.2, 21, 18.4), 0), ((20, 8, 21, 11), 3.1), ((20.3, 40.3, 21.2, 44), 0), ((27.5, 41.4, 28.5, 44), 0),
         ((20.3, 46.7, 20.8, 49.2), 0), ((27.5, 52.4, 30.2, 52.95), 0), ((16.9, 53.1, 17.5, 56.2), 0), ((18.2, 64.8, 24.6, 65.3), 3.1),
         ((25.2, 65.4, 25.7, 68.1), 0), ((30.2, 23.3, 32, 23.8), 3.1)],
        [((20.3, 40.2, 21.2, 44.6), 0), ((27.5, 41.4, 28.5, 44), 0), ((13.9, 51.4, 16.9, 51.95), 0), ((3.2, 64.8, 5.1, 65.3), 3.1),
         ((10.9, 64.8, 16.5, 65.3), 3.1), ((20.1, 64.8, 22.8, 65.3), 0), ((23.3, 64.8, 26, 65.3), 3.1), ((30, 64.8, 32.1, 65.3), 3.1),
         ((13.7, 20.7, 14.2, 23.9), 0), ((14.4, 18.9, 17.7, 19.4), 0), ((20.3, 21.8, 21.2, 24.6), 0), ((29.4, 21.3, 29.95, 23.2), 3.1),
         ((14.7, 1.5, 17.8, 2.1), 0), ((17.8, 1.5, 20.375, 2.1), 1.5), ((21.5, -.1, 26.6, .4), 1.5), ((29.9, -.1, 32.4, .4), 3.1),
         ((.75, 6.6, 7.2, 7.1), 0), ((8.2, 6.6, 10.7, 7.1), 0), ((7.3, -1.2, 7.8, 1.1), 3.1), ((26.7, 14.3, 27.2, 17), 0),
         ((28.4, 9.6, 31, 10.05), 0)])
VOIDS = [(24.625, 27.25, 33.625, 36.25), (27.375, 36.25, 33.625, 39.75), (21.125, 27.25, 24.625, 30.75 + 4 * 11 / 12),
         (28.375, 40.5, 33.625, 45.75), (29.875, 19.375, 33.625, 23.5)]
SLAB1 = [(0, 0, 34.375, 65.25), (0, -1.9, 7.75, 0), (7.375, -2.625, 14.125, 0), (12.375, -5.75, 34.375, 0), (0, 65.25, 34.375, 70.25)]


def ground_furniture(b):
    rug(b, 24.6, -2.6, 31.4, 5.4)
    sofa(b, 25.4, 4.85, 30, 7.05, "S", 2, "beige", "blue")
    sofa(b, 31.15, -1.9, 33.5, 4.5, "W", 3, "beige", "blue")
    sofa(b, 25.4, -4.5, 30, -2.3, "N", 2, "beige", "blue")
    side_table(b, 31.4, 5.3, 32.9, 6.8)
    side_table(b, 31.4, -4.1, 32.9, -2.6)
    table(b, 26.4, -0.5, 29.1, 2.9, 1.3, "granite")
    # Front bedroom
    bed(b, 27.4, 10.2, 33.55, 16.2, "W", "blue")
    side_table(b, 32, 16.35, 33.55, 17.8)
    side_table(b, 32, 8.6, 33.55, 10.05)
    wardrobe(b, 21.2, 19.05, 29.4, 20.6, "S")
    tv(b, 20.8, 7.7, 21.95, 14.9, "E")
    rug(b, 24.4, 9.4, 30, 17)
    # Front toilet
    basin(b, 20.8, 21.05, 25, 22.9, "N")
    wc(b, 29.48, 22.35, "W")
    shower(b, 33.6, 25.3, "W", (30.2, 23.8, 30.24, 26.85))
    # Staircase hall
    b.at()
    b.box(21.9, 45.05, 0.05, 27.5, 45.72, 2.6, "veneer")
    for i in range(4):
        b.box(21.95 + i * 1.39, 45.0, 0.2, 23.28 + i * 1.39, 45.05, 2.5, "oak")
    b.box(22.4, 45.6, 3.6, 24.6, 45.74, 6.2, "white")
    b.box(22.5, 45.56, 3.7, 24.5, 45.6, 6.1, "grey")
    plant(b, 22.1, 37.6, 0.05, 2.7)
    # Store and rear toilet
    shelves(b, 20.8, 50.9, 26.45, 52.45, "S")
    basin(b, 26.92, 46.55, 29.9, 48.1, "N")
    wc(b, 33.6, 50.9, "W")
    shower(b, 33.6, 48, "W", (31.4, 49.5, 33.6, 49.54))
    # Rear bedroom
    bed(b, 22.7, 58.6, 28.8, 64.8, "S", "rust")
    side_table(b, 21.1, 63.3, 22.6, 64.8)
    side_table(b, 28.9, 63.3, 30.4, 64.8)
    wardrobe(b, 31.7, 52.95, 33.6, 64.45, "W")
    sofa(b, 17.5, 57, 19.7, 61.6, "E", 2, "grey", "rust")
    tv(b, 21.9, 52.9, 27.2, 53.95, "N")
    rug(b, 21.8, 56.9, 29.8, 62.2)
    # Pantry
    counter(b, 25.65, 68.4, 33.6, 69.85, "S")
    sink(b, 30.4, 68.65, 32.2, 69.65, 2.85, 32.35)
    # Front garden strip
    b.at()
    b.box(20.4, -9.2, 0, 33.6, -7.9, 0.55, "granite")
    for i in range(9):
        plant(b, 21.2 + i * 1.45, -8.55, 0.5, 1.5, False, 1.1, 14)


def first_furniture(b):
    # Kids room
    bed(b, 7.55, 11.4, 13.7, 17.4, "W", "green")
    side_table(b, 12.15, 17.55, 13.7, 19)
    side_table(b, 12.15, 9.8, 13.7, 11.25)
    tv(b, .8, 11, 1.95, 17.3, "E")
    wardrobe(b, .8, 22.35, 8.4, 24.08, "S")
    rug(b, 4.7, 10.6, 10, 18.2)
    basin(b, 12.05, 4.3, 13.72, 6.6, "W")
    wc(b, 13.73, 3.05, "W")
    shower(b, 13.73, -0.2, "W", (10.6, 1.62, 13.72, 1.66))
    plant(b, 1.8, 4.9, 0.05, 2.6)
    # Master bedroom
    bed(b, 20.6, 6.5, 26.72, 12.5, "W", "blue")
    side_table(b, 25.2, 12.65, 26.72, 14.1)
    side_table(b, 25.2, 4.9, 26.72, 6.35)
    tv(b, 14.17, 6.9, 15.3, 12.4, "E")
    sofa(b, 19.2, 16.75, 23.7, 18.95, "S", 2, "grey", "blue")
    side_table(b, 24.3, 17.35, 25.8, 18.85)
    rug(b, 17.8, 5.7, 23.2, 13.3)
    b.at()
    b.box(21.42, .4, 0.05, 26.72, 2.3, 1.25, "veneer")
    b.soft(21.45, .42, 1.25, 26.7, 2.32, 1.62, "beige", 0.1)
    for u in (21.6, 25.3):
        b.soft(u, .9, 1.62, u + 1.2, 1.35, 2.7, "blue", 0.16)
    # Dressing and master toilet
    wardrobe(b, 27.15, 17.25, 33.6, 18.97, "S")
    wardrobe(b, 31.75, 10.05, 33.6, 17.2, "W")
    basin(b, 31.9, 7.1, 33.6, 9.55, "W")
    wc(b, 33.6, 5.75, "W")
    shower(b, 27.15, 2.3, "E", (27.15, 4.25, 33.6, 4.29))
    # Common toilet
    wc(b, 21.15, 25.85, "E")
    basin(b, 21.15, 19.4, 25.4, 21.3, "N")
    shower(b, 27.5, 19.4, "N", (25.75, 19.4, 25.79, 22.1))
    squat_pan(b, 31.7, 25.4)
    # Lobby: three sofas round a table, TV, dining for eight, planter, pooja
    rug(b, 3, 26.9, 11, 35.6)
    sofa(b, 3.8, 35.2, 10.3, 37.6, "S", 3, "beige", "rust")
    sofa(b, .95, 27.9, 3.35, 34.3, "E", 3, "beige", "rust")
    sofa(b, 3.8, 24.65, 10.3, 27.05, "N", 3, "beige", "rust")
    side_table(b, 1.1, 34.7, 2.6, 36.1)
    side_table(b, 1.1, 25.1, 2.6, 26.6)
    table(b, 5.4, 29.3, 7.9, 32.8, 1.3, "granite")
    tv(b, 19.15, 29.2, 20.35, 38.4, "W")
    b.at(0, 0, 0.05)
    b.soft(6.9, 41.9, 2.4, 12.5, 45.3, 2.55, "veneer", 0.04, 2)
    for x in (7.9, 11.2):
        b.box(x, 42.7, 0, x + 0.3, 44.5, 2.4, "black")
    for i in range(3):
        chair(b, 7.95 + i * 1.75, 45.75, "S")
        chair(b, 7.95 + i * 1.75, 41.45, "N")
    chair(b, 6.35, 43.6, "E")
    chair(b, 13.05, 43.6, "W")
    b.at(9.7, 43.6, 2.6)
    b.turned(0, 0, [(0.12, 0), (0.28, 0.25), (0.2, 0.6), (0.12, 0.8)], "ceramic", 16)
    for u in (-1.75, 0, 1.75):
        for v in (-1.2, 1.2):
            b.turned(u, v, [(0.42, 0), (0.45, 0.04)], "white", 20)
    b.at()
    b.box(.78, 38.3, 0.05, 3.75, 45.65, 0.5, "granite")
    for y, h in ((39.2, 2.4), (41, 3.0), (43, 2.6), (44.7, 3.1)):
        plant(b, 2.2, y, 0.5, h)
    b.at()
    for y in (45.75, 51.2):                                       # pooja alcove: jaali sides, marble shrine
        b.box(.78, y, 0.05, 3.75, y + 0.12, 6.9, "oak")
    b.box(.78, 46.8, 0.05, 2.5, 50.3, 2.4, "white")
    b.box(.78, 46.7, 2.4, 2.6, 50.4, 2.52, "marble")
    for y in (47.0, 49.95):
        b.turned(2.2, y + 0.08, [(0.12, 2.52), (0.09, 2.7), (0.09, 4.6), (0.14, 4.8)], "gold", 14)
    b.box(.8, 46.8, 4.8, 2.5, 50.3, 5.0, "white")
    b.turned(1.6, 48.55, [(1.1, 5.0), (1.0, 5.5), (0.55, 6.1), (0.1, 6.5), (0.03, 6.9)], "white", 24, 0.75, 1.3)
    b.turned(1.4, 48.55, [(0.4, 2.52), (0.4, 2.7), (0.26, 2.9), (0.3, 3.4), (0.17, 3.7), (0.17, 4.0), (0.04, 4.3)], "gold", 18)
    # Lift lobby
    b.box(21.9, 45.05, 0.05, 27.5, 45.72, 2.6, "veneer")
    for i in range(4):
        b.box(21.95 + i * 1.39, 45.0, 0.2, 23.28 + i * 1.39, 45.05, 2.5, "oak")
    b.box(22.4, 45.6, 3.6, 24.6, 45.74, 6.2, "white")
    # Rear bedroom
    bed(b, 5.7, 51.95, 11.7, 58.1, "N", "rust")
    side_table(b, 4.1, 51.95, 5.6, 53.4)
    side_table(b, 11.8, 51.95, 13.3, 53.4)
    wardrobe(b, .8, 53.05, 2.65, 64.45, "E")
    tv(b, 5.15, 63.7, 10.7, 64.83, "S")
    sofa(b, 14.7, 58, 16.95, 62.6, "W", 2, "grey", "rust")
    side_table(b, 15.1, 63.1, 16.6, 64.6)
    rug(b, 4.6, 54.6, 12.8, 60.2)
    # Kitchen store and wash basin
    counter(b, 17.4, 59.6, 19.4, 64.85, "E")
    sink(b, 17.7, 60.6, 19.1, 63.7, 2.85, 17.6)
    counter(b, 17.4, 56.75, 18.6, 59.6, "E")
    counter(b, 17.4, 55.15, 22.85, 56.75, "N")
    shelves(b, 17.4, 55.15, 22.85, 56.1, "N")
    basin(b, 17.42, 51.9, 19.6, 54.7, "E")
    # Kitchen
    counter(b, 23.55, 62.95, 31.65, 64.85, "S")
    counter(b, 31.65, 53.8, 33.6, 64.85, "W")
    counter(b, 23.27, 53.35, 24.85, 58.9, "E")
    counter(b, 23.27, 51.55, 27.8, 53.35, "N")
    b.at()
    b.box(26.9, 63.15, 2.85, 29.1, 64.6, 2.9, "screen")
    for x in (27.4, 28.6):
        for y in (63.5, 64.25):
            b.turned(x, y, [(0.26, 2.9), (0.26, 2.96), (0.1, 2.98)], "steel", 16)
    b.box(26.9, 63.7, 5.6, 29.1, 64.85, 5.8, "steel")
    b.box(27.5, 64.2, 5.8, 28.5, 64.85, 7, "steel")
    b.box(31.7, 51.95, 0.05, 33.6, 53.78, 6.95, "white")
    b.box(31.64, 52.05, 2.6, 31.7, 53.68, 4.3, "screen")
    b.rod((31.55, 52.2, 4.1), (31.55, 53.5, 4.1), 0.04, "steel")
    b.soft(31.5, 48.95, 0.08, 33.55, 51.5, 6.2, "steel", 0.06, 2)
    b.box(31.46, 48.97, 4.2, 31.5, 51.48, 4.23, "black")
    b.rod((31.4, 49.2, 2.2), (31.4, 49.2, 4.0), 0.05, "black")
    b.rod((31.4, 49.2, 4.45), (31.4, 49.2, 5.7), 0.05, "black")
    wardrobe(b, 31.65, 46.55, 33.6, 48.85, "W", "white")
    stool(b, 24.6, 50.8)
    stool(b, 26.6, 50.8)
    # Balconies
    b.at()
    b.soft(.35, 67.9, 0.08, 2.35, 69.9, 2.9, "white", 0.06, 2)
    b.at(2.36, 68.9, 1.5, "E")
    b.add([(0.62 * math.cos(t), -0.02, 0.62 * math.sin(t)) for t in (2 * math.pi * i / 24 for i in range(24))], [tuple(range(24))], "screen")
    for x, y in ((33.2, -4.7), (13.5, -4.7), (33.2, 69.1), (6.5, -0.9)):
        plant(b, x, y, 0.05, 2.5)
    for x in (22.2, 27):
        chair(b, x, -3.1, "E" if x < 24 else "W")
    table(b, 23.8, -3.9, 25.4, -2.3, 1.7, "veneer")


def openings(b, floor):
    if floor == 0:
        L, C, S = ("x", 20.375, 20.75), ("x", 20.375, 21.125), 1
        door(b, L, 23.6, 26.3, "c", 1)
        door(b, L, 15.2, 18.4, "c", 1)
        window(b, L, 8, 11, 3.1)
        door(b, C, 40.3, 44, "c", 1)
        door(b, L, 46.7, 49.2, "a", 1)
        door(b, ("y", 52.5, 52.875), 27.5, 30.2, "a", -1)
        door(b, ("x", 17, 17.375), 53.1, 56.2, "a", 1)
        window(b, ("y", 64.875, 65.25), 18.2, 24.6, 3.1, 3, -1)
        door(b, ("x", 25.25, 25.625), 65.4, 68.1, "a", 1)
        window(b, ("y", 23.375, 23.75), 30.2, 32, 3.1, 1)
    else:
        rear = ("y", 64.875, 65.25)
        door(b, ("x", 20.375, 21.125), 40.2, 44.6, "c", -1)
        door(b, ("y", 51.5, 51.875), 13.9, 16.9, "c", 1)
        window(b, rear, 3.2, 5.1, 3.1, 1, -1)
        window(b, rear, 10.9, 16.5, 3.1, 2, -1)
        door(b, rear, 20.1, 22.8, "a", 1)
        window(b, rear, 23.3, 26, 3.1)
        window(b, rear, 30, 32.1, 3.1, 1)
        door(b, ("x", 13.75, 14.125), 20.7, 23.9, "c", -1)
        door(b, ("y", 19, 19.375), 14.4, 17.7, "a", -1)
        door(b, ("x", 20.375, 21.125), 21.8, 24.6, "c", 1)
        window(b, ("x", 29.5, 29.875), 21.3, 23.2, 3.1, 1)
        door(b, ("y", 1.625, 2), 14.7, 17.8, "a", 1)
        window(b, ("y", 1.625, 2), 17.8, 20.375, 1.5, 1, 1)
        window(b, ("y", 0, .375), 21.5, 26.6, 1.5, 3)
        window(b, ("y", 0, .375), 29.9, 32.4, 3.1)
        window(b, ("y", 6.625, 7), .75, 7.2, 0, 2, 1)
        door(b, ("y", 6.625, 7), 8.2, 10.7, "a", -1)
        window(b, ("x", 7.375, 7.75), -1.2, 1.1, 3.1, 1)
        door(b, ("y", 9.625, 10), 28.4, 31, "a", -1)
        b.at()                                                    # sliding door to the dressing room, half open
        b.box(27.13, 15.8, 0.05, 27.22, 18.4, 6.85, "veneer")
        b.box(26.72, 14.2, 6.85, 27.3, 18.5, 6.98, "veneer")


def boundary(b):
    """Compound wall and gates; gate leaves stand open as drawn."""
    walls = [(0, -10, .75, 0), (33.625, -10, 34.375, 0), (0, -10, 1.375, -9.25), (12.375, -10, 16.375, -9), (20.375, -10, 34.375, -9.25),
             (0, 65.25, .75, 75.25), (0, 74.5, 34.375, 75.25), (33.625, 70.25, 34.375, 75.25)]
    b.at()
    solids(b, [(0, 5, walls, [], [])], [], ["granite"])
    b.box(6.7, -9.85, 0, 7.05, -9.4, 0.12, "black")                # floor stop between the two leaves
    for x, y, w in ((1.42, -9.2, 5.4), (12.2, -9.0, 5.4), (20.2, -9.2, 3.85)):
        for z in (0.35, 4.7):
            b.box(x, y, z, x + 0.14, y + w, z + 0.14, "black")
        for u in (0, w - 0.14):
            b.box(x, y + u, 0.2, x + 0.14, y + u + 0.14, 4.95, "black")
        for i in range(9):
            b.box(x + 0.03, y + 0.14, 0.55 + i * 0.46, x + 0.11, y + w - 0.14, 0.93 + i * 0.46, "veneer")


def bands(floor):
    o = OPEN[floor]
    cut = lambda z: [r for r, sill in o if sill < z]  # noqa: E731
    return [(0, 1.5, WALLS[floor], C_COMMON, cut(1.4)), (1.5, 3.1, WALLS[floor], C_COMMON, cut(3)), (3.1, CUT, WALLS[floor], C_COMMON, cut(9))]


def make_scene():
    old = bpy.data.scenes.get(SCENE)
    sc = bpy.data.scenes.new(SCENE + " (building)")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if old:
        for ob in list(old.collection.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for col in list(old.collection.children):
            bpy.data.collections.remove(col)
        bpy.data.scenes.remove(old)
        bpy.data.orphans_purge(do_recursive=True)
    sc.name = SCENE
    return sc


def main():
    global scene, M, COL, OBJ, SIDE, LIFT0, LIFT1
    scene = make_scene()
    M = make_materials(make_textures())
    COL = []
    for title in ("Ground floor", "First floor"):
        c = bpy.data.collections.new(title)
        scene.collection.children.link(c)
        COL.append(c)
    OBJ = {}
    for fl in (0, 1):
        tag = ("Ground floor", "First floor")[fl]
        z = STOREY[0] * fl
        rooms = [r for r in ROOMS if r["floor"] == fl]
        shell, fit, top = Build(tag + " - shell"), Build(tag + " - furniture"), Build(tag + " - above 7 ft")
        if fl == 0:
            plate(shell, [(0, -10, 34.375, 75.25)], [], -0.6, 0, None)
        else:
            plate(shell, SLAB1, VOIDS, -SLAB, 0, None)
        solids(shell, bands(fl), rooms, ["ceil", "ceil", "cut"])
        # Floor finishes room by room, then door thresholds
        holes = [(29.875, 19.375, 33.625, 23.375), (28.375, 40.5, 33.625, 45.75)] if fl == 0 else VOIDS
        area = [(0, -10, 34.375, 75.25)] if fl == 0 else SLAB1
        xs = np.unique([v for r in [q["rect"] for q in rooms] + holes + area for v in (r[0], r[2])])
        ys = np.unique([v for r in [q["rect"] for q in rooms] + holes + area for v in (r[1], r[3])])
        inside = lambda r, x, y: r[0] < x < r[2] and r[1] < y < r[3]  # noqa: E731
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                x, y = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                if not any(inside(a, x, y) for a in area) or (fl and any(inside(h, x, y) for h in holes)):
                    continue
                hit = [r["finish"] for r in rooms if inside(r["rect"], x, y) and r["finish"]]
                key = hit[-1] if hit else ("parking" if fl == 0 and (y < 7 or y > 65.25 or x < 20.375 and y < 52.5 or x < 17) else "marble")
                shell.add([(xs[i], ys[j], 0.05), (xs[i + 1], ys[j], 0.05), (xs[i + 1], ys[j + 1], 0.05), (xs[i], ys[j + 1], 0.05)], [(0, 1, 2, 3)], key)
        openings(shell, fl)
        lift(shell)
        steps, flight = Build(tag + " - stair"), Build(tag + " - stair top")
        stair(steps, flight, (1, 3)[fl], RISE[fl], (4, 6)[fl])
        if fl == 0:
            boundary(shell)
            ground_furniture(fit)
        else:
            first_furniture(fit)
            railing(shell, [(.15, -0.1), (.15, -1.65), (7.3, -1.65)])
            railing(shell, [(12.55, -2.75), (12.55, -5.6), (34.2, -5.6), (34.2, -0.1)])
            railing(shell, [(.15, 65.35), (.15, 70.1), (34.2, 70.1), (34.2, 65.35)])
            railing(shell, [(24.6, 34.5), (24.6, 36.2), (27.3, 36.2)])
        H = STOREY[fl] - SLAB
        solids(top, [(CUT, H, WALLS[fl], C_COMMON, [])], rooms, ["cut"])
        roofed = [r["rect"] for r in rooms if r["finish"] not in ("herringbone", None) and r["name"] not in ("Shaft", "Lift", "Front garden strip", "Parking")]
        if fl == 0:
            roofed += [(.75, 0, 20.375, 65.25)]
        plate(top.at(), roofed, holes[-2:] if fl else [], H - 0.02, H, None, "ceil")
        OBJ[tag] = [b.done(COL[fl], z) for b in (shell, fit, top, steps, flight)]

    # Both floors side by side on one base, the way the plans are read. SIDE = 0 would stack them again.
    SIDE, LIFT0, LIFT1 = 45.0, 0.6, SLAB
    for o in OBJ["Ground floor"]:
        o.location.z = LIFT0 * FT
    for o in OBJ["First floor"]:
        o.location = (SIDE * FT, 0, LIFT1 * FT)
    for fl in (0, 1):                                                  # full-height parts stay in the file, switched off
        for o in (OBJ["Ground floor"], OBJ["First floor"])[fl][2:5:2]:
            o.hide_render = True
            o.hide_set(True)
    for o in OBJ["Ground floor"][3:]:                                  # the stair coming up from below, seen through the first floor
        c = bpy.data.objects.new("First floor - " + o.name.split(" - ")[1] + " from below", o.data)
        c.location = (SIDE * FT, 0, (LIFT1 - STOREY[0]) * FT)
        COL[1].objects.link(c)
    base = Build("Base")
    plate(base.at(), [(-600, -600, 700, 700)], [(SIDE + a, y0, SIDE + c, y1) for a, y0, c, y1 in VOIDS], -0.02, 0, "base", "base")
    D = -STOREY[0]
    for a, y0, c, y1 in ((21.125, 27.25, 33.625, 39.75), VOIDS[3], VOIDS[4]):
        a, c = a + SIDE, c + SIDE
        for q in (((a, y0), (c, y0)), ((c, y0), (c, y1)), ((c, y1), (a, y1)), ((a, y1), (a, y0))):
            (p, u) = q
            base.add([(*p, D), (*u, D), (*u, 0), (*p, 0)], [(3, 2, 1, 0)], "wall")
        base.add([(a, y0, D), (c, y0, D), (c, y1, D), (a, y1, D)], [(0, 1, 2, 3)], "marble")
    base.done(scene.collection)

    with open(os.path.join(HERE, "rooms.json"), "w") as fh:
        json.dump([dict(offset=[r["floor"] * SIDE * FT, (LIFT0, LIFT1)[r["floor"]] * FT], floor=r["floor"], name=r["name"], size=r["size"], rect=[round(v * FT, 3) for v in r["rect"]]) for r in ROOMS], fh, ensure_ascii=False)
    world = bpy.data.worlds.new("Villa plan sky")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.84, 0.90, 1.0, 1), 0.8
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle, sun.color = 3.0, 0.14, (1, 0.94, 0.85)
    sun_ob = bpy.data.objects.new("Sun", sun)
    sun_ob.rotation_euler = (math.radians(32), 0, math.radians(-38))      # high, over the front-left corner
    scene.collection.objects.link(sun_ob)
    scene.render.engine = "CYCLES"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.25
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    bpy.context.view_layer.update()
    print("Built", SCENE, {o.name: len(o.data.polygons) for v in OBJ.values() for o in v})


if __name__ == "__main__":
    main()
