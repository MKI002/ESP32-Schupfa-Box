"""Join the exploded-view frames (f_*.png from render_scene.py, any width) into an
animated WebP in full colour: closed held 1 s, open 1.5 s, forward then backward.
Usage: python3 render_anim.py <frame dir> <out.webp> [width, default 1360] [quality, default 90]"""
import os, sys, glob
from PIL import Image
W = int(sys.argv[3]) if len(sys.argv) > 3 else 1360
Q = int(sys.argv[4]) if len(sys.argv) > 4 else 90
def load(f):
    im = Image.open(f).convert("RGB"); s = im.width / 800  # crop box in 800 px coordinates
    return im.crop((round(90 * s), round(20 * s), round(800 * s), round(480 * s))).resize((W, round(W * 460 / 710)), Image.LANCZOS)
fr = [load(f) for f in sorted(glob.glob(sys.argv[1] + "/f_*.png"))]
n = len(fr)
seq = fr + fr[-2:0:-1]
dur = [1000] + [40] * (n - 2) + [1500] + [40] * (n - 2)
seq[0].save(sys.argv[2], save_all=True, append_images=seq[1:], duration=dur, loop=0, quality=Q, method=6)
print(len(seq), "frames", round(os.path.getsize(sys.argv[2]) / 1e6, 2), "MB")
