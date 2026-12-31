"""Shared tools for finishing a room over its site photo: matched camera, the real view outside, lights, render.

Room axes, in feet: x to the right along the window wall, y into the photo (0 = face of that wall), z up.
The site photos are private and stay out of the repository; each room script takes the photo's path.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../villa_plan"))
import bpy  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import build_plan as bp  # noqa: E402
import luxury as lux  # noqa: E402
import numpy as np  # noqa: E402
from build_plan import CUT, FT  # noqa: E402
from mathutils import Matrix  # noqa: E402


def smooth_turned(turned):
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


def start(name, looks=None):
    lux.LIGHTS.clear()
    lux.PLACED.clear()
    lux.LOOK.update(looks or {})
    sc = bp.make_scene()
    sc.name = name
    for k, v in lux.LOOK.items():
        bp.FINISH[k] = (k, v[0], v[1], v[2] if len(v) > 2 else 0, None, v[4] if len(v) > 4 and v[4] else 1.0)
    bp.M = {k: lux.make_material(k) for k in lux.LOOK}
    return sc


def add_bevels():
    """Soft highlights on sharp edges, so joinery does not look cut from paper."""
    for m in bp.M.values():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        if b.inputs["Normal"].links or b.inputs["Emission Strength"].default_value or b.inputs["Alpha"].default_value < 1:
            continue
        v = nt.nodes.new("ShaderNodeBevel")
        v.samples, v.inputs[0].default_value = 3, 0.003
        nt.links.new(v.outputs[0], b.inputs["Normal"])


def finish(sc, zones):
    out = []
    for z in zones:
        out += [z.done(sc.collection), z.top.done(sc.collection) if z.top else None]
    models = {}
    for zone, _, name, pos, turn, scale in lux.PLACED:
        models[name] = models.get(name) or lux.load_model(name)
        o = bpy.data.objects.new(f"{zone} / {name}", models[name])
        o.location, o.rotation_euler, o.scale = [v * FT for v in pos], (0, 0, math.radians(turn)), (scale,) * 3
        sc.collection.objects.link(o)
    return [o for o in out if o]


def match_camera(sc, pose, width, height, photo_width=1280):
    """pose: x, y, z in feet, rotation matrix (rows: right, down, forward), focal length in photo pixels."""
    pos, rot, f = pose
    cam = bpy.data.cameras.new("Site photo camera")
    cam.sensor_width, cam.lens = 36, 36 * f / photo_width
    cam.clip_start = 0.02
    o = bpy.data.objects.new("Site photo camera", cam)
    r = np.array(rot)
    m = Matrix(np.stack([r[0], -r[1], -r[2]], 1).tolist()).to_4x4()
    m.translation = [v * FT for v in pos]
    o.matrix_world = m
    sc.collection.objects.link(o)
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, height, 100
    return o


def outside(sc, cam, image, faces, strength=1.0, name="Real view"):
    """The view in the photo, projected back from the camera on to simple surfaces: shows in glass and polished floor too."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    tc, sep, im, em, out = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeTexImage"), N("ShaderNodeEmission"), N("ShaderNodeOutputMaterial")
    tc.object = cam
    L(tc.outputs["Object"], sep.inputs[0])
    w, h = sc.render.resolution_x, sc.render.resolution_y
    k = cam.data.lens / cam.data.sensor_width
    comb = N("ShaderNodeCombineXYZ")
    for i, (axis, scale) in enumerate((("X", k), ("Y", k * w / h))):
        d = N("ShaderNodeMath")
        d.operation = "DIVIDE"
        L(sep.outputs[axis], d.inputs[0])
        L(sep.outputs["Z"], d.inputs[1])
        a = N("ShaderNodeMath")
        a.operation = "MULTIPLY_ADD"
        L(d.outputs[0], a.inputs[0])
        a.inputs[1].default_value, a.inputs[2].default_value = -scale, 0.5
        L(a.outputs[0], comb.inputs[i])
    im.image, im.extension, im.interpolation = bpy.data.images.load(image), "EXTEND", "Cubic"
    L(comb.outputs[0], im.inputs[0])
    L(im.outputs[0], em.inputs[0])
    em.inputs[1].default_value = strength
    L(em.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new(name)
    me.from_pydata([[c * FT for c in p] for f in faces for p in f], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(faces))])
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.visible_diffuse = o.visible_shadow = False                        # the window lights do the lighting
    return o


def lamp(sc, kind, pos, power, colour=(1, 0.80, 0.58), size=0.1, size_y=None, aim=None, spot=60, blend=0.6, camera=False):
    li = bpy.data.lights.new("Lamp", kind)
    li.energy, li.color = power, colour
    if kind == "SPOT":
        li.spot_size, li.spot_blend, li.shadow_soft_size = math.radians(spot), blend, size
    elif kind == "POINT":
        li.shadow_soft_size = size
    elif kind == "AREA":
        li.shape, li.size, li.size_y = "RECTANGLE", size, size_y or size
    o = bpy.data.objects.new("Lamp", li)
    o.location = [v * FT for v in pos]
    if aim:
        from mathutils import Vector
        o.rotation_euler = Vector(aim).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = camera
    o.visible_glossy = camera or kind != "AREA"
    sc.collection.objects.link(o)
    return o


def render(sc, out, samples, exposure=0.0, look="AgX - Medium High Contrast"):
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, 0.012
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.transmission_bounces = 10, 6, 5, 16, 6
    c.sample_clamp_indirect, c.blur_glossy = 5, 0.4
    c.caustics_reflective = c.caustics_refractive = False
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", look, exposure
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.abspath(out)
    bpy.ops.render.render(write_still=True, scene=sc.name)
