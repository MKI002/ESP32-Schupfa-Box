"""Render the Schupfa Box boot animation (128x64) to an animated GIF/WebP preview.

Mirrors the boot block of the display lambda in firmware/schupfa-box.yaml; keep both
in sync. Uses the fonts and icons that ESPHome generates (see render_display.py).

Usage:  python docs/display/render_boot.py <main.cpp> <out_dir> [en|de]
"""
import math, sys
from pathlib import Path
from PIL import Image
from render_display import Display, parse_main, frame as page_frame, day_history, W, H


class ClipDisplay(Display):
    """Display with ESPHome's clipping stack (start_clipping / end_clipping)."""
    def __init__(self, *a):
        super().__init__(*a); self.clips = []

    def pixel(self, x, y, c=1):
        if self.clips:
            x0, y0, x1, y1 = self.clips[-1]
            if not (x0 <= int(x) < x1 and y0 <= int(y) < y1): return
        super().pixel(x, y, c)

    def clip(self, x, y, w, h):  # nested clips intersect, as in ESPHome
        r = (x, y, x + w, y + h)
        if self.clips:
            o = self.clips[-1]; r = (max(r[0], o[0]), max(r[1], o[1]), min(r[2], o[2]), min(r[3], o[3]))
        self.clips.append(r)
    def unclip(self): self.clips.pop()


# ---- port of the firmware boot block ---------------------------------------------

def ez(f):
    f = max(0.0, min(1.0, f)); return f * f * (3 - 2 * f)

# Logo strokes in pixels of the 30x30 i_ha bitmap: two halves of the house from the
# middle of the base up to the roof peak, the trunk, two branches; nodes pop at their ends.
HOUSE_L = [(14, 29), (1, 29), (0, 28), (0, 14), (14, 0)]
HOUSE_R = [(15, 29), (28, 29), (29, 28), (29, 14), (15, 0)]
TRUNK = [(14, 29), (14, 12)]
BR_L = [(13, 27), (8, 22)]
BR_R = [(16, 22), (21, 17)]
NODES = [(14, 9), (7, 22), (22, 17)]
LX, LY = 0, 13          # logo position
SX, TX = 34, 47         # status icon slot and text column (5 px gap, like the System page)
ROWS = (18, 30, 42)


def stroke(d, pts, f, ox, oy):
    """Draw the first fraction f of a polyline; the tip moves in sub-pixel steps."""
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    left = sum(seg) * max(0.0, min(1.0, f))
    for (a, b), s in zip(zip(pts, pts[1:]), seg):
        if left <= 0: break
        k = min(1.0, left / s)
        d.line(ox + a[0], oy + a[1], ox + a[0] + (b[0] - a[0]) * k + 0.5, oy + a[1] + (b[1] - a[1]) * k + 0.5)
        left -= s


def boot(d, t, ev, L, page):
    """t: ms since the first frame. ev: ms when Wi-Fi / API / Bluetooth became ready
    (None = not yet). page(d): draws the normal page underneath for the hand-over.
    Returns False once the boot screen is over."""
    # Steps tick in order, each shown at least 700 ms; times follow from the events
    shown, done = [], []
    s = 3000
    for e in ev:
        shown.append(s)
        dn = None if e is None else max(e, s + 700)
        done.append(dn)
        if dn is None: break
        s = dn + 200
    all_done = len(done) == 3 and done[2] is not None
    end = max(6000, done[2] + 500) if all_done else (20000 if ev[0] is not None else None)
    if end is not None and t >= end + 500: return False
    wx = int(128 * ez((t - end) / 500)) if end is not None and t > end else 0
    if wx:
        d.clip(0, 0, wx, 64); page(d); d.unclip()
        d.clip(wx, 0, 128 - wx, 64)
        d.vline(wx, 0, 64)

    # 1. Power on: a line grows from the centre and opens like a shutter
    if t < 700:
        if t < 280:
            w = int(128 * ez(t / 280)); d.hline(64 - w // 2, 32, w)
        else:
            o = int(32 * ez((t - 280) / 420)); d.hline(0, 32 - o, 128); d.hline(0, 31 + o, 128)

    # 2. Logo: the house traces itself, the tree grows, nodes pop, then it fills solid
    if t >= 600:
        fy = LY + 30 - int(31 * ez((t - 2300) / 450))      # fill line, rising
        d.clip(0, 0, 128, max(0, fy))
        f = (t - 600) / 900
        stroke(d, HOUSE_L, f, LX, LY); stroke(d, HOUSE_R, f, LX, LY)
        f = (t - 1350) / 350
        stroke(d, TRUNK, f, LX, LY); stroke(d, [(15, 29), (15, 12)], f, LX, LY)
        stroke(d, BR_L, (t - 1650) / 220, LX, LY)
        stroke(d, BR_R, (t - 1800) / 220, LX, LY)
        for (nx, ny), t0 in zip(NODES, (1700, 1870, 2020)):
            a = t - t0
            if a >= 0:
                d.fcircle(LX + nx, LY + ny, 3 if a < 120 else 2)          # pop with overshoot
                if a < 260: d.circle(LX + nx, LY + ny, 3 + int(3 * ez(a / 260)))
        d.unclip()
        if fy < LY + 30:
            d.clip(0, max(0, fy), 128, 64 - max(0, fy)); d.image(LX, LY, "i_ha"); d.unclip()
            if fy > LY: d.hline(LX, fy, 30)
        # Heartbeat ring from the top node while the steps run
        if t > 3200 and not all_done and (t - 3200) % 1800 < 500:
            a = (t - 3200) % 1800
            d.circle(LX + 14, LY + 9, 4 + int(9 * ez(a / 500)))

    # 3. Name types in, with a block cursor
    if t >= 2300:
        name = "Schupfa Box"
        n = min(len(name), (t - 2300) // 55)
        d.text(SX, 0, "f_mid", name[:n])
        if t < 3200 and (n < len(name) or (t // 200) % 2):
            d.frect(SX + d.width("f_mid", name[:n]) + 2 if n else SX, 3, 2, 11)

    # 4. Steps with real status: radio arcs while waiting, a check that draws itself
    labels = (L("Wi-Fi", "WLAN"), "Home Assistant", "Bluetooth")
    for i, s in enumerate(shown):
        if t < s: break
        y = ROWS[i]
        tw = int(81 * ez((t - s) / 300))
        if tw > 0: d.clip(TX, y, tw, 13); d.text(TX, y, "f_small", labels[i]); d.unclip()
        cx, cy = SX + 4, y + 7
        if done[i] is None or t < done[i]:
            k = ((t - s) // 140) % 5                       # arcs appear one by one
            for r in (2, 5, 8)[:min(3, k)]:
                for j in range(0, 91, 90 // (r * 2)):
                    a = j * math.pi / 180
                    d.pixel(SX + math.floor(r * math.cos(a) + 0.5), y + 11 - math.floor(r * math.sin(a) + 0.5))
            d.pixel(SX, y + 11)
        else:
            a = t - done[i]
            stroke(d, [(0, 4), (3, 7), (8, 1)], a / 220, SX, y + 1)
            if a < 280: d.circle(cx, cy, 4 + int(6 * ez(a / 280)))

    # 5. Progress bar: creeps while a step runs, jumps on to the third when it ticks
    if t >= 3000:
        p = 0.0
        for i, s in enumerate(shown):
            if t < s: break
            c = lambda u: 0.6 * (1 - math.exp(-(u - s) / 1500))
            if done[i] is None or t < done[i]: p += c(t)
            else: p += c(done[i]) + (1 - c(done[i])) * ez((t - done[i]) / 300)
        bw = int(120 * ez((t - 3000) / 300))
        d.rect(64 - bw // 2 - 2, 58, bw + 4, 6)
        fw = int(120 * p / 3)
        if fw and bw >= 120:
            d.frect(4, 60, fw, 2)
            sx = 4 + (t // 25) % 160 - 20                  # shimmer runs over the fill
            for x in range(max(4, sx), min(4 + fw, sx + 3)): d.vline(x, 60, 2, 0)

    if wx: d.unclip()
    return True


# ---- preview ------------------------------------------------------------------------

def render(fonts, images, ev, lang, ms, step=40, scale=4, case=None):
    L = lambda en, de: de if lang == "de" else en
    st = {"P": 4.82, "E": 18.4, "bt": "Connected", "page": "live", "lang": lang, "hist": day_history()}  # same values as the page renders
    frames = []
    for t in range(0, ms, step):
        d = ClipDisplay(fonts, images)
        if not boot(d, t, ev, L, lambda dd: page_frame(dd, t, st)):
            page_frame(d, t, st)
        im = d.png(scale)
        frames.append(im if case is None else case(im))
    return frames


def in_case(scale):
    """Put the panel into a dark plate with the window cut, like on the box."""
    pad, win = 40, (W * scale, H * scale)
    def f(im):
        bg = Image.new("RGB", (win[0] + 2 * pad, win[1] + 2 * pad), (21, 30, 52))
        glow = im.convert("RGB")
        r, g, b = glow.split()
        glow = Image.merge("RGB", (r.point(lambda v: v * 0.55), g.point(lambda v: v * 0.85), b))  # OLED cyan-white
        bg.paste((8, 10, 14), (pad - 6, pad - 6, pad + win[0] + 6, pad + win[1] + 6))
        bg.paste(glow, (pad, pad))
        return bg
    return f


if __name__ == "__main__":
    fonts, images = parse_main(sys.argv[1])
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    lang = sys.argv[3] if len(sys.argv) > 3 else "en"
    ev = (3200, 4600, 5400)                     # typical: Wi-Fi, Home Assistant, Bluetooth (ms)
    fr = render(fonts, images, ev, lang, 8000)
    fr += [fr[-1]] * 25
    fr[0].save(out / f"boot-{lang}.webp", save_all=True, append_images=fr[1:], duration=40, loop=0, lossless=True)
    fr[0].convert("P").save(out / f"boot-{lang}.gif", save_all=True, append_images=[f.convert("P") for f in fr[1:]], duration=40, loop=0)
    cs = render(fonts, images, ev, lang, 8000, scale=4, case=in_case(4))
    cs += [cs[-1]] * 25
    cs[0].save(out / f"boot-{lang}-case.webp", save_all=True, append_images=cs[1:], duration=40, loop=0, quality=92)
    for t in (300, 1000, 1900, 2700, 3600, 5000, 6200, 6700):
        d = ClipDisplay(fonts, images)
        L = lambda en, de: de if lang == "de" else en
        boot(d, t, ev, L, lambda dd: page_frame(dd, t, {"bt": "Night mode", "phase": "asleep", "page": "moon", "E": 5.3, "lang": lang}))
        d.png(4).save(out / f"boot-{lang}-{t:05d}.png")
