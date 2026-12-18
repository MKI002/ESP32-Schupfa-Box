"""Schupfa-Box wall case, print-ready (CadQuery 2.x). Units: mm.

Axes: front face y = 0, wall side y = Y, bottom z = 0.
Usage: python3 schupfa_box.py <output-dir>   (needs: pip install cadquery svgelements)
Writes body.stl / front.stl (assembled orientation) and
print_body.stl / print_front.stl (print orientation).
"""
import cadquery as cq, math, sys

X, Y, Z = 36.0, 32.0, 95.0      # outer size
R = 3.0                          # corner radius
W = 2.0                          # wall thickness
FT = 2.2                         # front plate thickness
out = sys.argv[1]

# ---- ESP32 DevKitC, mounted upside down: components towards the wall, pins towards the front ----
PL, PW = 48.3, 27.94             # PCB length and width (19 pins a side, rows 25.4 mm apart)
PT, PH = 1.6, 3.3                # PCB thickness, tallest part on the component side (USB-C shell, module can)
BZ = 4.5                         # lower PCB edge (USB end) above the outer bottom
PB = Y - W - PH - 1.0            # PCB back face: 1.0 mm of air between the tallest part and the back wall
PF = PB - PT                     # PCB front face (pin side)
PLAY = 0.3                       # play of the board towards the front and towards the back

# ---- 0.96" OLED module, 4 pins, marked JMD0.96D-1: PCB 25.6 x 25.9 mm ----
# (the wider 27.3 x 27.8 mm module has its holes 23.8 x 23.3 apart: change OHX, OHZ for that one)
OHX, OHZ = 22.2, 22.4            # mounting holes, centre to centre
OAZ = 2.0                        # the lit area sits this much above the centre of the hole pattern
OSO = 1.7                        # stand-off height: glass 1.45 mm plus a little air, the screws never press on it
WW, WH, WB = 23.0, 11.9, 0.5     # display window (lit area 21.74 x 10.86) and its bevel


def XZ():
    """Workplane in the front plane: local x = X, local y = Z, extrude(-d) goes +Y."""
    return cq.Workplane("XZ")


def mirrored(solid, mx, mz):
    """Copy of a solid built for the lower left corner in one of the other corners."""
    if mx:
        solid = solid.mirror("YZ", (X / 2, 0, 0))
    if mz:
        solid = solid.mirror("XY", (0, 0, Z / 2))
    return solid


# ---------- body ----------
body = XZ().rect(X, Z, centered=False).extrude(-(Y - FT)).translate((0, FT, 0)).edges("|Y").fillet(R)
body = body.faces(">Y").edges().chamfer(0.4)          # the edge on the print bed
inner = XZ().rect(X - 2 * W, Z - 2 * W, centered=False).extrude(-(Y - FT - W)).translate((W, FT, W)).edges("|Y").fillet(1.2)
body = body.cut(inner)

# Corner posts with a captive M3 nut. Built once for the lower left corner, mirrored into the others.
BI = 5.3                               # screw axis from the outer faces
BOSS = [(BI, BI), (X - BI, BI), (BI, Z - BI), (X - BI, Z - BI)]
POST_E, POST_R, POST_D = BI + 3.9, 3.0, 8.0   # post: inner edge, corner radius, depth behind the front plate
NUT_W, NUT_C, NUT_T = 5.8, 3.3, 2.8   # M3 nut slot: width (nut 5.5 across flats), closed end from the axis (corners 3.18), thickness (nut 2.4)
NUT_Y = FT + 2.6                       # front face of the slot: 2.6 mm of post in front of the nut, an M3 x 8 screw goes right through the nut
CONE_D = 8.5                           # length of the support under the post
c0 = W - 0.5                           # the post starts inside the walls
k45 = POST_R * (1 - math.sqrt(0.5))
post = (XZ().moveTo(c0, c0).lineTo(POST_E, c0).lineTo(POST_E, POST_E - POST_R)
        .threePointArc((POST_E - k45, POST_E - k45), (POST_E - POST_R, POST_E)).lineTo(c0, POST_E).close()
        .extrude(-POST_D).translate((0, FT, 0)))
# Support under the post (the body prints on its back wall, so the post would start in mid-air):
# the outline of the post shrinks into the corner of the walls at about 45 degrees, every layer rests on the one below.
arc = [(POST_E - POST_R + POST_R * math.cos(t), POST_E - POST_R + POST_R * math.sin(t))
       for t in [math.radians(a) for a in range(0, 91, 10)]]
outline = [(c0, c0), (POST_E, c0)] + arc + [(c0, POST_E)]
tip = [(c0 + (x - c0) * 0.1, c0 + (z - c0) * 0.1) for (x, z) in outline]
wire = lambda pts, y: cq.Wire.makePolygon([cq.Vector(x, y, z) for (x, z) in pts], close=True)
post = post.union(cq.Workplane("XY").add(cq.Solid.makeLoft([wire(outline, FT + POST_D), wire(tip, FT + POST_D + CONE_D)], True)))
# M3 clearance, ends inside the post behind the nut (room for an M3 x 8 or M3 x 10 screw)
post_cut = XZ().center(BI, BI).circle(1.7).extrude(-8.3).translate((0, FT - 0.1, 0))
# M3 nut slot, open towards the inside of the box: the nut slides in sideways (flats up and down) until it
# touches the side wall, which puts it right behind the hole. It is held front and back, cannot turn, and the
# screw from the front pulls it against the front face. A 1 mm wall of the post closes the slot on the far side.
post_cut = post_cut.union(cq.Workplane("XY").box(POST_E + 1 - (BI - NUT_C), NUT_T, NUT_W, centered=False)
                          .translate((BI - NUT_C, NUT_Y, BI - NUT_W / 2)))
# One layer closes the screw hole above the nut slot, so the roof of the slot prints as a clean bridge.
# The screw pushes through it on first assembly.
skin = XZ().center(BI, BI).circle(1.75).extrude(-0.2).translate((0, NUT_Y - 0.2, 0))
for (x, z) in BOSS:
    mx, mz = x > X / 2, z > Z / 2
    body = body.union(mirrored(post, mx, mz)).cut(mirrored(post_cut, mx, mz)).union(mirrored(skin, mx, mz))
# USB-C opening in the bottom: the receptacle sits on the wall side of the upside-down board. The opening runs up
# to the PCB edge, so the moulded grip of the plug can go all the way to the receptacle.
body = body.cut(cq.Workplane("XY").center(X / 2, PB + 1.6).rect(13.5, 7.6).extrude(BZ + 1).translate((0, 0, -1)).edges("|Z").fillet(2.5))
# SMA bulkhead hole, right side, in front of the pin tips. The hole lies on its side when printed, so it gets
# a small flat roof (teardrop) instead of a sagging arc; the washer and the nut cover it.
SMA_Y, SMA_Z, SMA_R = 8.5, 20.0, 3.35
q = SMA_R * math.sqrt(0.5)
sma = cq.Workplane("YZ").center(SMA_Y, SMA_Z).circle(SMA_R).extrude(W + 2)
sma = sma.union(cq.Workplane("YZ").polyline([(SMA_Y - q, SMA_Z + q), (SMA_Y - SMA_R - 0.45, SMA_Z + 0.8),
                                             (SMA_Y - SMA_R - 0.45, SMA_Z - 0.8), (SMA_Y - q, SMA_Z - q)]).close().extrude(W + 2))
body = body.cut(sma.translate((X - W - 1, 0, 0)))
# side vents: the warm parts of the board face the wall, the warm air rises behind the board into the
# empty space above it and leaves through five louvres in each side (fresh air comes in through the
# honeycomb and the USB opening). Centred in the depth; upright with round ends when printed, no bridges.
SV_L, SV_W = 15.0, 1.6                                    # louvre length (front to back) and height
SV_Z = [62.0 + 4.0 * k for k in range(5)]                 # above the board, below the corner posts
for xw in (-1.0, X - W - 1.0):
    for z in SV_Z:
        body = body.cut(cq.Workplane("YZ").center(Y / 2, z).slot2D(SV_L, SV_W).extrude(W + 2).translate((xw, 0, 0)))
# guide ribs along the PCB edges
RT = (X - 2 * W - PW) / 2 - 0.5                          # 0.5 mm play on each side of the board
for xr in (W, X - W - RT):
    body = body.union(cq.Workplane("XY").box(RT, (Y - W) - (PF - 0.3), PL - 8.3, centered=False).translate((xr, PF - 0.3, BZ + 8)))
# stops below and above the PCB (take the force of plugging/unplugging USB); the board stands on the lower
# ones, the upper ones leave 1 mm because clones differ a little in length
for (x0, x1) in ((W - 0.2, 9.0), (X - 9.0, X - W + 0.2)):
    body = body.union(cq.Workplane("XY").box(x1 - x0, (Y - W + 0.2) - (PF - 0.3), BZ - W + 0.2, centered=False).translate((x0, PF - 0.3, W - 0.2)))
for (x0, x1) in ((W - 0.2, 8.6), (X - 8.6, X - W + 0.2)):
    body = body.union(cq.Workplane("XY").box(x1 - x0, (Y - W + 0.2) - (PF - 0.3), 2.8, centered=False).translate((x0, PF - 0.3, BZ + PL + 1.0)))
# Rests on the back wall: the metal can of the module and the USB-C shell lean against them, so the board
# cannot move towards the wall, and the air gap behind the board stays open around them.
# The two pillars of the front plate hold the board from the other side.
RY = PB + PH + PLAY - 0.1                                # the tallest part ends at PB + PH
for (x0, x1, z0, z1) in ((X / 2 - 6, X / 2 - 4, BZ + PL - 17.5, BZ + PL - 7.5), (X / 2 + 4, X / 2 + 6, BZ + PL - 17.5, BZ + PL - 7.5),
                         (X / 2 - 3.5, X / 2 + 3.5, BZ + 1.0, BZ + 6.5)):
    body = body.union(cq.Workplane("XY").box(x1 - x0, Y - W + 0.1 - RY, z1 - z0, centered=False).translate((x0, RY, z0)))
# wall mounting: two countersunk holes near the top (screw head inside), for 3-3.5 mm wood screws.
# Low enough that head and screwdriver pass the upper corner posts.
WALL_X, WALL_Z = 9.0, 80.0
for x in (WALL_X, X - WALL_X):
    body = body.cut(XZ().center(x, WALL_Z).circle(1.9).extrude(-W - 2).translate((0, Y - W - 1, 0)))
    body = body.cut(XZ().center(x, WALL_Z).circle(3.7).workplane(offset=-1.8).circle(1.9).loft().translate((0, Y - W - 0.01, 0)))

# ---------- front plate ----------
fp = XZ().rect(X, Z, centered=False).extrude(-FT).edges("|Y").fillet(R)
fp = fp.faces("<Y").edges().chamfer(0.6)        # visible edge; it lies on the print bed, a chamfer prints cleanly there
wcx, wcz = X / 2, Z - 26.5                      # display window centre = centre of the lit area
fp = fp.cut(XZ().center(wcx, wcz).rect(WW, WH).extrude(-FT - 2).translate((0, -1, 0)))
fp = fp.cut(XZ().workplane(offset=0.01).center(wcx, wcz).rect(WW + 2 * WB, WH + 2 * WB).workplane(offset=-WB).rect(WW, WH).loft())
ocz = wcz - OAZ                                 # centre of the OLED hole pattern
OH = [(wcx + dx, ocz + dz) for dx in (-OHX / 2, OHX / 2) for dz in (-OHZ / 2, OHZ / 2)]   # OLED mounting holes
for (x, z) in OH:      # stand-offs under the OLED board, open towards the glass so they can never sit on its edge
    s_ = 1 if z > ocz else -1
    so = XZ().center(x, z).circle(2.3).extrude(-OSO).translate((0, FT, 0))
    so = so.cut(cq.Workplane("XY").box(6, OSO + 1, 3, centered=False).translate((x - 3, FT - 0.5, z - s_ * 0.5 - (3 if s_ > 0 else 0))))
    fp = fp.union(so)
for (x, z) in OH:      # M2 countersunk
    fp = fp.cut(XZ().center(x, z).circle(1.25).extrude(-FT - 3).translate((0, -1, 0)))
    fp = fp.cut(XZ().workplane(offset=0.01).center(x, z).circle(2.05).workplane(offset=-0.81).circle(1.25).loft())
for (x, z) in BOSS:    # M3 countersunk
    fp = fp.cut(XZ().center(x, z).circle(1.7).extrude(-FT - 2).translate((0, -1, 0)))
    fp = fp.cut(XZ().workplane(offset=0.01).center(x, z).circle(3.1).workplane(offset=-1.41).circle(1.7).loft())
# pocket for the four pin ends of the OLED header (they stand taller than the glass)
fp = fp.cut(XZ().center(wcx, ocz + OHZ / 2 + 0.65).rect(12.4, 4.2).extrude(-1.01).translate((0, FT - 1.0, 0)))
# centring lip (side middles only, clear of the corner posts and of the OLED)
for (x0, z0, dx, dz) in [(W + 0.25, 30, 1.2, 28), (X - W - 0.25 - 1.2, 30, 1.2, 28),
                         (12, W + 0.25, X - 24, 1.2), (12, Z - W - 0.25 - 1.2, X - 24, 1.2)]:
    fp = fp.union(cq.Workplane("XY").box(dx, 1.8, dz, centered=False).translate((x0, FT, z0)))
# Two pillars press on the bare middle of the ESP32 board (between the pin rows) when the front is screwed on.
# Together with the rests on the back wall they hold the board; the lower one stands between the USB-C legs.
PIL_H = PF - PLAY - FT
PILLARS = [(X / 2, 5.85, 8.0, 4.8, 0.15), (X / 2, 45.0, 8.0, 4.5, 0.0)]      # x, z, base width, base height, tip offset in z
for (x, z, bw, bh, dz) in PILLARS:
    fp = fp.union(XZ().center(x, z).rect(bw, bh).workplane(offset=-PIL_H).center(0, dz).rect(5.0, 2.4).loft().translate((0, FT, 0)))
# honeycomb vent: 5 mm across flats, 1.2 mm webs, pointy-top hexagons
flat, web = 5.0, 1.2
r = flat / math.sqrt(3); px = flat + web; py = px * math.sqrt(3) / 2
cx = X / 2; z0, z1 = 9.5, 37.5; cells = []; j = 0      # five rows, the logo sits above them
while True:
    z = z0 + r + j * py
    if z + r > z1:
        break
    for i in range(-6, 7):
        x = cx + i * px + (px / 2 if j % 2 else 0)
        if abs(x - cx) + flat / 2 <= 13.3:
            cells.append((x, z))
    j += 1
hx = XZ()
for (x, z) in cells:
    pts = [(x + r * math.cos(math.radians(90 + 60 * k)), z + r * math.sin(math.radians(90 + 60 * k))) for k in range(6)]
    hx = hx.polyline(pts).close()
fp = fp.cut(hx.extrude(-FT - 2).translate((0, -1, 0)))
# Home Assistant logo, engraved into the visible face between vent and display.
# Current logo (house with the node tree), path from Simple Icons (CC0), 24 x 24 units.
HA_PATH = ("M22.939 10.627 13.061.749a1.505 1.505 0 0 0-2.121 0l-9.879 9.878C.478 11.21 0 12.363 0 13.187v9c0 "
           ".826.675 1.5 1.5 1.5h9.227l-4.063-4.062a2.034 2.034 0 0 1-.664.113c-1.13 0-2.05-.92-2.05-2.05s.92-2.05 "
           "2.05-2.05 2.05.92 2.05 2.05c0 .233-.041.456-.113.665l3.163 3.163V9.928a2.05 2.05 0 0 1-1.15-1.84c0-1.13"
           ".92-2.05 2.05-2.05s2.05.92 2.05 2.05a2.05 2.05 0 0 1-1.15 1.84v8.127l3.146-3.146A2.051 2.051 0 0 1 18 "
           "12.239c1.13 0 2.05.92 2.05 2.05s-.92 2.05-2.05 2.05c-.25 0-.488-.047-.709-.13L12.9 20.602v3.088h9.6c.825 "
           "0 1.5-.675 1.5-1.5v-9c0-.825-.477-1.977-1.061-2.561z")
LOGO_W, LOGO_D = 16.0, 0.6               # width on the plate, engraving depth (3 layers of 0.2 mm)
vent_top = max(z for _, z in cells) + r
LOGO_Z = (vent_top + wcz - WH / 2 - WB) / 2     # centred between the vent and the display window bevel


def svg_outline(d, step=0.05):
    from svgelements import Path, Move
    pts = []
    for seg in Path(d):
        if isinstance(seg, Move):
            continue
        n = max(2, int(seg.length() / step))
        pts += [(seg.point(i / n).x, seg.point(i / n).y) for i in range(1, n + 1)]
    return pts


lp = svg_outline(HA_PATH)
k = LOGO_W / 24.0
y0, y1 = min(p[1] for p in lp), max(p[1] for p in lp)
lp = [(cx + (x - 12.0) * k, LOGO_Z + ((y0 + y1) / 2 - y) * k) for (x, y) in lp]       # SVG y points down
dedup = [lp[0]] + [b for a, b in zip(lp, lp[1:]) if math.dist(a, b) > 1e-4]
logo = XZ().polyline(dedup).close().extrude(-LOGO_D - 1).translate((0, -1, 0))
fp = fp.cut(logo)

# Optional inlay for a two-colour logo: printed in a second colour (white) and pressed into the engraved house,
# the node tree of the plate stays blue. Same plate for both, so an already printed front plate takes it too.
INLAY_PLAY = (0.10, 0.16)                # gap to the pocket wall on every side: a snug inlay and an easier spare
INLAY_DX = 19.0                          # the spare lies next to the first one on the bed
from shapely.geometry import Polygon     # noqa: E402


def inlay(play):
    def layer(gap, y0, y1):
        ring = Polygon(dedup).buffer(0).buffer(-gap, join_style=2).buffer(-0.3).buffer(0.3).simplify(0.002)   # blunt tips r 0.3
        return XZ().polyline(list(ring.exterior.coords)[:-1]).close().extrude(-(y1 - y0)).translate((0, y0, 0))
    # the last layer (the side that goes in first) is 0.1 smaller all round, a lead-in for pressing
    return layer(play, 0, LOGO_D - 0.2).union(layer(play + 0.1, LOGO_D - 0.2, LOGO_D))


inlay_fit = inlay(INLAY_PLAY[0])
inlays = inlay_fit.union(inlay(INLAY_PLAY[1]).translate((INLAY_DX, 0, 0)))

kw = dict(tolerance=0.02, angularTolerance=0.1)
cq.exporters.export(body, f"{out}/body.stl", **kw)
cq.exporters.export(fp, f"{out}/front.stl", **kw)
# print orientation: body with the back wall on the bed, front with the visible face on the bed
cq.exporters.export(body.rotate((0, 0, 0), (1, 0, 0), -90), f"{out}/print_body.stl", **kw)
cq.exporters.export(fp.rotate((0, 0, 0), (1, 0, 0), 90), f"{out}/print_front.stl", **kw)
# the logo inlay: in place on the plate (for the renders) and both copies with the visible face on the bed
cq.exporters.export(inlay_fit, f"{out}/inlay.stl", **kw)
cq.exporters.export(inlays.rotate((0, 0, 0), (1, 0, 0), 90), f"{out}/print_inlay.stl", **kw)
print("cells", len(cells), "rows", j, "logo z %.2f" % LOGO_Z, "valid", body.val().isValid(), fp.val().isValid(), inlays.val().isValid())
