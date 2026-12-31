"""Luxury finish for the villa plans: same walls, doors and furniture positions as build_plan.py, richer pieces.

Imported by render_luxury.py (cut-open plan picture) and walkthrough.py. Sizes are in feet, as on the plans.
Every room is its own "zone" with a part below the 7' cut and a part above it (ceiling, cove light, upper walls).
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

import build_plan as bp
from build_plan import CUT, FT, OPEN, ROOMS, SLAB, SLAB1, STOREY, VOIDS, WALLS, Build

HERE = os.path.dirname(os.path.abspath(__file__))
LUX = os.path.join(HERE, "lux")
H = tuple(s - SLAB for s in STOREY)

# key: colour, roughness, metallic, texture, size of one repeat in metres, normal map, extras
LOOK = {
    "paint": ((0.80, 0.755, 0.68), 0.7), "trim": ((0.86, 0.83, 0.77), 0.45), "ceil": ((0.88, 0.86, 0.82), 0.9), "out": ((0.74, 0.70, 0.62), 0.85),
    "slab": ((0.70, 0.66, 0.60), 0.8), "cutw": ((0.028, 0.026, 0.026), 0.55), "cutc": ((0.30, 0.055, 0.03), 0.5), "base": ((0.40, 0.375, 0.345), 0.95),
    "ivory": ((1, 1, 1), 0.07, 0, "ivory", 2.9, None, dict(coat=0.4)), "calacatta": ((1, 1, 1), 0.09, 0, "calacatta", 2.2, None, dict(coat=0.4)),
    "emperador": ((1, 1, 1), 0.08, 0, "emperador", 1.8, None, dict(coat=0.4)), "marquina": ((1, 1, 1), 0.08, 0, "marquina", 1.8, None, dict(coat=0.4)),
    "granite": ((1, 1, 1), 0.08, 0, "marquina", 1.6, None, dict(coat=0.4)), "onyx": ((1, 1, 1), 0.15, 0, "onyx", 1.6, None, dict(glow=1.6)),
    "parquet": ((1, 1, 1), 0.24, 0, "herringbone", 2.6, "herringbone_n", dict(coat=0.25)), "herringbone": ((1, 1, 1), 0.6, 0, "../textures/herringbone", 1.6),
    "parking": ((1, 1, 1), 0.42, 0, "paver", 2.4), "veneer": ((1, 1, 1), 0.3, 0, "walnut", 1.2, "walnut_n", dict(coat=0.2)),
    "oak": ((1, 1, 1), 0.42, 0, "oak", 0.9, "oak_n"), "white": ((0.80, 0.77, 0.71), 0.22), "greige": ((0.42, 0.375, 0.32), 0.28), "deep": ((0.035, 0.06, 0.055), 0.28),
    "ceramic": ((0.87, 0.86, 0.84), 0.06), "steel": ((0.60, 0.58, 0.55), 0.22, 1), "gold": ((0.83, 0.58, 0.27), 0.2, 1), "black": ((0.03, 0.026, 0.022), 0.35, 0.6),
    "screen": ((0.006, 0.007, 0.009), 0.05), "mirror": ((0.86, 0.87, 0.87), 0.01, 1), "glass": ((0.72, 0.80, 0.80), 0.02, 0, None, 1, None, dict(alpha=0.14)),
    "sheer": ((0.93, 0.91, 0.87), 0.9, 0, None, 1, None, dict(alpha=0.5)), "water": ((0.75, 0.77, 0.77), 0.05),
    "linen": ((1, 1, 1), 0.85, 0, "linen_white", 0.27, "linen_n", dict(sheen=0.2)), "drape": ((1, 1, 1), 0.85, 0, "linen_taupe", 0.27, "linen_n", dict(sheen=0.25)),
    "ivoryf": ((1, 1, 1), 0.9, 0, "boucle_ivory", 0.27, "boucle_n", dict(sheen=0.3)), "beige": ((1, 1, 1), 0.85, 0, "linen_ivory", 0.27, "linen_n", dict(sheen=0.2)),
    "taupef": ((1, 1, 1), 0.85, 0, "linen_taupe", 0.27, "linen_n", dict(sheen=0.2)), "grey": ((1, 1, 1), 0.85, 0, "linen_grey", 0.27, "linen_n", dict(sheen=0.2)),
    "leather": ((1, 1, 1), 0.4, 0, "leather", 0.4, "leather_n"), "led": ((1.0, 0.72, 0.42), 1, 0, None, 1, None, dict(glow=14)),
    "spot": ((1.0, 0.80, 0.56), 1, 0, None, 1, None, dict(glow=30)), "shade": ((1.0, 0.74, 0.46), 1, 0, None, 1, None, dict(glow=5)),
    "bulb": ((1.0, 0.82, 0.60), 1, 0, None, 1, None, dict(glow=9)), "leaf": ((0.05, 0.13, 0.03), 0.5), "leaf2": ((0.09, 0.19, 0.05), 0.5), "pot": ((0.20, 0.15, 0.10), 0.5)}
for v in ("emerald", "navy", "rust", "teal", "sage", "gold", "plum"):
    LOOK["v_" + v] = ((1, 1, 1), 0.75, 0, "velvet_" + v, 0.28, "velvet_n", dict(sheen=0.7))
LOOK["straw"] = ((0.50, 0.33, 0.17), 0.9)
LOOK["rust"], LOOK["blue"] = ((0.42, 0.15, 0.06), 0.7), ((0.04, 0.10, 0.18), 0.7)
LOOK["floor"] = ((1, 1, 1), 0.12, 0, "beige_tile", 3.2, None, dict(coat=0.3))
LOOK["plain"] = ((0.86, 0.835, 0.80), 0.8)
for i in (0, 1, 2, 3, "k"):
    LOOK[f"rug{i}"] = ((1, 1, 1), 0.98, 0, f"rug{i}", 1)
    LOOK[f"art{i}"] = ((1, 1, 1), 0.6, 0, f"art{i}", 1)


def make_material(key):
    colour, rough, metal, tex, size, nrm, extra = (LOOK[key] + (None,) * 7)[:7]
    extra = extra or {}
    m = bpy.data.materials.new("Lux " + key)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal or 0
    m.diffuse_color = (*colour, 1)

    def image(name, data=False):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.normpath(os.path.join(LUX, name + ".jpg")), check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        nt.links.new(uv.outputs[0], n.inputs[0])
        return n
    if tex:
        t = image(tex)
        nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if nrm:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.uv_map = "UVMap"
        nm.inputs[0].default_value = 0.8
        nt.links.new(image(nrm, True).outputs[0], nm.inputs[1])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if "coat" in extra:
        b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = extra["coat"], 0.03
    if "sheen" in extra:
        b.inputs["Sheen Weight"].default_value = extra["sheen"]
    if "alpha" in extra:
        b.inputs["Alpha"].default_value = extra["alpha"]
    if "glow" in extra:
        b.inputs["Emission Strength"].default_value = extra["glow"]
        b.inputs["Emission Color"].default_value = (*colour, 1)
        if tex:
            nt.links.new(t.outputs[0], b.inputs["Emission Color"])
    return m


class Zone(Build):
    """A room's geometry below the 7' cut; .top holds what is above it."""

    def __init__(self, name, top=True):
        super().__init__(name)
        self.uvs, self.remap = {}, {}
        self.top = Zone(name + " (upper)", False) if top else None

    def add(self, verts, faces, key, smooth=False, uv=None):
        n = len(self.f)
        super().add(verts, faces, self.remap.get(key, key), smooth)
        if uv is not None:
            for i, u in enumerate(uv):
                self.uvs[n + i] = u

    def tall(self, x0, y0, z0, x1, y1, z1, key):
        z0, z1 = sorted((z0, z1))
        cut = CUT - self.o[2]
        if z0 < cut:
            self.box(x0, y0, z0, x1, y1, min(z1, cut), key)
        if z1 > cut:
            t = self.top
            t.o, t.q = self.o, self.q
            t.box(x0, y0, max(z0, cut), x1, y1, z1, key)

    def done(self, col, z=0.0):
        if not self.f:
            return None
        ob = super().done(col, z)
        layer = ob.data.uv_layers["UVMap"].data
        for i, uv in self.uvs.items():
            for j, u in zip(ob.data.polygons[i].loop_indices, uv):
                layer[j].uv = u
        return ob


class Router:
    """Sends each wall and floor face to its room; adds skirting and picture-frame moulding to painted walls."""

    def __init__(self, zones, upper=False):
        self.zones, self.upper = zones, upper

    def at(self, *a, **k):
        return self

    def add(self, verts, faces, key, smooth=False):
        name, _, mat = key.rpartition("|")
        zone = self.zones[name] if name else self.zones["caps" if key in ("cutw", "cutc") else "outside"]
        zone = zone.top if self.upper else zone
        zone.at()
        zone.add(verts, faces, mat, smooth)
        if mat not in ("paint", "plain") or self.upper or len(verts) != 4:
            return
        v = np.array(verts, float)
        f = faces[0]
        n = np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])
        ax = int(np.abs(n).argmax())
        if ax == 2:
            return
        s, u = math.copysign(1, n[ax]), 1 - ax
        p, u0, u1, z0, z1 = v[0][ax], v[:, u].min(), v[:, u].max(), v[:, 2].min(), v[:, 2].max()

        def strip(a, c, lo, hi, d, key="trim"):
            q = [0, 0, lo, 0, 0, hi]
            q[ax], q[ax + 3], q[u], q[u + 3] = p, p + s * d, a, c
            zone.box(*q, key)
        if mat == "plain":                                               # flat walls with a thin black base line
            return strip(u0, u1, 0.05, 0.2, 0.012, "black") if z0 == 0 else None
        if z0 == 0:
            strip(u0, u1, 0.05, 0.42, 0.05)
            strip(u0, u1, 0.42, 0.47, 0.03)
        if z1 == CUT and u1 - u0 > 1.7:
            k = max(1, round((u1 - u0) / 3.0))
            w = (u1 - u0) / k
            for i in range(k):
                a, c, lo, hi, t = u0 + i * w + 0.28, u0 + (i + 1) * w - 0.28, 0.95, 6.6, 0.08
                for q in ((a, c, lo, lo + t), (a, c, hi - t, hi), (a, a + t, lo + t, hi - t), (c - t, c, lo + t, hi - t)):
                    strip(*q, 0.035)


# --- shapes ---------------------------------------------------------------------
def puff(b, x0, y0, z0, x1, y1, z1, key, e=6.0, n=8):
    """Upholstered block: a box with swollen faces and round edges."""
    c, h = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]), np.array([x1 - x0, y1 - y0, z1 - z0]) / 2
    t = np.sin(np.linspace(-1, 1, n + 1) * math.pi / 2)
    verts, faces = [], []
    for ax in range(3):
        for s in (-1, 1):
            k = len(verts)
            for i in range(n + 1):
                for j in range(n + 1):
                    p = np.zeros(3)
                    p[ax], p[(ax + 1) % 3], p[(ax + 2) % 3] = s, t[i], t[j]
                    p /= (np.abs(p) ** e).sum() ** (1 / e)
                    verts.append(tuple(c + p * h))
            for i in range(n):
                for j in range(n):
                    q = (k + i * (n + 1) + j, k + (i + 1) * (n + 1) + j, k + (i + 1) * (n + 1) + j + 1, k + i * (n + 1) + j + 1)
                    faces.append(q if s > 0 else q[::-1])
    b.add(verts, faces, key, True)


def pillow(b, x, y, z, w, h, t, key, pitch=0.25, yaw=0.0, roll=0.0, n=12):
    """Cushion standing on edge, leaning back by `pitch`."""
    m = np.array(Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(-pitch, 3, "X") @ Matrix.Rotation(roll, 3, "Y"))
    s = np.sin(np.linspace(-1, 1, n + 1) * math.pi / 2)
    verts, faces = [], []
    for side in (-1, 1):
        k = len(verts)
        for u in s:
            for v in s:
                d = t / 2 * (max(0, 1 - abs(u) ** 2.6) * max(0, 1 - abs(v) ** 2.6)) ** 0.5
                p = m @ np.array([w / 2 * u * (1 - 0.07 * (1 - v * v)), side * d, h / 2 * v * (1 - 0.07 * (1 - u * u))])
                verts.append((x + p[0], y + p[1], z + p[2]))
        for i in range(n):
            for j in range(n):
                q = (k + i * (n + 1) + j, k + (i + 1) * (n + 1) + j, k + (i + 1) * (n + 1) + j + 1, k + i * (n + 1) + j + 1)
                faces.append(q if side < 0 else q[::-1])
    b.add(verts, faces, key, True)


def spread(b, w, y0, y1, top, drop, key, r=0.22, seed=0, foot=True):
    """Bedspread: lies on the mattress, rounds over the edges and hangs in soft folds."""
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6.28, 12)

    def path(s, half):
        a = abs(s)
        if a <= half - r:
            return s, 0.0
        q = min((a - half + r) / (r * 1.57), 1) * math.pi / 2
        out, down = half - r + r * math.sin(q), r * (1 - math.cos(q))
        return math.copysign(out, s), down + max(0, a - half + r - r * 1.57)
    lx = w / 2 + drop
    xs = np.linspace(-lx, lx, 46)
    ys = np.linspace(y0 - (drop if foot else 0), y1, 40)
    mid = (y1 + y0) / 2
    r = min(r, 0.22)
    verts = []
    for s in xs:
        x, dx = path(s, w / 2)
        for t in ys:
            y, dy = (path(t - mid, (y1 - y0) / 2) if foot and t < mid else (t - mid, 0.0))
            down = max(dx, dy)
            soft = 0.022 * math.sin(3.1 * s + 1.7 * t + ph[0]) + 0.018 * math.sin(-2.3 * s + 4.1 * t + ph[1]) + 0.012 * math.sin(6.7 * s + 2.9 * t + ph[2])
            fx, fy = (min(down, 0.6) * 0.16 * (math.sin(5.5 * v + ph[k]) + 0.5 * math.sin(11 * v + ph[k + 1])) for v, k in ((t, 3), (s, 5)))
            turn = math.atan2(dy, dx) if down > 0 else 0.0                                            # the hanging cloth goes round the corner in one arc
            c2, reach = math.cos(turn) ** 2, min(1.0, down / 0.1)
            out = (0.05 + fx * c2 + fy * (1 - c2)) * reach
            ox, oy = math.copysign(out * math.cos(turn), x), -out * math.sin(turn)
            verts.append((x + ox, mid + y + oy, top - down + (soft + 0.03 if down < 0.1 else 0)))
    n = len(ys)
    b.add(verts, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(xs) - 1) for j in range(n - 1)], key, True)


def flutes(b, x0, x1, y, z0, z1, key, pitch=0.16, depth=0.055):
    """Half-round reeded panel facing -y."""
    n = max(1, round((x1 - x0) / pitch))
    p = (x1 - x0) / n
    prof = [(p / 2 - p * 0.44 * math.cos(math.pi * k / 4), -depth * math.sin(math.pi * k / 4)) for k in range(5)]
    cut = CUT - b.o[2]
    for part, lo, hi in ((b, z0, min(z1, cut)), (b.top, max(z0, cut), z1)):
        if hi <= lo:
            continue
        part.o, part.q = b.o, b.q
        verts, faces = [], []
        for i in range(n):
            k = len(verts)
            verts += [(x0 + i * p + a, y + d, z) for z in (lo, hi) for a, d in prof]
            faces += [(k + j, k + j + 1, k + j + 6, k + j + 5) for j in range(4)]
        part.add(verts, faces, key, True)


def picture(b, w, h, key, z, frame="gold"):
    """Framed canvas on a wall behind (facing -y at y = 0)."""
    for q in ((-w / 2, -h / 2, w / 2, -h / 2 + 0.07), (-w / 2, h / 2 - 0.07, w / 2, h / 2), (-w / 2, -h / 2, -w / 2 + 0.07, h / 2), (w / 2 - 0.07, -h / 2, w / 2, h / 2)):
        b.box(q[0], -0.13, z + q[1], q[2], 0, z + q[3], frame)
    a, c = w / 2 - 0.06, h / 2 - 0.06
    s = min(1, w / h), min(1, h / w)
    b.add([(-a, -0.07, z - c), (a, -0.07, z - c), (a, -0.07, z + c), (-a, -0.07, z + c)], [(0, 1, 2, 3)], key,
          uv=[[(0.5 - s[0] / 2, 0.5 - s[1] / 2), (0.5 + s[0] / 2, 0.5 - s[1] / 2), (0.5 + s[0] / 2, 0.5 + s[1] / 2), (0.5 - s[0] / 2, 0.5 + s[1] / 2)]])


def rug(b, x0, y0, x1, y1, k):
    b.at()
    b.box(x0, y0, 0.05, x1, y1, 0.09, "taupef")
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)] if y1 - y0 > x1 - x0 else [(0, 1), (0, 0), (1, 0), (1, 1)]
    b.add([(x0, y0, 0.093), (x1, y0, 0.093), (x1, y1, 0.093), (x0, y1, 0.093)], [(0, 1, 2, 3)], f"rug{k}", uv=[uv])


def drapes(b, wall, a, c, side, top, full=True, key="drape"):
    """Floor-length curtains: a stack of folds at each end, a sheer between."""
    ax, n0, n1 = wall
    y0 = n1 + 0.26 if side > 0 else n0 - 0.26
    b.at()

    def sheet(u0, u1, off, wave, amp, k):
        m = max(4, int((u1 - u0) / wave * 9))
        us = np.linspace(u0, u1, m)
        ys = y0 + side * off + amp * np.sin((us - u0) * 2 * math.pi / wave) * (1 + 0.25 * np.sin(us * 3.7))
        for part, lo, hi in ((b, 0.07, CUT), (b.top, CUT, top)):
            part.at()
            pts = [((u, y, z) if ax == "y" else (y, u, z)) for z in (lo, hi) for u, y in zip(us, ys)]
            part.add(pts, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], k, True)
    w = min(1.1, (c - a) * 0.2)
    sheet(a - 0.45, a + w - 0.35, 0.1, 0.36, 0.13, key)
    sheet(c - w + 0.35, c + 0.45, 0.1, 0.36, 0.13, key)
    if full:
        sheet(a - 0.1, c + 0.1, -0.08, 0.3, 0.05, "sheer")


def ring_light(b, cx, cy, z, r, h=0.16):
    b.at()
    b.turned(cx, cy, [(r, z), (r + 0.09, z), (r + 0.09, z + h), (r, z + h), (r, z)], "gold", 56, caps=False)
    b.turned(cx, cy, [(r + 0.008, z - 0.012), (r + 0.082, z - 0.012)], "bulb", 56, caps=False)
    b.turned(cx, cy, [(r - 0.012, z + 0.03), (r - 0.012, z + h - 0.03)], "bulb", 56, caps=False)


# --- lights and scanned models are listed here and made at the end ----------------------
LIGHTS, PLACED = [], []


def downlight(b, fl, x, y, z, power=26, wide=62):
    b.at()
    b.turned(x, y, [(0.15, z - 0.012), (0.19, z - 0.012), (0.19, z), (0.15, z)], "gold", 16, caps=False)
    b.turned(x, y, [(0.001, z - 0.004), (0.145, z - 0.004)], "spot", 16, caps=False)
    LIGHTS.append((fl, "SPOT", (x, y, z - 0.05), power, wide))


def glow(fl, x, y, z, power, size=0.35):
    LIGHTS.append((fl, "POINT", (x, y, z), power, size))


def place(b, fl, name, x, y, z, turn=0.0, scale=1.0, upper=False):
    PLACED.append((b.name + (" (upper)" if upper else ""), fl, name, (x, y, z), turn, scale))


def tray_ceiling(z, fl, rect, band=1.9, drop=0.6, step=4.4, power=26):
    """Dropped border with a warm cove washing the raised centre."""
    x0, y0, x1, y1 = rect
    b, top = z.top.at(), H[fl]
    lo = top - drop
    for q in ((x0, y0, x1, y0 + band), (x0, y1 - band, x1, y1), (x0, y0 + band, x0 + band, y1 - band), (x1 - band, y0 + band, x1, y1 - band)):
        b.box(q[0], q[1], lo, q[2], q[3], lo + 0.1, "ceil")
    a0, c0, a1, c1 = x0 + band, y0 + band, x1 - band, y1 - band
    for q in ((a0 - 0.06, c0 - 0.06, a1 + 0.06, c0), (a0 - 0.06, c1, a1 + 0.06, c1 + 0.06), (a0 - 0.06, c0, a0, c1), (a1, c0, a1 + 0.06, c1)):
        b.box(q[0], q[1], lo + 0.1, q[2], q[3], lo + 0.24, "ceil")
    for q in ((a0, c0, a1, c0 + 0.02), (a0, c1 - 0.02, a1, c1), (a0, c0, a0 + 0.02, c1), (a1 - 0.02, c0, a1, c1)):
        b.box(q[0], q[1], lo - 0.004, q[2], q[3], lo + 0.05, "gold")
    e = 0.3
    for q in ((a0 - e, c0 - e - 0.08, a1 + e, c0 - e), (a0 - e, c1 + e, a1 + e, c1 + e + 0.08), (a0 - e - 0.08, c0 - e, a0 - e, c1 + e), (a1 + e, c0 - e, a1 + e + 0.08, c1 + e)):
        b.box(q[0], q[1], lo + 0.1, q[2], q[3], lo + 0.13, "led")
    m = band / 2
    for (ax, ay), (cx, cy) in (((x0 + m, y0 + m), (x1 - m, y0 + m)), ((x0 + m, y1 - m), (x1 - m, y1 - m)), ((x0 + m, y0 + m), (x0 + m, y1 - m)), ((x1 - m, y0 + m), (x1 - m, y1 - m))):
        n = max(1, round(math.hypot(cx - ax, cy - ay) / step))
        for i in range(0 if ay == cy else 1, n + (1 if ay == cy else 0)):
            downlight(b, fl, ax + (cx - ax) * i / n, ay + (cy - ay) * i / n, lo, power)


def flat_ceiling(z, fl, rect, spots, drop=0.55, power=24, wide=70):
    x0, y0, x1, y1 = rect
    lo = H[fl] - drop
    z.top.at().box(x0, y0, lo, x1, y1, lo + 0.1, "ceil")
    for x, y in spots:
        downlight(z.top, fl, x, y, lo, power, wide)


# --- furniture --------------------------------------------------------------------
def frame_of(x0, y0, x1, y1, face):
    return ((x1 - x0, y1 - y0) if face in "NS" else (y1 - y0, x1 - x0)) + ((x0 + x1) / 2, (y0 + y1) / 2)


def sofa(b, x0, y0, x1, y1, face, seats, key="ivoryf", c1="v_emerald", c2="v_gold"):
    w, d, cx, cy = frame_of(x0, y0, x1, y1, face)
    b.at(cx, cy, 0.05, face)
    k, h, arm = w / 2, d / 2, 0.46
    b.box(-k + 0.12, -h + 0.14, 0.12, k - 0.12, h - 0.1, 0.24, "gold")
    b.box(-k + 0.3, -h + 0.3, 0, k - 0.3, h - 0.2, 0.12, "black")
    puff(b, -k, -h + 0.03, 0.24, k, h, 0.98, key, 14)
    for s in (-1, 1):
        puff(b, s * k, -h, 0.26, s * (k - arm), h, 1.95, key, 9)
    puff(b, -k + 0.05, h - 0.62, 0.3, k - 0.05, h, 2.35, key, 10)
    s = (w - 2 * arm) / seats
    for i in range(seats):
        u = -k + arm + i * s
        puff(b, u + 0.01, -h - 0.06, 0.9, u + s - 0.01, h - 0.55, 1.5, key, 5)
        pillow(b, u + s / 2, h - 0.72, 2.02, s * 0.99, 1.35, 0.85, key, 0.2)
    for s, a, c in ((-1, c1, c2), (1, c2, c1)):
        if seats == 1 and s > 0:
            continue
        u = s * (k - arm - 0.72)
        pillow(b, u, h - 1.16, 2.05, 1.38, 1.38, 0.55, a, 0.32, -s * 0.12)
        if seats > 2 or s < 0:
            pillow(b, u - s * 0.8, h - 1.3, 1.9, 1.1, 1.1, 0.5, c, 0.36, s * 0.1)


def lamp(b, fl, x, y, z, big=1.0):
    b.at(x, y, z)
    b.turned(0, 0, [(0.2, 0), (0.2, 0.04), (0.06, 0.07), (0.05, 0.16), (0.17, 0.3), (0.2, 0.46), (0.13, 0.62), (0.045, 0.7), (0.035, 0.92)], "ceramic", 20)
    b.turned(0, 0, [(0.205, 0), (0.205, 0.05)], "gold", 20)
    b.turned(0, 0, [(0.42 * big, 0.88), (0.36 * big, 1.5)], "shade", 28, caps=False)
    b.turned(0, 0, [(0.424 * big, 0.87), (0.424 * big, 0.9)], "gold", 28, caps=False)
    glow(fl, x, y, z + 1.2 + b.o[2] * 0, 9, 0.2)


def side_table(b, fl, x0, y0, x1, y1, face="S", light=True, item=None):
    w, d, cx, cy = frame_of(x0, y0, x1, y1, face)
    b.at(cx, cy, 0.05, face)
    k, h = w / 2, d / 2
    b.box(-k + 0.1, -h + 0.12, 0, k - 0.1, h - 0.04, 0.22, "gold")
    b.soft(-k, -h + 0.03, 0.22, k, h, 1.55, "veneer", 0.03, 2)
    for z in (0.3, 0.92):
        b.box(-k + 0.05, -h, z, k - 0.05, -h + 0.03, z + 0.56, "veneer")
        b.box(-0.22, -h - 0.05, z + 0.4, 0.22, -h, z + 0.44, "gold")
    b.soft(-k - 0.04, -h - 0.02, 1.55, k + 0.04, h, 1.66, "calacatta", 0.03, 2)
    if light:
        lamp(b, fl, cx, cy, 1.71)
    if item:
        place(b, fl, item[0], cx, cy, 1.71, item[1], item[2])


def centre_table(b, fl, x0, y0, x1, y1, top="calacatta"):
    b.at(0, 0, 0.09)
    b.soft(x0, y0, 1.18, x1, y1, 1.34, top, 0.05, 3)
    b.box(x0 + 0.06, y0 + 0.06, 1.13, x1 - 0.06, y1 - 0.06, 1.18, "gold")
    for x in (x0 + 0.12, x1 - 0.2):
        for y in (y0 + 0.12, y1 - 0.2):
            b.box(x, y, 0, x + 0.08, y + 0.08, 1.13, "gold")
    b.soft(x0 + 0.14, y0 + 0.14, 0.3, x1 - 0.14, y1 - 0.14, 0.4, "veneer", 0.02, 2)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    b.soft(cx - 0.75, cy - 0.95, 1.34, cx + 0.05, cy - 0.05, 1.45, "v_navy", 0.02, 2)
    b.soft(cx - 0.68, cy - 0.88, 1.45, cx - 0.02, cy - 0.12, 1.54, "linen", 0.02, 2)
    b.turned(cx - 0.35, cy - 0.5, [(0.1, 1.54), (0.24, 1.62), (0.27, 1.72), (0.23, 1.71), (0.1, 1.6)], "gold", 24)
    place(b, fl, "decor.vase-ceramic", cx + 0.45, cy + 0.6, 1.43, 20, 0.8)
    b.turned(cx + 0.15, cy + 0.95, [(0.09, 1.34), (0.12, 1.4), (0.11, 1.62), (0.05, 1.64)], "ceramic", 18)


def bed(b, x0, y0, x1, y1, face, key="v_navy", head="ivoryf", c2="v_gold"):
    w, d, cx, cy = frame_of(x0, y0, x1, y1, face)
    b.at(cx, cy, 0.05, face)
    k, h = w / 2, d / 2
    b.box(-k + 0.25, -h + 0.3, 0, k - 0.25, h - 0.2, 0.28, "black")
    puff(b, -k, -h + 0.02, 0.25, k, h - 0.25, 0.98, head, 14)
    n = max(6, round((w + 0.3) / 0.52))
    s = (w + 0.3) / n
    for i in range(n):
        puff(b, -k - 0.15 + i * s, h - 0.48, 0.3, -k - 0.15 + (i + 1) * s, h - 0.03, 4.7, head, 9, 8)
    b.box(-k - 0.2, h - 0.5, 0.05, -k - 0.15, h, 4.72, "gold")
    b.box(k + 0.15, h - 0.5, 0.05, k + 0.2, h, 4.72, "gold")
    puff(b, -k + 0.06, -h + 0.08, 0.9, k - 0.06, h - 0.45, 1.68, "linen", 10)
    spread(b, w - 0.06, -h + 0.06, h - 2.05, 1.78, 0.75, "linen", seed=int(cx * 7))
    spread(b, w + 0.0, -h + 0.9, -h + 2.5, 1.85, 0.85, key, seed=int(cx * 7), foot=False)
    puff(b, -k + 0.02, h - 2.4, 1.72, k - 0.02, h - 1.85, 1.93, "linen", 5)
    for s in (-1, 1):
        u = s * w / 4
        pillow(b, u, h - 0.72, 2.45, w * 0.44, 1.65, 0.62, "beige", 0.22)
        pillow(b, u, h - 1.08, 2.28, w * 0.42, 1.35, 0.6, "linen", 0.42)
        pillow(b, u * 0.8, h - 1.5, 2.18, 1.35, 1.3, 0.5, key, 0.5, -s * 0.06)
    pillow(b, 0, h - 1.85, 2.05, 1.9, 0.85, 0.45, c2, 0.55)


KIDS_OPEN = ()          # wardrobe doors shown open in the children's room, counted from the wall


def wardrobe(b, x0, y0, x1, y1, face, top, key="veneer", ajar=()):
    w, d, cx, cy = frame_of(x0, y0, x1, y1, face)
    b.at(cx, cy, 0.05, face)
    n = max(2, round(w / 1.75))
    s = w / n
    if not ajar:
        b.tall(-w / 2, -d / 2 + 0.09, 0, w / 2, d / 2, top, key)
    for i in range(n):
        u = -w / 2 + i * s
        if ajar and i not in ajar:
            b.tall(u, -d / 2 + 0.09, 0, u + s, d / 2, top, key)
        elif ajar:                                                  # open bay: oak lining, shelves, hanging clothes
            b.tall(u, d / 2 - 0.05, 0, u + s, d / 2, top, "oak")
            for a in (u, u + s - 0.05):
                b.tall(a, -d / 2 + 0.09, 0, a + 0.05, d / 2, top, "oak")
            b.tall(u, -d / 2 + 0.09, 6.88, u + s, d / 2, 6.98, key)
            for h in (0.15, 1.2, 2.25, top - 0.06):
                b.tall(u + 0.05, -d / 2 + 0.12, h, u + s - 0.05, d / 2 - 0.05, h + 0.06, "oak")
            b.rod((u + 0.05, 0.1, 6.55), (u + s - 0.05, 0.1, 6.55), 0.035, "black", 10)
            for k, c in enumerate(("linen", "taupef", "white", "greige", "beige", "taupef", "linen")):
                puff(b, u + 0.14 + k * 0.22, -0.5, 3.5 + 0.25 * (k % 3), u + 0.31 + k * 0.22, 0.62, 6.5, c, 4)
            for h in (0.21, 1.26):
                for k, c in enumerate(("beige", "white", "taupef")):
                    puff(b, u + 0.2, -0.5, h + k * 0.2, u + s - 0.25, 0.5, h + 0.2 + k * 0.2, c, 5)
        for lo, hi in ((0.2, 6.93), (7.02, top - 0.03)):
            if i in ajar and lo < 7:                                # swung open 80 degrees, hinge on the wall side
                c, sn = math.cos(math.radians(80)), math.sin(math.radians(80))
                for t0, t1, k in ((0, 0.075, key), (-0.015, 0, "oak")):
                    q = [(u + 0.12 + r * c - t * sn, -d / 2 - r * sn - t * c) for r, t in ((0, t0), (s - 0.024, t0), (s - 0.024, t1), (0, t1))]
                    b.add([(*v, h) for h in (lo, hi) for v in q], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(j, j + 4, (j + 1) % 4 + 4, (j + 1) % 4) for j in range(4)], k)
                continue
            b.tall(u + 0.012, -d / 2, lo, u + s - 0.012, -d / 2 + 0.09, hi, key)
            e = u + s - 0.1 if i % 2 == 0 else u + 0.06
            b.tall(e, -d / 2 - 0.035, lo, e + 0.04, -d / 2, hi, "gold")


def tv_wall(b, fl, x0, y0, x1, y1, face, stone="calacatta", side="veneer"):
    w, d, cx, cy = frame_of(x0, y0, x1, y1, face)
    top = H[fl] - 0.05
    b.at(cx, cy, 0.05, face)
    k, h = w / 2, d / 2
    m = k * 0.62
    b.tall(-m, h - 0.1, 0, m, h, top, stone)
    for s in (-1, 1):
        lo, hi = sorted((s * m, s * k))
        b.tall(lo, h - 0.05, 0, hi, h, top, side)
        flutes(b, lo + 0.05, hi, h - 0.05, 0, top, side)
        b.tall(s * m - 0.03, h - 0.14, 0, s * m + 0.03, h, top, "gold")
    b.soft(-k + 0.1, -h, 0.75, k - 0.1, h - 0.1, 1.45, side, 0.03, 2)
    b.soft(-k + 0.06, -h - 0.03, 1.45, k - 0.06, h - 0.1, 1.54, "marquina", 0.02, 2)
    b.box(-k + 0.3, h - 0.35, 0.7, k - 0.3, h - 0.25, 0.74, "led")
    n = max(2, round(w / 2))
    for i in range(1, n):
        b.box(-k + w * i / n - 0.01, -h - 0.006, 0.78, -k + w * i / n + 0.01, -h + 0.02, 1.43, "gold")
    t = min(w * 0.62, 5.2)
    z = 2.55
    b.box(-t / 2 + 0.2, h - 0.16, z + 0.2, t / 2 - 0.2, h - 0.12, z + t * 0.565 - 0.2, "led")
    b.soft(-t / 2, h - 0.3, z, t / 2, h - 0.18, z + t * 0.565, "screen", 0.02, 2)
    c, si = ((1, 0), (0, 1), (-1, 0), (0, -1))[b.q]
    for u, name, sc in ((-k + 0.75, "decor.vase-tall", 1.0), (k - 0.8, "plant.table", 1.1)):
        place(b, fl, name, cx + u * c - (-0.1) * si, cy + u * si + (-0.1) * c, 1.6, 0, sc)


def bed_wall(b, fl, axis_rect, face, mode="wood"):
    """Reeded walnut and brass behind a bed, full height."""
    w, d, cx, cy = frame_of(*axis_rect, face)
    b.at(cx, cy, 0.05, face)
    top = H[fl] - 0.05
    b.tall(-w / 2, -0.01, 0, w / 2, 0.03, top, "veneer" if mode == "wood" else mode)
    if mode == "wood":
        flutes(b, -w / 2, -w / 2 + w * 0.2, -0.01, 0, top, "veneer")
        flutes(b, w / 2 - w * 0.2, w / 2, -0.01, 0, top, "veneer")
    for u in (-w / 2, -w * 0.3, w * 0.3, w / 2):
        b.tall(u - 0.02, -0.045, 0, u + 0.02, 0.03, top, "gold")


def counter(b, x0, y0, x1, y1, face, low="greige", top="calacatta", h=2.85, glowing=True):
    b.at()
    e = {"S": (0, -1), "N": (0, 1), "E": (1, 0), "W": (-1, 0)}[face]
    k = 0.1

    def inset(v):
        return (x0 + (v if e[0] < 0 else 0), y0 + (v if e[1] < 0 else 0), x1 - (v if e[0] > 0 else 0), y1 - (v if e[1] > 0 else 0))
    q = inset(k)
    b.box(q[0], q[1], 0.32, q[2], q[3], h - 0.18, low)
    q = inset(0.32)
    b.box(q[0], q[1], 0.05, q[2], q[3], 0.32, "black")
    q = inset(k + 0.02)
    b.box(q[0], q[1], h - 0.18, q[2], q[3], h - 0.1, "gold")
    b.soft(x0, y0, h - 0.1, x1, y1, h + 0.02, top, 0.02, 2)
    a0, a1 = (x0, x1) if e[1] else (y0, y1)
    n = max(1, round((a1 - a0) / 1.7))
    f = {"S": y0 + k, "N": y1 - k, "E": x1 - k, "W": x0 + k}[face]
    for i in range(n):
        u0, u1 = a0 + (a1 - a0) * i / n + 0.012, a0 + (a1 - a0) * (i + 1) / n - 0.012
        g = f + (e[0] + e[1]) * 0.05
        b.box(*((u0, f, 0.34, u1, g, h - 0.2) if e[1] else (f, u0, 0.34, g, u1, h - 0.2)), low)


def wall_units(b, x0, y0, x1, y1, face, key="veneer", z0=4.75, z1=6.95):
    w, d, cx, cy = frame_of(x0, y0, x1, y1, face)
    b.at(cx, cy, 0, face)
    b.box(-w / 2, -d / 2 + 0.06, z0, w / 2, d / 2, z1, key)
    n = max(1, round(w / 1.7))
    for i in range(n):
        b.box(-w / 2 + w * i / n + 0.012, -d / 2, z0 - 0.03, -w / 2 + w * (i + 1) / n - 0.012, -d / 2 + 0.06, z1, key)
    b.box(-w / 2 + 0.1, d / 2 - 0.35, z0 - 0.03, w / 2 - 0.1, d / 2 - 0.28, z0 - 0.005, "led")


def basin(b, fl, x0, y0, x1, y1, face, stone="calacatta", mirror=True):
    counter(b, x0, y0, x1, y1, face, "veneer", stone, 2.75)
    w, d, cx, cy = frame_of(x0, y0, x1, y1, face)
    r = min(0.7, 0.4 * min(w, d))
    b.at(cx, cy, 2.77, face)
    b.turned(0, -0.05, [(r * 0.7, 0), (r * 0.98, 0.16), (r, 0.4), (r * 0.95, 0.41), (r * 0.9, 0.2), (r * 0.5, 0.08)], "ceramic", 36, 1.15, 1.0)
    b.turned(0, -0.05, [(0.06, 0.082), (0.06, 0.09)], "gold", 12)
    b.rod((0, d / 2 - 0.14, 0), (0, d / 2 - 0.14, 0.95), 0.045, "gold")
    b.rod((0, d / 2 - 0.14, 0.93), (0, d / 2 - 0.62, 0.93), 0.035, "gold")
    b.turned(-w / 2 + 0.3, 0.1, [(0.09, 0), (0.1, 0.3), (0.04, 0.36), (0.03, 0.46)], "gold", 14)
    if mirror:
        m = min(w * 0.36, 1.05)
        b.at(cx, cy, 2.77, face)
        n = 48
        for rr, y, key in ((m + 0.07, d / 2 - 0.03, "led"), (m, d / 2 - 0.09, "mirror")):
            pts = [(rr * math.cos(2 * math.pi * i / n), y, 2.35 + rr * math.sin(2 * math.pi * i / n)) for i in range(n)]
            b.add(pts, [tuple(range(n))], key)
        ring = [(m * math.cos(2 * math.pi * i / n), 0, m * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        for p, q in zip(ring, ring[1:]):
            b.rod((p[0], d / 2 - 0.09, 2.35 + p[2]), (q[0], d / 2 - 0.09, 2.35 + q[2]), 0.035, "gold", 6)


def door(b, wall, a, c, hinge, swing, main=False):
    bp.door(b, wall, a, c, hinge, swing)
    ax, n0, n1 = wall
    f, t = 0.13, 0.13
    face, out = (n1 + 0.04, 1) if swing > 0 else (n0 - 0.04, -1)
    u = a + f if hinge == "a" else c - f - t
    leaf = c - a - 2 * f

    def put(v0, z0, v1, z1, d=0.012, key="gold"):
        q = (u - d, face + out * v0, z0, u + t + d, face + out * v1, z1)
        b.at().box(*(q if ax == "y" else (q[1], q[0], q[2], q[4], q[3], q[5])), key)
    for v in ((leaf * 0.3,) if not main else (leaf * 0.18, leaf * 0.5, leaf * 0.82)):
        put(v, 0.1, v + 0.035, CUT - 0.2)
    put(0.1, 3.05, leaf - 0.1, 3.08)
    put(leaf - 0.32, 2.6 if main else 2.9, leaf - 0.24, 4.6 if main else 3.7, 0.11)


def sconce(b, fl, x, y, z, face):
    b.at(x, y, z, face)
    b.box(-0.07, -0.05, -0.55, 0.07, 0, 0.55, "gold")
    b.turned(0, -0.16, [(0.09, -0.42), (0.09, 0.42)], "bulb", 16)
    c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[b.q]
    glow(fl, x + 0.35 * s, y - 0.35 * c, z, 7, 0.15)


# --- rooms -------------------------------------------------------------------------
OUTDOOR = {"Parking": "parking", "Front garden strip": "parking", "Shaft": "slab", "Lift": "emperador", "Kids balcony": "herringbone", "Front balcony": "herringbone", "Rear balcony": "herringbone"}
TILED = {(0, "Toilet (front)"): ("marquina", "calacatta"), (0, "Toilet (rear)"): ("emperador", "ivory"), (1, "Kids toilet"): ("calacatta", "calacatta"),
         (1, "Master toilet"): ("marquina", "calacatta"), (1, "Common toilet"): ("emperador", "ivory")}


def ground(Z):
    z = Z["Drawing room"]
    rug(z, 24.3, -2.9, 31.6, 5.6, 0)
    sofa(z, 25.4, 4.75, 30, 7.05, "S", 2)
    sofa(z, 31.05, -1.9, 33.5, 4.5, "W", 3)
    sofa(z, 25.4, -4.6, 30, -2.2, "N", 2)
    side_table(z, 0, 31.4, 5.3, 32.9, 6.8)
    side_table(z, 0, 31.4, -4.1, 32.9, -2.6, "N")
    centre_table(z, 0, 26.4, -0.5, 29.1, 2.9)
    z.at(33.57, 3.75, 0, "W")
    picture(z, 2.5, 3.3, "art0", 4.9)
    sconce(z, 0, 33.6, 5.6, 5, "W")
    sconce(z, 0, 33.6, -3.0, 3.9, "W")
    tray_ceiling(z, 0, (20.375, -5, 33.625, 7.125))
    ring_light(z.top, 27.75, 1.2, 8.0, 1.5)
    ring_light(z.top, 27.75, 1.2, 8.7, 0.95)
    for x, y in ((29.25, 1.2), (26.25, 1.2), (27.75, 2.7), (27.75, -0.3)):
        z.top.at().rod((x, y, 8.1), (27.75, 1.2, H[0]), 0.012, "gold", 6)
    glow(0, 27.75, 1.2, 7.7, 40, 1.0)

    z = Z["Bedroom (front)"]
    bed_wall(z, 0, (33.55, 8.0, 33.62, 18.4), "W")
    bed(z, 27.3, 10.2, 33.5, 16.2, "W", "v_navy")
    side_table(z, 0, 32, 16.45, 33.5, 17.8, "W")
    side_table(z, 0, 32, 8.6, 33.5, 9.95, "W")
    wardrobe(z, 21.2, 19.05, 29.4, 20.6, "S", H[0] - 0.62)
    tv_wall(z, 0, 20.8, 11.2, 21.95, 14.95, "E")
    drapes(z, ("x", 20.375, 20.75), 8, 11, 1, H[0] - 0.6)
    rug(z, 23.9, 9.0, 30, 17.4, 1)
    tray_ceiling(z, 0, (20.75, 7.5, 33.625, 19), 1.8)
    ring_light(z.top, 26.6, 13.2, 8.6, 1.0)
    glow(0, 26.6, 13.2, 8.2, 20, 0.7)

    z = Z["Toilet (front)"]
    basin(z, 0, 20.8, 21.05, 25, 22.9, "N")
    bp.wc(z, 29.48, 22.35, "W")
    z.remap = {"steel": "gold"}
    bp.shower(z, 33.6, 25.3, "W", (30.2, 23.8, 30.24, 26.85))
    z.remap = {}
    flat_ceiling(z, 0, (20.75, 21, 29.5, 26.875), [(23, 23.8), (26, 23.8), (28.6, 23.8)])
    flat_ceiling(z, 0, (29.5, 23.75, 33.625, 26.875), [(32, 25.3)])

    z = Z["Staircase and lift lobby"]
    hall(z, 0)
    place(z, 0, "plant.floor-tall", 22.2, 37.8, 0.05, 40, 1.15)

    z = Z["Store"]
    bp.shelves(z, 20.8, 50.9, 26.45, 52.45, "S")
    flat_ceiling(z, 0, (20.75, 46.5, 26.5, 52.5), [(23.6, 49)])
    z = Z["Toilet (rear)"]
    basin(z, 0, 26.92, 46.55, 29.9, 48.1, "N", "emperador")
    bp.wc(z, 33.6, 50.9, "W")
    z.remap = {"steel": "gold"}
    bp.shower(z, 33.6, 48, "W", (31.4, 49.5, 33.6, 49.54))
    z.remap = {}
    flat_ceiling(z, 0, (26.875, 46.5, 33.625, 52.5), [(28.6, 49), (32, 48), (31.6, 51)])

    z = Z["Bedroom (rear)"]
    bed_wall(z, 0, (25.0, 64.8, 31.6, 64.87), "S")
    bed(z, 22.7, 58.5, 28.8, 64.75, "S", "v_rust", "taupef")
    side_table(z, 0, 21.0, 63.3, 22.45, 64.75)
    side_table(z, 0, 29.05, 63.3, 30.5, 64.75)
    wardrobe(z, 31.7, 52.95, 33.6, 64.45, "W", H[0] - 0.62)
    sofa(z, 17.5, 57, 19.7, 61.6, "E", 2, "taupef", "v_rust", "v_gold")
    tv_wall(z, 0, 21.4, 52.9, 27.2, 53.95, "N", "emperador")
    drapes(z, ("y", 64.875, 65.25), 18.2, 24.6, -1, H[0] - 0.6)
    rug(z, 21.6, 56.4, 30, 62.4, 2)
    tray_ceiling(z, 0, (17.375, 52.875, 33.625, 64.875), 1.9)
    ring_light(z.top, 25, 59, 8.6, 1.1)
    glow(0, 25, 59, 8.2, 22, 0.7)

    z = Z["Pantry"]
    counter(z, 25.65, 68.4, 33.6, 69.85, "S")
    bp.sink(z, 30.4, 68.65, 32.2, 69.65, 2.87, 32.35)
    wall_units(z, 26.6, 68.9, 33.6, 69.85, "S")
    flat_ceiling(z, 0, (25.625, 65.25, 33.625, 69.875), [(28, 67), (31.6, 67)])

    z = Z["Parking"]
    for y in (4, 14, 24, 34, 44, 54, 63):
        z.top.at().box(4.5, y, H[0] - 0.06, 16.5, y + 0.12, H[0] - 0.02, "bulb")
        LIGHTS.append((0, "AREA", (10.5, y, H[0] - 0.1), 55, 3.4))
    for y in (10, 28.5, 45):
        sconce(z, 0, 0.75, y, 5.6, "E")
    for y in (11.8, 29, 38.6):
        sconce(z, 0, 20.375, y, 5.6, "W")
    z = Z["Front garden strip"]
    z.at().soft(20.42, -9.2, 0, 33.6, -7.7, 1.2, "marquina", 0.04, 2)
    for i in range(8):
        place(z, 0, "plant.floor-02", 21.3 + i * 1.6, -8.45, 0.05, i * 77, 0.9)


def hall(z, fl):
    """Lift lobby and staircase, both floors."""
    z.at()
    z.box(21.9, 45.0, 0.05, 27.5, 45.72, 2.6, "veneer")
    flutes(z, 21.9, 27.5, 45.0, 0.2, 2.5, "veneer", 0.14)
    z.soft(21.86, 44.92, 2.6, 27.54, 45.72, 2.7, "calacatta", 0.02, 2)
    z.at(25.1, 45.7, 0)
    picture(z, 3.0, 2.3, f"art{1 + fl}", 4.7)
    place(z, fl, "decor.vase-brass", 26.9, 45.35, 2.7, 0, 0.62)
    place(z, fl, "decor.books", 23, 45.35, 2.7, 0, 0.8)
    rect = (21.125, 39.75, 27.625, 45.75)
    tray_ceiling(z, fl, rect, 1.3, 0.55, 4)
    z.top.at().box(27.6, 40.9, 6.98, 27.66, 44.5, 7.6, "gold")
    if fl == 0:
        glow(0, 24.4, 36.5, 8.6, 22, 0.6)


def first(Z):
    kids_room(Z["Kids room"])

    z = Z["Kids toilet"]
    basin(z, 1, 12.05, 4.3, 13.72, 6.6, "W")
    bp.wc(z, 13.73, 3.05, "W")
    z.remap = {"steel": "gold"}
    bp.shower(z, 13.73, -0.2, "W", (10.6, 1.62, 13.72, 1.66))
    z.remap = {}
    flat_ceiling(z, 1, (7.75, -2.25, 13.75, 6.625), [(10, 4.8), (10, 1.8), (11.5, -0.6)], 1.6)

    z = Z["Kids balcony"]
    place(z, 1, "plant.floor-tall", 1.7, 5.1, 0.05, 0, 1.1)
    place(z, 1, "plant.floor-02", 6.3, -0.8, 0.05, 90, 0.9)

    z = Z["Master bedroom"]
    bed_wall(z, 1, (26.69, 4.0, 26.75, 14.3), "W")
    bed(z, 20.5, 6.5, 26.67, 12.5, "W", "v_teal", "ivoryf")
    side_table(z, 1, 25.15, 12.75, 26.65, 14.1, "W")
    side_table(z, 1, 25.15, 4.9, 26.65, 6.25, "W")
    tv_wall(z, 1, 14.17, 6.6, 15.3, 12.6, "E")
    sofa(z, 19.2, 16.7, 23.7, 18.95, "S", 2, "taupef", "v_teal", "v_gold")
    side_table(z, 1, 24.3, 17.35, 25.8, 18.85)
    rug(z, 17.4, 5.3, 23.4, 13.7, 1)
    z.at(21.5, 18.96, 0, "S")
    picture(z, 4.4, 2.6, "art1", 5.1)
    z.at()
    z.box(21.42, .4, 0.05, 26.72, 2.3, 1.2, "veneer")
    puff(z, 21.45, .42, 1.18, 26.7, 2.34, 1.66, "ivoryf", 8)
    for u, k in ((22.1, "v_teal"), (23.2, "v_gold"), (26.0, "v_teal")):
        pillow(z, u, 1.2, 2.2, 1.25, 1.25, 0.5, k, 0.0, 0.5)
    drapes(z, ("y", 1.625, 2), 17.95, 20.3, 1, H[1] - 0.6, False)
    tray_ceiling(z, 1, (14.125, 2, 26.75, 19), 2.0)
    flat_ceiling(z, 1, (21, .375, 26.75, 2), [(22.6, 1.2), (25, 1.2)], 0.6)
    ring_light(z.top, 20.4, 10, 9.2, 1.4)
    ring_light(z.top, 20.4, 10, 9.8, 0.85)
    glow(1, 20.4, 10, 8.8, 34, 0.9)

    z = Z["Front balcony"]
    place(z, 1, "plant.floor-tall", 33.2, -4.6, 0.05, 30, 1.1)
    place(z, 1, "plant.floor-tall", 13.5, -4.6, 0.05, 200, 1.1)
    z.remap = {"steel": "gold"}
    for x, f in ((22.0, "E"), (27.2, "W")):
        z.at(x, -3.1, 0.05, f)
        puff(z, -0.95, -0.85, 0.45, 0.95, 0.9, 1.25, "beige", 6)
        puff(z, -1.05, 0.55, 0.45, 1.05, 1.0, 2.3, "beige", 7)
        for s in (-1, 1):
            puff(z, s * 1.1, -0.85, 0.45, s * 0.8, 0.95, 1.75, "beige", 7)
        z.box(-0.9, -0.7, 0, 0.9, 0.8, 0.45, "black")
        pillow(z, 0, 0.35, 1.75, 1.2, 1.1, 0.4, "v_teal", 0.25)
    z.at(24.6, -3.1, 0.05)
    z.turned(0, 0, [(0.5, 0), (0.12, 0.08), (0.1, 1.35), (0.85, 1.42), (0.85, 1.52)], "gold", 32)
    z.turned(0, 0, [(0.9, 1.52), (0.9, 1.6)], "calacatta", 36)
    place(z, 1, "plant.table", 24.6, -3.1, 1.65, 0, 0.9)
    z.remap = {}

    z = Z["Dressing"]
    wardrobe(z, 27.15, 17.25, 33.6, 18.97, "S", H[1] - 0.6)
    wardrobe(z, 31.75, 10.05, 33.6, 17.2, "W", H[1] - 0.6)
    flat_ceiling(z, 1, (27.125, 10, 33.625, 19), [(29.3, 11.5), (29.3, 14), (29.3, 16.4)], 0.6)
    rug(z, 27.7, 11.2, 31.1, 16.4, 0)

    z = Z["Master toilet"]
    basin(z, 1, 31.9, 7.1, 33.6, 9.55, "W")
    bp.wc(z, 33.6, 5.75, "W")
    z.remap = {"steel": "gold"}
    bp.shower(z, 27.15, 2.3, "E", (27.15, 4.25, 33.6, 4.29))
    z.remap = {}
    flat_ceiling(z, 1, (27.125, .375, 33.625, 9.625), [(29.4, 7.4), (32.2, 7.6), (29, 2.3), (32, 2.3), (31, 5.5)], 1.4)

    z = Z["Common toilet"]
    bp.wc(z, 21.15, 25.85, "E")
    basin(z, 1, 21.15, 19.4, 25.4, 21.3, "N", "emperador")
    z.remap = {"steel": "gold"}
    bp.shower(z, 27.5, 19.4, "N", (25.75, 19.4, 25.79, 22.1))
    z.remap = {}
    bp.squat_pan(z, 31.7, 25.4)
    flat_ceiling(z, 1, (21.125, 19.375, 29.5, 26.875), [(23.4, 22.4), (26.6, 24), (27.6, 21)], 1.4)
    flat_ceiling(z, 1, (29.5, 23.875, 33.625, 26.875), [(31.5, 25.3)], 1.4)

    z = Z["Lobby and dining"]
    rug(z, 2.9, 26.5, 11.4, 35.8, 2)
    sofa(z, 3.8, 35.1, 10.3, 37.6, "S", 3, "ivoryf", "v_rust", "v_gold")
    sofa(z, .95, 27.9, 3.4, 34.3, "E", 3, "ivoryf", "v_rust", "v_gold")
    sofa(z, 3.8, 24.65, 10.3, 27.15, "N", 3, "ivoryf", "v_rust", "v_gold")
    side_table(z, 1, 1.1, 34.75, 2.6, 36.1)
    side_table(z, 1, 1.1, 25.1, 2.6, 26.55, "N")
    centre_table(z, 1, 5.4, 29.3, 7.9, 32.8, "calacatta")
    tv_wall(z, 1, 19.15, 28.6, 20.35, 38.4, "W")
    z.at(.79, 31.1, 0, "E")
    picture(z, 5.0, 3.0, "art2", 5.1)
    z.at(8.4, 51.46, 0, "S")
    picture(z, 4.6, 2.9, "art0", 4.8)
    sconce(z, 1, 4.9, 51.5, 5, "S")
    sconce(z, 1, 11.9, 51.5, 5, "S")
    dining(z)
    z.at()
    z.soft(.78, 38.3, 0.05, 3.75, 45.62, 1.25, "marquina", 0.04, 2)
    z.box(.9, 38.42, 1.25, 3.63, 45.5, 1.27, "pot")
    for i, (x, y) in enumerate(((1.7, 39.2), (2.8, 40.3), (1.6, 41.4), (2.8, 42.5), (1.7, 43.6), (2.8, 44.7))):
        place(z, 1, "plant.floor-02" if i % 2 else "plant.floor-tall", x, y, 0.1, i * 67, 1.0)
    pooja(z)
    tray_ceiling(z, 1, (.75, 24.5, 20.375, 37.125), 2.3, 0.7)
    tray_ceiling(z, 1, (3.75, 37.125, 20.375, 51.5), 2.3, 0.7)                     # nothing over the planters and pooja: as built, the slab is cut out there
    for r, zz in ((1.9, 8.2), (1.35, 8.9), (0.8, 9.6)):
        ring_light(z.top, 7, 31.1, zz, r)
    for a in range(3):
        z.top.at().rod((7 + 1.95 * math.cos(a * 2.09), 31.1 + 1.95 * math.sin(a * 2.09), 8.3), (7, 31.1, H[1]), 0.012, "gold", 6)
    glow(1, 7, 31.1, 7.9, 60, 1.2)
    for i in range(5):
        place(z, 1, "light.pendant-modern", 7.3 + i * 1.2, 43.6, 7.6 + (i % 2) * 0.35, 0, 0.62, True)
        glow(1, 7.3 + i * 1.2, 43.6, 7.45, 9, 0.35)

    z = Z["Passage"]
    tray_ceiling(z, 1, (14.125, 19.375, 20.375, 24.5), 1.3, 0.7)

    z = Z["Lift lobby"]
    hall(z, 1)
    z = Z["Staircase"]
    tray_ceiling(z, 1, (21.125, 27.25, 33.625, 39.75), 2.0, 0.6)
    for i, (x, y, zz) in enumerate(((27.4, 33.5, 1.5), (26.5, 32.6, 3.2), (28.3, 34.4, 4.6), (26.6, 34.6, 6.0), (28.2, 32.4, 7.4))):
        place(z, 1, "light.pendant-modern", x, y, zz, i * 50, 0.75, True)
        z.top.at().rod((x, y, zz + 2.2), (x, y, H[1]), 0.012, "gold", 6)
        glow(1, x, y, zz - 0.25, 12, 0.35)

    z = Z["Bedroom (rear)"]
    bed_wall(z, 1, (4.0, 51.88, 13.4, 51.94), "N")
    bed(z, 5.7, 51.97, 11.7, 58.15, "N", "v_plum", "taupef")
    side_table(z, 1, 4.05, 51.97, 5.45, 53.4, "N")
    side_table(z, 1, 11.95, 51.97, 13.3, 53.4, "N")
    wardrobe(z, .8, 53.05, 2.65, 64.45, "E", H[1] - 0.6)
    tv_wall(z, 1, 5.3, 63.7, 10.7, 64.83, "S", "emperador")
    sofa(z, 14.7, 58, 16.95, 62.6, "W", 2, "taupef", "v_plum", "v_gold")
    side_table(z, 1, 15.3, 63.2, 16.7, 64.4)
    rug(z, 4.4, 54.2, 13, 60.4, 2)
    drapes(z, ("y", 64.875, 65.25), 10.9, 16.5, -1, H[1] - 0.6)
    drapes(z, ("y", 64.875, 65.25), 3.2, 5.1, -1, H[1] - 0.6, False)
    tray_ceiling(z, 1, (.75, 51.875, 17, 64.875), 2.0)
    ring_light(z.top, 8.7, 58.3, 9.3, 1.1)
    glow(1, 8.7, 58.3, 8.9, 24, 0.7)

    z = Z["Kitchen store"]
    counter(z, 17.4, 59.6, 19.4, 64.85, "E")
    bp.sink(z, 17.7, 60.6, 19.1, 63.7, 2.87, 17.6)
    counter(z, 17.4, 56.75, 18.6, 59.6, "E")
    counter(z, 17.4, 55.15, 22.85, 56.75, "N")
    bp.shelves(z, 17.4, 55.15, 22.85, 56.1, "N")
    flat_ceiling(z, 1, (17.375, 55.125, 22.875, 64.875), [(20.4, 58), (20.4, 61.5)], 0.6)
    z = Z["Kitchen passage"]
    basin(z, 1, 17.42, 51.9, 19.6, 54.7, "E", "emperador")
    flat_ceiling(z, 1, (17.375, 46.5, 23.25, 54.75), [(20.3, 48.5), (20.3, 51.2), (21, 53.4)], 0.6)
    kitchen(Z["Kitchen"])

    z = Z["Rear balcony"]
    z.at()
    z.soft(.35, 67.9, 0.08, 2.35, 69.9, 2.9, "white", 0.06, 2)
    z.at(2.36, 68.9, 1.5, "E")
    z.add([(0.62 * math.cos(t), -0.02, 0.62 * math.sin(t)) for t in (2 * math.pi * i / 24 for i in range(24))], [tuple(range(24))], "screen")
    place(z, 1, "plant.floor-tall", 33.1, 69, 0.05, 0, 1.1)


def mushroom_lamp(b, fl, x, y, z):
    b.at(x, y, z)
    b.turned(0, 0, [(0.2, 0), (0.21, 0.03), (0.21, 0.55), (0.19, 0.58)], "oak", 28)
    b.turned(0, 0, [(0.03, 0.58), (0.03, 0.72)], "gold", 12)
    b.turned(0, 0, [(0.4, 0.66), (0.43, 0.8), (0.4, 0.98), (0.3, 1.14), (0.16, 1.22), (0.01, 1.24)], "shade", 32, caps=False)
    glow(fl, x, y, z + 0.95, 6, 0.2)


def study_chair(b, x, y, face):
    """Upholstered tub chair on a white five-star base."""
    b.at(x, y, 0.05, face)
    n, sec = 30, []
    for i in range(n + 1):
        t = math.radians(-122 + 244 * i / n)
        top = 1.95 + 0.95 * max(0, math.cos(t * 0.72)) ** 1.5
        c, sn = math.cos(t), math.sin(t)
        sec.append([(rr * sn, rr * c * 0.95 - 0.02, z) for rr, z in ((0.66, 1.42), (0.88, 1.7), (0.95, top - 0.08), (0.9, top), (0.83, top - 0.07), (0.74, 1.72), (0.56, 1.5))])
    m = len(sec[0])
    verts = [p for q in sec for p in q]
    faces = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)]
    b.add(verts, faces + [tuple(range(m)), tuple(range(n * m + m - 1, n * m - 1, -1))], "beige", True)
    puff(b, -0.76, -0.86, 1.34, 0.76, 0.66, 1.78, "beige", 5)
    b.turned(0, 0, [(0.13, 0.42), (0.13, 0.85), (0.07, 0.86), (0.07, 1.36)], "white", 18)
    b.turned(0, 0, [(0.3, 1.3), (0.3, 1.36)], "black", 18)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        c, sn = math.cos(a), math.sin(a)
        b.rod((0.08 * c, 0.08 * sn, 0.48), (0.95 * c, 0.95 * sn, 0.28), 0.055, "white", 8)
        b.rod((0.95 * c - 0.05 * sn, 0.95 * sn + 0.05 * c, 0.12), (0.95 * c + 0.05 * sn, 0.95 * sn - 0.05 * c, 0.12), 0.115, "black", 14)


def dried_flowers(b, x, y, z, scale=1.0):
    b.at(x, y, z)
    b.turned(0, 0, [(q * scale, h * scale) for q, h in ((0.09, 0), (0.17, 0.1), (0.18, 0.24), (0.1, 0.38), (0.08, 0.46), (0.1, 0.5))], "ceramic", 26)
    rnd = random.Random(int(y * 10))
    for _ in range(26):
        a, q, h = rnd.uniform(0, 6.28), rnd.uniform(0.03, 0.3) * scale, rnd.uniform(0.72, 0.98) * scale
        p = (q * math.cos(a), q * math.sin(a), h)
        b.rod((0, 0, 0.42 * scale), p, 0.008, "straw", 5)
        for k in range(3):
            c = [v + rnd.uniform(-0.035, 0.035) for v in p]
            puff(b, *(v - 0.026 for v in c), *(v + 0.026 for v in c), "straw", 2, 2)


def study_place(z, far):
    """One boy's floating desk and chair on the west wall; far mirrors it with a shelf tower at its end, stopping 2 feet short of the wardrobe so its doors open."""
    top = H[1] - 0.56

    def y(v):
        return 27.85 - v if far else v

    def box(x0, y0, z0, x1, y1, z1, key, put=z.box, *more):
        put(x0, min(y(y0), y(y1)), z0, x1, max(y(y0), y(y1)), z1, key, *more)
    s = -1 if far else 1
    if far:                                                    # no shelf tower at the window end
        z.at()
        box(.77, 7.6, 0.05, 2.15, 7.68, top, "oak", z.tall)
        box(.77, 7.68, 0.05, .84, 9.05, top, "oak", z.tall)
        for h in (3.95, 5.1, 6.25):
            box(.84, 7.68, h, 1.85, 9.0, h + 0.07, "oak")
        z.at(1.35, y(8.3), 6.32)
        z.turned(0, 0, [(0.14, 0), (0.27, 0.12), (0.3, 0.28), (0.24, 0.45), (0.13, 0.52), (0.12, 0.56)], "ceramic", 28)
        z.at()
        box(1.0, 7.95, 5.17, 1.6, 8.75, 5.24, "white")
        box(1.04, 8.0, 5.24, 1.56, 8.7, 5.31, "linen")
        z.at(1.32, y(8.35), 5.31)
        z.turned(0, 0, [(0.12, 0), (0.2, 0.04), (0.2, 0.3), (0.18, 0.3), (0.17, 0.06)], "ceramic", 28)
        dried_flowers(z, 1.35, y(8.35), 4.02, 0.85)
    # Floating desk, thick front with drawers
    z.at()
    box(.84, 7.68, 2.1, 2.9, 12.4, 2.56, "oak", z.soft, 0.015, 2)
    for v in (9.25, 10.8):
        box(2.895, v, 2.12, 2.905, v + 0.012, 2.5, "black")
    # Laptop and reading lamp
    z.at(1.95, y(9.7), 2.565, "E")
    z.soft(-0.55, -0.4, 0, 0.55, 0.36, 0.05, "steel", 0.02, 2)
    z.box(-0.48, -0.08, 0.05, 0.48, 0.28, 0.054, "black")
    for d, key in ((0.0, "screen"), (0.03, "steel")):
        z.add([(-0.55, 0.36 + d, 0.05), (0.55, 0.36 + d, 0.05), (0.55, 0.62 + d, 0.76), (-0.55, 0.62 + d, 0.76)], [(0, 1, 2, 3)], key)
    z.at(1.5, y(11.55), 2.565)
    z.turned(0, 0, [(0.26, 0), (0.26, 0.04), (0.02, 0.05), (0.02, 1.55)], "black", 24)
    z.rod((0, 0.2 * s, 1.42), (0.1, -0.85 * s, 1.46), 0.02, "black", 8)
    z.turned(0.1, -0.85 * s, [(0.13, 1.34), (0.13, 1.56)], "black", 20)
    z.turned(0.1, -0.85 * s, [(0.001, 1.335), (0.11, 1.335)], "spot", 16, caps=False)
    glow(1, 1.65, y(10.7), 3.8, 4, 0.12)
    study_chair(z, 3.95, y(9.9), "W")


def kids_room(z):
    """Light oak, white and black, for two boys: matching desks on the west wall, a shelf tower at the wardrobe end, low cabinets between."""
    z.remap = {"gold": "black", "veneer": "oak", "calacatta": "white"}
    z.top.remap = dict(z.remap)
    for far in (False, True):
        study_place(z, far)
    # Floating white cabinets with an oak top and black pulls
    z.at()
    z.box(.77, 11.2, 0.75, 2.12, 16.65, 2.02, "white")
    z.box(.77, 11.2, 2.02, 2.24, 16.65, 2.1, "oak")
    for i in range(3):
        y0 = 11.2 + i * 5.45 / 3
        z.box(2.12, y0 + 0.012, 0.76, 2.2, y0 + 1.805, 2.0, "white")
        z.rod((2.27, y0 + 0.52, 1.82), (2.27, y0 + 1.29, 1.82), 0.022, "black", 8)
        for y in (y0 + 0.54, y0 + 1.27):
            z.rod((2.2, y, 1.82), (2.27, y, 1.82), 0.016, "black", 6)
    # On the cabinets
    z.box(1.05, 12.6, 2.1, 1.75, 13.4, 2.18, "white")
    z.box(1.1, 12.65, 2.18, 1.7, 13.33, 2.25, "linen")
    puff(z, 1.25, 12.8, 2.25, 1.55, 13.15, 2.42, "greige", 3)
    dried_flowers(z, 1.45, 13.9, 2.1, 1.05)
    mushroom_lamp(z, 1, 1.5, 14.8, 2.1)
    z.at(.79, 13.925, 0, "E")
    picture(z, 2.9, 3.9, "artk", 4.75)
    bed_wall(z, 1, (13.69, 9.4, 13.75, 19.4), "W", "oak")
    bed(z, 7.5, 11.4, 13.65, 17.4, "W", "taupef", "beige", "v_rust")
    for y0, y1 in ((17.65, 19), (9.8, 11.15)):
        side_table(z, 1, 12.15, y0, 13.65, y1, "W", False)
        mushroom_lamp(z, 1, 12.9, (y0 + y1) / 2, 1.71)
    wardrobe(z, .8, 22.35, 8.4, 24.08, "S", H[1] - 0.62, "white", KIDS_OPEN)
    drapes(z, ("y", 6.625, 7), .95, 7.1, 1, H[1] - 0.56)
    rug(z, 5.0, 10.4, 10.6, 18.4, "k")
    flat_ceiling(z, 1, (.75, 7, 13.75, 22.35), [(x + d, y) for x in (3.2, 7.2, 11.2) for y in (9.6, 14.6, 19.6) for d in (-0.24, 0.24)], 0.55, 17, 75)
    glow(1, 7.2, 14.6, 9, 20, 0.9)
    z.remap, z.top.remap = {}, {}


def dining(z):
    z.at(0, 0, 0.05)
    z.soft(6.85, 41.8, 2.36, 12.55, 45.4, 2.5, "calacatta", 0.06, 4)
    z.box(7.0, 41.95, 2.31, 12.4, 45.25, 2.36, "gold")
    for x in (8.2, 11.2):
        z.turned(x, 43.6, [(0.62, 0), (0.62, 0.1), (0.42, 0.14), (0.36, 1.2), (0.5, 2.31)], "gold", 40)
    for i in range(3):
        for y, turn in ((46.0, 180), (41.2, 0)):
            place(z, 1, "chair.dining", 7.95 + i * 1.75, y, 0.05, turn)
    place(z, 1, "chair.dining", 6.05, 43.6, 0.05, -90)
    place(z, 1, "chair.dining", 13.35, 43.6, 0.05, 90)
    z.at(9.7, 43.6, 2.55)
    for u, v in [(u, v) for u in (-1.75, 0, 1.75) for v in (-1.25, 1.25)] + [(-2.35, 0), (2.35, 0)]:
        z.turned(u, v, [(0.44, 0), (0.46, 0.03)], "gold", 28)
        z.turned(u, v, [(0.3, 0.03), (0.4, 0.05), (0.38, 0.06)], "ceramic", 28)
        s = math.copysign(0.42, v) if v else 0
        z.turned(u + 0.42 * (0 if not v else 1), v - s if v else 0.45, [(0.09, 0), (0.02, 0.02), (0.02, 0.28), (0.1, 0.36), (0.11, 0.62)], "glass", 14)
    place(z, 1, "decor.vase-brass", 9.7, 43.6, 2.55, 0, 0.5)
    for u in (-0.8, 0.8):
        z.turned(u, 0, [(0.16, 0), (0.05, 0.03), (0.04, 0.7), (0.09, 0.74)], "gold", 16)
        z.turned(u, 0, [(0.045, 0.74), (0.04, 1.35)], "linen", 12)


def pooja(z):
    z.at()
    for y in (45.7, 51.28):
        z.tall(.78, y, 0.05, 3.75, y + 0.1, H[1] - 0.7, "veneer")
        for i in range(6):
            z.tall(0.95 + i * 0.5, y - 0.03, 0.05, 1.0 + i * 0.5, y + 0.13, H[1] - 0.7, "gold")
    z.tall(.77, 45.8, 0.05, .84, 51.28, H[1] - 0.7, "onyx")
    z.soft(.84, 46.3, 0.05, 2.7, 50.8, 2.3, "calacatta", 0.03, 2)
    z.box(2.66, 46.35, 1.1, 2.72, 50.75, 1.14, "gold")
    z.soft(.84, 46.2, 2.3, 2.85, 50.9, 2.42, "calacatta", 0.03, 2)
    z.soft(.9, 47.3, 2.42, 2.3, 49.8, 2.85, "calacatta", 0.03, 2)
    for y in (46.7, 50.4):
        z.turned(1.7, y, [(0.2, 2.42), (0.2, 2.52), (0.13, 2.6), (0.12, 5.2), (0.22, 5.32), (0.22, 5.42)], "calacatta", 28)
        z.turned(1.7, y, [(0.21, 2.5), (0.21, 2.54)], "gold", 28)
    z.box(.86, 46.4, 5.42, 2.4, 50.7, 5.62, "calacatta")
    z.box(2.38, 46.4, 5.48, 2.43, 50.7, 5.54, "gold")
    z.turned(1.6, 48.55, [(1.0, 5.62), (1.06, 5.85), (0.95, 6.2), (0.62, 6.55), (0.22, 6.8), (0.06, 6.95)], "calacatta", 36, 0.72, 1.35)
    z.turned(1.5, 48.55, [(0.3, 2.85), (0.42, 3.0), (0.46, 3.25), (0.3, 3.5), (0.17, 3.6), (0.24, 3.72)], "gold", 28)
    z.turned(1.5, 48.55, [(0.13, 3.7), (0.2, 3.9), (0.12, 4.15), (0.02, 4.3)], "pot", 18)
    for y in (47.0, 50.1):
        z.turned(2.4, y, [(0.13, 2.42), (0.03, 2.5), (0.03, 2.95), (0.15, 3.02), (0.13, 3.08)], "gold", 18)
        z.turned(2.4, y, [(0.035, 3.06), (0.045, 3.14), (0.005, 3.28)], "bulb", 10)
    glow(1, 2.2, 48.55, 4.9, 12, 0.3)


def kitchen(z):
    counter(z, 23.55, 62.95, 31.65, 64.85, "S")
    counter(z, 31.65, 53.8, 33.6, 64.85, "W")
    counter(z, 23.27, 53.35, 24.85, 58.9, "E")
    counter(z, 23.27, 51.55, 27.8, 53.35, "N", "veneer")
    z.at(25.5, 51.7, 0)
    flutes(z, -2.2, 2.25, -0.05, 0.3, 2.65, "veneer")
    z.at()
    z.soft(23.27, 51.4, 2.76, 27.95, 53.4, 2.92, "calacatta", 0.03, 2)
    z.box(26.05, 64.79, 2.87, 29.95, 64.86, 6.95, "calacatta")
    z.box(33.55, 53.8, 2.87, 33.61, 64.85, 4.75, "calacatta")
    wall_units(z, 32.45, 53.85, 33.6, 64.8, "W")
    wall_units(z, 32.15, 63.7, 33.55, 64.8, "S")
    z.at()
    z.soft(26.9, 63.15, 2.87, 29.1, 64.6, 2.92, "screen", 0.02, 2)
    for x in (27.4, 28.6):
        for y in (63.5, 64.25):
            z.turned(x, y, [(0.25, 2.92), (0.25, 2.97), (0.1, 2.99)], "black", 20)
            z.turned(x, y, [(0.1, 2.97), (0.12, 3.0)], "gold", 16)
    z.soft(26.8, 63.55, 5.5, 29.2, 64.8, 5.75, "gold", 0.03, 2)
    z.tall(27.4, 64.0, 5.75, 28.6, 64.8, H[1] - 0.65, "gold")
    z.box(27.2, 63.8, 5.49, 28.8, 64.0, 5.5, "led")
    z.tall(31.7, 51.95, 0.05, 33.6, 53.78, H[1] - 0.65, "greige")
    for lo, hi in ((1.4, 2.95), (3.05, 4.6)):
        z.soft(31.63, 52.08, lo, 31.72, 53.65, hi, "screen", 0.02, 2)
        z.rod((31.52, 52.25, hi - 0.14), (31.52, 53.48, hi - 0.14), 0.035, "gold")
    z.soft(31.5, 48.95, 0.08, 33.55, 51.5, 6.3, "steel", 0.05, 2)
    z.box(31.46, 50.2, 0.2, 31.51, 50.24, 6.2, "black")
    for y in (50.0, 50.42):
        z.rod((31.38, y, 1.6), (31.38, y, 5.0), 0.045, "gold")
    z.tall(31.6, 48.9, 6.4, 33.6, 51.9, H[1] - 0.65, "greige")
    z.box(31.65, 48.86, 0.05, 33.6, 48.94, 6.95, "greige")
    wardrobe(z, 31.65, 46.55, 33.6, 48.85, "W", H[1] - 0.65, "greige")
    for x in (24.5, 26.6):
        z.at(x, 50.75, 0.05)
        z.turned(0, 0, [(0.55, 0), (0.55, 0.04), (0.07, 0.09), (0.05, 1.95)], "gold", 28)
        puff(z, -0.6, -0.55, 1.95, 0.6, 0.6, 2.3, "leather", 4)
        puff(z, -0.6, -0.72, 2.15, 0.6, -0.48, 3.05, "leather", 5)
        place(z, 1, "light.pendant-modern", x, 52.4, 6.1, 0, 0.55, True)
        glow(1, x, 52.4, 5.9, 9, 0.3)
    z.at()
    z.turned(29.9, 64.0, [(0.12, 2.87), (0.14, 3.2), (0.1, 3.25)], "ceramic", 18)
    z.turned(24.9, 52.5, [(0.12, 2.92), (0.34, 3.0), (0.4, 3.14), (0.36, 3.14), (0.12, 3.02)], "ceramic", 28)
    for a in range(5):
        z.turned(24.9 + 0.17 * math.cos(a * 1.26), 52.5 + 0.17 * math.sin(a * 1.26), [(0.04, 3.02), (0.11, 3.1), (0.11, 3.18), (0.03, 3.26)], ("v_gold", "v_rust", "leaf2")[a % 3], 14)
    place(z, 1, "plant.table", 32.9, 58, 2.87, 0, 1.2)
    place(z, 1, "decor.vase-ceramic", 24.2, 64.2, 2.87, 0, 0.8)
    tray_ceiling(z, 1, (23.25, 51.5, 33.625, 64.875), 2.2, 0.65)
    flat_ceiling(z, 1, (23.25, 46.5, 33.625, 51.5), [(25.5, 49), (29.5, 49)], 0.65)


def doors_windows(Z, fl):
    if fl == 0:
        L, C = ("x", 20.375, 20.75), ("x", 20.375, 21.125)
        door(Z["Toilet (front)"], L, 23.6, 26.3, "c", 1)
        door(Z["Bedroom (front)"], L, 15.2, 18.4, "c", 1)
        bp.window(Z["Bedroom (front)"].at(), L, 8, 11, 3.1)
        door(Z["Staircase and lift lobby"], C, 40.3, 44, "c", 1, True)
        door(Z["Store"], L, 46.7, 49.2, "a", 1)
        door(Z["Toilet (rear)"], ("y", 52.5, 52.875), 27.5, 30.2, "a", -1)
        door(Z["Bedroom (rear)"], ("x", 17, 17.375), 53.1, 56.2, "a", 1)
        bp.window(Z["Bedroom (rear)"], ("y", 64.875, 65.25), 18.2, 24.6, 3.1, 3)
        door(Z["Pantry"], ("x", 25.25, 25.625), 65.4, 68.1, "a", 1)
        bp.window(Z["Toilet (front)"], ("y", 23.375, 23.75), 30.2, 32, 3.1, 1)
        return
    rear = ("y", 64.875, 65.25)
    door(Z["Lobby and dining"], ("x", 20.375, 21.125), 40.2, 44.6, "c", -1, True)
    door(Z["Bedroom (rear)"], ("y", 51.5, 51.875), 13.9, 16.9, "c", 1)
    bp.window(Z["Bedroom (rear)"], rear, 3.2, 5.1, 3.1, 1)
    bp.window(Z["Bedroom (rear)"], rear, 10.9, 16.5, 3.1, 2)
    door(Z["Kitchen store"], rear, 20.1, 22.8, "a", 1)
    bp.window(Z["Kitchen"], rear, 23.3, 26, 3.1)
    bp.window(Z["Kitchen"], rear, 30, 32.1, 3.1, 1)
    door(Z["Kids room"], ("x", 13.75, 14.125), 20.7, 23.9, "c", -1)
    door(Z["Master bedroom"], ("y", 19, 19.375), 14.4, 17.7, "a", -1)
    door(Z["Common toilet"], ("x", 20.375, 21.125), 21.8, 24.6, "c", 1)
    bp.window(Z["Common toilet"], ("x", 29.5, 29.875), 21.3, 23.2, 3.1, 1)
    door(Z["Master bedroom"], ("y", 1.625, 2), 14.7, 17.8, "a", 1)
    bp.window(Z["Master bedroom"], ("y", 1.625, 2), 17.8, 20.375, 1.5, 1)
    bp.window(Z["Master bedroom"], ("y", 0, .375), 21.5, 26.6, 1.5, 3)
    bp.window(Z["Master toilet"], ("y", 0, .375), 29.9, 32.4, 3.1)
    bp.window(Z["Kids room"], ("y", 6.625, 7), .75, 7.2, 0, 2)
    door(Z["Kids toilet"], ("y", 6.625, 7), 8.2, 10.7, "a", -1)
    bp.window(Z["Kids toilet"], ("x", 7.375, 7.75), -1.2, 1.1, 3.1, 1)
    door(Z["Master toilet"], ("y", 9.625, 10), 28.4, 31, "a", -1)
    z = Z["Dressing"].at()
    z.box(27.13, 15.8, 0.05, 27.22, 18.4, 6.85, "veneer")
    z.box(26.72, 14.2, 6.85, 27.3, 18.5, 6.98, "gold")


# --- assembly -------------------------------------------------------------------------
def shell(Z, fl):
    rooms = [dict(r) for r in ROOMS if r["floor"] == fl]
    for r in rooms:
        n, base = r["name"], r["wall"]
        f = OUTDOOR.get(n, "floor")                                 # one beige tile through every room
        w = TILED[fl, n][1] if (fl, n) in TILED else {"wall": "paint", "bathwall": "calacatta"}.get(base, "out")
        if n in ("Store", "Kitchen", "Kitchen store", "Pantry", "Kitchen passage"):
            w = "trim"
        if n == "Kids room":
            w = "plain"
        r["wall"], r["finish"] = f"{n}|{w}", f"{n}|{f}" if r["finish"] else None
    low, high = Router(Z), Router(Z, True)
    bp.solids(low, bp.bands(fl), rooms, ["ceil", "ceil", "cut"])
    bp.solids(high, [(CUT, H[fl], WALLS[fl], bp.C_COMMON, [])], rooms, ["ceil"])
    o = Z["outside"].at()
    holes = [(29.875, 19.375, 33.625, 23.375), (28.375, 40.5, 33.625, 45.75)] if fl == 0 else VOIDS
    area = [(0, -10, 34.375, 75.25)] if fl == 0 else SLAB1
    bp.plate(o, area, [] if fl == 0 else VOIDS, -0.6 if fl == 0 else -SLAB, 0, None, "ceil")
    xs = np.unique([v for r in [q["rect"] for q in rooms] + holes + area for v in (r[0], r[2])])
    ys = np.unique([v for r in [q["rect"] for q in rooms] + holes + area for v in (r[1], r[3])])
    def inside(r, x, y):
        return r[0] < x < r[2] and r[1] < y < r[3]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            x, y = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if not any(inside(a, x, y) for a in area) or (fl and any(inside(h, x, y) for h in holes)):
                continue
            hit = [r["finish"] for r in rooms if inside(r["rect"], x, y) and r["finish"]]
            key = hit[-1] if hit else ("outside|floor" if not (fl == 0 and (y < 7 or y > 65.25)) else "outside|parking")
            low.add([(xs[i], ys[j], 0.05), (xs[i + 1], ys[j], 0.05), (xs[i + 1], ys[j + 1], 0.05), (xs[i], ys[j + 1], 0.05)], [(0, 1, 2, 3)], key)
    if fl == 0:                                                     # thin stone bands frame the parking bays
        z = Z["Parking"].at()
        for q in ((1.1, 0.3, 1.3, 64.9), (19.8, 0.3, 20.0, 51.2), (1.3, 0.3, 19.8, 0.5), (1.3, 20, 19.8, 20.2), (1.3, 36.9, 19.8, 37.1), (1.3, 51.7, 16.4, 51.9), (1.3, 64.7, 16.4, 64.9)):
            z.add([(q[0], q[1], 0.055), (q[2], q[1], 0.055), (q[2], q[3], 0.055), (q[0], q[3], 0.055)], [(0, 1, 2, 3)], "greige")
    bp.lift(Z["Lift"])
    Z["Lift"].top.at().box(28.6, 40.7, 7.4, 33.4, 45.55, 7.5, "trim")
    Z["Lift"].top.box(29.2, 41.4, 7.38, 32.8, 44.8, 7.4, "bulb")
    glow(fl, 31, 43.1, 6.9, 22, 0.5)
    if fl == 0:
        bp.boundary(o)
    else:
        for z, pts in ((Z["Kids balcony"], [(.15, -0.1), (.15, -1.65), (7.3, -1.65)]), (Z["Front balcony"], [(12.55, -2.75), (12.55, -5.6), (34.2, -5.6), (34.2, -0.1)]),
                       (Z["Rear balcony"], [(.15, 65.35), (.15, 70.1), (34.2, 70.1), (34.2, 65.35)]), (Z["Lift lobby"], [(24.6, 34.5), (24.6, 36.2), (27.3, 36.2)])):
            z.remap = {"steel": "gold"}
            bp.railing(z, pts)
            z.remap = {}
    t = o.top.at()
    roofed = [r["rect"] for r in rooms if r["name"] not in ("Kids balcony", "Front balcony", "Rear balcony", "Shaft", "Lift", "Front garden strip", "Parking")] + ([(.75, 0, 20.375, 65.25)] if fl == 0 else [])
    bp.plate(t, roofed, [(28.375, 40.5, 33.625, 45.75)] + ([(24.625, 27.25, 33.625, 36.25), (27.375, 36.25, 33.625, 39.75), (21.125, 27.25, 24.625, 34.42)] if fl == 0 else [(0.75, 37.125, 3.75, 51.5)]), H[fl] - 0.02, H[fl], None, "ceil")


def load_model(name):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(LUX, "models", name + ".glb"))
    new = [o for o in bpy.data.objects if o not in old]
    bpy.context.view_layer.update()
    bm, mats = bmesh.new(), []
    for o in new:
        if o.type != "MESH":
            continue
        me = o.data.copy()
        me.transform(o.matrix_world)
        for uv in me.uv_layers:
            uv.name = "UVMap"
            break
        k = len(mats)
        mats += list(me.materials)
        for p in me.polygons:
            p.material_index += k
        bm.from_mesh(me)
    for o in new:
        bpy.data.objects.remove(o)
    out = bpy.data.meshes.new("Scan " + name)
    bm.to_mesh(out)
    bm.free()
    for m in mats:
        out.materials.append(m)
    for m in {m for m in mats if m}:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        src = b.inputs["Base Color"].links[0].from_socket if b and b.inputs["Base Color"].links else None
        if "pot" in m.name and "plant" in m.name and "leaves" not in m.name and src and name != "plant.table":
            h = m.node_tree.nodes.new("ShaderNodeHueSaturation")                 # terracotta pots become stone
            h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = 0.22, 1.35
            m.node_tree.links.new(src, h.inputs["Color"])
            m.node_tree.links.new(h.outputs[0], b.inputs["Base Color"])
        if b and name == "light.pendant-modern" and "glob" in m.name:
            b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (1, 0.80, 0.56, 1), 5
    return out


def build(side=0.0):
    """side = 0 stacks the floors as built; otherwise the first floor stands that many feet to the right."""
    LIGHTS.clear()
    PLACED.clear()
    random.seed(5)
    bp.make_textures()
    scene = bp.make_scene()
    bp.scene = scene
    for k, v in LOOK.items():
        bp.FINISH[k] = (k, v[0], v[1], v[2] if len(v) > 2 else 0, None, v[4] if len(v) > 4 and v[4] else 1.0)
    bp.M = {k: make_material(k) for k in LOOK}
    out = dict(scene=scene, zones=[{}, {}], objects=[{}, {}], cols=[], lift=[0.6, SLAB] if side else [0, STOREY[0]], side=side)
    for fl, title in enumerate(("Ground floor", "First floor")):
        Z = {r["name"]: Zone(f"{fl} {r['name']}") for r in ROOMS if r["floor"] == fl}
        Z.update(outside=Zone(f"{fl} outside"), caps=Zone(f"{fl} caps"), stairs=Zone(f"{fl} stairs"))
        col = bpy.data.collections.new(title)
        scene.collection.children.link(col)
        shell(Z, fl)
        doors_windows(Z, fl)
        (ground, first)[fl](Z)
        s = Z["stairs"]
        s.remap = s.top.remap = {"granite": "ivory", "wall": "trim", "veneer": "gold", "black": "gold"}
        bp.stair(s, s.top, (1, 3)[fl], bp.RISE[fl], (4, 6)[fl])
        for name, z in Z.items():
            out["objects"][fl][name] = [z.done(col, 0), z.top.done(col, 0)]
        out["zones"][fl] = Z
        out["cols"].append(col)
    models = {}
    for zone, fl, name, pos, turn, scale in PLACED:
        if name not in models:
            models[name] = load_model(name)
        ob = bpy.data.objects.new(f"{zone} / {name}", models[name])
        ob.location, ob.rotation_euler, ob.scale = [v * FT for v in pos], (0, 0, math.radians(turn)), (scale,) * 3
        out["cols"][fl].objects.link(ob)
    for fl in (0, 1):
        for ob in out["cols"][fl].objects:
            ob.location.x += side * fl * FT
            ob.location.z += out["lift"][fl] * FT
    bpy.context.view_layer.update()
    print("Luxury build:", sum(len(o.data.polygons) for c in out["cols"] for o in c.objects), "faces,", len(LIGHTS), "lights,", len(PLACED), "scanned pieces")
    return out
