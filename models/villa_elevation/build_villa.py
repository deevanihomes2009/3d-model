"""Front elevation of a stilt + 2 villa, finished in flexi stone, ACP, WPC, tile and granite.

Run in Blender (Text Editor > Run Script). It makes its own scene, "Villa Elevation",
and replaces only that scene when run again.

Units are metres. x runs left to right along the 34'-4 1/2" frontage, y runs into the plot
(0 = front face of the columns), z = 0 is the stilt floor. Dimensions come from the working
plans; heights and as-built offsets were measured from site photographs.
"""
import math
import os
import random

import bpy
import bmesh  # after bpy, which provides it outside Blender
from mathutils import Matrix, Vector

SCENE = "Villa Elevation"
MOOD = globals().get("MOOD") or os.environ.get("VILLA_MOOD", "day")  # "day" or "dusk"

# As-built geometry
W = 10.4775                       # frontage
PL, PB, PR, PT = 0.85, 1.25, 1.78, 0.67   # projections: left balcony, block, right balcony, roof
Z1B, Z1T, Z2B, Z2T, Z3B, Z3T = 3.30, 3.77, 6.85, 7.33, 10.46, 11.02  # slab edge bottoms and tops
XB0, XB1, XR0, XS = 2.25, 4.31, 4.15, 8.53  # block, right balcony start, roof slab end
GATE_Y, ROAD_Z = -3.05, -0.53
PIERS = ((3.65, 4.75), (5.90, 7.03), (10.10, 10.4775))
PIER_H, LOW_WALL_H = 1.87, 0.72
RAIL_H = 0.70
CROWN = 1.55                       # how full the neem is drawn

random.seed(11)


# --- scene -----------------------------------------------------------------
def new_scene():
    old = bpy.data.scenes.get(SCENE)
    scene = bpy.data.scenes.new(SCENE + " (building)")
    if bpy.context.window:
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


HOUSE, RAILS, GATES, GARDEN, TREE, CONTEXT, LIGHTS = (collection(n) for n in (
    "House", "Existing railings", "Compound wall and gates", "Garden", "Existing neem tree",
    "Surroundings", "Lights and camera"))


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

    def slab_mix(s, vec, noise_scale, stops, detail=8.0, rough=None, distortion=0.0):
        """Noise through a colour ramp, offset per panel so no two sheets repeat."""
        rand = s.nt.nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
        off = s.nt.nodes.new("ShaderNodeVectorMath")
        off.operation = "ADD"
        s.link(vec, off.inputs[0])
        s.link(s.math("MULTIPLY", rand, 37.0), off.inputs[1])
        n = s.node("ShaderNodeTexNoise", Scale=noise_scale, Detail=detail, Distortion=distortion)
        s.link(off.outputs[0], n.inputs["Vector"])
        ramp = s.nt.nodes.new("ShaderNodeValToRGB").color_ramp
        node = s.nt.nodes[-1]
        ramp.elements[0].position, ramp.elements[0].color = stops[0][0], (*stops[0][1], 1)
        ramp.elements[1].position, ramp.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
        for pos, col in stops[1:-1]:
            ramp.elements.new(pos).color = (*col, 1)
        s.link(n.outputs[0], node.inputs[0])
        tone = s.nt.nodes.new("ShaderNodeHueSaturation")
        s.link(s.math("ADD", 0.90, s.math("MULTIPLY", rand, 0.2)), tone.inputs["Value"])
        s.link(node.outputs[0], tone.inputs["Color"])
        s.link(tone.outputs[0], s.bsdf.inputs["Base Color"])
        return n.outputs[0]

    def scaled(s, sc):
        mp = s.nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = sc
        s.link(s.coords(), mp.inputs[0])
        return mp.outputs[0]

    # Flexi stone sheet: pale split-face sandstone in thin irregular beds.
    m["flexi"] = s = Mat("Flexi stone sheet - split sandstone", (0.42, 0.37, 0.31), 0.9)
    slab_mix(s, scaled(s, (0.9, 0.9, 1.5)), 2.6, [
        (0.30, (0.235, 0.185, 0.135)), (0.45, (0.345, 0.28, 0.21)), (0.55, (0.42, 0.35, 0.27)),
        (0.72, (0.52, 0.445, 0.355))], 12, distortion=0.8)
    beds = s.node("ShaderNodeTexNoise", Scale=3.0, Detail=9.0, Distortion=0.25)
    s.link(scaled(s, (0.55, 0.55, 7.0)), beds.inputs["Vector"])
    grit = s.node("ShaderNodeTexNoise", Scale=45.0, Detail=6.0)
    s.link(s.coords(), grit.inputs["Vector"])
    s.bump(s.math("ADD", beds.outputs[0], s.math("MULTIPLY", grit.outputs[0], 0.22)), 0.075)

    m["acp"] = s = Mat("ACP - charcoal", (0.040, 0.038, 0.037), 0.42, 0.15)
    m["acp_wood"] = Mat("ACP joint", (0.008, 0.008, 0.009), 0.8)
    for key, name, grain in (("wpc", "WPC fluted louvre - teak", (9, 9, 0.55)), ("wpc_h", "WPC slat - teak", (0.55, 9, 14))):
        m[key] = s = Mat(name, (0.26, 0.135, 0.065), 0.5)
        h = slab_mix(s, scaled(s, grain), 3.0, [
            (0.30, (0.125, 0.058, 0.028)), (0.52, (0.205, 0.100, 0.048)), (0.72, (0.28, 0.145, 0.073))], 8)
        s.bump(h, 0.002)
    m["wpc_back"] = Mat("WPC groove", (0.045, 0.02, 0.009), 0.8)

    m["paint"] = s = Mat("Exterior texture paint - ivory", (0.74, 0.70, 0.62), 0.85)
    n = s.node("ShaderNodeTexNoise", Scale=140.0, Detail=3.0)
    s.link(s.coords(), n.inputs["Vector"])
    s.bump(n.outputs[0], 0.003, 0.5)
    m["paint_light"] = s = Mat("Grooved texture paint - light ivory", (0.80, 0.765, 0.69), 0.85)
    n = s.node("ShaderNodeTexNoise", Scale=140.0, Detail=3.0)
    s.link(s.coords(), n.inputs["Vector"])
    s.bump(n.outputs[0], 0.003, 0.5)
    m["paint_side"] = s = Mat("Exterior texture paint - greige", (0.40, 0.375, 0.34), 0.88)
    s.bump(s.noise_color((0.375, 0.35, 0.315), (0.425, 0.40, 0.365), 0.7, detail=9), 0.003)
    m["white"] = Mat("Existing white ceiling", (0.82, 0.81, 0.78), 0.7)
    m["inside"] = Mat("Interior wall", (0.70, 0.63, 0.53), 0.9)

    # Granite: black leather finish with fine crystal speckle.
    m["granite"] = s = Mat("Black granite - polished", (0.018, 0.018, 0.02), 0.13)
    vor = s.node("ShaderNodeTexNoise", Scale=190.0, Detail=3.0)
    s.link(s.coords(), vor.inputs["Vector"])
    ramp = s.nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.52, (0.012, 0.012, 0.013, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.80, (0.20, 0.195, 0.19, 1)
    s.link(vor.outputs[0], ramp.inputs[0])
    s.link(ramp.outputs[0], s.bsdf.inputs["Base Color"])
    m["granite_grey"] = s = Mat("Steel grey granite - flamed", (0.17, 0.17, 0.175), 0.75)
    n = s.node("ShaderNodeTexNoise", Scale=110.0, Detail=4.0)
    s.link(s.coords(), n.inputs["Vector"])
    ramp = s.nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.38, (0.075, 0.075, 0.08, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.66, (0.33, 0.325, 0.32, 1)
    s.link(n.outputs[0], ramp.inputs[0])
    s.link(ramp.outputs[0], s.bsdf.inputs["Base Color"])
    s.bump(n.outputs[0], 0.002)

    # Large-format porcelain tile: soft warm grey with fine veining.
    m["tile"] = s = Mat("Elevation tile - warm grey stone", (0.50, 0.47, 0.42), 0.35)
    slab_mix(s, scaled(s, (1, 1, 1.7)), 1.6, [
        (0.32, (0.25, 0.232, 0.205)), (0.487, (0.33, 0.308, 0.275)), (0.50, (0.44, 0.415, 0.375)),
        (0.51, (0.33, 0.308, 0.275)), (0.72, (0.39, 0.365, 0.328))], 11, distortion=0.35)
    m["tile_dark"] = s = Mat("Existing dark grey side-wall tile", (0.09, 0.093, 0.10), 0.35)
    slab_mix(s, scaled(s, (1, 1, 1)), 1.8, [(0.35, (0.065, 0.068, 0.075)), (0.5, (0.105, 0.108, 0.115)),
                                            (0.7, (0.085, 0.088, 0.095))], 8, distortion=1.0)
    m["floor"] = Mat("Stilt floor tile", (0.42, 0.40, 0.37), 0.22)

    m["cobble"] = s = Mat("Anti-skid cobble paver", (0.20, 0.195, 0.19), 0.85)
    s.bricks(s.coords("Object"), (0.15, 0.147, 0.145), (0.27, 0.262, 0.25), (0.06, 0.058, 0.055),
             0.2, 0.1, 0.007, 0.012)

    m["rail"] = Mat("Existing railing - grey enamel", (0.27, 0.31, 0.34), 0.35, 0.1)
    m["black"] = Mat("Black aluminium and MS", (0.012, 0.012, 0.013), 0.38, 0.4)
    m["steel"] = Mat("Brushed steel", (0.55, 0.53, 0.5), 0.3, 1.0)
    m["pot"] = Mat("Planter", (0.055, 0.055, 0.058), 0.6)
    m["soil"] = s = Mat("Soil", (0.07, 0.04, 0.025), 1.0)
    s.bump(s.noise_color((0.035, 0.02, 0.012), (0.12, 0.075, 0.045), 18.0), 0.04)
    m["lawn"] = s = Mat("Turf", (0.06, 0.12, 0.02), 1.0)
    s.noise_color((0.04, 0.08, 0.014), (0.08, 0.14, 0.03), 2.0)
    m["dry"] = s = Mat("Open ground", (0.30, 0.22, 0.14), 1.0)
    s.bump(s.noise_color((0.16, 0.15, 0.07), (0.36, 0.27, 0.18), 0.9, detail=10), 0.05)
    m["road"] = s = Mat("Road", (0.17, 0.165, 0.155), 0.92)
    s.noise_color((0.135, 0.130, 0.122), (0.19, 0.183, 0.171), 0.6, detail=15)
    n = s.node("ShaderNodeTexNoise", Scale=70.0, Detail=5.0)
    s.link(s.coords(), n.inputs["Vector"])
    s.bump(n.outputs[0], 0.02)
    m["concrete"] = s = Mat("Concrete", (0.38, 0.37, 0.35), 0.9)
    s.bump(s.noise_color((0.29, 0.28, 0.26), (0.44, 0.43, 0.40), 3.0, detail=10), 0.004)

    m["bark"] = s = Mat("Neem bark", (0.13, 0.09, 0.065), 1.0)
    n = s.node("ShaderNodeTexNoise", Scale=5.0, Detail=9.0, Distortion=0.6)
    s.link(scaled(s, (8, 8, 1.9)), n.inputs["Vector"])
    ramp = s.nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.38, (0.018, 0.012, 0.009, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.66, (0.17, 0.125, 0.095, 1)
    s.link(n.outputs[0], ramp.inputs[0])
    s.link(ramp.outputs[0], s.bsdf.inputs["Base Color"])
    s.bump(n.outputs[0], 0.05)

    for key, dark, light_c in (("neem", (0.040, 0.085, 0.018), (0.175, 0.245, 0.060)),
                               ("palm", (0.03, 0.085, 0.012), (0.12, 0.21, 0.035)),
                               ("shrub", (0.02, 0.065, 0.015), (0.07, 0.14, 0.03)),
                               ("grass", (0.045, 0.10, 0.013), (0.13, 0.21, 0.04))):
        m[key] = s = Mat(key.capitalize() + " leaves", light_c, 0.45)
        rand = s.nt.nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
        mix = s.nt.nodes.new("ShaderNodeValToRGB")
        mix.color_ramp.elements[0].color, mix.color_ramp.elements[1].color = (*dark, 1), (*light_c, 1)
        s.link(rand, mix.inputs[0])
        s.link(mix.outputs[0], s.bsdf.inputs["Base Color"])
        glow = s.nt.nodes.new("ShaderNodeBsdfTranslucent")
        s.link(mix.outputs[0], glow.inputs["Color"])
        blend = s.node("ShaderNodeMixShader", Fac=0.35)
        s.link(s.bsdf.outputs[0], blend.inputs[1])
        s.link(glow.outputs[0], blend.inputs[2])
        s.link(blend.outputs[0], s.out.inputs[0])

    m["glass"] = s = Mat("Clear toughened glass", (0.25, 0.32, 0.35), 0.02)
    clear = s.node("ShaderNodeBsdfTransparent", Color=(0.80, 0.86, 0.87, 1))
    shine = s.node("ShaderNodeBsdfGlossy", Roughness=0.01)
    fresnel = s.node("ShaderNodeFresnel", IOR=1.7)
    blend = s.nt.nodes.new("ShaderNodeMixShader")
    s.link(fresnel.outputs[0], blend.inputs[0])
    s.link(clear.outputs[0], blend.inputs[1])
    s.link(shine.outputs[0], blend.inputs[2])
    s.link(blend.outputs[0], s.out.inputs[0])

    m["sheer"] = s = Mat("Sheer curtain", (0.80, 0.76, 0.68), 0.9)
    through = s.node("ShaderNodeBsdfTranslucent", Color=(0.8, 0.74, 0.63, 1))
    blend = s.node("ShaderNodeMixShader", Fac=0.5)
    s.link(s.bsdf.outputs[0], blend.inputs[1])
    s.link(through.outputs[0], blend.inputs[2])
    s.link(blend.outputs[0], s.out.inputs[0])

    for key, colour, day, dusk in (("lamp", (1.0, 0.72, 0.42), 7.0, 26.0), ("strip", (1.0, 0.68, 0.36), 2.5, 20.0),
                                   ("slit", (1.0, 0.64, 0.32), 8.0, 15.0),
                                   ("cove", (1.0, 0.86, 0.68), 3.0, 6.0)):
        m[key] = s = Mat("LED " + key, colour)
        s.bsdf.inputs["Emission Color"].default_value = (*colour, 1)
        s.bsdf.inputs["Emission Strength"].default_value = day if MOOD == "day" else dusk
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


def cut(x0, x1, holes):
    """The parts of x0..x1 left over once each (a, b) hole is taken out."""
    out, at = [], x0
    for a, b in sorted(holes):
        if a > at:
            out.append((at, min(a, x1)))
        at = max(at, b)
    if at < x1:
        out.append((at, x1))
    return out


def wall(part, x0, x1, z0, z1, y, holes=(), t=0.2, key="paint"):
    """Wall facing the road with its front at y; holes are (x0, x1, z0, z1)."""
    xs = sorted({x0, x1, *(v for h in holes for v in h[:2])})
    for a, b in zip(xs, xs[1:]):
        gaps = [(h[2], h[3]) for h in holes if h[0] < (a + b) / 2 < h[1]]
        for lo, hi in cut(z0, z1, gaps):
            part.box((a, y, lo), (b, y + t, hi), key)


def flutes(part, x0, x1, z0, z1, y, holes=(), pitch=0.05, width=0.032, depth=0.026):
    """Vertical WPC louvre ribs in front of a wall at y."""
    wall(part, x0, x1, z0, z1, y - 0.008, holes, 0.008, "wpc_back")
    n = int((x1 - x0) / pitch)
    p = (x1 - x0) / n
    for i in range(n):
        a = x0 + (i + 0.5) * p - width / 2
        gaps = [(h[2] - 0.0, h[3] + 0.0) for h in holes if h[0] - width < a < h[1]]
        for lo, hi in cut(z0, z1, gaps):
            part.box((a, y - 0.008 - depth, lo), (a + width, y - 0.008, hi), "wpc")


def panels(part, x0, x1, z0, z1, y, wide, high, key, joint=0.006, t=0.018, stagger=False):
    """Sheet cladding on a wall facing the road, proud of y by t."""
    cols, rows = max(1, round((x1 - x0) / wide)), max(1, round((z1 - z0) / high))
    w, h = (x1 - x0) / cols, (z1 - z0) / rows
    for r in range(rows):
        cuts = [x0 + w * i for i in range(cols + 1)]
        if stagger and r % 2 and cols > 1:
            cuts = [x0] + [x0 + w * (i + 0.5) for i in range(cols)] + [x1]
        for a, b in zip(cuts, cuts[1:]):
            part.box((a + joint / 2, y - t, z0 + r * h + joint / 2),
                     (b - joint / 2, y, z0 + (r + 1) * h - joint / 2), key)


def grooved(part, x0, x1, z0, z1, y, holes=(), course=0.62, gap=0.012, t=0.014):
    """Light paint finish with fine horizontal grooves, broken around the openings."""
    rows = max(1, round((z1 - z0) / course))
    h = (z1 - z0) / rows
    xs = sorted({x0, x1, *(v for o in holes for v in o[:2])})
    for i in range(rows):
        lo, hi = z0 + i * h + (gap / 2 if i else 0), z0 + (i + 1) * h - (gap / 2 if i < rows - 1 else 0)
        cuts = sorted({lo, hi, *(v for o in holes for v in o[2:] if lo < v < hi)})
        for za, zb in zip(cuts, cuts[1:]):
            shut = [(o[0], o[1]) for o in holes if o[2] < (za + zb) / 2 < o[3]]
            for a, b in cut(x0, x1, shut):
                part.box((a, y - t, za), (b, y, zb), "paint_light")


def side_panels(part, x, out, y0, y1, z0, z1, wide, high, key, joint=0.006, t=0.018):
    """The same cladding on a wall facing left (out = -1) or right (out = 1)."""
    cols, rows = max(1, round((y1 - y0) / wide)), max(1, round((z1 - z0) / high))
    w, h = (y1 - y0) / cols, (z1 - z0) / rows
    xa, xb = sorted((x, x + out * t))
    for r in range(rows):
        for c in range(cols):
            part.box((xa, y0 + c * w + joint / 2, z0 + r * h + joint / 2),
                     (xb, y0 + (c + 1) * w - joint / 2, z0 + (r + 1) * h - joint / 2), key)


def glazing(name, x0, x1, z0, z1, y, leaves=2, curtain=True, transom=None):
    """Black aluminium sliding window or door with sheer curtains behind."""
    p, f = Part(name), 0.05
    for a, b in ((x0, x0 + f), (x1 - f, x1)):
        p.box((a, y - 0.03, z0), (b, y + 0.07, z1), "black")
    for a, b in ((z0, z0 + f), (z1 - f, z1)):
        p.box((x0 + f, y - 0.03, a), (x1 - f, y + 0.07, b), "black")
    w = (x1 - x0) / leaves
    for i in range(1, leaves):
        p.box((x0 + i * w - 0.03, y - 0.01, z0 + f), (x0 + i * w + 0.03, y + 0.06, z1 - f), "black")
    if transom:
        p.box((x0 + f, y - 0.005, transom - 0.02), (x1 - f, y + 0.055, transom + 0.02), "black")
    p.face([(x0, y + 0.02, z0), (x1, y + 0.02, z0), (x1, y + 0.02, z1), (x0, y + 0.02, z1)], "glass")
    p.done()
    if curtain:
        p = Part(name + " curtains")
        for a, b in ((x0 + 0.03, x0 + (x1 - x0) * 0.30), (x1 - (x1 - x0) * 0.30, x1 - 0.03)):
            n = max(8, int((b - a) / 0.02))
            pts = [(a + (b - a) * i / n, y + 0.24 + 0.035 * math.sin(i * 1.05)) for i in range(n + 1)]
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                p.face([(xa, ya, z0 + 0.02), (xb, yb, z0 + 0.02), (xb, yb, z1 + 0.05), (xa, ya, z1 + 0.05)],
                       "sheer").smooth = True
        bmesh.ops.remove_doubles(p.bm, verts=p.bm.verts, dist=0.0001)
        p.done()


# --- lights ----------------------------------------------------------------
def light(name, kind, loc, energy, color=(1.0, 0.74, 0.46), aim=None, **props):
    data = bpy.data.lights.new(name, kind)
    data.energy, data.color = energy, color
    for k, v in props.items():
        setattr(data, k, v)
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    if aim:
        ob.rotation_euler = (Vector(loc) - Vector(aim)).to_track_quat("Z", "Y").to_euler()
    LIGHTS.objects.link(ob)
    return ob


NIGHT = MOOD == "dusk"
DOWNLIGHTS = Part("Downlights in existing ceiling points")


def downlight(x, y, z, power=1.0):
    DOWNLIGHTS.tube((x, y, z - 0.012), (x, y, z + 0.01), 0.055, 0.055, "steel", 20)
    DOWNLIGHTS.tube((x, y, z - 0.014), (x, y, z - 0.012), 0.042, 0.042, "lamp", 20)
    light("Downlight", "SPOT", (x, y, z - 0.03), power * (75 if NIGHT else 14), aim=(x, y, z - 1),
          spot_size=math.radians(105), spot_blend=0.8, shadow_soft_size=0.04)


# --- structure -------------------------------------------------------------
def slab_outline(grow=0.0):
    g = grow
    return [(0 - g, 0), (0 - g, -PL - g), (XB0 - g, -PL - g), (XB0 - g, -PB - g), (XR0 - g, -PB - g),
            (XR0 - g, -PR - g), (W + g, -PR - g), (W + g, 0)]


def fascia(part, pts, z0, z1, key="acp", panel=1.22):
    """ACP cassettes along an outline, with a shadow gap at each joint and a turned-in lower edge."""
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        d = Vector((xb - xa, yb - ya, 0))
        length = d.length
        if length < 0.02:
            continue
        d.normalize()
        out = Vector((d.y, -d.x, 0))
        n = max(1, round(length / panel))
        for i in range(n):
            a = length * i / n + (0.004 if i else -0.001)
            b = length * (i + 1) / n - (0.004 if i < n - 1 else -0.001)
            base = [Vector((xa, ya, z0)) + d * a, Vector((xa, ya, z0)) + d * b]
            quad = [base[0], base[1], base[1] + out * 0.03, base[0] + out * 0.03]
            part.prism(quad, (0, 0, z1 - z0), key)


def structure():
    p = Part("Slabs and finished white ceilings")
    deep = 13.0
    for z0, z1 in ((Z1B, Z1B + 0.2), (Z2B, Z2B + 0.2)):
        base = [(x, y, z0) for x, y in slab_outline()[1:-1]] + [(W, deep, z0), (0, deep, z0)]
        p.prism(base, (0, 0, z1 - z0), "white")
    p.prism([(0, -PT, Z3B), (XS, -PT, Z3B), (XS, 5, Z3B), (4.6, 5, Z3B), (4.6, 0.2, Z3B), (0, 0.2, Z3B)], (0, 0, 0.2), "white")   # open sky behind the beam
    p.done()

    # Slab-edge upstands behind the cladding, black granite coping, charcoal ACP cassettes.
    p, c = Part("Slab edge upstands and coping"), Part("ACP fascia bands")
    roof = [(0, 0.2), (0, -PT), (XS, -PT), (XS, 5)]
    for pts, z0, z1 in ((slab_outline(), Z1B, Z1T), (slab_outline(), Z2B, Z2T), (roof, Z3B, Z3T)):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            d = Vector((xb - xa, yb - ya, 0)).normalized()
            inn = Vector((-d.y, d.x, 0)) * 0.12
            a, b = Vector((xa, ya, z0)), Vector((xb, yb, z0))
            p.prism([a, b, b + inn, a + inn], (0, 0, z1 - z0 - 0.02), "acp_wood")
            if z0 < 4 and ya == yb == -PB:                    # the block's cladding runs past the first-floor slab
                continue
            e, o = d * 0.045, inn * -0.38
            top = Vector((0, 0, z1 - z0 - 0.02))
            p.prism([a + o + top - e, b + o + top + e, b + inn + top + e, a + inn + top - e], (0, 0, 0.025), "granite")
        fascia(c, pts, z0 - 0.012, z1 - 0.02)
    p.done()
    c.done(0.002)

    p = Part("Side walls")
    p.box((W - 0.2, 0.03, ROAD_Z), (W + 0.012, 13.02, 11.375), "paint_side")
    # Exposed side: slab bands carried round, panels divided by 12 mm paint grooves
    zs = [ROAD_Z, Z1B, Z1T, Z2B, Z2T, Z3B, Z3T, 11.375]
    for lo, hi in zip(zs, zs[1:]):
        band = hi - lo < 0.7 and hi < 11.2
        for y0, y1 in ((0.03, 4.4), (4.4, 8.8), (8.8, 13.02)):
            p.box((W + 0.012, y0 + 0.006, lo + 0.006), (W + 0.03, y1 - 0.006, hi - 0.006), "acp" if band else "paint_side")
    p.box((-0.02, 0.45, ROAD_Z), (0.2, 13.02, Z2B - 0.005), "paint")
    p.box((0, 0.6, Z2B + 0.2), (0.12, 5.2, Z2T + 0.75), "paint")
    p.done()


def ground_floor():
    p = Part("Stilt")
    p.box((0, GATE_Y - 0.12, -0.12), (W, 15, 0.0), "floor")
    p.box((0, GATE_Y, ROAD_Z - 0.2), (W, 15, -0.12), "concrete")
    p.box((0.2, 0.3, 0.0), (0.24, 13, Z1B), "inside")
    p.box((0.4, 0.0, Z1B - 0.28), (W - 0.4, 0.3, Z1B), "acp")
    for y in (4.9, 9.0):
        p.box((0.2, y, Z1B - 0.32), (W, y + 0.3, Z1B), "white")
    p.box((0.2, 14.8, 0), (W, 15, 2.2), "inside")
    p.box((6.3, 5.6, 0), (W - 0.2, 5.7, Z1B), "inside")   # rooms beyond the open bay
    p.box((6.2, 5.2, 0), (6.34, 13, Z1B), "inside")
    p.box((6.20, 0.6, Z1B - 0.3), (6.52, 4.9, Z1B), "white")
    p.box((6.18, 4.9, 0), (6.55, 5.3, Z1B), "white")
    for y in (1.6, 2.5, 6.0, 7.2):
        p.box((0.9, y, Z1B - 0.03), (5.6, y + 0.05, Z1B - 0.005), "cove")
    p.done()

    # Stilt columns wrapped in black granite with a steel reveal.
    p = Part("Columns clad in granite")
    for x0, x1, y1 in ((0.0, 0.40, 0.6), (6.18, 6.55, 0.6), (10.02, W, 0.6)):
        p.box((x0 + 0.012, -0.018, 0), (x1 - 0.012, y1, Z1B - 0.28), "acp_wood")
        for z0, z1 in ((0.0, 1.18), (1.19, 2.38), (2.39, Z1B - 0.28)):
            p.box((x0, -0.035, z0), (x1, y1 + 0.02, z1), "granite")
    p.done(0.003)

    # Right-hand bay: left open to the front, with light grooved walls.
    p = Part("Open right bay")
    p.box((W - 0.2, -PR + 0.2, 0), (W - 0.02, 0, LOW_WALL_H + 0.73), "tile_dark")
    grooved(p, 6.56, W - 0.2, 0.0, Z1B, 5.6)
    p.done()
    light("Right bay light", "AREA", (8.4, 3.6, 3.2), 190 if NIGHT else 90, aim=(8.4, 4.4, 0), size=2.4)
    light("Stilt light", "AREA", (3.2, 3.0, 3.1), 190 if NIGHT else 70, (1.0, 0.84, 0.66), aim=(3.2, 3, 0), size=3.0)
    light("Stilt light rear", "AREA", (3.2, 9.0, 3.1), 150 if NIGHT else 60, (1.0, 0.84, 0.66), aim=(3.2, 9, 0), size=3.0)

    for x, y in ((1.1, -0.45), (3.25, -0.46), (5.3, -0.75), (7.33, -0.8), (9.52, -0.8)):
        downlight(x, y, Z1B)


def feature_block():
    """The highlight of the front: flexi stone, floor to floor, split by a linear light on a teak band."""
    p = Part("Feature block core")
    p.box((XB0 + 0.03, -PB + 0.03, Z1B - 0.005), (XB1 - 0.03, 1.9, Z2T), "acp_wood")
    p.done()
    y, z0, z1 = -PB, Z1B - 0.012, Z2T - 0.02
    mid, band, led = (XB0 - 0.03 + XB1) / 2, 0.30, 0.028        # centre line, half band, half light
    p = Part("Feature block - flexi stone")
    panels(p, XB0 - 0.03, mid - band, z0, z1, y, 1.2, 1.0, "flexi", t=0.06, joint=0.012)
    panels(p, mid + band, XB1, z0, z1, y, 1.2, 1.0, "flexi", t=0.06, joint=0.012)
    side_panels(p, XB0, -1, -PB, 0.4, z0, z1, 1.6, 1.0, "flexi", t=0.03)
    side_panels(p, XB0, -1, 1.15, 1.75, Z1T, Z2B, 1.6, 1.0, "flexi", t=0.03)
    side_panels(p, XB1, 1, -PB, 0.45, Z1T - 0.3, Z2B, 1.7, 1.0, "flexi", t=0.03)
    p.done(0.002)
    p = Part("Feature block - teak band")
    for a, b in ((mid - band + 0.012, mid - led - 0.012), (mid + led + 0.012, mid + band - 0.012)):
        flutes(p, a, b, z0, z1, y + 0.012)
    p.done()
    p = Part("Linear light")
    for s in (-1, 1):
        a, b = sorted((mid + s * led, mid + s * (led + 0.012)))
        p.box((a, y - 0.045, z0), (b, y + 0.03, z1), "black")
    p.box((mid - led, y - 0.03, z0 + 0.03), (mid + led, y + 0.03, z1 - 0.03), "slit")
    p.done()
    p = Part("Block side window")
    p.box((XB0 - 0.04, 0.4, Z1T + 0.75), (XB0 + 0.02, 1.15, Z2B - 0.95), "black")
    p.box((XB0 - 0.02, 0.4, Z2B - 0.95), (XB0 + 0.02, 1.15, Z2B), "paint")
    p.box((XB0 - 0.02, 0.4, Z1B), (XB0 + 0.02, 1.15, Z1T + 0.75), "paint")
    p.done()


def first_floor():
    floor, top = Z1B + 0.2, Z2B
    # Right-hand recess: door and window (master bedroom), window seat, shower-room window.
    doors = (4.55, 6.12, floor, 5.93)
    seat = (6.58, 8.30, floor + 0.05, 5.93)
    small = (8.51, 9.28, 5.05, 5.95)
    p = Part("First floor walls")
    wall(p, XB1, 6.18, floor, top, 0.45, [doors])
    wall(p, 6.30, W, floor, top, 0.0, [seat, small])
    p.box((6.18, -0.05, floor), (6.42, 0.65, top), "paint")
    p.box((10.0, -0.22, floor), (10.38, 0.02, top), "paint")
    p.box((XB1, 4.4, floor), (W, 4.5, top), "inside")
    p.box((8.40, 0.2, floor), (8.45, 4.4, top), "inside")
    # Left-hand veranda (kids' room)
    p.box((0.0, -0.18, floor), (0.38, 0.45, top), "paint")
    p.box((0.38, -0.02, top - 0.36), (XB0, 0.25, top), "paint")
    kids = (0.42, 1.95, floor, 5.93)
    wall(p, 0.2, XB0, floor, top, 1.75, [kids])
    p.box((0.2, 4.4, floor), (XB0 + 1.8, 4.5, top), "inside")
    p.done()

    p = Part("Light grooved walls - first floor")
    grooved(p, XB1 + 0.035, 6.17, floor, top, 0.45, [doors])
    grooved(p, 6.43, 9.99, floor, top, 0.0, [seat, small])
    grooved(p, 0.22, XB0 - 0.04, floor, top, 1.75, [kids])
    p.done()
    glazing("Master bedroom doors", *doors, 0.50, 2)
    glazing("Window seat", *seat, 0.05, 2)
    glazing("Shower room window", *small, 0.05, 1, curtain=False)
    glazing("Kids room doors", *kids, 1.80, 2)
    p = Part("Frosted panel")
    p.box((8.53, 0.16, 5.05), (9.26, 0.18, 5.95), "sheer")
    p.done()
    for x, y in ((1.08, -0.34), (4.99, -0.82), (6.2, -0.86), (7.32, -0.86), (8.41, -0.87), (9.62, -0.89)):
        downlight(x, y, Z2B)
    e = 1.0 if NIGHT else 0.45
    light("Bedroom light", "AREA", (6.4, 2.4, 6.6), 130 * e, aim=(6.4, 2.4, 0), size=1.8)
    light("Shower room light", "AREA", (9.2, 1.6, 6.6), 40 * e, aim=(9.2, 1.6, 0), size=0.8)
    light("Kids room light", "AREA", (1.3, 3.1, 6.6), 90 * e, aim=(1.3, 3.1, 0), size=1.4)


def terrace_floor():
    """Open terrace on the left under the roof slab, room on the right."""
    floor, top = Z2B + 0.2, Z3B
    p = Part("Terrace structure")
    p.box((0.05, -0.22, floor), (0.42, 0.25, top), "paint")
    p.box((0.42, -0.05, top - 0.36), (4.6, 0.2, top), "paint")
    glass, door = (5.0, 7.6, floor, 9.55), (8.62, 9.40, floor, 9.55)
    wall(p, 4.6, XS, floor, top, 0.0, [glass])
    wall(p, XS, W, floor, 11.38, 0.0, [door])
    p.box((4.6, 0.2, floor), (4.8, 5, top), "paint")
    p.box((XS, 0.0, Z3B), (XS + 0.02, 5, Z3T - 0.02), "paint")
    p.box((W - 0.22, 0.2, 11.375), (W + 0.04, 13.04, 11.43), "granite")
    p.box((XS, -0.03, 11.38), (W + 0.04, 0.24, 11.432), "granite")
    p.box((4.8, 4.4, floor), (W, 4.5, top), "inside")
    p.box((XS, 0.2, top), (W, 5, top + 0.15), "white")
    p.done()
    p = Part("Light grooved walls - terrace")
    grooved(p, 4.62, XS, floor, top, 0.0, [glass])
    grooved(p, XS + 0.03, 10.03, floor, 11.38, 0.0, [door])
    p.done()
    p = Part("Terrace column")
    p.box((10.03, -0.2, floor), (10.36, 0.02, 11.62), "acp")
    p.done(0.004)
    glazing("Terrace room doors", *glass, 0.05, 3)
    glazing("Terrace side door", *door, 0.05, 1, curtain=False)
    for x, y in ((1.28, -0.25), (4.37, -0.2), (5.92, -0.28), (7.42, -0.32)):
        downlight(x, y, Z3B)
    light("Terrace room light", "AREA", (6.6, 2.4, 10.2), 130 * (1.0 if NIGHT else 0.45), aim=(6.6, 2.4, 0), size=1.8)


# --- existing railing ------------------------------------------------------
def railing(name, pts, z, ends=(True, True)):
    """Double top rail, bottom rail, and rectangles alternating with straight bars, as fitted on site."""
    p = Part(name, RAILS)

    def bar(o, d, s0, s1, z0, z1, t):
        n = Vector((-d.y, d.x, 0)) * (t / 2)
        a, b = o + d * s0, o + d * s1
        q = [Vector((v.x, v.y, z0)) for v in (a - n, b - n, b + n, a + n)]
        p.prism(q, (0, 0, z1 - z0), "rail")

    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        o, d = Vector((xa, ya, 0)), Vector((xb - xa, yb - ya, 0))
        length = d.length
        d.normalize()
        bar(o, d, -0.025, length + 0.025, z + RAIL_H - 0.04, z + RAIL_H, 0.06)
        bar(o, d, 0, length, z + RAIL_H - 0.135, z + RAIL_H - 0.105, 0.03)
        bar(o, d, 0, length, z + 0.05, z + 0.08, 0.03)
        bays = max(1, round(length / 1.42))
        bw = length / bays
        for i in range(bays + 1):
            s = min(max(i * bw, 0.02), length - 0.02)
            bar(o, d, s - 0.02, s + 0.02, z, z + RAIL_H - 0.04, 0.04)
        lo, hi = z + 0.08, z + RAIL_H - 0.135
        for i in range(bays):
            n = max(1, round(bw / 0.232))
            pitch = bw / n
            for k in range(n):
                c = i * bw + (k + 0.5) * pitch
                if k:
                    bar(o, d, c - pitch / 2 - 0.006, c - pitch / 2 + 0.006, lo, hi, 0.012)
                r0, r1, hw = lo + 0.075, hi - 0.075, 0.048
                bar(o, d, c - 0.006, c + 0.006, lo, r0, 0.012)
                bar(o, d, c - 0.006, c + 0.006, r1, hi, 0.012)
                bar(o, d, c - hw, c - hw + 0.012, r0, r1, 0.012)
                bar(o, d, c + hw - 0.012, c + hw, r0, r1, 0.012)
                bar(o, d, c - hw, c + hw, r0, r0 + 0.012, 0.012)
                bar(o, d, c - hw, c + hw, r1 - 0.012, r1, 0.012)
    p.done()


def railings():
    i = 0.05
    z = Z1T + 0.005
    railing("Railing - first floor left", [(i, -0.2), (i, -PL + i), (XB0 - 0.05, -PL + i)], z)
    railing("Railing - first floor right", [(XR0 + i, -PB - 0.06), (XR0 + i, -PR + i), (W - i, -PR + i), (W - i, -0.02)], z)
    z = Z2T + 0.005
    railing("Railing - terrace", [(i, -0.24), (i, -PL + i), (XB0 + i, -PL + i), (XB0 + i, -PB + i), (XR0 + i, -PB + i),
                                  (XR0 + i, -PR + i), (W - i, -PR + i), (W - i, -0.02)], z)
    railing("Railing - roof", [(i, 0.15), (i, -PT + i), (XS - i, -PT + i), (XS - i, 4.9)], Z3T + 0.005)


# --- compound wall, gates, steps -------------------------------------------
def compound():
    y0, y1 = GATE_Y, GATE_Y + 0.23
    p = Part("Compound wall core", GATES)
    for x0, x1 in PIERS:
        p.box((x0 + 0.02, y0 + 0.02, ROAD_Z), (x1 - 0.02, y1 - 0.02, PIER_H - 0.02), "acp_wood")
    p.box((PIERS[1][1], y0 + 0.02, ROAD_Z), (PIERS[2][0], y1 - 0.02, LOW_WALL_H - 0.03), "acp_wood")
    p.done()

    p = Part("Piers - black granite", GATES)
    for k, (x0, x1) in enumerate(PIERS):
        rows = (ROAD_Z, 0.1, 0.98, PIER_H)
        for a, b in zip(rows, rows[1:]):
            p.box((x0, y0 - 0.02, a + 0.003), (x1, y1 + 0.02, b - 0.003), "granite")
        p.box((x0 - 0.03, y0 - 0.05, PIER_H), (x1 + (0.03 if k < 2 else 0), y1 + 0.05, PIER_H + 0.045), "granite")
    p.done(0.004)

    # Low wall: granite skirting, two courses of 1200 x 400 tile, steel inlay, granite coping with a light under it.
    a, b = PIERS[1][1], PIERS[2][0]
    p = Part("Low wall - tile", GATES)
    panels(p, a, b, -0.28, 0.20, y0 + 0.02, 1.02, 0.48, "tile", joint=0.004, t=0.022)
    panels(p, a, b, 0.215, LOW_WALL_H - 0.07, y0 + 0.02, 1.02, 0.44, "tile", joint=0.004, t=0.022)
    p.box((a, y1 - 0.02, 0.0), (b, y1, LOW_WALL_H - 0.05), "tile")
    p.done(0.0015)
    p = Part("Low wall - granite skirting, coping and inlay", GATES)
    p.box((a, y0 - 0.02, ROAD_Z), (b, y0 + 0.02, -0.285), "granite")
    p.box((a, y0 - 0.055, LOW_WALL_H - 0.04), (b, y1 + 0.05, LOW_WALL_H), "granite")
    p.box((a, y0 - 0.004, 0.2), (b, y0 + 0.02, 0.215), "steel")
    p.box((a + 0.02, y0 - 0.03, LOW_WALL_H - 0.052), (b - 0.02, y0 - 0.015, LOW_WALL_H - 0.04), "strip")
    p.done(0.002)

    # Existing meter position on the right-hand end, housed in a neat box.
    p = Part("Electric meter box", GATES)
    p.box((9.63, y0 - 0.10, 0.16), (9.99, y0, 0.60), "black")
    p.box((9.68, y0 - 0.104, 0.30), (9.94, y0 - 0.10, 0.54), "glass")
    p.done(0.004)

    # Lamps on the conduit points already left in the piers.
    p = Part("Pier lamps", GATES)
    for x, z in ((4.23, 1.28), (6.44, 1.28)):
        p.box((x - 0.05, y0 - 0.095, z - 0.17), (x + 0.05, y0 - 0.02, z + 0.17), "black")
        p.box((x - 0.035, y0 - 0.085, z - 0.178), (x + 0.035, y0 - 0.03, z - 0.17), "lamp")
        p.box((x - 0.035, y0 - 0.085, z + 0.17), (x + 0.035, y0 - 0.03, z + 0.178), "lamp")
        for up in (-1, 1):
            light("Pier wash", "SPOT", (x, y0 - 0.075, z + up * 0.19), 16 if NIGHT else 5,
                  aim=(x, y0 - 0.02, z + up * 1.2), spot_size=1.5, spot_blend=0.9, shadow_soft_size=0.02)
    for x, y in ((3.95, GATE_Y + 0.115), (6.05, GATE_Y + 0.115), (10.29, GATE_Y + 0.115)):
        z = PIER_H + 0.045
        p.box((x - 0.085, y - 0.085, z), (x + 0.085, y + 0.085, z + 0.03), "black")
        p.box((x - 0.065, y - 0.065, z + 0.03), (x + 0.065, y + 0.065, z + 0.24), "lamp")
        p.box((x - 0.095, y - 0.095, z + 0.24), (x + 0.095, y + 0.095, z + 0.27), "black")
        for sx in (-1, 1):
            for sy in (-1, 1):
                p.box((x + sx * 0.078 - 0.008, y + sy * 0.078 - 0.008, z + 0.03),
                      (x + sx * 0.078 + 0.008, y + sy * 0.078 + 0.008, z + 0.24), "black")
    p.done()

    # Side boundary walls keep their existing dark tile; ramp-side pier finished to match.
    p = Part("Side boundary walls", GATES)
    p.box((-0.2, GATE_Y, ROAD_Z), (0.0, 0.4, 1.45), "concrete")
    side_panels(p, 0.0, 1, GATE_Y + 0.25, -0.05, 0.0, 1.45, 1.2, 0.72, "tile_dark")
    p.box((W, GATE_Y + 0.0, ROAD_Z), (W + 0.18, 0.0, 1.45), "paint_side")
    side_panels(p, W, -1, GATE_Y + 0.25, -0.05, 0.0, 1.45, 1.2, 0.72, "tile_dark")
    p.box((-0.22, GATE_Y, 1.45), (0.03, 0.4, 1.49), "granite")
    p.box((W - 0.02, GATE_Y + 0.24, 1.45), (W + 0.2, 0.0, 1.49), "granite")
    p.box((-0.2, GATE_Y - 0.03, ROAD_Z), (0.36, GATE_Y + 0.23, 1.6), "granite")
    p.done(0.003)


def gate(name, x0, x1, handle):
    """Black MS frame with horizontal WPC slats and one steel accent."""
    p = Part(name, GATES)
    y, z0, z1, f = GATE_Y + 0.09, 0.05, 1.68, 0.05
    for a, b in ((x0, x0 + f), (x1 - f, x1)):
        p.box((a, y, z0), (b, y + 0.05, z1), "black")
    for a, b in ((z0, z0 + f), (z1 - f, z1)):
        p.box((x0 + f, y, a), (x1 - f, y + 0.05, b), "black")
    z, step = z0 + f + 0.012, 0.1085
    while z + 0.09 < z1 - f:
        p.box((x0 + f, y + 0.012, z), (x1 - f, y + 0.036, z + 0.096), "wpc_h")
        z += step
    v = x0 + 0.16 if handle > 0 else x1 - 0.16
    p.box((v - 0.035, y - 0.006, z0 + f), (v + 0.035, y + 0.045, z1 - f), "black")
    h = x1 - 0.10 if handle > 0 else x0 + 0.10
    p.tube((h, y - 0.05, 0.75), (h, y - 0.05, 1.2), 0.013, 0.013, "steel")
    for zz in (0.8, 1.15):
        p.tube((h, y - 0.05, zz), (h, y, zz), 0.009, 0.009, "steel", 8)
    p.done(0.002)


def approach():
    # Ramp to the parking gate
    p = Part("Ramp - cobble paver", GATES)
    top, foot, y0, y1 = -0.01, ROAD_Z + 0.02, GATE_Y - 0.12, -5.72
    p.prism([(0.12, y0, top), (0.12, y1, foot), (0.12, y1, foot - 0.4), (0.12, y0, foot - 0.4)], (3.33, 0, 0), "cobble")
    p.done()
    p = Part("Ramp and step edging - black granite", GATES)
    for x in (0.0, 3.45):
        p.prism([(x, y0, top + 0.03), (x, y1, foot + 0.03), (x, y1, foot - 0.4), (x, y0, foot - 0.4)], (0.12, 0, 0), "granite")
    p.box((0.0, y0, -0.12), (3.57, GATE_Y, 0.004), "granite")
    p.done(0.004)

    # Seven existing steps, now flamed grey granite with a black nosing and a light under each
    x0, x1, n = 4.49, 6.16, 7
    rise, run = -ROAD_Z / n, 0.36
    p, q = Part("Steps - flamed granite", GATES), Part("Step lights", GATES)
    for k in range(n):
        z, y = -rise * k, GATE_Y - 0.10 - run * k
        p.box((x0, y - run - 0.03, z - 0.03), (x1, y + 0.02, z), "granite_grey")
        p.box((x0 + 0.01, y - run, ROAD_Z - 0.1), (x1 - 0.01, y + 0.02, z - 0.03), "granite")
        q.box((x0 + 0.08, y - run - 0.012, z - 0.04), (x1 - 0.08, y - run - 0.002, z - 0.031), "strip")
    p.box((x0, GATE_Y - 0.12, -0.03), (x1, GATE_Y + 0.25, 0.004), "granite_grey")
    p.done(0.004)
    q.done()

    # Planting strip in front of the low wall; the existing chamber cover stays accessible.
    p = Part("Planting strip", GARDEN)
    ys, xe = -5.55, W + 0.02
    p.box((6.2, ys - 0.14, ROAD_Z - 0.1), (xe, ys, ROAD_Z + 0.17), "granite_grey")
    p.box((xe - 0.14, ys, ROAD_Z - 0.1), (xe, GATE_Y - 0.03, ROAD_Z + 0.17), "granite_grey")
    p.box((6.2, ys, ROAD_Z - 0.1), (6.34, GATE_Y - 0.03, ROAD_Z + 0.17), "granite_grey")
    p.box((6.34, ys, ROAD_Z - 0.1), (xe - 0.14, GATE_Y - 0.03, ROAD_Z + 0.10), "lawn")
    p.box((6.34, -3.75, ROAD_Z - 0.1), (xe - 0.14, GATE_Y - 0.03, ROAD_Z + 0.125), "soil")
    p.tube((9.75, -4.85, ROAD_Z), (9.75, -4.85, ROAD_Z + 0.15), 0.43, 0.43, "granite_grey", 40)
    p.tube((9.75, -4.85, ROAD_Z + 0.15), (9.75, -4.85, ROAD_Z + 0.153), 0.36, 0.36, "concrete", 40)
    p.box((3.56, -5.2, ROAD_Z - 0.1), (4.50, GATE_Y - 0.03, ROAD_Z + 0.14), "soil")
    p.box((3.57, -5.32, ROAD_Z - 0.1), (4.48, -5.2, ROAD_Z + 0.2), "granite_grey")
    p.done(0.004)


# --- planting --------------------------------------------------------------
def tube_path(part, pts, radii, key, sides=14, rough=0.0):
    """A continuous bent tube, used for trunks and limbs."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, (p, r) in enumerate(zip(pts, radii)):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = d.cross(Vector((0.3, 1, 0.1))).normalized()
        up = d.cross(side)
        ring = []
        for k in range(sides):
            t = 2 * math.pi * k / sides
            rr = r * (1 + rough * (math.sin(3 * t + i * 0.5) * 0.5 + random.uniform(-0.5, 0.5)))
            ring.append(part.bm.verts.new(p + (side * math.cos(t) + up * math.sin(t)) * rr))
        rings.append(ring)
    slot = part.slot(key)
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            f = part.bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
            f.smooth, f.material_index = True, slot
    for ring in (rings[0][::-1], rings[-1]):
        part.bm.faces.new(ring).material_index = slot


def smooth_path(pts, radii, steps=5):
    """Catmull-Rom through the given points."""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out, rad = [], []
    for i in range(1, len(P) - 2):
        for s in range(steps):
            t = s / steps
            out.append(0.5 * ((2 * P[i]) + (P[i + 1] - P[i - 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t
                              + (3 * P[i] - P[i - 1] - 3 * P[i + 1] + P[i + 2]) * t ** 3))
            rad.append(radii[i - 1] + (radii[i] - radii[i - 1]) * t)
    return out + [P[-2]], rad + [radii[-1]]


def frond(part, base, direction, length, leaflet, pairs, droop, key):
    """A pinnate leaf: paired leaflets along a stalk that bends under its own weight."""
    d = Vector(direction).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
    p, step = Vector(base), length / pairs
    slot = part.slot(key)
    for i in range(pairs):
        d = (d + Vector((0, 0, -droop / pairs))).normalized()
        p = p + d * step
        size = leaflet * (0.65 + 0.6 * math.sin(math.pi * (i + 0.8) / (pairs + 0.8)))
        for s in (-1, 1):
            out = (side * s * 0.85 + d * 0.62 + Vector((0, 0, random.uniform(-0.35, 0.05)))).normalized()
            wide = out.cross(Vector((0, 0, 1)) + side * random.uniform(-0.6, 0.6)).normalized() * size * 0.15
            a, b = p, p + out * size
            m = p + out * size * 0.42
            part.bm.faces.new([part.bm.verts.new(v) for v in (a, m - wide, b, m + wide)]).material_index = slot


# The neem as it stands on site, placed from the photographs: each limb is (points, radii)
NEEM_LIMBS = [
    ([(3.96, -3.92, -0.65), (3.98, -3.90, -0.25), (4.03, -3.88, 0.5), (4.10, -3.86, 1.3), (4.18, -3.86, 2.0), (4.22, -3.90, 2.6), (4.14, -4.05, 3.3),
      (4.10, -4.35, 4.3), (4.10, -4.65, 5.4), (4.20, -4.92, 6.45), (4.12, -5.02, 7.2), (4.00, -5.12, 8.3), (3.94, -5.22, 9.6), (3.84, -5.35, 11.2), (3.80, -5.45, 13.0)],
     [0.36, 0.30, 0.245, 0.225, 0.225, 0.22, 0.165, 0.145, 0.135, 0.13, 0.10, 0.085, 0.07, 0.045, 0.015]),
    ([(4.20, -3.85, 2.35), (4.42, -3.88, 3.1), (4.78, -3.95, 4.0), (5.20, -4.02, 5.0), (5.62, -4.05, 6.1), (5.98, -4.06, 7.38)], [0.20, 0.155, 0.13, 0.115, 0.10, 0.085]),
    ([(5.05, -4.0, 4.65), (5.55, -3.85, 5.2), (6.15, -3.75, 5.75), (6.75, -3.7, 6.2)], [0.105, 0.085, 0.07, 0.035]),
    ([(4.22, -3.86, 2.15), (4.48, -3.66, 2.45), (4.74, -3.46, 2.78)], [0.15, 0.115, 0.10]),
    ([(4.10, -4.1, 3.5), (3.55, -3.8, 4.6), (2.95, -3.4, 5.9), (2.55, -3.1, 6.7), (2.18, -2.80, 7.75)], [0.13, 0.11, 0.095, 0.085, 0.07]),
    ([(4.10, -4.30, 4.1), (3.86, -4.35, 5.1), (3.72, -4.45, 6.0), (3.66, -4.5, 6.75)], [0.115, 0.10, 0.09, 0.08]),
    ([(4.20, -4.92, 6.40), (4.42, -4.93, 6.65), (4.50, -4.97, 6.95)], [0.075, 0.06, 0.055]),
    ([(4.20, -4.92, 6.38), (4.10, -4.95, 6.55), (4.02, -5.03, 6.75)], [0.06, 0.05, 0.045]),
    ([(4.30, -4.87, 6.5), (4.75, -4.95, 7.1), (5.0, -5.0, 7.9), (5.12, -4.95, 8.4)], [0.022, 0.014, 0.010, 0.004]),
    ([(4.02, -5.2, 8.6), (3.45, -5.25, 9.0), (2.75, -5.25, 9.35), (2.1, -5.25, 9.5)], [0.045, 0.032, 0.02, 0.008]),
    ([(4.00, -5.25, 9.2), (4.55, -5.35, 9.8), (5.2, -5.35, 10.5), (5.7, -5.35, 11.2)], [0.045, 0.034, 0.022, 0.008]),
    ([(3.95, -5.35, 10.2), (3.4, -5.65, 11.0), (2.8, -5.85, 11.9)], [0.04, 0.028, 0.01]),
    ([(3.92, -5.35, 10.6), (4.3, -4.95, 11.5), (4.7, -4.9, 12.5)], [0.04, 0.026, 0.01]),
]
# Leafy zones: centre, radius, number of twigs
NEEM_ZONES = [((4.0, -4.55, 5.2), (1.05, 0.8, 1.0), 42), ((5.2, -4.05, 5.6), (1.25, 0.95, 1.1), 54), ((6.4, -3.75, 6.1), (0.85, 0.6, 0.5), 26),
         ((2.9, -3.8, 5.1), (1.15, 0.9, 1.05), 44), ((4.15, -4.1, 3.5), (0.9, 0.7, 0.6), 24), ((4.6, -4.4, 6.4), (0.9, 0.6, 0.6), 18),
         ((3.3, -5.2, 9.6), (1.7, 1.0, 0.7), 40), ((5.1, -5.25, 10.3), (1.4, 1.1, 1.1), 60), ((3.9, -5.4, 11.7), (1.9, 1.5, 1.2), 110),
         ((2.7, -5.6, 11.2), (1.3, 1.1, 1.0), 54), ((4.1, -5.3, 13.1), (1.5, 1.3, 0.8), 60)]


def neem_tree():
    """The street tree as it stands: forked trunk leaning to the road, lopped limbs, a tall airy top."""
    p = Part("Neem - trunk and limbs", TREE)
    spine = []
    for n, (pts, radii) in enumerate(NEEM_LIMBS):
        path, rad = smooth_path(pts, radii)
        tube_path(p, path, rad, "bark", 28 if n < 2 else 18, 0.10)
        spine += path[2:] if n else path[14:]
    leaves = Part("Neem - foliage", TREE)
    for c, r, count in NEEM_ZONES:
        for _ in range(int(count * CROWN)):
            v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized() * random.random() ** 0.4
            tip = Vector(c) + Vector((v.x * r[0], v.y * r[1], v.z * r[2]))
            root = min(spine, key=lambda s: (s - tip).length + 0.5 * max(0, s.z - tip.z))
            mid = (root + tip) / 2 + Vector((random.uniform(-.12, .12), random.uniform(-.12, .12), 0.18))
            path, rad = smooth_path([root, mid, tip], [0.018, 0.011, 0.004], 6)
            tube_path(p, path, rad, "bark", 5)
            for k in range(11):
                at = path[-1 - k % 8]
                t = random.uniform(0, 6.28)
                frond(leaves, at, (math.cos(t), math.sin(t), random.uniform(-0.2, 0.6)),
                      random.uniform(0.30, 0.48), 0.088, 9, random.uniform(1.3, 2.6), "neem")
    p.done()
    leaves.done()


def leaf_ball(part, centre, radius, count, size, key):
    slot = part.slot(key)
    for _ in range(count):
        d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
        pos = Vector(centre) + d * radius * random.uniform(0.6, 1.04)
        q = (d + Vector((random.uniform(-.8, .8), random.uniform(-.8, .8), random.uniform(-.3, .9)))).to_track_quat("Z", "Y")
        q = q @ Matrix.Rotation(random.uniform(0, 6.3), 3, "Z").to_quaternion()
        s = size * random.uniform(0.7, 1.3)
        part.bm.faces.new([part.bm.verts.new(pos + q @ Vector(c)) for c in
                           ((0, -s, 0), (s * .5, 0, s * .12), (0, s, 0), (-s * .5, 0, s * .12))]).material_index = slot


def palm(name, x, y, z, height, pot=True, col=None):
    """Potted areca palm."""
    p = Part(name, col or GARDEN)
    if pot:
        p.prism([(x - .16, y - .16, z), (x + .16, y - .16, z), (x + .16, y + .16, z), (x - .16, y + .16, z)], (0, 0, 0.36), "pot")
        z += 0.36
    for k in range(17):
        t, lean = k * 2.4, random.uniform(0.12, 0.55)
        base = (x + 0.04 * math.cos(t), y + 0.04 * math.sin(t), z)
        d = Vector((math.cos(t) * lean, math.sin(t) * lean, 1)).normalized()
        stem = height * random.uniform(0.25, 0.42)
        top = Vector(base) + d * stem
        p.tube(base, top, 0.008, 0.005, "palm", 6)
        frond(p, top, d, height * random.uniform(0.42, 0.58), height * 0.19, 17, random.uniform(0.9, 1.7), "palm")
    p.done()


def planting():
    neem_tree()
    p = Part("Shrubs in planting strip", GARDEN)
    x = 6.62
    while x < 9.35:
        r = random.uniform(0.20, 0.25)
        leaf_ball(p, (x, -3.42, ROAD_Z + 0.10 + r * 0.85), r, 1500, 0.024, "shrub")
        x += r * 1.75
    p.done()
    palm("Areca in strip", 6.75, -4.35, ROAD_Z + 0.08, 1.15, pot=False)
    palm("Areca by gate", 9.95, -3.85, ROAD_Z + 0.08, 1.25, pot=False)
    for name, a, b, z, h in (("Areca first floor", 9.95, -1.25, Z1B + 0.2, 1.1), ("Areca left balcony", 0.75, -0.35, Z1B + 0.2, 1.2),
                             ("Areca terrace 1", 9.9, -1.2, Z2B + 0.2, 1.1), ("Areca terrace 2", 3.9, 0.3, Z2B + 0.2, 1.5),
                             ("Areca terrace 3", 0.85, 0.6, Z2B + 0.2, 1.5), ("Areca roof", 7.9, 0.2, Z3B + 0.2, 1.1),
                             ("Areca right bay 1", 6.95, 1.45, 0.0, 1.5), ("Areca right bay 2", 9.85, 1.45, 0.0, 1.5),
                             ("Areca roof 2", 7.2, 0.3, Z3B + 0.2, 1.1)):
        palm(name, a, b, z, h)

    p = Part("Turf blades", GARDEN)
    slot = p.slot("grass")
    z = ROAD_Z + 0.095
    for _ in range(26000):
        x, y = random.uniform(6.36, W - 0.14), random.uniform(-5.53, -3.76)
        if (x - 9.75) ** 2 + (y + 4.85) ** 2 < 0.2:
            continue
        t, h, w = random.uniform(0, 6.3), random.uniform(0.03, 0.065), 0.004
        dx, dy = math.cos(t), math.sin(t)
        p.bm.faces.new([p.bm.verts.new(v) for v in ((x - dx * w, y - dy * w, z), (x + dx * w, y + dy * w, z),
                                                    (x - dy * 0.02, y + dx * 0.02, z + h))]).material_index = slot
    p.done()


# --- surroundings ----------------------------------------------------------
def surroundings():
    p = Part("Road and ground", CONTEXT)
    p.box((-70, -14.5, ROAD_Z - 0.3), (80, -5.72, ROAD_Z), "road")
    p.box((-70, -5.72, ROAD_Z - 0.3), (0.0, 80, ROAD_Z + 0.03), "dry")
    p.box((W + 0.0, -5.72, ROAD_Z - 0.3), (80, 80, ROAD_Z + 0.03), "dry")
    for k in range(-40, 50):
        if not -1 < k * 1.2 < W:
            p.box((k * 1.2, -5.86, ROAD_Z - 0.2), (k * 1.2 + 1.18, -5.72, ROAD_Z + 0.13), "concrete")
    p.box((0, -5.72, ROAD_Z - 0.3), (W, GATE_Y, ROAD_Z), "dry")
    p.box((0, 15, ROAD_Z - 0.3), (W, 80, ROAD_Z), "dry")
    p.box((-70, -60, ROAD_Z - 0.3), (80, -14.5, ROAD_Z + 0.12), "dry")
    p.done()

    # Simplified neighbours, kept quiet so they do not compete with the house.
    p = Part("Neighbour - left", CONTEXT)
    p.box((-9.6, 0.4, ROAD_Z), (-0.35, 14, 3.5), "paint")
    p.box((-9.6, 0.4, 3.5), (-0.9, 14, 6.9), "white")
    p.box((-9.8, -0.9, 3.3), (-0.3, 0.5, 3.62), "white")
    p.box((-9.8, -0.9, 6.8), (-0.8, 0.6, 7.1), "white")
    flutes(p, -3.0, -1.0, 3.7, 6.8, 0.4, pitch=0.12, width=0.06, depth=0.05)
    for x0, x1, z0, z1 in ((-5.6, -3.6, 3.75, 6.2), (-8.8, -6.6, 3.75, 6.2), (-7.5, -3.0, 0.1, 2.7)):
        p.box((x0, 0.33, z0), (x1, 0.42, z1), "black")
        p.box((x0 + .06, 0.32, z0 + .06), (x1 - .06, 0.335, z1 - .06), "tile_dark")
    p.box((-9.6, GATE_Y - 0.2, ROAD_Z), (-3.6, GATE_Y + 0.05, 1.35), "tile_dark")
    p.box((-3.55, GATE_Y - 0.15, ROAD_Z + .05), (-0.35, GATE_Y - 0.08, 1.7), "black")
    p.done()
    p = Part("Buildings beyond", CONTEXT)
    p.box((13.0, 9.0, ROAD_Z), (13.2, 30, 1.6), "concrete")
    p.box((W + 0.2, 26, ROAD_Z), (30, 26.2, 1.7), "concrete")
    for x0, x1, y0, h in ((19, 29, 27, 7.0), (30, 39, 17, 13.5), (41, 52, 24, 10.5), (-24, -11, 6, 7.2), (-38, -26, 9, 10.2)):
        p.box((x0, y0, ROAD_Z), (x1, y0 + 10, h), "paint" if x0 % 2 else "white")
        for lv in range(int(h // 3.4)):
            z = 0.9 + lv * 3.4
            p.box((x0 - .3, y0 - 1.0, z + 2.3), (x1 + .3, y0, z + 2.5), "white")
            for i in range(int((x1 - x0) // 3)):
                a = x0 + 0.8 + i * 3
                p.box((a, y0 - 0.05, z), (a + 1.6, y0 + 0.02, z + 1.7), "tile_dark")
                p.box((x0 - 0.05, y0 + 1 + i * 3, z), (x0 + 0.02, y0 + 2.6 + i * 3, z + 1.7), "tile_dark")
    p.done()

    t = Part("Background tree", CONTEXT)
    t.tube((0, 0, -0.3), (0.1, 0, 2.6), 0.2, 0.13, "bark")
    for k in range(46):
        a, up = k * 2.4, random.random()
        reach = 2.0 * math.sqrt(max(0.05, 1 - (2 * up - 0.85) ** 2 / 1.5)) * random.uniform(0.55, 1.1)
        c = (reach * math.cos(a), reach * math.sin(a), 2.9 + 3.3 * up)
        if k % 3 == 0:
            t.tube((0.1, 0, 2.4), c, 0.05, 0.015, "bark", 6)
        leaf_ball(t, c, random.uniform(0.35, 0.75), 900, 0.055, "neem")
    first = t.done()
    spots = [(-7.6, -4.5, 0.85), (-10.6, -4.6, 1.1), (-13, -4.4, 1.25), (-21, -4.8, 1.3), (14.5, 14, 1.0), (18, 19, 1.3),
             (24, 12, 1.1), (29, 6, 1.35), (38, 4, 1.4), (47, 8, 1.5), (13.5, 22, 1.2), (60, 5, 1.6), (-31, -5, 1.5),
             (-5, -31, 1.4), (3, -33, 1.5), (-13, -31, 1.6), (21, 32, 1.5), (27, 38, 1.7), (34, 33, 1.6), (41, 40, 1.9), (17, 45, 1.8),
             (52, 30, 1.9), (24, 24, 1.2), (-3, 24, 1.6), (4, 26, 1.7), (-9, 27, 1.8)]
    first.location, first.scale = (spots[0][0], spots[0][1], ROAD_Z), (spots[0][2],) * 3
    for i, (x, y, s) in enumerate(spots[1:], 2):
        ob = bpy.data.objects.new(f"Background tree {i}", first.data)
        ob.location, ob.scale, ob.rotation_euler = (x, y, ROAD_Z), (s,) * 3, (0, 0, i * 1.7)
        CONTEXT.objects.link(ob)
    # Houses across the road, only seen as reflections in the glass
    p = Part("Across the road", CONTEXT)
    for x in range(-24, 34, 11):
        p.box((x, -46, ROAD_Z), (x + 9.5, -38, 7.5), "paint")
    p.done()
    # Rough grass on the open plot and verges
    p = Part("Wild grass", CONTEXT)
    slot = p.slot("grass")
    for _ in range(1500):
        x, y = W + 0.5 + 26 * random.random() ** 1.4, random.uniform(-5.4, 24)
        if random.random() < 0.12:
            x, y = random.uniform(-14, -4), random.uniform(-5.5, -3.6)
        size = random.uniform(0.07, 0.26)
        for _ in range(22):
            t, h, w = random.uniform(0, 6.3), size * random.uniform(0.6, 1.4), 0.006
            cx, cy = x + random.gauss(0, size * 0.5), y + random.gauss(0, size * 0.5)
            dx, dy, lean = math.cos(t), math.sin(t), h * random.uniform(0.2, 0.7)
            p.bm.faces.new([p.bm.verts.new(v) for v in (
                (cx - dx * w, cy - dy * w, ROAD_Z + 0.02), (cx + dx * w, cy + dy * w, ROAD_Z + 0.02),
                (cx - dy * lean, cy + dx * lean, ROAD_Z + h))]).material_index = slot
    p.done()


# --- sky, sun, camera ------------------------------------------------------
def sky_and_sun():
    world = bpy.data.worlds.new("Sky - " + MOOD)
    world.use_nodes = True
    nt = world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    coord = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord, sep.inputs[0])
    # The house faces west, so the afternoon sun comes from the front, a little to the right (south).
    to_sun = Vector((0.55, -0.74, 0.62)).normalized()

    def calc(op, a, b):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for sock, v in zip(n.inputs, (a, b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                nt.links.new(v, sock)
        return n.outputs[0]

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    stops = ([(0.0, (0.62, 0.66, 0.70)), (0.08, (0.55, 0.65, 0.76)), (0.35, (0.24, 0.42, 0.66)), (1.0, (0.10, 0.24, 0.50))]
             if MOOD == "day" else
             [(0.0, (0.62, 0.34, 0.22)), (0.07, (0.46, 0.31, 0.30)), (0.22, (0.17, 0.20, 0.33)), (1.0, (0.030, 0.055, 0.14))])
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        cr.elements.new(pos).color = (*col, 1)
    nt.links.new(sep.outputs[2], ramp.inputs[0])

    # Clouds: noise on a flat layer overhead, thinning towards the horizon
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    h = calc("ADD", calc("MAXIMUM", sep.outputs[2], 0.0), 0.12)
    nt.links.new(calc("DIVIDE", sep.outputs[0], h), comb.inputs[0])
    nt.links.new(calc("DIVIDE", sep.outputs[1], h), comb.inputs[1])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.85, 11.0
    noise.inputs["Distortion"].default_value = 0.35
    nt.links.new(comb.outputs[0], noise.inputs["Vector"])
    mask = nt.nodes.new("ShaderNodeValToRGB")
    mask.color_ramp.elements[0].position, mask.color_ramp.elements[1].position = 0.46, 0.76
    mask.color_ramp.elements[1].color = (0.75, 0.75, 0.75, 1)
    nt.links.new(noise.outputs[0], mask.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(mask.outputs[0], mix.inputs[0])
    colour_in = [s for s in mix.inputs if s.type == "RGBA"]
    nt.links.new(ramp.outputs[0], colour_in[0])
    colour_in[1].default_value = (0.92, 0.91, 0.90, 1) if MOOD == "day" else (0.42, 0.27, 0.27, 1)
    nt.links.new([s for s in mix.outputs if s.type == "RGBA"][0], bg.inputs[0])
    bg.inputs["Strength"].default_value = 1.2 if MOOD == "day" else 0.85
    scene.world = world

    if MOOD == "dusk":  # garden up-lights on the neem, the block and the palms
        light("Neem up-light", "SPOT", (3.75, -5.0, ROAD_Z + 0.25), 170, aim=(4.2, -4.1, 6), spot_size=1.1, spot_blend=0.9)
        light("Block up-light", "SPOT", (2.9, -3.3, 1.75), 120, aim=(3.3, -1.25, 5.6), spot_size=1.1, spot_blend=0.9)
        for x in (6.9, 9.7):
            light("Planting light", "POINT", (x, -4.7, ROAD_Z + 0.3), 7, shadow_soft_size=0.05)
        light("Street light", "AREA", (18, -15, 8), 420, (1.0, 0.82, 0.6), aim=(9, -6, 0), size=1.0)

    if MOOD == "day":
        sun = light("Sun - late afternoon, west-south-west", "SUN", (20, -20, 20), 5.6, (1.0, 0.87, 0.70), angle=math.radians(0.8))
        sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()


CAMERAS = {  # name: (location, look-at, lens)
    "Hero from right": ((14.6, -13.6, 1.25), (5.5, 0, 5.25), 28),
    "Hero from left": ((-3.6, -13.8, 1.25), (4.9, 0, 5.25), 28),
    "Front": ((5.24, -17.5, 1.5), (5.24, 0, 5.3), 28),
    "Close up - gate and porch": ((9.0, -8.9, 1.05), (6.0, -1.5, 2.15), 25),
}


def cameras():
    for name, (loc, aim, lens) in CAMERAS.items():
        data = bpy.data.cameras.new(name)
        ob = bpy.data.objects.new(name, data)
        data.sensor_fit, data.sensor_width, data.lens = "HORIZONTAL", 36, lens
        # Architectural view: camera stays level so uprights stay vertical, and the frame is shifted up instead.
        d = Vector(aim) - Vector(loc)
        flat = Vector((d.x, d.y, 0))
        ob.location, ob.rotation_euler = loc, flat.to_track_quat("-Z", "Y").to_euler()
        data.shift_y = (d.z / flat.length) * lens / 36
        LIGHTS.objects.link(ob)
        if name == "Hero from right":
            scene.camera = ob
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 128
    scene.cycles.use_denoising = False  # some Linux builds have no denoiser
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1400
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0 if MOOD == "day" else 0.75


def build():
    structure()
    ground_floor()
    feature_block()
    first_floor()
    terrace_floor()
    railings()
    compound()
    gate("Parking gate - left leaf", 0.38, 2.0, 1)
    gate("Parking gate - right leaf", 2.01, 3.63, -1)
    gate("Entrance gate", 4.77, 5.88, 1)
    approach()
    planting()
    surroundings()
    sky_and_sun()
    cameras()
    DOWNLIGHTS.done()
    print("Built", SCENE, "-", MOOD, "-", len(scene.objects), "objects")


if __name__ == "__main__":
    build()
