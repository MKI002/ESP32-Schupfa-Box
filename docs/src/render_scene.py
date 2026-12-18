"""Blender (bpy) scene for the Schupfa-Box renders.
Usage: python scene.py -- <mode: closed|open|explode|nuts|oled> <out.png> <camera> <samples> <width> [explode 0..1] [inlay]
(nuts and oled are the assembly step pictures, use them with the camera of the same name)
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
MODE=args[0] if args else 'closed'
OUT=os.path.abspath(args[1] if len(args)>1 else 'render.png')  # Blender would resolve a bare name against the drive root on Windows
CAM=args[2] if len(args)>2 else 'hero'
SAMPLES=int(args[3]) if len(args)>3 else 64
RESX=int(args[4]) if len(args)>4 else 800
EXF=float(args[5]) if len(args)>5 else 1.0
INLAY=len(args)>6 and args[6]=='inlay'              # white logo inlay pressed into the front plate (inlay.stl)
HERE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
M=0.001
X,Y,Z=36,32,95
OPEN=MODE=='open'; EXPL=MODE=='explode'; CUT=MODE=='cutout'
STEP=MODE in ('nuts','oled')       # assembly step pictures: studio backdrop, only the parts of that step

# ------------------------------------------------------------------ materials
def mat(name,col,rough=0.5,metal=0.0,coat=0.0,coat_rough=0.05,spec=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if coat: b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=coat_rough
    if spec is not None: b.inputs['Specular IOR Level'].default_value=spec
    return m
def add_bump(m,kind,dist,scale=1.0,strength=1.0,rough_var=0.0):
    """Physically sized bump: dist = relief depth in metres, texture in world space."""
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    geo=nt.nodes.new('ShaderNodeNewGeometry'); bump=nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=strength; bump.inputs['Distance'].default_value=dist
    if kind=='layers_y':          # FDM layer lines stacked along Y, 0.2 mm
        sep=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'],sep.inputs['Vector'])
        mul=nt.nodes.new('ShaderNodeMath'); mul.operation='MULTIPLY'; mul.inputs[1].default_value=math.pi/0.0002
        sn=nt.nodes.new('ShaderNodeMath'); sn.operation='SINE'; ab=nt.nodes.new('ShaderNodeMath'); ab.operation='ABSOLUTE'
        pw=nt.nodes.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=0.5
        nt.links.new(sep.outputs['Y'],mul.inputs[0]); nt.links.new(mul.outputs[0],sn.inputs[0]); nt.links.new(sn.outputs[0],ab.inputs[0]); nt.links.new(ab.outputs[0],pw.inputs[0])
        nt.links.new(pw.outputs[0],bump.inputs['Height'])
    else:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=8; n.inputs['Roughness'].default_value=0.62
        nt.links.new(geo.outputs['Position'],n.inputs['Vector'])
        if kind=='pei':           # textured PEI build plate: fine pebbled grain
            v=nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=scale*1.6; v.feature='SMOOTH_F1'
            nt.links.new(geo.outputs['Position'],v.inputs['Vector'])
            mx=nt.nodes.new('ShaderNodeMath'); mx.operation='ADD'
            nt.links.new(n.outputs['Fac'],mx.inputs[0]); nt.links.new(v.outputs['Distance'],mx.inputs[1]); nt.links.new(mx.outputs[0],bump.inputs['Height'])
        else:
            nt.links.new(n.outputs['Fac'],bump.inputs['Height'])
        if rough_var:
            mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=b.inputs['Roughness'].default_value-rough_var
            mr.inputs['To Max'].default_value=b.inputs['Roughness'].default_value+rough_var
            nt.links.new(n.outputs['Fac'],mr.inputs['Value']); nt.links.new(mr.outputs['Result'],b.inputs['Roughness'])
    nt.links.new(bump.outputs['Normal'],b.inputs['Normal'])
    return m
BLUE=(0.005,0.013,0.066)
PLA=add_bump(mat('PLA',BLUE,rough=0.36),'layers_y',0.000035)
PLAF=add_bump(mat('PLAfront',BLUE,rough=0.42),'pei',0.000025,scale=2600,rough_var=0.08)
PLAW=add_bump(mat('PLAwhite',(0.80,0.80,0.78),rough=0.42),'pei',0.000025,scale=2600,rough_var=0.08)
SCREW=add_bump(mat('blackoxide',(0.075,0.075,0.08),rough=0.3,metal=1.0),'noise',0.000008,scale=6000)
PCB=mat('pcb',(0.006,0.006,0.007),rough=0.28,coat=0.6)
OLEDPCB=mat('oledpcb',(0.004,0.02,0.11),rough=0.3,coat=0.6)
GOLD=mat('gold',(0.83,0.62,0.28),rough=0.24,metal=1.0)
GOLDK=add_bump(mat('goldknurl',(0.83,0.62,0.28),rough=0.3,metal=1.0),'noise',0.000006,scale=5000)
STEEL=mat('steel',(0.72,0.72,0.74),rough=0.28,metal=1.0)
TIN=mat('tin',(0.8,0.8,0.8),rough=0.35,metal=1.0)
PLAST=mat('plast',(0.012,0.012,0.012),rough=0.45)
ANT=add_bump(mat('antenna',(0.009,0.009,0.01),rough=0.48),'noise',0.000012,scale=3500,rough_var=0.06)
CABLE=add_bump(mat('cable',(0.02,0.02,0.021),rough=0.55),'noise',0.00001,scale=3000)
SWITCH=mat('switch',(0.86,0.86,0.84),rough=0.22,coat=0.4,coat_rough=0.08)
GAP=mat('gap',(0.03,0.03,0.03),rough=0.8)
WALL=add_bump(mat('wall',(0.72,0.71,0.69),rough=0.92),'noise',0.00035,scale=260,strength=0.9)
GLASS=mat('glass',(0.002,0.002,0.003),rough=0.04,coat=1.0,coat_rough=0.02)
FPC=mat('fpc',(0.35,0.16,0.03),rough=0.35,coat=0.3)
om=bpy.data.materials.new('oled'); om.use_nodes=True; nt=om.node_tree; b=nt.nodes['Principled BSDF']
img=bpy.data.images.load(os.path.join(HERE,'oled.png')); tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=img; tex.interpolation='Closest'
b.inputs['Base Color'].default_value=(0,0,0,1); b.inputs['Roughness'].default_value=0.04; b.inputs['Coat Weight'].default_value=1.0
nt.links.new(tex.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=5.0

# ------------------------------------------------------------------ helpers
def setmat(o,m): o.data.materials.clear(); o.data.materials.append(m)
def act(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
def smooth(o,angle=35):
    act(o); bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
def imp(path,m):
    bpy.ops.wm.stl_import(filepath=path,global_scale=M); o=bpy.context.selected_objects[0]; setmat(o,m); smooth(o); return o
def box(x0,y0,z0,x1,y1,z1,m,bevel=0.0,seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1,location=((x0+x1)/2*M,(y0+y1)/2*M,(z0+z1)/2*M)); o=bpy.context.object
    o.scale=((x1-x0)*M,(y1-y0)*M,(z1-z0)*M); bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv=o.modifiers.new('b','BEVEL'); bv.width=bevel*M; bv.segments=seg; smooth(o,50)
    setmat(o,m); return o
def cyl(p,axis,r,L,m,verts=64,flat=False):
    bpy.ops.mesh.primitive_cylinder_add(radius=r*M,depth=L*M,vertices=verts); o=bpy.context.object
    if axis=='x': o.rotation_euler=(0,math.radians(90),0)
    if axis=='y': o.rotation_euler=(math.radians(90),0,0)
    o.location=(p[0]*M,p[1]*M,p[2]*M); bpy.ops.object.transform_apply(location=False,rotation=True,scale=False)
    setmat(o,m)
    if not flat: smooth(o,40)
    return o
def lathe(profile,origin,axis,m,n=96,knurl=0,kd=0.0,angle=38):
    """Surface of revolution. profile = [(radius, position along axis)], origin = point on the axis (mm)."""
    rmax=max(r for r,_ in profile); verts=[]; faces=[]
    for r,h in profile:
        for i in range(n):
            t=2*math.pi*i/n; rr=max(r,1e-4)
            if knurl and r>=rmax-1e-6:
                ph=(i*knurl/n)%1.0; rr=r-kd*(1-abs(2*ph-1))
            c,s=rr*math.cos(t),rr*math.sin(t)
            p={'x':(h,c,s),'y':(c,h,s),'z':(c,s,h)}[axis]
            verts.append(((p[0]+origin[0])*M,(p[1]+origin[1])*M,(p[2]+origin[2])*M))
    for k in range(len(profile)-1):
        for i in range(n):
            a=k*n+i; bq=k*n+(i+1)%n; faces.append((a,bq,bq+n,a+n))
    me=bpy.data.meshes.new('lathe'); me.from_pydata(verts,[],faces)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-7); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new('lathe',me); bpy.context.collection.objects.link(o); setmat(o,m); smooth(o,angle); return o
def boolean(a,bobj,op):
    md=a.modifiers.new('bool','BOOLEAN'); md.operation=op; md.object=bobj; md.solver='EXACT'
    act(a); bpy.ops.object.modifier_apply(modifier=md.name); bpy.data.objects.remove(bobj,do_unlink=True); return a
def bevel(o,w,seg=2,angle=35):
    bv=o.modifiers.new('bev','BEVEL'); bv.width=w*M; bv.segments=seg; bv.limit_method='ANGLE'; bv.angle_limit=math.radians(angle); smooth(o,40)
def curve(pts,r,m):
    cd=bpy.data.curves.new('c','CURVE'); cd.dimensions='3D'; cd.bevel_depth=r*M; cd.bevel_resolution=6; cd.resolution_u=24
    sp=cd.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp,p in zip(sp.bezier_points,pts):
        bp.co=Vector(p)*M; bp.handle_left_type=bp.handle_right_type='AUTO'
    o=bpy.data.objects.new('c',cd); bpy.context.collection.objects.link(o); o.data.materials.append(m); return o
class Group:
    """Collect everything created inside the with-block under one empty."""
    def __init__(s,name): s.e=bpy.data.objects.new(name,None); bpy.context.collection.objects.link(s.e)
    def __enter__(s): s.before=set(bpy.data.objects); return s
    def __exit__(s,*a):
        for o in bpy.data.objects:
            if o not in s.before and o.parent is None and o is not s.e: o.parent=s.e
    def move(s,dx=0,dy=0,dz=0): s.e.location=(s.e.location.x+dx*M,s.e.location.y+dy*M,s.e.location.z+dz*M)

# ------------------------------------------------------------------ case
BODY=imp(os.path.join(HERE,'body.stl'),PLA)
with Group('front') as G_front:
    imp(os.path.join(HERE,'front.stl'),PLAF)
    if INLAY: imp(os.path.join(HERE,'inlay.stl'),PLAW)
wcx,wcz=X/2,Z-26.5
BI=5.3                                                # M3 screw axis from the outer faces
BOSS=[(BI,BI),(X-BI,BI),(BI,Z-BI),(X-BI,Z-BI)]
ocz=wcz-2.0                                           # centre of the OLED hole pattern (the lit area sits 2 mm above it)
OY=2.2+1.7                                            # front face of the OLED board: plate + stand-offs
OH=[(wcx+dx,ocz+dz) for dx in(-11.1,11.1) for dz in(-11.2,11.2)]
HZ=ocz+11.2+0.65                                      # pin header row of the OLED
def screw(r_head,r_major,length,af,cs_depth,pitch):
    """Countersunk hex-socket screw along +Y, head face at y=0.12, real hex socket and helical thread."""
    depth=0.6*pitch; r_minor=r_major-depth; n=48; per=8
    y0=cs_depth+0.35                                   # plain neck under the head
    sd=0.55*af                                         # socket depth (ISO 10642: about 0.6 x key size)
    def hexr(t,k):                                     # hexagon of the key size, k scales it (k=0: centre point)
        a=(t+math.pi/6)%(math.pi/3)-math.pi/6
        return max(1e-4,k*af/2/math.cos(a))
    rows=[(0.12+sd+0.25*af,None,('hex',0.0)),(0.12+sd,None,('hex',1.0)),(0.12,None,('hex',1.0)),
          (0.12,None,r_head-0.22),(0.24,None,r_head),(cs_depth,None,r_major),(y0,None,r_major)]
    steps=int((length-y0)/pitch*per)
    for k in range(1,steps+1): rows.append((y0+(length-y0)*k/steps,True,0))
    rows.append((length,None,1e-4))
    verts=[]; faces=[]
    for y,thread,r in rows:
        for i in range(n):
            t=2*math.pi*i/n
            if thread:
                u=((y-y0)/pitch-i/n)%1.0; tri=1-abs(2*u-1)          # 60 degree V profile wound once per pitch
                fade=min(1.0,(y-y0)/pitch)                           # thread runs in over the first turn
                rr=r_major-depth*(1-tri)*fade
                rr=min(rr,r_minor-0.1+(length-y)/0.5*(depth+0.1))    # chamfered tip
            elif isinstance(r,tuple): rr=hexr(t,r[1])
            else: rr=r
            verts.append((rr*math.cos(t)*M,y*M,rr*math.sin(t)*M))
    for k in range(len(rows)-1):
        for i in range(n):
            a=k*n+i; b=k*n+(i+1)%n; faces.append((a,b,b+n,a+n))
    me=bpy.data.meshes.new('screw'); me.from_pydata(verts,[],faces)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-7); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new('screw',me); bpy.context.collection.objects.link(o); setmat(o,SCREW)
    smooth(o,30); return o
def hexnut(af,th,hole):
    """Hex nut along +Y, centred on the origin, corners chamfered like a turned nut."""
    rc=af/math.sqrt(3); h=th/2; ri=hole/2; o=cyl((0,0,0),'y',rc,th+0.2,SCREW,verts=6,flat=True)
    ring=[(ri+0.18,-h),(rc-0.45,-h),(rc-0.08,-h+0.3),(rc-0.08,h-0.3),(rc-0.45,h),(ri+0.18,h),(ri,h-0.18),(ri,-h+0.18),(ri+0.18,-h)]
    boolean(o,lathe(ring,(0,0,0),'y',SCREW,n=96),'INTERSECT'); smooth(o,25); return o
def place(proto,pts,rot=0.0,y=0.0,spin=True):
    out=[]
    for i,(x,z) in enumerate(pts):
        o=proto if i==0 else proto.copy()
        if i: bpy.context.collection.objects.link(o)
        o.location=(x*M,y*M,z*M); o.rotation_euler=(0,math.radians((17+i*47 if spin else 0)+rot),0); out.append(o)
    return out
with Group('m3') as G_m3: place(screw(3.0,1.5,8,2.0,1.6,0.5),BOSS)                # M3 x 8 countersunk
with Group('m2') as G_m2: place(screw(1.9,1.0,8,1.3,1.05,0.4),OH,rot=20)          # M2 x 8 countersunk
NUT_Y=2.2+2.6+1.2                                                                 # M3 nut pulled against the front face of its slot
with Group('n3') as G_n3: N3=place(hexnut(5.5,2.4,2.5),BOSS,y=NUT_Y,spin=False)   # M3 nuts in the side slots, flats up and down
INWARD=[1 if x<X/2 else -1 for x,z in BOSS]
with Group('n2') as G_n2: N2=place(hexnut(4.0,1.6,1.6),OH,rot=31,y=OY+1.1+0.8)          # M2 nuts behind the OLED board

# ------------------------------------------------------------------ OLED module
with Group('oled') as G_oled:                           # 0.96" module JMD0.96D-1: board 25.6 x 25.9, glass 24.7 x 16.9
    box(wcx-12.37,OY-1.45,ocz+0.5-8.45,wcx+12.37,OY,ocz+0.5+8.45,GLASS)
    bpy.ops.mesh.primitive_plane_add(size=1,location=(wcx*M,(OY-1.46)*M,wcz*M),rotation=(math.radians(90),0,0)); o=bpy.context.object
    o.scale=(21.74*M,10.87*M,1); setmat(o,om)
    pcb=box(wcx-12.8,OY,ocz-12.95,wcx+12.8,OY+1.1,ocz+12.95,OLEDPCB)
    for x,z in OH:                                                     # M2 mounting holes with tinned rings
        boolean(pcb,cyl((x,OY+0.55,z),'y',1.1,3,OLEDPCB,verts=40),'DIFFERENCE')
        lathe([(1.1,OY-0.03),(1.7,OY-0.03),(1.7,OY+1.13),(1.1,OY+1.13),(1.1,OY-0.03)],(x,0,z),'y',TIN,n=48)
    bv=pcb.modifiers.new('b','BEVEL'); bv.width=0.15*M; bv.segments=1; smooth(pcb,50)
    box(wcx-5.5,OY-0.35,ocz-13.6,wcx+5.5,OY,ocz-7.95,FPC)               # flex tail folded round the lower edge
    box(wcx-5.5,OY+1.1,ocz-13.6,wcx+5.5,OY+1.25,ocz-5.5,FPC)
    box(wcx-2.2,OY+1.1,ocz+5.0,wcx+0.6,OY+2.0,ocz+8.0,PLAST)            # regulator
    for i in range(8): box(wcx-11+i*1.75,OY+1.1,ocz-1.5,wcx-10.1+i*1.75,OY+1.6,ocz+0.6,mat(f'smd{i}',(0.25,0.18,0.1),rough=0.5))
    for i in range(4):
        x=wcx-3.81+i*2.54
        box(x-0.32,OY-2.0,HZ-0.32,x+0.32,OY+9.7,HZ+0.32,GOLD)
        lathe([(0,OY-0.65),(0.75,OY-0.4),(0.9,OY)],(x,0,HZ),'y',TIN,n=24)   # solder joints on the glass side
    box(wcx-5.08,OY+1.1,HZ-1.27,wcx+5.08,OY+3.6,HZ+1.27,PLAST,bevel=0.15,seg=1)
    if not EXPL and not STEP:
        for i in range(4):
            x=wcx-3.81+i*2.54; box(x-1.22,OY+3.6,HZ-1.22,x+1.22,OY+17.6,HZ+1.22,PLAST,bevel=0.2,seg=2)

# ------------------------------------------------------------------ ESP32 dev board (upside down, parts towards the wall)
PB=Y-2-3.3-1.0; PF=PB-1.6
bx0,bx1=X/2-13.97,X/2+13.97; bz0,bz1=4.5,4.5+48.3
with Group('esp') as G_esp:
    box(bx0,PF,bz0,bx1,PB,bz1,PCB,bevel=0.3,seg=2)
    box(X/2-9,PB,bz1-19.7,X/2+9,PB+0.8,bz1-0.5,mat('modpcb',(0.006,0.006,0.007),rough=0.3,coat=0.5))   # ESP32-WROOM-32U
    box(X/2-8,PB+0.8,bz1-18.3,X/2+8,PB+3.2,bz1-5.6,STEEL,bevel=0.3,seg=2)        # RF shield
    box(X/2-2.6,PB+0.8,bz1-6.2,X/2+8,PB+3.2,bz1-2.2,STEEL,bevel=0.3,seg=2)       # ... with the corner left open for the antenna socket
    lathe([(0,PB+0.8),(1.0,PB+0.8),(1.0,PB+1.5),(0.6,PB+1.5),(0.6,PB+2.0),(0,PB+2.0)],(X/2-5.7,0,bz1-3.3),'y',GOLD,n=32)   # U.FL socket, on the side of the pin row with GPIO21/22
    box(X/2-4.47,PB,bz0-1.2,X/2+4.47,PB+3.26,bz0+6.1,STEEL,bevel=1.2,seg=4)       # USB-C receptacle
    box(X/2-2.5,PB,bz0+12,X/2+2.5,PB+0.9,bz0+17,PLAST)                            # CP2102
    for sx_ in (X/2-9.5,X/2+9.5):                                                  # EN / BOOT buttons
        box(sx_-2,PB,bz0+1,sx_+2,PB+1.5,bz0+5,STEEL,bevel=0.2,seg=1); cyl((sx_,PB+1.8,bz0+3),'y',1.0,0.8,PLAST,verts=24)
    for side in (bx0+1.27,bx1-1.27):
        box(side-1.25,PF-2.5,bz0+0.01,side+1.25,PF,bz1-0.01,PLAST)
        for i in range(19):
            z=bz0+1.27+i*2.54
            box(side-0.32,PF-8.5,z-0.32,side+0.32,PB+0.9,z+0.32,GOLD)
            lathe([(0.34,PB+0.9),(0.55,PB+0.25),(0.85,PB)],(side,0,z),'y',TIN,n=16)
# jumper wires in the colours of the wiring diagram: GND black, SCL orange, SDA blue, VCC red
WIRES=[]; wire_cols=[(0.02,0.02,0.02),(0.80,0.36,0.02),(0.02,0.16,0.70),(0.55,0.02,0.02)]; wire_slot=[0,2,3,1]
if not EXPL and not STEP:
    need=[(bx0+1.27,18),(bx0+1.27,16),(bx0+1.27,13),(bx1-1.27,18)]
    for k,(xx,i) in enumerate(need):
        z=bz0+1.27+i*2.54
        box(xx-1.22,PF-16.5,z-1.22,xx+1.22,PF-2.5,z+1.22,PLAST,bevel=0.2,seg=2)
        WIRES.append(((xx,PF-16.7,z),(wcx-3.81+wire_slot[k]*2.54,OY+17.85,HZ),k))

# ------------------------------------------------------------------ SMA bulkhead + antenna (axis +X out of the right side wall)
AY,AZ=8.5,20.0
with Group('sma') as G_sma:
    prof=[(0,X-0.2),(2.6,X-0.2)]; x=X; 
    while x<X+9.6:                                     # 1/4"-36 thread, shown as rings
        prof+=[(2.78,x),(3.17,x+0.35)]; x+=0.706
    prof+=[(2.78,X+9.9),(2.3,X+10.2),(0,X+10.2)]
    lathe(prof,(0,AY,AZ),'x',GOLD,n=64,angle=80)
    lathe([(3.3,X),(4.9,X),(4.9,X+0.5),(3.3,X+0.5)],(0,AY,AZ),'x',GOLD,n=64)          # washer
    nut=cyl((X+1.6,AY,AZ),'x',8.0/math.sqrt(3),2.2,GOLD,verts=6,flat=True); nut.rotation_euler=(math.radians(15),0,0)
    ch=lathe([(3.0,X+0.3),(5.2,X+0.3),(5.2,X+2.9),(3.0,X+2.9),(3.0,X+0.3)],(0,AY,AZ),'x',GOLD,n=64)
    # chamfer the hex corners like a turned nut
    cone=lathe([(0,X+0.3),(4.05,X+0.3),(4.5,X+0.75),(4.5,X+2.45),(4.05,X+2.9),(0,X+2.9)],(0,AY,AZ),'x',GOLD,n=96)
    bpy.data.objects.remove(ch,do_unlink=True); boolean(nut,cone,'INTERSECT'); smooth(nut,25)
HX=X+25.5                                              # hinge pin position
with Group('antenna') as G_ant:
    # knurled coupling nut of the SMA plug
    lathe([(3.3,X+3.6),(4.05,X+3.6),(4.5,X+4.05),(4.5,X+11.0),(4.05,X+11.45),(3.6,X+11.45)],(0,AY,AZ),'x',GOLDK,n=240,knurl=40,kd=0.28,angle=20)
    lathe([(3.4,X+11.2),(3.9,X+11.2),(3.9,X+12.6)],(0,AY,AZ),'x',GOLD,n=64)             # plug body behind the nut
    # moulded base barrel
    lathe([(3.9,X+12.2),(4.55,X+12.2),(4.9,X+12.6),(4.9,X+19.0),(4.6,X+19.3),(0,X+19.3)],(0,AY,AZ),'x',ANT,n=96)
    # tongue (fixed half of the knuckle)
    t=box(X+18.5,AY-1.7,AZ-5.5,HX,AY+1.7,AZ+5.5,ANT); e=cyl((HX,AY,AZ),'y',4.9,3.4,ANT,verts=96); boolean(t,e,'UNION')
    lim=cyl((HX-2.5,AY,AZ),'x',4.9,16,ANT,verts=96); boolean(t,lim,'INTERSECT'); bevel(t,0.25)
    # fork (moving half), part of the whip moulding
    f=cyl((HX,AY,AZ),'y',4.9,9.8,ANT,verts=96); up=box(HX-4.9,AY-4.9,AZ,HX+4.9,AY+4.9,AZ+7.5,ANT); boolean(f,up,'UNION')
    lim=cyl((HX,AY,AZ+1),'z',4.9,14,ANT,verts=96); boolean(f,lim,'INTERSECT')
    slot=box(HX-8,AY-1.9,AZ-8,HX+8,AY+1.9,AZ+5.6,ANT); boolean(f,slot,'DIFFERENCE'); bevel(f,0.25)
    lathe([(0,-5.0),(1.5,-5.0),(1.7,-4.8),(1.7,-4.6)],(HX,AY,AZ),'y',STEEL,n=32)        # hinge pin heads
    lathe([(1.7,4.6),(1.7,4.8),(1.5,5.0),(0,5.0)],(HX,AY,AZ),'y',STEEL,n=32)
    cyl((HX,AY,AZ),'y',1.4,9.4,STEEL,verts=32)
    # whip: straight lower sleeve, step, long taper, domed tip
    lathe([(0,AZ+7.2),(4.9,AZ+7.2),(4.9,AZ+38),(4.8,AZ+38.4),(4.45,AZ+38.9),(4.4,AZ+39.6),(3.55,AZ+107),(3.4,AZ+108.4),(2.9,AZ+109.5),(1.8,AZ+110.3),(0,AZ+110.6)],(HX,AY,0),'z',ANT,n=96,angle=50)

# ------------------------------------------------------------------ USB-C cable
UY=PB+1.63
with Group('cable') as G_cable:
    if not EXPL and not CUT and not STEP:
        box(X/2-4.17,UY-1.28,-3.5,X/2+4.17,UY+1.28,3.0,STEEL,bevel=1.2,seg=4)
        box(X/2-6.1,UY-3.3,-23.5,X/2+6.1,UY+3.3,-1.8,CABLE,bevel=2.2,seg=6)
        prof=[(0,-23.3),(3.3,-23.3)]; z=-23.6
        for i in range(7): prof+=[(3.25-i*0.16,z),(3.25-i*0.16,z-1.0),(2.75-i*0.14,z-1.0),(2.75-i*0.14,z-1.7)]; z-=1.7
        prof+=[(1.9,z),(0,z)]
        lathe(prof,(X/2,UY,0),'z',CABLE,n=48,angle=60)
        curve([(X/2,UY,z+1),(X/2,UY+0.6,z-25),(X/2+3,UY+1.5,z-70),(X/2+9,UY+1.8,z-150),(X/2+10,UY+1.9,z-320)],1.75,CABLE)

# ------------------------------------------------------------------ wall + light switch
if EXPL or STEP:
    bpy.ops.mesh.primitive_plane_add(size=14,location=(0,0.22,0.05),rotation=(math.radians(90),0,0)); setmat(bpy.context.object,mat('backdrop',(0.60,0.61,0.63),rough=0.95))
elif not CUT:
    bpy.ops.mesh.primitive_plane_add(size=3,location=(0,(Y+0.01)*M,0.05),rotation=(math.radians(90),0,0)); setmat(bpy.context.object,WALL)
    sx,sz=-78,47.5
    box(sx-40.3,Y-9.5,sz-40.3,sx+40.3,Y,sz+40.3,SWITCH,bevel=2.6,seg=6)
    box(sx-27.9,Y-9.8,sz-27.9,sx+27.9,Y-9.4,sz+27.9,GAP)
    r=box(sx-27.5,Y-13.2,sz-27.5,sx+27.5,Y-8,sz+27.5,SWITCH,bevel=1.1,seg=5)
    act(r); bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY'); r.rotation_euler=(math.radians(-2.6),0,0)

# ------------------------------------------------------------------ arrangement
hinge=bpy.data.objects.new('hinge',None); bpy.context.collection.objects.link(hinge)
for g in (G_front,G_oled,G_m3,G_m2,G_n2): g.e.parent=hinge
if OPEN: hinge.rotation_euler=(0,0,math.radians(-118)); hinge.location=(-4*M,-3*M,0)
def hide(*groups):
    for g in groups:
        for o in [g.e]+list(g.e.children_recursive): o.hide_render=True
if MODE=='nuts':        # step 1: empty body, a nut half way into the side slot of the lower left post
    hide(G_front,G_oled,G_m3,G_m2,G_n2,G_esp,G_sma,G_ant,G_cable)
    for o,d,s in zip(N3,INWARD,(3.2,0,0,0)): o.location.x+=d*s*M
if MODE=='oled':        # step 2: front plate turned round, OLED on it, two M2 nuts on, two coming
    hide(G_esp,G_sma,G_ant,G_cable,G_m3,G_n3)
    BODY.hide_render=True
    hinge.rotation_euler=(0,0,math.radians(180)); hinge.location=(X*M,0,0)
    for o,s in zip(N2,(0,1.4,0,1.2)): o.location.y+=s*M   # two only just started on the screw tips (tip at 8 mm, nut 1.6 thick)
if EXPL:
    G_esp.move(dy=-50*EXF); G_oled.move(dy=-92*EXF); G_front.move(dy=-116*EXF); G_m2.move(dy=-142*EXF); G_m3.move(dy=-142*EXF)
    G_n2.move(dy=-76*EXF)
    s1=min(1.0,EXF/0.4); s2=max(0.0,(EXF-0.4)/0.6)                   # M3 nuts: first out of their side slots, then forward
    for o,d in zip(N3,INWARD): o.location.x+=d*6.5*s1*M; o.location.y-=11*s2*M
    G_ant.move(dx=18*EXF)
bpy.context.view_layer.update()
for a,bp,k in WIRES:
    pB=(hinge.matrix_world@(Vector(bp)*M))/M
    if OPEN: pts=[a,(a[0],a[1]-4,a[2]+2),((a[0]+pB.x)/2,(a[1]+pB.y)/2-9,(a[2]+pB.z)/2+9),(pB.x+3,pB.y-1.5,pB.z-0.5),tuple(pB)]
    else: pts=[a,(a[0],4.0,a[2]+4),((a[0]+bp[0])/2,11,a[2]+14),(bp[0],27,bp[2]-6),bp]
    curve(pts,0.62,mat(f'w{k}',wire_cols[k],rough=0.42))

# ------------------------------------------------------------------ camera, light, render
CAMS={'hero':((205,-335,92),(31,8,52),82,4.0,1.25),
      'wall':((150,-380,140),(-22,14,58),58,5.6,0.75),
      'open':((150,-270,150),(6,-8,52),52,11,0.75),
      'explode':((470,-300,150),(30,-62,58),72,32,0.625),
      'cut':((215,-330,120),(36,8,62),80,8,1.25),
      'logo':((95,-190,78),(19,0,49),90,8,0.75),
      'macro':((150,-150,62),(48,6,26),90,5.6,0.75),
      'front':((40,-420,60),(26,5,60),85,5.6,0.75),
      'nuts':((46,-40,42),(8,6,5.5),50,8,0.75),
      'oled':((125,-150,135),(18,-5,68),78,11,0.75)}
loc,tgt,lens,fstop,ASPECT=CAMS[CAM]; loc=Vector(loc)*M; tgt=Vector(tgt)*M
bpy.ops.object.camera_add(location=loc); cam=bpy.context.object; cam.data.lens=lens; cam.data.clip_start=0.005
d=tgt-loc; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); sc.camera=cam
cam.data.dof.use_dof=True; cam.data.dof.focus_distance=(Vector((X/2,0,60))*M-loc).length if not (EXPL or STEP) else d.length; cam.data.dof.aperture_fstop=fstop
def area(loc,size,power,col=(1,1,1),tgt=(0.0,0.0,0.05)):
    bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.object; l.data.size=size; l.data.energy=power; l.data.color=col
    dd=Vector(tgt)-Vector(loc); l.rotation_euler=dd.to_track_quat('-Z','Y').to_euler()
area((-0.55,-0.45,0.50),0.55,26,(1.0,0.96,0.90))        # window from the upper left
area((0.50,-0.35,0.05),0.40,5,(0.88,0.93,1.0))          # cool fill from the right
if EXPL or STEP:
    area((0.45,-0.10,0.30),0.5,6,(1,1,1),tgt=(0.02,-0.06,0.05))
    area((0.9,-1.3,0.8),2.0,95,(1,1,1),tgt=(-0.4,0.22,0.1))      # even light on the backdrop
if OPEN: area((0.10,-0.16,0.07),0.10,0.6,(1,0.97,0.92),tgt=(0.018,0.015,0.035))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; wn=w.node_tree
env=wn.nodes.new('ShaderNodeTexEnvironment')
import glob
hd=glob.glob(os.path.join(os.path.dirname(bpy.__file__),'*','datafiles','studiolights','world','interior.exr'))
if hd:
    env.image=bpy.data.images.load(hd[0]); tc=wn.nodes.new('ShaderNodeTexCoord'); mp=wn.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,math.radians(200))
    wn.links.new(tc.outputs['Generated'],mp.inputs['Vector']); wn.links.new(mp.outputs['Vector'],env.inputs['Vector'])
    wn.links.new(env.outputs['Color'],wn.nodes['Background'].inputs['Color']); wn.nodes['Background'].inputs['Strength'].default_value=0.35
else:
    wn.nodes['Background'].inputs['Color'].default_value=(0.05,0.05,0.055,1)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True
# Use a GPU if Blender finds one (OptiX/CUDA/HIP/Metal/oneAPI), else stay on the CPU
pr=bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
    try: pr.compute_device_type=t
    except TypeError: continue
    pr.get_devices()
    if any(d.type==t for d in pr.devices):
        for d in pr.devices: d.use = d.type==t
        sc.cycles.device='GPU'; print('Cycles on',t,[d.name for d in pr.devices if d.use]); break
sc.cycles.max_bounces=8; sc.cycles.sample_clamp_indirect=6
sc.render.resolution_x=RESX; sc.render.resolution_y=int(RESX*ASPECT); sc.render.filepath=OUT
if CUT: sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
bpy.ops.render.render(write_still=True)
