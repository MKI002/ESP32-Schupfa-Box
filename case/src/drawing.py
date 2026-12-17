"""Dimensioned drawing of the Schupfa-Box case (views, section A-A, isometric).

Projects the CadQuery model from schupfa_box.py with hidden-line removal and
adds the dimensions with matplotlib.
Usage: python3 drawing.py <output.png>
"""
import sys, os, runpy, math, tempfile
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Rectangle
OUT=sys.argv[1]
sys.argv=["schupfa_box.py",tempfile.mkdtemp()]
g=runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)),"schupfa_box.py"))
body,fp=g["body"],g["fp"]; X,Y,Z,PB,PF,BZ,PL,FT,W=[g[k] for k in ("X","Y","Z","PB","PF","BZ","PL","FT","W")]
wcz=g["wcz"]; ocz,OHX,OHZ,OSO,BI,WW,WH,WX,WZ=[g[k] for k in ("ocz","OHX","OHZ","OSO","BI","WW","WH","WALL_X","WALL_Z")]
import cadquery as cq
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.BRepLib import BRepLib
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
asm=body.union(fp)
def project(shape,N,VX):
    h=HLRBRep_Algo(); h.Add(shape)
    h.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(*N),gp_Dir(*VX)))); h.Update(); h.Hide()
    s=HLRBRep_HLRToShape(h)
    def polys(comps):
        out=[]
        for c in comps:
            if c is None or c.IsNull(): continue
            BRepLib.BuildCurves3d_s(c)
            ex=TopExp_Explorer(c,TopAbs_EDGE)
            while ex.More():
                e=TopoDS.Edge_s(ex.Current()); a=BRepAdaptor_Curve(e)
                d=GCPnts_QuasiUniformDeflection(a,0.03)
                if d.IsDone() and d.NbPoints()>1:
                    out.append(np.array([[d.Value(i+1).X(),d.Value(i+1).Y()] for i in range(d.NbPoints())]))
                ex.Next()
        return out
    return polys([s.VCompound(),s.OutLineVCompound()]), polys([s.HCompound(),s.OutLineHCompound()])
views={"front":((0,-1,0),(1,0,0)),"side":((1,0,0),(0,1,0)),"back":((0,1,0),(-1,0,0)),"bottom":((0,0,-1),(1,0,0))}
P={k:project(asm.val().wrapped,*v) for k,v in views.items()}
n=np.array([1,-1,0.75]); n=n/np.linalg.norm(n)
P["iso"]=project(asm.val().wrapped,tuple(n),(1/math.sqrt(2),1/math.sqrt(2),0))
# ----- section A-A at x = X/2 -----
SX=X/2
half=cq.Workplane("XY").box(X,Y+10,Z+10,centered=False).translate((SX,-5,-5))
P["sec"]=project(asm.cut(half).val().wrapped,(1,0,0),(0,1,0))
def edge_pts(e):
    a=BRepAdaptor_Curve(e.wrapped); d=GCPnts_QuasiUniformDeflection(a,0.03)
    return np.array([[d.Value(i+1).Y(),d.Value(i+1).Z()] for i in range(d.NbPoints())])
def chain(segs):
    segs=[s for s in segs if len(s)>1]; loop=list(segs.pop(0))
    while segs:
        end=loop[-1]; best=None
        for i,s in enumerate(segs):
            for rev in (False,True):
                p=s[-1] if rev else s[0]
                dd=np.hypot(*(p-end))
                if best is None or dd<best[0]: best=(dd,i,rev)
        _,i,rev=best; s=segs.pop(i); s=s[::-1] if rev else s
        loop.extend(list(s[1:]))
    return np.array(loop)
def area(p): return 0.5*np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])
def section_faces(part):
    out=[]
    for f in part.cut(half).faces().vals():
        bb=f.BoundingBox()
        if abs(bb.xmin-SX)<1e-4 and abs(bb.xmax-SX)<1e-4:
            o=chain([edge_pts(e) for e in f.outerWire().Edges()])
            if area(o)<0: o=o[::-1]
            inn=[]
            for w in f.innerWires():
                q=chain([edge_pts(e) for e in w.Edges()])
                if area(q)>0: q=q[::-1]
                inn.append(q)
            out.append((o,inn))
    return out
SEC={"body":section_faces(body),"front":section_faces(fp)}
print("section faces",{k:len(v) for k,v in SEC.items()})

fig,ax=plt.subplots(figsize=(22,15.5),dpi=150)
INK="#1a1a1a"; DIM="#0b5fa5"; GH="#b4541a"
def draw(key,ox,oy,hidden=True,lw=0.9):
    vis,hid=P[key]
    if hidden:
        for p in hid: ax.plot(p[:,0]+ox,p[:,1]+oy,color="#9aa0a6",lw=0.45,ls=(0,(3,2)))
    for p in vis: ax.plot(p[:,0]+ox,p[:,1]+oy,color=INK,lw=lw,solid_capstyle="round")
def hdim(x0,x1,y,txt,e0=None,e1=None,above=True,fs=8.5):
    for x,e in ((x0,e0),(x1,e1)):
        if e is not None: ax.plot([x,x],[e,y+(1.2 if y>e else -1.2)],color=DIM,lw=0.5)
    ax.annotate("",(x0,y),(x1,y),arrowprops=dict(arrowstyle="<|-|>",color=DIM,lw=0.7,shrinkA=0,shrinkB=0,mutation_scale=7))
    ax.text((x0+x1)/2,y+(0.9 if above else -0.9),txt,color=DIM,ha="center",va="bottom" if above else "top",fontsize=fs)
def vdim(y0,y1,x,txt,e0=None,e1=None,left=True,fs=8.5):
    for y,e in ((y0,e0),(y1,e1)):
        if e is not None: ax.plot([e,x+(1.2 if x>e else -1.2)],[y,y],color=DIM,lw=0.5)
    ax.annotate("",(x,y0),(x,y1),arrowprops=dict(arrowstyle="<|-|>",color=DIM,lw=0.7,shrinkA=0,shrinkB=0,mutation_scale=7))
    ax.text(x+(-0.9 if left else 0.9),(y0+y1)/2,txt,color=DIM,ha="right" if left else "left",va="center",fontsize=fs,rotation=90)
def note(xy,xytext,txt,ha="left",c=DIM,fs=8):
    ax.annotate(txt,xy,xytext,color=c,fontsize=fs,ha=ha,va="center",arrowprops=dict(arrowstyle="-|>",color=c,lw=0.6,mutation_scale=6,shrinkA=1,shrinkB=0))
def title(x,t,y=-16,sub=None):
    ax.text(x,y,t,ha="center",va="top",fontsize=11.5,fontweight="bold",color=INK)
    if sub: ax.text(x,y-5.5,sub,ha="center",va="top",fontsize=8,color="#666")
CL=(0,(8,2,1.5,2))
# ---------- FRONT ----------
draw("front",0,0,hidden=False)
hdim(0,X,Z+16,"36",Z,Z)
hdim(BI,X-BI,Z+8,"%g"%round(X-2*BI,1),Z-BI,Z-BI)
vdim(0,Z,-26,"95",0,0)
vdim(BI,Z-BI,-17,"%g"%round(Z-2*BI,1),BI,BI)
vdim(0,wcz,-8,"68.5 (window centre)",0,None)
ax.plot([-9.2,X/2-11.5],[wcz,wcz],color=DIM,lw=0.4,ls=CL)
note((X/2+WW/2,wcz+WH/2),(X+5,72),"display window %g x %g"%(WW,WH))
note((X/2+OHX/2,ocz+OHZ/2),(X+5,82),"4x M2 countersunk (OLED)\nhole pattern %g x %g,\ncentred 2.0 below the window"%(OHX,OHZ))
note((X-BI,Z-BI),(X+5,93),"4x M3 countersunk\n%g from the edges"%BI)
note((X/2+9.3,24),(X+5,24),"honeycomb vent\n5.0 across flats, 1.2 web\n%d cells" % len(g["cells"]))
note((X/2+5.5,g["LOGO_Z"]),(X+5,49),"Home Assistant logo\nengraved 0.6, 16 wide")
note((X-0.9,0.9),(X+5,3),"R3")
ax.plot([X/2,X/2],[-5,Z+4.5],color=GH,lw=0.7,ls=CL)
for yy in (-5,Z+4.5):
    ax.annotate("",(X/2-4,yy),(X/2,yy),arrowprops=dict(arrowstyle="-|>",color=GH,lw=0.9,mutation_scale=8,shrinkA=0,shrinkB=0))
    ax.text(X/2+1.2,yy,"A",color=GH,fontsize=9,fontweight="bold",va="center",ha="left")
title(X/2,"FRONT")
# ---------- SIDE ----------
sx=104
draw("side",sx,0)
hdim(sx,sx+Y,Z+8,"32",Z,Z)
hdim(sx,sx+8.5,-7,"8.5",0,None,above=False)
vdim(0,20,sx+Y+9,"20",sx+Y,None,left=False)
note((sx+Y/2+7.5,70),(sx+Y+5,76),"5 louvres each side\n15 x 1.6, pitch 4",)
ax.plot([sx+8.5,sx+Y+10.2],[20,20],color=DIM,lw=0.4,ls=CL)
ax.plot([sx+8.5,sx+8.5],[-8,20],color=DIM,lw=0.4,ls=CL)
note((sx+8.5-2.4,20+2.3),(sx-5,31),"dia 6.7\nSMA antenna\nbulkhead",ha="right")
note((sx+1.1,60),(sx-5,60),"front plate 2.2",ha="right")
ax.text(sx+1,Z+1.3,"front",ha="left",va="bottom",fontsize=7.5,color="#666")
ax.text(sx+Y-1,Z+1.3,"wall",ha="right",va="bottom",fontsize=7.5,color="#666")
title(sx+Y/2,"RIGHT SIDE")
# ---------- SECTION ----------
cx=176
for key,hatch,fc in (("body","////","#e9eef5"),("front","\\\\\\\\","#d5e0ee")):
    for o,inn in SEC[key]:
        verts=list(o+[cx,0])+[o[0]+[cx,0]]; codes=[Path.MOVETO]+[Path.LINETO]*(len(o)-1)+[Path.CLOSEPOLY]
        for q in inn:
            verts+=list(q+[cx,0])+[q[0]+[cx,0]]; codes+=[Path.MOVETO]+[Path.LINETO]*(len(q)-1)+[Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts,codes),facecolor=fc,edgecolor="#5b7088",hatch=hatch,lw=0,zorder=1))
draw("sec",cx,0,hidden=False,lw=0.8)
def ghost(y0,y1,z0,z1,fill=False):
    ax.add_patch(Rectangle((cx+y0,z0),y1-y0,z1-z0,fill=fill,facecolor="#fbe9dc",edgecolor=GH,lw=0.8,ls=(0,(4,1.5)),zorder=3,alpha=1))
# ESP32 board (upside-down, USB-C at the bottom, module at the top)
ghost(PF,PB,BZ,BZ+PL,True)                        # PCB
ghost(PB,PB+3.2,BZ+PL-18.3,BZ+PL-2.2)              # module shield
ghost(PB,PB+3.2,BZ-1.2,BZ+6.2)                    # USB-C
ghost(PF-2.5,PF,BZ+0.5,BZ+PL-0.5)                 # pin header plastic
ghost(PF-2.5-14,PF-2.5,BZ+PL-16,BZ+PL-1.5)                # Dupont housings (4 wires)
# OLED
oy=FT+OSO; hz=ocz+OHZ/2+0.65
ghost(oy-1.45,oy,ocz+0.5-8.45,ocz+0.5+8.45,True)  # glass
ghost(oy,oy+1.1,ocz-12.95,ocz+12.95,True)         # PCB
ghost(oy+1.1,oy+3.6,hz-1.3,hz+1.3)                # header plastic
ghost(oy+3.6,oy+17.6,hz-1.3,hz+1.3)               # Dupont housing
rx=cx+Y+5
note((cx+oy+12,hz),(rx,hz+3),"jumper wire housing on the OLED\n14 long, %.1f clear of back wall"%(Y-W-(oy+17.6)),c=GH)
note((cx+oy+0.5,ocz-6),(rx,ocz+3),"OLED 0.96 in, board 25.6 x 25.9\non %g stand-offs"%OSO,c=GH)
note((cx+PB+1.6,BZ+PL-10),(rx,BZ+PL-9),"ESP32 module, leans on two rests\n1.0 of air to the back wall",c=GH)
note((cx+PF+0.8,BZ+20),(rx,BZ+20),"ESP32 DevKitC PCB 48.3 x 27.9 x 1.6\nback face 25.7 from the front",c=GH)
note((cx+PF-9,BZ+PL-12),(rx,BZ+PL+2.5),"jumper wire housings on the ESP32\n5.4 clear of front plate",c=GH)
note((cx+FT+10,45.0),(cx-12,38),"2 pillars hold\nthe board",ha="right")
note((cx+PB+1.6,BZ+1),(rx,-1),"USB-C through the bottom",c=GH)
hdim(cx,cx+Y,Z+16,"32",Z,Z)
hdim(cx,cx+PB,Z+8,"25.7",Z,BZ+PL)
vdim(0,BZ,cx-7,"4.5",cx,cx)
vdim(BZ,BZ+PL,cx-7,"48.3",None,cx)
note((cx+1.1,Z-9),(cx-12,Z-9),"2.2",ha="right")
note((cx+Y-1,Z-9),(cx+Y+5,Z-3),"back wall 2.0")
title(cx+Y/2,"SECTION A-A",sub="orange dashed: components, for reference")
# ---------- BACK ----------
bx=272
draw("back",bx+X,0)
hx0,hx1=bx+WX,bx+X-WX
hdim(hx0,hx1,Z+8,"%g"%(X-2*WX),WZ,WZ)
hdim(bx,hx0,Z+8,"%g"%WX,Z,None)
vdim(WZ,Z,bx+X+9,"%g"%(Z-WZ),None,bx+X,left=False)
ax.plot([hx1,bx+X+10.2],[WZ,WZ],color=DIM,lw=0.4,ls=CL)
note((hx1+1.5,WZ-1.2),(bx+X+5,66),"2x wall screw hole\ndia 3.8, countersunk\nfrom inside")
note((bx+X/2,30),(bx+X+5,30),"dashed: hidden edges\n(screw posts, PCB stops,\nguide ribs, front plate)")
title(bx+X/2,"BACK")
# ---------- BOTTOM ----------
by=-52
draw("bottom",0,by)
uc=by-(PB+1.6)
hdim(X/2-6.75,X/2+6.75,by-Y-8,"13.5",uc-3.8,uc-3.8,above=False)
vdim(by,uc,X+9,f"{PB+1.6:.1f}",X,None,left=False)
ax.plot([X/2+6.75,X+10.2],[uc,uc],color=DIM,lw=0.4,ls=CL)
vdim(by,by-Y,-9,"32",0,0)
note((X/2-6.75,uc),(-14,uc-9),"USB-C opening\n13.5 x 7.6",ha="right")
ax.text(X/2,by+1.2,"front",ha="center",va="bottom",fontsize=7.5,color="#666")
ax.text(X+1.2,by-Y+1,"wall",ha="left",va="bottom",fontsize=7.5,color="#666")
title(X/2,"BOTTOM",y=by-Y-16)
# ---------- ISO ----------
vis,_=P["iso"]; allp=np.vstack(vis); ix=118-allp[:,0].min(); iy=(by+4)-allp[:,1].max()
draw("iso",ix,iy,hidden=False,lw=0.7)
title(ix+(allp[:,0].min()+allp[:,0].max())/2,"ISOMETRIC",y=iy+allp[:,1].min()-6)
# ---------- title block ----------
tx=196
ax.text(tx,by-8,"Schupfa Box  |  wall case",fontsize=17,fontweight="bold",color=INK,va="top")
ax.text(tx,by-19,"Overall 36 x 95 x 32 mm. All dimensions in mm, scale 1:1 between views.\n"
        "Views and section are generated from the CAD model (case/src/schupfa_box.py).\n"
        "Two parts: body and front plate. PLA, printed without supports.\n"
        "Front plate: 4x M3x12 countersunk into M3 nuts in side slots. OLED: 4x M2x8 countersunk + nuts.",
        fontsize=9.5,color="#444",va="top",linespacing=1.6)
ax.set_xlim(-45,356); ax.set_ylim(iy+allp[:,1].min()-22,118); ax.set_aspect("equal"); ax.axis("off")
fig.savefig(OUT,bbox_inches="tight",facecolor="white")
print("ok")
