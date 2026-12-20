"""Render the spot finder page (switch "Display spot finder") to an animated GIF.

Mirrors the spot finder block of the display lambda in firmware/schupfa-box.yaml;
keep both in sync. A simulated walk with the box: weak spot, then better, then best.

Usage:  python docs/display/render_spot.py <main.cpp> <out_dir> [en|de] [night]
"""
import math, sys
from pathlib import Path
from render_display import parse_main
from render_boot import ClipDisplay

GOOD_W, GOOD_B = -67, 60       # substitutions spot_wifi_good / spot_bt_good in the YAML
nan = math.isnan
ease = lambda f: (lambda f: f * f * (3 - 2 * f))(max(0.0, min(1.0, f)))
rnd = lambda v: math.floor(v + 0.5)


class Finder:
    """Port of the statics and the drawing of the spot finder page."""
    def __init__(self):
        self.ts, self.tb = -1000, 0
        self.sw = self.sb = self.gw = self.gb = self.pw = self.pb = math.nan
        self.ok = [False, False]; self.pop = [0, 0]

    def frame(self, d, t, rssi, bt, bts, L):
        if t - self.ts >= 1000:
            self.ts += 1000
            rw = rssi(t)
            self.sw = math.nan if nan(rw) else rw if nan(self.sw) else self.sw + 0.35 * (rw - self.sw)
            self.sb = bt(t)
            if not nan(self.sw): self.pw = self.sw if nan(self.pw) else max(self.pw, self.sw)
            if not nan(self.sb): self.pb = self.sb if nan(self.pb) else max(self.pb, self.sb)
        k = 1 - math.exp(-(t - self.tb) / 350.0); self.tb = t
        sw, sb = self.sw, self.sb
        self.gw = math.nan if nan(sw) else sw if nan(self.gw) else self.gw + (sw - self.gw) * k
        self.gb = math.nan if nan(sb) else sb if nan(self.gb) else self.gb + (sb - self.gb) * k

        def row(n, y, label, val, shown, peak, lo, hi, goodv, hyst, unit, none):
            fr = lambda x: max(0.0, min(1.0, (x - lo) / (hi - lo)))
            d.text(3, y, "f_mid", label, "bl")
            by = y + 3
            if nan(val):
                self.ok[n] = False
                for x in range(3, 125, 2): d.pixel(x, by); d.pixel(x, by + 10)
                for yy in range(by + 2, by + 10, 2): d.pixel(3, yy); d.pixel(124, yy)
                w1 = d.width("f_small", none)
                d.frect(64 - (w1 + 0) // 2 - 2, by, w1 + 4, 11, 0)
                d.text(64, by + 9, "f_small", none, "bc")
                return
            wu = d.width("f_small", unit)
            d.text(124, y, "f_small", unit, "br")
            d.text(120 - wu, y, "f_mid", "%.0f" % val, "br")
            if not self.ok[n] and shown >= goodv + hyst: self.ok[n] = True; self.pop[n] = t
            elif self.ok[n] and shown < goodv - hyst: self.ok[n] = False
            bw = int(118 * fr(shown) + 0.5); fx = 5 + bw
            gx = 5 + int(117 * fr(goodv) + 0.5)
            d.rect(3, by, 122, 11)
            if bw: d.frect(5, by + 2, bw, 7)
            for yy in range(by + 3, by + 8, 2):
                for x in range(max(fx + 1, gx + 2), 122):
                    if x % 4 == (2 if (yy - by) % 4 == 1 else 0): d.pixel(x, yy)
            if not nan(peak):
                px = 5 + min(117, int(117 * fr(peak) + 0.5))
                if px > fx + 1 and abs(px - gx) > 1:
                    for yy in range(by + 2, by + 9, 2): d.pixel(px, yy)
            for yy in range(by + 1, by + 10):
                d.pixel(gx, yy, 0 if gx < fx and by + 2 <= yy <= by + 8 else 1)
            s = 4 if self.pop[n] and t - self.pop[n] < 300 else 3
            for i in range(s):
                d.hline(gx - i, by - 1 - i, 2 * i + 1); d.hline(gx - i, by + 11 + i, 2 * i + 1)

        row(0, 15, L("WiFi", "WLAN"), sw, self.gw, self.pw, -90, -40, GOOD_W, 1.5, "dBm", L("no WiFi", "kein WLAN"))
        row(1, 45, "Bluetooth", sb, self.gb, self.pb, 0, 100, GOOD_B, 3.0, "%",
            L("asleep (night)", "schläft (Nacht)") if bts == "Night mode" else L("waiting for SMA", "warte auf SMA"))


def walk_rssi(t):
    # carried from a weak corner to a good spot, a wiggle on the way, then stays
    s = t / 1000
    base = -82 + 22 * (0.5 - 0.5 * math.cos(math.pi * min(1, max(0, (s - 3) / 14))))
    return round(base + 2.2 * math.sin(s * 2.3) + 1.3 * math.sin(s * 5.1))


def walk_bt(t):
    # the inverter reports every ~10 s: first value after 2 s, then steps
    s = t / 1000
    if s < 2: return math.nan
    return [34, 49, 66, 71][min(3, int((s - 2) // 10))]


def frames(fonts, images, lang="en", night=False, ms=34000, step=40):
    L = lambda en, de: de if lang == "de" else en
    f = Finder(); out = []
    for t in range(0, ms, step):
        d = ClipDisplay(fonts, images)
        f.frame(d, t, walk_rssi, (lambda t: math.nan) if night else walk_bt, "Night mode" if night else "Connected", L)
        out.append(d)
    return out


if __name__ == "__main__":
    fonts, images = parse_main(sys.argv[1])
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    lang = sys.argv[3] if len(sys.argv) > 3 else "en"
    night = len(sys.argv) > 4
    fr = [d.png(4).convert("P") for d in frames(fonts, images, lang, night)]
    name = f"spot-{lang}{'-night' if night else ''}"
    fr[0].save(out / f"{name}.gif", save_all=True, append_images=fr[1:], duration=40, loop=0, optimize=True)
    if not night:  # README tile, every second frame of the walk
        fr[0].save(out / f"anim-spot-finder{'-de' if lang == 'de' else ''}.gif", save_all=True, append_images=fr[1:-1:2],
                   duration=80, loop=0, optimize=True)
    for ms in (1500, 9000, 33000):
        fr[ms // 40].convert("L").save(out / f"{name}-{ms:05d}.png")
