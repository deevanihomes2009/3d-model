"""One labelled picture of both floors, using the blender-camera-framing and blender-rendering skills.
python render_plan.py OUT.png WIDTH SAMPLES [--save]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "../../.claude/skills")
for k in ("core", "camera-framing", "rendering"):
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(SK, f"blender-{k}/scripts"))
import bpy  # noqa: E402

out, width, samples = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
path = os.path.join(HERE, "build_plan.py")
G = {"__name__": "__main__", "__file__": path}
exec(compile(open(path).read(), path, "exec"), G)
import camera_frame  # noqa: E402
import render_batch  # noqa: E402

sc = G["scene"]
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, round(width * 1.09), 100
names = [f"{f} - {p}" for f in ("Ground floor", "First floor") for p in ("shell", "furniture")]
fit = camera_frame.run(objects=names, create="Plan camera", activate=True, lens=110, azimuth=0, elevation=75, vertices=True,
                       safe=(0.025, 0.075, 0.975, 0.985))
print("framing", fit.get("pass"), fit.get("fill"))
bpy.context.view_layer.update()
from plan_marks import marks  # noqa: E402

json.dump(marks(sc, G["SIDE"], (G["LIFT0"], G["LIFT1"])), open(out + ".json", "w"), ensure_ascii=False)
if "--save" in sys.argv:
    bpy.ops.file.make_paths_relative() if bpy.data.filepath else None
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "villa_plan.blend"), compress=True, relative_remap=True)
sc.cycles.max_bounces, sc.cycles.transparent_max_bounces, sc.cycles.use_denoising = 6, 12, True
print(render_batch.run(engine="CYCLES", preset="final", res=(sc.render.resolution_x, sc.render.resolution_y), percent=100,
                       samples=samples, out=out, frames=None, device="CPU"))
