import sys, glob
from PIL import Image
fr=[Image.open(f).convert("RGB").crop((90,20,800,480)).resize((680,440),Image.LANCZOS) for f in sorted(glob.glob(sys.argv[1]+"/f_*.png"))]
seq=fr+fr[-2:0:-1]
dur=[900]+[70]*(len(fr)-2)+[1800]+[70]*(len(fr)-2)
pal=fr[len(fr)//2].quantize(128,method=Image.MEDIANCUT,dither=Image.NONE)
q=[f.quantize(palette=pal,dither=Image.FLOYDSTEINBERG) for f in seq]
q[0].save(sys.argv[2],save_all=True,append_images=q[1:],duration=dur,loop=0,optimize=True)
import os; print(len(seq),os.path.getsize(sys.argv[2])//1024,"KB")
