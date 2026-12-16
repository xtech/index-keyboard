# INDEX · experimental magnetic flag

Build the same set for each half. L1 and L2 are opposed in series. With
matching magnet poles toward both cores, one pulse direction should lift
one end of the flag and draw down the other. Reversing the pulse should
reverse the tilt. The CAD checks physical travel. The force, pulse duration,
unpowered holding and lifetime still need a working prototype.

## Parts for one half

| Count | Part | Fit |
| --- | --- | --- |
| 1 | `frame` | Glue the flat underside to the board |
| 1 | `flag` | Print face down, axle hub and magnet recesses up |
| 1 each | `dot` and `bar` | Print in contrasting colors, 0.6 mm thick |
| 1 | `shroud` | Dark trim around the indicator, printed face down |
| 1 | Smooth nonmagnetic metal pin | Ø2 × 13.5 mm, e.g. brass |
| 2 | Axially magnetized discs | Ø4 × 1 mm, matching grade |
| 2 | [Sunltech SLP0810R-102MTT](https://jlcpcb.com/partdetail/C364093) | L1 and L2, 1 mH each |

All five pieces are oriented for support-free printing. Use a dark
flag so the cut-out dot and bar remain legible. The axle bores have peaked
roofs to reduce droop during printing.

## Fit and assembly

Use the [local PCB coordinates](../../docs/hardware.md) in millimetres.
With the switches facing up, X increases to the right and Y toward the
operator. On the left, rotate the entire mechanism 90° counterclockwise
as seen from above. Its axle runs across the keyboard beside the LCD.

| Half | Frame center | L1 core | L2 core |
| --- | --- | --- | --- |
| Left | (15, 2) | (15, 10) | (15, −6) |
| Right | (39, −6) | (31, −6) | (47, −6) |

1. Measure the coils. The [Sunltech drawing](https://datasheet.lcsc.com/datasheet/pdf/4b756dbd54e165f40c57e50071dd33fe.pdf?productCode=C364093)
   gives a maximum diameter of 8.5 mm and height of 12 mm. The leads are
   0.6 ± 0.1 mm in diameter on 5 ± 0.5 mm centers. Seat both coils flat
   and trim the leads after soldering. Before gluing the frame, pulse the
   pair and verify that the exposed core faces have opposite poles.
   The drawing labels the winding start and finish but does not identify
   them on the body. Reverse one coil if both faces have the same pole.
2. Fit the frame over both coils. Align the two Ø10.2 mm apertures
   with the core centers, 16 mm apart. Apply a thin bond to the flat base clear
   of both coils. Lower the fascia over the two bearing posts, stops and
   coils. Install the moving flag only after seating the fascia.
3. Bond the two magnets inside the Ø4.2 × 1.1 mm pockets. Fit the same
   pole facing out of both recesses. Keep the magnets flush or recessed.
   On the flat face, center one color tile over each magnet, with the
   dot over L1. This is the near end on the left half and the left end
   on the right half. Keep glue clear of the bearing and the two stops.
4. Turn the flag so the magnets face down. Insert it between the bearing
   posts and slide the pin through both posts and the rotating hub. The
   frame and flag openings are nominally 2.1 and 2.3 mm respectively.
   Remove print burrs and check free movement before retaining the pin
   at its outer ends. Keep the pin fixed in the posts.
5. Invert the shroud about Y and place it over the flag. Its lower rim
   rests on the top surface of the fascia at 21.3 mm above the desk.
   Center its 33 × 10.2 mm opening about the pivot and verify free travel.
   Apply a thin removable adhesive film under the outer rim only. Lift
   the shroud away before pulling the axle for service.
6. Check full travel by hand with the fascia and shroud in place. Each wing must
   touch its printed stop before any moving surface touches a coil.
   Confirm that the black and colored faces are visible in both states.
   Test short drive pulses under current limiting. Measure motion,
   settling and heating before choosing firmware timing. Check the right
   dial encoder during actuation and with the flag resting at either stop.

## Pulse estimate

The [winding specification](https://datasheet.lcsc.com/datasheet/pdf/4b756dbd54e165f40c57e50071dd33fe.pdf?productCode=C364093#page=2)
lists 170 turns, 1.8 Ω and a 0.5 A maximum for each coil. With 5 V
across the 20 Ω ballast and both series coils, the estimated current
is 5 / 23.6 ≈ 0.212 A, or about **36 ampere-turns per coil**. The supply
path and bridge reduce the available voltage. For 2 mH total inductance,
the electrical time constant is about 85 µs. A 5 ms test pulse should
allow current to settle. Measure pull, release and retention at both
stops on the assembled mechanism before choosing a pulse duration.

## Predicted travel

The axle sits 14.8 mm above the frame base and the stops rise 13.25 mm.
Nominal travel is ±8.45°. The top tile reaches 20.07 mm above the base
before adhesive. A centered, maximum-size coil has 0.85 mm radial clearance
in the flange. At the lower stop the wing clears the outer edge of that
coil by 1.74 mm and the center by 2.37 mm. A shorter core or recessed
magnet increases the magnetic gap and can reduce holding force. Pin
clearance, print tolerances, seating and adhesive also affect the gap.
The shroud lip is 0.4 mm above the bearing posts in the nominal assembly.
Check the clearance around the moving flag at both stops and halfway through
travel. The two raised tiles should never touch the stationary lip.

Run `python3 case/rocker.py` from the repository root with `solidcraft-cli`
on the path to rebuild the SolidCraft files and STLs and repeat the
travel calculation.
