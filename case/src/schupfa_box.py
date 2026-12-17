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
BZ = 4.5                         # lower PCB edge (USB end) above outer bottom
PL, PW = 48.26, 27.94            # ESP32 DevKitC PCB (without module overhang)
PB = Y - W - 3.3 - 1.0           # PCB back face: tallest part 3.3 + 1.0 air to the back wall
PF = PB - 1.6                    # PCB front face (pin side)
out = sys.argv[1]


def XZ():
    """Workplane in the front plane: local x = X, local y = Z, extrude(-d) goes +Y."""
    return cq.Workplane("XZ")


# ---------- body ----------
body = XZ().rect(X, Z, centered=False).extrude(-(Y - FT)).translate((0, FT, 0)).edges("|Y").fillet(R)
inner = XZ().rect(X - 2 * W, Z - 2 * W, centered=False).extrude(-(Y - FT - W)).translate((W, FT, W)).edges("|Y").fillet(1.2)
body = body.cut(inner)
BOSS = [(5, 5), (X - 5, 5), (5, Z - 5), (X - 5, Z - 5)]
NUT_W, NUT_C, NUT_T = 5.8, 3.3, 2.7   # M3 nut slot: width (nut 5.5 across flats), closed end from the axis (corners 3.18), thickness (nut 2.4)
NUT_Y = FT + 3.2                       # front face of the slot: 3.2 mm of post in front of the nut
for (x, z) in BOSS:
    b = XZ().center(x, z).circle(3.4).extrude(-8).translate((0, FT, 0))
    # support cone under the post (the body prints on its back wall, so the post would start in mid-air):
    # it runs at about 45 degrees into the corner of the walls, so every layer rests on the one below
    ccx, ccz = (2.0 if x < X / 2 else X - 2.0), (2.0 if z < Z / 2 else Z - 2.0)
    b = b.union(XZ().center(x, z).circle(3.4).workplane(offset=-7.5)
                .center(ccx - x, ccz - z).circle(0.9).loft()
                .translate((0, FT + 8, 0)))
    # fill the corner between boss and walls completely (no slit for the slicer)
    cx0, cx1 = (W - 0.5, x) if x < X / 2 else (x, X - W + 0.5)
    cz0, cz1 = (W - 0.5, z) if z < Z / 2 else (z, Z - W + 0.5)
    b = b.union(cq.Workplane("XY").box(cx1 - cx0, 8, cz1 - cz0, centered=False).translate((cx0, FT, cz0)))
    body = body.union(b)
    body = body.cut(XZ().center(x, z).circle(1.7).extrude(-10.6).translate((0, FT - 0.1, 0)))       # M3 clearance, room for the screw tip
    # M3 nut slot, open towards the inside of the box: the nut slides in sideways (flats up and down),
    # is held front and back, cannot turn, and the screw from the front pulls it against the front face.
    sx = 1 if x < X / 2 else -1                                   # direction to the inside
    x0, x1 = sorted((x - sx * NUT_C, x + sx * 6.0))
    body = body.cut(cq.Workplane("XY").box(x1 - x0, NUT_T, NUT_W, centered=False).translate((x0, NUT_Y, z - NUT_W / 2)))
# USB-C opening in the bottom: receptacle sits on the wall side of the upside-down board
body = body.cut(cq.Workplane("XY").center(X / 2, PB + 1.6).rect(13.5, 7.6).extrude(W + 2).translate((0, 0, -1)).edges("|Z").fillet(2.5))
# SMA bulkhead hole, right side, in front of the pin tips
body = body.cut(cq.Workplane("YZ").center(8.5, 20).circle(3.3).extrude(W + 2).translate((X - W - 1, 0, 0)))
# side vents: the warm parts of the board face the wall, the warm air rises behind the board into the
# empty space above it and leaves through five louvres in each side (fresh air comes in through the
# honeycomb and the USB opening). Centred in the depth; upright with round ends when printed, no bridges.
SV_L, SV_W = 15.0, 1.6                                    # louvre length (front to back) and height
SV_Z = [62.0 + 4.0 * k for k in range(5)]                 # above the board, below the corner posts
for xw in (-1.0, X - W - 1.0):
    for z in SV_Z:
        body = body.cut(cq.Workplane("YZ").center(Y / 2, z).slot2D(SV_L, SV_W).extrude(W + 2).translate((xw, 0, 0)))
# guide ribs along the PCB edges
for xr in (W, X - W - 1.8):
    body = body.union(cq.Workplane("XY").box(1.8, (Y - W) - (PF - 0.3), 40, centered=False).translate((xr, PF - 0.3, BZ + 8)))
# stops below and above the PCB (take the force of plugging/unplugging USB)
for (x0, x1) in ((W - 0.2, 9.0), (X - 9.0, X - W + 0.2)):
    body = body.union(cq.Workplane("XY").box(x1 - x0, (Y - W + 0.2) - (PF - 0.3), BZ - W + 0.2, centered=False).translate((x0, PF - 0.3, W - 0.2)))
for (x0, x1) in ((W - 0.2, 8.6), (X - 8.6, X - W + 0.2)):
    body = body.union(cq.Workplane("XY").box(x1 - x0, (Y - W + 0.2) - (PF - 0.3), 2.8, centered=False).translate((x0, PF - 0.3, BZ + PL + 0.45)))
# wall mounting: two countersunk holes near the top (screw head inside), for 3-3.5 mm wood screws
for x in (9.0, X - 9.0):
    body = body.cut(XZ().center(x, 82).circle(1.9).extrude(-W - 2).translate((0, Y - W - 1, 0)))
    body = body.cut(XZ().center(x, 82).circle(3.7).workplane(offset=-1.8).circle(1.9).loft().translate((0, Y - W - 0.01, 0)))

# ---------- front plate ----------
fp = XZ().rect(X, Z, centered=False).extrude(-FT).edges("|Y").fillet(R)
fp = fp.faces("<Y").edges().fillet(0.8)
wcx, wcz = X / 2, Z - 26.5                      # display window centre
fp = fp.cut(XZ().center(wcx, wcz).rect(23, 12.5).extrude(-FT - 2).translate((0, -1, 0)))
fp = fp.cut(XZ().workplane(offset=0.01).center(wcx, wcz).rect(24.8, 14.3).workplane(offset=-0.9).rect(23, 12.5).loft())
OH = [(wcx + dx, wcz + dz) for dx in (-11.9, 11.9) for dz in (-11.65, 11.65)]   # OLED mounting holes
for (x, z) in OH:      # stand-offs: glass thickness 1.45 mm
    fp = fp.union(XZ().center(x, z).circle(2.0).extrude(-1.45).translate((0, FT, 0)))
for (x, z) in OH:      # M2 countersunk
    fp = fp.cut(XZ().center(x, z).circle(1.15).extrude(-FT - 3).translate((0, -1, 0)))
    fp = fp.cut(XZ().workplane(offset=0.01).center(x, z).circle(2.0).workplane(offset=-0.95).circle(1.15).loft())
for (x, z) in BOSS:    # M3 countersunk
    fp = fp.cut(XZ().center(x, z).circle(1.7).extrude(-FT - 2).translate((0, -1, 0)))
    fp = fp.cut(XZ().workplane(offset=0.01).center(x, z).circle(3.1).workplane(offset=-1.45).circle(1.7).loft())
# pocket for the four solder joints of the OLED pin header (they stand taller than the glass)
fp = fp.cut(XZ().center(wcx, wcz + 12.4).rect(11.6, 4.6).extrude(-1.01).translate((0, FT - 1.0, 0)))
# centring lip (side middles only, clear of the corner bosses)
for (x0, z0, dx, dz) in [(W + 0.25, 30, 1.2, Z - 42), (X - W - 0.25 - 1.2, 30, 1.2, Z - 42),
                         (12, W + 0.25, X - 24, 1.2), (12, Z - W - 0.25 - 1.2, X - 24, 1.2)]:
    fp = fp.union(cq.Workplane("XY").box(dx, 1.8, dz, centered=False).translate((x0, FT, z0)))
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
LOGO_Z = (vent_top + wcz - 7.15) / 2     # centred between the vent and the display window bevel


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

kw = dict(tolerance=0.02, angularTolerance=0.1)
cq.exporters.export(body, f"{out}/body.stl", **kw)
cq.exporters.export(fp, f"{out}/front.stl", **kw)
# print orientation: body with the back wall on the bed, front with the visible face on the bed
cq.exporters.export(body.rotate((0, 0, 0), (1, 0, 0), -90), f"{out}/print_body.stl", **kw)
cq.exporters.export(fp.rotate((0, 0, 0), (1, 0, 0), 90), f"{out}/print_front.stl", **kw)
print("cells", len(cells), "rows", j, "logo z %.2f" % LOGO_Z, "valid", body.val().isValid(), fp.val().isValid())
