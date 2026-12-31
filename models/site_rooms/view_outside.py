"""Keeps only what shows through the openings of a site photo and spreads it sideways, enlarged, as the view outside.
python view_outside.py PHOTO OUT.png "x0,y0 x1,y1 ..." ["x0,y0 ..."]     one polygon per opening, in photo pixels"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter

im = Image.open(sys.argv[1]).convert("RGB")
m = Image.new("L", im.size, 0)
for poly in sys.argv[3:]:
    ImageDraw.Draw(m).polygon([tuple(float(v) for v in p.split(",")) for p in poly.split()], fill=255)
k = 3
big = im.resize((im.width * k, im.height * k), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.2, 70, 2))
mask = np.asarray(m.resize(big.size, Image.NEAREST)) > 127
a = np.asarray(big, np.float32)
_, (iy, ix) = distance_transform_edt(~mask, return_indices=True)
fill = a[iy, ix]
soft = np.stack([gaussian_filter(fill[..., c], 14) for c in range(3)], -1)
Image.fromarray(np.where(mask[..., None], a, soft).clip(0, 255).astype(np.uint8)).save(sys.argv[2])
