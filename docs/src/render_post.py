import sys, numpy as np
from PIL import Image, ImageFilter
src,dst,wout=sys.argv[1],sys.argv[2],int(sys.argv[3])
im=Image.open(src).convert("RGB")
a=np.asarray(im).astype(np.float32)/255
# soft glow around the lit display pixels
lum=a.max(axis=2); mask=np.clip((lum-0.92)/0.08,0,1)[...,None]*a
g=Image.fromarray((mask*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(im.width/260))
a=np.clip(a+np.asarray(g).astype(np.float32)/255*0.35,0,1)
# gentle vignette
h,w=a.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; r=np.hypot((xx-w/2)/(w/2),(yy-h/2)/(h/2))
a*=(1-0.10*np.clip(r-0.55,0,1)**2)[...,None]
im=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
im=im.resize((wout,round(wout*h/w)),Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2,percent=45,threshold=2))
im.save(dst,quality=90,optimize=True,progressive=True); print(dst,im.size)
