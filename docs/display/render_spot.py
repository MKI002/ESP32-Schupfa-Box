"""Render the spot finder page (switch "Display spot finder") to an animated GIF.

Mirrors the spot finder block of the display lambda in firmware/schupfa-box.yaml;
keep both in sync. A simulated walk with the box: weak spot, then better, then best.

Usage:  python docs/display/render_spot.py <main.cpp> <out_dir> [en|de] [night]
"""
import math, sys
from pathlib import Path
from render_display import parse_main
from render_boot import ClipDisplay

GOOD_W, OK_W, GOOD_B, OK_B = -67, -75, 60, 40       # substitutions spot_* in the YAML
nan = math.isnan
ease = lambda f: (lambda f: f * f * (3 - 2 * f))(max(0.0, min(1.0, f)))
rnd = lambda v: math.floor(v + 0.5)


class Finder:
    """Port of the statics and the drawing of the spot finder page."""
    def __init__(self):
        self.ts, self.tb, self.tc = -1000, 0, 0
        self.sw = self.sb = self.gw = self.gb = self.pw = self.pb = math.nan
        self.hw, self.hb = [], []
        self.msg0 = self.msg1 = ""

    def frame(self, d, t, rssi, bt, bts, L):
        if t - self.ts >= 1000:
            self.ts += 1000
            rw = rssi(t)
            self.sw = math.nan if nan(rw) else rw if nan(self.sw) else self.sw + 0.35 * (rw - self.sw)
            self.sb = bt(t)
            if not nan(self.sw): self.pw = self.sw if nan(self.pw) else max(self.pw, self.sw)
            if not nan(self.sb): self.pb = self.sb if nan(self.pb) else max(self.pb, self.sb)
            self.hw = (self.hw + [self.sw])[-30:]; self.hb = (self.hb + [self.sb])[-30:]
        k = 1 - math.exp(-(t - self.tb) / 350.0); self.tb = t
        sw, sb = self.sw, self.sb
        self.gw = math.nan if nan(sw) else sw if nan(self.gw) else self.gw + (sw - self.gw) * k
        self.gb = math.nan if nan(sb) else sb if nan(self.gb) else self.gb + (sb - self.gb) * k
        qw = -1 if nan(sw) else 2 if sw >= GOOD_W else 1 if sw >= OK_W else 0
        qb = -1 if nan(sb) else 2 if sb >= GOOD_B else 1 if sb >= OK_B else 0

        def row(y, wf, val, shown, peak, h, lo, hi, goodv, q, unit, none):
            fr = lambda x: max(0.0, min(1.0, (x - lo) / (hi - lo)))
            if wf:
                cx, cy = 7, y + 14
                d.fcircle(cx, cy - 1, 1)
                for a in range(3):
                    rr = 3.5 + a * 3.0; lit = q >= 0 and a < q + 1
                    for dd in range(-48, 49, 6 if lit else 16):
                        an = (dd - 90) * 0.0174533
                        d.pixel(cx + rnd(math.cos(an) * rr), cy - 1 + rnd(math.sin(an) * rr))
            else:
                d.image(0, y + 2, "i_bt")
            if nan(val):
                d.text(16, y + 5, "f_small", none)
                for x in range(16, 128, 3): d.pixel(x, y + 23)
                return
            b = "%.0f" % val
            wn = d.width("f_big", b)
            d.text(16, y + 18, "f_big", b, "bl")
            d.text(18 + wn, y + 18, "f_small", unit, "bl")
            px = py = -1
            for i, hv in enumerate(h):
                if nan(hv): px = -1; continue
                x, yy = 80 + i, y + 14 - int(fr(hv) * 11 + 0.5)
                if px >= 0: d.line(px, py, x, yy)
                else: d.pixel(x, yy)
                px, py = x, yy
            mx, my = 122, y + 8
            if q == 2:
                d.fcircle(mx, my, 5)
                d.line(mx - 3, my, mx - 1, my + 2, 0); d.line(mx - 1, my + 2, mx + 3, my - 2, 0)
            else:
                d.circle(mx, my, 5)
                if q == 1: d.hline(mx - 2, my, 5)
                else: d.line(mx - 2, my - 2, mx + 2, my + 2); d.line(mx + 2, my - 2, mx - 2, my + 2)
            bw = int(110 * fr(shown) + 0.5)
            d.rect(16, y + 20, 112, 5)
            if bw: d.frect(17, y + 21, bw, 3)
            gx = 17 + int(110 * fr(goodv))
            d.vline(gx, y + 19, 7, 0 if gx < 17 + bw else 1); d.pixel(gx, y + 18)
            if not nan(peak):
                x = 17 + min(109, int(110 * fr(peak)))
                d.vline(x, y + 21, 3, 0 if x < 17 + bw else 1)
                for xx in (x - 1, x, x + 1): d.pixel(xx, y + 26)

        row(0, True, sw, self.gw, self.pw, self.hw, -90, -40, GOOD_W, qw, "dBm", L("no Wi-Fi", "kein WLAN"))
        row(26, False, sb, self.gb, self.pb, self.hb, 0, 100, GOOD_B, qb, "%",
            L("asleep (night)", "schläft (Nacht)") if bts == "Night mode" else L("waiting for SMA", "warte auf SMA"))
        m = (L("No Wi-Fi", "Kein WLAN") if qw < 0 else L("Good spot", "Guter Platz") if qw == 2 and qb == 2
             else (L("Closer to the Wi-Fi", "Näher ans WLAN") if qw == 0 else L("Wi-Fi fine, BT asleep", "WLAN passt, BT schläft")) if qb < 0
             else L("Bad spot", "Schlechter Platz") if qw == 0 and qb == 0
             else L("Closer to the Wi-Fi", "Näher ans WLAN") if qw == 0
             else L("Closer to the inverter", "Näher an den WR") if qb == 0
             else L("Usable spot", "Brauchbarer Platz"))
        if m != self.msg1: self.msg0, self.msg1, self.tc = self.msg1, m, t
        e = ease((t - self.tc) / 350.0)
        d.clip(0, 53, 128, 11)
        d.text(64, 63 - int(11 * e), "f_small", self.msg0, "bc")
        d.text(64, 74 - int(11 * e), "f_small", self.msg1, "bc")
        d.unclip()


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
