"""Bake the villa's own lamps onto the web model, as a light map for the viewer's evening mode.

    python bake_evening.py <work folder used by export_web.py> <out.jpg>

Prints the brightness the darkest-to-brightest range of the image stands for (RANGE).
"""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORK, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
RES, SAMPLES, RANGE = int(os.environ.get("LM_RES", 2048)), int(os.environ.get("LM_SAMPLES", 48)), 6.0

bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(os.path.join(WORK, "web.blend")) as (src, dst):
    dst.objects = ["House", "Compound wall and gates"]
web = list(dst.objects)
for m in bpy.data.materials:
    m.name = "web " + m.name
script = os.path.join(HERE, "build_villa.py")
villa = {"__name__": "__main__", "MOOD": "dusk"}
exec(compile(open(script).read(), script, "exec"), villa)
scene = villa["scene"]
hidden = {"House", "Compound wall and gates", "Surroundings"}
for c in scene.collection.children:
    if c.name.split(".")[0] in hidden:
        for o in c.objects:
            o.hide_render = True
scene.objects["Planting strip"].hide_render = True
for ob in web:
    scene.collection.objects.link(ob)
bpy.ops.object.select_all(action="DESELECT")
for ob in web:
    ob.select_set(True)
bpy.context.view_layer.objects.active = web[0]
bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active

img = bpy.data.images.new("evening", RES, RES, alpha=False, float_buffer=True, is_data=True)
glow = {"LED lamp": 26.0, "LED strip": 20.0, "LED slit": 15.0, "LED cove": 6.0}
for slot in ob.material_slots:
    nt = slot.material.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for k, v in glow.items():
        if k in slot.material.name:
            bsdf.inputs["Emission Strength"].default_value = v
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    nt.nodes.active = t
# Lamps only: the viewer adds the sky itself.
next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0
ob.data.uv_layers.active = ob.data.uv_layers["AO"]
scene.render.engine, scene.cycles.device = "CYCLES", "CPU"
scene.cycles.samples, scene.cycles.max_bounces, scene.cycles.sample_clamp_indirect = SAMPLES, 4, 3.0
scene.render.bake.margin, scene.render.bake.margin_type = 3, "EXTEND"
bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"})
a = np.empty(RES * RES * 4, dtype=np.float32)
img.pixels.foreach_get(a)
a = a.reshape(RES, RES, 4)[..., :3]
print("evening light: mean", a.mean(), "99th", np.percentile(a, 99), "99.9th", np.percentile(a, 99.9), "RANGE", RANGE)
stack = np.stack([np.roll(np.roll(a, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)])
a = np.clip(np.median(stack, axis=0) / RANGE, 0, 1)
edge = int(RES * 0.0085)
a[:edge, :edge] = 0
a = np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)       # stored like an ordinary photo
from PIL import Image  # noqa: E402
Image.fromarray((a[::-1] * 255 + 0.5).astype(np.uint8)).save(OUT, quality=88)
