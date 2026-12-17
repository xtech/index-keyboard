# INDEX · full-size print mockup

[![Assembled keyboard rendered from the multicolor print files](assembled.png)](INDEX-mockup.sc)

**Open [INDEX-mockup.sc](INDEX-mockup.sc)** with all seven SolidCraft files in the same folder. Set the favorite parameter `lift` to 35 mm to raise all four key inserts. Return it to 0 mm for the assembled view.

This is a static model for checking split angle, finger reach, thumb positions and control heights. The keys, dial, clicks and flags stay fixed. The screen is blank black. There are no electronics, sockets, cable openings or internal mounting features.

## Print six pieces

Open **one 3MF at a time** at 100% in millimetres. Keep its volumes together as one multipart object. Every print is already upright with its flat bottom at Z = 0. No screws or supports are needed.

| Print | SolidCraft | Size in mm | Filaments in order |
|---|---|---|---|
| [Left shell](left-shell.3mf) | [Source](left-shell.sc) | 155 × 190 × 29.47 | White, black, orange |
| [Right shell with dial](right-shell.3mf) | [Source](right-shell.sc) | 198 × 183 × 32.4 | White, black, orange, light grey |
| [Left 28-key insert](left-keys.3mf) | [Source](left-keys.sc) | 133.3 × 95.2 × 10.5 | White, black |
| [Right 29-key insert](right-keys.3mf) | [Source](right-keys.sc) | 147.59 × 95.2 × 10.5 | White, black, orange |
| [Left Space insert](left-space.3mf) | [Source](left-space.sc) | 35.91 × 24.91 × 10.5 | White, black |
| [Right Space insert](right-space.3mf) | [Source](right-space.sc) | 35.91 × 24.91 × 10.5 | White, black |

![Two empty shells above their matching key fields](parts.png)

- Start with a 0.4 mm nozzle, 0.20 mm layers, three walls, five top and four bottom layers, and 10% infill. Use the same polymer for all colors. A 220 × 220 mm usable bed fits each object. Check room for a purge tower and any brim with your own profile.
- Assign white to the shell and keycaps, black to the carriers, legends, display, dial and rocker surrounds, orange to the accents, and light grey to the trackpad and mouse buttons. The legends are 0.60 mm deep and finish flush. Check the first and last layers in the slicer preview. Each insert should start with a single black sheet. The two small Space inserts can share a plate with another print.
- If the slicer drops colors, use the [print ZIP](#print-zip). Import **all STLs from one part folder together** as one object with multiple parts. Preserve their shared coordinates. Assign filament by filename. Never auto-arrange individual colors or drop them separately onto the bed.
- Allow about 342 cm³ of material before multicolor purge waste. This estimate comes from the earlier four-piece slice and has not been re-checked since Space became separate. The split adds only a little deck material. Actual consumption depends on your printer profile. The files include no printer-specific G-code.

## Fit the inserts

1. Clear any first-layer flare from the carrier edges.
2. Place each key field in its matching shell. Align the staggered field above its pocket and lower the complete insert straight down until the 1.6 mm carrier sits flat. Then drop each angled Space insert into its own pocket on the thumb side. A solid deck at least 2.7 mm wide separates the two pockets, or 2.1 mm at the chamfered top edge. The fit has 0.30 mm nominal clearance per side. The inserts lift back out. For permanent assembly, apply a few small dots of compatible glue underneath after the dry fit.
3. Set the halves at your preferred angle and distance. Check PTT next to Y, the three mouse buttons, both thumb bars and the pad. The pitch is 19.05 mm. The deck, click tops, key tops and dial face sit 21.3, 25.4, 27.8 and 32.4 mm above the desk respectively.

## Print ZIP

The six 3MF files are ready to open directly. For separate STL volumes by color, run these commands from the repository root in a Python virtual environment. The existing parts are enough to build the ZIP without SolidCraft or Blender.

```sh
python3 -m pip install -r requirements.txt
python3 case/mockup/bundle.py
```

Extract `build/mockup/INDEX-print.zip`. Under `color-volumes/`, each part has its own folder. The ZIP also includes the CAD files, 3MFs, previews, license and this guide.

## Verification and rebuild

SolidCraft checked 207 closed solids with zero overlaps or unchecked pairs in the seated and raised positions. The print files have paired mesh edges. Projected clearance exceeds 0.28 mm for all four inserts. The layer check sampled all six prints at 0.20 mm, allowing 45° outward slopes and 0.02 mm tessellation tolerance. PrusaSlicer 2.7.2 sliced the earlier four-piece set with its color volumes and no support warnings. The current six prints have not been re-sliced. **No physical prints have been tested.**

Check the included files with `python3 case/mockup/check.py` using the packages above. To rebuild after a layout change, save any manual edits separately and close the mockup documents first. Use SolidCraft CLI 0.65.0, Liberation Sans Bold and Python 3.12. The current print masters were last saved by CLI 0.62.0, which writes an older archive format. Set `SOLIDCRAFT_CLI` if needed. The two optional render commands use Blender 4.5 or later. The current images were rendered with Blender 5.3.1.

```sh
python3 case/mockup/make.py
python3 case/mockup/check.py
blender -b --factory-startup --python-exit-code 1 --python case/mockup/render.py -- assembled case/mockup/assembled.png 2080 36
blender -b --factory-startup --python-exit-code 1 --python case/mockup/render.py -- parts case/mockup/parts.png 1540 32
```

Copyright © 2026 INDEX contributors. The mockup, print files, renders and guide use [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
