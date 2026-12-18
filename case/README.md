# Case

[← back to the overview](../README.md)

Wall-mounted two-part case, 36 x 95 x 32 mm. The OLED sits behind a window at the top,
the Home Assistant logo is engraved below it, then comes a honeycomb vent. Louvres high up in
both sides let the warm air out. The SMA antenna leaves on the right, USB-C at the bottom.
The ESP32 board sits upside down (components towards the wall, pins towards the front)
so the jumper wires reach the display. Nothing is glued or taped: the board stands between stops,
leans on rests on the back wall and is held from the front by two pillars of the front plate.

![Exploded view: screws, front plate, OLED, ESP32 board, body and antenna](../docs/images/render-exploded.jpg)

[![Dimensioned drawing](../docs/images/drawing.png)](../docs/images/drawing.png)

| File | What |
| --- | --- |
| `stl/schupfa-box-body.stl` | body, already in print orientation (back wall on the bed) |
| `stl/schupfa-box-front.stl` | front plate, already in print orientation (visible face on the bed) |
| `stl/schupfa-box-logo-inlay.stl` | optional white logo inlay for the front plate, see [below](#two-colour-logo-optional) |
| `src/schupfa_box.py` | parametric CadQuery source, all dimensions at the top |
| `src/drawing.py` | generates the dimensioned drawing from the model |

## Which boards fit

The case is made for these two boards, measured on the real parts:

| Board | Size | What matters |
| --- | --- | --- |
| ESP32 DevKitC with WROOM-32U, USB-C | PCB 48.3 x 27.9 mm, 2 x 19 pins, rows 25.4 mm apart | the upper stops leave room for up to 49.3 mm |
| 0.96" OLED, 4 pins, marked `JMD0.96D-1` on the back | PCB 25.6 x 25.9 mm | mounting holes 22.2 x 22.4 mm apart |

> **Check your display.** There is a second, slightly larger 0.96" module with the same look
> (PCB 27.3 x 27.8 mm, holes 23.8 x 23.3 mm), and shop listings mix the two up. Measure from hole
> centre to hole centre. For the larger one set `OHX, OHZ = 23.8, 23.3` at the top of
> `src/schupfa_box.py` and export again.

> **Tip:** print the front plate first. It is quick and shows right away whether the display
> and the screws fit.

## Print settings

Made for a Bambu Lab A1 mini with a 0.4 mm nozzle, PLA.

| Setting | Value |
| --- | --- |
| Layer height | 0.20 mm |
| Walls | 3 |
| Infill | 15 % gyroid |
| Supports | none |
| Brim | none |
| Seam | aligned / back |

The front plate prints with its visible face on the bed, so the 0.6 mm deep logo comes out in
the first three layers and takes on the surface of the plate: smooth on a smooth plate, finely
grained on a textured PEI plate. Nothing to set for it.

About 30 minutes for the front and 50 minutes for the body, about 35 g of filament in total.

## Two-colour logo (optional)

<img src="../docs/images/render-inlay.jpg" alt="Front plate with a white Home Assistant house pressed into the engraved logo" width="520">

A white logo on the coloured case, without a multi-colour printer. `schupfa-box-logo-inlay.stl`
is the house of the logo with the node tree left open. Print it in white (or any other colour)
with the same settings and press it into the engraved logo of the normal front plate; the tree of
the plate shows through it in the case colour. It works with a front plate you have already
printed. Three layers, a few minutes, a fifth of a gram.

- The file holds the inlay twice. The left one has 0.10 mm of play to the pocket on every side
  and should press in and stay. The right one has 0.16 mm and is the spare for printers that
  print a little fat. Try the left one first.
- It lies with its visible face on the bed, like the front plate, so both get the same surface.
  Its last layer is a little smaller, so that side goes in first and finds the pocket on its own.
- Lift it off carefully once it has cooled, lay it into the pocket with the tree over the tree,
  and press it down all round with something flat until it sits flush.
- If it is loose, a tiny drop of superglue in the pocket holds it for good.
- Do this before the OLED goes onto the plate.

## Hardware for assembly

| Qty | Part | Where |
| --- | --- | --- |
| 4 | M3 x 8 countersunk screw | front plate into the body (M3 x 10 fits too, longer ones do not) |
| 4 | M3 hex nut | slid into the side slots of the corner posts |
| 4 | M2 x 8 countersunk screw | OLED onto the front plate |
| 4 | M2 hex nut | behind the OLED |
| 2 | 3 - 3.5 mm countersunk wood screw + wall plug | wall mounting (heads inside the case) |

A small screwdriver is all the tooling you need. Nothing has to be held from inside a closed box:
the M3 nuts go in before anything else and stay there on their own.

## Assembly

<table>
  <tr>
    <td width="50%"><img src="../docs/images/step-nuts.jpg" alt="An M3 nut sliding sideways into the slot of a corner post"></td>
    <td width="50%"><img src="../docs/images/step-oled.jpg" alt="Back of the front plate: OLED on the plate, M2 nuts going onto the screw tips"></td>
  </tr>
  <tr>
    <td><b>1</b> &nbsp;M3 nuts into the side slots</td>
    <td><b>2</b> &nbsp;OLED onto the front plate</td>
  </tr>
  <tr>
    <td><img src="../docs/images/render-open.jpg" alt="Case opened: OLED on the front plate, ESP32 in the body, four jumper wires"></td>
    <td><img src="../docs/images/render-hero.jpg" alt="The closed box on the wall"></td>
  </tr>
  <tr>
    <td><b>3</b> &nbsp;Board, antenna and wires in</td>
    <td><b>4</b> &nbsp;Front on, four screws, done</td>
  </tr>
</table>

1. **M3 nuts.** Lay the body on its back. Each of the four corner posts has a slot that opens
   towards the inside of the box. Put a nut on the floor (or the top wall) next to the post, flats
   up and down, and push it sideways into the slot with a fingertip or a small screwdriver until it
   stops at the side wall. It then sits right behind the screw hole. The slot
   holds the nut front and back and does not let it turn, so you never have to hold it later: the
   screw from the front simply pulls it tight. If a nut is loose on your printer, a dab of glue
   stick keeps it in place until the front goes on.
2. **Wall.** Screw the body to the wall through the two holes near the top (heads inside).
3. **OLED.** Push the four M2 screws through the front plate from the visible side and lay the
   plate face down on the table; the flat countersunk heads rest on the table and stay put. Set
   the OLED over the screw tips, glass down, so the four solder joints of the pin header drop into
   the small pocket above the window. Spin a nut onto each tip by hand, then turn the plate over
   and tighten each screw with the screwdriver while a finger holds its nut. Snug is enough, the
   glass does not like force.
4. **Antenna.** Push the SMA bulkhead of the pigtail through the hole on the right and tighten its
   nut. Click the small U.FL (IPEX) end onto the ESP32 module.
5. **Board.** Slide the ESP32 board in from the front, USB-C down, RF shield towards the wall,
   between the lower and upper stops. It stands on the lower ones, and the shield and the USB-C
   socket lean against flat rests on the back wall. The two pillars on the front plate hold it
   from the front as soon as the case is closed.
6. **Wires.** Plug in the four jumper wires (see the wiring diagram in the main README).
7. **Close.** Fold the wires in, put the front plate on (its two pillars go between the wires
   onto the bare middle of the board) and drive the four M3 x 8 screws into the nuts. The first
   time, each screw pushes through a paper-thin printed skin just before the nut; it is there so
   the slot prints cleanly. Stop when the heads sit flush; PLA does not need more. Screw on the
   antenna.

## Changing the design

```bash
pip install cadquery svgelements
python3 case/src/schupfa_box.py build/
```

The script prints whether the solids are valid and writes the STL files to `build/`.

After changing dimensions, regenerate the drawing (needs `matplotlib`; the dimension labels
in `drawing.py` are written by hand, so update them too):

```bash
python3 case/src/drawing.py docs/images/drawing.png
```
