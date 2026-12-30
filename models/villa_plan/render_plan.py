"""One labelled picture of both floors, using the blender-camera-framing and blender-rendering skills.
python render_plan.py OUT.png WIDTH SAMPLES [--save]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "../../.claude/skills")
for k in ("core", "camera-framing", "rendering"):
    sys.path.insert(0, os.path.join(SK, f"blender-{k}/scripts"))
import bpy  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view as project  # noqa: E402
from mathutils import Vector  # noqa: E402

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
cam = sc.camera


def at(x, y, z):
    p = project(sc, cam, Vector((x, y, z)))
    return [p.x, 1 - p.y]


# Room names go on clear floor; tags sit on the furniture. (x, y in feet on the plan; z = height)
NAMES = [[("Parking", 9.5, 33), ("Drawing room", 24.1, 3.4), ("Bedroom", 25.2, 17.6), ("Toilet", 25.7, 25.4), ("Staircase hall", 25.6, 33.6),
          ("Lift", 31, 43.2), ("Store", 23.6, 49.4), ("Toilet", 29, 51), ("Bedroom", 29, 56.4), ("Pantry", 30.3, 67.9), ("Shaft", 31.75, 21.4)],
         [("Kids room", 5.3, 20.2), ("Balcony", 3.7, 3), ("Toilet", 9.8, 3.3), ("Master bedroom", 19.7, 14.9), ("Front balcony", 18.4, -2.6),
          ("Dressing", 29.4, 13.4), ("Toilet", 29.6, 6.6), ("Toilet", 26.7, 25), ("Shaft", 31.75, 21.4), ("Lobby / dining", 14.7, 39.6), ("Passage", 17.2, 22.3),
          ("Staircase", 27.4, 33.5), ("Lift", 31, 43.2), ("Bedroom", 8.2, 61.3), ("Kitchen", 28.6, 57.6), ("Kitchen store", 21.1, 59.9), ("Rear balcony", 13.5, 69.1)]]
SIZE = [["19'-7½\" × 61'-10½\"", "13'-3\" × 12'-1½\"", "12'-10½\" × 13'-1½\"", "12'-10½\" × 5'-10½\"", "12'-6\" wide", "5'-3\" × 5'-3\"",
         "5'-9\" × 6'-0\"", "6'-9\" × 6'-0\"", "16'-3\" × 12'-0\"", "8'-0\" × 4'-7½\"", ""],
        ["13'-0\" × 17'-0\"", "8'-9\" wide", "6'-0\" × 9'-0\"", "13'-0\" × 17'-0\"", "7'-4½\" wide", "6'-6\" × 9'-0\"", "6'-6\" × 9'-3\"", "12'-6\" × 7'-6\"", "",
         "19'-7½\" × 27'-0\"", "6'-3\" wide", "12'-6\" × 12'-6\"", "5'-3\" × 5'-3\"", "16'-3\" × 13'-0\"", "10'-4½\" × 18'-4½\"", "5'-6\" × 9'-9\"", "5'-0\" wide"]]
TAGS = [[("Main gate", 6.9, -8, 2), ("Small gate", 18.2, -8, 2), ("2-seat sofa", 27.7, 6.3, 2), ("3-seat sofa", 32.4, 1.3, 2), ("2-seat sofa", 27.7, -3.6, 2),
         ("Centre table", 27.75, 1.2, 1.4), ("Double bed", 29.2, 13.2, 2), ("Wardrobe", 25.3, 19.7, 7), ("TV unit", 21.4, 11.5, 1.6), ("Basin", 23, 22.7, 3),
         ("WC", 28.3, 23.2, 1), ("Shower", 31.8, 25.4, 1), ("Stairs up", 31.9, 34, 3), ("Shoe rack", 24.7, 45.3, 2.6), ("Entrance", 21.6, 42.2, 0),
         ("Shelves", 23.6, 51.7, 4), ("WC", 32.7, 51.3, 2), ("Shower", 32.3, 48.7, 1), ("Basin", 28.3, 48.4, 2), ("Double bed", 25.75, 60.4, 2),
         ("Wardrobe", 32.6, 58.6, 7), ("Sofa", 18.6, 59.3, 2), ("TV unit", 23.6, 54.8, 2), ("Counter + sink", 28.2, 69.7, 3)],
        [("Double bed", 9.4, 14.4, 2), ("Wardrobe", 4.6, 23.1, 7), ("TV unit", 1.6, 14.2, 1.6), ("Basin", 12.8, 5.3, 3), ("WC", 12.8, 3, 1), ("Shower", 10.6, -0.6, 0),
         ("Double bed", 22.4, 9.5, 2), ("Sofa", 21.4, 17.8, 2), ("TV unit", 14.9, 9.6, 1.6), ("Window seat", 24.1, 1.3, 1.7), ("Wardrobe", 30.2, 18.1, 7), ("Wardrobe", 32.6, 13, 7),
         ("Basin", 32.7, 8.3, 3), ("WC", 32.3, 5.7, 1), ("Shower", 30.2, 2.3, 0), ("WC", 22.5, 25.8, 1), ("Basin", 23.3, 21.2, 3), ("Shower", 27.7, 21.5, 0),
         ("Indian WC", 31.7, 25.4, 0), ("3-seat sofa", 7, 36.5, 2), ("3-seat sofa", 2, 31.1, 2), ("3-seat sofa", 7, 25.7, 2), ("Centre table", 6.65, 31, 1.4),
         ("TV unit", 19.6, 33.8, 1.6), ("Dining table, 8 seats", 9.7, 43.6, 2.6), ("Plants", 2.2, 42, 3), ("Pooja", 1.7, 48.5, 5), ("Main door", 18.4, 44.3, 6),
         ("Shoe rack", 24.7, 45.3, 2.6), ("Stairs up", 31.9, 34, 3), ("Down", 22.8, 32.6, -1), ("Double bed", 8.7, 56.6, 2), ("Wardrobe", 1.7, 59, 7), ("TV unit", 7.9, 64.2, 1.5),
         ("Sofa", 15.9, 60.3, 2), ("Wash basin", 18.6, 53.3, 3), ("Sink", 18.4, 62.6, 3), ("Hob + chimney", 28, 63.9, 5), ("Breakfast counter", 25.6, 52.2, 3),
         ("Oven", 32.6, 53, 7), ("Fridge", 32.5, 50.2, 6.2), ("Pantry unit", 32.6, 47.7, 7), ("Washing machine", 1.7, 68.9, 3)]]
FT, SIDE, LIFT = G["FT"], (0, G["SIDE"]), (G["LIFT0"], G["LIFT1"])


def spot(fl, x, y, z=0.0):
    return at((x + SIDE[fl]) * FT, y * FT, (z + LIFT[fl]) * FT)


marks = dict(rooms=[dict(name=n, size=SIZE[f][i], at=spot(f, x, y)) for f in (0, 1) for i, (n, x, y) in enumerate(NAMES[f])],
             tags=[dict(name=n, at=spot(f, x, y, z)) for f in (0, 1) for n, x, y, z in TAGS[f]],
             titles=[dict(name=n, at=at((17.2 + SIDE[f]) * FT, -14 * FT, 0)) for f, n in enumerate(("Ground floor", "First floor"))])
json.dump(marks, open(out + ".json", "w"), ensure_ascii=False)
if "--save" in sys.argv:
    bpy.ops.file.make_paths_relative() if bpy.data.filepath else None
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "villa_plan.blend"), compress=True, relative_remap=True)
sc.cycles.max_bounces, sc.cycles.transparent_max_bounces, sc.cycles.use_denoising = 6, 12, True
print(render_batch.run(engine="CYCLES", preset="final", res=(sc.render.resolution_x, sc.render.resolution_y), percent=100,
                       samples=samples, out=out, frames=None, device="CPU"))
