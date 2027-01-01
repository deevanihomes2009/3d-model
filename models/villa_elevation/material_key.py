"""Lay out the material key (A3 landscape): python material_key.py ELEVATION.png OUT.html CHIPS_DIR [CEILING_SQ_FT]
CHIPS_DIR holds a picture of each catalogue shade, named Brand_Code_Name.png.
ELEVATION.png comes from `designs.py 6 ELEVATION.png 1900 80 --solid --day --elevation --no-tree`, which also prints the areas used here."""
import base64
import sys

X0, X1, Z0, Z1 = -0.6, 10.4775 + 0.6, -0.55, 12.95                     # what the elevation shows, metres
S = 65.4                                                               # page pixels to the metre
LEFT, TOP = (1587 - (X1 - X0) * S) / 2, 112
# name, shade picked from the client's catalogues (or None), text, point on the elevation (x along the frontage, z height, metres)
WEST = [
    ("Slab edge bands", ("Asian Paints 8253 Raven Song", "Aludecor SD 6001 Night Grey"), "ACP is 4 mm, sand finish. All floors. About 210 sq ft.", (1.05, 10.74)),
    ("Terracotta jaali", "Prajapati Leaf Jali", "Fired clay blocks in natural colour, in a slim charcoal metal frame. Confirm the block size, about 8 × 8 inches. About 80 sq ft.", (1.72, 9.05)),
    ("Balcony and roof ceilings", "Alutech NW 218 African Walnut", "ACP, 4 mm. Under the slabs, hidden in this view. About SOFFIT sq ft.", (1.25, 6.83)),
    ("Centre panel and entrance gate", "Heights WL 1102 Classic Teak Wood", "Wooden 3D louver, or WPC in this shade. About 80 sq ft, plus 17 on the gate.", (3.45, 5.75)),
    ("Linear LED light", None, "Warm white 3000K in a black profile. One line on each wood panel, four on the compound wall, and under slab edges and steps.", (2.675, 4.55)),
    ("Black granite, polished", None, "Client's own stock. Gate pillars about 140 sq ft, front columns about 125 sq ft.", (0.20, 2.45)),
    ("Main gate", ("Asian Paints 8327 Burnished Grey", "Heights HS-802 Glamour Grey"), "Aluminium frame and slats, coated in this shade. Black handles. About 50 sq ft.", (1.30, 0.95)),
    ("Ramp and steps", None, "Flamed grey granite, black granite edging. Not in the catalogues. Ramp about 95 sq ft, treads about 45 sq ft.", (2.60, -0.22)),
]
EAST = [
    ("Second-floor end wall and column", ("Conkraft Neu & Nis, black", "Asian Paints 8253 Raven Song"), "Raised tile, 100 × 400 mm, or dark paint. Same as the first floor. About 40 sq ft.", (8.98, 10.35)),
    ("Wood strip", "Heights WL 1102 Classic Teak Wood", "Same as the centre panel. About 26 sq ft.", (9.62, 9.75)),
    ("Main walls", ("Asian Paints 0302 Beige-N", "Alutech SS 902 Desert Sand"), "Exterior paint with fine panel grooves, or ACP. About 490 sq ft, with the ground-floor bay.", (8.00, 8.95)),
    ("Railings", ("Asian Paints 8327 Burnished Grey", "Heights HS-802 Glamour Grey"), "Existing railings kept and painted. ACP code is for colour matching only.", (9.02, 7.93)),
    ("First-floor room wall", ("Conkraft Neu & Nis, black", "Asian Paints 8253 Raven Song"), "Raised tile, 30 mm thick, with small lights set in some tiles. Or dark paint. Same as the second floor. About 100 sq ft.", (9.85, 5.45)),
    ("Windows", None, "Black aluminium sliding frames with clear glass, in the existing openings.", (7.85, 4.75)),
    ("Hanging creepers", None, "On the jaali, balconies and compound wall. Planter boxes with a drain and drip line.", (9.55, 1.85)),
    ("Compound wall", ("Somany Grande Clay Antracite", "Asian Paints L703 Charcoal"), "Matt rustic tile, 600 × 1200 mm, or paint in the code shown. Up to pillar height. About 72 sq ft.", (8.95, 0.75)),
]


def page(x, z):
    return LEFT + (x - X0) * S, TOP + (Z1 - z) * S


soffit = sys.argv[4] if len(sys.argv) > 4 else "400"
text, lines = "", ""
for items, tx, a, b in ((WEST, 38, 332, 368), (EAST, 1262, 1252, 1218)):
    for i, (name, shade, words, at) in enumerate(items):
        y = 124 + i * 111
        x, z = page(*at)
        chip = ""
        for one in (shade,) if isinstance(shade, str) else shade or ():
            kind = {"Asian": "Paint", "Somany": "Tile", "Conkraft": "Tile", "Prajapati": "Clay"}.get(one.split()[0], "ACP")
            brand, code = ("Asian Paints", one[13:]) if kind == "Paint" else one.split(" ", 1)
            data = base64.b64encode(open(f"{sys.argv[3]}/{one.replace(' ', '_').replace(',', '').replace('&', 'and')}.png", "rb").read()).decode()
            chip += f'<p class="c"><i style="background-image:url(data:image/png;base64,{data})"></i><span><em>{kind}</em>{brand} <b>{code}</b></span></p>'
        text += f'<div style="left:{tx}px;top:{y}px"><h2>{name}</h2>{chip}<p>{words.replace("SOFFIT", soffit).replace(" sq ft", "&nbsp;sq&nbsp;ft").replace("25 cm", "25&nbsp;cm")}</p></div>'
        d = f"M{a} {y + 10} H{b} L{x:.1f} {z:.1f}"
        lines += f'<path d="{d}" stroke="#f4f1eb" stroke-width="4"/><path d="{d}" stroke="#a8431f" stroke-width="1.5"/><circle cx="{x:.1f}" cy="{z:.1f}" r="6" fill="#a8431f" stroke="#fff" stroke-width="2"/>'
img = base64.b64encode(open(sys.argv[1], "rb").read()).decode()
gx, gy = page(X0, -0.53)
open(sys.argv[2], "w").write(f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Front elevation: material key</title><style>
@page {{ size: 420mm 297mm; margin: 0 }}
* {{ box-sizing: border-box; margin: 0; padding: 0 }}
body {{ position: relative; width: 1587px; height: 1122px; overflow: hidden; background: #f4f1eb; color: #211e1b; font-family: "Liberation Sans", Arial, sans-serif; -webkit-print-color-adjust: exact }}
h1 {{ position: absolute; left: 38px; top: 30px; font-size: 29px; line-height: 1.1 }}
.sub {{ position: absolute; left: 38px; top: 68px; font-size: 15px; color: #6a635b }}
img, svg {{ position: absolute; display: block }}
div {{ position: absolute; width: 287px }}
h2 {{ font-size: 16.5px; line-height: 1.25 }}
div p {{ font-size: 13px; line-height: 1.38; color: #554f48; margin-top: 4px }}
div p.c {{ display: flex; gap: 7px; align-items: center; color: #a8431f; line-height: 18px; margin-top: 3px; white-space: nowrap; font-size: 12.5px }}
em {{ font-style: normal; display: inline-block; width: 36px; color: #554f48 }}
.c i {{ width: 28px; height: 18px; background-size: cover; border: 1px solid #bdb5a9; flex: none }}
footer {{ position: absolute; left: 38px; right: 38px; top: 1052px; border-top: 1px solid #cfc8bd; padding-top: 11px; font-size: 12.5px; line-height: 1.45; color: #554f48 }}
</style><body><h1>Front elevation: material key</h1><p class="sub">Frontage 34'-4½" (10.48 m). Two options where both suit. Tiles from Conkraft and Somany, paint from Asian Paints, ACP from Heights, Alutech and Aludecor, jaali from Prajapati. Tree and neighbours hidden.</p>
<img src="data:image/png;base64,{img}" alt="" style="left:{LEFT}px;top:{TOP}px;width:{(X1 - X0) * S}px;height:{(Z1 - Z0) * S}px">
<svg width="1587" height="1122" fill="none" stroke-linejoin="round" style="left:0;top:0"><path d="M{gx} {gy} H{gx + (X1 - X0) * S}" stroke="#8d857a" stroke-width="1.5"/>{lines}</svg>{text}
<footer>Areas are approximate, measured from the 3D model for the faces seen from the road and their returns. The long side wall is not included. No wastage added; measure on site before ordering. Building heights were worked out from site photographs. Shades were matched on screen, so approve real samples and a paint patch on site before ordering.</footer></body></html>""")
