"""Turn the villa into a light .glb for the browser viewer, phones and other 3D software.

    python export_web.py <work folder> <out.glb>        (needs the bpy 5.x module, numpy and scipy)

Builds the scene from build_villa.py, bakes its procedural finishes to tiling textures, bakes soft
contact shadows for the building, then exports one real-scale model. Baking, mesh checks and export
use the Blender skills in .claude/skills.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for skill in ("blender-texture-baking", "blender-asset-qa", "blender-export-pipelines"):
    sys.path.append(os.path.join(ROOT, ".claude", "skills", skill, "scripts"))
import bake_maps  # noqa: E402
import export_asset  # noqa: E402
import qa_check  # noqa: E402

WORK, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
AO_RES, AO_SAMPLES = int(os.environ.get("AO_RES", 3072)), int(os.environ.get("AO_SAMPLES", 24))
os.makedirs(WORK, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
script = os.path.join(HERE, "build_villa.py")
villa = {"__name__": "__main__", "MOOD": "day"}
exec(compile(open(script).read(), script, "exec"), villa)
M, scene = villa["M"], villa["scene"]
rng = np.random.default_rng(3)

# finish: (tile width, tile height in metres, pixels, has relief, plane it is laid out on)
TILES = {
    "flexi": (3.0, 3.0, 1536, True, "XZ"), "wpc": (0.6, 3.0, 1024, False, "XZ"),
    "wpc_h": (3.0, 0.5, 1024, False, "XZ"), "granite": (0.5, 0.5, 768, False, "XZ"),
    "granite_grey": (0.8, 0.8, 768, False, "XZ"), "tile": (2.4, 2.4, 1024, False, "XZ"),
    "tile_dark": (2.4, 2.4, 512, False, "XZ"), "cobble": (1.6, 1.6, 1024, True, "XY"),
    "road": (5.0, 5.0, 1024, False, "XY"), "dry": (9.0, 9.0, 768, False, "XY"),
    "concrete": (3.0, 3.0, 512, False, "XZ"), "soil": (1.0, 1.0, 512, False, "XY"),
    "bark": (1.5, 1.5, 768, True, "XZ")}
VARIED = {"flexi", "wpc", "wpc_h", "tile", "tile_dark"}            # each sheet differs a little in tone
SHIFTED = VARIED | {"granite", "granite_grey"}                     # each piece starts elsewhere in the tile
LEAVES = {"neem": ((0.040, 0.085, 0.018), (0.175, 0.245, 0.060)), "palm": ((0.03, 0.085, 0.012), (0.12, 0.21, 0.035)),
          "shrub": ((0.02, 0.065, 0.015), (0.07, 0.14, 0.03)), "grass": ((0.045, 0.10, 0.013), (0.13, 0.21, 0.04))}
FLAT = {"paint_side": (0.40, 0.375, 0.34), "lawn": (0.06, 0.11, 0.022)}
OVERLAP = 0.25


def pixels(img):
    a = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def new_image(name, a, data=False):
    img = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=False, is_data=data)
    img.colorspace_settings.name = "Non-Color" if data else "sRGB"
    img.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = os.path.join(WORK, name + ".png"), "PNG"
    img.save()
    img.pack()
    return img


def seamless(a):
    """Cross-fade the extra strip baked beyond each tile into its start, so repeats do not show."""
    for axis in (0, 1):
        a = np.moveaxis(a, axis, 0)
        n = round(a.shape[0] / (1 + OVERLAP))
        m = a.shape[0] - n
        w = np.linspace(0, 1, m, dtype=np.float32)[:, None, None]
        w = w * w * (3 - 2 * w)
        out = a[:n].copy()
        out[:m] = a[:m] * w + a[n:n + m] * (1 - w)
        a = np.moveaxis(out, 0, axis)
    return a


def bake_tiles():
    made = {}
    for key, (wide, high, res, relief, plane) in TILES.items():
        names = [f"{key}_color"] + ([f"{key}_normal"] if relief else [])
        cached = [os.path.join(WORK, n + ".png") for n in names]
        if all(os.path.exists(c) for c in cached):
            made[key] = [bpy.data.images.load(c) for c in cached]
            for img, n in zip(made[key], names):
                img.colorspace_settings.name = "Non-Color" if n.endswith("normal") else "sRGB"
                img.pack()
            continue
        grow = 1.0 if key == "cobble" else 1 + OVERLAP
        w, h = wide * grow, high * grow
        pts = [(0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h)] if plane == "XZ" else [(0, 0, 0), (w, 0, 0), (w, h, 0), (0, h, 0)]
        me = bpy.data.meshes.new("Tile " + key)
        me.from_pydata(pts, [], [(0, 1, 2, 3)])
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1))
        me.materials.append(M[key])
        ob = bpy.data.objects.new("Tile " + key, me)
        scene.collection.objects.link(ob)
        res = round(res * grow)
        bake_maps.run(low=ob.name, maps=["basecolor"] + (["normal"] if relief else []), res=res, samples=16,
                      margin_px=0, out=os.path.join(WORK, "raw"), name=key, device="CPU")
        made[key] = []
        for n, suffix in zip(names, ("BC", "N")):
            img = next(i for i in bpy.data.images if i.name.startswith(f"T_{key}_") and (i.colorspace_settings.name == "Non-Color") == (suffix == "N"))
            a = pixels(img)
            a = a if key == "cobble" else seamless(a)
            if suffix == "N":
                v = a[..., :3] * 2 - 1
                a[..., :3] = v / np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-4) * 0.5 + 0.5
            bpy.data.images.remove(img)
            made[key].append(new_image(n, a, suffix == "N"))
        bpy.data.objects.remove(ob, do_unlink=True)
        print("baked", key)
    return made


def web_material(key, images):
    """A plain image-based Principled material that every glTF reader understands."""
    src = M[key]
    mat = bpy.data.materials.new("web")
    label = src.name
    src.name = label + " (procedural)"
    mat.name = label
    mat.use_nodes = True
    mat.use_backface_culling = key not in LEAVES
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    old = next(n for n in src.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for s in ("Roughness", "Metallic", "Emission Color", "Emission Strength"):
        bsdf.inputs[s].default_value = old.inputs[s].default_value
    colour = (1, 1, 1) if key in LEAVES else FLAT.get(key, tuple(old.inputs["Base Color"].default_value)[:3])
    bsdf.inputs["Base Color"].default_value = (*colour, 1)
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    if images:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = images[0]
        nt.links.new(uv.outputs[0], t.inputs[0])
        nt.links.new(t.outputs[0], bsdf.inputs["Base Color"])
        if len(images) > 1:
            t, n = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
            t.image, n.uv_map = images[1], "UVMap"
            nt.links.new(uv.outputs[0], t.inputs[0])
            nt.links.new(t.outputs[0], n.inputs["Color"])
            nt.links.new(n.outputs[0], bsdf.inputs["Normal"])
    if key == "glass":
        bsdf.inputs["Base Color"].default_value = (0.10, 0.13, 0.14, 1)
        bsdf.inputs["Alpha"].default_value = 0.30
    return mat


def add_occlusion(mats, image):
    group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    group.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    for mat in mats:
        nt = mat.node_tree
        uv, t, g = (nt.nodes.new(k) for k in ("ShaderNodeUVMap", "ShaderNodeTexImage", "ShaderNodeGroup"))
        uv.uv_map, t.image, g.node_tree = "AO", image, group
        nt.links.new(uv.outputs[0], t.inputs[0])
        nt.links.new(t.outputs[0], g.inputs[0])


def web_mesh(ob, thin=1, swell=1.0):
    """Copy an object's mesh without edge-softening, with real-scale UVs and a tint per piece.

    thin keeps one leaf in `thin`, enlarged by `swell`, for plants seen from far away."""
    me = ob.data.copy()
    keys = [next(k for k, m in M.items() if m == slot) for slot in me.materials]
    nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
    co = np.empty(nv * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lv, ls, lt, fm, fn = (np.empty(n, dtype=t) for n, t in ((nl, int), (nf, int), (nf, int), (nf, int), (nf * 3, float)))
    me.loops.foreach_get("vertex_index", lv)
    me.polygons.foreach_get("loop_start", ls)
    me.polygons.foreach_get("loop_total", lt)
    me.polygons.foreach_get("material_index", fm)
    me.polygons.foreach_get("normal", fn)
    ed = np.empty(len(me.edges) * 2, dtype=int)
    me.edges.foreach_get("vertices", ed)
    ed = ed.reshape(-1, 2)
    count, piece = connected_components(coo_matrix((np.ones(len(ed)), (ed[:, 0], ed[:, 1])), shape=(nv, nv)), directed=False)
    face_of = np.repeat(np.arange(nf), lt)
    axis = np.abs(fn.reshape(-1, 3)).argmax(1)[face_of]
    p = co[lv]
    u = np.where(axis == 0, p[:, 1], p[:, 0])
    v = np.where(axis == 2, p[:, 1], p[:, 2])
    tone, r1, r2 = rng.random(count), rng.random(count), rng.random(count)
    uv, tint = np.stack([u, v], 1), np.ones((nl, 4), dtype=np.float32)
    lm, lp = fm[face_of], piece[lv]
    for i, key in enumerate(keys):
        at = lm == i
        if key in TILES:
            uv[at] /= TILES[key][:2]
        if key in SHIFTED:
            uv[at] += np.stack([r1, r2], 1)[lp[at]]
        if key in VARIED:
            tint[at, :3] = (0.88 + 0.12 * tone[lp[at]])[:, None]
        if key in LEAVES:
            a, b = map(np.array, LEAVES[key])
            tint[at, :3] = 1.35 * (a + (b - a) * tone[lp[at]][:, None])
    for layer in list(me.uv_layers):
        me.uv_layers.remove(layer)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.uv_layers.new(name="AO").data.foreach_set("uv", np.full(nl * 2, 0.003, dtype=np.float32))
    col = me.color_attributes.new("Tint", "FLOAT_COLOR", "CORNER")
    col.data.foreach_set("color", tint.ravel())
    me.color_attributes.active_color = col
    if thin > 1:
        leafy = np.zeros(count, dtype=bool)
        leafy[piece[lv[np.isin(lm, [i for i, k in enumerate(keys) if k in LEAVES])]]] = True
        centre = np.stack([np.bincount(piece, co[:, i], count) for i in range(3)], 1) / np.bincount(piece, minlength=count)[:, None]
        grown = np.where(leafy[piece][:, None], centre[piece] + (co - centre[piece]) * swell, co)
        me.vertices.foreach_set("co", grown.ravel())
        drop = leafy & (np.arange(count) % thin != 0)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(drop[piece])], context="VERTS")
        bm.to_mesh(me)
        bm.free()
    out = bpy.data.objects.new(ob.name + " web", me)
    out.matrix_world = ob.matrix_world
    scene.collection.objects.link(out)
    out["keys"] = keys
    return out


def join(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


def bake_occlusion(ob):
    """Soft contact shadows for the building, on their own UV layout."""
    ob.data.uv_layers.active = ob.data.uv_layers["AO"]
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", margin_method="FRACTION", margin=2.0 / AO_RES, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    layer = ob.data.uv_layers["AO"].data
    uv = np.empty(len(layer) * 2, dtype=np.float32)
    layer.foreach_get("uv", uv)
    layer.foreach_set("uv", uv * 0.99 + 0.01)       # leaves a white corner for everything unbaked
    path = os.path.join(WORK, "raw", "T_ao_AO.png")
    scene.world.light_settings.distance = 3.0
    got = bake_maps.run(low=ob.name, maps=["ao"], res=AO_RES, samples=AO_SAMPLES, margin_px=3,
                        out=os.path.dirname(path), name="ao", device="CPU", uv_layer="AO")
    print("occlusion", got.get("warnings"))
    img = next(i for i in bpy.data.images if i.name.startswith("T_ao_"))
    a = pixels(img)
    g = a[..., 0]
    stack = np.stack([np.roll(np.roll(g, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    a[..., :3] = (0.12 + 0.88 * np.median(stack, axis=0))[..., None]
    edge = int(AO_RES * 0.0085)
    a[:edge, :edge, :3] = 1
    ob.data.uv_layers.active = ob.data.uv_layers["UVMap"]
    bpy.data.images.remove(img)
    return new_image("occlusion", a, True)


images = bake_tiles()
col = {c.name: list(c.objects) for c in scene.collection.children}
soft = [o for o in col["Garden"] if o.name != "Planting strip"]
groups = {"House": col["House"], "Compound wall and gates": col["Compound wall and gates"] + [scene.objects["Planting strip"]]}
hard = []
for i, (name, obs) in enumerate(groups.items()):
    ob = join([web_mesh(o) for o in obs], name)
    ob.data.attributes.new("part", "INT", "FACE").data.foreach_set("value", [i] * len(ob.data.polygons))
    hard.append(ob)
rails = join([web_mesh(o) for o in col["Existing railings"]], "Existing railings")
garden = join([web_mesh(o) for o in soft], "Garden")
neem = join([web_mesh(o) for o in col["Existing neem tree"]], "Existing neem tree")
near = {"Road and ground", "Neighbour - left", "Buildings beyond"}
around = [web_mesh(o) for o in col["Surroundings"] if o.name in near]
around.append(web_mesh(scene.objects["Wild grass"], thin=3, swell=1.7))
around = join(around, "Surroundings")
first = scene.objects["Background tree"]
far = web_mesh(first, thin=5, swell=2.1)
far.name = far.data.name = "Tree"
trees = [far]
for o in col["Surroundings"]:
    if o.name.startswith("Background tree ") and int(o.name.split()[-1]) <= 14:
        t = bpy.data.objects.new("Tree " + o.name.split()[-1], far.data)
        t.matrix_world = o.matrix_world
        scene.collection.objects.link(t)
        trees.append(t)

for c in list(scene.collection.children):
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)

both = join(hard, "Villa")
occlusion = bake_occlusion(both)
used = {}
for ob in [both, rails, garden, neem, around, far]:
    for i, m in enumerate(ob.data.materials):
        key = next(k for k, v in M.items() if v == m)
        if key not in used:
            used[key] = web_material(key, images.get(key))
        ob.data.materials[i] = used[key]
add_occlusion([m for k, m in used.items() if k not in LEAVES and k not in ("glass", "lamp", "strip", "slit", "cove", "rail")], occlusion)

# Split the building from the compound wall again
import bmesh  # noqa: E402
delivery = [rails, garden, neem, around, *trees]
for i, name in enumerate(groups):
    me = both.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    layer = bm.faces.layers.int["part"]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[layer] != i], context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.attributes.remove(me.attributes["part"])
    ob = bpy.data.objects.new(name, me)
    ob.name = me.name = name
    scene.collection.objects.link(ob)
    delivery.append(ob)
bpy.data.objects.remove(both, do_unlink=True)
bpy.context.view_layer.update()



def flickering(obs):
    """Overlapping faces in one plane, facing the same way, in different finishes: these shimmer on screen."""
    F = []
    for ob in obs:
        me = ob.data
        for f in me.polygons:
            n = f.normal
            a = max(range(3), key=lambda i: abs(n[i]))
            if abs(n[a]) < 0.999 or len(f.vertices) != 4 or f.area < 2e-4:
                continue
            c = np.array([me.vertices[v].co for v in f.vertices])
            u, v = [i for i in range(3) if i != a]
            F.append((a, n[a] > 0, c[:, a].mean(), c[:, u].min(), c[:, u].max(), c[:, v].min(), c[:, v].max(),
                      me.materials[f.material_index].name, ob.name))
    F.sort(key=lambda f: f[:3])
    bad = {}
    for i, f in enumerate(F):
        for g in F[i + 1:]:
            if g[:2] != f[:2] or g[2] - f[2] > 0.0008:
                break
            w, h = min(f[4], g[4]) - max(f[3], g[3]), min(f[6], g[6]) - max(f[5], g[5])
            if f[7] != g[7] and w > 0.003 and h > 0.003 and w * h > 5e-4:
                k = (f[8], f[7][:26], g[7][:26], "xyz"[f[0]], "+" if f[1] else "-", round(f[2], 2))
                if k not in bad or w * h > bad[k][0]:
                    bad[k] = (round(w * h, 3), [round(float(x), 2) for x in (max(f[3], g[3]), min(f[4], g[4]), max(f[5], g[5]), min(f[6], g[6]))])
    return bad


for k, v in flickering([o for o in delivery if o.name in ("House", "Compound wall and gates")]).items():
    print("FLICKER", k, v)
report = qa_check.run(objects=["House", "Compound wall and gates", "Existing railings"], profile="render", uv=False)
print("QA", report.get("pass"), len(report.get("errors", [])), "errors;", [e for e in report.get("errors", []) if "floating" not in e], report.get("skipped"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "web.blend"), compress=True)
got = export_asset.run(preset="gltf", objects=[o.name for o in delivery], out=OUT, no_anim=True,
                       set=["export_image_format=JPEG", "export_image_quality=84", "export_vertex_color=ACTIVE"])
print("EXPORT", got)
