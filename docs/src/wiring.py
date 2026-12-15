"""Wiring diagram (OLED to ESP32 DevKitC, WROOM-32U). Writes an SVG.
Usage: python3 wiring.py out.svg <page-live.png>
"""
import sys, base64
OUT=sys.argv[1]; LIVE=sys.argv[2]; PARTS=len(sys.argv)>3 and sys.argv[3]=="parts"
S=9.0                                   # px per mm
W,H=1066,720
o=[]
def a(s): o.append(s)
FONT="Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
a(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">')
a('''<defs>
<linearGradient id="shield" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e4e6e9"/><stop offset=".5" stop-color="#c3c7cc"/><stop offset="1" stop-color="#d5d8dc"/></linearGradient>
<linearGradient id="usb" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#b9bdc3"/><stop offset=".5" stop-color="#eceef0"/><stop offset="1" stop-color="#b3b7bd"/></linearGradient>
<linearGradient id="pcb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d1f24"/><stop offset="1" stop-color="#15161a"/></linearGradient>
<linearGradient id="opcb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b4a9c"/><stop offset="1" stop-color="#143b80"/></linearGradient>
<radialGradient id="gold" cx=".35" cy=".35" r=".8"><stop offset="0" stop-color="#f3d98a"/><stop offset="1" stop-color="#c79a2e"/></radialGradient>
<filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#0b1730" flood-opacity=".22"/></filter>
<filter id="wsh" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="1.6"/></filter>
</defs>''')
if not PARTS: a(f'<rect x="0" y="0" width="{W}" height="{H}" rx="18" fill="#f4f6f9"/>')
# faint dot grid
a('<pattern id="grid" width="22.86" height="22.86" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#dfe3ea"/></pattern>')
if not PARTS: a(f'<rect x="14" y="14" width="{W-28}" height="{H-28}" rx="10" fill="url(#grid)"/>')
a('<g transform="translate(-50,0)">' if not PARTS else '<g>')

# ------------------------------------------------------------- ESP32 DevKitC
BX,BY=130,120; BW,BH=27.9*S,54.4*S
XL,XR=BX+1.27*S,BX+BW-1.27*S; P0=BY+4.6*S; PITCH=2.54*S
def py(i): return P0+i*PITCH
a(f'<g filter="url(#sh)"><rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="7" fill="url(#pcb)" stroke="#000" stroke-width="1"/></g>')
a(f'<rect x="{BX+2.5}" y="{BY+2.5}" width="{BW-5}" height="{BH-5}" rx="5" fill="none" stroke="#2c2f36" stroke-width="1"/>')
# USB-C receptacle
ux,uw=BX+BW/2-4.47*S,8.94*S
a(f'<rect x="{ux}" y="{BY+BH-6.3*S}" width="{uw}" height="{7.5*S}" rx="9" fill="url(#usb)" stroke="#70757d"/>')
a(f'<rect x="{ux+6}" y="{BY+BH+1.2*S-9}" width="{uw-12}" height="5" rx="2.5" fill="#3a3d43"/>')
for dx in (10,uw-18): a(f'<rect x="{ux+dx}" y="{BY+BH-5.2*S}" width="8" height="14" rx="2" fill="#9aa0a8"/>')
if not PARTS: a(f'<text x="{BX+BW/2}" y="{BY+BH+1.2*S+20}" text-anchor="middle" font-size="12" fill="#5b6472" font-weight="600">USB-C</text>')
# buttons
for cx,lab in ((BX+7.7*S,"EN"),(BX+BW-7.7*S,"BOOT")):
    a(f'<rect x="{cx-1.4*S}" y="{BY+BH-5.6*S}" width="{2.8*S}" height="{4.2*S}" rx="3" fill="#c9cdd2" stroke="#6f747b"/>')
    a(f'<circle cx="{cx}" cy="{BY+BH-3.5*S}" r="7" fill="#1c1d20"/>')
    a(f'<text x="{cx}" y="{BY+BH-0.45*S}" text-anchor="middle" font-size="7.5" fill="#e9eaec" font-weight="600">{lab}</text>')
# module PCB with castellations
MW,MH=16.4*S,19.2*S; MX,MY=BX+BW/2-MW/2,BY+0.5*S
a(f'<rect x="{MX}" y="{MY}" width="{MW}" height="{MH}" rx="2" fill="#0c0d10" stroke="#34373e"/>')
for i in range(14):
    yy=MY+2.3*S+i*1.27*S
    a(f'<rect x="{MX+1}" y="{yy-3}" width="6" height="6" rx="1.5" fill="url(#gold)"/><rect x="{MX+MW-7}" y="{yy-3}" width="6" height="6" rx="1.5" fill="url(#gold)"/>')
for i in range(10):
    xx=MX+2.5*S+i*1.27*S
    a(f'<rect x="{xx-3}" y="{MY+MH-6}" width="6" height="7" rx="1.5" fill="url(#gold)"/>')
# RF shield
SX_,SY_,SW_,SH_=MX+1.0*S,MY+3.5*S,MW-2.0*S,MH-4.9*S
a(f'<rect x="{SX_}" y="{SY_}" width="{SW_}" height="{SH_}" rx="4" fill="url(#shield)" stroke="#8b9097" stroke-width="1.2"/>')
a(f'<rect x="{SX_+4}" y="{SY_+4}" width="{SW_-8}" height="{SH_-8}" rx="2.5" fill="none" stroke="#f3f4f6" stroke-opacity=".7"/>')
a(f'<text x="{SX_+SW_/2}" y="{SY_+46}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#6b7078" letter-spacing=".2">ESP32-WROOM-32U</text>')
a(f'<text x="{SX_+SW_/2}" y="{SY_+64}" text-anchor="middle" font-size="8" fill="#7d828a">Wi-Fi + Bluetooth Classic</text>')
a(f'<text x="{SX_+SW_/2}" y="{SY_+78}" text-anchor="middle" font-size="8.5" fill="#7d828a">external antenna</text>')
import random; random.seed(4)
for r in range(7):
    for c in range(7):
        if random.random()<.55: a(f'<rect x="{SX_+SW_-40+c*4}" y="{SY_+SH_-40+r*4}" width="4" height="4" fill="#8f949b"/>')
# U.FL socket + matching parts on the strip above the shield
UX,UY=MX+2.4*S,MY+1.75*S
a(f'<rect x="{UX-11.5}" y="{UY-11.5}" width="23" height="23" rx="3" fill="url(#gold)" stroke="#8a6a17"/>')
a(f'<circle cx="{UX}" cy="{UY}" r="8.2" fill="#e9d39a" stroke="#8a6a17"/><circle cx="{UX}" cy="{UY}" r="5.2" fill="#f7f2e4" stroke="#b9953d"/><circle cx="{UX}" cy="{UY}" r="2" fill="#c79a2e"/>')
for k,cx in enumerate((MX+5.8*S,MX+7.4*S,MX+9.0*S)):
    a(f'<rect x="{cx-5}" y="{UY-3}" width="10" height="6" rx="1" fill="{["#b08d57","#2a2b2f","#b08d57"][k]}"/>')
# CP2102 (QFN)
cx,cy=BX+BW/2,BY+26.5*S; q=2.5*S
for i in range(7):
    t=-q+7+i*(2*q-14)/6
    a(f'<rect x="{cx+t-1.5}" y="{cy-q-3}" width="3" height="4" fill="#c9cdd2"/><rect x="{cx+t-1.5}" y="{cy+q-1}" width="3" height="4" fill="#c9cdd2"/>')
    a(f'<rect x="{cx-q-3}" y="{cy+t-1.5}" width="4" height="3" fill="#c9cdd2"/><rect x="{cx+q-1}" y="{cy+t-1.5}" width="4" height="3" fill="#c9cdd2"/>')
a(f'<rect x="{cx-q}" y="{cy-q}" width="{2*q}" height="{2*q}" rx="2" fill="#26282d" stroke="#3b3e45"/><circle cx="{cx-q+6}" cy="{cy-q+6}" r="1.8" fill="#5b5f67"/>')
a(f'<text x="{cx}" y="{cy+1}" text-anchor="middle" font-size="7.5" fill="#8d929a">CP2102</text><text x="{cx}" y="{cy+10}" text-anchor="middle" font-size="6" fill="#6d7179">USB-UART</text>')
# 3.3 V regulator (SOT-223)
rx_,ry_=BX+BW/2-3.25*S,BY+33.5*S
a(f'<rect x="{rx_+1.75*S}" y="{ry_-1.6*S}" width="{3*S}" height="{1.8*S}" fill="#c9cdd2"/>')
for i in range(3): a(f'<rect x="{rx_+0.6*S+i*2.3*S}" y="{ry_+3.4*S}" width="{0.75*S}" height="{1.7*S}" fill="#c9cdd2"/>')
a(f'<rect x="{rx_}" y="{ry_}" width="{6.5*S}" height="{3.5*S}" rx="2" fill="#26282d" stroke="#3b3e45"/><text x="{rx_+3.25*S}" y="{ry_+1.75*S+3}" text-anchor="middle" font-size="7.5" fill="#8d929a">3.3 V reg.</text>')
# passives + power LED
for (mx,my,w_,h_,col) in ((6.5,22.8,1.6,0.8,"#b08d57"),(6.5,24.6,1.6,0.8,"#2a2b2f"),(21.4,22.8,1.6,0.8,"#2a2b2f"),(21.4,24.6,1.6,0.8,"#b08d57"),(6.5,29.5,1.6,0.8,"#b08d57"),(21.4,29.5,1.6,0.8,"#2a2b2f"),(8.6,41.2,0.8,1.6,"#b08d57"),(18.4,41.2,0.8,1.6,"#2a2b2f"),(10.4,41.2,0.8,1.6,"#2a2b2f")):
    a(f'<rect x="{BX+mx*S-w_*S/2}" y="{BY+my*S-h_*S/2}" width="{w_*S}" height="{h_*S}" rx="1" fill="{col}"/><rect x="{BX+mx*S-w_*S/2}" y="{BY+my*S-h_*S/2}" width="{min(w_,h_)*S*0.35 if w_>h_ else w_*S}" height="{h_*S if w_>h_ else min(w_,h_)*S*0.35}" fill="#c9cdd2"/>')
a(f'<rect x="{BX+19.6*S}" y="{BY+40.6*S}" width="{1.6*S}" height="{0.9*S}" rx="1.5" fill="#ff5a4f"/><text x="{BX+20.4*S}" y="{BY+40.6*S-4}" text-anchor="middle" font-size="6.5" fill="#cfd2d6">PWR</text>')
# pin headers
L=["3V3","EN","VP","VN","34","35","32","33","25","26","27","14","12","GND","13","D2","D3","CMD","5V"]
R=["GND","23","22","TX","RX","21","GND","19","18","5","17","16","4","0","2","15","D1","D0","CLK"]
C={"GND":"#22252b","VCC":"#e5383b","SCL":"#f4a100","SDA":"#1c7ed6"}
hl={("L",0):C["VCC"],("R",0):C["GND"],("R",2):C["SCL"],("R",5):C["SDA"]}
for side,x,labs in (("L",XL,L),("R",XR,R)):
    a(f'<rect x="{x-1.27*S}" y="{py(0)-1.27*S}" width="{2.54*S}" height="{18*PITCH+2.54*S}" rx="3" fill="#0a0a0c" stroke="#2b2e35"/>')
    for i,lab in enumerate(labs):
        y=py(i); h=hl.get((side,i))
        if h and not PARTS: a(f'<circle cx="{x}" cy="{y}" r="11" fill="none" stroke="{h if h!=C["GND"] else "#9aa3b2"}" stroke-width="2.5"/>')
        a(f'<circle cx="{x}" cy="{y}" r="6.6" fill="url(#gold)" stroke="#7d5f12" stroke-width=".8"/><rect x="{x-2.6}" y="{y-2.6}" width="5.2" height="5.2" fill="#f6e7b4" stroke="#a58024" stroke-width=".6"/>')
        tx=x+14 if side=="L" else x-14; anc="start" if side=="L" else "end"
        a(f'<text x="{tx}" y="{y+3.4}" text-anchor="{anc}" font-size="10" font-weight="{800 if h else 500}" fill="{"#ffffff" if h else "#c5c9d0"}">{lab}</text>')
if not PARTS: a(f'<text x="{BX+BW/2}" y="{BY+BH+62}" text-anchor="middle" font-size="14" font-weight="700" fill="#1e2a3d">ESP32 DevKitC, WROOM-32U</text>')
if not PARTS: a(f'<text x="{BX+BW/2}" y="{BY+BH+81}" text-anchor="middle" font-size="12" fill="#5b6472">component side, 2 x 19 pins</text>')

# ------------------------------------------------------------- OLED module
OW,OHt=27.3*S,27.8*S; OX,OY=830,392; ocx,ocy=OX+OW/2,OY+OHt/2
a(f'<g filter="url(#sh)"><rect x="{OX}" y="{OY}" width="{OW}" height="{OHt}" rx="6" fill="url(#opcb)" stroke="#0c2857"/></g>')
for dx in (-11.9,11.9):
    for dy in (-11.65,11.65):
        a(f'<circle cx="{ocx+dx*S}" cy="{ocy+dy*S}" r="{1.75*S}" fill="#d8dbe0" stroke="#8b9097"/><circle cx="{ocx+dx*S}" cy="{ocy+dy*S}" r="{1.05*S}" fill="#f4f6f9"/>')
gx,gy,gw,gh=ocx-13.35*S,ocy-9.63*S,26.7*S,19.26*S
a(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" rx="3" fill="#07080a" stroke="#2a2d33"/>')
a(f'<rect x="{gx+3}" y="{gy+3}" width="{gw-6}" height="{gh*0.42}" rx="2" fill="#ffffff" opacity=".04"/>')
aw,ah=21.74*S,10.87*S
img=base64.b64encode(open(LIVE,'rb').read()).decode()
a(f'<image x="{ocx-aw/2}" y="{ocy-ah/2-1.2*S}" width="{aw}" height="{ah}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{img}"/>')
a(f'<rect x="{ocx-5.5*S}" y="{gy+gh-1}" width="{11*S}" height="{3.2*S}" rx="2" fill="#b0641c"/>')
for k in range(9): a(f'<rect x="{ocx-4.6*S+k*1.08*S}" y="{gy+gh+4}" width="3" height="{3.2*S-10}" fill="#d08a3a" opacity=".7"/>')
names=["GND","VCC","SCL","SDA"]; OPX={}
a(f'<rect x="{ocx-5.08*S}" y="{OY+1.5*S-1.27*S}" width="{10.16*S}" height="{2.54*S}" rx="3" fill="#0a0a0c"/>')
for i,nm in enumerate(names):
    x=ocx-3.81*S+i*PITCH; y=OY+1.5*S; OPX[nm]=(x,y)
    if not PARTS: a(f'<circle cx="{x}" cy="{y}" r="11" fill="none" stroke="{C[nm] if nm!="GND" else "#9aa3b2"}" stroke-width="2.5"/>')
    a(f'<circle cx="{x}" cy="{y}" r="6.6" fill="url(#gold)" stroke="#7d5f12" stroke-width=".8"/><rect x="{x-2.6}" y="{y-2.6}" width="5.2" height="5.2" fill="#f6e7b4" stroke="#a58024" stroke-width=".6"/>')
    a(f'<text transform="translate({x},{y+16}) rotate(90)" dominant-baseline="central" font-size="9" font-weight="700" fill="#ffffff">{nm}</text>')
if not PARTS: a(f'<text x="{ocx}" y="{OY+OHt+30}" text-anchor="middle" font-size="14" font-weight="700" fill="#1e2a3d">0.96" OLED, SSD1306, I2C</text>')
if not PARTS: a(f'<text x="{ocx}" y="{OY+OHt+49}" text-anchor="middle" font-size="12" fill="#5b6472">display side, 128 x 64 pixels</text>')

if not PARTS:
    # ------------------------------------------------------------- wires
    def path(pts,r=26):
        d=f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        for i in range(1,len(pts)-1):
            (x0,y0),(x1,y1),(x2,y2)=pts[i-1],pts[i],pts[i+1]
            def toward(ax,ay,bx,by,rr):
                L_=((bx-ax)**2+(by-ay)**2)**.5; return ax+(bx-ax)*rr/L_,ay+(by-ay)*rr/L_
            sx,sy=toward(x1,y1,x0,y0,r); ex,ey=toward(x1,y1,x2,y2,r)
            d+=f" L{sx:.1f},{sy:.1f} Q{x1:.1f},{y1:.1f} {ex:.1f},{ey:.1f}"
        d+=f" L{pts[-1][0]:.1f},{pts[-1][1]:.1f}"; return d
    def wire(pts,col,light):
        d=path(pts)
        a(f'<path d="{d}" fill="none" stroke="#0b1730" stroke-opacity=".16" stroke-width="11" stroke-linecap="round" transform="translate(0,1.6)" filter="url(#wsh)"/>')
        a(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="7.5" stroke-linecap="round"/>')
        a(f'<path d="{d}" fill="none" stroke="{light}" stroke-width="2" stroke-linecap="round" transform="translate(-1.2,-1.6)" stroke-opacity=".75"/>')
        for (x,y) in (pts[0],pts[-1]): a(f'<circle cx="{x}" cy="{y}" r="6" fill="{col}" stroke="#ffffff" stroke-width="1.6"/>')
    def pill(x,y,txt,col,fg="#fff"):
        w_=len(txt)*6.6+20
        a(f'<rect x="{x-w_/2}" y="{y-11}" width="{w_}" height="22" rx="11" fill="{col}" stroke="#f4f6f9" stroke-width="3"/><text x="{x}" y="{y+4}" text-anchor="middle" font-size="11" font-weight="700" fill="{fg}">{txt}</text>')
    order=[("SDA",("R",5),"#8cc4ff"),("SCL",("R",2),"#ffe19a"),("GND",("R",0),"#7b818c"),("VCC",("L",0),"#ffb0b1")]
    for nm,(side,i),light in order:
        ox_,oy_=OPX[nm]
        if side=="R": pts=[(XR,py(i)),(ox_,py(i)),(ox_,oy_)]
        else: pts=[(XL,py(i)),(BX-52,py(i)),(BX-52,54),(ox_,54),(ox_,oy_)]
        wire(pts,C[nm],light)
    pill(560,py(0),"GND","#22252b"); pill(600,py(2),"GPIO22  ·  SCL",C["SCL"],"#3b2a00"); pill(640,py(5),"GPIO21  ·  SDA",C["SDA"]); pill(640,54,"3V3  ·  VCC",C["VCC"])
    # antenna socket call-out
    a(f'<path d="M{UX},{UY-13} L{UX},{92} L{UX+16},{92}" fill="none" stroke="#5b6472" stroke-width="1.4"/><circle cx="{UX}" cy="{UY-13}" r="2.4" fill="#5b6472"/>')
    a(f'<text x="{UX+22}" y="{96}" font-size="12" font-weight="600" fill="#1e2a3d">U.FL / IPEX antenna socket <tspan font-weight="400" fill="#5b6472">(the pigtail to the SMA antenna clicks on here)</tspan></text>')

    # ------------------------------------------------------------- legend
    LX,LY=452,430; rows=[("GND","GND","GND","right row, 1st pin"),("VCC","VCC","3V3","left row, 1st pin"),("SCL","SCL","GPIO22","right row, 3rd pin"),("SDA","SDA","GPIO21","right row, 6th pin")]
    a(f'<g filter="url(#sh)"><rect x="{LX}" y="{LY}" width="340" height="170" rx="14" fill="#ffffff" stroke="#e1e5ec"/></g>')
    a(f'<text x="{LX+54}" y="{LY+32}" font-size="10.5" font-weight="700" fill="#8791a1" letter-spacing=".8">OLED</text><text x="{LX+132}" y="{LY+32}" font-size="10.5" font-weight="700" fill="#8791a1" letter-spacing=".8">ESP32</text><text x="{LX+204}" y="{LY+32}" font-size="10.5" font-weight="700" fill="#8791a1" letter-spacing=".8">WHERE</text>')
    for k,(nm,op,ep,wh) in enumerate(rows):
        y=LY+60+k*30
        a(f'<line x1="{LX+20}" y1="{y-18}" x2="{LX+320}" y2="{y-18}" stroke="#eef1f5"/>')
        a(f'<rect x="{LX+20}" y="{y-9}" width="22" height="10" rx="5" fill="{C[nm]}"/>')
        a(f'<text x="{LX+54}" y="{y}" font-size="13" font-weight="700" fill="#1e2a3d">{op}</text><text x="{LX+104}" y="{y}" font-size="13" fill="#8791a1">→</text><text x="{LX+132}" y="{y}" font-size="13" font-weight="700" fill="#1e2a3d">{ep}</text><text x="{LX+204}" y="{y}" font-size="11.5" fill="#5b6472">{wh}</text>')
a('</g></svg>')
open(OUT,'w').write("\n".join(o)); print("ok")
