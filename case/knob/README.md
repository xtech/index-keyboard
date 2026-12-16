# INDEX · right dial

The three solids are in print orientation, with the cap and dial face up. Use the
[SparkFun ROB-20441](https://www.sparkfun.com/products/20441) motor whose
rear encoder magnet turns with the rotor. Check that the supplied motor has
this magnet before fitting it. The drawing used here shows a 32 mm motor
body, an 11.5 mm rear projection and two different bolt circles.

1. Place the 4.4 mm spacer on the PCB, centered at local (122, −9) mm.
   The 13 mm opening clears U9 and C34. Look down at the board and point
   the 6.4 mm cable slot toward the lower left, directly opposite H11.
2. Feed the phase leads toward J6 before lowering the stator. Keep them
   clear of the rotor and protect the board from abrasion. J6 has three
   solder lands. If the stock plug is intact, a mating harness avoids
   shortening the leads. Terminate U, V and W at pads 1, 2 and 3.
   Check phase order during commissioning.
3. Start with three M1.6 × 7 mm screws from below through H10–H12 on the
   20.5 mm stator bolt circle. The 1.6 mm PCB and 4.4 mm spacer leave
   1 mm nominal thread engagement. Check the tapped depth and seating on
   the actual motor. The tray has clearance under these three screws.
4. Lower the one-piece right fascia over the bare motor. The
   33.4 mm opening gives 0.7 mm nominal clearance around a centered
   32 mm motor. Verify that the wires remain below the bezel.
5. Fit the Ø36.8 mm fluted cap using the three threaded rotor holes on a
   21 mm bolt circle. The other two holes are unused. The cap has Ø3.7 ×
   1.85 mm counterbores and 2.15 mm of material beneath each screw head.
   Start with M1.6 × 3 mm pan-head screws, which project 0.85 mm.
   Measure the available depth before fitting. A 3.5 mm screw projects
   1.35 mm. Confirm sufficient engagement and clearance to the windings
   for each screw. The [SparkFun discussion](https://community.sparkfun.com/t/mounting-hardware-of-rob-20441-motor/66781)
   estimates only 1.5 mm of thread. Turn by hand to verify free motion
   before applying power.
6. Center the Ø35.6 mm `face` over the knurled base and retain it with
   thin removable adhesive film after checking the fasteners. Align its
   index recess to the desired zero position. Fill the shallow mark with
   a contrasting paint if desired. The two-piece cap spans Z = 17.2–23 mm
   above the PCB before adhesive, clear of the fascia at Z = 11.9 mm.
   To service it, lift off the face and remove the three concealed screws.
   Remove the cap before trying to lift the surrounding shell.

## Adjusting the gap

The drawing gives 15.0 mm overall motor height and 12.8 mm from the front
face to the stator seat. The rear magnet projects about 2.2 mm below that
seat. With a 4.4 mm spacer the nominal face is 2.2 mm above the PCB, about
1 mm above a 1.2 mm package. Measure the actual gap through one turn. Check
the encoder diagnostics and field strength with both rocker positions. The
[AS5047P data sheet](https://datasheet.lcsc.com/datasheet/pdf/f756e23b78f013a17a23aa4fb991cabd.pdf?productCode=C55112284#page=8) specifies a
35–70 mT operating range.

If the field is too strong or the parts rub, increase the spacer's
`height` in 0.2 mm increments, or add a 0.2–0.4 mm nonmagnetic shim to
the entire slotted seating surface. A 0.4 mm shim reduces nominal screw
engagement to 0.6 mm. Check screw length again before tightening.
The stock motor drawing alone cannot establish the magnetic field or
confirm thread depth. Check both on the first assembled unit.

Run `python3 case/knob.py` from the repository root with `solidcraft-cli`
available to regenerate the three SolidCraft files and STLs.
