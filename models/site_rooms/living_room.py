"""First-floor living area: the sofa wall finished with raised arch mouldings, globe wall lights and one large picture.
python living_room.py OUT.png WIDTH SAMPLES [--garden | --tv | --corner 1..7] [--option 1|2] [--art PICTURE.png] [--crop L B R T] [--mustard|--maroon] [--beige] [--brown] [--plain] [--paper WALLPAPER.png] [--cranes CRANES.png] [--save FILE.blend]
Views: the sofa wall, the planters and dining table (--garden), the TV wall (--tv); --brown is the second colour scheme.

Sizes were read from the site photo and checked against the plan. X runs along the sofa wall from the children's-room corner,
Y towards that wall (0 = its face), Z up, all in feet. Kept as built: the long rounded ceiling tray and its inner ring, the
three hanging points, the black slot and downlight holes, the raised strip of ceiling along the sofa wall, black skirting.
Over the planters the slab is cut out (dashed on the plan): a shaft brings daylight down on to them. It starts at the
middle of the 2'-0" column that closes the sofa wall, after the mouldings end.
Kept from the plan: three 3-seat sofas round a centre table, a side table at each end, planters towards the dining side."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter
from site_room import FT, add_bevels, bpy, finish, lamp, lux, match_camera, render, smooth_turned, start
from luxury import Zone, pillow, place, puff
from mathutils.geometry import tessellate_polygon

HC, HI = 9.79, 10.06                       # false ceiling; ceiling of the strip along the sofa wall
END, RET, GAP = 13.9, 0.52, 2.35           # end of the sofa wall, step back beyond it, width of that strip
LONG, DEEP = 27.0, 19.625
COL, OUT = (END - 2.0, END), 0.13           # RCC column closing the sofa wall, 2'-0" wide on the plan, and how far its finish stands out
CUT = (sum(COL) / 2, LONG)                  # cut-out in the slab, 3'-0" deep: as built it runs from the middle of that column to the bedroom wall (14'-4 1/2"; the plan draws 7'-7 1/2"), open to daylight above
ROOF = 21.5
CRANES = os.path.abspath(sys.argv[sys.argv.index("--cranes") + 1]) if "--cranes" in sys.argv else None   # picture made by crane_panels.py
SLABS = (                                    # outlines of the three rough-edged panels in that picture, pixels
    ((215, 20), (240, 8), (270, 15), (310, 45), (370, 95), (420, 140), (450, 190), (484, 230), (482, 330), (483, 420), (474, 520), (468, 640), (478, 720), (482, 860), (478, 960), (480, 1100), (474, 1230), (466, 1300), (458, 1440), (451, 1560), (436, 1680), (421, 1800), (411, 1900), (376, 1960), (336, 2020), (290, 2050), (230, 2050), (195, 2016), (168, 1960), (144, 1870), (114, 1780), (99, 1680), (86, 1560), (69, 1420), (54, 1280), (50, 1150), (54, 1020), (54, 920), (66, 840), (76, 740), (88, 690), (76, 580), (79, 500), (104, 400), (117, 340), (109, 270), (119, 180), (144, 120), (169, 70)),
    ((662, 106), (720, 112), (800, 143), (850, 143), (883, 183), (928, 218), (981, 238), (996, 320), (1003, 440), (1008, 560), (1021, 700), (1041, 850), (1061, 1000), (1081, 1140), (1081, 1280), (1071, 1420), (1061, 1580), (1041, 1720), (1021, 1860), (1000, 1956), (956, 1998), (895, 2012), (840, 2016), (790, 2042), (710, 2000), (644, 1961), (634, 1840), (614, 1720), (594, 1600), (582, 1450), (586, 1300), (594, 1150), (592, 1000), (589, 850), (586, 700), (594, 590), (639, 480), (636, 380), (629, 280), (636, 190), (654, 134)),
    ((1287, 153), (1312, 114), (1350, 92), (1383, 104), (1398, 153), (1447, 203), (1486, 272), (1511, 342), (1541, 412), (1566, 482), (1576, 600), (1584, 740), (1596, 870), (1599, 980), (1596, 1120), (1591, 1260), (1586, 1400), (1574, 1520), (1571, 1600), (1551, 1700), (1536, 1820), (1511, 1928), (1476, 2016), (1427, 2075), (1370, 2090), (1313, 2071), (1279, 2018), (1259, 1940), (1239, 1840), (1229, 1740), (1216, 1640), (1209, 1500), (1204, 1400), (1204, 1250), (1202, 1100), (1209, 900), (1209, 700), (1209, 500), (1209, 380), (1209, 280), (1224, 212), (1243, 168)))
OPTION = int(sys.argv[sys.argv.index("--option") + 1]) if "--option" in sys.argv else 1                    # wall beside the pooja: 1 chocolate veneer, beads and a lit picture; 2 sculpted wall art
ART = os.path.abspath(sys.argv[sys.argv.index("--art") + 1]) if "--art" in sys.argv else None
PANEL = 4.4                                  # width of the carved accent panels on the side-sofa wall
PAPER = os.path.abspath(sys.argv[sys.argv.index("--paper") + 1]) if "--paper" in sys.argv else None      # wallpaper chosen for the side-sofa wall, see wallpaper.py
KIT = (23.2, 26.6, 8.0)                    # opening towards the kitchen in the TV wall: from, to, height
TRAY, RING = (2.6, -16.6, 25.0, -4.4, 2.1), (4.0, -15.2, 23.6, -5.8, 1.8)
MADE = os.path.join(os.environ.get("TMPDIR", "/tmp"), "living_room_maps")

BROWN = "--brown" in sys.argv               # second colour scheme: brown sofas, oak veneer, coffee laminate, picture in earth tones
MUSTARD = "--maroon" not in sys.argv          # older schemes with one accent colour on carved wall, crane panels, cushions and TV arch
CALM = BROWN and "--maroon" not in sys.argv and "--mustard" not in sys.argv     # current scheme: greige walls, brick-red and sage sofas, taupe oak, black metal, grey rug
BEIGE = CALM and "--beige" in sys.argv         # its second version: beige side sofas, carved panel in the maroon of the main sofa
PAIR = "sofa" if BEIGE else "v_sage2"
SOFA = (0.55, 0.465, 0.365) if BROWN else (0.455, 0.545, 0.365)
HILLS = (((226, 176, 156), (238, 212, 192)), ((46, 124, 128), (128, 178, 172)), ((222, 164, 62), (236, 200, 132)), ((190, 84, 52), (222, 146, 112)), ((30, 54, 88), (74, 104, 136))) if BROWN else \
        (((190, 204, 164), (216, 218, 192)), ((156, 178, 126), (200, 208, 170)), ((108, 134, 88), (166, 184, 134)), ((184, 158, 118), (212, 196, 164)), ((58, 82, 56), (112, 136, 92)))
LOOKS = {
    "lam": ((0.090, 0.048, 0.029) if BROWN else (0.325, 0.400, 0.245), 0.42), "lamc": ((0.60, 0.53, 0.43), 0.22),
    "ven": ((1, 1, 1), 0.5, 0, "walnut", 1.25, "walnut_n", dict(coat=0.06)), "ven2": ((1, 1, 1), 0.42, 0, "walnut", 1.25, "walnut_n", dict(coat=0.06)),
    "emperador": ((1, 1, 1), 0.10, 0, "emperador", 2.2, None, dict(coat=0.4)), "champ": ((0.80, 0.71, 0.57), 0.38, 0.12),
    "shine": ((0.80, 0.62, 0.40), 0.05, 1), "clear": ((0.90, 0.86, 0.80), 0.02, 0, None, 1, None, dict(alpha=0.10)),
    "bead": ((0.066, 0.038, 0.025), 0.42, 0, None, 1, None, dict(coat=0.2)),
    "ochre": ((0.403, 0.169, 0.022), 0.62, 0, None, 1, "linen_n", {}), "burnt": ((0.331, 0.083, 0.016), 0.62, 0, None, 1, "linen_n", {}), "terra": ((0.187, 0.045, 0.023), 0.66, 0, None, 1, "linen_n", {}),
    "ink": ((0.022, 0.021, 0.021), 0.5, 0, None, 1, "linen_n", {}), "leafg": ((0.061, 0.108, 0.043), 0.62, 0, None, 1, "linen_n", {}), "bone": ((0.62, 0.56, 0.46), 0.6, 0, None, 1, "linen_n", {}),
    "taupe": ((0.166, 0.119, 0.083), 0.64, 0, None, 1, "linen_n", {}), "sand": ((0.288, 0.22, 0.148), 0.62, 0, None, 1, "linen_n", {}), "silver": ((0.74, 0.66, 0.55), 0.30, 0.55),
    "beige": ((0.47, 0.385, 0.285), 0.5), "accent": ((0.280, 0.139, 0.034) if MUSTARD else (0.112, 0.018, 0.023), 0.62), "v_accent": ((0.280, 0.134, 0.028) if MUSTARD else (0.105, 0.016, 0.021), 0.75, 0, None, 1, "velvet_n", dict(sheen=0.5)),
    "halo": ((1.0, 0.74, 0.46), 1, 0, None, 1, None, dict(glow=7)),
    "wall": ((0.505, 0.458, 0.398), 0.85), "mould": ((0.515, 0.468, 0.408), 0.7), "ceil": ((0.585, 0.545, 0.485), 0.9),
    "groove": ((0.16, 0.14, 0.12), 0.8), "blackm": ((0.012, 0.011, 0.010), 0.38, 0.3), "stoneb": ((0.022, 0.020, 0.019), 0.55),
    "skirt": ((1, 1, 1), 0.16, 0, "marquina", 1.8, None, dict(coat=0.3)),
    "opal": ((1.0, 0.85, 0.66), 0.3, 0, None, 1, None, dict(glow=2.4)), "strip": ((1.0, 0.78, 0.55), 1, 0, None, 1, None, dict(glow=9)),
    "track": ((1.0, 0.86, 0.68), 1, 0, None, 1, None, dict(glow=22)),
    "sofa": ((1, 1, 1), 0.92, 0, "linen_ivory", 0.24, "linen_n", dict(sheen=0.35)), "boucle": ((1, 1, 1), 0.95, 0, "boucle_ivory", 0.2, "boucle_n", dict(sheen=0.35)),
    "throw": ((1, 1, 1), 0.95, 0, "linen_grey", 0.16, "linen_n", dict(sheen=0.4)),
    "olive": ((0.115, 0.15, 0.062), 0.55), "olive2": ((0.18, 0.215, 0.105), 0.6), "twig": ((0.12, 0.085, 0.05), 0.8),
    "blade": ((0.10, 0.19, 0.045), 0.5), "soil": ((0.045, 0.032, 0.022), 0.95),
    "trav": ((0.47, 0.385, 0.29), 0.6), "travp": ((0.55, 0.47, 0.375), 0.5),
    "bronze": ((0.42, 0.29, 0.15), 0.28, 1), "darkbz": ((0.10, 0.075, 0.05), 0.42, 0.85), "clay": ((0.43, 0.27, 0.165), 0.85), "dry": ((0.50, 0.38, 0.25), 0.9),
    "amber": ((1.0, 0.80, 0.52), 0.12, 0, None, 1, None, dict(glow=2.0)),
    "onyx": ((1, 1, 1), 0.2, 0, "onyx", 1.6, None, dict(glow=0.55)), "bowl": ((0.52, 0.47, 0.40), 0.75), "page": ((0.80, 0.77, 0.70), 0.7), "cover": ((0.74, 0.70, 0.62), 0.5),
}

if CALM:
    RED = (0.100, 0.0135, 0.0155) if BEIGE else (0.118, 0.0165, 0.0165)
    METAL = ((0.020, 0.018, 0.017), 0.42, 0.4)
    LOOKS.update({
        "wall": ((0.468, 0.444, 0.408), 0.85), "mould": ((0.480, 0.456, 0.420), 0.7), "ceil": ((0.560, 0.535, 0.495), 0.9),
        "v_brick": (RED, 0.80, 0, None, 1, "velvet_n", dict(sheen=0.12)), "v_sage2": ((0.205, 0.202, 0.148), 0.80, 0, None, 1, "velvet_n", dict(sheen=0.12)),
        "accent": (RED, 0.62) if BEIGE else ((0.468, 0.444, 0.408), 0.85), "v_accent": (RED, 0.80, 0, None, 1, "velvet_n", dict(sheen=0.12)),
        "hounds": ((1, 1, 1), 0.92, 0, f"{MADE}/hounds", 0.075, "linen_n", dict(sheen=0.2)),
        "gold": METAL, "bronze": METAL, "darkbz": ((0.045, 0.040, 0.037), 0.55), "champ": ((0.62, 0.59, 0.545), 0.5),
        "brass": ((0.70, 0.49, 0.25), 0.28, 1), "smoke": ((0.055, 0.050, 0.047), 0.35),
        "lam": ((0.120, 0.078, 0.053), 0.45), "bead": ((0.085, 0.060, 0.044), 0.45, 0, None, 1, None, dict(coat=0.1)), "beige": ((0.520, 0.495, 0.455), 0.5),
        "clay": ((0.36, 0.34, 0.31), 0.85), "dry": ((0.34, 0.30, 0.24), 0.9), "bowl": ((0.44, 0.42, 0.39), 0.75),
        "opal": ((1.0, 0.91, 0.80), 0.3, 0, None, 1, None, dict(glow=2.2)),
    })


def plaster(key, amount=0.07, bump=0.0012):
    """Cloudy, hand-trowelled look for painted surfaces: slow tone changes and a faint uneven face."""
    import build_plan as bp
    nt = bp.M[key].node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    c = b.inputs["Base Color"].default_value[:3]
    g, a, f, m = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "TexNoise", "TexNoise", "Mix"))
    a.inputs["Scale"].default_value, a.inputs["Detail"].default_value, a.inputs["Roughness"].default_value = 1.6, 6, 0.62
    f.inputs["Scale"].default_value, f.inputs["Detail"].default_value = 9, 5
    for n in (a, f):
        nt.links.new(g.outputs["Position"], n.inputs["Vector"])
    m.data_type = "RGBA"
    m.inputs[6].default_value = (*(v * (1 - 2.2 * amount) for v in c), 1)
    m.inputs[7].default_value = (*(v * (1 + 2.2 * amount) for v in c), 1)
    nt.links.new(next(o for o in a.outputs if o.type == "VALUE"), m.inputs[0])
    nt.links.new(m.outputs[2], b.inputs["Base Color"])
    u = nt.nodes.new("ShaderNodeBump")
    u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = 0.6, bump
    nt.links.new(next(o for o in f.outputs if o.type == "VALUE"), u.inputs["Height"])
    nt.links.new(u.outputs[0], b.inputs["Normal"])


def tint(key, colour):
    """Shade a fabric scan towards a colour."""
    import build_plan as bp
    nt = bp.M[key].node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    x = nt.nodes.new("ShaderNodeMix")
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs[0].default_value = 1
    src = b.inputs["Base Color"].links[0].from_socket
    nt.links.new(src, x.inputs[6])
    x.inputs[7].default_value = (*colour, 1)
    nt.links.new(x.outputs[2], b.inputs["Base Color"])


def noise(h, w, power, rng):
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(w) * w, np.fft.fftfreq(h) * h))
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((h, w))) / np.maximum(f, 1) ** power).real
    return (a - a.mean()) / a.std()


def maps():
    """Our own two-colour painting and the carved rug."""
    os.makedirs(MADE, exist_ok=True)
    rng = np.random.default_rng(4)
    # painting in two colours only: ivory and one deep shade, wide flowing ribbons with a brushed edge
    w, h = 1100, 1600
    yy, xx = np.mgrid[0:h, 0:w] / w
    deep, pale = np.array((80, 26, 30.0) if BROWN else (74, 104, 58.0)), np.array((234, 224, 204.0))
    slow, brush = noise(h, w, 2.4, rng), noise(h, w, 1.2, rng)
    u = 1.15 * np.hypot(xx - 1.12, yy - 0.10) + 0.36 * np.sin(2.6 * yy + 1.1 * xx + 0.4) + 0.045 * slow
    f = np.sin(6.1 * u - 0.5) + 0.17 * np.sin(17 * u + 3 * xx)
    k = np.clip((f + 0.10 + 0.05 * brush) / 0.05, 0, 1)[..., None]
    comb = np.sin(190 * u + 1.6 * brush) * 0.5 + 0.5                                       # marks of a wide brush following the ribbons
    a = pale * (1 + 0.035 * brush + 0.03 * comb)[..., None] * (1 - k) + deep * (1 + 0.16 * brush + 0.22 * comb)[..., None] * k
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)).save(f"{MADE}/art.png")
    # houndstooth cloth for one cushion, four teeth to the tile
    n = 128
    j, i = np.mgrid[0:n, 0:n]
    q, t = n // 4, (i % (n // 2), j % (n // 2))
    a, b = t[0] < q, t[1] < q
    k = np.where(a & b, True, np.where(~a & ~b, False, (t[0] + t[1]) % q < q // 2))
    c = np.where(k[..., None], np.array((38, 36, 34.0)), np.array((176, 170, 160.0)))
    Image.fromarray(c.astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(f"{MADE}/hounds.jpg", quality=95)
    # rug 9' x 10': ribs that sweep round quarter circles, straight ribs in the spare corner
    s = 200
    w, h = 9 * s, 10 * s
    y, x = np.mgrid[0:h, 0:w] / s
    x, y = x + noise(h, w, 2, rng) * 0.012, y + noise(h, w, 2, rng) * 0.012
    r1, r2, r3 = np.hypot(x - 0.0, y - 10), np.hypot(x - 9, y - 4.2), np.hypot(x - 0, y - 0.0)
    f = np.where(r1 < 6.4, r1, np.where((r2 < 5.0) & (y > 4.2 - 5), r2, np.where(r3 < 4.0, r3, y + 0.03)))
    rib = np.clip(0.5 + 0.9 * np.cos(2 * np.pi * f / 0.155), 0, 1)
    edge = np.minimum(np.minimum(np.abs(r1 - 6.4), np.where(r1 > 6.4, np.abs(r2 - 5.0), 9)), 9) < 0.03
    rib = np.where(edge, 0, rib)
    pile = noise(h, w, 0.35, rng)
    hgt = rib * 0.75 + 0.12 * pile
    c = np.array((148, 134, 119)) + (np.array((186, 173, 157)) - np.array((148, 134, 119))) * rib[..., None]
    c = c * (1 + 0.075 * pile + 0.03 * noise(h, w, 1.6, rng))[..., None]
    if CALM:                                                                               # hand-tufted art rug: big calm shapes, two accents, carved lines, a worn pile
        wob = lambda p, a: noise(h, w, p, rng) * a
        X, Y = x + wob(2.6, 0.10), y + wob(2.6, 0.10)
        tone = lambda *v: np.array(v, float)
        cloud, wear = noise(h, w, 1.7, rng), noise(h, w, 1.15, rng)
        c = np.broadcast_to(tone(158, 152, 144), (h, w, 3)) * (1 + 0.07 * cloud)[..., None]
        cut = np.zeros((h, w))
        disc = lambda a, b, r: np.hypot(X - a, Y - b) - r

        def lay(d, colour, rough=0.10):                                                    # d < 0 inside the shape; its rim is carved
            nonlocal c, cut
            k = np.clip(0.5 - d / 0.02, 0, 1)[..., None]
            c = c * (1 - k) + tone(*colour) * (1 + rough * cloud + 0.05 * wear)[..., None] * k
            cut = np.maximum(cut * (1 - k[..., 0]), np.clip(1 - np.abs(d) / 0.035, 0, 1))

        lay(disc(-0.6, 10.6, 6.3), (72, 69, 66), 0.22)                                     # charcoal sweep in the near corner
        lay(np.maximum(disc(-0.6, 10.6, 4.4), -disc(1.2, 11.4, 3.9)), (198, 191, 180))     # ivory crescent on it
        lay(np.maximum(disc(6.9, 8.2, 2.35), X - 6.9), (106, 38, 36), 0.14)                # brick half moon
        lay(np.maximum(disc(6.9, 8.2, 2.35), 6.95 - X), (122, 116, 108), 0.12)
        lay(disc(8.4, 1.6, 4.1), (134, 118, 101) if BEIGE else (110, 106, 87), 0.14)                                     # sage at the far corner
        lay(np.maximum(disc(8.4, 1.6, 2.7), -disc(9.4, 0.6, 2.5)), (190, 183, 172))
        lay(disc(1.9, 2.1, 1.55), (186, 179, 168))
        for a, b, r, x0, x1 in ((3.6, 12.2, 7.6, -1, 10), (3.6, 12.2, 7.75, -1, 10), (3.6, 12.2, 7.9, -1, 10)):   # three fine ink lines sweeping across
            d = np.abs(disc(a, b, r)) - 0.018
            k = np.clip(0.5 - d / 0.012, 0, 1)[..., None]
            c = c * (1 - k) + tone(40, 38, 37) * k
        fade = np.clip((wear - 1.15) / 0.9, 0, 0.55)[..., None]                            # worn through here and there
        c = (c * (1 - fade) + tone(168, 162, 153) * fade) * (1 + 0.08 * pile)[..., None]
        hgt = 0.8 - 0.7 * cut + 0.16 * pile
    Image.fromarray(c.clip(0, 255).astype(np.uint8)).save(f"{MADE}/rug.png")
    Image.fromarray(((hgt - hgt.min()) / np.ptp(hgt) * 255).astype(np.uint8)).save(f"{MADE}/rug_h.png")


def picture_material(name, file, rough, height=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(file)
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if height:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(height)
        t.image.colorspace_settings.name = "Non-Color"
        u = nt.nodes.new("ShaderNodeBump")
        u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = 0.9, 0.009
        nt.links.new(t.outputs[0], u.inputs["Height"])
        nt.links.new(u.outputs[0], b.inputs["Normal"])
        b.inputs["Sheen Weight"].default_value = 0.4
    return m


def sheet(sc, name, pts, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([[v * FT for v in p] for p in pts], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


# --- the building ---------------------------------------------------------------------------
def rounded(r, n=12):
    x0, y0, x1, y1, k = r
    return [(cx + k * math.cos(a + math.pi / 2 * i / n), cy + k * math.sin(a + math.pi / 2 * i / n))
            for cx, cy, a in ((x1 - k, y0 + k, -math.pi / 2), (x1 - k, y1 - k, 0), (x0 + k, y1 - k, math.pi / 2), (x0 + k, y0 + k, math.pi)) for i in range(n + 1)]


def grow(r, d):
    return (r[0] - d, r[1] - d, r[2] + d, r[3] + d, r[4] + d)


def slab(b, outer, hole, z, key):
    """Flat ceiling facing down, with a hole."""
    loops = [[(*p, z) for p in outer]] + ([[(*p, z) for p in hole]] if hole else [])
    pts = [p for q in loops for p in q]
    b.at()
    tri = [t for t in tessellate_polygon(loops)]
    fix = []
    for i, j, k in tri:
        a, c, d = pts[i], pts[j], pts[k]
        up = (c[0] - a[0]) * (d[1] - a[1]) - (c[1] - a[1]) * (d[0] - a[0]) > 0
        fix.append((k, j, i) if up else (i, j, k))
    b.add(pts, fix, key)


def band(b, path, z0, z1, key, smooth=True):
    n = len(path)
    b.at()
    b.add([(*p, z) for z in (z0, z1) for p in path], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], key, smooth)


def building(z, sc):
    z.at()
    z.box(-7, -DEEP - 8, -0.3, LONG + 1, 2.5, 0, "floor")
    z.box(-0.4, 0, 0, END, 0.6 + RET, 11, "wall")                                    # sofa wall
    z.box(END, RET, 0, LONG + 0.4, 0.6 + RET, ROOF, "wall")
    # the column, plain; its far half carries on up the cut-out
    q = [(COL[0], 0), (COL[1] + 0.015, 0), (COL[1] + 0.015, ROOF), (CUT[0], ROOF), (CUT[0], HI + 0.05), (COL[0], HI + 0.05)]
    z.add([(x, y, h) for y in (-OUT, RET + 0.05) for x, h in q], [tuple(range(6)), tuple(range(6, 12))[::-1]] + [(k, 6 + k, 6 + (k + 1) % 6, (k + 1) % 6) for k in range(6)], "mould")
    z.box(COL[0] - 0.03, -0.012, 0, COL[0], 0, HI, "groove")
    z.box(14.85, 0.2, 9.55, LONG, RET, 10.3, "wall")                                 # beam across the recess
    # the cut-out: shaft walls up to the glass, clear of the false ceiling
    z.box(CUT[0] - 0.4, -GAP, HI + 0.05, CUT[0], RET, ROOF, "wall")
    z.box(CUT[1], -GAP, 11, CUT[1] + 0.4, RET, ROOF, "wall")
    z.box(CUT[0] - 0.4, -GAP - 0.4, HC + 0.2, CUT[1] + 0.4, -GAP, ROOF, "wall")
    z.box(CUT[0], 0, 11, END, RET, ROOF, "wall")
    for i in range(1, 9):
        x = CUT[0] + (CUT[1] - CUT[0]) * i / 9
        z.box(x - 0.05, -GAP, ROOF - 0.3, x + 0.05, RET, ROOF, "blackm")
    z.box(-7, -DEEP - 1, 11.2, CUT[0] - 0.3, 1.5, 11.3, "ceil")                       # slab of the floor above, round the opening
    z.box(CUT[1] + 0.3, -DEEP - 1, 11.2, LONG + 1, 1.5, 11.3, "ceil")
    z.box(CUT[0] - 0.4, -DEEP - 1, 11.2, CUT[1] + 0.4, -GAP - 0.3, 11.3, "ceil")
    z.box(-0.4, -DEEP + 6.25, 0, 0, 0, 11, "wall")                                   # children's room wall
    z.box(-6, -DEEP - 0.4, 0, KIT[0], -DEEP, 11, "wall")
    z.box(KIT[0], -DEEP - 0.4, KIT[2], KIT[1], -DEEP, 11, "wall")                    # opening towards the kitchen
    z.box(KIT[1], -DEEP - 0.4, 0, LONG + 0.4, -DEEP, 11, "wall")
    z.box(-6, -DEEP + 6.25, 0, -0.2, -DEEP + 6.65, 11, "wall")                       # passage side of the children's room
    z.box(-6, -DEEP, 0, -5.6, 0, 11, "wall")
    z.box(LONG, -DEEP, 0, LONG + 0.4, 1, 11, "wall")
    for q in ((0, -0.035, COL[0], 0), (COL[0], -OUT - 0.035, END + 0.05, -OUT), (0, -DEEP + 6.25, 0.035, 0), (END, RET - 0.035, LONG, RET), (END, -OUT - 0.035, END + 0.05, RET)):
        z.box(q[0], q[1], 0, q[2], q[3], 0.27, "skirt")
    # ceiling: flat border, raised deck, hanging ring, highest panel inside it
    edge = [(-6, -DEEP), (LONG, -DEEP), (LONG, -GAP), (-0.0, -GAP), (-0.0, -DEEP + 6.25), (-6, -DEEP + 6.25)]
    slab(z, edge, rounded(TRAY), HC, "ceil")
    deck, low, top = HC + 0.78, HC + 0.26, HC + 1.18
    for r, lo, hi in ((TRAY, HC, HC + 0.3), (RING, low, low + 0.3)):
        p = rounded(r)
        band(z, p, lo, hi, "ceil")
        band(z, rounded(grow(r, -0.004)), lo + 0.12, lo + 0.150, "gold")
        slab(z, rounded(grow(r, 0.12)), p, hi, "ceil")
        band(z, rounded(grow(r, 0.10)), hi + 0.005, hi + 0.04, "strip")
    slab(z, rounded(grow(TRAY, 1.0)), rounded(grow(RING, 0.42)), deck, "ceil")
    band(z, rounded(grow(TRAY, 1.0)), HC, deck, "ceil")
    band(z, rounded(grow(RING, 0.42)), low, top, "ceil")
    band(z, rounded(grow(RING, 0.424)), low + 0.12, low + 0.150, "gold")
    slab(z, rounded(grow(RING, 0.42)), rounded(RING), low, "ceil")
    slab(z, rounded(grow(RING, 0.42)), None, top, "champ")
    # strip along the sofa wall: higher, its edge hides a light that washes the wall
    z.box(-0.2, -GAP - 0.4, HI, CUT[0], 0.6, HI + 0.1, "ceil")
    z.box(0, -GAP - 0.06, HC, LONG, -GAP, HC + 0.2, "ceil")
    z.box(0, -GAP - 0.02, HC + 0.17, CUT[0], -GAP + 0.03, HC + 0.2, "strip")
    # black slot with four lit lengths, downlights, where the holes are cut
    z.box(9.2, -3.27, HC - 0.012, 16.4, -3.13, HC + 0.01, "blackm")
    for x in (9.9, 11.9, 13.9, 15.5):
        for k in range(6):
            z.turned(x + k * 0.085, -3.2, [(0.001, HC - 0.016), (0.03, HC - 0.016)], "track", 12, caps=False)
        lamp(sc, "SPOT", (x + 0.2, -3.2, HC - 0.05), 30, (1, 0.87, 0.71), size=0.03, spot=60, aim=(0, 0.42, -1))
    for x, y in ((1.0, -11.0), (1.3, -3.4), (5.5, -3.4), (20.3, -3.3), (26.0, -10.4), (5.5, -17.6), (12, -17.6)):
        z.turned(x, y, [(0.10, HC - 0.012), (0.14, HC - 0.012), (0.14, HC), (0.10, HC)], "blackm", 24, caps=False)
        z.turned(x, y, [(0.001, HC - 0.004), (0.10, HC - 0.004)], "track", 20, caps=False)
        lamp(sc, "SPOT", (x, y, HC - 0.06), 26, (1, 0.87, 0.71), size=0.03, spot=62, aim=(0, 0.25 if y > -4 else 0, -1))


def mould(b, x0, x1, top, r, lo=0.27, n=14, at=()):
    """Raised double bead that runs up from the skirting and turns over in a round-shouldered arch."""
    r = min(r, (x1 - x0) / 2 - 0.02)
    path = [(x0, lo)] + [(x0 + r - r * math.cos(a), top - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, n)]
    path += [(x1 - r + r * math.sin(a), top - r + r * math.cos(a)) for a in np.linspace(0, math.pi / 2, n)] + [(x1, lo)]
    prof = [(0, 0), (0, 0.035)] + [(0.045 - 0.045 * math.cos(a), 0.035 + 0.05 * math.sin(a)) for a in np.linspace(0.2, math.pi - 0.2, 6)]
    prof += [(0.095, 0.03), (0.15, 0.03)] + [(0.18 - 0.03 * math.cos(a), 0.03 + 0.028 * math.sin(a)) for a in np.linspace(0.2, math.pi - 0.2, 5)] + [(0.212, 0.0)]
    P = np.array(path)
    T = np.gradient(P, axis=0)
    T[0], T[-1] = (0, 1), (0, -1)
    T[1], T[-2] = (0, 1), (0, -1)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.stack([T[:, 1], -T[:, 0]], 1)                                             # points inwards
    m = len(prof)
    v = [(p[0] + q[0] * d, -h, p[1] + q[1] * d) for p, q in zip(P, N) for d, h in prof]
    b.at(*at)
    b.add(v, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(P) - 1) for j in range(m - 1)], "mould", True)


def ball(b, x, y, z, r, key, n=28):
    b.turned(x, y, [(max(r * math.sin(a), 1e-4), z - r * math.cos(a)) for a in np.linspace(0, math.pi, n // 2)], key, n, caps=False)


def wall_light(b, sc, x, at=(), out=lambda x, d, h: (x, -d, h)):
    b.at(*at)
    b.rod((x, -0.24, 3.55), (x, -0.24, 7.35), 0.026, "bronze", 12)
    b.rod((x, -0.24, 4.05), (x, 0, 4.05), 0.022, "bronze", 10)
    b.rod((x, -0.05, 4.05), (x, 0, 4.05), 0.1, "bronze", 24)
    b.rod((x, -0.052, 4.05), (x, -0.049, 4.05), 0.1, "bronze", 24)
    for h in (6.85, 5.9):
        ball(b, x, -0.24, h, 0.235, "opal")
        lamp(sc, "POINT", out(x, 0.5, h), 4.2, (1, 0.82, 0.62), 0.07)


def carved(b, x0, x1, z0, z1, at=(), key="accent", step=0.0125):
    """Carved accent panels in one deep colour: four staggered strips of reeds, plain capsules and climbing peonies, as a real relief."""
    nx, nz = round((x1 - x0) / step) + 1, round((z1 - z0) / step) + 1
    X, Z = np.meshgrid(np.linspace(0, x1 - x0, nx), np.linspace(0, z1 - z0, nz))
    H = np.full(X.shape, 0.055)

    def local(cx, cz, ang):
        dx, dz = X - cx, Z - cz
        return dx * math.cos(ang) + dz * math.sin(ang), -dx * math.sin(ang) + dz * math.cos(ang)

    def leaf(H, cx, cz, L, W, ang, lift=0.0):
        u, v = local(cx, cz, ang)
        t = (u / L).clip(0, 1)
        w = W * np.sin(math.pi * t ** 0.8) ** 0.8 * (1 + 0.05 * np.sin(40 * t)) + 1e-6
        q = np.abs(v) / w
        h = 0.030 + lift + 0.030 * (1 - q ** 2) - 0.013 * np.exp(-(v / 0.010) ** 2) + 0.0035 * np.sin((u / L * 9 + 1.6 * q) * 2 * math.pi)
        return np.where((u > 0) & (u < L) & (q < 1), h, H)

    def peony(H, cx, cz, R, seed):
        g = np.random.default_rng(seed)
        for k, (r, n, base) in enumerate(((1.0, 8, 0.030), (0.80, 7, 0.046), (0.58, 6, 0.060), (0.36, 5, 0.072), (0.20, 3, 0.080))):
            for i in range(n):
                a = 2 * math.pi * (i + 0.37 * k) / n + g.normal(0, 0.10)
                u, v = local(cx, cz, a)
                L, W = R * r * g.uniform(0.92, 1.06), R * r * 2.5 / n
                t = u / L
                edge = 1 + 0.05 * np.sin(v / W * 7 + i) + 0.03 * np.sin(v / W * 15 + k)
                q = (np.abs((t - 0.52) / (0.48 * edge)).clip(0, 9) ** 2.4 + np.abs(v / W) ** 2.4)
                h = base + 0.020 * t.clip(0, 1) ** 1.5 + 0.007 * (1 - (v / W) ** 2) + 0.0030 * np.sin(v / W * 13) * t.clip(0, 1) + 0.0025 * (i % 2)
                H = np.where(q < 1, h, H)
        d = np.hypot(X - cx, Z - cz)
        return np.where(d < 0.07 * R / 0.3, 0.100 + 0.004 * np.sin(70 * (X - cx)) * np.sin(70 * (Z - cz)), H)

    def stem(H, pts, w=0.017):
        for (ax, az), (cx, cz) in zip(pts, pts[1:]):
            L = math.hypot(cx - ax, cz - az)
            t = (((X - ax) * (cx - ax) + (Z - az) * (cz - az)) / L ** 2).clip(0, 1)
            d = np.hypot(X - ax - t * (cx - ax), Z - az - t * (cz - az))
            H = np.where(d < w, np.maximum(H, 0.034 + 0.022 * np.sqrt((1 - (d / w) ** 2).clip(0, 1))), H)
        return H

    w, top = (x1 - x0) / 4, z1 - z0
    big = w / 0.825
    # strip, from, to, kind, round at the bottom, round at the top
    parts = [(0, 0, 5.15, "flower", 1, 1), (0, 5.15, top, "reeds", 1, 0), (1, 0, 5.75, "reeds", 0, 1), (1, 5.75, top, "plain", 1, 0),
             (2, 0, 2.05, "plain", 0, 1), (2, 2.05, 7.35, "flower", 1, 1), (2, 7.35, top, "plain", 1, 0), (3, 0, 3.95, "flower", 0, 1), (3, 3.95, top, "plain", 1, 1)]
    for col, lo, hi, kind, rb, rt in parts:
        cx, r = (col + 0.5) * w, w / 2 - 0.075
        a, c = (lo + 0.075 + r if rb else lo - 1), (hi - 0.075 - r if rt else hi + 1)
        d = r - np.hypot(X - cx, Z - Z.clip(a, c))                                       # distance in from the capsule's edge
        cell = (X >= col * w) & (X <= (col + 1) * w) & (Z >= lo) & (Z <= hi)
        rim = np.exp(-((d + 0.012) / 0.016) ** 2) * 0.014
        if kind == "reeds":
            inner = 0.022 + 0.040 * np.abs(np.sin(math.pi * (X - cx + r) / (2 * r / 9)))
        elif kind == "plain":
            inner = np.full(X.shape, 0.026)
        else:
            F = np.full(X.shape, 0.024)
            g = np.random.default_rng(col * 7 + 3)
            z0f, z1f = max(lo, 0) + 0.35, hi - 0.35
            path = [(cx + 0.09 * math.sin(2.4 * (t - z0f) + col), t) for t in np.linspace(z0f, z1f, 40)]
            F = stem(F, path)
            n = round((z1f - z0f) / (0.42 * big))
            for i in range(n):                                                          # leaves alternate along the stem
                px, pz = path[int(39 * (i + 0.3) / n)]
                side = 1 if i % 2 else -1
                F = leaf(F, px, pz, big * g.uniform(0.40, 0.50), 0.115 * big, math.pi / 2 - side * g.uniform(0.55, 0.95), 0.004 * (i % 3))
            for i, f in enumerate((0.30, 0.68) if hi - lo > 4.5 else (0.52,)):
                px, pz = path[int(39 * f)]
                F = peony(F, px, pz, big * (0.345 if i == 0 else 0.30), col * 10 + i)
            F = leaf(F, *path[-1], 0.30 * big, 0.07 * big, 1.4)
            F = leaf(F, *path[-1], 0.27 * big, 0.07 * big, 2.1)
            inner = F
        t = (d / 0.022).clip(0, 1)
        t = t * t * (3 - 2 * t)
        H = np.where(cell, (0.055 + rim) * (1 - t) + inner * t, H)
        for e in (np.abs(X - col * w), np.abs(X - (col + 1) * w), np.abs(Z - lo), np.abs(Z - hi)):   # joints between the panels
            H = np.where(cell & (e < 0.010), 0.040, H)
    from scipy.ndimage import gaussian_filter
    H = 1.7 * gaussian_filter(H, 0.7)
    b.at(*at)
    v = np.stack([x0 + X, -0.02 - H, z0 + Z], -1).reshape(-1, 3)
    i = (np.arange(nz - 1)[:, None] * nx + np.arange(nx - 1)[None]).reshape(-1)
    b.add([tuple(q) for q in v.tolist()], np.stack([i, i + 1, i + nx + 1, i + nx], 1).tolist(), key, True)
    b.box(x1 - 0.004, -0.114, z0, x1 + 0.012, 0, z1, key)


def crane_panels(b, sc, cx, low, tall=4.95, out=0.05, thick=0.12):
    """Three slabs with a broken edge, the picture on the face, standing a little off the wall."""
    f = tall / 2060
    img = bpy.data.images.load(CRANES)
    W, D = img.size
    mat = picture_material("Crane panels", CRANES, 0.7)
    g = np.random.default_rng(12)
    for n, s in enumerate(SLABS):
        edge = []
        for (ax, ay), (bx, by) in zip(s, s[1:] + s[:1]):
            k = max(2, round(math.hypot(bx - ax, by - ay) / 14))
            for i in range(k):
                t = i / k
                edge.append((ax + (bx - ax) * t + g.normal(0, 2.2), ay + (by - ay) * t + g.normal(0, 2.2)))
        place = [(cx + (x - 822) * f, low + (2060 - y) * f) for x, y in edge]
        me, m = bpy.data.meshes.new(f"Crane panel {n + 1}"), len(edge)
        me.from_pydata([(x * FT, -(out + thick) * FT, h * FT) for x, h in place], [], [tuple(range(m))])
        uv = me.uv_layers.new()
        for lp in me.loops:
            x, y = edge[lp.vertex_index]
            uv.data[lp.index].uv = (x / W, 1 - y / D)
        me.materials.append(mat)
        o = bpy.data.objects.new(me.name, me)
        sc.collection.objects.link(o)
        c = (sum(x for x, _ in place) / m, sum(h for _, h in place) / m)
        ring = [[(x + g.normal(0, 0.006) + (x - c[0]) * q, -(out + d), h + g.normal(0, 0.006) + (h - c[1]) * q * 0.3) for x, h in place] for d, q in ((thick * 0.55, 0.018), (0.0, 0.0))]
        v = [(x, -(out + thick), h) for x, h in place] + ring[0] + ring[1]
        b.at()
        b.add(v, [(r * m + i, r * m + (i + 1) % m, (r + 1) * m + (i + 1) % m, (r + 1) * m + i) for r in range(2) for i in range(m)], "accent")


def sofa_wall(z, sc):
    for x0, x1, r in ((0.5, 5.0, 0.85), (5.5, 6.95, 0.7), (7.45, 8.9, 0.7), (9.4, 11.5, 0.85)):
        mould(z, x0, x1, 9.05, r)
    for x in (6.225, 8.175):
        wall_light(z, sc, x)
    if CRANES:
        a, c = 1.15, 4.35
        crane_panels(z, sc, 2.75, 3.4)
    else:
        a, c, lo, hi = 1.15, 4.35, 3.35, 7.95                                           # the picture, 3'-2" x 4'-7"
        for q in ((a - 0.05, lo - 0.05, a, hi + 0.05), (c, lo - 0.05, c + 0.05, hi + 0.05), (a, lo - 0.05, c, lo), (a, hi, c, hi + 0.05)):
            z.box(q[0], -0.14, q[1], q[2], -0.01, q[3], "gold")
        sheet(sc, "Picture", [(a, -0.1, lo), (c, -0.1, lo), (c, -0.1, hi), (a, -0.1, hi)], picture_material("Picture", f"{MADE}/art.png", 0.75))
    lamp(sc, "SPOT", ((a + c) / 2, -2.6, HC - 0.02), 45, (1, 0.84, 0.66), 0.05, aim=(0, 0.52, -0.9), spot=48, blend=0.9)


# --- furniture ------------------------------------------------------------------------------
def cushion(b, x0, y0, z0, x1, y1, z1, key, e=7.0, n=22, crease=0.02, seed=0, lean=0.0, crown=0.0):
    """Upholstered cushion with a soft crown and light creases."""
    r = np.random.default_rng(seed)
    k = Zone("tmp", False)
    puff(k, x0, y0, z0, x1, y1, z1, key, e, n)
    v = np.array(k.v)
    c, h = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]), np.array([x1 - x0, y1 - y0, z1 - z0]) / 2
    q = (v - c) / h
    d = sum(np.sin(v @ r.normal(0, 3.2, 3) + r.uniform(0, 6)) for _ in range(5)) / 5
    v += q * (crease * d)[:, None]
    thin = int(h.argmin())
    o = [i for i in range(3) if i != thin]
    v[:, thin] += np.sign(q[:, thin]) * crown * (1 - q[:, o[0]] ** 2).clip(0) * (1 - q[:, o[1]] ** 2).clip(0)
    v[:, 1] += lean * (v[:, 2] - z0)
    b.add([tuple(p) for p in v], k.f, key, True)


def sofa(b, cx, cy, w, d, face, seats=3, cushions=(), seed=0, key="sofa"):
    """Slim-armed sofa on thin black legs. Local -y is the front."""
    b.at(cx, cy, 0, face)
    k, h, arm = w / 2, d / 2, 0.42
    for x in (-k + 0.25, k - 0.25):
        for y in (-h + 0.25, h - 0.25):
            b.rod((x, y, 0), (x, y, 0.5), 0.045, "blackm", 12)
    cushion(b, -k + 0.05, -h + 0.06, 0.45, k - 0.05, h - 0.03, 0.98, key, 16, 14, 0.004, seed)
    for s in (-1, 1):
        a, c = sorted((s * k, s * (k - arm)))
        cushion(b, a, -h, 0.45, c, h, 2.08, key, 11, 16, 0.006, seed + 3 + s)
    cushion(b, -k + 0.1, h - 0.45, 0.5, k - 0.1, h, 2.45, key, 14, 14, 0.006, seed + 7)
    s = (w - 2 * arm) / seats
    for i in range(seats):
        u = -k + arm + i * s
        cushion(b, u + 0.012, -h - 0.05, 0.97, u + s - 0.012, h - 0.42, 1.55, key, 9, 22, 0.012, seed + 10 + i, crown=0.05)
        cushion(b, u + 0.015, h - 1.02, 1.5, u + s - 0.015, h - 0.36, 2.86, key, 6, 22, 0.022, seed + 20 + i, lean=0.13, crown=0.07)
    for u, kind, size, roll, out in cushions:
        pillow(b, u, h - 1.24 - out, 1.56 + size[1] / 2, size[0], size[1], 0.52, kind, 0.3, 0.0, roll, 20)


def twigs(b, x, y, z, seed=0, n=13, reach=1.55):
    """Olive branches in a vase."""
    r = np.random.default_rng(seed)
    for i in range(n):
        a, up = r.uniform(0, 2 * math.pi), r.uniform(0.75, 1.25)
        out = r.uniform(0.35, 1.0)
        pts = [np.array([x, y, z])]
        d = np.array([math.cos(a) * out * 0.6, math.sin(a) * out * 0.6, up])
        for _ in range(7):
            d = d + r.normal(0, 0.10, 3) + np.array([0, 0, -0.045])
            pts.append(pts[-1] + d / np.linalg.norm(d) * reach / 7 * up)
        for p, q in zip(pts, pts[1:]):
            b.rod(tuple(p), tuple(q), 0.011, "twig", 5)
            t = (q - p) / np.linalg.norm(q - p)
            for _ in range(4):
                o = p + (q - p) * r.uniform(0, 1)
                s = np.cross(t, r.normal(0, 1, 3))
                s /= np.linalg.norm(s)
                f = t * 0.65 + s * 0.8 + np.array([0, 0, 0.05])
                f /= np.linalg.norm(f)
                g = np.cross(f, s + r.normal(0, 0.4, 3))
                g /= np.linalg.norm(g)
                m, L, wd = np.cross(f, g), r.uniform(0.16, 0.27), r.uniform(0.028, 0.042)
                v = [o, o + f * L * 0.35 + g * wd + m * 0.008, o + f * L * 0.7 + g * wd * 0.8 + m * 0.008, o + f * L, o + f * L * 0.7 - g * wd * 0.8 + m * 0.008, o + f * L * 0.35 - g * wd + m * 0.008]
                b.add([tuple(k) for k in v], [(0, 1, 2, 3), (0, 3, 4, 5)], "olive" if r.random() < 0.65 else "olive2")


def vase(b, x, y, z, s=1.0):
    b.turned(x, y, [(0.001, z), (0.24 * s, z), (0.31 * s, z + 0.08 * s), (0.33 * s, z + 0.4 * s), (0.31 * s, z + 0.62 * s), (0.2 * s, z + 0.74 * s), (0.17 * s, z + 0.8 * s), (0.19 * s, z + 0.9 * s),
                    (0.16 * s, z + 0.9 * s), (0.14 * s, z + 0.78 * s), (0.001, z + 0.7 * s)], "stoneb", 36, caps=False)


def round_table(b, x, y, r, h, base, top="calacatta"):
    b.at()
    b.turned(x, y, [(0.001, h - 0.12), (r - 0.02, h - 0.12), (r, h - 0.10), (r, h - 0.02), (r - 0.02, h), (0.001, h)], top, 72, caps=False)
    b.turned(x, y, [(r - 0.05, h - 0.17), (r + 0.012, h - 0.17), (r + 0.012, h - 0.09), (r - 0.05, h - 0.09)], "gold", 72, caps=False)
    drum(b, x, y, base, 0, h - 0.13)


def drum(b, x, y, r, z0, z1):
    b.turned(x, y, [(r - 0.01, z0 + 0.03), (r - 0.01, z1)], "ven", 60)
    q = np.linspace(0, 2 * math.pi, 81)
    ribbed(b, [(x + r * math.cos(t), y + r * math.sin(t)) for t in q], z0 + 0.06, z1 - 0.05, "ven", 0.12, 0.05)
    for h in (z0, z1 - 0.06):
        b.turned(x, y, [(0.001, h), (r + 0.07, h), (r + 0.07, h + 0.06), (0.001, h + 0.06)], "gold", 60, caps=False)


def furniture(z, sc):
    main, pair = ("v_brick", PAIR) if CALM else ("sofa", "sofa")
    c3 = "hounds" if CALM else "boucle"
    c1, c2 = ("v_accent", "v_gold") if BROWN else ("v_gold", "boucle")
    sofa(z, 6.55, -1.72, 7.3, 2.95, "S", cushions=((-2.35, "hounds" if CALM else c1, (1.65, 1.35), 0.05, 0.0), (-1.55, "boucle", (1.4, 1.2), -0.06, 0.28)), seed=1, key=main)
    sofa(z, 1.65, -7.6, 7.0, 2.95, "E", cushions=((2.2, c1, (1.5, 1.3), -0.05, 0.0), (-2.3, c3, (1.45, 1.25), 0.05, 0.0)), seed=40, key=pair)
    sofa(z, 11.95, -7.0, 6.6, 2.95, "W", cushions=((-2.1, c3, (1.5, 1.3), 0.05, 0.0), (2.1, c1, (1.45, 1.25), 0.05, 0.0)), seed=80, key=pair)
    # rug under the group
    sheet(sc, "Rug", [(2.6, -12.3, 0.055), (11.6, -12.3, 0.055), (11.6, -2.3, 0.055), (2.6, -2.3, 0.055)], picture_material("Rug", f"{MADE}/rug.png", 0.97, f"{MADE}/rug_h.png"))
    z.at()
    z.box(2.6, -12.3, 0, 11.6, -2.3, 0.05, "bowl")
    # centre table with a vase of olive, a book and a bowl; a side table at each end of the sofa
    round_table(z, 6.7, -7.0, 1.6, 1.2, 0.95, "ven" if CALM else "calacatta")
    round_table(z, 8.15, -8.75, 0.85, 0.92, 0.5, "smoke" if CALM else "emperador")
    jar(z, 6.1, -6.5, 1.2, 1.0, False)
    twigs(z, 6.1, -6.5, 1.75, 3, 11, 1.45)
    jar(z, 6.85, -6.2, 1.2, 0.95, True)
    z.soft(6.45, -7.85, 1.2, 7.55, -7.05, 1.33, "cover", 0.012, 2)
    z.box(6.47, -7.83, 1.225, 7.56, -7.07, 1.305, "page")
    z.soft(6.55, -7.77, 1.33, 7.45, -7.13, 1.43, ("lam" if MUSTARD else "v_rust") if BROWN else "v_emerald", 0.012, 2)
    z.turned(7.0, -7.45, [(0.001, 1.43), (0.14, 1.43), (0.3, 1.56), (0.36, 1.68), (0.34, 1.68), (0.27, 1.58), (0.001, 1.5)], "bowl", 40, caps=False)
    round_table(z, 1.45, -1.45, 0.78, 1.65, 0.32)
    round_table(z, 11.05, -1.5, 0.78, 1.65, 0.32)
    clay_arch(z, 11.0, -1.5, 1.65, 1.15, 0.35, 5)
    z.soft(1.1, -1.85, 1.65, 1.85, -1.25, 1.75, "cover", 0.012, 2)
    z.turned(1.5, -1.55, [(0.001, 1.75), (0.1, 1.75), (0.2, 1.84), (0.24, 1.93), (0.22, 1.93), (0.001, 1.8)], "bowl", 32, caps=False)
    planter(z, sc)
    # the near side of the dining table, where the plan has it
    z.at()
    z.soft(17.3, -11.8, 2.36, 20.9, -6.1, 2.5, "calacatta", 0.05, 3)
    z.box(17.36, -11.74, 2.33, 20.84, -6.16, 2.365, "gold")
    for y in (-10.4, -7.5):
        drum(z, 19.1, y, 0.62, 0, 2.37)
    for y in (-7.2, -8.95, -10.7):
        dining_chair(z, 16.55, y, 0)
        dining_chair(z, 21.65, y, math.pi)
    boat(z, 19.1, -8.95, 2.5)


def tube(b, pts, r, key, n=16, closed=False, flat=None):
    """Skin swept along a path. r: one radius or one per point; flat: (sideways, upright) half sizes per point for a cushion-like section."""
    P = np.array(pts, float)
    m = len(P)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    R = np.broadcast_to(np.asarray(r, float), (m,)) if flat is None else None
    v = []
    u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < 0.9 else (0, 1, 0))
    for k in range(m):
        if flat is not None:
            u = np.cross(T[k], (0, 0, 1))
        u = u - T[k] * (u @ T[k])
        u /= np.linalg.norm(u)
        w = np.cross(u, T[k])
        for i in range(n):
            c, q = math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)
            if flat is None:
                e = P[k] + (u * c + w * q) * R[k]
            else:
                e = P[k] + u * math.copysign(abs(c) ** 0.55, c) * flat[k][0] + w * math.copysign(abs(q) ** 0.55, q) * flat[k][1]
            v.append(tuple(e))
    g = m if closed else m - 1
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) % m * n + (i + 1) % n, (k + 1) % m * n + i) for k in range(g) for i in range(n)]
    if not closed:
        f += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    b.add(v, f, key, True)


def dining_chair(b, x, y, turn):
    """Curved cream chair held in a bent bronze tube, facing the table; turn 0 looks along +x."""
    b.at()
    c, q = math.cos(turn), math.sin(turn)
    at = lambda u, v, h: (x + u * c - v * q, y + u * q + v * c, h)
    # seat
    n, rows = 48, 14
    v = []
    for k in range(rows + 1):
        t = -math.pi / 2 + math.pi * k / rows
        r, h = 0.80 * math.cos(t) ** 0.35 if 0 < k < rows else 0.0, 1.38 + 0.20 * math.copysign(abs(math.sin(t)) ** 0.7, math.sin(t))
        for i in range(n):
            a = 2 * math.pi * i / n
            e = (abs(math.cos(a)) ** 2.6 + abs(math.sin(a)) ** 2.6) ** (-1 / 2.6)
            v.append(at(r * e * math.cos(a), r * e * math.sin(a), h))
    b.add(v, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(rows) for i in range(n)], "boucle", True)
    # wrap-around back, low at the arms and higher behind
    A = np.linspace(math.radians(62), math.radians(298), 41)
    s = np.sin((A - A[0]) / (A[-1] - A[0]) * math.pi)
    pts = [at(0.80 * math.cos(a), 0.84 * math.sin(a), 1.98 + 0.17 * w ** 1.4) for a, w in zip(A, s)]
    e = np.clip(np.minimum(np.arange(41), 40 - np.arange(41)) / 4, 0, 1)
    b_flat = [(0.02 + 0.095 * math.sqrt(1 - (1 - k) ** 2), 0.03 + (0.20 + 0.24 * w ** 1.4) * math.sqrt(1 - (1 - k) ** 2)) for k, w in zip(e, s)]
    tube(b, pts, None, "boucle", 28, flat=b_flat)
    # bronze tube round the outside, coming down as the front legs
    B = np.linspace(math.radians(52), math.radians(308), 41)
    rail = [at(0.98 * math.cos(a), 1.0 * math.sin(a), 1.84) for a in B]
    x0, y0 = 0.98 * math.cos(B[0]), math.sin(B[0])
    down = [at(x0 + 0.10 * (1 - math.cos(t)), y0 - 0.13 * math.sin(t), 1.84 - 0.16 * (1 - math.cos(t))) for t in np.linspace(math.pi / 2, 0.2, 7)]
    foot = lambda k: at(x0 + 0.14, (y0 - 0.12) * k, 0)
    left = [foot(1)] + down
    right = [at(x0 + 0.10 * (1 - math.cos(t)), -(y0 - 0.13 * math.sin(t)), 1.84 - 0.16 * (1 - math.cos(t))) for t in np.linspace(0.2, math.pi / 2, 7)] + [foot(-1)]
    tube(b, left + rail + right, 0.042, "bronze", 14)
    for a in (math.radians(142), math.radians(218)):
        b.rod(at(0.98 * math.cos(a), math.sin(a), 1.84), at(1.02 * math.cos(a), 0.9 * math.sin(a), 0), 0.04, "bronze", 14)
    # ring under the seat
    tube(b, [at(0.66 * math.cos(a), 0.66 * math.sin(a), 1.17) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.03, "bronze", 10, True)
    for a in (0.72, -0.72, 2.45, -2.45):
        b.rod(at(0.66 * math.cos(a), 0.66 * math.sin(a), 1.17), at(0.80 * math.cos(a), 0.88 * math.sin(a), 1.17), 0.026, "bronze", 10)


def boat(b, x, y, z, L=1.35):
    """Black carved boat bowl with a ball resting in it, set along the table."""
    n, k = 60, 15
    v = []
    for side in (0, 1):
        for i in range(n + 1):
            t = -1 + 2 * i / n
            half = 0.36 * (1 - abs(t) ** 2.1) ** 0.8 + 0.004
            keel, rim = 0.03 + 0.62 * abs(t) ** 2.4, 0.27 + 0.42 * abs(t) ** 2.2
            for j in range(k):
                a = -1 + 2 * j / (k - 1)
                d = 0.016 * math.sin(9 * t * 3.1 + 5 * a) * math.sin(13 * a + 7 * t)                   # tool marks
                w = max(half - 0.035 * side, 0.001)
                v.append((x + a * w * (1 + d), y + t * L * (1 - 0.02 * side), z + (keel + 0.05 * side) + (rim - keel - 0.05 * side) * abs(a) ** 2.2 + d * (0 if j in (0, k - 1) else 1)))
    m = (n + 1) * k
    f = [(s * m + i * k + j, s * m + (i + 1) * k + j, s * m + (i + 1) * k + j + 1, s * m + i * k + j + 1) for s in (0, 1) for i in range(n) for j in range(k - 1)]
    f += [(i * k + j, (i + 1) * k + j, m + (i + 1) * k + j, m + i * k + j) for i in range(n) for j in (0, k - 1)]
    b.at()
    b.add(v, f, "stoneb", True)
    ball(b, x, y + 0.42, z + 0.34, 0.2, "stoneb", 28)


def clay_arch(b, x, y, z, s=1.0, turn=0.0, seed=0):
    """Arched clay vase with dry grasses."""
    b.at()
    c, q = math.cos(turn), math.sin(turn)
    P = [(-0.3, 0.02), (-0.31, 0.2)] + [(-0.3 * math.cos(t), 0.36 + 0.24 * math.sin(t)) for t in np.linspace(0, math.pi, 15)] + [(0.31, 0.2), (0.3, 0.02)]
    r = [0.15, 0.17] + [0.165 + 0.03 * math.sin(t) for t in np.linspace(0, math.pi, 15)] + [0.17, 0.15]
    tube(b, [(x + u * s * c, y + u * s * q, z + h * s) for u, h in P], np.array(r) * s, "clay", 26)
    b.turned(x, y, [(h_r * s, z + h * s) for h_r, h in ((0.17, 0.68), (0.115, 0.82), (0.08, 0.93), (0.085, 1.04), (0.06, 1.04), (0.05, 0.9))], "clay", 26, caps=False)
    g = np.random.default_rng(seed)
    for _ in range(17):
        a, o, L = g.uniform(0, 2 * math.pi), g.uniform(0.15, 0.75), g.uniform(0.8, 1.35) * s
        pts = [np.array([x + o * L * t ** 1.6 * math.cos(a), y + o * L * t ** 1.6 * math.sin(a), z + 0.98 * s + L * t * (1 - 0.18 * o * t)]) for t in np.linspace(0, 1, 8)]
        for i, (u, w) in enumerate(zip(pts, pts[1:])):
            b.rod(tuple(u), tuple(w), 0.006, "dry", 5)
            for _ in range(0 if i < 3 else 7):
                e = u + (w - u) * g.uniform()
                d = (w - u) / np.linalg.norm(w - u) + g.normal(0, 0.45, 3)
                e2 = e + d * g.uniform(0.05, 0.10)
                k = np.cross(d, g.normal(0, 1, 3))
                k *= 0.011 / np.linalg.norm(k)
                b.add([tuple(e), tuple((e + e2) / 2 + k), tuple(e2), tuple((e + e2) / 2 - k)], [(0, 1, 2, 3)], "dry")


def jar(b, x, y, z, s, tall):
    """Two-tone bronze jar with a dark textured band."""
    p = ((0.20, 0), (0.22, 0.02), (0.22, 0.13), (0.215, 0.14), (0.215, 0.48), (0.22, 0.49), (0.21, 0.6), (0.15, 0.72), (0.08, 0.79), (0.07, 0.9), (0.10, 0.96), (0.085, 0.96), (0.055, 0.88)) if tall else \
        ((0.31, 0), (0.33, 0.02), (0.33, 0.12), (0.325, 0.13), (0.325, 0.42), (0.33, 0.43), (0.31, 0.56), (0.24, 0.66), (0.15, 0.70), (0.14, 0.70), (0.13, 0.62))
    b.at()
    for a, c, key in ((0, 4, "bronze"), (3, 5, "darkbz"), (4, len(p), "bronze")):
        b.turned(x, y, [(r * s, z + h * s) for r, h in p[a:c]], key, 44, caps=False)


def ribbed(b, path, z0, z1, key, pitch=0.13, depth=0.05):
    """Reeded skin along an open path on the floor; outside is to the right of travel."""
    P = np.array(path)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = round(L[-1] / pitch)
    u = np.linspace(0, L[-1], n * 8 + 1)
    x, y = np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1])
    t = np.stack([np.gradient(x, u), np.gradient(y, u)], 1)
    t /= np.linalg.norm(t, axis=1)[:, None]
    o = depth * np.abs(np.sin(np.pi * u / L[-1] * n)) ** 0.7
    x, y = x + t[:, 1] * o, y - t[:, 0] * o
    m = len(u)
    b.at()
    b.add([(a, c, h) for h in (z0, z1) for a, c in zip(x, y)], [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], key, True)


def bow(x0, x1, yf, yb, r, n=10):
    """Front outline with rounded ends, left to right."""
    q = np.linspace(0, math.pi / 2, n)
    return [(x0, yb)] + [(x0 + r - r * math.cos(a), yf + r - r * math.sin(a)) for a in q] + [(x1 - r + r * math.sin(a), yf + r - r * math.cos(a)) for a in q] + [(x1, yb)]


def prism(b, path, z0, z1, key):
    n = len(path)
    b.at()
    b.add([(*p, z) for z in (z0, z1) for p in path], [tuple(range(n, 2 * n)), tuple(range(n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], key)


def grass(b, x, y, z, r, seed, n=70, high=1.0):
    """A clump of arching blades."""
    g = np.random.default_rng(seed)
    for _ in range(n):
        a, L, lean = g.uniform(0, 2 * math.pi), high * g.uniform(0.6, 1.1), g.uniform(0.25, 1.15)
        o = np.array([x + r * g.normal(0, 0.35), y + r * g.normal(0, 0.35), z])
        d, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        v = []
        for k in range(6):
            t = k / 5
            c = o + d * lean * L * t ** 1.7 * 0.75 + np.array([0, 0, L * (t - 0.42 * lean * t ** 2.4)])
            w = 0.022 * (1 - t ** 2.5) + 0.002
            v += [c - side * w, c + side * w]
        b.add([tuple(p) for p in v], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(5)], "olive" if g.random() < 0.5 else "blade", True)


def trailing(b, x, y, z, seed, drop):
    """A strand that creeps over the edge of the stone and hangs."""
    g = np.random.default_rng(seed)
    pts = [np.array([x, y + 0.45, z + 0.05]), np.array([x + 0.03, y + 0.12, z + 0.13]), np.array([x + 0.05, y - 0.10, z + 0.02])]
    while pts[0][2] - pts[-1][2] < drop:
        pts.append(pts[-1] + np.array([g.normal(0, 0.035), g.normal(-0.004, 0.012), -0.11]))
    for p, q in zip(pts, pts[1:]):
        b.rod(tuple(p), tuple(q), 0.008, "olive", 5)
        for _ in range(3):
            o = p + (q - p) * g.uniform()
            f = np.array([g.normal(0, 1), -abs(g.normal(0.5, 0.5)), g.normal(-0.2, 0.5)])
            f /= np.linalg.norm(f)
            s = np.cross(f, (0, 0, 1.0))
            s /= max(np.linalg.norm(s), 1e-3)
            L = g.uniform(0.07, 0.13)
            v = [o, o + f * L * 0.45 + s * L * 0.42, o + f * L, o + f * L * 0.45 - s * L * 0.42]
            b.add([tuple(k) for k in v], [(0, 1, 2, 3)], "blade")


def planter(z, sc):
    """Indoor garden under the cut-out: ribbed stone trough with rounded ends, a raised tier, a fluted stone wall and layered planting."""
    g = np.random.default_rng(12)
    x0, x1, yf, yb = END + 0.12, 20.75, -2.22, RET - 0.1
    prism(z, bow(x0 + 0.16, x1 - 0.16, yf + 0.16, 0, 0.62), 0, 0.2, "blackm")                       # recessed plinth with a glow
    prism(z, bow(x0 + 0.10, x1 - 0.10, yf + 0.10, 0, 0.66), 0.165, 0.195, "strip")
    prism(z, bow(x0, x1, yf, yb, 0.75), 0.2, 1.36, "trav")
    ribbed(z, bow(x0, x1, yf, yb, 0.75), 0.24, 1.36, "trav")
    prism(z, bow(x0 - 0.06, x1 + 0.06, yf - 0.06, yb, 0.79), 0.2, 0.245, "gold")
    # stone rim, open in the middle
    out, inn = bow(x0 - 0.08, x1 + 0.08, yf - 0.08, yb, 0.82), bow(x0 + 0.17, x1 - 0.17, yf + 0.17, yb, 0.62)
    n = len(out)
    for a, c, f in ((out, inn, 1.5),):
        z.add([(*p, h) for h in (1.36, f) for q in (a, c) for p in q],
              [k for i in range(n - 1) for k in ((2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i), (i, i + 1, 2 * n + i + 1, 2 * n + i), (n + i + 1, n + i, 3 * n + i, 3 * n + i + 1))], "travp")
    prism(z, inn, 1.36, 1.42, "soil")
    # raised tier at the back
    tx, ty, th = 15.6, -0.78, 2.25
    prism(z, bow(tx, x1 - 0.05, ty, yb, 0.5), 1.4, th - 0.1, "trav")
    ribbed(z, bow(tx, x1 - 0.05, ty, yb, 0.5), 1.42, th - 0.1, "trav")
    prism(z, bow(tx - 0.06, x1, ty - 0.06, yb, 0.54), th - 0.1, th, "travp")
    prism(z, bow(tx + 0.12, x1 - 0.17, ty + 0.12, yb, 0.4), th, th + 0.012, "soil")
    # fluted stone wall behind, from the planter to the beam
    m = 26
    w = (LONG - 6.0 - END - 0.04) / m
    v, f = [], []
    for i in range(m):
        k = len(v)
        v += [(END + 0.04 + w * (i + 0.5 - 0.47 * math.cos(math.pi * j / 8)), RET - 0.03 - 0.09 * math.sin(math.pi * j / 8), h) for h in (1.36, 9.55) for j in range(9)]
        f += [(k + j, k + j + 1, k + j + 10, k + j + 9) for j in range(8)]
    z.at()
    z.add(v, f, "travp", True)
    z.box(END + 0.02, RET - 0.034, 1.36, 21.0, RET - 0.028, 9.55, "groove")
    # pebbles and three stone spheres
    for i in range(900):
        x, y = g.uniform(x0 + 0.3, x1 - 0.3), g.uniform(yf + 0.3, ty + 0.05 if i % 7 else yb - 0.1)
        top = th + 0.01 if x > tx + 0.15 and y > ty + 0.15 else 1.42
        if x > tx - 0.1 and ty - 0.12 < y < ty + 0.14:
            continue
        r = g.uniform(0.035, 0.085)
        z.turned(x, y, [(0.001, top - r * 0.3), (r * 0.8, top - r * 0.1), (r, top + r * 0.25), (r * 0.7, top + r * 0.6), (0.001, top + r * 0.72)], ("bowl", "page", "travp")[i % 3], 9, g.uniform(0.75, 1.1), g.uniform(0.75, 1.1), caps=False)
    for x, y, r in ((14.75, -1.62, 0.36), (15.42, -1.78, 0.23), (17.75, -1.72, 0.29)):
        ball(z, x, y, 1.42 + r * 0.94, r, "travp", 40)
    # planting: tall at the back, broad leaves in the middle, grasses and trailers at the front
    for i, (x, y, s) in enumerate(((16.35, -0.12, 1.75), (18.25, 0.02, 2.05), (20.0, -0.12, 1.75))):
        place(z, 1, "plant.floor-tall", x, y, th - 1.72 * s, 95 * i + 30, s)
    for i, (x, y, s, h) in enumerate(((14.75, -0.55, 1.75, 1.42), (16.35, -1.35, 1.15, 1.42), (17.3, -0.25, 1.0, th), (18.75, -1.4, 1.25, 1.42), (20.1, -1.35, 1.1, 1.42), (19.2, -0.25, 1.0, th))):
        place(z, 1, "plant.floor-02", x, y, h - 1.08 * s, 63 * i + 15, s)
    z.at()
    for i, (x, y, h) in enumerate(((14.3, -1.25, 1.05), (15.75, -1.3, 1.15), (17.15, -1.6, 1.0), (18.2, -1.35, 1.1), (19.5, -1.65, 1.0), (20.45, -1.7, 0.9), (15.85, -0.45, 0.9))):
        grass(z, x, y, th if y > -0.6 else 1.42, 0.35, i, 75, h)
    for i in range(16):
        x = 14.95 + i * 0.36 + g.uniform(-0.1, 0.1)
        trailing(z, x, yf - 0.06, 1.5, i, g.uniform(0.25, 0.75))
    for x in (14.35, 16.0, 17.6, 19.4):                                                              # small uplights grazing the flutes
        lamp(sc, "SPOT", (x, -0.35, 2.4 if x > tx else 1.55), 9, (1, 0.86, 0.68), 0.03, aim=(0, 0.16, 1), spot=60)


def bubbles():
    """Crackled amber glass, bright inside, darker veins."""
    import build_plan as bp
    nt = bp.M["amber"].node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    c, v, r = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeValToRGB")
    v.feature, v.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 42
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = 0.0, (0.20, 0.085, 0.022, 1)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = 0.16, (1.0, 0.60, 0.27, 1)
    nt.links.new(c.outputs["Object"], v.inputs["Vector"])
    nt.links.new(v.outputs["Distance"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], b.inputs["Emission Color"])
    nt.links.new(r.outputs["Color"], b.inputs["Base Color"])


def unpot():
    """Takes the nursery pots off the plants, which grow straight out of the planter."""
    import bmesh
    for me in {o.data for o in bpy.data.objects if "/ plant." in o.name}:
        off = []
        for i, m in enumerate(me.materials):
            h = [me.vertices[v].co.z / FT for f in me.polygons if f.material_index == i for v in f.vertices]
            if h and "leaves" not in m.name and max(h) < 1.9:
                off.append(i)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in off], context="FACES")
        bm.to_mesh(me)
        bm.free()
        print("unpot", me.name, [m.name for m in me.materials], off, len(me.polygons))


def tv_wall(z, sc):
    """The TV unit as the carpenter has built it (12'-11" long), finished in veneer and laminate.
    u runs from the shelf end to the arch end, d out from the wall; seen from the sofas u goes left to right."""
    X0, L, D, top = 15.4, 12.9, 0.85, HC
    W = lambda u, d: (X0 - u, -DEEP + d)
    local = lambda: z.at(X0, -DEEP, 0, "N")
    led = 1.92                                                                                      # top of the low units

    def sheet_uv(pts, d, key, grain=True):                                                           # flat face, grain running up
        k = 1 / (1.25 / FT)
        z.add([(u, -d, h) for u, h in pts], [tuple(range(len(pts)))], key, False, [[(u * k, h * k) if grain else (h * k, u * k) for u, h in pts]])

    def board(pts, d0, d1, key):                                                                     # outline in elevation, given thickness
        n = len(pts)
        z.add([(u, -d, h) for d in (d1, d0) for u, h in pts], [tuple(range(n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], key)

    def round_rect(a, b, lo, hi, r, n=10):
        q = np.linspace(0, math.pi / 2, n)
        return [(x + r * math.cos(t + o), y + r * math.sin(t + o)) for x, y, o in ((b - r, hi - r, 0), (a + r, hi - r, math.pi / 2), (a + r, lo + r, math.pi), (b - r, lo + r, 1.5 * math.pi)) for t in q]
    local()
    # back panel in veneer, brass lines on the joints, an arch cut out of it
    s0, ac, ar, spring = 1.55, 10.98, 1.08, 7.35
    joints = [s0, 3.9, 6.25, 8.6]
    for a, b in zip(joints, joints[1:] + [ac - ar - 0.13]):
        sheet_uv([(a, led), (b, led), (b, top), (a, top)], D, "ven")
    arc = [(ac + (ar + 0.13) * math.cos(t), spring + (ar + 0.13) * math.sin(t)) for t in np.linspace(math.pi, 0, 41)]
    for (a, h), (b, k) in zip(arc, arc[1:]):
        sheet_uv([(a, h), (b, k), (b, top), (a, top)], D, "ven")
    sheet_uv([(ac + ar + 0.13, led), (L, led), (L, top), (ac + ar + 0.13, top)], D, "ven")
    for u in joints[1:]:
        z.box(u - 0.012, -D - 0.006, led, u + 0.012, -D + 0.01, top, "gold")
    z.box(L - 0.03, -D, led, L, 0, top, "ven")
    z.box(s0, -D, led, s0 + 0.04, 0, top, "ven")
    for x in (s0 + 0.19, s0 + 0.45, L - 0.50, L - 0.22):                                              # strips of turned beads at both ends
        beads(z, x, -D, led, top)
    # the arch: brass edge, cream laminate lining with a reeded back, light tucked round it
    inner = [(ac - ar, led)] + [(ac + ar * math.cos(t), spring + ar * math.sin(t)) for t in np.linspace(math.pi, 0, 41)] + [(ac + ar, led)]
    outer = [(ac - ar - 0.13, led)] + arc + [(ac + ar + 0.13, led)]
    n = len(inner)
    z.add([(u, -D - 0.02, h) for q in (outer, inner) for u, h in q] + [(u, -D + 0.02, h) for u, h in outer], [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)] + [(k, k + 1, 2 * n + k + 1, 2 * n + k) for k in range(n - 1)], "gold", True)
    z.add([(u, -d, h) for d in (D + 0.02, 0.08) for u, h in inner], [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], "beige" if CALM else "accent" if MUSTARD else "lamc", True)
    ring = [(ac + (u - ac) * 0.985, h if h < spring else spring + (h - spring) * 0.985) for u, h in inner]
    z.add([(u, -d, h) for d in (0.20, 0.13) for u, h in ring], [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], "halo")
    m = 16
    v, f = [], []
    for i in range(m):
        k, c, w = len(v), ac - ar + 2 * ar * (i + 0.5) / m, 2 * ar / m * 0.48
        hi = spring + math.sqrt(max(ar ** 2 - (c - ac) ** 2, 0)) + 0.05
        v += [(c - w * math.cos(math.pi * j / 6), -0.08 - 0.05 * math.sin(math.pi * j / 6), h) for h in (led, hi) for j in range(7)]
        f += [(k + j, k + j + 1, k + j + 8, k + j + 7) for j in range(6)]
    z.add(v, f, "beige" if CALM else "accent" if MUSTARD else "lamc", True)
    # raised TV board in the sofa colour, floating on light, and the TV
    a, b, lo, hi = 2.3, 9.35, 2.6, 6.65
    board(round_rect(a + 0.05, b - 0.05, lo + 0.05, hi - 0.05, 0.28), D, D + 0.10, "led")
    board(round_rect(a, b, lo, hi, 0.32), D + 0.12, D + 0.24, "ven2" if BROWN else "lam")
    board(round_rect(a - 0.018, b + 0.018, lo - 0.018, hi + 0.018, 0.33), D + 0.13, D + 0.17, "gold")
    c, w, h = (a + b) / 2, 5.7, 3.25                                                                 # 75 inch
    y = (lo + hi) / 2
    z.soft(c - w / 2, -D - 0.40, y - h / 2, c + w / 2, -D - 0.24, y + h / 2, "blackm", 0.02, 2)
    z.box(c - w / 2 + 0.03, -D - 0.403, y - h / 2 + 0.04, c + w / 2 - 0.03, -D - 0.399, y + h / 2 - 0.03, "screen")
    # open shelves at the left end, lit from under each shelf
    z.box(0, -0.10, led, s0, 0, top, "ven" if BROWN else "lam")
    for h in (4.45, 6.3, 8.15):
        z.box(0, -D + 0.02, h - 0.09, s0, -0.10, h, "ven")
        z.box(0, -D + 0.008, h - 0.09, s0, -D + 0.02, h, "gold")
        z.box(0.06, -0.20, h - 0.105, s0 - 0.03, -0.15, h - 0.092, "halo")
    z.box(0, -D + 0.02, top - 0.10, s0, -0.1, top, "ven")
    z.box(0.06, -0.20, top - 0.115, s0 - 0.03, -0.15, top - 0.102, "halo")
    # low units: rounded end, seven drawers, floating over a line of light
    DC, r = 1.5, 0.42
    q = np.linspace(0, math.pi / 2, 12)
    plan = lambda e, tail=L: [W(-e, 0)] + [W(-e + (r + e) * (1 - math.cos(t)), DC + e - (r + e) * (1 - math.sin(t))) for t in q] + [W(tail + e, DC + e), W(tail + e, 0)]
    prism(z, plan(0), 0.52, 1.84, "ven")
    prism(z, plan(0.05, L - 0.04), 1.84, led, "ven")
    prism(z, plan(-0.35), 0.44, 0.52, "groove")
    prism(z, plan(-0.34), 0.485, 0.50, "opal")
    ribbed(z, [W(0, 0.05)] + [W(r * (1 - math.cos(t)), DC - r * (1 - math.sin(t))) for t in q], 0.54, 1.82, "ven", 0.10, 0.035)
    local()
    n = 7
    for i in range(n):
        a, b = r + (L - r) * i / n, r + (L - r) * (i + 1) / n
        z.soft(a + 0.012, -DC - 0.06, 0.55, b - 0.012, -DC + 0.02, 1.70, "beige" if BROWN else "lam", 0.012, 2)
        z.box(a + 0.012, -DC - 0.045, 1.715, b - 0.012, -DC + 0.01, 1.735, "gold")
    # things on show
    z.at()
    for u, d, h, kind in ((0.5, 0.5, 8.15, 0), (1.05, 0.45, 8.15, 1), (0.55, 0.5, 4.45, 2), (1.12, 0.45, 6.3, 3)):
        x, y = W(u, d)
        if kind == 0:
            jar(z, x, y, h, 0.85, False)
        elif kind == 1:
            jar(z, x, y, h, 0.95, True)
        elif kind == 2:
            vase(z, x, y, h, 0.95)
        else:
            z.turned(x, y, [(0.001, h), (0.12, h), (0.26, h + 0.12), (0.3, h + 0.26), (0.28, h + 0.26), (0.001, h + 0.08)], "bowl", 32, caps=False)
    for k, (w, key) in enumerate(((0.72, "cover"), (0.66, "lam"), (0.6, "bowl"))):                       # books
        x, y = W(0.45, 0.45)
        z.soft(x - w / 2, y - 0.28, 6.3 + k * 0.1, x + w / 2, y + 0.28, 6.395 + k * 0.1, key, 0.012, 2)
        x, y = W(1.0, 0.6)
        z.soft(x - w / 2, y - 0.3, led + k * 0.1, x + w / 2, y + 0.3, led + 0.095 + k * 0.1, key, 0.012, 2)
    ball(z, *W(1.0, 0.6), led + 0.45, 0.16, "bronze", 28)
    clay_arch(z, *W(ac - 0.05, 0.66), led, 1.55, 0.25, 9)
    # main door beside the shelves and the flush door past the arch, in the same veneer
    for a, b, hi, leaves in ((17.25, 22.4, 7.9, 2), (-0.9, 1.75, 7.0, 1)):
        z.box(a - 0.18, -DEEP, 0, b + 0.18, -DEEP + 0.05, hi + 0.18, "ven")
        w = (b - a) / leaves
        for i in range(leaves):
            z.box(a + i * w + 0.012, -DEEP, 0.03, a + (i + 1) * w - 0.012, -DEEP + 0.09, hi, "ven")
            x = a + i * w + (w - 0.3 if i == 0 else 0.3)
            z.rod((x, -DEEP + 0.2, 3.0), (x, -DEEP + 0.2, 4.6 if leaves == 2 else 3.5), 0.03, "bronze", 12)
        if leaves == 2:
            for x in (a + 0.45, a + w - 0.6, a + w + 0.6, b - 0.45):
                z.box(x - 0.01, -DEEP + 0.085, 0.03, x + 0.01, -DEEP + 0.095, hi, "gold")
    for u in (2.2, 5.8, 9.4):
        lamp(sc, "SPOT", (*W(u, 3.6), HC - 0.04), 55, (1, 0.87, 0.72), 0.05, aim=(0, -0.55, -0.9), spot=62, blend=0.9)


def rest_of_room(z, sc):
    """What the other corners of the room show: children's-room wall, dining end wall, pooja, passage doors, a look into the kitchen lobby."""
    # wall behind the side sofa: carved panels in one deep colour, a wide plain arch and two narrow arches with rod lights (or a wallpaper)
    e, a, c = (0, 0, 0, "E"), -DEEP + 6.25, 0.0
    if PAPER:
        lo, hi = 0.27, HC + 0.02
        sheet(sc, "Wallpaper", [(0.012, a, lo), (0.012, c, lo), (0.012, c, hi), (0.012, a, hi)], picture_material("Wallpaper", PAPER, 0.5))
    else:
        carved(z, a, a + PANEL, 0.27, HC + 0.01, e)
        for u0, u1, r in ((a + PANEL + 0.45, -4.5, 0.85), (-4.05, -2.5, 0.7), (-2.05, -0.5, 0.7)):
            mould(z, u0, u1, 9.05, r, at=e)
        for u in (-3.275, -1.275):
            wall_light(z, sc, u, e, lambda x, d, h: (d, x, h))
        for u in (a + 0.8, a + 2.2, a + 3.6):                                           # grazing light brings the carving out
            lamp(sc, "SPOT", (0.62, u, HC - 0.02), 42, (1, 0.86, 0.72), 0.04, aim=(-0.13, 0, -1), spot=66, blend=0.9)
    for y in (-3.6, -10.6) if PAPER else (-6.6,):
        lamp(sc, "SPOT", (2.7, y, HC - 0.04), 34, (1, 0.87, 0.72), 0.05, aim=(-0.62, 0, -0.85), spot=64, blend=0.9)
    z.at()
    lamp(sc, "SPOT", (3.0, -7.3, HC - 0.04), 40, (1, 0.87, 0.72), 0.05, aim=(-0.62, 0, -0.85), spot=60, blend=0.9)
    # dining end wall: slim console beside the pooja, quiet arch mouldings behind
    e = (LONG, 0, 0, "W")
    console(z, sc, e, 5.9, 10.5)
    (picture_wall if OPTION == 1 else sculpture_wall)(z, sc, e, 8.2)
    # flush veneer doors: master bedroom at the end of the passage, children's room
    def leaf(at, a, b):
        z.at(*at)
        z.box(a - 0.18, -0.05, 0, b + 0.18, 0, 7.2, "ven")
        z.box(a, -0.09, 0.03, b, 0, 7.02, "ven")
        z.box(a - 0.012, -0.055, 0, a, 0, 7.03, "groove")
        z.box(b, -0.055, 0, b + 0.012, 0, 7.03, "groove")
        for x in (a + 0.75, b - 0.30):
            z.box(x - 0.012, -0.096, 0.03, x + 0.012, -0.08, 7.02, "gold")
        for i in range(9):
            x = a + 0.85 + (b - a - 1.25) * (i + 0.5) / 9
            z.rod((x, -0.085, 0.05), (x, -0.085, 7.0), (b - a - 1.25) / 19, "ven", 10)
        z.rod((a + 0.3, -0.2, 3.1), (a + 0.3, -0.2, 3.7), 0.03, "bronze", 12)
    leaf((-5.6, 0, 0, "E"), -16.9, -13.9)
    leaf((0, -DEEP + 6.25, 0, "S"), -3.9, -0.8)
    z.at()
    for q in ((LONG - 0.035, -13.15, LONG, -3.0), (LONG - 0.035, -DEEP, LONG, -16.45), (15.45, -DEEP, 17.05, -DEEP + 0.035), (22.6, -DEEP, KIT[0], -DEEP + 0.035), (1.95, -DEEP, 2.45, -DEEP + 0.035)):
        z.box(q[0], q[1], 0, q[2], q[3], 0.27, "skirt")
    # opening towards the kitchen: veneer lining, wash basin with a lit round mirror beyond
    a, b, hi = KIT
    for q in ((a - 0.12, 0, a, hi), (b, 0, b + 0.12, hi), (a - 0.12, hi, b + 0.12, hi + 0.12)):
        z.box(q[0], -DEEP - 0.44, q[1], q[2], -DEEP + 0.06, q[3], "ven")
    y = -DEEP - 5.4
    z.box(20, y - 0.3, 0, LONG + 3, y, 9.4, "wall")
    z.box(20, y, 9.2, LONG + 3, -DEEP - 0.4, 9.4, "ceil")
    z.box(21.6, y, 0, 22, -DEEP - 0.4, 9.4, "wall")
    z.box(LONG + 1, y, 0, LONG + 1.4, -DEEP - 0.4, 9.4, "wall")
    m = (a + b) / 2
    z.soft(m - 1.7, y, 1.5, m + 1.7, y + 1.7, 2.7, "lam", 0.03, 2)
    z.soft(m - 1.75, y, 2.7, m + 1.75, y + 1.76, 2.82, "calacatta", 0.02, 2)
    z.turned(m, y + 0.9, [(0.3, 2.82), (0.55, 2.98), (0.62, 3.24), (0.58, 3.24), (0.5, 3.0), (0.001, 2.9)], "lamc", 40, caps=False)
    for r, d, k in ((1.2, 0.05, "halo"), (1.12, 0.10, "gold"), (1.08, 0.11, "mirror")):
        c = [(m + r * math.cos(2 * math.pi * i / 60), 5.3 + r * math.sin(2 * math.pi * i / 60)) for i in range(60)]
        z.add([(x, y + d, h) for x, h in c], [tuple(range(60))], k)
    lamp(sc, "SPOT", (m, y + 2.4, 9.1), 60, (1, 0.86, 0.70), 0.05, aim=(0, -0.3, -1), spot=95)
    pooja(z, sc)
    # table laid for eight
    for x, yy in [(x, v) for x in (17.95, 20.25) for v in (-7.2, -8.95, -10.7)] + [(19.1, -6.75), (19.1, -11.15)]:
        z.turned(x, yy, [(0.001, 2.505), (0.50, 2.505), (0.52, 2.53), (0.50, 2.535), (0.001, 2.52)], "gold", 44, caps=False)
        z.turned(x, yy, [(0.001, 2.535), (0.28, 2.535), (0.43, 2.575), (0.43, 2.585), (0.28, 2.55), (0.001, 2.55)], "ceramic", 44, caps=False)
        z.turned(x, yy, [(0.10, 2.55), (0.22, 2.60), (0.25, 2.70), (0.235, 2.70), (0.2, 2.62), (0.001, 2.57)], "lam", 36, caps=False)
    dining_chair(z, 19.1, -12.75, math.pi / 2)
    dining_chair(z, 19.1, -5.15, -math.pi / 2)
    z.at()


def beads(b, x, y, z0, z1, r=0.092):
    """Upright strip of turned beads in a dark channel; x along the wall, the wall face at y."""
    b.box(x - 0.125, y - 0.012, z0, x + 0.125, y + 0.01, z1, "groove")
    for s in (-1, 1):
        b.box(x + s * 0.128 - 0.016, y - 0.07, z0, x + s * 0.128 + 0.016, y + 0.01, z1, "bead")
    n = round((z1 - z0) / (r * 1.94))
    h = (z1 - z0) / n
    b.turned(x, y - 0.035, [(max(r * math.sin(t), 0.028), z0 + h * (i + 0.5) - h * 0.5 * math.cos(t)) for i in range(n) for t in np.linspace(0.2, math.pi - 0.2, 9)], "bead", 20, caps=False)


def hidden_door(z, d, top, a=13.35, b=16.25):
    """Flush full-height leaf: only hairline joints show."""
    for x in (a, b):
        z.box(x - 0.006, -d - 0.001, 0, x + 0.006, -d + 0.01, top, "groove")


def picture_wall(z, sc, frame, m, u0=3.03, u1=DEEP):
    """Option 1: chocolate veneer with bead strips either side (running on over the bedroom door, which disappears in it) of a pale panel washed by hidden light, one large picture, a small dome light."""
    z.at(*frame)
    top, a, c = HC + 0.01, m - 2.6, m + 2.6
    for p, q in ((u0, a), (c, u1)):
        z.box(p, -0.16, 0, q, 0, top, "ven")
        s = -1 if p == u0 else 1
        e = a if s < 0 else c
        for k in (0.42, 0.86):
            beads(z, e + s * k, -0.16, 0, top)
        z.box(e - 0.006, -0.165, 0, e + 0.006, -0.02, top, "gold")
        z.box(min(e, e - s * 0.05), -0.10, 0.27, max(e, e - s * 0.05), -0.05, top, "led")
    hidden_door(z, 0.16, top)
    z.box(a + 0.12, -0.10, 0.27, c - 0.12, 0, top, "wall")
    w, lo, hi = 1.98, 3.35, 8.02
    z.box(m - w - 0.03, -0.24, lo - 0.03, m + w + 0.03, -0.10, hi + 0.03, "bead")
    y = 8.75                                                                                         # dome light over the picture
    z.rod((m, -0.1, y), (m, -0.34, y), 0.03, "blackm", 12)
    z.turned(m, -0.42, [(0.19, y - 0.16), (0.18, y), (0.13, y + 0.16), (0.05, y + 0.27), (0.001, y + 0.29)], "blackm", 36, caps=False)
    z.turned(m, -0.42, [(0.001, y - 0.12), (0.15, y - 0.12)], "led", 30, caps=False)
    z.at()
    X = frame[0]
    sheet(sc, "Large picture", [(X - 0.245, -(m - w), lo), (X - 0.245, -(m + w), lo), (X - 0.245, -(m + w), hi), (X - 0.245, -(m - w), hi)], picture_material("Large picture", ART or f"{MADE}/art.png", 0.6))
    lamp(sc, "SPOT", (X - 0.5, -m, y - 0.15), 14, (1, 0.86, 0.70), 0.05, aim=(0.14, 0, -1), spot=95, blend=0.9)
    lamp(sc, "SPOT", (X - 3.0, -m, HC - 0.03), 48, (1, 0.90, 0.78), 0.05, aim=(0.62, 0, -0.8), spot=46, blend=0.9)
    for s in (a, c):
        lamp(sc, "AREA", (X - 0.13, -(s + (0.1 if s == a else -0.1)), 5), 9, (1, 0.80, 0.56), 9, 0.05, (0.5, -1 if s == a else 1, 0))


# option 2: pieces of the wall sculpture, (colour, how far it stands out, outline), on an 800-pixel drawing
PIECES = (
    ("sand", 0.07, ((340, 380), (390, 362), (432, 372), (412, 402), (386, 440), (390, 500), (376, 565), (350, 525), (334, 470), (318, 420))),
    ("sand", 0.09, ((330, 235), (352, 240), (345, 300), (326, 372), (312, 398), (306, 350), (318, 290))),
    ("terra", 0.11, ((304, 402), (320, 352), (350, 318), (390, 300), (425, 308), (462, 290), (512, 290), (562, 270), (590, 316), (540, 306), (480, 330), (420, 354), (370, 364), (336, 394), (311, 440))),
    ("taupe", 0.10, ((398, 150), (450, 158), (496, 166), (488, 218), (472, 280), (446, 246), (404, 206), (352, 212), (312, 196), (303, 160), (326, 135), (362, 142))),
    ("taupe", 0.10, ((402, 480), (432, 462), (482, 465), (522, 475), (482, 492), (456, 522), (416, 526), (393, 510))),
    ("bone", 0.13, ((175, 257), (206, 262), (240, 286), (258, 322), (250, 370), (228, 412), (216, 460), (206, 505), (175, 470), (151, 410), (158, 366), (181, 330), (186, 294))),
    ("ochre", 0.15, ((228, 80), (262, 72), (300, 82), (332, 100), (354, 132), (346, 166), (330, 204), (300, 212), (262, 196), (232, 181), (219, 142))),
    ("bone", 0.16, ((331, 39), (358, 38), (380, 72), (398, 112), (428, 152), (400, 152), (360, 122), (336, 90))),
    ("bone", 0.16, ((515, 112), (562, 118), (586, 150), (580, 212), (560, 252), (540, 286), (500, 293), (470, 280), (481, 230), (500, 170))),
    ("burnt", 0.17, ((330, 214), (380, 198), (426, 205), (449, 242), (441, 290), (406, 326), (360, 351), (325, 386), (345, 330), (386, 290), (396, 256), (376, 236), (345, 246))),
    ("ink", 0.18, ((242, 232), (270, 218), (318, 235), (326, 272), (318, 320), (302, 360), (298, 410), (315, 450), (346, 492), (341, 512), (300, 470), (275, 420), (272, 350), (262, 290))),
    ("lam", 0.20, ((336, 134), (376, 130), (393, 150), (381, 176), (355, 181), (338, 165))),
    ("terra", 0.13, ((160, 521), (200, 510), (240, 485), (276, 500), (286, 540), (300, 602), (270, 611), (255, 576), (210, 576), (165, 560))),
    ("ochre", 0.18, ((285, 505), (316, 505), (336, 540), (343, 590), (326, 613), (296, 582), (278, 545))),
    ("bone", 0.12, ((390, 500), (400, 540), (431, 575), (451, 610), (441, 638), (406, 631), (388, 590), (382, 540))),
    ("ochre", 0.16, ((542, 475), (516, 510), (506, 560), (496, 593), (466, 586), (440, 556), (432, 530), (460, 500), (500, 478))),
    ("leafg", 0.18, ((394, 432), (440, 425), (490, 396), (521, 350), (561, 321), (589, 330), (599, 380), (591, 430), (561, 469), (500, 466), (440, 456))),
    ("ink", 0.12, ((364, 556), (386, 600), (412, 650), (406, 688), (380, 698), (372, 640))),
    ("sand", 0.13, ((322, 590), (342, 560), (366, 566), (376, 640), (380, 698), (340, 700), (299, 692), (308, 640))))
RIBBONS = (                                  # flowing bands of three to five raised cords: spread in pixels at each point, path
    (5, ((582, 318, 9), (528, 325, 18), (472, 358, 26), (420, 382, 28), (366, 396, 28), (344, 440, 26), (350, 500, 26), (356, 570, 26), (350, 630, 40), (340, 692, 66))),
    (4, ((262, 392, 6), (262, 440, 18), (290, 484, 26), (326, 520, 24), (344, 570, 20), (338, 630, 30), (322, 692, 40))),
    (5, ((362, 44, 12), (384, 92, 24), (420, 134, 32), (458, 134, 34), (490, 110, 28), (534, 104, 8))),
    (3, ((330, 392, 4), (350, 366, 14), (392, 330, 14), (398, 268, 12), (372, 236, 6))))


def spline(P, n=9, closed=True):
    P = np.array(P, float)
    Q = np.vstack([P[-1:], P, P[:2]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:])]
    return np.vstack(out + ([] if closed else [P[-1:]]))


def cord(b, P, r, key, closed=False, n=8):
    """Round cord through 3D points."""
    P = np.array(P, float)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    A = np.array((0, 1.0, 0))
    B = np.cross(T, A)
    B /= np.linalg.norm(B, axis=1)[:, None]
    m, R = len(P), np.broadcast_to(r, len(P))
    v = [tuple(P[i] + R[i] * (math.cos(t) * A + math.sin(t) * B[i])) for i in range(m) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    b.add(v, [(i * n + j, i * n + (j + 1) % n, (i + 1) % m * n + (j + 1) % n, (i + 1) % m * n + j) for i in range(m if closed else m - 1) for j in range(n)], key, True)


def sculpture_wall(z, sc, frame, m, low=3.0, tall=6.0):
    """Option 2: a large relief of flowing pieces in ochre, rust, green, black and bone, each edged in brass."""
    z.at(*frame)
    z.box(13.35, -0.04, 0, 16.25, 0, HC + 0.01, "wall")
    hidden_door(z, 0.04, HC + 0.01)
    f = tall / 664
    at = lambda q: (m + (q[0] - 375) * f, low + (702 - q[1]) * f)
    for key, d, P in PIECES:
        c = [at(q) for q in spline(P)]
        n = len(c)
        z.add([(x, -d, h) for x, h in c], [tuple(range(n))], key)
        z.add([(x, -q, h) for q in (d, 0.02) for x, h in c], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], key)
        cord(z, [(x, -d, h) for x, h in c], 0.017, "gold", True)
    for k, P in RIBBONS:
        c = spline(P, 12, False)
        t = np.gradient(c[:, :2], axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        for i in range(k):
            o = (i / (k - 1) - 0.5) * c[:, 2]
            q = [at((x - ty * w, y + tx * w)) for (x, y, _), (tx, ty), w in zip(c, t, o)]
            cord(z, [(x, -0.20 - 0.03 * math.cos(math.pi * (i / (k - 1) - 0.5)), h) for x, h in q], np.maximum(c[:, 2] * f / (k - 1) * 0.60, 0.014), "gold" if i in (0, k - 1) and k > 3 else "silver", n=10)
    z.at()
    for s in (-1.3, 1.3):
        lamp(sc, "SPOT", (frame[0] - 2.6, -m + s, HC - 0.03), 46, (1, 0.90, 0.78), 0.05, aim=(0.62, -0.25 * s, -0.8), spot=58, blend=0.9)


def console(z, sc, frame, u0, u1):
    """Console in one stone: a thick top turning down into two slab legs that sweep out a little at the foot; low pots and books."""
    D, top, t, leg = 1.2, 2.66, 0.36, 0.46
    foot = [(0.15 * (1 - k) ** 2.2, 0.75 * k) for k in np.linspace(0, 1, 9)]                          # sweep of the outer edge
    left = [(u0 - x, h) for x, h in foot] + [(u0, top)]
    right = [(u1, top)] + [(u1 + x, h) for x, h in foot[::-1]]
    inner = [(u1 - leg, 0), (u1 - leg, top - t), (u0 + leg, top - t), (u0 + leg, 0)]
    c = left + right + inner
    n = len(c)
    z.at(*frame)
    for d in (D, 0.02):
        z.add([(x, -d, h) for x, h in c], [tuple(range(n))], "emperador")
    z.add([(x, -d, h) for d in (D, 0.02) for x, h in c], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "emperador")
    g = np.random.default_rng(3)
    china(z, u0 + 0.45, -0.55, 2.66, 3, g, 0.9)
    china(z, u0 + 0.95, -0.62, 2.66, 3, g, 0.6)
    z.soft(u1 - 1.25, -0.85, 2.66, u1 - 0.45, -0.35, 2.74, "lam", 0.01, 2)
    z.soft(u1 - 1.19, -0.80, 2.74, u1 - 0.51, -0.38, 2.81, "ceramic", 0.01, 2)
    ball(z, u1 - 0.85, -0.6, 2.91, 0.10, "gold", 24)
    z.at()


def china(b, x, y, z, kind, g, s=1.0):
    """Plates on edge, a cup or glass, a stack of bowls, or a brass-necked pot."""
    if kind == 0:
        n = 36
        for r, d, key in ((0.33, 0.0, "ceramic"), (0.30, -0.008, "gold"), (0.285, -0.012, "ceramic")):
            t = 0.22
            b.add([(x + r * math.cos(2 * math.pi * i / n), y + 0.2 + d + (r * math.sin(2 * math.pi * i / n)) * t, z + 0.34 + r * math.sin(2 * math.pi * i / n)) for i in range(n)], [tuple(range(n))], key)
        b.box(x - 0.12, y + 0.02, z, x + 0.12, y + 0.3, z + 0.03, "gold")
    elif kind == 1:
        b.turned(x, y, [(0.11, z), (0.11, z + 0.012), (0.015, z + 0.03), (0.015, z + 0.24), (0.09, z + 0.32), (0.12, z + 0.45), (0.10, z + 0.60), (0.095, z + 0.60), (0.112, z + 0.45), (0.001, z + 0.29)], "ceramic" if g.random() < 0.35 else "clear", 26, caps=False)
        b.turned(x, y, [(0.101, z + 0.585), (0.101, z + 0.602), (0.094, z + 0.602)], "gold", 26, caps=False)
    elif kind == 2:
        for k in range(4):
            h = z + 0.085 * k
            b.turned(x, y, [(0.10, h), (0.12, h + 0.02), (0.23, h + 0.13), (0.245, h + 0.17), (0.235, h + 0.17), (0.11, h + 0.04), (0.001, h + 0.035)], "lam" if k == 3 else "ceramic", 32, caps=False)
    else:
        b.turned(x, y, [(0.001, z), (0.13 * s, z), (0.24 * s, z + 0.14 * s), (0.26 * s, z + 0.28 * s), (0.18 * s, z + 0.44 * s), (0.09 * s, z + 0.52 * s), (0.08 * s, z + 0.66 * s), (0.11 * s, z + 0.70 * s), (0.001, z + 0.70 * s)], "ceramic" if g.random() < 0.6 else "bronze", 34, caps=False)
        b.turned(x, y, [(0.092 * s, z + 0.52 * s), (0.10 * s, z + 0.535 * s), (0.092 * s, z + 0.55 * s)], "gold", 34, caps=False)


def pooja(z, sc):
    """Pooja alcove past the planters, 5'-7" x 3'-0" on the plan: white marble shrine before a glowing onyx back, veneer sides."""
    z.at(-24.5, .75, 0, "W")                                                                          # plan axes
    top = 9.5
    for y in (45.65, 51.32):
        z.box(.24, y, 0, 3.75, y + 0.12, top, "ven")
    for x in (3.10, 3.42):                                                                           # beads on the planter side, brass lines within
        beads(z, x, 45.65, 0, top)
    for i in range(6):
        z.box(0.7 + i * 0.44, 45.76, 0, 0.72 + i * 0.44, 45.785, top, "brass" if CALM else "gold")
    z.box(.24, 45.77, 0, .30, 51.32, top, "onyx")
    z.soft(.3, 46.3, 0, 2.7, 50.8, 2.3, "calacatta", 0.03, 2)
    z.box(2.66, 46.35, 1.1, 2.72, 50.75, 1.14, "brass" if CALM else "gold")
    z.soft(.3, 46.2, 2.3, 2.85, 50.9, 2.42, "calacatta", 0.03, 2)
    z.soft(.6, 47.3, 2.42, 2.3, 49.8, 2.85, "calacatta", 0.03, 2)
    for y in (46.7, 50.4):
        z.turned(1.7, y, [(0.2, 2.42), (0.2, 2.52), (0.13, 2.6), (0.12, 5.2), (0.22, 5.32), (0.22, 5.42)], "calacatta", 28)
        z.turned(1.7, y, [(0.21, 2.5), (0.21, 2.54)], "brass" if CALM else "gold", 28)
    z.box(.6, 46.4, 5.42, 2.4, 50.7, 5.62, "calacatta")
    z.box(2.38, 46.4, 5.48, 2.43, 50.7, 5.54, "brass" if CALM else "gold")
    z.turned(1.6, 48.55, [(1.0, 5.62), (1.06, 5.85), (0.95, 6.2), (0.62, 6.55), (0.22, 6.8), (0.06, 6.95)], "calacatta", 36, 0.72, 1.35)
    z.turned(1.6, 48.55, [(0.10, 6.93), (0.17, 7.08), (0.10, 7.24), (0.02, 7.42)], "brass" if CALM else "gold", 24)
    z.turned(1.5, 48.55, [(0.3, 2.85), (0.42, 3.0), (0.46, 3.25), (0.3, 3.5), (0.17, 3.6), (0.24, 3.72)], "brass" if CALM else "gold", 28)
    z.turned(1.5, 48.55, [(0.13, 3.7), (0.2, 3.9), (0.12, 4.15), (0.02, 4.3)], "clay", 18)
    for y in (47.0, 50.1):
        z.turned(2.4, y, [(0.13, 2.42), (0.03, 2.5), (0.03, 2.95), (0.15, 3.02), (0.13, 3.08)], "brass" if CALM else "gold", 18)
        z.turned(2.4, y, [(0.035, 3.06), (0.045, 3.14), (0.005, 3.28)], "track", 10)
    z.at()
    lamp(sc, "SPOT", (48.55 - 24.5, -2.0, 9.9), 9, (1, 0.84, 0.64), 0.05, aim=(0, 0.35, -1), spot=75)


def hanging(z, sc):
    """The three points in the high panel, and the wire that drops by the corner side table."""
    g = np.random.default_rng(3)
    for x in (4.2, 12.3, 20.2):
        y, top, h = -10.1, HC + 1.18, 8.25
        z.at()
        z.turned(x, y, [(0.26, top - 0.09), (0.28, top - 0.07), (0.28, top)], "bronze", 36)
        ring = [(x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), h) for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)]
        tube(z, ring, 0.045, "bronze", 14, True)
        for k in range(4):
            a = math.pi * (k / 2 + 0.25)
            z.rod((x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), h), (x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), top - 0.08), 0.009, "bronze", 6)
        for k in range(15):                                                                          # bubbles in three tiers round the ring
            a, tier = 2 * math.pi * k / 15 + 0.1, (0.0, 0.30, -0.30)[k % 3]
            o, d = 0.62 + (0.40 if k % 3 == 0 else 0.22), 0.2 if k % 3 == 0 else 0.175
            p, e = (x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), h), (x + o * math.cos(a), y + o * math.sin(a), h + tier)
            z.rod(p, e, 0.032, "bronze", 10)
            ball(z, e[0], e[1], e[2], 0.075, "bronze", 14)
            ball(z, e[0] + 0.12 * math.cos(a), e[1] + 0.12 * math.sin(a), e[2] + tier * 0.25, d, "amber", 28)
        lamp(sc, "POINT", (x, y, h - 0.1), 12, (1, 0.82, 0.60), 0.3)


def throw(sc, over):
    """A knitted throw let fall over the seat and its front edge: real cloth simulation."""
    n, m, w, h = 60, 90, 1.8, 2.75                           # along the seat's depth: the side table stands right beside the arm
    c, turn = np.array([8.62, -2.30, 2.2]), 0.09
    v = []
    for j in range(m + 1):
        for i in range(n + 1):
            a, b = (i / n - 0.5) * w + 0.05 * math.sin(j * 0.11), (0.5 - j / m) * h
            v.append(((c[0] + a * math.cos(turn) - b * math.sin(turn)) * FT, (c[1] + a * math.sin(turn) + b * math.cos(turn)) * FT, (c[2] + 0.035 * math.sin(i * 0.42 + 0.02 * j)) * FT))
    f = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(m) for i in range(n)]
    me = bpy.data.meshes.new("Throw")
    me.from_pydata(v, [], f)
    uv = me.uv_layers.new(name="UVMap").data
    for p in me.polygons:
        for li, vi in zip(p.loop_indices, p.vertices):
            uv[li].uv = (vi % (n + 1) / n * w * FT / 0.16, vi // (n + 1) / m * h * FT / 0.16)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    import build_plan as bp
    me.materials.append(bp.M["throw"])
    o = bpy.data.objects.new("Throw", me)
    sc.collection.objects.link(o)
    for q in over:
        q.modifiers.new("Hit", "COLLISION")
        q.collision.thickness_outer, q.collision.cloth_friction = 0.006, 25
    k = o.modifiers.new("Cloth", "CLOTH")
    s = k.settings
    s.quality, s.mass, s.bending_stiffness, s.tension_stiffness, s.air_damping = 6, 0.35, 0.6, 12, 2
    k.collision_settings.distance_min, k.collision_settings.use_self_collision, k.collision_settings.self_distance_min = 0.006, True, 0.005
    k.collision_settings.friction = 60                      # wool grips the seat instead of sliding off its front
    k.point_cache.frame_end = 70
    for fr in range(1, 71):
        sc.frame_set(fr)
    dg = bpy.context.evaluated_depsgraph_get()
    done = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = done
    for q in over:
        q.modifiers.clear()
    fr = Zone("Fringe", False)
    r = np.random.default_rng(2)
    co = np.array([p.co[:] for p in done.vertices]) / FT
    for j, step in ((0, 1), (m, -1)):
        for i in range(0, n + 1):
            p, q = co[j * (n + 1) + i], co[(j + step) * (n + 1) + i]
            d = (p - q) / max(np.linalg.norm(p - q), 1e-6)
            e = p + d * 0.05 + r.normal(0, 0.02, 3) + (0, 0, -0.17 if d[2] < -0.3 else 0.0)
            fr.rod(tuple(p), tuple(e), 0.013, "throw", 5)
    fr.done(sc.collection)
    t = o.modifiers.new("Knit", "SOLIDIFY")
    t.thickness = 0.005
    u = o.modifiers.new("Smooth", "SUBSURF")
    u.levels = u.render_levels = 1


def lights(sc):
    warm = (1, 0.82, 0.62)
    lamp(sc, "AREA", (13.8, -4.2, HC + 0.5), 14, warm, 6.5, 0.1, (0, 0, 1))
    lamp(sc, "AREA", (7, -GAP - 0.1, HC + 0.2), 15, warm, 4.2, 0.06, (0, 0.8, 0.25))                  # wash from behind the ceiling edge
    lamp(sc, "AREA", (13.8, -10.5, HC + 1.1), 16, (1, 0.91, 0.80), 5.4, 2.4, (0, 0, -1))              # high panel, lit by its coves
    lamp(sc, "AREA", (25.5, -8.5, 5.2), 150, (1, 0.96, 0.91), 2.2, 2.4, (-1, 0.22, -0.10))           # daylight from the dining side
    lamp(sc, "AREA", (sum(CUT) / 2, -0.95, ROOF - 0.6), 1500, (0.94, 0.97, 1.0), 4.0, 0.75, (0, 0.04, -1))
    s = bpy.data.lights.new("Sun", "SUN")                                                             # a slant of sun down the shaft
    s.energy, s.angle, s.color = 15, 0.02, (1, 0.94, 0.84)
    o = bpy.data.objects.new("Sun", s)
    from mathutils import Vector
    o.rotation_euler = Vector((-0.24, 0.085, -1)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    w = bpy.data.worlds.new("House")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 0.92, 0.82, 1), 0.05


if __name__ == "__main__":
    out, width, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    maps()
    sc = start("Living area", LOOKS)
    add_bevels()
    for k, c in (("ven", (1.55, 2.85, 4.80) if CALM else (0.85, 1.25, 1.85) if BROWN else (1.15, 1.5, 1.6)), ("ven2", (1.25, 2.30, 3.85) if CALM else (0.60, 0.90, 1.35)), ("throw", (0.62, 0.61, 0.60) if CALM else (1.0, 0.88, 0.75)), ("sofa", (0.52, 0.46, 0.38) if CALM else SOFA), ("boucle", (0.60, 0.575, 0.54) if CALM else (0.80, 0.75, 0.68)), ("v_gold", (0.62, 0.56, 0.50))):
        tint(k, c)
    for k in ("wall", "mould", "accent", "ochre", "burnt", "terra", "ink", "leafg", "bone", "taupe", "sand"):
        plaster(k, 0.07 if k in ("wall", "mould", "accent") else 0.12, 0.0012 if k in ("wall", "mould", "accent") else 0.004)
    bubbles()
    z, soft = Zone("Room"), Zone("Furniture")
    z.turned, soft.turned = smooth_turned(z.turned), smooth_turned(soft.turned)
    building(z, sc)
    sofa_wall(z, sc)
    hanging(z, sc)
    corner = int(sys.argv[sys.argv.index("--corner") + 1]) if "--corner" in sys.argv else 0
    rest_of_room(z, sc)
    if corner or "--garden" in sys.argv or "--tv" in sys.argv:                                                  # the sofa-wall camera stands where the TV unit is
        tv_wall(z, sc)
    furniture(soft, sc)
    finish(sc, [z, soft])
    unpot()
    if "--plain" not in sys.argv:
        throw(sc, [bpy.data.objects["Furniture"]])
    lights(sc)
    if "--tv" in sys.argv:                                                                            # evening scene the other way: soft light from the sofa side
        lamp(sc, "AREA", (9, -9.0, 8.2), 95, (1, 0.90, 0.78), 9, 1.2, (0, -1, -0.12))
    if corner:
        lamp(sc, "AREA", (13.5, -10.2, 9.3), 42, (1, 0.92, 0.84), 15, 6.5, (0, 0, -1))
    # the photo's side of the room, a few steps closer, with the phone held level
    view = "garden" if "--garden" in sys.argv else "tv" if "--tv" in sys.argv else "room"
    eye, look = {1: ((0.45, -3.0, 6.1), (17.5, -11.6)), 2: ((24.7, -4.3, 6.0), (7.6, -13.2)), 3: ((26.3, -18.9, 6.0), (8.5, -4.6)), 4: ((0.6, -17.5, 6.0), (15.2, -3.4)), 5: ((14.6, -11.6, 5.5), (0.0, -6.3)), 6: ((8.6, -13.6, 5.2), (0.0, -10.4)), 7: ((14.0, -13.2, 5.6), (27.0, -6.9))}.get(corner, ((0, 0, 0), (0, 1)))
    a = math.radians(dict(room=13, garden=-16, tv=180)[view]) if not corner else math.atan2(-(look[0] - eye[0]), look[1] - eye[1])
    rot = ((math.cos(a), math.sin(a), 0), (0, 0, -1), (-math.sin(a), math.cos(a), 0))
    VIEWS = dict(room=((13.2, -19.3, 5.1), rot, 800), garden=((13.9, -16.6, 5.2), rot, 900), tv=((8.6, -0.7, 5.2), rot, 1010))
    cam = match_camera(sc, (eye, rot, 830 if corner == 7 else 690) if corner else VIEWS[view], width, round(width * 0.75))
    cam.data.shift_y = -0.075 if corner else dict(room=0.015, garden=0.035, tv=-0.045)[view]
    if "--save" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--save") + 1], compress=True)
    c = sc.cycles
    if samples >= 24:                                                                               # delivery quality
        c.denoising_input_passes, c.denoising_prefilter = "RGB_ALBEDO_NORMAL", "ACCURATE"
        if hasattr(c, "denoising_quality"):
            c.denoising_quality = "HIGH"
        import build_plan as bp
        for m in bp.M.values():
            for n in m.node_tree.nodes:
                if n.type == "BEVEL":
                    n.samples = 6
    if "--crop" in sys.argv:                                                                        # part of the frame, left bottom right top from 0 to 1
        k = sys.argv.index("--crop")
        r = sc.render
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = (float(v) for v in sys.argv[k + 1:k + 5])
    sc.view_settings.use_white_balance, sc.view_settings.white_balance_temperature = True, 5700
    render(sc, out, samples, {2: 0.05, 3: -0.05}.get(corner, 0.1))
