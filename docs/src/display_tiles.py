"""Frame the raw display renders (docs/display) as small device tiles at twice the real pixel size.
Usage: python3 display_tiles.py <docs/display> <output dir>
The tiles are 524 px wide and meant to be shown at width=262 (crisp on normal and HiDPI screens).
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
W, H, PAD = 524, 336, 6
BG, GLASS, EDGE, FG, SUB = (11, 18, 32), (0, 0, 0), (38, 50, 74), (232, 238, 247), (132, 146, 170)
def font(weight, size):
    for p in (f"/usr/share/fonts/opentype/inter/Inter-{weight}.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try: return ImageFont.truetype(p, size)
        except OSError: pass
    return ImageFont.load_default()
F1, F2 = font("SemiBold", 25), font("Regular", 21)
TILES = [("anim-boot.gif", "Boot", "after power-up"), ("anim-good-morning.gif", "Good morning", "first watts of the day"),
         ("anim-live.gif", "Live", "the sun on its bow"), ("anim-history.gif", "History", "last 6 hours"),
         ("anim-system.gif", "System", "network and links"), ("anim-records.gif", "Records", "best day and fireworks"),
         ("anim-night.gif", "Good night", "production is over"), ("anim-searching-sma.gif", "Searching", "no Bluetooth link yet"),
         ("anim-spot-finder.gif", "Spot finder", "find the best place"),
         ("setup-wifi-en.png", "First start", "English"), ("setup-wifi-de.png", "First start", "German")]
def base(title, sub):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle((PAD - 3, PAD - 3, PAD + 512 + 2, PAD + 256 + 2), fill=GLASS, outline=EDGE, width=2)
    d.text((PAD + 4, 282), title, font=F1, fill=FG)
    d.text((W - PAD - 4, 285), sub, font=F2, fill=SUB, anchor="ra")
    return im
for name, title, sub in TILES:
    src = Image.open(SRC / name); b = base(title, sub); frames = []; durs = []
    for i in range(getattr(src, "n_frames", 1)):
        src.seek(i); f = src.convert("L").resize((512, 256), Image.NEAREST)
        t = b.copy(); t.paste(f, (PAD, PAD)); frames.append(t); durs.append(src.info.get("duration", 80))
    if len(frames) == 1:
        frames[0].save(OUT / name, optimize=True)
    else:
        pal = frames[0].quantize(32, method=Image.MEDIANCUT, dither=Image.NONE)
        q = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
        q[0].save(OUT / name, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True)
    print(name, (OUT / name).stat().st_size // 1024, "KB")
