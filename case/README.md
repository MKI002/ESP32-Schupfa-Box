# Case

[← back to the overview](../README.md)

Wall-mounted two-part case, 36 x 95 x 32 mm. The OLED sits behind a window at the top,
a honeycomb vent below it, the SMA antenna leaves on the right, USB-C at the bottom.
The ESP32 board sits upside down (components towards the wall, pins towards the front)
so the jumper wires reach the display.

![Exploded view: screws, front plate, OLED, ESP32 board, body and antenna](../docs/images/render-exploded.jpg)

[![Dimensioned drawing](../docs/images/drawing.png)](../docs/images/drawing.png)

| File | What |
| --- | --- |
| `stl/schupfa-box-body.stl` | body, already in print orientation (back wall on the bed) |
| `stl/schupfa-box-front.stl` | front plate, already in print orientation (visible face on the bed) |
| `src/schupfa_box.py` | parametric CadQuery source, all dimensions at the top |
| `src/drawing.py` | generates the dimensioned drawing from the model |

> **Tip:** board clones differ by a few tenths of a millimetre. Print the front plate first,
> it takes 40 minutes and shows right away whether the display and the screws fit.

## Print settings

Tested target: Bambu Lab A1 mini, PLA.

| Setting | Value |
| --- | --- |
| Layer height | 0.20 mm |
| Walls | 3 |
| Infill | 15 % gyroid |
| Supports | none |
| Brim | none |
| Seam | aligned / back |

Roughly 40 minutes for the front and 2.5 hours for the body, about 35 g of filament in total.

## Hardware for assembly

| Qty | Part | Where |
| --- | --- | --- |
| 4 | M3 x 12 countersunk screw | front plate into the body |
| 4 | M3 hex nut | pressed into the traps in the corner posts (from behind) |
| 4 | M2 x 8 countersunk screw | OLED onto the front plate |
| 4 | M2 hex nut | behind the OLED |
| 2 | 3 - 3.5 mm countersunk wood screw + wall plug | wall mounting (heads inside the case) |

## Assembly

![Case opened: OLED on the front plate, ESP32 in the body, four jumper wires](../docs/images/render-open.jpg)

1. Press the four M3 nuts into the hexagonal traps in the corner posts of the body.
2. Screw the body to the wall through the two holes near the top.
3. Mount the OLED on the front plate with the M2 screws, glass towards the window. The four
   solder joints of the pin header go into the small pocket above the window.
4. Push the SMA bulkhead of the antenna pigtail through the hole on the right and tighten its nut.
   Click the small U.FL (IPEX) end onto the ESP32 module.
5. Slide the ESP32 board in from the front, USB-C down, RF shield towards the wall, between the
   lower and upper stops. A strip of thin double-sided foam tape behind the shield keeps it in place.
6. Plug in the four jumper wires (see the wiring diagram in the main README).
7. Close the front with the four M3 x 12 screws and screw on the antenna.

## Changing the design

```bash
pip install cadquery
python3 case/src/schupfa_box.py build/
```

The script prints whether both solids are valid and writes the STL files to `build/`.

After changing dimensions, regenerate the drawing (needs `matplotlib`; the dimension labels
in `drawing.py` are written by hand, so update them too):

```bash
python3 case/src/drawing.py docs/images/drawing.png
```
