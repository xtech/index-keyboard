# INDEX · printing and assembly

[![Plan view of the stepped white case and all 59 keys](assembly/top.png)](assembly/INDEX.sc)

[Full SolidCraft model](assembly/INDEX.sc) · [Inspection views](assembly/README.md) · [A4 reach templates](../docs/fit-guide.pdf) · [Electrical interfaces](../docs/hardware.md)

For a quick physical reach test, use the [six-piece static mockup](mockup/README.md). Each key field prints on one carrier, with each angled Space key on its own small carrier. The instructions below cover the separate electronics enclosure.

The white shell follows the staggered rows and angled thumb keys. The fixed color display sits beside the left magnetic flag. The other flag and haptic dial sit above the right number row. Two microphone ports open through the right fascia. The dedicated push-to-talk key sits immediately left of Y. Three mouse buttons and a fixed capacitive trackpad sit beside Space.

**This is an unrouted placement prototype.** The following dimensions and assembly sequence are for fit testing. No physical prints or electrical tests have been performed.

## Test reach first

Print both A4 pages at actual size. Verify the 50 mm scale before cutting out each half. Place your fingers on the shaded row. Try all three buttons with your wrist straight and check your reach while holding PTT. The paper shows horizontal reach only.

| Target | Distance from J (right SW17) |
| --- | ---: |
| Middle click | 34.3 mm |
| Left click | 38.1 mm |
| Push to talk | 46.9 mm |
| Space | 48.3 mm |
| Right click | 57.2 mm |
| Trackpad center | 78.9 mm |

The near corner of the electrode field is 51.3 mm from J. Try a short swipe there before reaching for the center. Check the highest and lowest corners of both thumb bars.

| Dimension | Left | Right |
| --- | ---: | ---: |
| Tray and fascia footprint | 155 × 190 mm | 198 × 183 mm |
| Switch plate footprint | 143 × 122.5 mm | 164.5 × 122 mm |
| Deck above desk | 21.3 mm | 21.3 mm |
| Modeled key height at rest | 27.8 mm | 27.8 mm |
| MX positions | 29 | 30 |

## Printing

Allow a 220 × 220 mm usable bed for the largest part with a modest brim. Each STL has an editable SolidCraft source beside it. There are **19 unique print masters and 47 installed prints**.

| Parts | Quantity |
| --- | --- |
| [Left tray](left/tray.stl), [plate](left/plate.stl), [fascia](left/fascia.stl) | One of each |
| [Right tray](right/tray.stl), [plate](right/plate.stl), [fascia](right/fascia.stl) | One of each |
| [3.5 mm plate spacers](spacer.stl) | Seven per side |
| [5.8 mm LCD spacers](left/lcd_spacer.stl) | Four left |
| [Dial](knob/README.md) · [spacer](knob/spacer.stl), [cap](knob/cap.stl), [face](knob/face.stl) | One right-hand set |
| [Magnetic flag](rocker/README.md) · [frame](rocker/frame.stl), [flag](rocker/flag.stl), [dot](rocker/dot.stl), [bar](rocker/bar.stl), [shroud](rocker/shroud.stl) | Two sets |
| [8.2 mm trackpad spacers](pointer/spacer.stl) | Four right |
| [Click plunger](pointer/click.stl), [button cap](pointer/button.stl) | Three pairs right |

**Flip both fasciae face down in the slicer.** All other STLs are already oriented for printing. Cut the LCD lens and trackpad cover from sheet stock.

Start with a 0.4 mm nozzle, three walls and 0.15–0.20 mm layers. Use 0.15 mm layers for the 1.5 mm plates and 0.6 mm flag tiles. Print the plates, small sleeves and moving parts solid. The intended finish uses warm white shells, dark plates and rounded white keycaps. The captions and secondary legends in the renders are optional print graphics.

The sloped edges, peaked axle bores and short bridges are designed for support-free printing. Inspect the 1.6 mm dimple bridges, button catches, spacer bores and key openings in your slicer. Check the first layer for flare. Test one button and sleeve before printing both shells.

Use 56 single-unit caps and three 1.75u caps with centered MX stems and no stabilizers. The model uses 18.2 × 18.2 mm skirts for 1u and 32.49 × 18.2 mm for 1.75u, with 2.8 mm corner radii. Square corners leave little room against the stepped bezel. SW29 is Space on both halves. Left SW19 is Shift. Right SW30 takes a 1u PTT cap.

## Left display

[![Pip on the left display next to the vertical flag](assembly/instruments.png)](assembly/lcd.png)

Use the [HS32B01A module](https://jlcpcb.com/partdetail/HS-HS32B01A/C19632786) in landscape with CN2 on the left. The left rear edge extends 18 mm beyond the right one when the home rows align.

1. Check the [display wiring and straps](../docs/hardware.md#fixed-left-display) before mounting. Confirm the 89.4 × 56 mm carrier, four Ø3 mm holes on 83.4 × 50 mm centers and CN2 offset on a sample. The [drawing on page 5](https://datasheet.lcsc.com/datasheet/pdf/798806118a92f0706b77a84ff597984b.pdf?productCode=C19632786#page=5) leaves the header offset undimensioned.
2. With the main PCB out of the tray, seat the J7 strip with its plastic shoulder against the main board. Place the four 5.8 mm printed spacers at H2 and H10–H12. Align CN2 pin 1 with the rear of the keyboard. Use temporary M2 screws and nuts through both boards and spacers to hold the module parallel while soldering. Avoid trapping a spacer off center. Keep the four sleeves in place when transferring the board into the tray.
3. Check the flex socket below the module and test the link cable. The modeled socket leaves 3.8 mm above the PCB in the center. Check the actual module for protrusions over J3, the only connector on the left rear edge. Leave CN1 bare. Remove the protective film and its tab before closing the case.
4. Fit an M2 × 12 mm screw through each Ø4.5 × 0.3 mm insulating washer, the display, spacer and PCB into the tray. Use heads up to Ø3.8 × 1.6 mm. [The section through H12](assembly/lcd.png) shows 3.1 mm of nominal engagement. Tighten evenly without bending the carrier.
5. Cut the **outer contour** of the [1:1 lens template](left/lens.svg) from 1.5 mm clear acrylic. The finished cover measures 72 × 56 mm with 4.5 mm corner radii. Apply the black mask on the rear, leaving the central 66.8 × 50.6 mm rectangle transparent. Test against the illuminated image before bonding.
6. Put the fascia face down on a clean flat surface. Center the cover flush against the same surface. Bond its vertical edges with adhesive compatible with the sheet and print material. Keep the 0.30 mm edge gap even and let the adhesive cure before fitting the fascia. The underside sits at Z 19.8 mm, leaving 0.69 mm over the modeled panel. Keep pressure off the LCD.

To open the left side, remove the keycaps, flag shroud, pivot and flag. Release the fascia perimeter and lift the cover with it. BOOT, RESET and the SWD pads are accessible with the fascia off. Remove all twelve tray screws to lift the board. The LCD remains soldered to J7.

## Push to talk and microphones

The right PTT switch has its own MX socket, one 19.05 mm pitch left of Y. SW30 controls the microphone data buffer independently of the 29-key scan matrix. Check that the key returns freely and releases the gate after a sustained press.

1. Inspect both Ø1.8 mm vertical sound ports before fitting the electronics. Each runs 10.3 mm through a separate Ø4.8 mm boss. Remove print debris with the fascia off the keyboard. Leave the openings clear of adhesive.
2. Punch two [gasket rings at actual size](right/mic-gasket.svg) from soft closed-cell foam with removable adhesive on both faces. Start with 0.70 mm total thickness, Ø3.2 mm outside and a Ø1.1 mm opening. Center each ring on the [MSM261DGT003 inlet](https://dfimg.dfrobot.com/5d57611a3416442fa39bffca/wiki/d2c58ceeebf0ab6a527b0c37c0ef525e.pdf#page=9), 1.10 mm right of the package center when viewed from above the keys. The Ø0.65 mm inlets sit at (55, 10) and (95, 10) mm. Keep the alignment error below 0.15 mm. The ring overhangs the narrow lid to seal against the wider boss. Check the adhesive forms a complete ring on each surface.
3. Check the [section through MIC1](assembly/microphone.png). The boss ends 1.60 mm above the board. The nominal 1.10 mm package leaves 0.50 mm for the gasket, about 29% compression. Package tolerance alone changes the gap to 0.40–0.60 mm. Measure each gap after soldering and adjust the foam thickness to its rated compression range. Verify a continuous seal, a clear inlet and no rigid contact between the plastic and the microphone lid.
4. Compare both channels with the fascia on and off. Check for leakage around the seals and changes in speech response through the tubes. Repeat with the dial, keys and flags operating. Acoustic performance and gasket tolerances need bench testing.

## Thumb trackpad

[![Thumb trackpad, three low buttons and rectangular Space key](assembly/pointer.png)](assembly/pad.png)

Use the [54 × 50 mm sensor PCB](../keyboard/touchpad/touchpad.kicad_pcb). Its 7 × 6 electrode array spans 42 × 36 mm. The single-finger MTCH6102 and passives sit on the underside. The board remains soldered to the right half when the fascia lifts off.

1. Fit U1 and the passives before joining the boards. Follow the [pin map and assembly notes](../docs/hardware.md#fixed-right-trackpad) for the single strip joining J8 and J1. Pin 1 faces left on both boards.
2. Place the four 8.2 mm spacers at H13–H16 under trackpad H1–H4, respectively. Use temporary M2 screws and nuts to keep both boards parallel while soldering. Keep the trimmed pin ends and solder within 0.65 mm above the sensor PCB. Clean the entire electrode face.
3. Cut the [1:1 cover outline](pointer/cover.svg) from 2 mm smooth matte polycarbonate. The finished cover measures 44 × 38 mm with 2.5 mm corner radii. Center it on the electrodes, 1 mm toward the typist from the PCB center. Dry-fit through the fascia to check the 0.35 mm perimeter gap.
4. Bond the flat underside to the electrode face with a 0.10 mm dielectric adhesive film. Cover the whole face and press out any air bubbles. The sensor face is at Z 19.2 mm and the cover finishes flush at Z 21.3 mm. Leave the cover free of the fascia.
5. When seating the assembly in the tray, use **four M2 × 14 mm screws** through the two boards and spacers. Use [ultra-low heads](https://www.hashimoto-neji.co.jp/wp-content/uploads/2022/10/1bfbf4859b9a45cb783ec4ad24016b3c.pdf#page=1) no larger than Ø4 × 0.60 mm. Measure the actual heads before closing. The [diagonal section](assembly/pad.png) shows 2.6 mm nominal engagement in the tray. Check that the fascia clears all heads and solder joints.
6. On a working prototype, tune the controller with the final cover installed. Check the full pad, especially the edges, with the motor running and both flags flipping.

### Mouse buttons

[The click section](assembly/click.png) shows the underside catches and guide. The three caps are identical. Mark **R** for SW53, **L** for SW52 and **M** for SW54. From H, move one pitch left for L and two for R. From N, move one pitch left for M.

Insert each plunger through the underside of the right fascia, with both ears inside the shoulder relief. Dry-fit the Ø14 mm cap from above. Its socket seats 1.8 mm onto the stem. Bond only the socket sidewalls and hold the plunger square against the socket roof. Keep adhesive out of the 0.30 mm guide gaps.

Check that the ears catch when lifting each button. Guide each stem through its opening in the switch plate when fitting the fascia. The stems rest on the switches at Z 11.90 mm. The button tops sit at Z 25.40 mm, 2.4 mm below the MX tops, with 0.90 mm beneath the skirts. Verify each switch stays open at rest. Test center and edge presses for closure and release. Nominal travel is 0.25 mm at 1.0 N. The switch supplies the return force.

## Assemble the halves

1. Separate the [joined board](../keyboard/joined/README.md#cut-location) along the aligned white marks. Secure the small offcut beside USB-C before cutting and remove it afterwards. Turn the touchpad over so the electrodes face up. If you ordered the halves individually, remove the right rear handling rail instead. Fit the [hand-soldered parts](../docs/bom/README.md#hand-assembly), including the underside HanElectricity hot-swap sockets. Leave J2 unpopulated on both boards. Check solder and switch-leg protrusion. Fit the [rocker frames](rocker/README.md), [motor spacer, motor and stator bolts](knob/README.md). Leave the moving flags and dial cap off.
2. Fit the [left display](#left-display) and [right trackpad](#thumb-trackpad) through the soldering and inspection steps while the undersides remain accessible.
3. Test one [Blue MX switch](../docs/bom/README.md#blue-switches) in a 14 mm plate opening. Check that the clips seat and the stem returns freely. Seat one 3.5 mm spacer at each of H3–H9. Support each rear socket when inserting the switches. Seat the assemblies in their trays.
4. Fit M2 × 6 mm screws at H1 on both sides and H2 on the right. Use M2 × 10 mm through the plate, spacers and board at H3–H9. Use heads no larger than Ø3.8 × 2 mm. Check blind pilot depth before tightening.
5. Secure the display with four M2 × 12 mm screws at left H2 and H10–H12. Secure the trackpad with the four low-head M2 × 14 mm screws at right H13–H16. Prepare the fasciae, lens and [three button assemblies](#mouse-buttons).
6. Position both [microphone gaskets](#push-to-talk-and-microphones). Lower the fasciae over the bare motor, rocker posts and trackpad cover. Verify the seals and all button returns before securing the perimeter with thin removable adhesive. Test both link plugs and the right USB-C plug with its overmold.
7. Fit the rocker flags, pivots, shrouds, motor cap, face and keycaps. Check all 59 keys at full stroke. Press both ends of each wide cap to check for binding. Verify power, tracking, audio and motor behavior on a bench prototype before normal use.

To open the right half, disconnect both cables and remove the keycaps. Lift the dial face, undo the three rotor screws and remove the Ø36.8 mm cap. Lift off the rocker shroud and withdraw the pivot and flag. Release the perimeter adhesive and lift the fascia straight up over the trackpad and bare motor. The three captive plungers lift with it. Remove H1–H9 and H13–H16 to lift the board stack. Leave the stator fasteners in place.

## Rebuild

Close the relevant SolidCraft documents first. The generators overwrite their outputs. Run with Python 3, NumPy and `solidcraft-cli` on PATH, or set `SOLIDCRAFT_CLI` to the executable.

```sh
python3 case/shell.py
python3 case/knob.py
python3 case/rocker.py
python3 case/button.py
python3 case/assembly/build.py
python3 case/verify_fit.py
```

[Assembly checks and render commands](assembly/README.md) · [Hardware checks](../CONTRIBUTING.md#hardware-checks)
