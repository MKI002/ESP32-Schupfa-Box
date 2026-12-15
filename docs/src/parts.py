"""Illustrations for the parts list. Usage: python3 parts.py <wiring_parts.svg> <outdir>  (writes one SVG per part)"""
import sys, re, math
src=open(sys.argv[1]).read(); OUT=sys.argv[2]
inner=src[src.index('<defs>'):src.rindex('</svg>')]
W,H=300,210
HEAD=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Inter, sans-serif">'
BG=f'<rect width="{W}" height="{H}" rx="16" fill="#f4f6f9"/>'
GD='<defs><linearGradient id="g_gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3d98a"/><stop offset=".5" stop-color="#d9b24a"/><stop offset="1" stop-color="#a87f22"/></linearGradient><linearGradient id="g_blk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a4e57"/><stop offset=".45" stop-color="#24262b"/><stop offset="1" stop-color="#121316"/></linearGradient><linearGradient id="g_stl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1f2f4"/><stop offset=".5" stop-color="#b9bdc3"/><stop offset="1" stop-color="#8d9299"/></linearGradient><filter id="ps" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="4" stdDeviation="5" flood-color="#0b1730" flood-opacity=".2"/></filter></defs>'
def save(name,body): open(f"{OUT}/{name}.svg","w").write(HEAD+BG+GD+body+"</svg>")
# ESP32 board lying on its side + OLED: reuse the wiring drawing
save("esp32",f'<g transform="translate(22,170) rotate(-90) scale(0.52)"><g transform="translate(-120,-105)">{inner}</g></g>'.replace("<image","<image display=\"none\""))
save("oled",f'<g transform="translate(64,18) scale(0.70)"><g transform="translate(-830,-392)">{inner}</g></g>')
# antenna + pigtail
b='<g filter="url(#ps)">'
b+='<path d="M52 150 C90 196 150 120 196 164" fill="none" stroke="#16171a" stroke-width="4" stroke-linecap="round"/>'
b+='<rect x="188" y="155" width="16" height="16" rx="3" fill="url(#g_gold)" stroke="#8a6a17"/><circle cx="196" cy="163" r="4.5" fill="#f7f2e4" stroke="#b9953d"/>'
b+='<g transform="translate(22,150)"><rect x="0" y="-9" width="6" height="18" fill="url(#g_gold)"/><polygon points="6,-12 16,-12 16,12 6,12" fill="url(#g_gold)" stroke="#8a6a17"/><rect x="16" y="-7" width="26" height="14" fill="url(#g_gold)" stroke="#8a6a17"/>'+"".join(f'<path d="M{18+i*3} -7 V7" stroke="#8a6a17" stroke-width=".8"/>' for i in range(8))+'</g>'
b+='<g transform="translate(26,58)"><rect x="0" y="-10" width="28" height="20" rx="2" fill="url(#g_gold)" stroke="#8a6a17"/>'+"".join(f'<path d="M{3+i*3.2} -10 V10" stroke="#8a6a17" stroke-width=".9"/>' for i in range(8))
b+='<rect x="28" y="-11" width="24" height="22" rx="3" fill="url(#g_blk)"/><path d="M50 -6 H66 a6 6 0 0 1 0 12 H50 Z" fill="#1b1c20"/><circle cx="64" cy="0" r="3" fill="#b9bdc3"/>'
b+='<path d="M60 -11 H118 L123 -9.5 H240 a8 8 0 0 1 0 17 L123 9.5 L118 11 H60 a11 11 0 0 1 0 -22 Z" fill="url(#g_blk)"/><circle cx="64" cy="0" r="3" fill="#b9bdc3"/></g></g>'
save("antenna",b)
# jumper wires
b='<g filter="url(#ps)">'
for i,c in enumerate(("#22252b","#e5383b","#f4a100","#1c7ed6")):
    y=52+i*36
    b+=f'<path d="M62 {y} C120 {y-34} 180 {y+34} 238 {y}" fill="none" stroke="{c}" stroke-width="6" stroke-linecap="round"/><path d="M62 {y-1.6} C120 {y-35.6} 180 {y+32.4} 238 {y-1.6}" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="1.6"/>'
    for x in (26,238): b+=f'<rect x="{x}" y="{y-8}" width="38" height="16" rx="2.5" fill="url(#g_blk)"/><rect x="{x+(2 if x<100 else 30)}" y="{y-4}" width="6" height="8" rx="1" fill="#0a0a0c"/>'
save("jumpers",b+'</g>')
# countersunk screw + nut
def screw(scale,n):
    b='<g filter="url(#ps)">'
    for k in range(n):
        ox=60+k*(180/max(n-1,1)) if n>1 else 150
        b+=f'<g transform="translate({ox},40) scale({scale})"><polygon points="-20,0 20,0 9,16 -9,16" fill="url(#g_blk)" transform="rotate(0)"/><rect x="-9" y="16" width="18" height="74" fill="#2b2d33"/>'+"".join(f'<path d="M-9 {22+i*6} L9 {26+i*6}" stroke="#5a5e67" stroke-width="2"/>' for i in range(11))+'<path d="M-9 90 L0 96 L9 90 Z" fill="#2b2d33"/></g>'
    b+=f'<g transform="translate(150,172) scale({scale})">'+"".join(f'<g transform="translate({dx},0)"><polygon points="-17,0 -8.5,-14.7 8.5,-14.7 17,0 8.5,14.7 -8.5,14.7" fill="url(#g_stl)" stroke="#6f747b"/><circle r="8" fill="#f4f6f9" stroke="#6f747b"/></g>' for dx in (-60,-20,20,60))+'</g></g>'
    return b
save("screws-m3",screw(1.0,4)); save("screws-m2",screw(0.68,4))
# USB-C cable + power supply
b='<g filter="url(#ps)"><rect x="26" y="52" width="92" height="106" rx="14" fill="#ffffff" stroke="#cfd5de"/><rect x="48" y="150" width="48" height="12" rx="3" fill="#dfe3ea"/><text x="72" y="112" text-anchor="middle" font-size="19" font-weight="700" fill="#9aa3b2">5 V</text>'
b+='<path d="M72 162 C72 214 160 196 170 150 C178 112 224 150 232 96" fill="none" stroke="#24262b" stroke-width="7" stroke-linecap="round"/>'
b+='<g transform="translate(232,74) rotate(8)"><rect x="-13" y="-8" width="26" height="40" rx="6" fill="url(#g_blk)"/><rect x="-10" y="-26" width="20" height="20" rx="5" fill="url(#g_stl)" stroke="#70757d"/><rect x="-6" y="-23" width="12" height="4" rx="2" fill="#3a3d43"/></g></g>'
save("usb",b)
# filament spool
b='<g filter="url(#ps)"><ellipse cx="150" cy="105" rx="86" ry="86" fill="#1d2026"/><ellipse cx="150" cy="105" rx="74" ry="74" fill="#143b80"/>'
for r in range(40,74,4): b+=f'<ellipse cx="150" cy="105" rx="{r}" ry="{r}" fill="none" stroke="#1b4a9c" stroke-width="1.2"/>'
b+='<ellipse cx="150" cy="105" rx="36" ry="36" fill="#1d2026"/><ellipse cx="150" cy="105" rx="14" ry="14" fill="#f4f6f9"/>'
for k in range(6):
    t=math.radians(60*k+15); b+=f'<circle cx="{150+25*math.cos(t):.1f}" cy="{105+25*math.sin(t):.1f}" r="5" fill="#f4f6f9" opacity=".9"/>'
b+='<path d="M222 122 C262 138 262 176 280 190" fill="none" stroke="#1b4a9c" stroke-width="4" stroke-linecap="round"/></g>'
save("pla",b)
# wood screws + wall plugs
b='<g filter="url(#ps)">'
for ox in (86,214):
    b+=f'<g transform="translate({ox},24)"><polygon points="-15,0 15,0 6,12 -6,12" fill="url(#g_gold)" stroke="#8a6a17"/><path d="M-6 12 L6 12 L4 96 L0 112 L-4 96 Z" fill="url(#g_gold)" stroke="#8a6a17"/>'+"".join(f'<path d="M-6 {34+i*8} L6 {40+i*8}" stroke="#8a6a17" stroke-width="2"/>' for i in range(8))+'</g>'
    b+=f'<g transform="translate({ox+44},70)"><rect x="-11" y="0" width="22" height="8" rx="2" fill="#9aa3b2"/><path d="M-9 8 H9 L7 104 a7 7 0 0 1 -14 0 Z" fill="#b6bcc8" stroke="#8791a1"/>'+"".join(f'<path d="M-8 {26+i*12} L-12 {30+i*12} L-8 {34+i*12} M8 {26+i*12} L12 {30+i*12} L8 {34+i*12}" fill="#b6bcc8" stroke="#8791a1"/>' for i in range(5))+'<path d="M0 44 V104" stroke="#8791a1"/></g>'
save("wall-screws",b+'</g>')
print("ok")
