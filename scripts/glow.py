"""Soft lens glow round the lamps: python glow.py IN.png OUT.png"""
import sys
import numpy as np
from PIL import Image,ImageFilter
im=Image.open(sys.argv[1]).convert('RGB'); a=np.asarray(im).astype(np.float32)/255; w=im.width
hot=np.clip((a.min(2)-0.86)/0.14,0,1)[...,None]*a
h=Image.fromarray((hot*255).astype(np.uint8)); g=0
for r,k in ((.0022,.30),(.008,.22),(.028,.16)): g=g+k*np.asarray(h.filter(ImageFilter.GaussianBlur(r*w))).astype(np.float32)/255*np.array([1.0,.84,.62])
Image.fromarray((np.clip(1-(1-a)*(1-np.clip(g,0,1)),0,1)*255).round().astype(np.uint8)).save(sys.argv[2])
