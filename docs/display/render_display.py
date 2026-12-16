"""Render the Schupfa Box OLED pages to PNG/GIF, pixel for pixel.

Fonts and icons are read from the C++ that ESPHome generates when compiling
firmware/schupfa-box.yaml, and the drawing primitives are ports of ESPHome's
display.cpp / font.cpp, so the output matches the real 128x64 panel.
The page logic below mirrors the display lambda in schupfa-box.yaml; keep both
in sync when you change one.

Usage:  python docs/display/render_display.py <path/to/.esphome/build/schupfa-box/src/main.cpp> <out_dir>
Needs:  pip install pillow
"""
import math, re, sys
from pathlib import Path
from PIL import Image

W, H = 128, 64


def parse_main(path):
    src = Path(path).read_text(encoding="utf-8")
    arrays = {m[1]: bytes(int(b, 16) for b in re.findall(r"0x([0-9A-Fa-f]{2})", m[2]))
              for m in re.finditer(r"uint8_t (uint8_t_id(?:_\d+)?)\[\] PROGMEM = \{(.*?)\};", src, re.S)}
    fonts = {}
    for m in re.finditer(r"font::Glyph (\w+)\[\] PROGMEM = \{(.*?)\};\s*new\((\w+)\) font::Font\(\w+, \d+, (-?\d+), (-?\d+)", src, re.S):
        glyphs = {}
        for g in re.finditer(r"\{(\d+), \((\w+) \+ (\d+)\), (-?\d+), (-?\d+), (-?\d+), (\d+), (\d+)\}", m[2]):
            cp, arr, off, adv, ox, oy, w, h = g.groups()
            glyphs[int(cp)] = (arrays[arr], int(off), int(adv), int(ox), int(oy), int(w), int(h))
        fonts[m[3]] = {"g": glyphs, "baseline": int(m[4]), "height": int(m[5])}
    images = {}
    for m in re.finditer(r"new\((\w+)\) image::Image\((\w+), (\d+), (\d+), image::IMAGE_TYPE_BINARY", src):
        images[m[1]] = (arrays[m[2]], int(m[3]), int(m[4]))
    return fonts, images


class Display:
    def __init__(self, fonts, images):
        self.px = bytearray(W * H)
        self.fonts, self.images = fonts, images

    def pixel(self, x, y, c=1):
        x, y = int(x), int(y)
        if 0 <= x < W and 0 <= y < H:
            self.px[y * W + x] = c

    def hline(self, x, y, w, c=1):
        for i in range(x, x + w): self.pixel(i, y, c)

    def vline(self, x, y, h, c=1):
        for i in range(y, y + h): self.pixel(x, i, c)

    def rect(self, x, y, w, h, c=1):
        self.hline(x, y, w, c); self.hline(x, y + h - 1, w, c); self.vline(x, y, h, c); self.vline(x + w - 1, y, h, c)

    def frect(self, x, y, w, h, c=1):
        for i in range(y, y + h): self.hline(x, i, w, c)

    def line(self, x1, y1, x2, y2, c=1):
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)  # C float->int truncation
        dx, sx = abs(x2 - x1), 1 if x1 < x2 else -1
        dy, sy = -abs(y2 - y1), 1 if y1 < y2 else -1
        err = dx + dy
        while True:
            self.pixel(x1, y1, c)
            if x1 == x2 and y1 == y2: break
            e2 = 2 * err
            if e2 >= dy: err += dy; x1 += sx
            if e2 <= dx: err += dx; y1 += sy

    def _circle(self, cx, cy, r, c, fill):
        dx, dy, err = -r, 0, 2 - 2 * r
        while True:
            for px, py in ((cx - dx, cy + dy), (cx + dx, cy + dy), (cx + dx, cy - dy), (cx - dx, cy - dy)):
                self.pixel(px, py, c)
            if fill:
                self.hline(cx + dx, cy + dy, 2 * (-dx) + 1, c); self.hline(cx + dx, cy - dy, 2 * (-dx) + 1, c)
            e2 = err
            if e2 < dy:
                dy += 1; err += dy * 2 + 1
                if -dx == dy and e2 <= dx: e2 = 0
            if e2 > dx:
                dx += 1; err += dx * 2 + 1
            if dx > 0: break

    def circle(self, cx, cy, r, c=1): self._circle(cx, cy, r, c, False)
    def fcircle(self, cx, cy, r, c=1): self._circle(cx, cy, r, c, True)

    def image(self, x, y, name):
        data, w, h = self.images[name]
        w8 = (w + 7) // 8 * 8
        for iy in range(h):
            for ix in range(w):
                pos = ix + iy * w8
                self.pixel(x + ix, y + iy, 1 if data[pos // 8] & (0x80 >> (pos % 8)) else 0)

    def text(self, x, y, font, s, align="tl"):
        f = self.fonts[font]
        g0 = next(iter(f["g"].values()))
        # measure (font.cpp Font::measure)
        xx, min_x, has = 0, 0, False
        for ch in s:
            g = f["g"].get(ord(ch))
            if g is None: xx += g0[2]; continue
            min_x = g[3] if not has else min(min_x, xx + g[3]); xx += g[2]; has = True
        width = xx - min_x
        if align in ("tr", "br"): x = x - width - min_x
        elif align in ("c", "tc"): x = x - (width + min_x) // 2
        if align == "c": y = y - f["height"] // 2
        elif align in ("bl", "br"): y = y - f["baseline"]
        for ch in s:
            g = f["g"].get(ord(ch))
            if g is None: self.rect(x, y, g0[2], f["height"]); x += g0[2]; continue
            data, off, adv, ox, oy, gw, gh = g
            bit = 0
            for gy in range(gh):
                for gx in range(gw):
                    if data[off + bit // 8] & (0x80 >> (bit % 8)): self.pixel(x + ox + gx, y + oy + gy)
                    bit += 1
            x += adv

    def width(self, font, s):
        f = self.fonts[font]; xx, min_x, has = 0, 0, False
        for ch in s:
            g = f["g"].get(ord(ch))
            if g is None: xx += next(iter(f["g"].values()))[2]; continue
            min_x = g[3] if not has else min(min_x, xx + g[3]); xx += g[2]; has = True
        return xx - min_x

    def png(self, scale):
        img = Image.new("1", (W, H)); img.putdata([255 if p else 0 for p in self.px])
        return img.resize((W * scale, H * scale), Image.NEAREST).convert("L")


def sinf(v): return math.sin(v)
def cosf(v): return math.cos(v)


def frame(d, t, st):
    """Port of the display lambda. st: dict with page state."""
    DE = st.get("lang") == "de"
    L = lambda en, de: de if DE else en
    if st.get("test_frame"):
        d.rect(0, 0, 128, 64); d.hline(54, 32, 20); d.vline(64, 22, 20); return
    if not st.get("wifi", True):
        d.text(0, 0, "f_mid", L("Setup", "Einrichtung"))
        d.text(0, 17, "f_small", L("1. Join WiFi:", "1. WLAN verbinden:"))
        d.text(8, 29, "f_small", "Schupfa-Box Setup")
        d.text(0, 41, "f_small", L("2. Open 192.168.4.1", "2. 192.168.4.1 öffnen"))
        d.text(0, 52, "f_small", L("or USB: web.esphome.io", "o. USB: web.esphome.io"))
        return
    dm = st.get("demo", False)
    bts = st.get("bt", "Connected")
    conn = dm or bts == "Connected"
    phase = st.get("phase", "awake")  # boot, asleep, morning, awake, evening
    asleep = (not dm) and phase == "asleep"
    P, E = st.get("P", float("nan")), st.get("E", float("nan"))
    if dm:
        s = sinf(t / 9000.0); P = 3.6 + 2.9 * s; E = 12.4 + 0.3 * s
    dec = (lambda b: b.replace(".", ",")) if DE else (lambda b: b)
    def fmtP(p):
        if math.isnan(p): return "-- W"
        if p < 1.0: return "%.0f W" % (p * 1000.0)
        return dec("%.2f kW" % p)
    def fmtE(e):
        return "%s -- kWh" % L("today", "heute") if math.isnan(e) else dec("%s %.1f kWh" % (L("today", "heute"), e))

    def ease(f):
        f = max(0.0, min(1.0, f)); return f * f * (3 - 2 * f)

    def live(ox):
        f = (t / 20000.0) % 1.0 if dm else st.get("arc", 0.62)
        rnd = lambda v: math.floor(v + 0.5)  # lroundf for v >= 0
        bx = lambda deg, r: ox + rnd(64 + r * cosf(deg * math.pi / 180))
        by = lambda deg, r: rnd(46 - r * 0.6667 * sinf(deg * math.pi / 180))
        cur = 180.0 * (1.0 - f)
        dd = 180.0
        while dd > cur:
            e = max(cur, dd - 3)
            d.line(bx(dd, 60), by(dd, 60), bx(e, 60), by(e, 60))
            d.line(bx(dd, 60), by(dd, 60) + 1, bx(e, 60), by(e, 60) + 1)
            dd -= 3
        dd = 0
        while dd < cur:
            d.pixel(bx(dd, 60), by(dd, 60)); dd += 6
        d.hline(ox, 47, 128)
        sx, sy = int(bx(cur, 60)), int(by(cur, 60))
        d.fcircle(sx, sy, 8, 0); d.fcircle(sx, sy, 4)
        for k in range(8):
            an = t / 1500.0 + k * 0.785398
            d.line(sx + cosf(an) * 6, sy + sinf(an) * 6, sx + cosf(an) * 8, sy + sinf(an) * 8)
        b = "--" if math.isnan(P) else dec(("%.2f" if P < 10 else "%.1f") % P)
        wn, wu = d.width("f_big", b), d.width("f_small", "kW")
        x0 = ox + 60 - (wn + 3 + wu) // 2
        d.text(x0, 41, "f_big", b, "bl"); d.text(x0 + wn + 3, 41, "f_small", "kW", "bl")
        d.text(ox + 1, 61, "f_small", L("today", "heute"), "bl")
        d.text(ox + 126, 61, "f_small", "-- kWh" if math.isnan(E) else dec("%.1f kWh" % E), "br")

    def morning(ox, age):
        a, HY = float(age), 46
        rise, side = ease(a / 2500.0), ease((a - 6000.0) / 1000.0)
        sx, sy = ox + 64 - int(46 * side), 62 - int(22 * rise)
        d.fcircle(sx, sy, 8)
        rl = 7.0 * ease((a - 1200.0) / 2000.0)
        if rl >= 1:
            for k in range(12):
                an = t / 1500.0 + k * 0.523599
                d.line(sx + cosf(an) * 11, sy + sinf(an) * 11, sx + cosf(an) * (11 + rl), sy + sinf(an) * (11 + rl))
        d.frect(ox, HY + 1, 128, 64 - HY - 1, 0)
        if age < 7000: d.hline(ox, HY, 128)
        else:
            for x in range((t // 40) % 6, 128, 6): d.hline(ox + x, HY, 3)
        d.text(ox + 64, 0, "f_mid", L("Good morning", "Guten Morgen"), "tc")
        gw = int(128 * ease((a - 2200.0) / 1200.0))
        d.frect(ox + gw, 0, 128 - gw, 17, 0)
        if 3400 <= age < 6000:
            pr = math.floor(ease((a - 3400.0) / 2400.0) * 16) / 16
            d.rect(ox + 24, 52, 80, 8); d.frect(ox + 26, 54, int(76 * pr), 4)
        if age >= 7000:
            d.text(ox + 44, 18, "f_big", fmtP(P)); d.text(ox + 44, 50, "f_small", fmtE(E))
            pw = int(84 * ease((a - 7000.0) / 600.0))
            d.frect(ox + 44 + pw, 18, 84 - pw, 28, 0); d.frect(ox + 44 + pw, 48, 84 - pw, 16, 0)

    def search(ox):
        cx, cy = ox + 16, 30
        for k in range(2):
            r = ((t // 35) + k * 14) % 28
            if r > 7: d.circle(cx, cy, r)
        d.image(cx - 6, cy - 6, "i_bt")
        d.text(ox + 40, 4, "f_mid", L("Finding SMA", "Suche SMA"))
        d.text(ox + 40, 24, "f_small", (bts or L("Starting", "Start"))[:14])
        for i in range((t // 400) % 4): d.fcircle(ox + 42 + i * 6, 44, 1)

    def moon(ox, greet=True):
        d.fcircle(ox + 18, 30, 12); d.fcircle(ox + 24, 25, 11, 0)
        S = [(4,4),(36,10),(12,54),(40,44),(60,58),(122,4),(104,52),(30,60),(122,44),(76,50)]
        for i, (sx_, sy_) in enumerate(S):
            ph = ((t // 200) + i * 7) % 13
            x, y = ox + sx_, sy_
            if ph < 9: d.pixel(x, y)
            if ph == 0:
                for a, b in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)): d.pixel(a, b)
        d.text(ox + 30, 22 - (t // 150) % 20, "f_small", "z")
        if greet: d.text(ox + 48, 8, "f_mid", L("Good night", "Gute Nacht"))
        d.text(ox + 48, 30, "f_small", fmtE(E))

    def chart(ox):
        if dm:
            buf = [max(0.0, 6.2 * sinf(3.14159 * (i / 119.0)) + 0.5 * sinf((i / 119.0) * 40 + t / 700.0)) for i in range(120)]
        else:
            buf = list(st.get("hist", []))
        n = len(buf)
        mx = max([0.5] + buf)
        d.text(ox, 0, "f_small", L("Last 6 h", "Verlauf 6 h"))
        d.text(ox + 127, 0, "f_small", dec("max %.1f kW" % mx), "tr")
        d.hline(ox, 63, 128)
        if n < 2:
            d.text(ox + 64, 36, "f_small", L("collecting data ...", "sammle Daten ..."), "c"); return
        y0, h, x0 = 63, 46, ox + 128 - n
        py = -1
        for i in range(n):
            y = y0 - int(buf[i] / mx * h)
            for yy in range(y + 1, y0):
                if ((x0 + i) + yy) % 2 == 0: d.pixel(x0 + i, yy)
            if py >= 0: d.line(x0 + i - 1, py, x0 + i, y)
            else: d.pixel(x0 + i, y)
            py = y
        if (t // 400) % 2: d.fcircle(x0 + n - 1, py, 2)

    def sysp(ox):
        d.image(ox, 0, "i_ha")
        d.text(ox + 34, 0, "f_small", "Home Assistant")
        d.text(ox + 34, 12, "f_small", L("connected", "verbunden") if st.get("ha", True) else L("disconnected", "getrennt"))
        d.text(ox + 34, 23, "f_small", st.get("ip", "192.168.1.50"))
        r = st.get("rssi", -61.0)
        bars = 0 if math.isnan(r) else 4 if r > -55 else 3 if r > -65 else 2 if r > -75 else 1
        for i in range(4):
            bh, bx = 3 + i * 3, ox + i * 4
            by = 47 - bh
            (d.frect if i < bars else d.rect)(bx, by, 3, bh)
        d.text(ox + 20, 36, "f_small", L("WiFi", "WLAN") if math.isnan(r) else "%s %.0f dBm" % (L("WiFi", "WLAN"), r))
        d.image(ox, 51, "i_bt")
        q = 74.0 if dm else (st.get("bt_sig", 74.0) if conn else float("nan"))
        if math.isnan(q): d.text(ox + 20, 51, "f_small", ("Connected" if dm else (bts or "-"))[:16])
        else:
            d.text(ox + 20, 51, "f_small", "BT %.0f %%" % q)
            qb = 4 if q > 75 else 3 if q > 50 else 2 if q > 25 else 1
            for i in range(4):
                bh, bx = 3 + i * 2, ox + 102 + i * 4
                (d.frect if i < qb else d.rect)(bx, 62 - bh, 3, bh)
        if conn and (t // 500) % 2: d.fcircle(ox + 124, 57, 2)

    if "page" in st:  # render one page without rotation
        {"live": live, "search": search, "night": moon, "moon": lambda ox: moon(ox, False), "chart": chart,
         "system": sysp, "morning": lambda ox: morning(ox, t)}[st["page"]](0); return
    if not dm and phase == "morning": morning(0, t); return
    if not dm and phase == "evening": moon(0, True); return
    PER, TR = st.get("per", 30000), 450  # page_seconds in the firmware
    np_ = 6 if dm else 3
    ph = t % (PER * np_)
    pg, inn = ph // PER, ph % PER
    def draw(p, ox):
        if dm:
            [live, chart, sysp, search, lambda o: morning(o, inn), moon][min(p, 5)](ox); return
        if p == 0: (lambda o: moon(o, False)) (ox) if asleep else (live if conn else search)(ox)
        elif p == 1: chart(ox)
        else: sysp(ox)
    if inn > PER - TR:
        f = (inn - (PER - TR)) / TR; f = f * f * (3 - 2 * f)
        dx = int(f * 128)
        draw(pg, -dx); draw((pg + 1) % np_, 128 - dx)
    else:
        draw(pg, 0)


def render(fonts, images, t, st):
    d = Display(fonts, images); frame(d, t, st); return d


def gif(fonts, images, path, st, t0, ms, step=80, scale=4):
    frames = [render(fonts, images, t, st).png(scale).convert("P") for t in range(t0, t0 + ms, step)]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=step, loop=0, optimize=True)


def day_history():
    # 6 h of a sunny afternoon with a few clouds, kW
    return [max(0.0, 6.0 * math.sin(math.pi * (0.35 + 0.6 * i / 119)) * (0.75 if 40 < i < 52 or 80 < i < 86 else 1.0)) for i in range(120)]


if __name__ == "__main__":
    fonts, images = parse_main(sys.argv[1])
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    base = {"P": 4.82, "E": 18.4, "bt": "Connected", "hist": day_history()}
    pngs = {
        "page-live.png": (1800, dict(base, page="live")),
        "page-live-low-power.png": (1800, dict(base, P=0.64, E=2.1, arc=0.12, page="live")),
        "page-history.png": (1200, dict(base, page="chart")),
        "page-history-collecting.png": (1200, dict(base, hist=[], page="chart")),
        "page-system.png": (1000, dict(base, page="system")),
        "page-searching-sma.png": (700, dict(base, bt="Connecting", page="search")),
        "page-night.png": (600, dict(base, bt="Night mode", page="night")),
        "page-good-morning.png": (9000, dict(base, P=0.18, E=0.1, page="morning")),
        "setup-wifi-en.png": (0, dict(wifi=False)),
        "setup-wifi-de.png": (0, dict(wifi=False, lang="de")),
        "test-frame.png": (0, dict(test_frame=True)),
    }
    for name, (t, st) in pngs.items():
        render(fonts, images, t, st).png(6).save(out / name)
    gif(fonts, images, out / "anim-live.gif", dict(base, page="live"), 0, 4000)
    gif(fonts, images, out / "anim-history.gif", dict(base, demo=True, page="chart"), 0, 4000)
    gif(fonts, images, out / "anim-system.gif", dict(base, page="system"), 0, 3000)
    gif(fonts, images, out / "anim-searching-sma.gif", dict(base, bt="Connecting", page="search"), 0, 4000)
    gif(fonts, images, out / "anim-night.gif", dict(base, bt="Night mode", page="night"), 0, 5200)
    # Good morning: rise, greeting, boot bar, then the first watts (10 s)
    gif(fonts, images, out / "anim-good-morning.gif", dict(base, P=0.18, E=0.1, page="morning"), 0, 10000)
    # Full rotation: live -> history -> system -> live, slides included. Pages shortened
    # to 7 s for the preview (the box keeps each one for page_seconds, 30 s by default).
    gif(fonts, images, out / "anim-page-rotation.gif", dict(base, per=7000), 0, 21000, step=80)
