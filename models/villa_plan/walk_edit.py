"""Joins the walkthrough frames into a video: plan picture first, soft cuts, room names and a small plan showing where you are.
python walk_edit.py FRAMES_DIR PLAN.png OUT.mp4 [first_shot last_shot]"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from build_plan import C_COMMON, OPEN, STOREY, WALLS  # noqa: E402
from walk_route import SHOTS, camera  # noqa: E402

FPS, FADE = 24, 12
W, H = 1280, 720
K = 3.3 * 2                                                       # small plan, drawn at double size


def font(size, bold=False):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{'Bold' if bold else 'Medium'}.otf", size)


def px(x, y):
    return ((x + 1) * K, (72 - y) * K)


def small_plan(fl):
    im = Image.new("RGBA", (int(36.4 * K), int(87 * K)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if fl == 0:
        d.rectangle((*px(0, 75.2), *px(34.4, -10)), fill=(255, 255, 255, 40), outline=(255, 255, 255, 150), width=3)
    else:
        for r in ((0, 0, 34.4, 65.2), (0, 65.2, 34.4, 70.2), (0, -1.8, 7.4, 6.6), (7.4, -2.6, 14.1, 0), (12.4, -5.8, 34.4, 0)):
            d.rectangle((*px(r[0], r[3]), *px(r[2], r[1])), fill=(255, 255, 255, 40))
    for r in WALLS[fl] + C_COMMON:
        d.rectangle((*px(r[0], r[3]), *px(r[2], r[1])), fill=(255, 255, 255, 235))
    for r, _ in OPEN[fl]:
        d.rectangle((*px(r[0], r[3]), *px(r[2], r[1])), fill=(150, 140, 125, 255))
    return im


PLANS = [small_plan(0), small_plan(1)]


def panel():
    """Dark corner behind the plan, soft strip behind the caption."""
    a = np.zeros((H, W), np.float32)
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None]
    a = np.maximum(a, np.clip((y - 0.72) / 0.28, 0, 1) ** 1.3 * 0.62)
    a = np.maximum(a, np.clip((x - 0.84) / 0.08, 0, 1) * 0.5 * np.clip((y - 0.5) / 0.1, 0, 1))
    return a[..., None]


SHADE = panel()


def dress(im, k, t, ink=1.0):
    name, size, fl = SHOTS[k][:3]
    e, look = camera(k, t)
    fl = 1 if e[2] > STOREY[0] + 3.4 else 0
    im = Image.fromarray((255 * (np.asarray(im, np.float32) / 255) ** 0.86 * (1 - SHADE)).astype(np.uint8)).convert("RGBA")
    p = PLANS[fl].copy()
    d = ImageDraw.Draw(p)
    x, y = px(e[0], e[1])
    a = np.degrees(np.arctan2(-(look[1] - e[1]), look[0] - e[0]))
    cone = Image.new("RGBA", p.size, (0, 0, 0, 0))
    ImageDraw.Draw(cone).pieslice((x - 74, y - 74, x + 74, y + 74), a - 38, a + 38, fill=(255, 190, 90, 130))
    p = Image.alpha_composite(p, cone)
    d = ImageDraw.Draw(p)
    d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=(255, 170, 50, 255), outline=(255, 255, 255, 255), width=3)
    p = p.resize((p.width // 2, p.height // 2), 3)
    im.alpha_composite(p, (W - p.width - 26, H - p.height - 44))
    d = ImageDraw.Draw(im)
    d.text((W - p.width / 2 - 26, H - 24), ("Ground floor", "First floor")[fl], font=font(16, True), fill=(255, 255, 255, 255), anchor="mm")
    words = Image.new("RGBA", im.size, (255, 255, 255, 0))
    d = ImageDraw.Draw(words)
    d.text((44, H - 78), name, font=font(38, True), fill=(255, 255, 255, 255), anchor="lm")
    d.text((45, H - 40), size, font=font(21), fill=(235, 225, 208, 255), anchor="lm")
    words.putalpha(words.getchannel("A").point(lambda v: round(v * ink)))
    im.alpha_composite(words)
    return np.asarray(im.convert("RGB"), np.float32)


def opening(plan, n):
    """The labelled 3D plan, whole, on its own background colour."""
    im = Image.open(plan).convert("RGB")
    s = (H - 16) / im.height
    small = im.resize((round(im.width * s), H - 16), 3)
    bg = Image.new("RGB", (W, H), im.getpixel((8, 8)))
    bg.paste(small, ((W - small.width) // 2, 8))
    return [np.asarray(bg, np.float32)] * n


def main(folder, plan, out, first=0, last=len(SHOTS) - 1):
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    start = np.cumsum([0] + [round(s[3] * FPS) for s in SHOTS])
    clips = [("plan", 0)] + [(k, k) for k in range(first, last + 1)]
    tail, count = [], 0
    for kind, k in clips:
        if kind == "plan":
            seq = iter(opening(plan, 72))
            n = 72
        else:
            n = round(SHOTS[k][3] * FPS)
            seq = (dress(Image.open(os.path.join(folder, f"f{start[k] + i:05d}.jpg")).convert("RGB"), k, i / (n - 1),
                         min(1, max(0, min(i - FADE + 2, n - FADE + 2 - i) / 8))) for i in range(n))
        hold = []
        for i, f in enumerate(seq):
            if i < len(tail):
                m = (i + 1) / (FADE + 1)
                f = tail[i] * (1 - m) + f * m
            if i >= n - FADE and (kind, k) != clips[-1]:
                hold.append(f)
                continue
            ff.stdin.write(f.astype(np.uint8).tobytes())
            count += 1
        tail = hold
    ff.stdin.close()
    ff.wait()
    print(out, count, "frames", round(count / FPS, 1), "s", round(os.path.getsize(out) / 1e6, 1), "MB")


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], a[3], *(int(v) for v in a[4:6]))
