"""Writes the room names, plan sizes and furniture tags on the render: python label_plan.py RENDER.png OUT.png"""
import json
import sys

from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1:3]
im = Image.open(src).convert("RGB")
W, H = im.size
marks, k = json.load(open(src + ".json")), W / 3200
FONT = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
font = lambda kind, px: ImageFont.truetype(FONT % kind, max(6, round(px * k)))  # noqa: E731
layer = Image.new("RGBA", im.size)
d = ImageDraw.Draw(layer)
boxes = []


def pill(cx, cy, lines, ink, paper, pad):
    dims = [(b[0], h[1], b[2], h[3]) for b, h in ((d.textbbox((0, 0), t, font=f), d.textbbox((0, 0), "Hd", font=f)) for t, f in lines)]
    w, gap = max(b[2] - b[0] for b in dims), 13 * k
    h = sum(b[3] - b[1] for b in dims) + gap * (len(lines) - 1)
    x0, y0, x1, y1 = cx - w / 2 - pad, cy - h / 2 - pad * 0.75, cx + w / 2 + pad, cy + h / 2 + pad * 0.75
    d.rounded_rectangle((x0, y0, x1, y1), 9 * k, fill=paper)
    y = cy - h / 2
    for (t, f), b in zip(lines, dims):
        d.text((cx - (b[2] - b[0]) / 2 - b[0], y - b[1]), t, font=f, fill=ink)
        y += b[3] - b[1] + gap
    boxes.append((lines[0][0], x0, y0, x1, y1))


for c in marks.get("cuts", ()):                                                     # dashed outline of an opening in the slab above
    pts = [(x * W, y * H) for x, y in c["line"]]
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        n = max(1, round(((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 / (20 * k)))
        for ink, w in (((255, 255, 255, 235), 9), ((196, 30, 40, 255), 5)):
            for i in range(n):
                t0, t1 = i / n, (i + 0.62) / n
                d.line((ax + (bx - ax) * t0, ay + (by - ay) * t0, ax + (bx - ax) * t1, ay + (by - ay) * t1), fill=ink, width=max(1, round(w * k)))
    name, size = c["name"].split(", ")
    x, y = min(p[0] for p in pts), sum(p[1] for p in pts) / 4                         # beside it, in the gap between the floors
    pill(x - 190 * k, y, [(name, font("Bold", 28)), (size, font("SemiBold", 24))], (255, 255, 255, 255), (150, 24, 32, 240), 12 * k)
    d.line((x - 72 * k, y, x - 4 * k, y), fill=(150, 24, 32, 255), width=round(4 * k))
for t in marks["tags"]:
    pill(t["at"][0] * W, t["at"][1] * H, [(t["name"], font("Medium", 23))], (255, 255, 255, 255), (28, 30, 34, 190), 8 * k)
for r in marks["rooms"]:
    small = r["name"] in ("Toilet", "Store", "Lift", "Shaft", "Pantry", "Dressing", "Kitchen store", "Balcony", "Passage", "Rear balcony")
    mid = r["name"] in ("Drawing room", "Bedroom", "Kitchen", "Front balcony", "Staircase", "Staircase hall")
    lines = [(r["name"], font("Bold", 30 if small else 36 if mid else 44))] + ([(r["size"], font("SemiBold", 21 if small else 25 if mid else 29))] if r["size"] else [])
    pill(r["at"][0] * W, r["at"][1] * H, lines, (24, 26, 30, 255), (255, 255, 255, 236), (10 if small else 15) * k)
for t in marks["titles"]:
    f = font("Bold", 84)
    d.text((t["at"][0] * W, t["at"][1] * H), t["name"], font=f, fill=(30, 32, 36, 255), anchor="mm")
d.text((marks["titles"][1]["at"][0] * W, H - 34 * k), "Road side at the bottom.  Red = RCC columns.", font=font("Medium", 32), fill=(70, 72, 78, 255), anchor="mm")
Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB").save(out)
for i, a in enumerate(boxes):
    for b in boxes[i + 1:]:
        ox, oy = min(a[3], b[3]) - max(a[1], b[1]), min(a[4], b[4]) - max(a[2], b[2])
        if ox > 2 and oy > 2:
            print("overlap:", a[0], "/", b[0], round(ox / k), round(oy / k))
