"""The luxury 3D plan: both floors, open at 7 feet, in one picture.
python render_luxury.py OUT.png WIDTH SAMPLES [--save] [--region L B R T]   then   python label_plan.py OUT.png LABELLED.png"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "../../.claude/skills")
sys.path.insert(0, HERE)
for k in ("core", "camera-framing", "rendering"):
    sys.path.insert(0, os.path.join(SK, f"blender-{k}/scripts"))
import bpy  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
import luxury as lux  # noqa: E402
from build_plan import FT, STOREY, VOIDS, Build, plate  # noqa: E402

SIDE = 45.0


def studio(house):
    """Base with the stairwell sunk into it, evening sun, soft sky."""
    sc = house["scene"]
    for fl in (0, 1):
        for low, top in house["objects"][fl].values():
            if top:
                top.hide_render = True
                top.hide_set(True)
        for o in house["cols"][fl].objects:
            if "(upper)" in o.name:
                o.hide_render = True
                o.hide_set(True)
    below = (house["lift"][1] - STOREY[0]) * FT                    # the flight arriving from below, seen through the first floor
    for o in house["objects"][0]["stairs"]:
        c = bpy.data.objects.new("First floor stair from below", o.data)
        c.location = (SIDE * FT, 0, below)
        house["cols"][1].objects.link(c)
    b, D = Build("Base"), -STOREY[0]
    plate(b.at(), [(-900, -900, 1000, 1000)], [(SIDE + a, y0, SIDE + c, y1) for a, y0, c, y1 in VOIDS], -0.02, 0, "base", "base")
    for a, y0, c, y1 in ((21.125, 27.25, 33.625, 39.75), VOIDS[3], VOIDS[4]):
        a, c = a + SIDE, c + SIDE
        for p, u in (((a, y0), (c, y0)), ((c, y0), (c, y1)), ((c, y1), (a, y1)), ((a, y1), (a, y0))):
            b.add([(*p, D), (*u, D), (*u, 0), (*p, 0)], [(3, 2, 1, 0)], "paint")
        b.add([(a, y0, D), (c, y0, D), (c, y1, D), (a, y1, D)], [(0, 1, 2, 3)], "floor")
    b.done(sc.collection)
    w = bpy.data.worlds.new("Evening sky")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.80, 0.86, 1.0, 1), 0.55
    s = bpy.data.lights.new("Sun", "SUN")
    s.energy, s.angle, s.color = 2.6, 0.09, (1, 0.86, 0.68)
    o = bpy.data.objects.new("Sun", s)
    o.rotation_euler = (math.radians(36), 0, math.radians(-40))
    sc.collection.objects.link(o)
    sc.render.engine = "CYCLES"
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.2


if __name__ == "__main__":
    import camera_frame
    import render_batch
    out, width, samples = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    lux.KIDS_OPEN = (0,)                                       # the wardrobe door beside study desk 2 has room to open
    house = lux.build(SIDE)
    studio(house)
    sc = house["scene"]
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, round(width * 1.09), 100
    names = [low.name for fl in (0, 1) for n, (low, top) in house["objects"][fl].items() if low and n != "stairs"]
    fit = camera_frame.run(objects=names, create="Plan camera", activate=True, lens=110, azimuth=0, elevation=75, vertices=True, safe=(0.025, 0.075, 0.975, 0.985))
    print("framing", fit.get("pass"), fit.get("fill"))
    bpy.context.view_layer.update()
    from plan_marks import NAMES, TAGS, marks
    NAMES[1][0] = ("Kids room", 9.0, 20.4)                      # clear of the second study desk
    tags = [TAGS[0], [t for t in TAGS[1] if t[:2] != ("TV unit", 1.6)]
            + [("Study desk 1", 2.0, 9.6, 2.6), ("Study desk 2", 2.0, 18.25, 2.6), ("Low cabinets", 1.6, 13.9, 2.2)]]
    json.dump(marks(sc, SIDE, house["lift"], tags), open(out + ".json", "w"), ensure_ascii=False)
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces, sc.cycles.use_denoising = 6, 14, True
    sc.cycles.sample_clamp_indirect = 6
    if "--save" in sys.argv:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "villa_plan_luxury.blend"), compress=True)
    region = [float(v) for v in sys.argv[sys.argv.index("--region") + 1:][:4]] if "--region" in sys.argv else None
    print(render_batch.run(engine="CYCLES", preset="final", res=(sc.render.resolution_x, sc.render.resolution_y), percent=100,
                           samples=samples, out=out, frames=None, device="CPU", region=region))
