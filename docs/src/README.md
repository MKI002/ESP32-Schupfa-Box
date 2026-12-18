# Graphics sources

Every picture in this repository is generated. Nothing is drawn by hand, so the graphics can
follow the hardware when it changes.

| Script | Output | Needs |
| --- | --- | --- |
| `wiring.py` | `docs/images/wiring.png` (via `svg2png.js`) | Python 3 |
| `parts.py` | `docs/images/parts/*.png`, reuses the board and display from `wiring.py` | Python 3 |
| `architecture.py` | `docs/images/architecture.svg` (animated) | Python 3 |
| `banner.py` | `docs/images/banner.webp`, and with the extra argument `social` the GitHub social preview `docs/images/social-preview.png` | Pillow, a render with transparent background |
| `display_tiles.py` | `docs/images/display/*` from the raw frames in `docs/display/` | Pillow |
| `render_scene.py` | the renders and the frames of the exploded animation | Blender as Python module (`pip install bpy`) |
| `render_post.py` | glow, vignette and JPEG export for a render | Pillow, NumPy |
| `svg2png.js` | turns an SVG into a PNG with headless Chromium | Node.js, Playwright |
| `../display/render_display.py` | raw display frames, drawn with the same code as the firmware | Pillow |
| `../../case/src/drawing.py` | `docs/images/drawing.png` | CadQuery, matplotlib |

## Diagrams

```bash
python3 docs/src/wiring.py /tmp/wiring.svg docs/display/page-live.png
node docs/src/svg2png.js /tmp/wiring.svg docs/images/wiring.png 2

python3 docs/src/wiring.py /tmp/parts-base.svg docs/display/page-live.png parts
python3 docs/src/parts.py /tmp/parts-base.svg /tmp/parts        # then svg2png.js for each file

python3 docs/src/architecture.py docs/images/architecture.svg
python3 docs/src/display_tiles.py docs/display docs/images/display
```

## Renders

The scene script expects the assembled case and the display content next to it:

```bash
mkdir /tmp/render && cp docs/src/render_scene.py /tmp/render/scene.py
python3 case/src/schupfa_box.py /tmp/render                      # writes body.stl, front.stl and inlay.stl
python3 -c "from PIL import Image; Image.open('docs/display/page-live.png').resize((128, 64), 0).save('/tmp/render/oled.png')"

cd /tmp/render
python3 scene.py -- closed  hero.png    hero    128 1600        # mode, output, camera, samples, width
python3 scene.py -- closed  wall.png    wall    128 1800
python3 scene.py -- open    open.png    open    128 1800
python3 scene.py -- explode exploded.png explode 128 2000 1     # last value: 0 = assembled, 1 = fully exploded
python3 scene.py -- cutout  cutout.png  cut     128 1400        # transparent background, for the banner
python3 scene.py -- nuts    step-nuts.png nuts  128 1400        # assembly step 1: M3 nut into its side slot
python3 scene.py -- oled    step-oled.png oled  128 1400        # assembly step 2: OLED onto the front plate
python3 scene.py -- closed  inlay.png   logo    128 1500 1 inlay  # front plate with the white logo inlay
```

Then `python3 docs/src/render_post.py hero.png docs/images/render-hero.jpg 1400` for each picture.

The exploded animation is 36 frames of the `explode` mode, 1440 px wide, with the last value
going from 0 to 1 along a smoothstep curve, joined into an animated WebP by
`render_anim.py <frame dir> docs/images/exploded.webp`.

The Home Assistant mark in the architecture diagram is the path from [Simple Icons](https://simpleicons.org) (CC0).
