"""Builds a two-storey sample house with garage, porch and garden.

Run it in Blender (Text Editor > Run Script). It makes its own scene, "Sample House",
and replaces only that scene when run again. Units are metres; the front faces -Y.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

SCENE = "Sample House"
WALL_T = 0.25
MAIN = dict(x0=-5.0, x1=5.0, y0=-4.0, y1=4.0, z0=0.4, z1=6.0, pitch=0.75)
GARAGE = dict(x0=5.0, x1=11.0, y0=-3.0, y1=4.0, z0=0.1, z1=3.3, pitch=0.6)

random.seed(7)


# --- scene -----------------------------------------------------------------
def new_scene():
    old = bpy.data.scenes.get(SCENE)
    scene = bpy.data.scenes.new(SCENE + " (building)")
    bpy.context.window.scene = scene
    if old:
        for ob in list(old.collection.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for col in list(old.collection.children):
            bpy.data.collections.remove(col)
        bpy.data.scenes.remove(old)
        bpy.data.orphans_purge(do_recursive=True)
    scene.name = SCENE
    return scene


scene = new_scene()


def collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


HOUSE, GARDEN, LIGHTS = (collection(n) for n in ("House", "Garden", "Lights and camera"))


# --- materials -------------------------------------------------------------
class Mat:
    """A Principled material with small helpers for wiring procedural textures."""

    def __init__(self, name, color, rough=0.7, metallic=0.0):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.bsdf = next(n for n in self.nt.nodes if n.type == "BSDF_PRINCIPLED")
        self.out = next(n for n in self.nt.nodes if n.type == "OUTPUT_MATERIAL")
        self.bsdf.inputs["Base Color"].default_value = (*color, 1)
        self.bsdf.inputs["Roughness"].default_value = rough
        self.bsdf.inputs["Metallic"].default_value = metallic
        self.mat.diffuse_color = (*color, 1)
        self.color = color

    def node(self, kind, **inputs):
        n = self.nt.nodes.new(kind)
        for key, value in inputs.items():
            n.inputs[key].default_value = value
        return n

    def link(self, a, b):
        self.nt.links.new(a, b)

    def math(self, op, a, b=0.0):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for sock, v in zip(n.inputs, (a, b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                self.link(v, sock)
        return n.outputs[0]

    def coords(self, kind="Object"):
        return self.nt.nodes.new("ShaderNodeTexCoord").outputs[kind]

    def xyz(self, vec):
        n = self.nt.nodes.new("ShaderNodeSeparateXYZ")
        self.link(vec, n.inputs[0])
        return n.outputs

    def bump(self, height, distance, strength=1.0):
        n = self.node("ShaderNodeBump", Strength=strength, Distance=distance)
        self.link(height, n.inputs["Height"])
        self.link(n.outputs[0], self.bsdf.inputs["Normal"])

    def noise_color(self, dark, light, scale, vec=None, detail=4.0):
        noise = self.node("ShaderNodeTexNoise", Scale=scale, Detail=detail)
        self.link(vec or self.coords(), noise.inputs["Vector"])
        ramp = self.nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.3
        ramp.color_ramp.elements[1].position = 0.7
        ramp.color_ramp.elements[0].color = (*dark, 1)
        ramp.color_ramp.elements[1].color = (*light, 1)
        self.link(noise.outputs[0], ramp.inputs[0])
        self.link(ramp.outputs[0], self.bsdf.inputs["Base Color"])
        return noise.outputs[0]

    def bricks(self, vec, c1, c2, mortar, width, height, gap, depth):
        n = self.node("ShaderNodeTexBrick", Color1=(*c1, 1), Color2=(*c2, 1),
                      Mortar=(*mortar, 1), Scale=1.0)
        n.inputs["Brick Width"].default_value = width
        n.inputs["Row Height"].default_value = height
        n.inputs["Mortar Size"].default_value = gap
        self.link(vec, n.inputs["Vector"])
        self.link(n.outputs["Color"], self.bsdf.inputs["Base Color"])
        self.bump(self.math("SUBTRACT", 1.0, n.outputs["Fac"]), depth)


def make_materials():
    m = {}
    m["siding"] = s = Mat("Siding", (0.78, 0.77, 0.72), 0.55)
    z = s.xyz(s.coords())[2]
    lap = s.math("FRACT", s.math("DIVIDE", z, 0.18))
    s.bump(s.math("SUBTRACT", 1.0, lap), 0.025)

    for key, c1, c2, w, h in (("stone", (0.30, 0.28, 0.25), (0.42, 0.39, 0.35), 0.45, 0.2),
                              ("brick", (0.32, 0.10, 0.06), (0.42, 0.16, 0.10), 0.24, 0.08)):
        m[key] = s = Mat(key.capitalize(), c1, 0.9)
        x, y, z = s.xyz(s.coords())
        vec = s.nt.nodes.new("ShaderNodeCombineXYZ")
        s.link(s.math("ADD", x, y), vec.inputs[0])
        s.link(z, vec.inputs[1])
        s.bricks(vec.outputs[0], c1, c2, (0.5, 0.48, 0.45), w, h, 0.008, 0.01)

    m["roof"] = s = Mat("Roof shingles", (0.055, 0.06, 0.07), 0.85)
    s.bricks(s.coords("UV"), (0.045, 0.05, 0.06), (0.09, 0.095, 0.105), (0.01, 0.01, 0.012),
             0.32, 0.2, 0.008, 0.015)

    m["trim"] = Mat("White trim", (0.86, 0.86, 0.84), 0.4)
    m["plaster"] = Mat("Interior plaster", (0.75, 0.70, 0.62), 0.9)
    m["shutter"] = Mat("Shutters", (0.03, 0.075, 0.10), 0.45)
    m["metal"] = Mat("Dark metal", (0.03, 0.03, 0.03), 0.35, 0.9)
    m["garage"] = Mat("Garage door", (0.80, 0.80, 0.78), 0.45)

    m["wood"] = s = Mat("Oak", (0.24, 0.10, 0.04), 0.4)
    mapping = s.nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (14, 14, 1)
    s.link(s.coords(), mapping.inputs[0])
    s.noise_color((0.14, 0.05, 0.02), (0.32, 0.14, 0.06), 2.0, mapping.outputs[0])

    m["floor"] = Mat("Porch decking", (0.30, 0.27, 0.24), 0.7)
    m["concrete"] = s = Mat("Concrete", (0.45, 0.44, 0.42), 0.9)
    s.bump(s.noise_color((0.36, 0.35, 0.33), (0.50, 0.49, 0.46), 3.0, detail=10), 0.004)
    m["asphalt"] = s = Mat("Asphalt", (0.06, 0.06, 0.065), 0.95)
    s.bump(s.noise_color((0.045, 0.045, 0.05), (0.085, 0.085, 0.09), 40.0, detail=8), 0.01)
    m["mulch"] = s = Mat("Mulch", (0.08, 0.04, 0.02), 1.0)
    s.bump(s.noise_color((0.04, 0.02, 0.01), (0.13, 0.07, 0.04), 18.0), 0.05)
    m["lawn"] = s = Mat("Lawn", (0.07, 0.14, 0.025), 1.0)
    s.noise_color((0.045, 0.10, 0.015), (0.10, 0.17, 0.035), 0.5)
    m["bark"] = s = Mat("Bark", (0.12, 0.08, 0.05), 1.0)
    s.bump(s.noise_color((0.07, 0.045, 0.03), (0.17, 0.12, 0.08), 9.0), 0.03)

    for key, dark, light in (("grass", (0.05, 0.12, 0.015), (0.15, 0.25, 0.045)),
                             ("leaves", (0.03, 0.09, 0.012), (0.11, 0.20, 0.03)),
                             ("shrub", (0.02, 0.07, 0.02), (0.06, 0.14, 0.035))):
        m[key] = s = Mat(key.capitalize(), light, 0.6)
        rand = s.nt.nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
        mix = s.nt.nodes.new("ShaderNodeValToRGB")
        mix.color_ramp.elements[0].color = (*dark, 1)
        mix.color_ramp.elements[1].color = (*light, 1)
        s.link(rand, mix.inputs[0])
        s.link(mix.outputs[0], s.bsdf.inputs["Base Color"])
        glow = s.nt.nodes.new("ShaderNodeBsdfTranslucent")
        s.link(mix.outputs[0], glow.inputs["Color"])
        blend = s.node("ShaderNodeMixShader", Fac=0.35)
        s.link(s.bsdf.outputs[0], blend.inputs[1])
        s.link(glow.outputs[0], blend.inputs[2])
        s.link(blend.outputs[0], s.out.inputs[0])

    # Architectural glass: reflects at an angle and lets light straight through.
    m["glass"] = s = Mat("Glass", (0.35, 0.45, 0.5), 0.02)
    clear = s.node("ShaderNodeBsdfTransparent", Color=(0.75, 0.82, 0.84, 1))
    shine = s.node("ShaderNodeBsdfGlossy", Roughness=0.01)
    fresnel = s.node("ShaderNodeFresnel", IOR=1.9)
    blend = s.nt.nodes.new("ShaderNodeMixShader")
    s.link(fresnel.outputs[0], blend.inputs[0])
    s.link(clear.outputs[0], blend.inputs[1])
    s.link(shine.outputs[0], blend.inputs[2])
    s.link(blend.outputs[0], s.out.inputs[0])

    m["lamp"] = s = Mat("Lamp glow", (1.0, 0.75, 0.45))
    s.bsdf.inputs["Emission Color"].default_value = (1.0, 0.7, 0.4, 1)
    s.bsdf.inputs["Emission Strength"].default_value = 6.0
    return {k: v.mat for k, v in m.items()}


M = make_materials()


# --- geometry --------------------------------------------------------------
class Part:
    """Collects simple solids into one named object with several materials."""

    def __init__(self, name, col=None):
        self.name, self.col = name, col or HOUSE
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.mats = []

    def slot(self, key):
        if key not in self.mats:
            self.mats.append(key)
        return self.mats.index(key)

    def face(self, pts, key):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.material_index = self.slot(key)
        return f

    def box(self, lo, hi, key):
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        self.prism([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, z1 - z0), key)

    def prism(self, base, offset, key, side_keys=None):
        """Extrudes polygon `base` by `offset`; side_keys can override each side's material."""
        off = Vector(offset)
        a = [self.bm.verts.new(p) for p in base]
        b = [self.bm.verts.new(Vector(p) + off) for p in base]
        n = len(base)
        faces = [self.bm.faces.new(a[::-1]), self.bm.faces.new(b)]
        keys = [key, key]
        for i in range(n):
            faces.append(self.bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])))
            keys.append(side_keys[i] if side_keys else key)
        for f, k in zip(faces, keys):
            f.material_index = self.slot(k)
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        return faces

    def tube(self, p0, p1, r0, r1, key, sides=16):
        p0, p1 = Vector(p0), Vector(p1)
        turn = (p1 - p0).to_track_quat("Z", "Y").to_matrix()
        rings = [[self.bm.verts.new(p + turn @ Vector((r * math.cos(t), r * math.sin(t), 0)))
                  for t in (2 * math.pi * i / sides for i in range(sides))]
                 for p, r in ((p0, r0), (p1, r1))]
        slot = self.slot(key)
        for i in range(sides):
            j = (i + 1) % sides
            f = self.bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
            f.smooth, f.material_index = True, slot
        for ring in (rings[0][::-1], rings[1]):
            self.bm.faces.new(ring).material_index = slot

    def done(self, bevel=0.0):
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for key in self.mats:
            mesh.materials.append(M[key])
        ob = bpy.data.objects.new(self.name, mesh)
        self.col.objects.link(ob)
        if bevel:
            mod = ob.modifiers.new("Soft edges", "BEVEL")
            mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
        return ob


class Facade:
    """Maps wall coordinates (u along, z up, d outwards) of one side to the world."""

    def __init__(self, side, plane):
        self.side, self.plane = side, plane

    def at(self, u, z, d=0.0):
        p = self.plane
        return {"front": (u, p - d, z), "back": (u, p + d, z),
                "left": (p - d, u, z), "right": (p + d, u, z)}[self.side]

    def box(self, part, u0, u1, z0, z1, d0, d1, key):
        a, b = self.at(u0, z0, d0), self.at(u1, z1, d1)
        part.box([min(p) for p in zip(a, b)], [max(p) for p in zip(a, b)], key)

    def wall(self, part, u0, u1, z0, z1, openings=()):
        """A watertight wall with real holes; openings are (u0, u1, z0, z1)."""
        us = sorted({u0, u1, *(v for o in openings for v in o[:2])})
        zs = sorted({z0, z1, *(v for o in openings for v in o[2:])})

        def solid(i, j):
            if not (0 <= i < len(us) - 1 and 0 <= j < len(zs) - 1):
                return False
            u, z = (us[i] + us[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            return not any(o[0] < u < o[1] and o[2] < z < o[3] for o in openings)

        verts, faces = {}, []

        def quad(corners, key):
            vs = []
            for i, j, inner in corners:
                if (i, j, inner) not in verts:
                    verts[i, j, inner] = part.bm.verts.new(
                        self.at(us[i], zs[j], -WALL_T if inner else 0))
                vs.append(verts[i, j, inner])
            f = part.bm.faces.new(vs)
            f.material_index = part.slot(key)
            faces.append(f)

        for i in range(len(us) - 1):
            for j in range(len(zs) - 1):
                if not solid(i, j):
                    continue
                quad([(i, j, 0), (i + 1, j, 0), (i + 1, j + 1, 0), (i, j + 1, 0)], "siding")
                quad([(i, j, 1), (i + 1, j, 1), (i + 1, j + 1, 1), (i, j + 1, 1)], "plaster")
                for di, dj, a, b in ((-1, 0, (i, j), (i, j + 1)), (1, 0, (i + 1, j), (i + 1, j + 1)),
                                     (0, -1, (i, j), (i + 1, j)), (0, 1, (i, j + 1), (i + 1, j + 1))):
                    if not solid(i + di, j + dj):
                        quad([(*a, 0), (*b, 0), (*b, 1), (*a, 1)], "trim")
        bmesh.ops.recalc_face_normals(part.bm, faces=faces)

    def window(self, name, u0, u1, z0, z1, cols=2, rows=2, shutters=False):
        p = Part(name)
        c, f = 0.10, 0.055  # outer casing and sash widths
        self.box(p, u0 - c, u0, z0, z1, 0, 0.04, "trim")
        self.box(p, u1, u1 + c, z0, z1, 0, 0.04, "trim")
        self.box(p, u0 - c - 0.03, u1 + c + 0.03, z1, z1 + 0.14, 0, 0.06, "trim")
        self.box(p, u0 - c - 0.05, u1 + c + 0.05, z0 - 0.07, z0, 0, 0.10, "trim")
        for a, b in ((u0, u0 + f), (u1 - f, u1)):
            self.box(p, a, b, z0, z1, -0.14, -0.07, "trim")
        for a, b in ((z0, z0 + f), (z1 - f, z1)):
            self.box(p, u0 + f, u1 - f, a, b, -0.14, -0.07, "trim")
        for i in range(1, cols):
            u = u0 + (u1 - u0) * i / cols
            self.box(p, u - 0.015, u + 0.015, z0 + f, z1 - f, -0.125, -0.085, "trim")
        for j in range(1, rows):
            z = z0 + (z1 - z0) * j / rows
            self.box(p, u0 + f, u1 - f, z - 0.015, z + 0.015, -0.123, -0.087, "trim")
        p.face([self.at(u, z, -0.105) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))], "glass")
        if shutters:
            w = (u1 - u0) * 0.32
            for a in (u0 - c - 0.02 - w, u1 + c + 0.02):
                for s0, s1 in ((a, a + 0.06), (a + w - 0.06, a + w)):
                    self.box(p, s0, s1, z0, z1, 0.0, 0.05, "shutter")
                for r0, r1 in ((z0, z0 + 0.08), (z1 - 0.08, z1), ((z0 + z1) / 2 - 0.04, (z0 + z1) / 2 + 0.04)):
                    self.box(p, a + 0.06, a + w - 0.06, r0, r1, 0.0, 0.05, "shutter")
                self.box(p, a + 0.06, a + w - 0.06, z0, z1, 0.0, 0.012, "shutter")
                n = int((z1 - z0) / 0.07)
                for k in range(n):
                    z = z0 + (k + 0.3) * (z1 - z0) / n
                    self.box(p, a + 0.06, a + w - 0.06, z, z + 0.03, 0.012, 0.035, "shutter")
        return p.done()


def gable_roof(name, axis, mid, half, eave, pitch, a0, a1, over=0.45, rakes=(True, True), thick=0.14):
    """Two shingled slopes with ridge along `axis`; a0..a1 is the finished roof length."""
    def P(a, t, z):
        return (a, t, z) if axis == "x" else (t, a, z)

    length = Vector(P(a1 - a0, 0, 0))
    ridge, lift = eave + half * pitch, thick * math.hypot(1, pitch)
    stretch = math.hypot(1, pitch)
    p = Part(name)
    for s in (-1, 1):
        te, ze = mid + s * (half + over), eave - over * pitch
        section = [P(a0, mid, ridge), P(a0, te, ze), P(a0, te, ze + lift), P(a0, mid, ridge + lift)]
        faces = p.prism(section, length, "trim", ["trim", "trim", "roof", "trim"])
        for f in faces:
            for loop in f.loops:
                co = loop.vert.co
                a, t = (co.x, co.y) if axis == "x" else (co.y, co.x)
                loop[p.uv].uv = (a, (half + over - abs(t - mid)) * stretch)
        for at_end, a, d in ((rakes[0], a0, -0.05), (rakes[1], a1, 0.05)):
            if at_end:
                board = [P(a, mid, ridge - 0.12), P(a, te, ze - 0.12),
                         P(a, te, ze + lift + 0.02), P(a, mid, ridge + lift + 0.02)]
                p.prism(board, P(d, 0, 0), "trim")
        g0, g1 = sorted((te, te + s * 0.12))
        lo, hi = P(a0, g0, ze + 0.02), P(a1, g1, ze + 0.14)
        p.box([min(v) for v in zip(lo, hi)], [max(v) for v in zip(lo, hi)], "trim")
    cap = 0.16
    top = ridge + lift
    p.prism([P(a0, mid - cap, top - cap * pitch), P(a0, mid, top), P(a0, mid + cap, top - cap * pitch),
             P(a0, mid + cap, top - cap * pitch + 0.035), P(a0, mid, top + 0.04),
             P(a0, mid - cap, top - cap * pitch + 0.035)], length, "roof")
    return p.done()


# --- house -----------------------------------------------------------------
def main_house():
    b = MAIN
    p = Part("Foundation")
    p.box((b["x0"] - 0.06, b["y0"] - 0.06, -0.2), (b["x1"] + 0.06, b["y1"] + 0.06, b["z0"]), "stone")
    p.box((GARAGE["x0"], GARAGE["y0"] - 0.05, -0.2), (GARAGE["x1"] + 0.05, GARAGE["y1"] + 0.05, 0.1), "concrete")
    p.done()

    p = Part("Floors")
    i = WALL_T
    for z0, z1 in ((0.4, 0.46), (3.2, 3.45), (5.95, 6.0)):
        p.box((b["x0"] + i, b["y0"] + i, z0), (b["x1"] - i, b["y1"] - i, z1), "wood" if z1 < 5 else "plaster")
    p.done()

    low, high = (1.25, 2.75), (4.35, 5.65)
    front = [("Living room window", -4.1, -2.5, *low, 3, 2), ("Dining room window", 2.5, 4.1, *low, 3, 2),
             ("Bedroom 1 window", -3.85, -2.75, *high, 2, 3), ("Landing window", -0.5, 0.5, *high, 2, 3),
             ("Bedroom 2 window", 2.75, 3.85, *high, 2, 3)]
    back = [("Kitchen window", -4.0, -2.2, *low, 3, 2), ("Garden doors", 0.2, 2.6, 0.5, 2.7, 4, 3),
            ("Bathroom window", -0.4, 0.4, *high, 2, 2), ("Bedroom 3 window", -3.85, -2.55, *high, 2, 3),
            ("Bedroom 4 window", 2.55, 3.85, *high, 2, 3)]
    left = [("Living room side window", -2.5, -1.1, *low, 2, 2), ("Study window", 1.1, 2.5, *low, 2, 2),
            ("Bedroom 1 side window", -2.4, -1.2, *high, 2, 3), ("Bedroom 3 side window", 1.2, 2.4, *high, 2, 3)]
    door = (-1.0, 1.0, b["z0"], 2.75)

    walls = Part("Main walls")
    sides = {s: Facade(s, b[k]) for s, k in (("front", "y0"), ("back", "y1"), ("left", "x0"), ("right", "x1"))}
    hole = lambda ws: [w[1:5] for w in ws]
    sides["front"].wall(walls, b["x0"], b["x1"], b["z0"], b["z1"], hole(front) + [door])
    sides["back"].wall(walls, b["x0"], b["x1"], b["z0"], b["z1"], hole(back))
    ys = (b["y0"] + WALL_T, b["y1"] - WALL_T)
    sides["left"].wall(walls, *ys, b["z0"], b["z1"], hole(left))
    sides["right"].wall(walls, *ys, b["z0"], b["z1"])
    ridge = b["z1"] + b["y1"] * b["pitch"]
    for x, d in ((b["x0"], WALL_T), (b["x1"], -WALL_T)):
        walls.prism([(x, b["y0"], b["z1"]), (x, b["y1"], b["z1"]), (x, 0, ridge)], (d, 0, 0), "siding")
    walls.done()

    for side, windows in (("front", front), ("back", back), ("left", left)):
        for name, u0, u1, z0, z1, cols, rows in windows:
            sides[side].window(name, u0, u1, z0, z1, cols, rows, shutters=side == "front")

    # Corner boards, band between storeys and frieze under the eaves.
    p = Part("Trim boards")
    for x in (b["x0"], b["x1"]):
        for y in (b["y0"], b["y1"]):
            sx, sy = math.copysign(1, x), math.copysign(1, y)
            xs, ys2 = sorted((x + sx * 0.03, x - sx * 0.14)), sorted((y + sy * 0.03, y - sy * 0.14))
            p.box((xs[0], ys2[0], b["z0"]), (xs[1], ys2[1], b["z1"]), "trim")
    for side, u0, u1 in (("front", -4.86, 4.86), ("back", -4.86, 4.86), ("left", -3.86, 3.86)):
        for z0, z1 in ((5.82, 6.0), (0.4, 0.55)):
            if side == "front" and z0 < 1:
                sides[side].box(p, u0, -1.1, z0, z1, 0, 0.025, "trim")
                sides[side].box(p, 1.1, u1, z0, z1, 0, 0.025, "trim")
            else:
                sides[side].box(p, u0, u1, z0, z1, 0, 0.025, "trim")
    p.done()

    # Attic vents in the gables.
    p = Part("Gable vents")
    for side in ("left", "right"):
        f = sides[side]
        f.box(p, -0.45, 0.45, 7.0, 7.9, 0, 0.04, "trim")
        for k in range(8):
            f.box(p, -0.37, 0.37, 7.08 + k * 0.095, 7.13 + k * 0.095, 0.04, 0.06, "shutter")
    p.done()

    gable_roof("Main roof", "x", 0, 4, b["z1"], b["pitch"], b["x0"] - 0.4, b["x1"] + 0.4)

    p = Part("Chimney")
    p.box((-3.6, 0.9, 7.2), (-2.6, 1.7, 9.9), "brick")
    p.box((-3.68, 0.82, 9.9), (-2.52, 1.78, 10.05), "concrete")
    for x in (-3.35, -2.85):
        p.tube((x, 1.3, 10.05), (x, 1.3, 10.35), 0.13, 0.11, "brick")
    p.done(0.01)


def front_door():
    f = Facade("front", MAIN["y0"])
    p = Part("Front door")
    z0, z1 = 0.46, 2.75
    for u in (-1.0, -0.56, 0.5, 0.94):
        f.box(p, u, u + 0.06, z0, z1 - 0.06, -0.16, -0.04, "trim")
    f.box(p, -1.0, 1.0, z1 - 0.06, z1, -0.16, -0.04, "trim")
    for a in (-1.1, 1.0):
        f.box(p, a, a + 0.1, 0.4, z1, 0, 0.04, "trim")
    f.box(p, -1.14, 1.14, z1, z1 + 0.14, 0, 0.06, "trim")
    f.box(p, -1.0, 1.0, 0.4, z0, -0.2, 0.05, "concrete")
    f.box(p, -0.5, 0.5, z0, z1 - 0.06, -0.13, -0.08, "wood")
    for u0, u1 in ((-0.4, -0.04), (0.04, 0.4)):
        f.box(p, u0, u1, 0.62, 1.35, -0.08, -0.06, "wood")
        f.box(p, u0, u1, 1.5, 2.05, -0.08, -0.06, "wood")
        f.box(p, u0, u1, 2.2, 2.55, -0.08, -0.072, "shutter")
    for u0, u1 in ((-0.94, -0.56), (0.56, 0.94)):
        p.face([f.at(u, z, -0.1) for u, z in ((u0, z0), (u1, z0), (u1, z1 - 0.06), (u0, z1 - 0.06))], "glass")
        for z in (1.02, 1.58, 2.14):
            f.box(p, u0, u1, z - 0.015, z + 0.015, -0.12, -0.08, "trim")
    y = MAIN["y0"]
    p.tube((0.42, y + 0.09, 1.3), (0.42, y + 0.0, 1.3), 0.018, 0.018, "metal")
    p.tube((0.42, y + 0.0, 1.18), (0.42, y + 0.0, 1.62), 0.014, 0.014, "metal")
    p.done(0.006)


def porch():
    y1, y0 = MAIN["y0"], -6.0
    p = Part("Porch")
    p.box((-1.9, y0, -0.1), (1.9, y1 - 0.06, 0.28), "stone")
    n = 14
    for k in range(n):
        a = -1.95 + 3.9 * k / n
        p.box((a, y0 - 0.05, 0.28), (a + 3.9 / n - 0.008, y1 - 0.06, 0.33), "floor")
    p.box((-1.2, y0 - 0.35, -0.1), (1.2, y0, 0.17), "concrete")
    for x in (-1.65, 1.65):
        p.box((x - 0.17, y0 + 0.10, 0.33), (x + 0.17, y0 + 0.44, 0.95), "stone")
        p.box((x - 0.2, y0 + 0.07, 0.95), (x + 0.2, y0 + 0.47, 1.01), "trim")
        p.box((x - 0.11, y0 + 0.16, 1.01), (x + 0.11, y0 + 0.38, 2.72), "trim")
        p.box((x - 0.15, y0 + 0.12, 2.64), (x + 0.15, y0 + 0.42, 2.72), "trim")
        p.box((x - 0.1, y0 + 0.38, 2.72), (x + 0.1, y1, 2.95), "trim")
    p.box((-1.8, y0 + 0.16, 2.72), (1.8, y0 + 0.38, 2.95), "trim")
    p.box((-1.75, y0 + 0.38, 2.93), (1.75, y1, 2.96), "trim")
    p.prism([(-1.8, y0 + 0.2, 2.95), (1.8, y0 + 0.2, 2.95), (0, y0 + 0.2, 3.85)], (0, 0.12, 0), "siding")
    p.done(0.008)
    gable_roof("Porch roof", "y", 0, 1.8, 2.95, 0.5, y0 - 0.1, y1, over=0.25, rakes=(True, False), thick=0.1)

    p = Part("Porch lanterns")
    for x in (-1.35, 1.35):
        p.box((x - 0.05, y1 - 0.03, 2.0), (x + 0.05, y1, 2.25), "metal")
        p.box((x - 0.07, y1 - 0.19, 1.95), (x + 0.07, y1 - 0.05, 1.97), "metal")
        p.box((x - 0.05, y1 - 0.17, 1.97), (x + 0.05, y1 - 0.07, 2.16), "lamp")
        p.box((x - 0.08, y1 - 0.20, 2.16), (x + 0.08, y1 - 0.03, 2.19), "metal")
    p.done()


def garage():
    g = GARAGE
    f, r, bk = Facade("front", g["y0"]), Facade("right", g["x1"]), Facade("back", g["y1"])
    door = (6.2, 9.8, g["z0"], 2.55)
    side = ("Garage side window", 0.0, 1.4, 1.3, 2.4)
    p = Part("Garage walls")
    f.wall(p, g["x0"], g["x1"], g["z0"], g["z1"], [door])
    bk.wall(p, g["x0"], g["x1"], g["z0"], g["z1"])
    r.wall(p, g["y0"] + WALL_T, g["y1"] - WALL_T, g["z0"], g["z1"], [side[1:]])
    mid, half = (g["y0"] + g["y1"]) / 2, (g["y1"] - g["y0"]) / 2
    p.prism([(g["x1"], g["y0"], g["z1"]), (g["x1"], g["y1"], g["z1"]),
             (g["x1"], mid, g["z1"] + half * g["pitch"])], (-WALL_T, 0, 0), "siding")
    p.done()
    r.window(*side, 3, 2)
    gable_roof("Garage roof", "x", mid, half, g["z1"], g["pitch"], g["x0"], g["x1"] + 0.4, rakes=(False, True))

    p = Part("Garage door")
    u0, u1, z0, z1 = door
    f.box(p, u0 - 0.14, u0, z0, z1, 0, 0.04, "trim")
    f.box(p, u1, u1 + 0.14, z0, z1, 0, 0.04, "trim")
    f.box(p, u0 - 0.18, u1 + 0.18, z1, z1 + 0.18, 0, 0.06, "trim")
    rows, cols = 4, 4
    h, w = (z1 - z0) / rows, (u1 - u0) / cols
    for j in range(rows):
        z = z0 + j * h
        f.box(p, u0, u1, z + 0.006, z + h - 0.006, -0.16, -0.10, "garage")
        for i in range(cols):
            a = u0 + i * w
            key = "shutter" if j == rows - 1 else "garage"
            f.box(p, a + 0.1, a + w - 0.1, z + 0.12, z + h - 0.12, -0.10, -0.085, key)
    p.done(0.005)

    p = Part("Garage trim")
    for y in (g["y0"], g["y1"]):
        s = math.copysign(1, y)
        ys = sorted((y + s * 0.03, y - s * 0.14))
        p.box((g["x1"] - 0.14, ys[0], g["z0"]), (g["x1"] + 0.03, ys[1], g["z1"]), "trim")
    p.done()


# --- garden ----------------------------------------------------------------
def leaf_cloud(part, blobs, count, size, key):
    """Scatters leaf quads through the outer part of each (centre, radius) blob."""
    slot = part.slot(key)
    total = sum(r * r for _, r in blobs)
    for centre, radius in blobs:
        for _ in range(int(count * radius * radius / total)):
            d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
            pos = Vector(centre) + d * radius * random.uniform(0.55, 1.05)
            face_dir = (d + Vector((random.uniform(-.8, .8), random.uniform(-.8, .8), random.uniform(-.3, .9))))
            q = face_dir.to_track_quat("Z", "Y") @ Matrix.Rotation(random.uniform(0, 6.3), 3, "Z").to_quaternion()
            s = size * random.uniform(0.7, 1.3)
            corners = ((0, -s, 0), (s * 0.5, 0, s * 0.12), (0, s, 0), (-s * 0.5, 0, s * 0.12))
            part.bm.faces.new([part.bm.verts.new(pos + q @ Vector(c)) for c in corners]).material_index = slot


def make_tree(name):
    p = Part(name, GARDEN)
    p.tube((0, 0, -0.1), (0.05, 0, 2.2), 0.24, 0.16, "bark")
    p.tube((0.05, 0, 2.2), (0, 0.08, 4.6), 0.16, 0.06, "bark")
    blobs = [((0, 0, 5.4), 1.35)]
    for k in range(9):
        t = k * 2.4 + random.uniform(-.3, .3)
        z = 2.0 + 0.26 * k
        reach = 1.95 - 0.11 * k
        tip = (reach * math.cos(t), reach * math.sin(t), z + 1.1)
        p.tube((0.04, 0.02, z), tip, 0.07, 0.025, "bark", 8)
        blobs.append((tip, random.uniform(0.95, 1.25)))
    leaf_cloud(p, blobs, 24000, 0.075, "leaves")
    return p.done()


def make_shrub(name):
    p = Part(name, GARDEN)
    p.tube((0, 0, -0.05), (0, 0, 0.4), 0.04, 0.03, "bark", 8)
    leaf_cloud(p, [((0, 0, 0.45), 0.45), ((0.18, 0.1, 0.4), 0.36), ((-0.18, -0.08, 0.38), 0.38)],
               3500, 0.035, "shrub")
    return p.done()


def copy_of(source, name, loc, scale=1.0, turn=0.0):
    ob = bpy.data.objects.new(name, source.data)
    ob.location, ob.scale, ob.rotation_euler = loc, (scale,) * 3, (0, 0, turn)
    GARDEN.objects.link(ob)


def lawn(blocked):
    """Grass blades: one square metre, instanced on every free square metre of garden."""
    patch = Part("Grass patch", GARDEN)
    slot = patch.slot("grass")
    for _ in range(900):
        x, y, t = random.uniform(-.5, .5), random.uniform(-.5, .5), random.uniform(0, 6.3)
        h, w = random.uniform(0.04, 0.09), 0.005
        dx, dy = math.cos(t), math.sin(t)
        lean = random.uniform(0.01, 0.04)
        pts = ((x - dx * w, y - dy * w, 0), (x + dx * w, y + dy * w, 0), (x - dy * lean, y + dx * lean, h))
        patch.bm.faces.new([patch.bm.verts.new(p) for p in pts]).material_index = slot
    child = patch.done()

    tiles = Part("Lawn tiles", GARDEN)
    for x in range(-20, 24):
        for y in range(-16, 14):
            if any(x < b[2] and x + 1 > b[0] and y < b[3] and y + 1 > b[1] for b in blocked):
                continue
            pts = [(x, y, 0.005), (x + 1, y, 0.005), (x + 1, y + 1, 0.005), (x, y + 1, 0.005)]
            k = random.randrange(4)  # turns each instance so the patch does not visibly repeat
            tiles.face(pts[k:] + pts[:k], "lawn")
    parent = tiles.done()
    child.parent = parent
    parent.instance_type = "FACES"
    parent.show_instancer_for_render = parent.show_instancer_for_viewport = True


def garden():
    p = Part("Ground", GARDEN)
    p.box((-90, -16, -0.5), (90, 90, 0), "lawn")
    p.box((-90, -60, -0.5), (90, -17.6, -0.12), "asphalt")
    p.done()
    p = Part("Pavement and driveway", GARDEN)
    for k in range(-20, 20):
        p.box((k * 2 + 0.01, -17.4, -0.4), (k * 2 + 1.99, -16.0, 0.02), "concrete")
    p.box((-90, -17.6, -0.4), (90, -17.41, 0.02), "concrete")
    for k in range(4):
        p.box((6.0, -16 + k * 3.25 + 0.01, -0.3), (10.0, -16 + (k + 1) * 3.25 - 0.01, 0.03), "concrete")
    for k in range(9):
        y = -15.9 + k * 1.05
        p.box((-0.85, y, -0.1), (0.85, y + 0.95, 0.035), "concrete")
    p.box((-1, 4.06, -0.1), (4, 7, 0.05), "concrete")  # patio with steps up to the garden doors
    p.box((0.0, 4.06, 0.05), (2.8, 4.9, 0.2), "stone")
    p.box((0.0, 4.06, 0.2), (2.8, 4.5, 0.36), "stone")
    p.done(0.012)
    p = Part("Flower beds", GARDEN)
    for x0, x1 in ((-5, -2.0), (2.0, 5)):
        p.box((x0, -5, -0.1), (x1, -4.06, 0.07), "mulch")
    p.done()

    lawn([(-5, -4, 5, 4), (5, -3, 11, 4), (-2, -6, 2, -4), (-1, -16, 1, -6), (-1, 4, 4, 7),
          (6, -16, 10, -3), (-5, -5, -2, -4), (2, -5, 5, -4)])

    shrub = make_shrub("Shrub 1")
    shrub.location = (-4.5, -4.55, 0.05)
    spots = [(-3.75, 0.85), (-3.0, 1.0), (-2.35, 0.8), (2.4, 0.85), (3.05, 1.0), (3.8, 0.85), (4.5, 1.05)]
    for k, (x, s) in enumerate(spots, 2):
        copy_of(shrub, f"Shrub {k}", (x, -4.55, 0.05), s, k * 1.7)

    tree = make_tree("Tree 1")
    tree.location, tree.scale = (-9.5, -4.5, 0), (1.05,) * 3
    trees = [(14.5, -7, 0.95), (-12, 7, 1.4), (-5, 12, 1.5), (3, 14, 1.4), (9.5, 11, 1.5), (16, 9, 1.4),
             (22, 3, 1.3), (-19, 3, 1.4), (-20, 14, 1.7), (-12, 19, 1.7), (24, 15, 1.8), (13, 20, 1.8),
             (31, 9, 1.7), (-28, 9, 1.8), (-34, 20, 2.0), (36, 22, 2.0), (0, 24, 1.9),
             (-27, 30, 2.2), (-15, 32, 2.2), (20, 32, 2.2), (30, 30, 2.1), (44, 14, 2.0), (-42, 10, 2.0)]
    for k, (x, y, s) in enumerate(trees, 2):
        copy_of(tree, f"Tree {k}", (x, y, 0), s, k * 2.1)


# --- lights, camera, render ------------------------------------------------
def light(name, kind, loc, energy, color, **props):
    data = bpy.data.lights.new(name, kind)
    data.energy, data.color = energy, color
    for k, v in props.items():
        setattr(data, k, v)
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    LIGHTS.objects.link(ob)
    return ob


def lights_and_camera():
    to_sun = Vector((-0.95, -0.55, 0.62)).normalized()
    sun = light("Sun", "SUN", (-15, -15, 15), 4.0, (1.0, 0.90, 0.77), angle=math.radians(0.6))
    sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
    for name, z, y in (("Ground floor light", 2.8, 0), ("Upper floor light", 5.6, 0)):
        for x in (-3, 3):
            light(name, "POINT", (x, y, z), 90, (1.0, 0.75, 0.5), shadow_soft_size=0.25)

    world = bpy.data.worlds.new("Afternoon sky")
    world.use_nodes = True
    nt = world.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = False
    sky.sun_elevation = math.asin(to_sun.z)
    sky.sun_rotation = math.atan2(to_sun.x, to_sun.y) % (2 * math.pi)
    background = next(n for n in nt.nodes if n.type == "BACKGROUND")
    background.inputs["Strength"].default_value = 0.18
    nt.links.new(sky.outputs[0], background.inputs[0])
    scene.world = world

    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens = 31
    cam.location = (-9.5, -20.5, 2.6)
    cam.rotation_euler = (Vector((1.9, -1, 3.35)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    LIGHTS.objects.link(cam)
    scene.camera = cam

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 96
    scene.cycles.use_denoising = False  # some Linux builds have no denoiser
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.15


main_house()
front_door()
porch()
garage()
garden()
lights_and_camera()
print("Built", SCENE, "-", len(scene.objects), "objects,",
      sum(len(o.data.polygons) for o in scene.objects if o.type == "MESH"), "faces")
