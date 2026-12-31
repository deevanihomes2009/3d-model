"""Recolour the three crane panels of a reference picture in one ground colour, sage, muted mustard or maroon: python -I crane_panels.py PHOTO.jpg OUT.png [--mustard|--maroon]

The picture itself is not kept in the repository; living_room.py takes the result with --cranes OUT.png.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

BOX, UP = (165, 0, 585, 530), 4                                                         # part of the picture that holds the panels, enlargement
GROUND = np.array((86, 22, 23.0) if "--maroon" in sys.argv else (142, 95, 34.0) if "--mustard" in sys.argv else (112, 111, 92.0))

im = Image.open(sys.argv[1]).convert("RGB").crop(BOX)
im = im.resize((im.width * UP, im.height * UP), Image.LANCZOS)
a = np.asarray(im, float)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
sat = 1 - b / np.maximum(r, 1)
k = np.clip((sat - 0.40) / 0.22, 0, 1)
k = (k * k * (3 - 2 * k))[..., None]
lum = a.mean(-1, keepdims=True)
crown = (np.clip((0.56 - g / np.maximum(r, 1)) / 0.12, 0, 1) * (r > 90))[..., None]        # the red crowns stay red
rng = np.random.default_rng(1)
f = np.hypot(*np.meshgrid(np.fft.fftfreq(a.shape[1]) * a.shape[1], np.fft.fftfreq(a.shape[0]) * a.shape[0]))
n = np.fft.ifft2(np.fft.fft2(rng.standard_normal(lum.shape[:2])) / np.maximum(f, 1) ** 0.9).real
n = (n / n.std())[..., None]
ground = GROUND * (lum / 108) ** 0.9 * (1 + 0.07 * n)
crane = 150 * (lum / 150) ** 0.8 * np.array((1.13, 1.10, 1.05)) * 1.08
out = crane * (1 - k) + ground * k
out = out * (1 - crown) + np.array((190, 34, 30.0)) * (lum / 95) * crown
Image.fromarray(out.clip(0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(4, 25, 2)).save(sys.argv[2])
