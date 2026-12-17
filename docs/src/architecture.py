"""Architecture diagram (animated SVG). Usage: python3 architecture.py out.svg"""
import sys, math
W,H=1200,430
FONT="-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
o=[]; a=o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}" role="img" aria-label="PV modules feed an SMA inverter. The Schupfa Box reads the inverter over Bluetooth and sends the data over Wi-Fi to Home Assistant and PVOutput.org.">')
a('''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d1730"/><stop offset="1" stop-color="#080d1a"/></linearGradient>
<linearGradient id="card" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#15213b"/><stop offset="1" stop-color="#101a30"/></linearGradient>
<linearGradient id="box" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b4a9c"/><stop offset="1" stop-color="#12336f"/></linearGradient>
<pattern id="hex" width="28" height="48.5" patternUnits="userSpaceOnUse" patternTransform="translate(6 4)"><path d="M14 0 L28 8.08 V24.25 L14 32.3 L0 24.25 V8.08 Z M14 32.3 V48.5 M0 24.25 V8.08 M28 24.25 V8.08" fill="none" stroke="#1a2947" stroke-width="1"/></pattern>
<style>
.t{font-weight:700;font-size:20px;fill:#eef3fb}
.s{font-size:14.5px;fill:#9aa7c0}
.l{font-size:14.5px;font-weight:600;fill:#b9c5db;letter-spacing:.3px}
.flow{fill:none;stroke-width:2.5;stroke-linecap:round;stroke-dasharray:2 10;animation:dash 1.1s linear infinite}
.rail{fill:none;stroke-width:2.5;stroke-linecap:round;opacity:.22}
.wave{fill:none;stroke:#60a5fa;stroke-width:2;stroke-linecap:round;animation:pulse 1.8s ease-in-out infinite}
.w2{animation-delay:.25s}.w3{animation-delay:.5s}
.px{animation:blink 2.4s steps(1) infinite}
@keyframes dash{to{stroke-dashoffset:-24}}
@keyframes pulse{0%,100%{opacity:.15}40%{opacity:1}}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.55}}
</style></defs>''')
a(f'<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/><rect width="{W}" height="{H}" rx="18" fill="url(#hex)" opacity=".55"/>')
def card(x,y,w,h,hi=False):
    st='stroke="#3b82f6" stroke-width="1.6"' if hi else 'stroke="#22314f" stroke-width="1.2"'
    if hi: a(f'<rect x="{x-6}" y="{y-6}" width="{w+12}" height="{h+12}" rx="20" fill="#3b82f6" opacity=".10"/>')
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="url(#card)" {st}/>')
def label(cx,y,t,s1,s2=None):
    a(f'<text class="t" x="{cx}" y="{y}" text-anchor="middle">{t}</text><text class="s" x="{cx}" y="{y+23}" text-anchor="middle">{s1}</text>')
    if s2: a(f'<text class="s" x="{cx}" y="{y+42}" text-anchor="middle">{s2}</text>')
MY=215
# ---- PV array
card(34,110,170,210); cx=119
a(f'<g transform="translate({cx-44},{138})" fill="none" stroke="#f4b740" stroke-width="2" stroke-linejoin="round"><path d="M14 20 H88 L78 66 H0 Z" fill="#1a2c52"/><path d="M38.7 20 L26 66 M63.3 20 L52 66 M9.3 35.3 H84.7 M4.7 50.7 H81.3"/><circle cx="20" cy="4" r="6" fill="#f4b740" stroke="none"/><path d="M20 -8 V-5 M8 4 H11 M29 4 H32 M11.5 -4.5 L13.6 -2.4 M28.5 -4.5 L26.4 -2.4" stroke-linecap="round"/><path d="M40 66 V80 M30 80 H50" stroke="#7384a6"/></g>')
label(cx,262,"PV modules","on the roof")
# ---- inverter
card(264,110,190,210); cx=359
a(f'<g transform="translate({cx-30},{132})"><rect x="0" y="0" width="60" height="84" rx="7" fill="#1a2c52" stroke="#c8d3e6" stroke-width="2"/><rect x="11" y="12" width="38" height="20" rx="3" fill="#0a1020" stroke="#7384a6"/><path d="M16 26 L24 20 L30 23 L43 16" fill="none" stroke="#f4b740" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="18" cy="45" r="3" fill="#3ddc84"/><path d="M14 60 H46 M14 67 H46 M14 74 H46" stroke="#7384a6" stroke-width="2" stroke-linecap="round"/></g>')
label(cx,262,"SMA inverter","Sunny Boy / Tripower,","Bluetooth only")
# ---- box
# Home Assistant mark: path from Simple Icons (CC0), 24 x 24 units
HA_PATH="M22.939 10.627 13.061.749a1.505 1.505 0 0 0-2.121 0l-9.879 9.878C.478 11.21 0 12.363 0 13.187v9c0 .826.675 1.5 1.5 1.5h9.227l-4.063-4.062a2.034 2.034 0 0 1-.664.113c-1.13 0-2.05-.92-2.05-2.05s.92-2.05 2.05-2.05 2.05.92 2.05 2.05c0 .233-.041.456-.113.665l3.163 3.163V9.928a2.05 2.05 0 0 1-1.15-1.84c0-1.13.92-2.05 2.05-2.05s2.05.92 2.05 2.05a2.05 2.05 0 0 1-1.15 1.84v8.127l3.146-3.146A2.051 2.051 0 0 1 18 12.239c1.13 0 2.05.92 2.05 2.05s-.92 2.05-2.05 2.05c-.25 0-.488-.047-.709-.13L12.9 20.602v3.088h9.6c.825 0 1.5-.675 1.5-1.5v-9c0-.825-.477-1.977-1.061-2.561z"
card(606,74,228,282,hi=True); cx=720
bx,by=cx-24,96
a(f'<g><rect x="{bx}" y="{by}" width="48" height="126" rx="6" fill="url(#box)" stroke="#6ea8ff" stroke-width="1.5"/>')
for (sx,sy) in ((7.1,7.1),(40.9,7.1),(7.1,119.6),(40.9,119.6)): a(f'<circle cx="{bx+sx}" cy="{by+sy}" r="2.6" fill="#0a1020"/>')   # M3, 5.3 mm from the edges
a(f'<rect x="{bx+8}" y="{by+24}" width="32" height="18" rx="2" fill="#03060c" stroke="#0a1020"/><g class="px" fill="#fff"><circle cx="{bx+14}" cy="{by+31}" r="2.6"/><rect x="{bx+20}" y="{by+28}" width="16" height="3.4"/><rect x="{bx+20}" y="{by+34}" width="11" height="2"/><rect x="{bx+11}" y="{by+38}" width="26" height="1.6"/></g>')
for (ox,oz) in ((-11.1,9.2),(11.1,9.2),(-11.1,-13.2),(11.1,-13.2)): a(f'<circle cx="{bx+24+ox*48/36:.1f}" cy="{by+33-oz*48/36:.1f}" r="2" fill="#0a1020"/>')   # M2 screws of the OLED, from the window centre
r=3.85                                  # case scale: 48 px = 36 mm; five rows of the honeycomb vent
for j in range(5):
    n=3 if j%2==0 else 4
    for i in range(n):
        hx=bx+24+(i-(n-1)/2)*8.27; hy=by+81.5+j*7.16
        pts=" ".join(f"{hx+r*math.cos(math.radians(90+60*k)):.1f},{hy+r*math.sin(math.radians(90+60*k)):.1f}" for k in range(6))
        a(f'<polygon points="{pts}" fill="#060b16"/>')
# Home Assistant logo engraved between display and vent (16 mm wide on the case)
a(f'<g transform="translate({bx+24-10.5:.2f},{by+61-10.3:.2f}) scale(0.875)"><path d="{HA_PATH}" fill="#0c2250" stroke="#0a1a3d" stroke-width=".6"/></g>')
a(f'<rect x="{bx+48}" y="{by+96}" width="12" height="7" rx="1.5" fill="#d9b24a"/><path d="M{bx+66} {by+101} V{by-8}" stroke="#0b0f18" stroke-width="9" stroke-linecap="round"/><path d="M{bx+66} {by+101} V{by-8}" stroke="#2a3246" stroke-width="7" stroke-linecap="round"/><rect x="{bx+58}" y="{by+94}" width="12" height="11" rx="3" fill="#2a3246"/></g>')
label(cx,262,"Schupfa Box","ESP32 + OLED + ESPHome","sits next to the inverter")
a(f'<rect x="{cx-72}" y="{316}" width="144" height="26" rx="13" fill="#0a1020" stroke="#22314f"/><text x="{cx}" y="{333}" text-anchor="middle" font-size="13" font-weight="600" fill="#9db4dc">5 V over USB-C</text>')
# ---- Home Assistant
card(966,40,206,164); cx=1069
a(f'<g transform="translate({cx-29},{58}) scale(2.4167)"><path d="{HA_PATH}" fill="#18bcf2"/></g>')
label(cx,150,"Home Assistant","native ESPHome API")
# ---- PVOutput
card(966,226,206,164); cx=1069
a(f'<g transform="translate({cx-30},{250})"><rect x="0" y="0" width="60" height="52" rx="6" fill="#12284a" stroke="#f4b740" stroke-width="2"/><path d="M8 44 C16 44 18 16 30 16 C42 16 44 44 52 44" fill="#f4b740" fill-opacity=".25" stroke="#f4b740" stroke-width="2.2" stroke-linecap="round"/><path d="M8 44 H52" stroke="#7384a6" stroke-width="1.5"/></g>')
label(cx,332,"PVOutput.org","upload every 5 min,","even if HA is down")
# ---- links
def link(d,col,cls="flow"):
    a(f'<path class="rail" d="{d}" stroke="{col}"/><path class="{cls}" d="{d}" stroke="{col}"/>')
link(f"M204 {MY} H264","#f4b740")
a(f'<text class="l" x="234" y="{MY-12}" text-anchor="middle">DC</text>')
link(f"M454 {MY} H606","#60a5fa")
mx=530
a(f'<g transform="translate({mx-7},{MY-58})" fill="none" stroke="#60a5fa" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M0 7 L14 19 L7 26 V0 L14 7 L0 19"/></g>')
a(f'<path class="wave" d="M{mx+16} {MY-51} a8 8 0 0 1 0 12"/><path class="wave w2" d="M{mx+22} {MY-56} a14 14 0 0 1 0 22"/>')
a(f'<path class="wave" d="M{mx-16} {MY-51} a8 8 0 0 0 0 12"/><path class="wave w2" d="M{mx-22} {MY-56} a14 14 0 0 0 0 22"/>')
a(f'<text class="l" x="{mx}" y="{MY-12}" text-anchor="middle">SMA Bluetooth</text><text class="s" x="{mx}" y="{MY+26}" text-anchor="middle">power, energy,</text><text class="s" x="{mx}" y="{MY+45}" text-anchor="middle">phases, strings</text>')
link(f"M834 {MY-18} C900 {MY-18} 900 122 966 122","#5cc8f5")
link(f"M834 {MY+18} C900 {MY+18} 900 308 966 308","#f4b740")
wx,wy=900,MY-10   # icon + label centred in the gap between the two links
a(f'<g fill="none" stroke="#b9c5db" stroke-width="2" stroke-linecap="round"><path class="wave" style="stroke:#b9c5db" d="M{wx-12} {wy-6} a17 17 0 0 1 24 0"/><path class="wave w2" style="stroke:#b9c5db" d="M{wx-7} {wy-1} a10 10 0 0 1 14 0"/></g><circle cx="{wx}" cy="{wy+4}" r="2.2" fill="#b9c5db"/>')
a(f'<text class="l" x="{wx}" y="{wy+26}" text-anchor="middle">Wi-Fi</text>')
a('</svg>')
open(sys.argv[1],'w').write("\n".join(o)); print("ok")
