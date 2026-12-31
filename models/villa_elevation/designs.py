"""Six finished designs for the front, all on the building exactly as it stands.

python designs.py N OUT.png WIDTH SAMPLES [--view right|front|left|gate|terrace|site1..site5] [--no-tree] [--day] [--travertine] [--rock] [--tile nord|nis|nexa|code|tide|ovalis|rigna|none] [--solid] [--tower mix|wood|grey] [--elevation] [--crop L B R T] [--save FILE.blend]
1 Stone and garden, 2 Teak and charcoal, 3 Concrete and terracotta, 4 Travertine and walnut, 5 Evening charcoal (--day shows it by daylight, --travertine puts
travertine in place of split stone on its first-floor balcony wall),
6 the same evening front in five materials, with a forward stone wall (--rock: carved ivory rock), jaali terrace,
safety screen (--solid: solid wall) and pebble garden.

Slabs, columns, openings, railings, ceiling light points, steps, ramp, compound wall and street tree come unchanged
from build_villa.py; a design only puts materials, thin cladding, light lines and planting on them.
VILLA_TEXTURES: folder of grey scans (see texture() for the names). Metres, z = 0 at the stilt floor.
"""
import math
import os
import random
import sys

import bpy
import bmesh  # after bpy, which provides it outside Blender
from mathutils import Matrix, noise

ARG = sys.argv[1:] if __name__ == "__main__" else ["1", "/tmp/x.png", "800", "8"]
N = int(ARG[0])
DUSK = N >= 5 and "--day" not in ARG
os.environ["VILLA_MOOD"] = "dusk" if DUSK else "day"
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_villa as bv  # noqa: E402
from build_villa import (GATE_Y, PB, PIER_H, PIERS, PL, PR, PT, ROAD_Z, W, XB0, XB1, XR0, XS, Z1B, Z1T, Z2B, Z2T, Z3B, Z3T,  # noqa: E402
                         M, Mat, Part, Vector, cut, frond, leaf_ball, light)

TEX = os.environ.get("VILLA_TEXTURES", "/tmp/villa_textures")
rng = random.Random(5)


# --- materials from scans ----------------------------------------------------
def texture(key, title, dark, light_c, img, size, rough=0.6, metal=0.0, bump=0.0, turn=False, vary=0.10, height=None, coat=0.0):
    """Grey scan -> two colours, laid by box projection in real size; each separate piece shifts and shades a little."""
    s = Mat(title, light_c, rough, metal)
    nt = s.nt
    geo = nt.nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / size,) * 3
    if turn == "ceiling":
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(90))
    elif turn:                                                    # grain upright instead of along the wall
        mp.inputs["Rotation"].default_value = (0, math.radians(90), 0)
    off = nt.nodes.new("ShaderNodeVectorMath")
    off.operation = "ADD"
    s.link(s.coords(), mp.inputs[0])
    s.link(mp.outputs[0], off.inputs[0])
    s.link(s.math("MULTIPLY", geo, 13.7), off.inputs[1])

    def image(name):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"
        t.projection, t.projection_blend, t.interpolation = "BOX", 0.1, "Cubic"
        s.link(off.outputs[0], t.inputs[0])
        return t.outputs[0]
    grey = image(img)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0.28, (*dark, 1), 0.72, (*light_c, 1)
    s.link(grey, ramp.inputs[0])
    tone = nt.nodes.new("ShaderNodeHueSaturation")
    s.link(s.math("ADD", 1 - vary, s.math("MULTIPLY", geo, 2 * vary)), tone.inputs["Value"])
    s.link(ramp.outputs[0], tone.inputs["Color"])
    s.link(tone.outputs[0], s.bsdf.inputs["Base Color"])
    if bump:
        s.bump(image(height or img), bump)
    s.bsdf.inputs["Coat Weight"].default_value = coat
    M[key] = s.mat
    return s


def travertine(key, dark, mid, light_c):
    """Horizontal beds with fine open pores."""
    s = Mat("Travertine", mid, 0.42)
    nt = s.nt
    geo = nt.nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 1.5, 8.0)
    off = nt.nodes.new("ShaderNodeVectorMath")
    off.operation = "ADD"
    s.link(s.coords(), mp.inputs[0])
    s.link(mp.outputs[0], off.inputs[0])
    s.link(s.math("MULTIPLY", geo, 41.0), off.inputs[1])
    a = s.node("ShaderNodeTexNoise", Scale=1.3, Detail=14.0, Distortion=1.1)
    s.link(off.outputs[0], a.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0.33, (*dark, 1), 0.68, (*light_c, 1)
    e.new(0.5).color = (*mid, 1)
    s.link(a.outputs[0], ramp.inputs[0])
    b = s.node("ShaderNodeTexNoise", Scale=7.0, Detail=8.0)
    s.link(off.outputs[0], b.inputs["Vector"])
    pore = nt.nodes.new("ShaderNodeValToRGB")
    pore.color_ramp.elements[0].position, pore.color_ramp.elements[0].color = 0.33, (0.55, 0.48, 0.41, 1)
    pore.color_ramp.elements[1].position, pore.color_ramp.elements[1].color = 0.38, (1, 1, 1, 1)
    s.link(b.outputs[0], pore.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1
    ins = [i for i in mix.inputs if i.type == "RGBA"]
    s.link(ramp.outputs[0], ins[0])
    s.link(pore.outputs[0], ins[1])
    tone = nt.nodes.new("ShaderNodeHueSaturation")
    s.link(s.math("ADD", 0.93, s.math("MULTIPLY", geo, 0.14)), tone.inputs["Value"])
    s.link(next(o for o in mix.outputs if o.type == "RGBA"), tone.inputs["Color"])
    s.link(tone.outputs[0], s.bsdf.inputs["Base Color"])
    s.bump(pore.outputs[0], 0.0015)
    M[key] = s.mat


def common_materials():
    texture("offwhite", "Texture paint - warm white", (0.66, 0.625, 0.56), (0.76, 0.725, 0.66), "plaster_c.png", 1.6, 0.85, bump=0.0015, vary=0.01)
    texture("creamstone", "Cream stone tile", (0.50, 0.455, 0.38), (0.66, 0.61, 0.53), "stone_c.png", 2.4, 0.55, bump=0.001, vary=0.05)
    texture("ashlar", "Split-face sandstone", (0.255, 0.20, 0.145), (0.60, 0.51, 0.40), "sandstone_c.png", 0.9, 0.9, bump=0.03, height="sandstone_h.png", vary=0.30)
    texture("concrete", "Board-marked concrete", (0.275, 0.265, 0.25), (0.385, 0.372, 0.35), "stone_c.png", 2.2, 0.82, bump=0.002, height="plaster_c.png", vary=0.07)
    texture("micro", "Micro-concrete, trowelled", (0.27, 0.264, 0.252), (0.345, 0.337, 0.322), "stone_c.png", 1.9, 0.7, bump=0.001, height="plaster_c.png", vary=0.0)
    texture("teak_h", "Teak-finish slat", (0.185, 0.077, 0.030), (0.42, 0.205, 0.090), "dark_wood_c.png", 1.5, 0.5, bump=0.001, vary=0.13)
    texture("teak_v", "Teak-finish louvre", (0.185, 0.077, 0.030), (0.42, 0.205, 0.090), "dark_wood_c.png", 1.5, 0.5, bump=0.001, turn=True, vary=0.13)
    texture("lime", "Honed limestone panel", (0.43, 0.365, 0.28), (0.565, 0.495, 0.40), "stone_c.png", 2.6, 0.6, bump=0.001, height="sandstone_h.png", vary=0.035)
    texture("rock", "Carved ivory rock", (0.42, 0.36, 0.28), (0.66, 0.60, 0.51), "sandstone_c.png", 1.4, 0.9, bump=0.012, height="rock_h.png", vary=0.0)
    texture("basalt", "Dark grey stone slab", (0.046, 0.046, 0.048), (0.082, 0.081, 0.082), "stone_c.png", 1.5, 0.45, bump=0.002, height="slate_c.png", vary=0.12)
    texture("blackgranite", "Black granite, polished", (0.0045, 0.0045, 0.005), (0.036, 0.036, 0.038), "granite_c.png", 0.40, 0.10, vary=0.10)
    texture("clay", "Flexible clay panel", (0.034, 0.035, 0.037), (0.086, 0.088, 0.091), "sandstone_c.png", 1.1, 0.95, bump=0.002, height="sandstone_c.png", vary=0.02)
    texture("clay_up", "Flexible clay panel, second floor", (0.080, 0.082, 0.085), (0.182, 0.186, 0.190), "sandstone_c.png", 1.1, 0.95, bump=0.002, height="sandstone_c.png", vary=0.02)
    for key, dark, light_c in (("rigna0", (0.135, 0.130, 0.122), (0.205, 0.198, 0.186)), ("rigna1", (0.180, 0.172, 0.160), (0.265, 0.255, 0.236)),    # tones measured on the catalogue pages
                               ("rigna2", (0.225, 0.220, 0.210), (0.330, 0.322, 0.302)), ("rigna3", (0.290, 0.282, 0.262), (0.420, 0.410, 0.382)),
                               ("ovalis", (0.043, 0.045, 0.048), (0.080, 0.083, 0.088)), ("ovalis_up", (0.079, 0.082, 0.087), (0.146, 0.151, 0.160))):
        texture(key, "Somany grey tile " + key, dark, light_c, "stone_c.png", 1.3, 0.80, bump=0.0008, height="sandstone_c.png", vary=0.05 if key[-1] in "0123" else 0.0)
    texture("conkraft", "Conkraft concrete, charcoal grey", *(((0.051, 0.060, 0.072), (0.073, 0.086, 0.103)) if DUSK else ((0.058, 0.060, 0.063), (0.083, 0.086, 0.090))), "stone_c.png", 0.9, 0.85, bump=0.0003, height="sandstone_c.png", vary=0.04)
    texture("conkraft_up", "Conkraft concrete, second floor", *(((0.086, 0.098, 0.112), (0.123, 0.140, 0.160)) if DUSK else ((0.093, 0.096, 0.101), (0.132, 0.137, 0.144))), "stone_c.png", 0.9, 0.85, bump=0.0003, height="sandstone_c.png", vary=0.04)
    texture("conkraft_black", "Conkraft concrete, black", (0.0095, 0.0105, 0.0120), (0.0145, 0.0160, 0.0180), "stone_c.png", 0.9, 0.70, bump=0.0003, height="sandstone_c.png", vary=0.04)
    texture("conkraft_black_up", "Conkraft concrete, black, second floor", (0.0160, 0.0172, 0.0190), (0.0240, 0.0258, 0.0285), "stone_c.png", 0.9, 0.70, bump=0.0003, height="sandstone_c.png", vary=0.04)
    for k in ("conkraft_black", "conkraft_black_up"):         # sealed matt: without this the grazing light turns the black brown
        next(n for n in M[k].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value = 0.12
    glow = Mat("Pocket light", (1.0, 0.66, 0.34), 0.5)
    glow.bsdf.inputs["Emission Color"].default_value = (1.0, 0.66, 0.34, 1)
    glow.bsdf.inputs["Emission Strength"].default_value = 95.0 if DUSK else 12.0
    M["pocket"] = glow.mat
    M["grout"] = Mat("Dark grey grout", (0.075, 0.074, 0.072), 0.9).mat
    texture("greymetal", "Grey powder-coated metal", (0.165, 0.168, 0.172), (0.200, 0.203, 0.207), "plaster_c.png", 1.5, 0.45, 0.25, vary=0.04)
    M["bronze"] = Mat("Dark bronze metal", (0.105, 0.058, 0.030), 0.45, 0.6).mat
    texture("pebble", "Black river pebbles", (0.016, 0.016, 0.017), (0.055, 0.054, 0.054), "stone_c.png", 0.5, 0.42, vary=0.35)
    texture("walnut_v", "Walnut-finish louvre", (0.075, 0.034, 0.019), (0.185, 0.092, 0.052), "dark_wood_c.png", 1.5, 0.5, bump=0.001, turn=True, vary=0.12)
    texture("walnut_h", "Walnut-finish slat", (0.075, 0.034, 0.019), (0.185, 0.092, 0.052), "dark_wood_c.png", 1.5, 0.5, bump=0.001, vary=0.12)
    texture("teak_c", "Teak-finish ceiling board", (0.185, 0.077, 0.030), (0.42, 0.205, 0.090), "dark_wood_c.png", 1.5, 0.5, bump=0.001, turn="ceiling", vary=0.13)
    texture("walnut_c", "Walnut-finish ceiling board", (0.075, 0.034, 0.019), (0.185, 0.092, 0.052), "dark_wood_c.png", 1.5, 0.5, bump=0.001, turn="ceiling", vary=0.12)
    texture("slate", "Natural cleft slate", (0.030, 0.029, 0.028), (0.105, 0.098, 0.090), "slate_c.png", 1.3, 0.7, bump=0.03, height="slate_h.png", vary=0.15)
    texture("terra", "Terracotta jaali", (0.25, 0.082, 0.040), (0.39, 0.145, 0.074), "plaster_c.png", 0.8, 0.85, bump=0.001, vary=0.12)
    texture("char", "Charcoal metal", (0.028, 0.027, 0.027), (0.036, 0.035, 0.034), "plaster_c.png", 1.5, 0.42, 0.35, vary=0.05)
    texture("asphalt", "Road", (0.085, 0.083, 0.080), (0.205, 0.20, 0.192), "granite_c.png", 1.1, 0.42 if DUSK else 0.9, bump=0.004, height="granite_h.png", vary=0.0)
    texture("pave", "Flamed granite paving", (0.17, 0.165, 0.158), (0.33, 0.32, 0.305), "granite_c.png", 1.0, 0.75, bump=0.001, vary=0.12)
    texture("bark", "Neem bark", (0.013, 0.010, 0.008), (0.270, 0.200, 0.150), "bark_c.png", 0.8, 0.95, bump=0.06, height="bark_h.png", vary=0.05)
    ramp = next(n for n in M["neem"].node_tree.nodes if n.type == "VALTORGB").color_ramp.elements
    ramp[0].color, ramp[1].color = (0.042, 0.098, 0.026, 1), (0.180, 0.275, 0.085, 1)
    M["gap"] = Mat("Shadow gap", (0.012, 0.011, 0.010), 0.9).mat
    for key, p in (("banana", ((0.045, 0.12, 0.02), (0.14, 0.26, 0.05))), ("trail", ((0.035, 0.10, 0.018), (0.13, 0.24, 0.05))), ("bloom", ((0.62, 0.20, 0.27), (0.80, 0.55, 0.60)))):
        m = M["shrub"].copy()
        m.name = key
        r = next(n for n in m.node_tree.nodes if n.type == "VALTORGB")
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*p[0], 1), (*p[1], 1)
        M[key] = m


# --- cladding ----------------------------------------------------------------
class Face:
    """A wall plane. u runs along it, z up, d outwards from it."""

    def __init__(self, part, at, out=0):
        self.p, self.at, self.out = part, at, out            # out: 0 faces the road, -1 left, 1 right

    def box(self, u0, u1, z0, z1, d0, d1, key):
        if u1 - u0 < 0.004 or z1 - z0 < 0.004:
            return
        if self.out == 0:
            self.p.box((u0, self.at - d1, z0), (u1, self.at - d0, z1), key)
        else:
            a, b = sorted((self.at + self.out * d0, self.at + self.out * d1))
            self.p.box((a, u0, z0), (b, u1, z1), key)


def pieces(u0, u1, z0, z1, holes):
    """A rectangle less its openings, as few upright pieces as possible."""
    xs = sorted({u0, u1, *(v for h in holes for v in h[:2] if u0 < v < u1)})
    for a, b in zip(xs, xs[1:]):
        for lo, hi in cut(z0, z1, [(h[2], h[3]) for h in holes if h[0] < (a + b) / 2 < h[1]]):
            if hi > lo:
                yield a, b, lo, hi


UP = "clay" if "--elevation" in ARG else "clay_up"            # both grey walls take one shade code; perspective views lift the shaded upper one
TILE = {"none": ""}.get(*[ARG[ARG.index("--tile") + 1]] * 2) if "--tile" in ARG else "nord" if N == 6 else ""      # none: the earlier combed grey ribs
LIT = TILE in ("nord", "nis", "nexa")                         # Conkraft tiles with their own small lights
CONKRAFT = LIT or TILE in ("code", "tide")
SHADE = "conkraft_black" if TILE == "nis" else "conkraft"     # Neu & Nis in black, the others in charcoal grey
GREY, GREY_UP = ((("lit", SHADE, TILE), ("lit", SHADE + ("" if "--elevation" in ARG else "_up"), TILE)) if CONKRAFT else (("tile", TILE), ("tile", TILE if TILE == "rigna" or "--elevation" in ARG else TILE + "_up"))) if TILE else (("clay", "clay", 0.60), ("clay", UP, 0.60))
AREAS = {}                                                    # (part, material) -> square metres of cladding, for the material key


def measure(name, key, area):
    AREAS[name, key] = AREAS.get((name, key), 0) + area


def raised_frame(f, u0, u1, z0, z1, key):
    """One pressed oval of the Ovalis tile: up to a rounded rim, then down to a flat field."""
    loops = []
    for inset, d in ((0.0, 0.0085), (0.0045, 0.0122), (0.0068, 0.0122), (0.0115, 0.0098)):
        a, b, c, e = u0 + inset, u1 - inset, z0 + inset, z1 - inset
        if b - a < 0.003 or e - c < 0.003:
            break
        r = max(0.0012, min(0.013 - inset * 0.7, (b - a) / 2 - 0.0005, (e - c) / 2 - 0.0005))
        loops.append([f.p.bm.verts.new((x + r * math.cos(t), f.at - d, z + r * math.sin(t))) for x, z, q in ((b - r, e - r, 0), (a + r, e - r, 1), (a + r, c + r, 2), (b - r, c + r, 3))
                      for t in (math.pi / 2 * (q + n / 3) for n in range(4))])
    slot, n = f.p.slot(key), 16
    faces = [(lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]) for lo, hi in zip(loops, loops[1:]) for i in range(n)] + [loops[-1]]
    for q in faces:
        f.p.bm.faces.new(q).material_index = slot


def moulding(f, a, b, lo, hi, shape, key, smooth=False):
    """An upright strip with the cross-section `shape`: (distance along the wall, depth) pairs from a to b."""
    bm, slot = f.p.bm, f.p.slot(key)
    pts = [(a, 0.003)] + shape + [(b, 0.003)]
    v = [[bm.verts.new((u, f.at - d, z)) for u, d in pts] for z in (lo, hi)]
    n = len(pts)
    for i in range(n - 1):
        q = bm.faces.new((v[0][i], v[0][i + 1], v[1][i + 1], v[1][i]))
        q.material_index, q.smooth = slot, smooth and 0 < i < n - 2
    for ring in (v[0][::-1], v[1]):                           # ends on their own points, so they do not bend the smooth shading
        bm.faces.new([bm.verts.new(q.co) for q in ring]).material_index = slot


def lit_tiles(f, u0, u1, z0, z1, kind, key, holes):
    """Conkraft Vivid tiles, 100 x 400 mm and 30 mm thick. nord: hollow ribbed Nord with a few rounded Nova that light the tile below;
    nis: flat Neu beside framed Nis pockets, some lit from the head; nexa: 10 mm at the head growing to a 30 mm lip, some lit under the lip.
    Betona panels, 300 x 900 mm, no light of their own: code: eight flat ribs; tide: five soft waves."""
    H, J, n = 0.4, 0.0008, max(1, round((u1 - u0) / 0.1))
    w, rng, nova = (u1 - u0) / n, random.Random(11), set()
    for q in pieces(u0, u1, z0, z1, holes):
        f.box(*q, 0.0, 0.004, "gap")

    def free(a, b, c, d):
        return c > z0 - 0.001 and d < z1 + 0.001 and not any(a < h[1] and b > h[0] and c < h[3] and d > h[2] for h in holes)

    def nord(x):                                              # 0..1 across the tile: a hollow of nine steps with fine grooves between
        k, r = min(8, int(x * 9)), (x * 9) % 1
        return 0.0135 + 0.0165 * ((k - 4) / 4) ** 2 - (0.0035 if r < 0.22 and 0 < k else 0)

    def section(a, b, lo, hi, fn, cuts):
        us = [min(max(a + J + c * (b - a - 2 * J), lo), hi) for c in cuts]
        out = []
        for u, c in zip(us, cuts):
            q = (u, fn(c))
            if not out or q != out[-1]:
                out.append(q)
        return out
    if kind in ("code", "tide"):
        H, n = 0.9, max(1, round((u1 - u0) / 0.3))
        w = (u1 - u0) / n
        if kind == "code":
            cuts, fn = sorted([0.0, 1.0] + [(k + e) / 8 for k in range(8) for e in (0.07, 0.15, 0.85, 0.93)]), lambda x: 0.0160 if 0.14 < x * 8 % 1 < 0.86 else 0.0085
        else:
            cuts, fn = [k / 60 for k in range(61)], lambda x: 0.0120 - 0.0065 * math.cos(2 * math.pi * 5 * x)
        for r in range(math.ceil((z1 - z0) / H)):
            for i in range(n):
                a, b = u0 + i * w, u0 + (i + 1) * w
                for ua, ub, lo, hi in pieces(a, b, max(z0, z1 - (r + 1) * H), z1 - r * H, holes):
                    if ub - ua > 0.004 and hi - lo > 0.004:
                        moulding(f, max(ua, a + J), min(ub, b - J), lo + J, hi - J, section(a, b, ua, ub, fn, cuts), key, kind == "tide")
        return
    ribs = sorted([0.0, 1.0] + [k / 9 + e for k in range(1, 9) for e in (-0.0005, 0.0005, 0.0240, 0.0250)])
    for r in range(math.ceil((z1 - z0) / H)):
        t, c = z1 - r * H, max(z0, z1 - (r + 1) * H)
        for i in range(n):
            a, b = u0 + i * w, u0 + (i + 1) * w
            if kind == "nord":
                near = {(i + x, r + y) for x in range(-3, 4) for y in (-1, 0)} | {(i - 1, r - 2), (i, r - 2), (i + 1, r - 2)}
                if 0 < i < n - 1 and free(a, b, c - 0.25, t) and not near & nova and rng.random() < 0.18:
                    nova.add((i, r))
                    moulding(f, a + J, b - J, c + J, t - J, [(a + J + x / 10 * (w - 2 * J), 0.015 + 0.017 * (1 - (x / 5 - 1) ** 2)) for x in range(11)], key)
                    f.box(a + 0.016, b - 0.016, c - 0.0045, c + J, 0.0165, 0.0265, "pocket")
                    continue
                for ua, ub, lo, hi in pieces(a, b, c, t, holes):
                    if ub - ua > 0.004 and hi - lo > 0.004:
                        shape = [(u, d) for u, d in section(a, b, ua, ub, nord, ribs)]
                        moulding(f, max(ua, a + J), min(ub, b - J), lo + J, hi - J, shape, key)
            elif kind == "nexa":
                lip = c + 0.020
                for ua, ub, lo, hi in pieces(a, b, c, t, holes):
                    f.box(max(ua, a + J), min(ub, b - J), lo + J, hi - J, 0.003, 0.010, key)
                if t - c > H - 0.01:
                    for ua, ub, lo, hi in pieces(a, b, c, lip, holes):
                        if hi - lo > 0.019:
                            f.box(max(ua, a + J), min(ub, b - J), lo + J, hi, 0.009, 0.030, key)
                    for e, s in ((a + J, 1), (b - J, -1)):    # the two cheeks, tapering to nothing at the head
                        if free(min(e, e + s * 0.017), max(e, e + s * 0.017), c, t):
                            bm, slot = f.p.bm, f.p.slot(key)
                            p = [bm.verts.new((e + s * u, f.at - d, z)) for u, d, z in ((0, 0.0095, lip - 0.001), (0.017, 0.0095, lip - 0.001), (0.012, 0.030, lip - 0.001), (0, 0.030, lip - 0.001),
                                                                                       (0, 0.0095, t - J), (0.0015, 0.0095, t - J), (0.001, 0.0105, t - J), (0, 0.0105, t - J))]
                            for q in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                                bm.faces.new([p[k] for k in (q if s > 0 else q[::-1])]).material_index = slot
                    if free(a, b, c - 0.25, t) and not {(i + x, r) for x in range(-6, 1)} & nova and rng.random() < 0.20:
                        nova.add((i, r))
                        f.box(a + 0.018, b - 0.018, c - 0.0045, c + J, 0.0125, 0.026, "pocket")
            elif (i + r) % 2 or not free(a, b, c, t) or t - c < H - 0.01:
                for ua, ub, lo, hi in pieces(a, b, c, t, holes):
                    f.box(max(ua, a + J), min(ub, b - J), lo + J, hi - J, 0.003, 0.030, key)
            else:
                e, g = 0.018, 0.021                           # frame width, sides and ends
                f.box(a + J, b - J, c + J, t - J, 0.003, 0.009, key)
                for q in ((a + J, a + e, c + J, t - J), (b - e, b - J, c + J, t - J), (a + e, b - e, c + J, c + g), (a + e, b - e, t - g, t - J)):
                    f.box(*q, 0.009, 0.030, key)
                if r and not {(i - 2, r), (i - 1, r - 1), (i + 1, r - 1), (i - 4, r)} & nova and rng.random() < 0.26:
                    nova.add((i, r))
                    f.box(a + e + 0.004, b - e - 0.004, t - g - 0.005, t - g, 0.010, 0.024, "pocket")   # at the head: seen from the street


def clad(f, u0, u1, z0, z1, style, holes=()):
    kind, key, *a = style
    measure(f.p.name, key, sum((b - a_) * (hi - lo) for a_, b, lo, hi in pieces(u0, u1, z0, z1, holes)))
    if kind == "panel":                                       # large sheets or tiles
        wide, high = a
        nu, nz = max(1, round((u1 - u0) / wide)), max(1, round((z1 - z0) / high))
        du, dz = (u1 - u0) / nu, (z1 - z0) / nz
        for q in pieces(u0, u1, z0, z1, holes):
            f.box(*q, 0.0, 0.004, "gap")
        for i in range(nu):
            for k in range(nz):
                for q in pieces(u0 + i * du + 0.003, u0 + (i + 1) * du - 0.003, z0 + k * dz + 0.003, z0 + (k + 1) * dz - 0.003, holes):
                    f.box(*q, 0.0, 0.020, key)
    elif kind in ("flute", "board"):                          # upright ribs, or shutter boards nearly flush
        pitch, width, depth = a
        for q in pieces(u0, u1, z0, z1, holes):
            f.box(*q, 0.0, 0.008, "gap" if kind == "flute" else key)
        n = max(1, round((u1 - u0) / pitch))
        p = (u1 - u0) / n
        for i in range(n):
            c = u0 + (i + 0.5) * p
            for q in pieces(c - width * p / pitch / 2, c + width * p / pitch / 2, z0, z1, holes):
                f.box(*q, 0.006, 0.008 + depth * (1 if kind == "flute" else rng.uniform(0.3, 1)), key)
    elif kind == "slat":                                      # horizontal boards
        pitch, width, depth = a
        for q in pieces(u0, u1, z0, z1, holes):
            f.box(*q, 0.0, 0.006, "gap")
        n = max(1, round((z1 - z0) / pitch))
        p = (z1 - z0) / n
        for i in range(n):
            joint = u0 + (u1 - u0) * rng.uniform(0.25, 0.75) if u1 - u0 > 2.4 else u1
            for lo, hi in ((u0, joint - 0.001), (joint + 0.001, u1)):
                if hi > lo:
                    for q in pieces(lo, hi, z0 + i * p, z0 + i * p + width * p / pitch, holes):
                        f.box(*q, 0.004, 0.006 + depth, key)
    elif kind == "ashlar":                                    # dry-laid split stone, each stone its own size and depth
        for q in pieces(u0, u1, z0, z1, holes):
            f.box(*q, 0.0, 0.012, "gap")
        z = z0
        while z < z1 - 0.01:
            h = min(rng.uniform(0.15, 0.27), z1 - z)
            if z1 - z - h < 0.07:
                h = z1 - z
            u = u0
            while u < u1 - 0.01:
                w = min(rng.uniform(0.16, 0.52), u1 - u)
                if u1 - u - w < 0.10:
                    w = u1 - u
                split = rng.random() < 0.5 and h > 0.14
                m = rng.uniform(0.38, 0.62) * h
                for lo, hi in (((z, z + m), (z + m, z + h)) if split else ((z, z + h),)):
                    for q in pieces(u + 0.004, u + w - 0.004, lo + 0.004, hi - 0.004, holes):
                        f.box(*q, 0.006, rng.uniform(0.030, 0.062), key)
                u += w
            z += h
    elif kind == "lit":
        lit_tiles(f, u0, u1, z0, z1, a[0], key, holes)
    elif kind == "tile":                                      # Somany 600 x 1200 mm punch tiles laid level, relief as on the catalogue page
        W, H, J = 1.2, 0.6, 0.0015
        for q in pieces(u0, u1, z0, z1, holes):
            f.box(*q, 0.0, 0.004, "grout")
        rng = random.Random(7)
        relief = []                                           # (u, u, z, z, depth, tone) of one tile; every tile has the same punch
        if key == "rigna":                                    # split strips, each its own length, height, depth and tone
            z = J
            while z < H - J - 0.001:
                h = rng.choice((0.013, 0.018, 0.024, 0.030, 0.036))
                h = H - J - z if H - J - z - h < 0.012 else h
                u = J
                while u < W - J - 0.001:
                    w = rng.choice((0.19, 0.24, 0.31, 0.42))
                    w = W - J - u if W - J - u - w < 0.13 else w
                    relief.append((u, u + w, z, z + h - 0.0006, rng.uniform(0.0095, 0.0165), "rigna%d" % rng.choices(range(4), (3, 4, 3, 1))[0]))
                    u += w
                z += h
        else:                                                 # Ovalis: six rows of raised rounded frames of mixed width
            relief = [(J, W - J, J, H - J, 0.0088, key)]
            for k in range(6):
                u = J + 0.002
                while u < W - 0.012:
                    w = rng.choice((0.030, 0.036, 0.044, 0.056, 0.072))
                    w = W - J - 0.002 - u if W - J - 0.002 - u - w < 0.030 else w
                    relief.append((u, u + w - 0.004, k * 0.1 + 0.005, k * 0.1 + 0.095, 0.0, key))
                    u += w
        for i in range(math.ceil((u1 - u0) / W)):
            for k in range(math.ceil((z1 - z0) / H)):
                a0, c0 = u0 + i * W, z0 + k * H
                for ua, ub, za, zb, d, tone in relief:
                    if k % 2 and key == "rigna":              # every second row turned end for end, so the strips do not repeat in columns
                        ua, ub, za, zb = W - ub, W - ua, H - zb, H - za
                    if a0 + ua < u1 and c0 + za < z1:
                        for q in pieces(a0 + ua, min(u1, a0 + ub), c0 + za, min(z1, c0 + zb), holes):
                            if d:
                                f.box(*q, 0.003, d, tone)
                            elif q[1] - q[0] > 0.016 and q[3] - q[2] > 0.016:
                                raised_frame(f, *q, tone)
    elif kind == "clay":                                      # flexible clay sheets hung upright, combed into fine ribs
        n = max(1, round((u1 - u0) / a[0]))
        w = (u1 - u0) / n
        for q in pieces(u0, u1, z0, z1, holes):
            f.box(*q, 0.0, 0.004, "gap")
        for i in range(n):
            lo, end = u0 + i * w + 0.006, u0 + (i + 1) * w - 0.006
            for q in pieces(lo, end, z0, z1, holes):
                f.box(*q, 0.002, 0.012, key)
            m = round((end - lo) / 0.036)
            for j in range(m):
                c = lo + (j + 0.5) * (end - lo) / m
                for h, d in ((0.0125, 0.020), (0.0075, 0.025)):                             # rounded rib in two steps
                    for q in pieces(c - h, c + h, z0, z1, holes):
                        f.box(*q, 0.010, d, key)
    elif kind == "rock":                                      # one carved rock face: facets and ridges, dying down at the openings
        step, deep = a
        nu, nz = round((u1 - u0) / step), round((z1 - z0) / step)
        du, dz = (u1 - u0) / nu, (z1 - z0) / nz
        bm, slot, V = f.p.bm, f.p.slot(key), {}

        def vert(i, k):
            if (i, k) not in V:
                u, z = u0 + i * du, z0 + k * dz
                edge = min([u - u0, u1 - u, z - z0, z1 - z] + [max(h[0] - u, u - h[1], h[2] - z, z - h[3]) for h in holes])
                q = Vector((u + 3 + 0.05 * noise.noise(Vector((u * 9, z * 9, 2))), z * 1.25 + 0.05 * noise.noise(Vector((u * 9, z * 9, 8))), 0.4))
                d = 0.0
                for scale, weight in ((1.7, 0.55), (4.3, 0.30), (10.5, 0.13)):              # chiselled planes, large to small
                    c = noise.voronoi(q * scale)[1][0]
                    tilt = noise.noise_vector(c * 3.7 + Vector((5.2, 1.3, 7.7)))
                    d += weight * (0.45 + 0.8 * noise.noise(c * 2.3) + 1.15 * tilt.dot(q * scale - c))
                d += 0.035 * noise.noise(q * 34)
                d = 0.03 + deep * max(0.0, d) * min(1.0, max(0.0, edge) / 0.05)
                V[i, k] = bm.verts.new((u, f.at - d, z))
            return V[i, k]
        for i in range(nu):
            for k in range(nz):
                cu, cz = u0 + (i + 0.5) * du, z0 + (k + 0.5) * dz
                if not any(h[0] - 0.01 < cu < h[1] + 0.01 and h[2] - 0.01 < cz < h[3] + 0.01 for h in holes):
                    q = bm.faces.new((vert(i, k), vert(i + 1, k), vert(i + 1, k + 1), vert(i, k + 1)))
                    q.material_index = slot
    elif kind == "jaali":                                     # terracotta blocks on a dark back, open cells lit from below
        cell, depth = a
        for q in pieces(u0, u1, z0, z1, holes):
            f.box(*q, 0.0, 0.006, "gap")
        nu, nz = max(1, round((u1 - u0) / cell)), max(1, round((z1 - z0) / (cell * 1.35)))
        du, dz = (u1 - u0) / nu, (z1 - z0) / nz
        for k in range(nz + 1):
            f.box(u0, u1, max(z0, z0 + k * dz - 0.013), min(z1, z0 + k * dz + 0.013), 0.004, depth, key)
        for i in range(nu + 1):
            for k in range(nz):
                f.box(max(u0, u0 + i * du - 0.012), min(u1, u0 + i * du + 0.012), z0 + k * dz + 0.013, z0 + (k + 1) * dz - 0.013, 0.004, depth - 0.006, key)
        for i in range(nu):
            for k in range(nz):
                s = (i + k) % 2
                x = u0 + i * du + 0.012 + (0 if s else du * 0.45)
                f.box(x, x + du * 0.55 - 0.024, z0 + k * dz + 0.013, z0 + (k + 1) * dz - 0.013, 0.004, depth * 0.55, key)


def light_line(part, x, y, z0, z1, side=1):
    """The upright linear light on the middle block: a black channel with a lit strip."""
    part.box((x - 0.022, y - 0.075, z0), (x + 0.022, y, z1), "black")
    part.box((x - 0.013, y - 0.080, z0 + 0.03), (x + 0.013, y - 0.073, z1 - 0.03), "strip")


def curve_panel(part, u0, u1, z0, z1, y, r, key, t=0.045):
    """A flat panel with one large quarter-round shoulder at its top left, as thin cladding on the block."""
    n = 40
    pts = [(u0, z0), (u1, z0), (u1, z1)] + [(u0 + r - r * math.sin(a), z1 - r + r * math.cos(a)) for a in (math.pi / 2 * i / n for i in range(n + 1))]
    part.prism([(u, y, z) for u, z in pts], (0, -t, 0), key)


# --- the shell, with the finishes of a design --------------------------------
class Design:
    title = ""
    swap = {}                                                 # part name -> {material key: material key}
    bands = ("offwhite",) * 3                                 # slab edges: first floor, terrace, roof
    soffit = None                                             # timber key for the ceilings under the slabs, or None for the white as fitted
    led = False                                               # light line inside the slab edges
    recess = left = terrace = ("panel", "offwhite", 1.6, 1.5)  # wall finishes: right balcony, left balcony, terrace
    pier = low = ("panel", "creamstone", 0.6, 0.6)
    gate = ("flute", "char", 0.06, 0.036, 0.022)
    entry = None                                              # own finish for the small gate
    lounge = False                                            # the furnished second-floor terrace


D = Design()
swaps = {}
_done = Part.done


def done(self, bevel=0.0):
    table = {k: v for name, t in swaps.items() if self.name.startswith(name) for k, v in t.items()}
    self.mats = [table.get(k, k) for k in self.mats]
    return _done(self, bevel)


def end_wall(part, x0, x1, z0, z1, y, holes):
    """The tall wall where the roof railing ends: grey clay panels, teak fins, or grey round the door with teak beside it."""
    kind = ARG[ARG.index("--tower") + 1] if "--tower" in ARG else "mix"
    f, wood, grey = Face(part, y), ("flute", "teak_v", 0.085, 0.048, 0.045), GREY_UP
    if kind == "mix":
        m = holes[0][1] + 0.05
        clad(f, x0, m, z0, z1, grey, holes)
        f.box(m, m + 0.02, z0, z1, 0.0, 0.055, "black")
        clad(f, m + 0.02, x1, z0, z1, wood, holes)
        light_line(part, x1 - 0.13, y - 0.01, z0, z1)     # one light line, full height as on the middle block
    else:
        clad(f, x0, x1, z0, z1, wood if kind == "wood" else grey, holes)
    part.box((x0, y - 0.075, z1), (x1, y - 0.03, z1 + 0.052), "black")                     # cap over the cladding
    for u0, u1, lo, hi in holes:                                                           # slim metal reveal round the door
        for a, b, c, d in ((u0, u0 + 0.02, lo, hi), (u1 - 0.02, u1, lo, hi), (u0, u1, hi - 0.02, hi)):
            part.box((a, y - 0.065, c), (b, y, d), "black")


def wall_finish(part, x0, x1, z0, z1, y, holes=(), **_):
    style = D.terrace if z0 > Z2B else D.left if x1 < XB0 + 0.1 else D.recess
    if z0 < 1:
        style = D.terrace
    if N == 6 and z1 > Z3B + 0.5:
        return end_wall(part, XS, x1, z0, z1, y, holes)
    clad(Face(part, y), x0, x1, z0, z1, style, holes)


_fascia = bv.fascia


def fascia(part, pts, z0, z1, key="acp", panel=1.22):
    k = 0 if z0 < 4 else 1 if z0 < 8 else 2
    runs = [[pts[0]]]
    for a, b in zip(pts, pts[1:]):                            # the block keeps its own cladding, floor to floor
        if k < 2 and max(a[0], b[0]) < XR0 + 0.1 and min(a[0], b[0]) > XB0 - 0.1 and min(a[1], b[1]) > -PR + 0.1:
            runs.append([b])
        else:
            runs[-1].append(b)
    for r in runs:
        if len(r) > 1:
            _fascia(part, r, z0, z1, D.bands[k], 1.75)
            measure(part.name, D.bands[k], (z1 - z0) * sum(math.dist(a[:2], b[:2]) for a, b in zip(r, r[1:])))


_down = bv.downlight


def downlight(x, y, z, power=1.0):
    _down(x, y, z - (0.022 if D.soffit else 0), power)


def soffits():
    """Timber boards under the slab edges, light points where they are on site."""
    areas = [(0.03, XB0, -PL + 0.03, 0.0, Z1B), (XB0, XR0, -PB + 0.03, 0.0, Z1B), (XR0, W - 0.03, -PR + 0.03, 0.0, Z1B),
             (0.03, XB0 - 0.06, -PL + 0.03, 1.72, Z2B), (XB1 + 0.05, W - 0.03, -PR + 0.03, 0.0, Z2B), (XB1 + 0.05, 6.17, 0.0, 0.42, Z2B),
             (0.03, XS - 0.03, -PT + 0.03, 0.0, Z3B)]
    if D.soffit:
        p = Part("Timber ceilings")
        for x0, x1, y0, y1, z in areas:
            p.box((x0, y0, z - 0.004), (x1, y1, z - 0.001), "gap")
            measure(p.name, D.soffit, (x1 - x0) * (y1 - y0))
            n = max(1, round((y1 - y0) / 0.115))
            d = (y1 - y0) / n
            for i in range(n):
                a = x0
                while a < x1 - 0.01:
                    b = min(x1, a + rng.uniform(1.6, 3.0))
                    p.box((a + 0.001, y0 + i * d + 0.004, z - 0.019), (b - 0.001, y0 + (i + 1) * d - 0.004, z - 0.003), D.soffit)
                    a = b
        p.done()
    if D.led:
        p = Part("Light lines")
        e = 0.13
        for pts, z in (([(0.1, -PL + e), (XB0 + e, -PL + e), (XB0 + e, -PB + e), (XR0 + e, -PB + e), (XR0 + e, -PR + e), (W - e, -PR + e), (W - e, -0.1)], Z1B),
                       ([(XB1 + 0.1, -PR + e), (W - e, -PR + e), (W - e, -0.3)], Z2B), ([(0.1, -PL + e), (XB0 - 0.1, -PL + e)], Z2B),
                       ([(e, 0.15), (e, -PT + e), (XS - e, -PT + e), (XS - e, -0.05)], Z3B)):
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                x0, x1, y0, y1 = min(xa, xb) - 0.011, max(xa, xb) + 0.011, min(ya, yb) - 0.011, max(ya, yb) + 0.011
                p.box((x0 - 0.01, y0 - 0.01, z - 0.030), (x1 + 0.01, y1 + 0.01, z - 0.018), "black")
                p.box((x0, y0, z - 0.036), (x1, y1, z - 0.029), "strip")
        p.done()


def block_core(front, side_l, side_r):
    """Block as built: front from slab to terrace level, sides with their window."""
    p = Part("Block core")
    p.box((XB0 + 0.03, -PB + 0.03, Z1B - 0.005), (XB1 - 0.03, 1.9, Z2T), "acp_wood")
    p.done()
    p = Part("Block front")
    y, z0, z1 = -PB - 0.004, Z1B - 0.012, Z2T - 0.02
    front(p, y, z0, z1)
    clad(Face(p, XB0 - 0.002, -1), -PB, 1.75, Z1T, Z2B, side_l, [(0.4, 1.15, Z1T + 0.75, Z2B - 0.95)])
    clad(Face(p, XB0 - 0.002, -1), -PB, -PL, Z1B, Z1T, side_l)
    clad(Face(p, XB0 - 0.002, -1), -PB, -PL, Z2B, Z2T - 0.02, side_l)
    clad(Face(p, XB1 - 0.03, 1), -PB, 0.45, Z1T - 0.3, Z2B, side_r)
    p.done(0.002)
    p = Part("Block side window")
    p.box((XB0 - 0.012, 0.4, Z1T + 0.75), (XB0 + 0.03, 1.15, Z2B - 0.95), "black")
    p.done()


def compound_finish():
    bv.compound()
    y = GATE_Y - 0.018
    p = Part("Compound wall finish", bv.GATES)
    for x0, x1 in PIERS:
        clad(Face(p, y), x0 - 0.02, x1 + (0.02 if x1 < 10 else 0), ROAD_Z, PIER_H, D.pier)
        clad(Face(p, x0, -1), y, GATE_Y + 0.25, ROAD_Z, PIER_H, D.pier)
        if x1 < 10:
            clad(Face(p, x1, 1), y, GATE_Y + 0.25, ROAD_Z, PIER_H, D.pier)
    a, b = PIERS[1][1] + 0.02, PIERS[2][0] - 0.02
    clad(Face(p, y), a, b, ROAD_Z, bv.LOW_WALL_H - 0.055, D.low, [(9.60, 10.02, 0.13, 0.63)])
    p.done(0.003)


def gate(name, x0, x1, handle):
    """Leaf in the existing opening: black frame filled in the finish of the design."""
    style = D.entry if D.entry and name.startswith("Entrance") else D.gate
    grey = style[1] == "greymetal"
    frame, sheet, pull = ("greymetal", "greymetal", "black") if grey else ("black", "char", "steel")
    p = Part(name, bv.GATES)
    y, z0, z1, f = GATE_Y + 0.09, 0.05, 1.68, 0.05
    for q in ((x0, x0 + f, z0, z1), (x1 - f, x1, z0, z1), (x0 + f, x1 - f, z0, z0 + f), (x0 + f, x1 - f, z1 - f, z1)):
        p.box((q[0], y, q[2]), (q[1], y + 0.05, q[3]), frame)
    p.box((x0 + f, y + 0.024, z0 + f), (x1 - f, y + 0.032, z1 - f), sheet)
    clad(Face(p, y + 0.026), x0 + f, x1 - f, z0 + f, z1 - f, style)
    h = x1 - 0.12 if handle > 0 else x0 + 0.12
    p.box((h - 0.018, y - 0.07, 0.45), (h + 0.018, y - 0.045, 1.35), pull)
    for zz in (0.55, 1.22):
        p.box((h - 0.012, y - 0.05, zz), (h + 0.012, y + 0.01, zz + 0.03), pull)
    p.done(0.002)


# --- planting ----------------------------------------------------------------
def trailing(part, x0, x1, y, z, out=0.10, drop=(0.2, 1.0), dense=62):
    """Creepers falling over a slab edge."""
    slot = part.slot("trail")
    phase = rng.uniform(0, 6)
    for _ in range(int((x1 - x0) * dense)):
        x = rng.uniform(x0, x1)
        length = rng.uniform(*drop) * (0.45 + 0.55 * math.sin(x * 2.3 + phase) ** 2)
        p = Vector((x, y, z + rng.uniform(0, 0.08)))
        d = Vector((rng.uniform(-0.4, 0.4), -1, 0.25)).normalized()
        gone = 0.0
        while gone < length + out:
            d = (d + Vector((rng.uniform(-0.12, 0.12), 0.0 if p.y > y - out else 0.35, -0.42))).normalized()
            p = p + d * 0.028
            gone += 0.028
            for s in (-1, 1):
                a = rng.uniform(0, 6.28)
                side = Vector((math.cos(a), -abs(math.sin(a)) * 0.8, rng.uniform(-0.7, 0.2))).normalized()
                size = rng.uniform(0.034, 0.062)
                w = side.cross(Vector((0, 0, 1))).normalized() * size * 0.36
                q = p + side * size * 0.45
                part.bm.faces.new([part.bm.verts.new(v) for v in (p, q - w, p + side * size, q + w)]).material_index = slot


def broad(part, x, y, z, height, leaves=9, key="banana"):
    """Clump of broad arching leaves."""
    slot = part.slot(key)
    turn = rng.uniform(0, 6)
    for k in range(leaves):
        t = turn + k * 2.4
        lean = 0.18 + 0.75 * k / leaves
        d = Vector((math.cos(t) * lean, math.sin(t) * lean, 1)).normalized()
        L = height * rng.uniform(0.75, 1.1)
        side = d.cross(Vector((0, 0, 1))).normalized()
        p, rows, n = Vector((x, y, z)), [], 14
        for i in range(n + 1):
            s = i / n
            w = 0.004 if s < 0.36 else height * 0.125 * math.sin(math.pi * min(1, (s - 0.34) / 0.66)) ** 0.7
            up = side.cross(d)
            rows.append([part.bm.verts.new(p + side * w * e + up * abs(e) * w * 0.35) for e in (-1, 0, 1)])
            d = (d + Vector((0, 0, -1.6 * s / n * 2.0))).normalized()
            p = p + d * (L / n)
        for a, b in zip(rows, rows[1:]):
            for j in (0, 1):
                fc = part.bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
                fc.smooth, fc.material_index = True, slot


def border(part, x0, x1, y, z, tall=0.3, bloom=0.0):
    """Mixed low planting in a strip."""
    x = x0
    while x < x1:
        r = rng.uniform(0.6, 1.0) * tall * 0.62
        leaf_ball(part, (x, y + rng.uniform(-0.05, 0.05), z + r * 0.7), r, int(900 * (r / 0.2) ** 2), 0.026, rng.choice(("shrub", "trail", "shrub")))
        if rng.random() < bloom:
            leaf_ball(part, (x, y - 0.02, z + r * 0.85), r * 1.05, 60, 0.022, "bloom")
        if rng.random() < 0.30:
            broad(part, x + 0.08, y, z, tall * rng.uniform(1.4, 2.1), 8)
        x += r * 1.35


def greenery():
    p = Part("Planter troughs behind the railings", bv.GARDEN)
    q = Part("Balcony planting", bv.GARDEN)
    for x0, x1, y, z in ((W - (1.0 if N == 6 else 1.75), W - 0.3, -PR + 0.16, Z1T), (0.16, 0.95, -PL + 0.16, Z1T), (W - 1.75, W - 0.3, -PR + 0.16, Z2T),
                         (XR0 + 0.25, XR0 + 1.25, -PR + 0.16, Z2T), (0.16, 0.95, -PL + 0.16, Z2T)):
        if D.lounge and z == Z2T and x0 < 1:
            continue
        p.box((x0, y, z - 0.10), (x1, y + 0.26, z + 0.22), "pot")
        p.box((x0 + 0.02, y + 0.02, z + 0.215), (x1 - 0.02, y + 0.24, z + 0.222), "soil")
        border(q, x0 + 0.12, x1 - 0.08, y + 0.13, z + 0.22, 0.40)
        broad(q, x0 + 0.3, y + 0.15, z + 0.2, 0.95, 9)
        trailing(q, x0 + 0.05, x1 - 0.05, y - 0.22, z + 0.02, 0.03, (0.15, 0.6))
    if N == 6:                                                # creepers on both balcony floors, longer at the ends than in the middle
        for x0, x1, y, z, drop, dense in ((XR0 + 0.15, XR0 + 1.35, -PR, Z1T, (0.2, 0.85), 60), (XR0 + 1.35, XR0 + 2.3, -PR, Z1T, (0.08, 0.35), 38),
                                          (W - 2.1, W - 0.25, -PR, Z1T, (0.2, 0.85), 60), (0.12, 1.3, -PL, Z1T, (0.2, 0.8), 60),
                                          (XR0 + 0.15, XR0 + 1.7, -PR, Z2T, (0.2, 0.9), 60), (W - 2.6, W - 0.25, -PR, Z2T, (0.2, 0.9), 60),
                                          (W - 3.4, W - 2.6, -PR, Z2T, (0.08, 0.35), 38), (0.12, 1.0, -PL, Z2T, (0.2, 0.8), 60)):
            trailing(q, x0, x1, y - 0.06, z + 0.02, 0.03, drop, dense)
        for x0, x1, y, z in ((XR0 + 0.25, XR0 + 1.15, -PR + 0.16, Z1T), (0.16, 0.80, -PL + 0.16, Z2T)):
            p.box((x0, y, z - 0.10), (x1, y + 0.26, z + 0.22), "pot")
            border(q, x0 + 0.12, x1 - 0.08, y + 0.13, z + 0.22, 0.34)
        zt = Z3B - 0.38                                       # and on the front of the jaali: full at the left, thin along the top, a tail at the right
        for x0, x1, drop, dense in ((0.40, 0.95, (0.9, 2.5), 105), (0.95, 1.5, (0.3, 1.3), 75), (1.5, 2.5, (0.06, 0.45), 55), (2.5, 2.98, (0.3, 1.3), 80)):
            trailing(q, x0, x1, -0.035, zt, 0.03, drop, dense)
    p.done(0.004)
    q.done()
    q = Part("Front bed", bv.GARDEN)
    border(q, 6.55, 9.2, -3.45, ROAD_Z + 0.10, 0.42, 0.35)
    border(q, 9.4, 10.2, -3.6, ROAD_Z + 0.10, 0.5, 0.35)
    for x, y, h in ((6.75, -4.3, 1.0), (9.95, -4.0, 1.25), (8.4, -3.7, 0.85)):
        broad(q, x, y, ROAD_Z + 0.1, h, 11)
    q.done()


def clouds(day):
    """Sky with layered clouds, lit from the side of the sun; replaces the plain world of the shell."""
    w = bpy.data.worlds.new("Design sky")
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    L = nt.links.new

    def m(op, a, b=0.0, c=0.0):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for sock, v in zip(n.inputs, (a, b, c)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                L(v, sock)
        return n.outputs[0]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs[0])
    up = m("MAXIMUM", sep.outputs[2], 0.0)
    h = m("ADD", up, 0.16)

    def noise(dx, dy):
        c = nt.nodes.new("ShaderNodeCombineXYZ")
        L(m("ADD", m("DIVIDE", sep.outputs[0], h), dx), c.inputs[0])
        L(m("ADD", m("DIVIDE", sep.outputs[1], h), dy), c.inputs[1])
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.15, 14.0
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = 0.56, 0.25
        L(c.outputs[0], n.inputs["Vector"])
        return n.outputs[0]
    ox, oy = 3.1, 7.4
    a, b = noise(ox, oy), noise(ox + 0.09, oy - 0.10)
    cover = nt.nodes.new("ShaderNodeMapRange")
    cover.interpolation_type = "SMOOTHSTEP"
    cover.inputs[1].default_value, cover.inputs[2].default_value = (0.47, 0.66) if day else (0.40, 0.62)
    L(a, cover.inputs[0])
    lit = m("MINIMUM", m("MAXIMUM", m("MULTIPLY_ADD", m("SUBTRACT", a, b), 5.5, 0.55), 0.0), 1.0)

    def ramp(value, stops):
        r = nt.nodes.new("ShaderNodeValToRGB")
        e = r.color_ramp.elements
        e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
        e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
        for q, c in stops[1:-1]:
            e.new(q).color = (*c, 1)
        L(value, r.inputs[0])
        return r.outputs[0]
    blue = ramp(up, [(0.0, (0.66, 0.68, 0.70)), (0.10, (0.50, 0.61, 0.74)), (0.38, (0.20, 0.37, 0.62)), (1.0, (0.09, 0.21, 0.46))] if day else
                [(0.0, (0.80, 0.46, 0.29)), (0.10, (0.52, 0.39, 0.38)), (0.30, (0.18, 0.24, 0.40)), (1.0, (0.045, 0.09, 0.21))])
    if N == 6 and not day:
        blue = ramp(up, [(0.0, (0.78, 0.50, 0.33)), (0.12, (0.50, 0.42, 0.40)), (0.36, (0.22, 0.27, 0.37)), (1.0, (0.07, 0.11, 0.20))])
        cover.inputs[1].default_value, cover.inputs[2].default_value = 0.44, 0.86
    puff = ramp(lit, [(0.0, (0.46, 0.51, 0.59)), (0.55, (0.82, 0.83, 0.85)), (1.0, (1.0, 0.97, 0.92))] if day else
                [(0.0, (0.11, 0.115, 0.16)), (0.5, (0.36, 0.24, 0.22)), (1.0, (0.95, 0.52, 0.28))])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L(cover.outputs[0], mix.inputs[0])
    ins = [i for i in mix.inputs if i.type == "RGBA"]
    L(blue, ins[0])
    L(puff, ins[1])
    L(next(o for o in mix.outputs if o.type == "RGBA"), bg.inputs[0])
    bg.inputs["Strength"].default_value = 1.0 if day else 0.75
    bv.scene.world = w
    if day:
        sun = next(o for o in bv.LIGHTS.objects if o.type == "LIGHT" and o.data.type == "SUN")
        sun.rotation_euler = Vector((0.60, -0.72, 0.47)).to_track_quat("Z", "Y").to_euler()
        sun.data.energy, sun.data.color = 5.0, (1.0, 0.83, 0.64)
    else:
        sun = light("Last sun", "SUN", (20, -20, 20), 1.1, (1.0, 0.60, 0.34), angle=math.radians(4))
        sun.rotation_euler = Vector((0.85, -0.55, 0.22)).to_track_quat("Z", "Y").to_euler()


def frame_trees():
    """Greenery on the open plot and in front of the left neighbour, where trees stand today."""
    src = bpy.data.objects.get("Background tree")
    for x, y, s, t in ((W + 3.6, 5.0, 1.05, 0.4), (W + 6.0, 1.0, 1.25, 2.0), (W + 9.5, 6.0, 1.5, 1.1), (-3.2, -4.3, 0.95, 3.0), (-6.0, -4.6, 1.15, 5.0), (W + 5.2, 11, 1.5, 0.2)):
        o = bpy.data.objects.new("Frame tree", src.data)
        o.location, o.scale, o.rotation_euler = (x, y, ROAD_Z), (s,) * 3, (0, 0, t)
        bv.CONTEXT.objects.link(o)
    p = Part("Shrubs beside the plot", bv.CONTEXT)
    for k in range(26):
        x, y = W + rng.uniform(0.7, 4.5), rng.uniform(-3.6, 6)
        r = rng.uniform(0.35, 0.7)
        leaf_ball(p, (x, y, ROAD_Z + r * 0.7), r, 1600, 0.05, rng.choice(("shrub", "trail")))
        if k % 3 == 0:
            broad(p, x, y - 0.5, ROAD_Z, rng.uniform(0.9, 1.6), 11)
    p.done()


def woven(part, c, r, key, gauge=0.006, open_front=0.0, rings=15, ribs=30, twist=0.9):
    """Cane shell: two families of slanting canes and a few hoops, with an opening towards the road if asked."""
    c = Vector(c)

    def at(t, f):                                             # t round, f from the bottom up
        return Vector((r[0] * math.sin(f) * math.cos(t), r[1] * math.sin(f) * math.sin(t), -r[2] * math.cos(f)))

    def inside(v):
        return not open_front or (v.x / (r[0] * open_front)) ** 2 + ((v.z - 0.10 * r[2]) / (r[2] * open_front * 1.02)) ** 2 > 1 or v.y > 0

    def run(vs, g):
        chain = []
        for v in vs + [None]:
            if v is not None and inside(v):
                chain.append(c + v)
            else:
                if len(chain) > 2:
                    bv.tube_path(part, chain, [g] * len(chain), key, 5)
                chain = []
    for s in (-1, 1):
        for k in range(ribs):
            run([at(2 * math.pi * k / ribs + s * twist * f, f) for f in (0.16 + (math.pi - 0.32) * i / 26 for i in range(27))], gauge)
    for k in range(rings):
        f = 0.16 + (math.pi - 0.32) * k / (rings - 1)
        run([at(2 * math.pi * i / 48 + math.pi / 2, f) for i in range(49)], gauge * 0.8)
    if open_front:                                            # rim of the opening
        rim = []
        for i in range(49):
            a = 2 * math.pi * i / 48
            x, z = open_front * math.cos(a), open_front * 1.02 * math.sin(a) + 0.10
            rim.append(c + Vector((r[0] * x, -r[1] * math.sqrt(max(0.0, 1 - x * x - z * z)), r[2] * z)))
        bv.tube_path(part, rim, [0.016] * 49, key, 8)


def jaali_wall(part, u0, u1, z0, z1, y, depth, key, cell=0.205):
    """See-through wall of fired-clay leaf blocks: a square frame crossed by two arched ribs, open at the corners, each turned the other way."""
    measure(part.name, key, (u1 - u0) * (z1 - z0))
    nu, nz = round((u1 - u0) / cell), round((z1 - z0) / cell)
    du, dz = (u1 - u0) / nu, (z1 - z0) / nz
    slot, m, rib = part.slot(key), 14, 0.075                                       # rib and frame thickness, in blocks

    def band(outer, inner, closed):
        ring = [[part.bm.verts.new((x, yy, zz)) for x, zz in loop] for loop, yy in ((outer, y), (inner, y), (inner, y + depth), (outer, y + depth))]
        n = len(outer)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            for j in range(n if closed else n - 1):
                part.bm.faces.new((p[j], p[(j + 1) % n], q[(j + 1) % n], q[j])).material_index = slot

    for i in range(nu):
        for k in range(nz):
            x, z = u0 + i * du, z0 + k * dz
            flip = (i + k) % 2
            at = lambda a, b: (x + ((1 - a) if flip else a) * du, z + b * dz)  # noqa: E731
            e, f = 0.008, rib
            band([at(*c) for c in ((e, e), (1 - e, e), (1 - e, 1 - e), (e, 1 - e))], [at(*c) for c in ((f, f), (1 - f, f), (1 - f, 1 - f), (f, 1 - f))], True)
            for cx, sg in ((f, 1), (1 - f, -1)):                                   # quarter circles about two opposite corners
                arc = [math.pi / 2 * j / m for j in range(m + 1)]
                r = 1 - 2 * f
                band(*[[at(cx + sg * q * math.cos(t), cx + sg * q * math.sin(t)) for t in arc] for q in (r, r - 0.07)], False)


def terrace_lounge():
    """Outdoor room on the open second-floor terrace, tall enough to read from the road; the beam, columns and railing stay."""
    z = Z2B + 0.2
    M["cane"] = Mat("Natural cane", (0.50, 0.33, 0.175), 0.55).mat
    M["cushion"] = Mat("Outdoor fabric - ivory", (0.62, 0.575, 0.49), 0.95).mat
    M["accent"] = Mat("Outdoor fabric - rust", (0.33, 0.115, 0.055), 0.95).mat
    # Terracotta jaali on the front, under the existing beam: open blocks lit from behind; the right part stays open to the seating
    p = Part("Terracotta jaali wall", bv.GARDEN)
    ja, jb = 0.46, 2.92
    jaali_wall(p, ja, jb, z, Z3B - 0.37, 0.0, 0.064, "terra")
    p.box((jb, -0.03, z), (jb + 0.06, 0.16, Z3B - 0.36), "char")
    p.box((0.42, -0.02, z), (ja, 0.15, Z3B - 0.36), "char")
    p.box((ja, 0.18, Z3B - 0.40), (jb, 0.21, Z3B - 0.37), "strip")
    p.box((ja, 0.18, z + 0.01), (jb, 0.21, z + 0.04), "strip")
    p.done(0.002)
    # Sofa in an L, low table, floor lanterns
    p = Part("Terrace sofa frame", bv.GARDEN)
    q = Part("Terrace sofa cushions", bv.GARDEN)
    def mir(v):                                               # laid out from the right, turned to the left end
        return (4.75 - v[0], *v[1:])

    def mbox(part, lo, hi, key):
        part.box((4.75 - hi[0], *lo[1:]), (4.75 - lo[0], *hi[1:]), key)
    mbox(p, (1.75, 1.55, z + 0.10), (4.05, 2.45, z + 0.24), "teak_h")
    mbox(p, (3.25, 0.62, z + 0.10), (4.10, 1.55, z + 0.24), "teak_h")
    mbox(p, (1.75, 2.38, z + 0.24), (4.10, 2.46, z + 0.74), "teak_h")
    mbox(p, (4.03, 0.62, z + 0.24), (4.11, 2.46, z + 0.74), "teak_h")
    for a, b in ((1.78, 2.52), (2.54, 3.26)):
        mbox(q, (a, 1.57, z + 0.25), (b, 2.36, z + 0.43), "cushion")
        mbox(q, (a + 0.02, 2.15, z + 0.43), (b - 0.02, 2.36, z + 0.93), "cushion")
    for a, b in ((0.64, 1.54), (1.57, 2.36)):
        mbox(q, (3.28, a, z + 0.25), (4.01, b, z + 0.43), "cushion")
        mbox(q, (3.80, a + 0.02, z + 0.43), (4.01, b - 0.02, z + 0.93), "cushion")
    for x, y, k in ((1.98, 2.02, "accent"), (3.02, 2.03, "accent"), (3.70, 0.90, "accent"), (3.72, 1.85, "teak_h")):
        if k == "accent":
            mbox(q, (x - 0.21, y - 0.05, z + 0.45), (x + 0.21, y + 0.08, z + 0.84), k)
    p.tube(mir((2.45, 0.98, z + 0.30)), mir((2.45, 0.98, z + 0.34)), 0.42, 0.42, "slate", 40)
    p.tube(mir((2.45, 0.98, z)), mir((2.45, 0.98, z + 0.30)), 0.16, 0.10, "char", 24)
    for x, y, h in ((1.55, 1.35, 0.46), (3.05, 0.50, 0.34)):
        mbox(p, (x - 0.10, y - 0.10, z), (x + 0.10, y + 0.10, z + 0.02), "black")
        mbox(p, (x - 0.10, y - 0.10, z + h), (x + 0.10, y + 0.10, z + h + 0.02), "black")
        for a in (-0.095, 0.085):
            for b in (-0.095, 0.085):
                mbox(p, (x + a, y + b, z), (x + a + 0.01, y + b + 0.01, z + h), "black")
        p.tube(mir((x, y, z + 0.02)), mir((x, y, z + h * 0.6)), 0.035, 0.035, "lamp", 12)
    p.done(0.004)
    q.done(0.045)
    # Cane swing on a chain from the existing roof beam, which is solid concrete; no pole or stand
    p = Part("Hanging cane chair", bv.GARDEN)
    c = (3.72, 0.075, z + 1.36)
    woven(p, c, (0.55, 0.48, 0.84), "cane", 0.0075, 0.80)
    crown, beam = c[2] + 0.82, Z3B - 0.36
    p.tube((c[0], c[1], crown - 0.03), (c[0], c[1], crown + 0.02), 0.075, 0.03, "char", 20)     # cap that gathers the canes
    p.tube((c[0], c[1], beam - 0.012), (c[0], c[1], beam + 0.01), 0.07, 0.07, "black", 24)      # hook plate bolted to the beam
    n = round((beam - crown) / 0.066)
    step = (beam - crown) / n
    for i in range(n):
        m, flat = crown + step * (i + 0.5), i % 2
        link = []
        for k in range(17):                                   # oval link, each one turned a quarter from the last
            t = 2 * math.pi * k / 16
            u, w = 0.021 * math.cos(t), math.sin(t) * 0.030 + math.copysign(min(abs(math.sin(t)) * 0.03, 0.011), math.sin(t))
            link.append(Vector((c[0] + (0 if flat else u), c[1] + (u if flat else 0), m + w)))
        bv.tube_path(p, link, [0.0065] * 17, "black", 8)
    p.done()
    q = Part("Chair cushion", bv.GARDEN)
    q.box((c[0] - 0.33, c[1] - 0.28, c[2] - 0.64), (c[0] + 0.33, c[1] + 0.28, c[2] - 0.46), "cushion")
    q.box((c[0] - 0.30, c[1] + 0.12, c[2] - 0.46), (c[0] + 0.30, c[1] + 0.28, c[2] + 0.20), "cushion")
    q.box((c[0] - 0.19, c[1] - 0.02, c[2] - 0.45), (c[0] + 0.19, c[1] + 0.10, c[2] - 0.08), "accent")
    q.done(0.05)
    # Planting beside the seating
    p = Part("Terrace tall planting", bv.GARDEN)
    for x, y in ((4.22, 2.2), (4.24, 1.25)):
        p.tube((x, y, z), (x, y, z + 0.5), 0.14, 0.19, "char", 28)
        p.tube((x, y, z + 0.49), (x, y, z + 0.505), 0.17, 0.17, "soil", 28)
    broad(p, 4.24, 1.25, z + 0.47, 0.95, 9)
    p.done()
    bv.palm("Areca lounge 1", 4.22, 2.2, z + 0.47, 1.75, pot=False)
    e = 1.0 if DUSK else 0.25
    light("Jaali graze", "AREA", (1.7, -0.45, z + 0.10), 10 * e, (1.0, 0.76, 0.50), aim=(1.7, 0.0, Z3B), size=1.6)
    light("Jaali glow", "AREA", (1.7, 1.0, z + 1.6), 30 * e, (1.0, 0.70, 0.38), aim=(1.7, 0.1, z + 1.7), size=2.4)


def ramp_grooves():
    """Flamed granite strips with open grooves across the ramp, so tyres grip."""
    p = Part("Ramp strips", bv.GATES)
    a, b = Vector((0, GATE_Y - 0.12, -0.01)), Vector((0, -5.72, ROAD_Z + 0.02))
    run = b - a
    d, up = run.normalized(), Vector((0, run.normalized().z, -run.normalized().y))
    n = round(run.length / 0.15)
    step = run.length / n
    for k in range(n):
        for j in range(3):
            x0, x1 = 0.124 + j * 1.109, 0.124 + (j + 1) * 1.109 - 0.006
            q, e = a + d * (k * step), a + d * ((k + 1) * step - 0.013)
            p.prism([(x0, *(q + up * 0.010).yz), (x0, *(e + up * 0.010).yz), (x0, *(e - up * 0.01).yz), (x0, *(q - up * 0.01).yz)], (x1 - x0, 0, 0), "pave")
    p.done(0.002)


def ground():
    """Road scan and paved verge over the plain ground."""
    p = Part("Road surface", bv.CONTEXT)
    p.box((-40, -14.5, ROAD_Z), (55, -5.86, ROAD_Z + 0.004), "asphalt")
    p.box((3.45, -5.862, ROAD_Z), (4.6, -5.3, ROAD_Z + 0.004), "asphalt")
    p.done()


# --- the five designs --------------------------------------------------------
class Stone(Design):
    title = "Stone and garden"
    bands = ("creamstone",) * 3
    soffit, led = "teak_c", True
    recess = ("flute", "teak_v", 0.075, 0.045, 0.035)
    left = ("flute", "teak_v", 0.075, 0.045, 0.035)
    terrace = ("ashlar", "ashlar")
    pier, low = ("ashlar", "ashlar"), ("ashlar", "ashlar")
    swap = {"Columns clad": {"granite": "creamstone"}, "First floor walls": {"paint": "offwhite"}, "Terrace column": {"acp": "creamstone"},
            "Ramp - cobble": {"cobble": "pave"}, "Side walls": {"acp": "creamstone", "paint_side": "offwhite"}}

    def block(self):
        def front(p, y, z0, z1):
            clad(Face(p, y), XB0, 3.66, z0, z1, ("ashlar", "ashlar"))
            light_line(p, 3.69, y, z0, z1)
            clad(Face(p, y), 3.72, XB1, z0, z1, ("flute", "teak_v", 0.075, 0.045, 0.045))
        block_core(front, ("ashlar", "ashlar"), ("ashlar", "ashlar"))


class Teak(Design):
    title = "Teak and charcoal"
    bands = ("offwhite", "char", "offwhite")
    soffit, led = "teak_c", False
    recess = ("slat", "teak_h", 0.13, 0.122, 0.018)
    left = ("slat", "teak_h", 0.13, 0.122, 0.018)
    terrace = ("panel", "offwhite", 2.0, 1.6)
    pier, low = ("panel", "trav", 1.2, 0.6), ("panel", "micro", 1.3, 0.62)
    gate = ("panel", "char", 0.8, 1.6)
    swap = {"Columns clad": {"granite": "trav"}, "First floor walls": {"paint": "offwhite"}, "Terrace column": {"acp": "char"},
            "Ramp - cobble": {"cobble": "pave"}, "Side walls": {"acp": "offwhite", "paint_side": "offwhite"}}

    def block(self):
        def front(p, y, z0, z1):
            clad(Face(p, y), XB0, XB0 + 0.46, z0, z1, ("slat", "teak_h", 0.13, 0.122, 0.018))
            light_line(p, XB0 + 0.49, y, z0, z1)
            clad(Face(p, y), XB0 + 0.52, XB1, z0, z1, ("flute", "char", 0.10, 0.052, 0.055))
        block_core(front, ("slat", "teak_h", 0.13, 0.122, 0.018), ("flute", "char", 0.10, 0.052, 0.045))


class Curve(Design):
    title = "Concrete and terracotta"
    bands = ("char", "concrete", "concrete")
    soffit, led = "walnut_c", True
    recess = ("panel", "trav", 0.9, 1.2)
    left = ("flute", "walnut_v", 0.06, 0.036, 0.024)
    terrace = ("panel", "trav", 0.9, 1.2)
    pier, low = ("panel", "trav", 0.6, 0.8), ("jaali", "terra", 0.20, 0.07)
    swap = {"Columns clad": {"granite": "concrete"}, "First floor walls": {"paint": "trav"}, "Terrace column": {"acp": "concrete"},
            "Ramp - cobble": {"cobble": "pave"}, "Side walls": {"acp": "concrete", "paint_side": "offwhite"}}

    def block(self):
        def front(p, y, z0, z1):
            clad(Face(p, y), XB0, 3.55, z0, z1, ("flute", "walnut_v", 0.06, 0.036, 0.024))
            curve_panel(p, XB0 + 0.16, 3.55, z0, z1 - 0.10, y, 1.10, "micro", 0.11)
            clad(Face(p, y), 3.60, 4.20, z0 + 0.03, z1 - 0.03, ("jaali", "terra", 0.20, 0.085))
            for a, b in ((3.55, 3.60), (4.20, XB1)):
                p.box((a, y - 0.13, z0), (b, y, z1), "char" if a < 4 else "micro")
            p.box((3.61, y - 0.075, z0 + 0.03), (4.19, y - 0.05, z0 + 0.05), "strip")
        block_core(front, ("flute", "walnut_v", 0.06, 0.036, 0.024), ("panel", "micro", 1.7, 3.0))
        light("Jaali graze", "AREA", (3.9, -PB - 0.16, Z1B + 0.08), 22, aim=(3.9, -PB + 0.05, Z2B), size=0.5)


class Travertine(Design):
    title = "Travertine and walnut"
    bands = ("offwhite", "trav", "char")
    soffit, led = "walnut_c", False
    recess = ("panel", "greige_wall", 1.4, 3.0)
    left = ("flute", "walnut_v", 0.055, 0.034, 0.022)
    terrace = ("flute", "walnut_v", 0.055, 0.034, 0.022)
    pier, low = ("panel", "trav", 1.2, 0.8), ("panel", "trav", 1.5, 0.62)
    gate = ("flute", "walnut_v", 0.10, 0.062, 0.02)
    swap = {"Columns clad": {"granite": "trav"}, "First floor walls": {"paint": "trav"}, "Terrace column": {"acp": "trav"},
            "Ramp - cobble": {"cobble": "pave"}, "Side walls": {"acp": "trav", "paint_side": "offwhite"}}

    def block(self):
        def front(p, y, z0, z1):
            hole = (XB0 + 0.16, XB0 + 1.15, Z2B - 1.25, Z2B - 0.1)
            clad(Face(p, y), XB0, XB1, z0, z1, ("panel", "trav", 2.1, 0.8), [hole])
            clad(Face(p, y), *hole, ("flute", "trav", 0.05, 0.03, 0.014))
            light_line(p, XB1 - 0.24, y - 0.02, z0, z1)
            p.box((XB0 + 1.32, y - 0.14, 5.0), (XB0 + 1.42, y - 0.018, 5.28), "black")
            for z in (4.995, 5.28):
                p.box((XB0 + 1.335, y - 0.13, z), (XB0 + 1.405, y - 0.03, z + 0.004), "lamp")
        block_core(front, ("panel", "trav", 1.5, 0.8), ("panel", "trav", 1.5, 0.8))
        for up in (-1, 1):
            light("Block wash", "SPOT", (XB0 + 1.37, -PB - 0.07, 5.14 + up * 0.17), 10, aim=(XB0 + 1.37, -PB - 0.02, 5.14 + up * 2), spot_size=1.3, spot_blend=0.9, shadow_soft_size=0.02)


class Evening(Design):
    title = "Evening charcoal"
    bands = ("char",) * 3
    soffit, led = "walnut_c", True
    recess = ("panel", "trav", 1.2, 0.8) if "--travertine" in ARG else ("ashlar", "ashlar")
    left = ("flute", "concrete", 0.09, 0.05, 0.03)
    terrace = ("board", "concrete", 0.14, 0.137, 0.006)
    pier, low = ("panel", "slate", 0.6, 0.6), ("flute", "concrete", 0.07, 0.042, 0.028)
    lounge = True
    side = ("board", "concrete", 0.14, 0.137, 0.006)          # sides of the block
    both = True                                               # light lines on both sides of the wood, or one only, a foot in from the left
    swap = {"Columns clad": {"granite": "slate"}, "First floor walls": {"paint": "concrete"}, "Terrace column": {"acp": "char"},
            "Ramp - cobble": {"cobble": "pave"}, "Side walls": {"acp": "char", "paint_side": "concrete"}}

    def block(self):
        def front(p, y, z0, z1):
            for a, b in ((XB0, XB0 + 0.09), (XB1 - 0.09, XB1)):
                p.box((a, y - 0.09, z0), (b, y, z1), "char")
            clad(Face(p, y), XB0 + (0.15 if self.both else 0.09), XB1 - (0.15 if self.both else 0.09), z0, z1, ("flute", "teak_v", 0.085, 0.048, 0.045))
            for a in (XB0 + 0.12, XB1 - 0.12) if self.both else (XB0 + 0.12 + 0.305,):
                light_line(p, a, y - 0.01, z0, z1)
        block_core(front, self.side, self.side)
        if DUSK:                                              # wash down the teak and the balcony walls, from the slab edges
            light("Teak wash", "AREA", ((XB0 + XB1) / 2, -PB - 0.22, Z1B - 0.05), 26, (1.0, 0.72, 0.44), aim=((XB0 + XB1) / 2, -PB, Z2B), size=1.2)
            if CONKRAFT:                                      # one even line along the whole tiled wall
                light("Balcony wash", "AREA", (8.2, -0.62, Z2B - 0.10), 20 if TILE == "nis" else 30, (1.0, 0.84, 0.66), aim=(8.2, -0.30, Z1T), shape="RECTANGLE", size=4.3, size_y=0.5)
            else:
                light("Balcony wash", "AREA", (6.9, -0.35, Z2B - 0.10), 34, (1.0, 0.76, 0.50), aim=(6.9, 0.0, Z1T), size=3.0)
            light("Terrace wash", "AREA", (6.7, -0.35, Z3B - 0.10), 20, (1.0, 0.76, 0.50), aim=(6.7, 0.0, Z2T), size=2.6)


class Evening2(Evening):
    """1 limestone, 2 upright flexible clay panels, 3 teak fins, 4 terracotta jaali, 5 charcoal metal; black granite at the gate."""
    title = "Evening charcoal, five materials"
    recess = left = side = ("panel", "lime", 1.0, 1.5)
    terrace = ("panel", "lime", 1.3, 1.5)
    pier, low = ("panel", "blackgranite", 0.6, 0.6), ("panel", "blackgranite", 1.0, 0.62)
    gate = ("flute", "greymetal", 0.06, 0.036, 0.022)
    entry = ("flute", "teak_v", 0.085, 0.060, 0.02)
    both = False
    swap = {"Columns clad": {"granite": "blackgranite"}, "First floor walls": {"paint": "lime"}, "Terrace column": {"acp": UP}, "Terrace structure": {"paint": "lime"},
            "Ramp - cobble": {"cobble": "gap"}, "Side walls": {"acp": "char", "paint_side": "lime"}, "Railing": {"rail": "greymetal"}}

    def block(self):
        super().block()
        # Right-hand wall of the first floor in upright flexible clay panels, 0.25 m forward of the door wall, windows as they are
        p = Part("Forward wall, first floor")
        x0, x1, z0, z1, y = 6.18, 10.40, Z1B + 0.2, Z2B - 0.02, -0.25
        holes = [(6.58, 8.30, z0, 5.93), (8.51, 9.28, 5.05, 5.95)]
        for a, b, lo, hi in pieces(x0, x1, z0, z1, holes):
            p.box((a, y, lo), (b, 0.0, hi), SHADE if CONKRAFT else {"rigna": "rigna1"}.get(TILE, TILE or "clay"))
        clad(Face(p, y), x0, x1, z0, z1, ("rock", "rock", 0.016, 0.13) if "--rock" in ARG else GREY, holes)
        for u0, u1, lo, hi in holes:                          # slim metal reveals
            for q in ((u0, u1, hi - 0.02, hi), (u0, u0 + 0.02, lo, hi), (u1 - 0.02, u1, lo, hi), (u0, u1, lo, lo + 0.02)):
                p.box((q[0], y - 0.035, q[2]), (q[1], 0.0, q[3]), "black")
        p.box((x0 - 0.04, -0.16, z0), (x0, -0.12, z1), "black")
        p.box((x0 - 0.046, -0.152, z0 + 0.03), (x0 - 0.039, -0.128, z1 - 0.03), "strip")
        p.done(0.002)
        for x in () if LIT else (6.38, 7.44, 8.40, 9.80):    # the lit tiles need no spotlights
            light("Stone graze", "SPOT", (x, y - 0.24, Z2B - 0.05), (15 if TILE == "rigna" else 14 if CONKRAFT else 48) if DUSK else 8, (1.0, 0.92, 0.82) if TILE else (1.0, 0.84, 0.66), aim=(x, y, Z1T + 0.4), spot_size=1.5, spot_blend=1.0, shadow_soft_size=0.02)
        # One small focus light at the top of the grey on the second floor, so it reads as the grey of the first floor
        p, x, y, z = Part("End wall focus light"), 9.0, -0.17, 11.08
        clad(Face(p, -0.2), 10.03, 10.36, Z2B + 0.2, 11.62, GREY_UP)       # the column beside it in the same grey
        p.box((x - 0.03, y, z + 0.05), (x + 0.03, -0.02, z + 0.09), "black")
        p.tube((x, y, z), (x, y, z + 0.15), 0.036, 0.036, "black", 24)
        p.tube((x, y, z - 0.004), (x, y, z + 0.001), 0.028, 0.028, "strip", 24)
        p.done()
        light("End wall focus", "SPOT", (x, y - 0.03, z - 0.03), (22 if TILE == "rigna" else 32 if CONKRAFT else 75) if DUSK else 8, (1.0, 0.92, 0.82) if TILE else (1.0, 0.84, 0.66), aim=(x, 0.02, 9.4), spot_size=1.6, spot_blend=1.0, shadow_soft_size=0.02)

    def partition(self):
        """Safety screen on the low compound wall: teak fins at both ends, a leaf-cut metal panel like the jaali between them."""
        p = Part("Safety partition", bv.GATES)
        u0, u1, z0, z1, y = PIERS[1][1] + 0.02, PIERS[2][0] - 0.02, bv.LOW_WALL_H + 0.01, 1.80, GATE_Y + 0.07
        m0, m1 = u0 + 0.92, u1 - 0.92
        for lo, hi in ((z0, z0 + 0.045), (z1 - 0.045, z1)):
            p.box((u0, y - 0.03, lo), (u1, y + 0.03, hi), "char")
        for x in (u0 + 0.022, m0, m1, u1 - 0.022):
            p.box((x - 0.022, y - 0.03, z0), (x + 0.022, y + 0.03, z1), "char")
        for a, b in ((u0 + 0.044, m0 - 0.022), (m1 + 0.022, u1 - 0.044)):
            n = round((b - a) / 0.082)
            for i in range(n):
                x = a + (i + 0.5) * (b - a) / n
                p.box((x - 0.022, y - 0.026, z0 + 0.045), (x + 0.022, y + 0.026, z1 - 0.045), "teak_v")
        jaali_wall(p, m0 + 0.022, m1 - 0.022, z0 + 0.045, z1 - 0.045, y - 0.012, 0.02, "bronze", 0.14)
        for zz in (z0 + 0.05, z1 - 0.07):
            p.box((m0 + 0.03, y + 0.05, zz), (m1 - 0.03, y + 0.07, zz + 0.02), "strip")
        p.done(0.001)

    def solid_wall(self, y):
        """The low wall built up solid to 1.80 m in dark grey stone slabs; the meter box keeps its opening."""
        p = Part("Solid compound wall", bv.GATES)
        u0, u1, meter = PIERS[1][1] + 0.02, PIERS[2][0] - 0.02, [(9.60, 10.02, 0.13, 0.63)]
        for a, b, lo, hi in pieces(u0, u1, ROAD_Z, 1.76, meter):
            p.box((a, y + 0.02, lo), (b, GATE_Y - 0.03, hi), "basalt")
        p.box((u0, GATE_Y - 0.03, bv.LOW_WALL_H - 0.02), (u1, GATE_Y + 0.20, 1.76), "basalt")
        clad(Face(p, y + 0.02), u0, u1, ROAD_Z, 1.76, ("panel", "basalt", 1.0, 0.77), meter)
        p.box((u0, y - 0.03, 1.76), (u1, GATE_Y + 0.23, 1.80), "granite")
        p.done(0.002)

    def garden(self):
        solid = "--solid" in ARG
        y, top = GATE_Y - 0.04, bv.LOW_WALL_H
        if solid:
            y, top = GATE_Y - 0.10, 1.80
            self.solid_wall(y)
        else:
            self.partition()
        p = Part("Light grooves in the low wall", bv.GATES)
        for x in (7.35, 8.05, 8.75, 9.45):
            p.box((x - 0.035, y - 0.004, ROAD_Z + 0.18), (x + 0.035, y + 0.02, top - 0.12), "black")
            p.box((x - 0.016, y - 0.008, ROAD_Z + 0.22), (x + 0.016, y, top - 0.16), "strip")
        p.done()
        p = Part("Pebble bed", bv.GARDEN)
        slot = p.slot("pebble")
        for _ in range(1500):
            x, yy = rng.uniform(6.40, 8.15), rng.uniform(-5.48, -3.75)
            r = rng.uniform(0.028, 0.058)
            m = Matrix.Translation((x, yy, ROAD_Z + 0.115 + rng.uniform(0, 0.03))) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, "Z") @ Matrix.Diagonal((r * rng.uniform(1, 1.6), r, r * 0.6, 1))
            for v in bmesh.ops.create_icosphere(p.bm, subdivisions=2, radius=1, matrix=m)["verts"]:
                for fc in v.link_faces:
                    fc.material_index, fc.smooth = slot, True
        p.done()
        p = Part("Cycad", bv.GARDEN)
        c = Vector((7.35, -4.60, ROAD_Z + 0.12))
        bv.tube_path(p, [c + Vector((0, 0, h)) for h in (0, 0.10, 0.22, 0.32)], [0.13, 0.155, 0.14, 0.09], "bark" if "bark" in M else "soil", 20, 0.35)
        for k in range(46):
            t, lift = k * 2.4, 1.35 - 1.25 * k / 46
            d = Vector((math.cos(t), math.sin(t), lift)).normalized()
            frond(p, c + Vector((0, 0, 0.30)), d, rng.uniform(0.62, 0.80), 0.15, 34, rng.uniform(0.7, 1.1), "palm")
        p.done()
        p = Part("Garden lanterns", bv.GARDEN)
        for x, yy in ((6.62, -5.25), (8.0, -5.2)):
            z = ROAD_Z + 0.14
            p.box((x - 0.09, yy - 0.09, z), (x + 0.09, yy + 0.09, z + 0.03), "black")
            p.box((x - 0.10, yy - 0.10, z + 0.36), (x + 0.10, yy + 0.10, z + 0.39), "black")
            for i in range(5):
                for q in ((x - 0.09 + i * 0.0425, yy - 0.09), (x - 0.09 + i * 0.0425, yy + 0.08), (x - 0.09, yy - 0.09 + i * 0.0425), (x + 0.08, yy - 0.09 + i * 0.0425)):
                    p.box((q[0], q[1], z + 0.03), (q[0] + 0.01, q[1] + 0.01, z + 0.36), "black")
            p.tube((x, yy, z + 0.03), (x, yy, z + 0.26), 0.04, 0.04, "lamp", 14)
            light("Lantern", "POINT", (x, yy, z + 0.2), 7 if DUSK else 1, (1.0, 0.68, 0.38), shadow_soft_size=0.05)
        light("Cycad uplight", "SPOT", (7.35, -5.1, ROAD_Z + 0.16), 24 if DUSK else 2, (1.0, 0.74, 0.46), aim=(7.35, -4.5, ROAD_Z + 0.9), spot_size=1.3, spot_blend=0.8, shadow_soft_size=0.03)
        p.done()
        q = Part("Creepers on the low wall", bv.GARDEN)
        trailing(q, 7.08, 10.0 if solid else 9.55, y - 0.05, top - 0.01, 0.03, (0.1, 0.6) if solid else (0.08, 0.42), 48)
        if solid:
            border(q, 7.2, 10.0, GATE_Y + 0.05, 1.78, 0.22)
        q.done()


VIEWS = {"right": ((11.4, -16.4, 1.15), (5.0, 0, 5.55), 31), "front": ((5.5, -18.2, 1.3), (5.24, 0, 5.35), 34.5),
         "left": ((-3.2, -14.2, 1.15), (5.0, 0, 5.15), 28), "terrace": ((5.2, -8.0, 9.6), (2.75, 0.6, 9.0), 40), "gate": ((8.6, -9.6, 0.95), (5.9, -1.5, 2.5), 26)}


def build():
    global D
    D = (Stone, Teak, Curve, Travertine, Evening, Evening2)[N - 1]()
    swaps.update(D.swap)
    common_materials()
    travertine("trav", (0.40, 0.325, 0.24), (0.50, 0.425, 0.33), (0.60, 0.53, 0.435))
    texture("greige_wall", "Dark greige paint", (0.115, 0.10, 0.09), (0.15, 0.132, 0.118), "plaster_c.png", 1.5, 0.8, bump=0.001, vary=0.01)
    Part.done = done
    bv.grooved, bv.fascia, bv.downlight = wall_finish, fascia, downlight
    bv.CROWN = 1.0
    bv.structure()
    soffits()
    bv.ground_floor()
    D.block()
    bv.first_floor()
    bv.terrace_floor()
    bv.railings()
    compound_finish()
    gate("Parking gate - left leaf", 0.38, 2.0, 1)
    gate("Parking gate - right leaf", 2.01, 3.63, -1)
    gate("Entrance gate", 4.77, 5.88, 1)
    bv.approach()
    if N == 6:
        ramp_grooves()
    if "--no-tree" in ARG:                                    # only to show the whole front; the tree stays on site
        bv.neem_tree = lambda: None
    if D.lounge:
        plain = bv.palm
        bv.palm = lambda name, *a, **k: None if name in ("Areca terrace 2", "Areca terrace 3") else plain(name, *a, **k)
        terrace_lounge()
    bv.planting()
    greenery()
    if hasattr(D, "garden"):
        D.garden()
    if "--elevation" not in ARG:                              # the flat elevation for the material key shows the house alone
        bv.surroundings()
        frame_trees()
        ground()
    bv.sky_and_sun()
    clouds(not DUSK)
    bv.cameras()
    bv.DOWNLIGHTS.done()


# Cameras solved from the site photographs: position, yaw, pitch, roll (radians), focal length and picture size in pixels
SITE = {"site1": (9.866, -7.505, 0.824, -0.4928, -0.0409, 0.0439, 496, 1280, 720),
         "site2": (10.225, -7.418, 1.055, -0.5143, 0.3281, 0.0616, 501, 720, 1280),
         "site3": (0.955, -7.48, 1.656, 0.2099, 0.2387, -0.008, 429, 720, 1280),
         "site4": (4.327, -9.414, 1.197, 0.0986, 0.2258, -0.0066, 495, 720, 1280),
         "site5": (7.925, -9.363, 1.129, -0.3314, 0.154, -0.0333, 495, 720, 1280)}


if __name__ == "__main__":
    out, width, samples = ARG[1], int(ARG[2]), int(ARG[3])
    build()
    sc = bv.scene
    view = ARG[ARG.index("--view") + 1] if "--view" in ARG else "right"
    loc, aim, lens = VIEWS.get(view, VIEWS["right"])
    cam = bpy.data.objects.new("Design view", bpy.data.cameras.new("Design view"))
    sc.collection.objects.link(cam)
    d = Vector(aim) - Vector(loc)
    flat = Vector((d.x, d.y, 0))
    cam.location, cam.rotation_euler = loc, flat.to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_width, cam.data.lens, cam.data.sensor_fit = 36, lens, "HORIZONTAL"
    cam.data.shift_y = (d.z / flat.length) * lens / 36
    sc.camera = cam
    r, c = sc.render, sc.cycles
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * 0.82), 100
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, 0.015
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    if samples >= 24:
        c.denoising_input_passes, c.denoising_prefilter, c.denoising_quality = "RGB_ALBEDO_NORMAL", "ACCURATE", "HIGH"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 8, 4, 4, 16
    c.sample_clamp_indirect = 6
    c.caustics_reflective = c.caustics_refractive = False
    if "--crop" in ARG:
        k = ARG.index("--crop")
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = (float(v) for v in ARG[k + 1:k + 5])
    if view in SITE:                                          # the same spot, direction and lens as the site photograph
        x, y, z, yaw, pitch, roll, focal, w, h = SITE[view]
        cam.location, cam.data.shift_y = (x, y, z), 0
        cam.rotation_euler = (Matrix.Rotation(-yaw, 3, "Z") @ Matrix.Rotation(math.pi / 2 + pitch, 3, "X") @ Matrix.Rotation(-roll, 3, "Z")).to_euler()
        cam.data.lens, r.resolution_y = 36 * focal / w, round(width * h / w)
    if "--elevation" in ARG:                                  # true front elevation, 120 px to the metre at a width of 1440
        x0, x1, z0, z1 = -0.6, W + 0.6, ROAD_Z - 0.02, 12.95
        cam.data.type, cam.data.ortho_scale, cam.data.shift_y = "ORTHO", x1 - x0, 0
        cam.location, cam.rotation_euler = ((x0 + x1) / 2, -30, (z0 + z1) / 2), (math.pi / 2, 0, 0)
        r.resolution_y, r.film_transparent, r.image_settings.color_mode = round(width * (z1 - z0) / (x1 - x0)), True, "RGBA"
        sc.world.cycles_visibility.glossy = False             # the sky's mirror image would turn the polished black granite grey
        for (name, key), v in sorted(AREAS.items()):
            print(f"AREA {name} | {key} | {v:.2f} m2 | {v * 10.764:.0f} sq ft")
    if "--save" in ARG:
        bpy.ops.wm.save_as_mainfile(filepath=ARG[ARG.index("--save") + 1], compress=True)
    sc.view_settings.exposure = 0.25 if not DUSK else 0.85
    r.image_settings.file_format, r.filepath = "PNG", os.path.abspath(out)
    bpy.ops.render.render(write_still=True, scene=sc.name)
