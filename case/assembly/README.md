# INDEX · complete SolidCraft assembly

[![White stepped split keyboard with 59 keys including push to talk](overview.png)](INDEX.sc)

**[Open INDEX.sc](INDEX.sc)** with the surrounding folders intact. The linked SolidCraft design contains both halves and their installed controls. Use the [native view](INDEX.png) for part boundaries, the [overhead render](top.png) for layout and the [print guide](../README.md) for individual parts and hardware.

The studio renders use the mesh exported from this assembly. The warm white finish, dark plates, wordmark and key legends illustrate one color scheme and keymap. The small red and teal legends show example layer functions. The left display shows a 320 × 240 RGB565 frame from the [offline preview](../../preview/index.html). The overview and close-up show Pip wearing headphones. The plan view shows Pip at rest. The native model uses simplified eye graphics.

[![Left magnetic flag beside Pip on the flush 3.2-inch LCD](instruments.png)](instruments.png)

## Inspect the mechanism

[![Three click buttons above the thumb trackpad and Space](pointer.png)](pointer.png)

Open a named view and show its matching saved section. The three favorite parameters use millimetres. Reset all three to zero after inspection.

| View and section | Control | What to inspect |
| --- | --- | --- |
| [LCD mounting](lcd.png) | Fixed | Follow H12 through the washer, carrier, 5.8 mm spacer and main PCB into the tray. Check the air gap below the lens. |
| [Microphone port](microphone.png) | Fixed | Inspect the separate through-bore and foam ring centered on the offset inlet of MIC1. MIC2 repeats this stack 40 mm to the right. |
| [Trackpad stack](pad.png) | Fixed | Follow the diagonal through H13 and H16. Inspect the 8.2 mm spacers, two boards, bonded cover and low heads. |
| [Click travel](click.png) | `press52`, `press53`, `press54` | Set 0.25 mm for nominal travel. The cut crosses SW52 and SW53 on H’s row. View SW54 beside N from above. |

The desk is Z = 0 mm. Both main PCB top faces sit at 9.4 mm. Positive PCB Y points toward the typist and maps to negative SolidCraft Y. The left origin is (0, 0) and the right origin is (208, −20) mm. This aligns both home rows and leaves 25.5 mm between the closest X extents. The overview rotates each complete half by 8°.

## What was checked

SolidCraft checked 231 closed bodies at rest, with each button pressed alone by 0.25 mm, and with all three pressed by 0.30 mm. It reported zero overlapping or unchecked pairs in all five poses. The assembly includes 47 printed parts from 19 masters.

[The fit test](../verify_fit.py) compares KiCad placements with the assembly and exported STL surfaces. It checks the 58 matrix keys and independent PTT key, 4 mm of key travel, socket clearances, 25 enclosure mounts, both rocker sweeps, the two raised boards, microphone channels, rear cable openings and installation paths for the fasciae and click parts.

| Measurement in the model | Result |
| --- | ---: |
| LCD support hole spacing | 83.4 × 50 mm |
| Display surface to clear cover | 0.69 mm |
| Lens edge bond gap | 0.30 mm per side |
| Each microphone tube | Ø1.8 × 10.3 mm |
| MSM261DGT003 body | 4 × 2 × 1.1 mm |
| [Foam ring](../right/mic-gasket.svg) at each inlet | Ø3.2 mm outside, Ø1.1 mm inside, 0.7 mm free, 0.5 mm installed |
| Trackpad support hole spacing | 48 × 44 mm |
| Trackpad adhesive and cover | 0.10 + 2.00 mm |
| Trackpad cover edge gap | 0.35 mm per side |
| Button top below MX top at rest | 2.40 mm |
| Minimum centered Ø18 mm probe margin at a button | 0.95 mm |

The plunger test allows ±0.20 mm switch height variation in addition to the 0.30 mm stroke. A centered Ø20 mm finger probe can graze a neighboring key. At the left-click button, moving the probe 1 mm diagonally left and toward the operator clears both PTT and H. At the other two buttons and PTT, a 1 mm shift directly left is sufficient. Hand size, print error, friction and return force still need physical testing.

Boards, switches, ports, display, motor and sensor use simplified envelopes. The trackpad and LCD screws use simplified thread roots. Most other fasteners, small electronics, solder, wiring, perimeter adhesive and detailed PCB drilling are omitted. Consult the [hardware guide](../../docs/hardware.md) and actual KiCad boards before making parts.

## Reproduce the images

The [assembly generator](build.py) produces the native archive, outlined snapshot and four cutaways. [Rebuild the individual parts first](../README.md#rebuild) after a geometry change. The studio renders require Blender 4.5 or later (the current images use 5.3.1), Node.js, Roboto Bold and DejaVu Sans. Font paths in [studio.py](studio.py) match Ubuntu. Run from the repository root.

```sh
mkdir -p build
solidcraft-cli export-snapshot case/assembly/INDEX.sc --out build/assembly.json
PIP_FRAME=build/pip.bin PIP_MUSIC_FRAME=build/music.bin node preview/check.cjs
blender -b --factory-startup --python-exit-code 1 --python case/assembly/studio.py -- build/assembly.json case/assembly/overview.png hero 2600 60
blender -b --factory-startup --python-exit-code 1 --python case/assembly/studio.py -- build/assembly.json case/assembly/pointer.png pointer 1950 44
blender -b --factory-startup --python-exit-code 1 --python case/assembly/studio.py -- build/assembly.json case/assembly/instruments.png detail 1900 48
blender -b --factory-startup --python-exit-code 1 --python case/assembly/studio.py -- build/assembly.json case/assembly/top.png top 2100 36
```
