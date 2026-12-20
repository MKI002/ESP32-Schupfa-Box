"""Render the Records page and the fireworks for a new record (firmware/records.h and
the display lambda in firmware/schupfa-box.yaml; keep both in sync).

Usage:  python docs/display/render_records.py <main.cpp> <out_dir> [en|de]
"""
import math, sys
from pathlib import Path
from render_display import parse_main, lr
from render_boot import ClipDisplay

ease = lambda f: (lambda f: f * f * (3 - 2 * f))(max(0.0, min(1.0, f)))
rnd = lambda v: math.floor(v + 0.5)
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MEN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MDE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
# the sample values of the demo switch
DEMO = dict(peak_kw=9.11, peak_day=20140623, day_kwh=89.9, day_day=20140622, month_kwh=41.3, month_day=20260607, today=36.2)


def fdate(d, year, DE):
    y, m, dd = d // 10000, d // 100 % 100, d % 100
    if d <= 0: return "--"
    if DE: return "%d.%d.%d" % (dd, m, y) if year else "%d.%d." % (dd, m)
    return "%d %s %d" % (dd, MON[(m + 11) % 12], y) if year else "%d %s" % (dd, MON[(m + 11) % 12])


TROPHY = (".#########.", "#.#######.#", "#.#######.#", ".#.#####.#.", "...#####...",
          "....###....", ".....#.....", ".....#.....", "...#####...", "..#######..")


def rec(d, ox, a, v, DE):
    L = lambda en, de: de if DE else en
    dec = (lambda b: b.replace(".", ",")) if DE else (lambda b: b)
    today = v["today"]
    cx, cy = ox + 26, 32
    best = v["day_kwh"] if v["day_kwh"] > 0 else math.nan
    has = not math.isnan(today) and not math.isnan(best)
    f = max(0.0, min(1.0, today / best)) if has else 0
    u = max(0.0, min(1.0, (a - 150) / 1100.0))
    sw = f * (1 - (1 - u) ** 3)
    for dg in range(0, 360, 9):
        an = dg * 0.0174533
        d.pixel(cx + lr(math.sin(an) * 21), cy - lr(math.cos(an) * 21))
    if sw > 0:
        ro = 23 + (1 if f >= 1 and u >= 1 and a % 2000 < 260 else 0)
        end = sw * 6.28319
        an = 0.0
        while an <= end:
            for rr in range(19, ro + 1): d.pixel(cx + lr(math.sin(an) * rr), cy - lr(math.cos(an) * rr))
            an += 0.02
        d.fcircle(cx, cy - 21, 2)
        d.fcircle(cx + lr(math.sin(end) * 21), cy - lr(math.cos(end) * 21), 2)
        if u >= 1 and a >= 1250:
            gt = (a - 1250) % 4000
            if gt < 700:
                ga = end * gt / 700.0
                an = ga - 0.07
                while an <= ga + 0.07:
                    d.pixel(cx + lr(math.sin(an) * 21), cy - lr(math.cos(an) * 21), 0)
                    an += 0.02
    d.text(cx, cy + 1, "f_mid", "%.0f %%" % (100 * sw) if has else "--", "bc")
    d.text(cx, cy + 12, "f_small", L("today", "heute"), "bc")
    for ty, row in enumerate(TROPHY):
        for tx, ch in enumerate(row):
            if ch == "#": d.pixel(ox + 53 + tx, 3 + ty)
    d.text(ox + 67, 2, "f_small", L("Best day", "Bester Tag"))
    ru = max(0.0, min(1.0, (a - 300) / 500.0)); w = ru - 1
    dy = lr(8 * (-2.70158 * w ** 3 - 1.70158 * w * w))
    b = dec("%.1f" % v["day_kwh"]) if v["day_kwh"] > 0 else "--"
    fv = "f_big" if v["day_kwh"] < 100 else "f_mid"
    wn = d.width(fv, b)
    d.clip(ox + 53, 14, 72, 22)
    d.text(ox + 53, 33 + dy, fv, b, "bl")
    d.text(ox + 55 + wn, 33 + dy, "f_small", "kWh", "bl")
    d.unclip()
    d.text(ox + 53, 45, "f_small", fdate(v["day_day"], True, DE), "bl")
    for x in range(53, 125, 2): d.pixel(ox + x, 49)
    d.text(ox + 53, 60, "f_small", L("Peak", "Spitze"), "bl")
    d.text(ox + 124, 60, "f_small", dec("%.2f kW" % v["peak_kw"]) if v["peak_kw"] > 0 else "-- kW", "br")


RK = ((0, 30, 13, 16), (420, 98, 10, 18), (950, 64, 7, 20), (2500, 16, 12, 14), (2950, 112, 14, 16), (3500, 60, 8, 18))


def fw(d, a, kind, v, DE):
    L = lambda en, de: de if DE else en
    dec = (lambda b: b.replace(".", ",")) if DE else (lambda b: b)
    for r, (l0, bx0, by0, n) in enumerate(RK):
        s = a - l0
        if s < 0: continue
        if s < 650:
            def yat(m):
                u = max(0.0, m / 650.0); u = 1 - (1 - u) ** 3; return 64 - (64 - by0) * u
            wob = 1.2 * math.sin(s / 90.0 + r)
            d.line(bx0 + wob, yat(s), bx0 + wob * 0.5, yat(s - 90))
            d.pixel(int(bx0), int(yat(s - 160)))
            continue
        b = s - 650
        if b > 1700: continue
        if b < 110: d.fcircle(int(bx0), int(by0), 2 + b // 40)
        bt = b / 1000.0
        for i in range(n):
            an = i * 6.28318 / n + r * 0.41
            sp = 19.0 + ((i * 7 + r * 3) % 5) * 2.0
            def at(tt):
                dd = sp * (1 - math.exp(-tt / 0.28))
                return bx0 + math.cos(an) * dd, by0 + math.sin(an) * dd * 0.85 + 9.0 * tt * tt
            x, y = at(bt)
            if b < 650:
                x2, y2 = at(max(0.0, bt - 0.09)); d.line(x2, y2, x, y)
            elif b < 1100:
                d.pixel(int(x), int(y)); d.pixel(int(x) + 1, int(y))
            elif ((b // 60 + i) % 3) != 0:
                d.pixel(int(x), int(y))
    o = ease((a - 900) / 420.0) * (1 - ease((a - 6000) / 400.0))
    if o <= 0: return
    hw = rnd(60 * o)
    d.frect(64 - hw, 19, 2 * hw, 30, 0); d.rect(64 - hw, 19, 2 * hw, 30)
    d.clip(65 - hw, 20, max(0, 2 * hw - 2), 28)
    if kind == 1: b = "%.2f kW %s" % (v["peak_kw"], L("peak", "Spitze"))
    elif kind == 2: b = "%.1f kWh %s" % (v["day_kwh"], L("in a day", "am Tag"))
    else:
        m = (v["month_day"] // 100 % 100 + 11) % 12
        b = "%.1f kWh %s %s" % (v["month_kwh"], L("in", "im"), MDE[m] if DE else MEN[m])
    lift = rnd(4 * (1 - ease((a - 1100) / 500.0)))
    d.text(64, 21 + lift, "f_mid", L("Best this month!", "Monatsrekord!") if kind == 3 else L("New record!", "Neuer Rekord!"), "tc")
    d.text(64, 35 + lift, "f_small", dec(b), "tc")
    d.unclip()


if __name__ == "__main__":
    from PIL import Image
    fonts, images = parse_main(sys.argv[1])
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    DE = (sys.argv[3] if len(sys.argv) > 3 else "en") == "de"
    def shots(fn, ms, name, keep=()):
        fr = []
        for a in range(0, ms, 40):
            d = ClipDisplay(fonts, images); fn(d, a); fr.append(d.png(4).convert("P"))
        fr[0].save(out / f"{name}.gif", save_all=True, append_images=fr[1:], duration=40, loop=0, optimize=True)
        for k in keep: fr[k // 40].convert("L").save(out / f"{name}-{k:05d}.png")
    lg = "de" if DE else "en"
    shots(lambda d, a: rec(d, 0, a, DEMO, DE), 6000, f"records-{lg}", (300, 900, 5000))
    fv = dict(DEMO, day_kwh=91.2, peak_kw=9.24, month_kwh=7.4, month_day=20261212)
    shots(lambda d, a: fw(d, a, 2, fv, DE), 6600, f"fireworks-{lg}", (500, 1000, 1500, 2200, 3300, 4300, 6200))
    shots(lambda d, a: fw(d, a, 3, fv, DE), 6600, f"fireworks-month-{lg}", (2200,))
    # README tile: the page fills up, then a new best day is celebrated
    shots(lambda d, a: rec(d, 0, a, DEMO, DE) if a < 5000 else fw(d, a - 5000, 2, fv, DE), 11600, f"anim-records{'-de' if DE else ''}")
