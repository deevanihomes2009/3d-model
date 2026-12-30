"""Eye-level walkthrough of the luxury model.

    python walkthrough.py scene  WORK             build the house as one building
    python walkthrough.py stills WORK OUT 0,3@.5  check pictures of given shots (and moments)
    python walkthrough.py keys   WORK [SHOT...]   path-traced key views along the route
    python walkthrough.py gaps   WORK [SHOT...]   find spots no key view sees and plan extra views for them (then run keys again)
    python walkthrough.py frames WORK OUT [SHOT..] all film frames, built from the key views
"""
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from walk_route import SHOTS, camera  # noqa: E402

FT, FPS = 0.3048, 24


def build_scene(work):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import luxury as lux
    from build_plan import SLAB1, STOREY, Build, plate
    house = lux.build(0)
    sc = house["scene"]
    z1 = STOREY[0]
    b = Build("roof and street")
    plate(b.at(), [(0, 0, 34.375, 65.25), (7.375, -2.625, 14.125, 0)], [], z1 + lux.H[1], z1 + lux.H[1] + 0.5, "out", "ceil")
    plate(b, [(-160, -10.6, -0.02, 160), (34.4, -10.6, 200, 160), (-0.02, 75.27, 34.4, 160), (-160, -14.5, 200, -10.6)], [], -0.7, -0.62, "parking", "slab")
    plate(b, [(-160, -44, 200, -14.5), (-160, -110, 200, -48)], [], -0.9, -0.8, "base", "slab")            # road and far side
    b.box(-160, -48, -0.8, 200, -44, -0.45, "parking")
    rnd = random.Random(4)
    x = -150
    while x < 190:                                                                                          # plain neighbouring houses
        w_, h_ = rnd.uniform(28, 42), rnd.choice((22, 24, 33))
        for y0, y1, face in ((-100, -56, -56), (92, 130, 92)) + (((2, 62, 2),) if x + w_ < -6 or x > 42 else ()):
            b.box(x, y0, -0.7, x + w_ - 4, y1, h_, rnd.choice(("out", "greige", "trim")))
            b.box(x - 0.6, min(y0, y1) - 0.8, h_, x + w_ - 3.4, max(y0, y1) + 0.8, h_ + 0.6, "slab")
            s = 1 if face == -56 else -1
            for lvl in range(int(h_ // 11)):
                for u in (0.12, 0.42, 0.7):
                    a = x + (w_ - 4) * u
                    b.box(a, face, 3 + lvl * 10.5, a + 5, face + s * 0.12, 8 + lvl * 10.5, "screen")
                    b.box(a - 0.4, face, 8.3 + lvl * 10.5, a + 5.4, face + s * 1.4, 8.6 + lvl * 10.5, "trim")
        x += w_
    b.done(house["cols"][0])
    # One mesh per room: walls, furniture and scanned pieces together
    groups = {}
    for fl in (0, 1):
        for name, (low, top) in house["objects"][fl].items():
            if name == "caps":
                bpy.data.objects.remove(low)
                continue
            groups[f"{fl} {name}"] = [o for o in (low, top) if o]
        for o in list(house["cols"][fl].objects):
            if " / " in o.name:
                groups[o.name.split(" / ")[0].replace(" (upper)", "")].append(o)
    groups["0 street"] = [bpy.data.objects["roof and street"]]
    tree = lux.load_model("plant.floor-tall")
    pot = [i for i, m in enumerate(tree.materials) if "pot" in m.name.lower() and "leaves" not in m.name.lower()]
    print("tree materials", [m.name for m in tree.materials], pot)
    keep = [p for p in tree.polygons if p.material_index in pot or p.center.z < 0.25]                                                    # leave the pot out
    bm = bmesh.new()
    bm.from_mesh(tree)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[p.index] for p in keep], context="FACES")
    bm.to_mesh(tree)
    bm.free()
    for i in range(16):
        o = bpy.data.objects.new("tree", tree)
        o.location = [v * FT for v in ((-70 + i * 11 + (i * 37 % 5), -46.5, -4.5) if i < 12 else ((-14, 62, 48, 66)[i - 12], -12.6, -4.5))]
        o.scale, o.rotation_euler = (4.6 + i % 3 * 0.7,) * 3, (0, 0, i * 2.1)
        house["cols"][0].objects.link(o)
        groups["0 street"].append(o)
    bpy.context.view_layer.update()
    dg = bpy.context.view_layer
    for name, obs in groups.items():
        if not obs:
            continue
        for o in obs:
            o.data = o.data.copy()
            o.data.transform(o.matrix_world)
            o.matrix_world.identity()
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs:
            o.hide_set(False)
            o.select_set(True)
        dg.objects.active = obs[0]
        if len(obs) > 1:
            bpy.ops.object.join()
        ob = dg.objects.active
        ob.name = name
        me = ob.data
        area = sum(p.area for p in me.polygons)
        ob["area"] = area
        print("zone", name, len(me.polygons), "faces", round(area), "m2", flush=True)
    for fl, kind, pos, power, size in lux.LIGHTS:
        li = bpy.data.lights.new("Lamp", kind)
        li.energy, li.color = power * 1.6, (1, 0.89, 0.76)
        ob = bpy.data.objects.new("Lamp", li)
        ob.location = [pos[0] * FT, pos[1] * FT, (pos[2] + STOREY[0] * fl) * FT]
        if kind == "SPOT":
            li.spot_size, li.spot_blend, li.shadow_soft_size = math.radians(size), 0.5, 0.04
        elif kind == "POINT":
            li.shadow_soft_size = size * FT
        else:
            li.size, li.size_y, li.shape = size, 0.12, "RECTANGLE"
        sc.collection.objects.link(ob)
    s = bpy.data.lights.new("Sun", "SUN")
    s.energy, s.angle, s.color = 5.0, 0.02, (1, 0.83, 0.62)
    o = bpy.data.objects.new("Sun", s)
    o.rotation_euler = (math.radians(54), 0, math.radians(-28))
    sc.collection.objects.link(o)
    w = bpy.data.worlds.new("Evening")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    geo, sep, ramp = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.nodes.remove(geo)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0.0, (1.0, 0.80, 0.62, 1), 0.55, (0.30, 0.47, 0.80, 1)
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.5
    c = bpy.data.cameras.new("Walk")
    c.lens, c.clip_start, c.clip_end = 19, 0.03, 300
    ob = bpy.data.objects.new("Walk", c)
    sc.collection.objects.link(ob)
    sc.camera = ob
    sc.render.engine = "CYCLES"
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.2
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, "scene.blend"))


def aim(sc, shot, t):
    e, l = camera(shot, t)
    sc.camera.location = Vector(e * FT)
    sc.camera.rotation_euler = (Vector(l * FT) - Vector(e * FT)).to_track_quat("-Z", "Y").to_euler()


def open_scene(work, name="scene.blend"):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(work, name))
    sc = bpy.data.scenes["Villa Floor Plans"]
    if bpy.context.window:
        bpy.context.window.scene = sc
    sc.render.use_persistent_data = True
    return sc


def stills(work, out, shots):
    sc = open_scene(work)
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = int(os.environ.get("SPP", 40)), True, 6
    sc.cycles.transparent_max_bounces, sc.cycles.sample_clamp_indirect = 12, 4
    w = int(os.environ.get("WIDTH", 768))
    sc.render.resolution_x, sc.render.resolution_y = w, w * 9 // 16
    for k in shots:
        s, t = (int(k.split("@")[0]), float(k.split("@")[1])) if "@" in k else (int(k), 0.5)
        aim(sc, s, t)
        sc.render.filepath = os.path.join(out, f"still_{s:02d}_{int(t * 100):03d}.png")
        a = time.time()
        bpy.ops.render.render(write_still=True, scene=sc.name)
        print("still", s, round(time.time() - a, 1), "s", flush=True)


def timeline():
    """[(shot, t)] for every frame of the film."""
    return [(k, i / (n - 1)) for k, s in enumerate(SHOTS) for n in [round(s[3] * FPS)] for i in range(n)]


def key_times(shot):
    """Key views: close enough together that neighbours see nearly the same surfaces."""
    p = [camera(shot, t) for t in np.linspace(0, 1, 60)]
    turn = sum(np.degrees(np.arccos(np.clip(np.dot(*[(b[1] - b[0]) / np.linalg.norm(b[1] - b[0]) for b in (u, v)]), -1, 1))) for u, v in zip(p, p[1:]))
    move = sum(np.linalg.norm(v[0] - u[0]) for u, v in zip(p, p[1:]))
    return np.linspace(0, 1, max(5, round(move / 2.3), round(turn / 13)) + 1)


def extra_times(work, shot):
    p = os.path.join(work, f"extra_{shot}.json")
    return json.load(open(p)) if os.path.exists(p) else []


def keys(work, shots):
    """Fully path-traced views along the route."""
    sc = open_scene(work)
    c = sc.cycles
    c.samples, c.use_denoising, c.use_adaptive_sampling, c.adaptive_threshold = int(os.environ.get("SPP", 11)), True, True, 0.04
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 4, 3, 3, 2, 10
    c.sample_clamp_indirect, c.sample_clamp_direct, c.caustics_reflective, c.caustics_refractive = 3, 12, False, False
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    for k in shots:
        views = [(f"k{k:02d}_{i:02d}", t) for i, t in enumerate(key_times(k))]
        views += [(f"x{k:02d}_{round(t * 1000):04d}", t) for t in extra_times(work, k)]
        for i, t in views:
            p = os.path.join(work, "keys", i + ".png")
            if os.path.exists(p):
                continue
            aim(sc, k, t)
            sc.render.filepath = p + ".part.png"
            a = time.time()
            bpy.ops.render.render(write_still=True, scene=sc.name)
            os.replace(p + ".part.png", p)
            print("key", k, i, round(time.time() - a, 1), "s", flush=True)


OFF = 500.0


def position_scene(work):
    """Same house, but every surface shows its own coordinates; glass and sheers are left out."""
    sc = open_scene(work)
    for o in list(sc.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o)
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        N, L = nt.nodes.new, nt.links.new
        b = next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)
        out = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL"), None)
        if not b or not out:
            continue
        g, add, em = N("ShaderNodeNewGeometry"), N("ShaderNodeVectorMath"), N("ShaderNodeEmission")
        add.inputs[1].default_value = (OFF,) * 3
        L(g.outputs["Position"], add.inputs[0])
        L(add.outputs[0], em.inputs[0])
        al = b.inputs["Alpha"]
        shade = em.outputs[0]
        if al.links or al.default_value < 0.3:                                     # sheers count as solid
            tr = N("ShaderNodeBsdfTransparent")
            if al.links:
                cut, mx = N("ShaderNodeMath"), N("ShaderNodeMixShader")
                cut.operation = "GREATER_THAN"
                cut.inputs[1].default_value = 0.5
                L(al.links[0].from_socket, cut.inputs[0])
                L(cut.outputs[0], mx.inputs[0])
                L(tr.outputs[0], mx.inputs[1])
                L(shade, mx.inputs[2])
                shade = mx.outputs[0]
            else:
                shade = tr.outputs[0]
        L(shade, out.inputs[0])
    nt = sc.world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc, mul = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY_ADD"
    mul.inputs[1].default_value, mul.inputs[2].default_value = (400,) * 3, (OFF,) * 3
    nt.links.new(tc.outputs["Generated"], mul.inputs[0])
    nt.links.new(mul.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1
    c = sc.cycles
    c.samples, c.use_denoising, c.use_adaptive_sampling, c.max_bounces, c.transparent_max_bounces = 1, False, False, 0, 24
    c.pixel_filter_type, c.sample_clamp_direct, c.sample_clamp_indirect = "BOX", 0, 0
    c.filter_width = 0.01
    sc.render.image_settings.file_format, sc.render.image_settings.color_depth = "OPEN_EXR", "32"
    sc.render.image_settings.exr_codec = "NONE"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    return sc


def positions(sc, shot, t, tmp):
    aim(sc, shot, t)
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True, scene=sc.name)
    im = bpy.data.images.load(tmp)
    w, h = im.size
    a = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    p = a.reshape(h, w, -1)[::-1, :, :3] - OFF
    sky = np.abs(np.linalg.norm(p, axis=-1) - 400) < 0.5
    return np.where(sky[..., None], p + np.float32(np.array(camera(shot, t)[0]) * FT), p)             # the sky moves along with the eye


def project(shot, t, p):
    """Pixel position of world points in the view at t (metres in, pixels out)."""
    e, l = (Vector(v * FT) for v in camera(shot, t))
    r = np.array((l - e).to_track_quat("-Z", "Y").to_matrix())
    q = (p - np.array(e)) @ r
    f = 19 / 36 * 1280
    z = np.minimum(q[..., 2], -1e-3)
    return 639.5 + f * q[..., 0] / -z, 359.5 - f * q[..., 1] / -z, q[..., 2] < -0.02


def seen(shot, t, view, P, near):
    """Which of the points P the view at t shows, given that view's own position picture."""
    x, y, front = project(shot, t, P)
    xi, yi = np.rint(x).astype(int), np.rint(y).astype(int)
    ok = front & (xi >= 0) & (xi < 1280) & (yi >= 0) & (yi < 720)
    xi, yi = np.clip(xi, 0, 1279), np.clip(yi, 0, 719)
    return ok & (np.linalg.norm(view[yi, xi] - P, axis=-1) < near), x, y, xi, yi


def gaps(work, shots, step=6, most=5, enough=600):
    """Choose extra key views, worst gap first, until no visible patch is left unseen."""
    from scipy.ndimage import binary_opening
    sc = position_scene(work)
    for k in shots:
        n, kt, tmp = round(SHOTS[k][3] * FPS), key_times(k), os.path.join(work, f"gap_{k}.exr")
        ts = [min(j, n - 1) / (n - 1) for j in range(0, n + step - 1, step)]
        P = [positions(sc, k, t, tmp) for t in ts]
        near = [0.02 + 0.012 * np.linalg.norm(p - np.array(camera(k, t)[0]) * FT, axis=-1) for p, t in zip(P, ts)]
        left = [np.ones(p.shape[:2], bool) for p in P]
        for t in kt:
            v = positions(sc, k, t, tmp)
            for a, p in enumerate(P):
                left[a] &= ~seen(k, t, v, p, near[a])[0]
        extra, was = [], None
        while True:
            size = [int(binary_opening(m, np.ones((5, 5))).sum()) for m in left]
            was = was or size
            b = int(np.argmax(size))
            if size[b] < enough or len(extra) == most or ts[b] in extra:
                break
            extra.append(ts[b])
            for a, p in enumerate(P):
                left[a] &= ~seen(k, ts[b], P[b], p, near[a])[0]
        json.dump(sorted(extra), open(os.path.join(work, f"extra_{k}.json"), "w"))
        print("gaps", k, "worst patch", max(was), "->", max(size), "px, extra views", [round(t, 2) for t in sorted(extra)], flush=True)


def frames(work, out, shots):
    """Every film frame, assembled from the key views by exact position."""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, map_coordinates, maximum_filter, minimum_filter
    sc = position_scene(work)
    start = np.cumsum([0] + [round(s[3] * FPS) for s in SHOTS])
    for k in shots:
        kt, ex = key_times(k), extra_times(work, k)
        names = [f"k{k:02d}_{i:02d}" for i in range(len(kt))] + [f"x{k:02d}_{round(t * 1000):04d}" for t in ex]
        at = list(kt) + ex
        tmp = os.path.join(work, f"pos_{k}.exr")
        store = {}

        def key(i):
            if i not in store:
                c = np.asarray(Image.open(os.path.join(work, "keys", names[i] + ".png")).convert("RGB"), np.float32)
                p = positions(sc, k, at[i], tmp)
                d = np.linalg.norm(p - np.array(camera(k, at[i])[0]) * FT, axis=-1)
                edge = maximum_filter(d, 7) - minimum_filter(d, 7) > 0.09 * d + 0.05
                store[i] = c, p, edge
            return store[i]
        n = round(SHOTS[k][3] * FPS)
        a = time.time()
        for j in range(n):
            f = os.path.join(out, f"f{start[k] + j:05d}.jpg")
            if os.path.exists(f):
                continue
            t = j / (n - 1)
            i = min(int(np.searchsorted(kt, t, "right")) - 1, len(kt) - 2)
            s = (t - kt[i]) / (kt[i + 1] - kt[i])
            P = positions(sc, k, t, tmp)
            dist = np.linalg.norm(P - np.array(camera(k, t)[0]) * FT, axis=-1)
            near = 0.02 + 0.012 * dist
            col, wt, clean = np.zeros(P.shape, np.float32), np.zeros(P.shape[:2], np.float32), np.zeros(P.shape[:2], bool)
            use = [(i, 1 - s), (i + 1, s)] + [(m, 0.002) for m in (i - 1, i + 2) if 0 <= m < len(kt)]
            use += [(m, 0.004 / (1 + 20 * abs(at[m] - t))) for m in range(len(kt), len(at))]                  # only matter where the others are blind
            for m, w in use:
                c, q, edge = key(m)
                ok, x, y, xi, yi = seen(k, at[m], q, P, near)
                clean |= ok & ~edge[yi, xi]
                g = ok * (w + 1e-4) * np.where(edge[yi, xi], 3e-4, 1)
                for ch in range(3):
                    col[..., ch] += g * map_coordinates(c[..., ch], [y, x], order=1, mode="nearest")
                wt += g
            rim = maximum_filter(dist, 5) - minimum_filter(dist, 5) > 0.07 * dist + 0.05
            hole = (wt <= 0) | (~clean & ~rim)                                                              # an outline left behind by something that has moved on
            col /= np.maximum(wt, 1e-9)[..., None]
            if hole.any():
                idx = distance_transform_edt(hole, return_distances=False, return_indices=True)
                col = np.where(hole[..., None], col[idx[0], idx[1]], col)
            Image.fromarray(np.clip(col + 0.5, 0, 255).astype(np.uint8)).save(f, quality=96, subsampling=0)
            for m in [m for m in store if m < i - 1]:
                del store[m]
            if j % 24 == 0:
                print("shot", k, "frame", j, "holes", round(100 * hole.mean(), 2), "%", round(time.time() - a, 1), "s", flush=True)


if __name__ == "__main__":
    job, work = sys.argv[1], os.path.abspath(sys.argv[2])
    os.makedirs(os.path.join(work, "keys"), exist_ok=True)
    if job == "scene":
        build_scene(work)
    elif job == "stills":
        os.makedirs(sys.argv[3], exist_ok=True)
        stills(work, os.path.abspath(sys.argv[3]), sys.argv[4].split(","))
    elif job == "keys":
        keys(work, [int(v) for v in sys.argv[3:]] or range(len(SHOTS)))
    elif job == "gaps":
        gaps(work, [int(v) for v in sys.argv[3:]] or range(len(SHOTS)))
    elif job == "frames":
        os.makedirs(sys.argv[3], exist_ok=True)
        frames(work, os.path.abspath(sys.argv[3]), [int(v) for v in sys.argv[4:]] or range(len(SHOTS)))
