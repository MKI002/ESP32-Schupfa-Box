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
        self.clips = []

    def pixel(self, x, y, c=1):
        x, y = int(x), int(y)
        if self.clips:
            x0, y0, x1, y1 = self.clips[-1]
            if not (x0 <= x < x1 and y0 <= y < y1): return
        if 0 <= x < W and 0 <= y < H:
            self.px[y * W + x] = c

    def clip(self, x, y, w, h):  # start_clipping / end_clipping; nested clips intersect
        r = (x, y, x + w, y + h)
        if self.clips:
            o = self.clips[-1]; r = (max(r[0], o[0]), max(r[1], o[1]), min(r[2], o[2]), min(r[3], o[3]))
        self.clips.append(r)

    def unclip(self): self.clips.pop()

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

    def image(self, x, y, name, c=None):
        """c=None: opaque binary image (on and off pixels drawn); c=0/1: transparent
        image (transparency: chroma_key), only the lit pixels are drawn in colour c."""
        data, w, h = self.images[name]
        w8 = (w + 7) // 8 * 8
        for iy in range(h):
            for ix in range(w):
                pos = ix + iy * w8
                on = bool(data[pos // 8] & (0x80 >> (pos % 8)))
                if c is None: self.pixel(x + ix, y + iy, int(on))
                elif on: self.pixel(x + ix, y + iy, c)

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
        elif align in ("c", "tc", "bc"): x = x - (width + min_x) // 2
        if align == "c": y = y - f["height"] // 2
        elif align in ("bl", "br", "bc"): y = y - f["baseline"]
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
def lr(v): return int(math.floor(abs(v) + 0.5)) * (1 if v >= 0 else -1)   # lroundf


RUNE = ('....##....', '....###...', '....####..', '....##.##.', '##..##..##', '.##.##.##.', '..######..', '...####...', '....##....', '...####...', '..######..', '.##.##.##.', '##..##..##', '....##.##.', '....####..', '....###...', '....##....')   # hand-drawn 10 x 17 Bluetooth rune


def rune(d, x, y, c):
    for j, row in enumerate(RUNE):
        for i, ch in enumerate(row):
            if ch == '#': d.pixel(x - 5 + i, y - 8 + j, c)


HA17 = ('........#........', '.......###.......', '......#####......', '.....#######.....', '....#########....', '...####...####...', '..#####...#####..', '.######...######.', '########.########', '########.##...###', '########.##...###', '###...##.##...###', '###...##.#.######', '###...##..#######', '######.#.########', '#######..########', '.#######.#######.')   # hand-drawn 17 px Home Assistant logo

SHEEP = (("..#.#.#..##.", ".#######.###", "#########.##", "#########...", ".#######....", "..#....#....", "..#....#...."),
         ("..#.#.#..##.", ".#######.###", "#########.##", "#########...", ".#######....", ".#......#...", "............"))


def rnd(s, i):
    """Same hash as rnd() in the display lambda: 0..1 from a seed and an index."""
    M = 0xFFFFFFFF
    x = (s * 0x9E3779B9 + i) & M
    x ^= x >> 16; x = (x * 0x7FEB352D) & M; x ^= x >> 15; x = (x * 0x846CA68B) & M; x ^= x >> 16
    return (x & 0xFFFF) / 65535.0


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

    def search(ox, fa=-1):
        # Finding SMA: pings with a heartbeat, rings easing out and fading, sparks,
        # a satellite, the status sliding in, hopping dots; fa >= 0: the found moment
        ss = st.get("seed", 12345) | 1
        a = t if fa < 0 else st.get("search_ms", 4000)
        cx, cy = ox + 19, 31
        beat = False
        if fa < 0:
            s, j = 300, 0
            while j < 2000 and s <= a:
                for dbl in range(2):
                    if dbl and rnd(ss, 3000 + j) > 0.2: break
                    pa = a - (s + dbl * 230)
                    if pa < 0 or pa > 1400: continue
                    if pa < 120: beat = True
                    if pa <= 1000:
                        u = pa / 1000.0; e = 1 - (1 - u) ** 3; r = 12 + 5 * e
                        if u < 0.45: d.circle(cx, cy, int(r))
                        else:
                            stp, n = (2 if u < 0.75 else 4), int(6.2832 * r)
                            for i in range(0, n, stp): d.pixel(cx + lr(math.cos(i / r) * r), cy + lr(math.sin(i / r) * r))
                    else:
                        for q in range(3):
                            sa = pa - 1000 - q * 60
                            if sa < 0 or sa > 220: continue
                            an = rnd(ss, 4000 + j * 8 + dbl * 4 + q) * 6.2832
                            x, y = cx + lr(math.cos(an) * 17), cy + lr(math.sin(an) * 17)
                            d.pixel(x, y)
                            if sa < 90:
                                for px_, py_ in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)): d.pixel(px_, py_)
                s += 900 + int(rnd(ss, 3500 + j) * 500); j += 1
            sa = a * 6.2832 / 2400.0
            for q in range(4):
                an = sa - q * 0.16
                x, y = cx + lr(math.cos(an) * 14), cy + lr(math.sin(an) * 14)
                if q == 0:
                    for px_, py_ in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)): d.pixel(px_, py_)
                elif q != 2: d.pixel(x, y)
            if beat: d.fcircle(cx, cy, 11); rune(d, cx, cy, 0)
            else: rune(d, cx, cy, 1)
        else:
            u = fa / 900.0
            if u < 0.45:
                for q in range(3):
                    r = int((17 - q * 4) * (1 - ease(u / 0.45)))
                    if r > 12: d.circle(cx, cy, r)
            pop = max(0.0, min(1.0, (u - 0.4) / 0.25))
            if pop <= 0: rune(d, cx, cy, 1)
            else:
                d.fcircle(cx, cy, lr(11 * ease(pop) + 3 * math.sin(pop * 3.1416)))
                if pop > 0.6:
                    for w in range(2):
                        d.line(cx - 4, cy + w - 1, cx - 1, cy + w + 2, 0)
                        d.line(cx - 1, cy + w + 2, cx + 4, cy + w - 3, 0)
        d.text(ox + 40, 4, "f_mid", L("Finding SMA", "Suche SMA"))
        cur = (bts or L("Starting", "Start"))[:14]
        if "_st1" not in st: st.update(_st0="", _st1=cur, _stc=-1000)   # a still frame shows the status
        if cur != st["_st1"]: st["_st0"], st["_st1"], st["_stc"] = st["_st1"], cur, t
        se = ease((t - st["_stc"]) / 350.0)
        d.clip(ox + 40, 22, 88, 14)
        d.text(ox + 40, 24 - int(14 * se), "f_small", st["_st0"])
        d.text(ox + 40, 38 - int(14 * se), "f_small", st["_st1"])
        d.unclip()
        if fa < 0:
            for i in range(3):
                ph = math.fmod((a + 3000 - i * 160) / 1100.0, 1.0)
                hop = lr(4 * math.sin(ph / 0.35 * 3.1416)) if ph < 0.35 else 0
                d.fcircle(ox + 43 + i * 7, 47 - hop, 1)

    def moon(ox, greet=True):
        # Night: rising crescent, a random sky of three star kinds, shooting stars low
        # over the ground, z's in a soft S, a cameo now and then, the text wipes in
        ns = st.get("seed", 12345) | 1
        a = t
        mx = ox + 18
        my = 30 + (1 if math.sin(a * 0.0010472) > 0 else 0) + int(40 * (1 - ease(a / 1200.0)))
        c, ci = 6000 + int(rnd(ns, 3000) * 6000), 0
        while c + 7000 <= a and ci < 500: ci += 1; c += 20000 + int(rnd(ns, 3000 + ci) * 10000)
        ck = st.get("cameo", int(rnd(ns, 3500 + ci) * 1.99))   # 0 satellite, 1 sheep
        ca = a - c
        sheep = ck == 1 and 0 <= ca < 5000
        sx, sy = [], []
        want = 12 + int(rnd(ns, 0) * 4.99)
        i = 1
        while len(sx) < want and i < 300:
            x, y = 2 + int(rnd(ns, 2 * i) * 124), 2 + int(rnd(ns, 2 * i + 1) * 60)
            m = 3 if rnd(ns, 500 + len(sx)) * 2.99 < 1 else 6; e = m - 3   # dot 3 px, rays 6 px
            bad = ((x - 18) ** 2 + (y - 30) ** 2 < (13 + m) ** 2 or (26 - e < x < 45 + e and y < 26 + e)
                   or (48 - m < x < 118 + m and 10 - m < y < 23 + m) or (x > 48 - m and 32 - m < y < 42 + m)
                   or (m == 6 and (x < 5 or x > 122 or y < 5 or y > 58)))
            for j in range(len(sx)):
                if bad: break
                bad = abs(sx[j] - x) + abs(sy[j] - y) < 10
            if not bad: sx.append(x); sy.append(y)
            i += 1
        for i in range(len(sx)):
            pa = a - 300 - i * 70
            if pa < 0: continue
            kind = int(rnd(ns, 500 + i) * 2.99)
            per, ph = 1500 + rnd(ns, 600 + i) * 3500, rnd(ns, 700 + i) * 6.2832
            v = 1.0 if pa < 220 else 0.5 + 0.5 * math.sin(a * 6.2832 / per + ph)
            x, y = ox + sx[i], sy[i]
            if kind == 0:
                if v > 0.3: d.pixel(x, y)
                continue
            if v > 0.12: d.pixel(x, y)
            r = (1 if v > 0.75 else 0) if kind == 1 else int(v * 3.99)
            for j in range(1, r + 1):
                d.pixel(x - j, y); d.pixel(x + j, y); d.pixel(x, y - j); d.pixel(x, y + j)
        s, j = 2500 + int(rnd(ns, 900) * 4000), 0
        while s + 700 <= a and j < 2000: j += 1; s += 4000 + int(rnd(ns, 900 + j) * 8000)
        if s <= a < s + 700 and not sheep:
            u = (a - s) / 600.0; uc = min(1.0, u)
            lf = rnd(ns, 1200 + j) < 0.5
            x0 = 92 + rnd(ns, 1300 + j) * 30 if lf else 6 + rnd(ns, 1300 + j) * 30
            y0 = 47 + rnd(ns, 1400 + j) * 3
            ln, an = 30 + rnd(ns, 1500 + j) * 15, (5 + rnd(ns, 1600 + j) * 9) * 0.017453
            dx, dy = (-1 if lf else 1) * math.cos(an), math.sin(an)
            hd = ln * (1 - (1 - uc) ** 2)
            tl = min(hd, 14.0) * (1.0 if u < 0.75 else max(0.0, (1.1667 - u) * 2.4))
            for dd in range(int(tl) + 1):
                if dd >= 5 and (dd % 2 if dd < 9 else dd % 3): continue
                if dd == 0 and u >= 1: continue
                d.pixel(ox + int(x0 + dx * (hd - dd)), int(y0 + dy * (hd - dd)))
        d.fcircle(mx, my, 12); d.fcircle(mx + 6, my - 5, 11, 0)
        s, j = 900, 0
        while j < 400 and s <= a:
            za = a - s
            if za < 3000:
                u = za / 3000.0
                zs = 3 if u < 0.3 else 4 if u < 0.6 else 5
                dz = 1 if u < 0.8 else 2 if u < 0.92 else 3
                zx = mx + 11 + lr(u * 7 + 2.5 * math.sin(u * 6.2832)); zy = my - 10 - int(u * 20)
                for q in range(zs):
                    for px_, py_ in ((zx + q, zy), (zx + zs - 1 - q, zy + q), (zx + q, zy + zs - 1)):
                        if (px_ + py_ + j) % dz == 0: d.pixel(px_, py_)
            s += 1200 + int(rnd(ns, 2000 + j) * 1300); j += 1
        if ck == 0 and 0 <= ca < 7000:
            lrr = rnd(ns, 3600 + ci) < 0.5
            x = ca * 132 // 7000 - 2
            if (ca // 250) % 4: d.pixel(ox + (x if lrr else 127 - x), 1 + int(rnd(ns, 3700 + ci) * 2))
        elif sheep:
            fx = ox + 64
            d.frect(fx - 3, 55, 9, 9, 0)
            d.vline(fx - 2, 56, 7); d.vline(fx + 3, 56, 7); d.hline(fx - 2, 58, 6); d.hline(fx - 2, 60, 6)
            sx0 = ox - 14 + ca * 160 // 5000
            up = fx - 17 < sx0 < fx + 6
            hop = lr(10 * math.sin((sx0 - fx + 17) * 3.1416 / 23)) if up else (ca // 180) % 2
            sy0 = 56 - hop
            d.frect(sx0 - 1, sy0 - 1, 14, 9, 0)
            for y, row in enumerate(SHEEP[1 if up else 0]):
                for x, ch in enumerate(row):
                    if ch == "#": d.pixel(sx0 + x, sy0 + y)
        ww = int(80 * ease((a - 400) / 700.0))
        if ww > 0:
            d.clip(ox + 48, 0, ww, 64)
            if greet: d.text(ox + 48, 8, "f_mid", L("Good night", "Gute Nacht"))
            d.text(ox + 48, 30, "f_small", fmtE(E))
            d.unclip()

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
        # System: small logo + heartbeat (= the Home Assistant link), Wi-Fi and BT bars,
        # footer flips between IP and uptime
        ys = st.get("seed", 12345) | 1
        a = t
        ha = dm or st.get("ha", True)
        r = -61.0 if dm else st.get("rssi", -61.0)
        q = 74.0 if dm else (st.get("bt_sig", 74.0) if conn else math.nan)
        kick = st.get("kick", 0)
        if ha or (a // 700) % 2 == 0:
            for y, row in enumerate(HA17):
                for x, ch in enumerate(row):
                    if ch == "#": d.pixel(ox + 3 + x, 3 + y)
        X0, X1, MY = 23, 124, 11
        if not ha:
            for x in range(X0, X1 + 1, 3): d.pixel(ox + x, MY)
        else:
            PASS = 2200; k = a // PASS
            hx = X0 + (a % PASS) * (X1 - X0 + 1) // PASS
            def yat(pk, x):
                sp = X0 + 30 + int(rnd(ys, 100 + pk) * 50)
                dk = pk * PASS - kick
                h = 8.0 if kick and 0 <= dk < PASS else 6 + rnd(ys, 200 + pk) * 1.5
                sd = h * 0.625
                dd = x - sp
                return (MY - 1 if -8 <= dd <= -6 else MY + 1 if dd == 0 else MY - lr(h * 0.5) if dd == 1 else MY - lr(h) if dd == 2
                        else MY + lr(sd * 0.6) if dd == 3 else MY + lr(sd) if dd == 4 else MY + lr(sd * 0.3) if dd == 5
                        else MY - 1 if dd in (10, 14) else MY - 2 if 11 <= dd <= 13 else MY)
            px_, py_ = -1, 0
            for x in range(X0, X1 + 1):
                if hx < x <= hx + 4: px_ = -1; continue
                if x > hx and k == 0: break
                y = yat(k if x <= hx else k - 1, x)
                if px_ >= 0: d.line(ox + px_, py_, ox + x, y)
                else: d.pixel(ox + x, y)
                px_, py_ = x, y
            d.fcircle(ox + hx, yat(k, hx), 1)
        e = 1 - (1 - max(0.0, min(1.0, (a - 150) / 900.0))) ** 3
        w1, w2 = d.width("f_mid", L("WiFi", "WLAN")), d.width("f_mid", "BT")
        wn, wu = d.width("f_mid", "-88"), d.width("f_small", "dBm")
        bx0, bx1 = 3 + max(w1, w2) + 6, 124 - wn - 4 - wu - 6
        def row(by, lab, val, lo, hi, unit, none):
            d.text(ox + 3, by, "f_mid", lab, "bl")
            if math.isnan(val): d.text(ox + bx0, by, "f_small", none, "bl"); return
            fr = max(0.0, min(1.0, (val - lo) / (hi - lo)))
            bw = bx1 - bx0 + 1; fw_ = lr((bw - 4) * fr * e)
            d.rect(ox + bx0, by - 8, bw, 7)
            if fw_ > 0: d.frect(ox + bx0 + 2, by - 6, fw_, 3)
            uw = d.width("f_small", unit)
            d.text(ox + 124, by, "f_small", unit, "br")
            d.text(ox + 120 - uw, by, "f_mid", "%.0f" % (lo + (val - lo) * e), "br")
        row(33, L("WiFi", "WLAN"), r, -90, -40, "dBm", L("searching", "suche"))
        row(48, "BT", q, 0, 100, "%", (bts or "--")[:14])
        up = 274200 if dm else st.get("up", 274200)
        ft = [st.get("ip", "192.168.1.50"),
              "%s %d %s %d h" % (L("up", "seit"), up // 86400, L("d", "T"), up // 3600 % 24) if up >= 86400
              else "%s %d h %d min" % (L("up", "seit"), up // 3600, up // 60 % 60) if up >= 3600
              else "%s %d min" % (L("up", "seit"), up // 60)]
        sl = a // 4000
        fe = 1.0 if sl == 0 else ease((a % 4000) / 300.0)
        d.clip(ox, 50, 128, 13)
        d.text(ox + 64, 60 - int(12 * fe), "f_small", ft[(sl + 1) % 2], "bc")
        d.text(ox + 64, 72 - int(12 * fe), "f_small", ft[sl % 2], "bc")
        d.unclip()

    if "page" in st:  # render one page without rotation
        {"live": live, "search": search, "night": moon, "moon": lambda ox: moon(ox, False), "chart": chart,
         "system": sysp, "morning": lambda ox: morning(ox, t),
         "found": lambda ox: search(ox, t)}[st["page"]](0); return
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
        "page-system.png": (3300, dict(base, page="system")),
        "page-searching-sma.png": (1300, dict(base, bt="Connecting", page="search")),
        "page-night.png": (2200, dict(base, bt="Night mode", page="night", seed=141)),
        "page-good-morning.png": (9000, dict(base, P=0.18, E=0.1, page="morning")),
        "setup-wifi-en.png": (0, dict(wifi=False)),
        "setup-wifi-de.png": (0, dict(wifi=False, lang="de")),
        "test-frame.png": (0, dict(test_frame=True)),
    }
    for name, (t, st) in pngs.items():
        render(fonts, images, t, st).png(6).save(out / name)
    gif(fonts, images, out / "anim-live.gif", dict(base, page="live"), 0, 4000)
    gif(fonts, images, out / "anim-history.gif", dict(base, demo=True, page="chart"), 0, 4000)
    gif(fonts, images, out / "anim-system.gif", dict(base, page="system"), 0, 8800)
    # Finding SMA: pings for 4.4 s, then the link comes up (found moment, 0.9 s), then live
    st = dict(base, bt="Connecting", page="search", search_ms=4400)
    fr = [render(fonts, images, t, st) for t in range(0, 4400, 80)]
    st.update(bt="Connected", page="found")
    for t in range(0, 900, 40):
        d = Display(fonts, images); st["page"] = "found"; frame(d, t, st); fr.append(d)
    fr += [render(fonts, images, t, dict(base, page="live")) for t in range(0, 1200, 80)]
    im = [d.png(4).convert("P") for d in fr]
    du = [80] * 55 + [40] * 23 + [80] * 15
    im[0].save(out / "anim-searching-sma.gif", save_all=True, append_images=im[1:], duration=du[:len(im)], loop=0, optimize=True)
    # Night: the moon rises, the sky fills, a shooting star, z's and a sheep hopping the fence
    gif(fonts, images, out / "anim-night.gif", dict(base, bt="Night mode", page="night", seed=141), 0, 11200)
    # Good morning: rise, greeting, boot bar, then the first watts (10 s)
    gif(fonts, images, out / "anim-good-morning.gif", dict(base, P=0.18, E=0.1, page="morning"), 0, 10000)
    # Full rotation: live -> history -> system -> live, slides included. Pages shortened
    # to 7 s for the preview (the box keeps each one for page_seconds, 30 s by default).
    gif(fonts, images, out / "anim-page-rotation.gif", dict(base, per=7000), 0, 21000, step=80)
