"""README banner, or the GitHub social preview with a third argument "social" (1280 x 640).
Usage: python3 banner.py <cutout.png> out.svg [social]   (cutout = render with transparent background)"""
import sys, base64, io, math
from PIL import Image
cut=Image.open(sys.argv[1]).convert("RGBA")
bb=cut.getbbox(); cut=cut.crop(bb)
SOCIAL=len(sys.argv)>3 and sys.argv[3]=="social"
Hc=556 if SOCIAL else 640; cut=cut.resize((round(cut.width*Hc/cut.height),Hc),Image.LANCZOS)
buf=io.BytesIO(); cut.save(buf,"PNG",optimize=True); b64=base64.b64encode(buf.getvalue()).decode()
W,H=(1280,640) if SOCIAL else (1600,500)
RX=0 if SOCIAL else 28; TY=70 if SOCIAL else 0   # corner radius, vertical text offset
FONT="Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
o=[]; a=o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">')
a('''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f1d3d"/><stop offset=".55" stop-color="#0a1226"/><stop offset="1" stop-color="#070b16"/></linearGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#3b82f6" stop-opacity=".42"/><stop offset=".6" stop-color="#1d4ed8" stop-opacity=".12"/><stop offset="1" stop-color="#1d4ed8" stop-opacity="0"/></radialGradient>
<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".55" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>
<mask id="m"><rect width="1600" height="640" fill="url(#fade)"/></mask>
<pattern id="hex" width="56" height="97" patternUnits="userSpaceOnUse" patternTransform="translate(10 -6)"><path d="M28 0 L56 16.17 V48.5 L28 64.67 L0 48.5 V16.17 Z M28 64.67 V97 M0 48.5 V16.17 M56 48.5 V16.17" fill="none" stroke="#2a4172" stroke-width="1.3"/></pattern>
<clipPath id="r"><rect width="@W" height="@H" rx="@R"/></clipPath>
<filter id="ds" x="-30%" y="-10%" width="160%" height="130%"><feDropShadow dx="0" dy="18" stdDeviation="22" flood-color="#000" flood-opacity=".55"/></filter>
</defs>'''.replace('@W',str(W)).replace('@H',str(H)).replace('@R',str(RX)))
a('<g clip-path="url(#r)">')
a(f'<rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#hex)" mask="url(#m)" opacity=".8"/>')
ix=W-(110 if SOCIAL else 150)-cut.width
a(f'<ellipse cx="{ix+cut.width/2-20}" cy="{H/2+40}" rx="430" ry="340" fill="url(#glow)"/>')
a(f'<image x="{ix}" y="{(H-Hc)/2 if SOCIAL else H-Hc-12}" width="{cut.width}" height="{Hc}" xlink:href="data:image/png;base64,{b64}" filter="url(#ds)"/>')
if not SOCIAL: a(f'<rect width="{W}" height="{H}" fill="none" stroke="#22314f" stroke-width="2" rx="28"/>')
x0=84 if SOCIAL else 92
a(f'<g fill="#7fb0ff"><rect x="{x0}" y="{112+TY}" width="34" height="3" rx="1.5"/></g><text x="{x0+48}" y="{119+TY}" font-size="17" font-weight="700" fill="#7fb0ff" letter-spacing="3.2">ESP32  ·  ESPHOME  ·  SMA BLUETOOTH</text>')
a(f'<text x="{x0-5}" y="{232+TY}" font-family="\'Inter Display\', {FONT}" font-size="112" font-weight="800" fill="#ffffff" letter-spacing="-3.5">Schupfa Box</text>')
a(f'<text x="{x0}" y="{292+TY}" font-size="29" font-weight="500" fill="#c9d5ea">Puts an old Bluetooth-only SMA solar inverter</text>')
a(f'<text x="{x0}" y="{331+TY}" font-size="29" font-weight="500" fill="#c9d5ea">into Home Assistant and PVOutput.</text>')
chips=["Bluetooth in","Wi-Fi out","Animated OLED","3D-printed case"]; cxp=x0
for c in chips:
    w_=len(c)*9.6+46
    a(f'<rect x="{cxp}" y="{376+TY}" width="{w_}" height="40" rx="20" fill="#13213f" stroke="#2b4273" stroke-width="1.5"/><circle cx="{cxp+19}" cy="{396+TY}" r="4" fill="#60a5fa"/><text x="{cxp+32}" y="{402+TY}" font-size="17" font-weight="600" fill="#dbe6f7">{c}</text>')
    cxp+=w_+12
a('</g></svg>')
open(sys.argv[2],'w',encoding='utf-8').write("\n".join(o)); print("ok")
