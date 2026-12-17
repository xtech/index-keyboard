"""INDEX half-board footprint positions in mm, viewed from the keycap side."""

from geometry import CLICKS, LCD_HEADER, ORIGIN, PITCH, PTT, TOUCH_HEADER, keys, holes, rear, rocker_xy
from pcb import rotate
from geometry import MIC_OFFSET, MIC_PORTS


def layout(side):
    left = side == "left"
    parts, labels, legends = {}, {}, []
    ox, oy = ORIGIN
    edge = rear(side)

    def place(ref, x, y, angle=0, label=None):
        parts[ref] = (ox + x, oy + y, angle)
        if label:
            labels[ref] = label

    def silk(text, x, y, angle=0, size=1):
        legends.append((text, ox+x, oy+y, angle, size))

    # Each matrix diode sits between switch bodies under the plate, on
    # the same reflow side as the controllers. PTT gates audio directly.
    for n, x, y, angle in keys(side):
        parts[f"SW{n}"] = (x, y, angle)
        if n == PTT:
            silk("PTT", x-ox-4.9, y-oy+4.5, size=.8)
            continue
        dx, dy = rotate(-4.65, PITCH/2, angle)
        parts[f"D{n}"] = (x+dx, y+dy, angle+180)
        labels[f"D{n}"] = (*rotate(4.5, 0, angle), angle)
    for i, (x, y) in enumerate(holes(side), 1):
        parts[f"H{i}"] = (x, y, 0)
        labels[f"H{i}"] = ((3.8 if left else -3.8, 0) if i == 5
                          else (0, 3.35 if y < oy + 10 else -3.35))

    # Plug mouths are recessed 0.65 mm (USB) and 1 mm (LINK) from the PCB.
    # Locations in this section are relative to the rear board edge.
    oy += edge
    if not left:
        usb = 72
        place("J1", usb, 4.3, 180, (0, -2))
        place("U4", usb, 12.1, -90, (3.2, -1))
        place("C18", usb+3.0, 12.95, -90, (2.15, -0.35))
        place("R1", usb+0.9, 16.05, -90, (-3.23, -0.75))
        place("R2", usb-0.9, 16.05, -90, (-1.95, 0.75))
        # CC1 and CC2 enter the PD sink at the lower right. Keep the
        # eFuse close to VBUS and wrap its setting network around the IC.
        place("U7", usb-8.5, 6.45, 90, (-3, -1.5))
        place("C24", usb-12.5, 7.65, 180, (0, 1.7))
        place("R12", usb-6.85, 3.35, 0, (0, -1.45))
        place("R13", usb-10.15, 3.35, 0, (0, -1.45))
        place("U17", usb+9.75, 8.5, -90, (-3.55, 0, 90))
        place("C25", usb+8, 3.35, 180, (0, -1.55))
        place("C26", usb+11.5, 3.35, 0, (0, -1.55))
        for i, n in enumerate((18, 22, 19, 33, 20)):
            place(f"R{n}", usb+14.65, 3.35+1.85*i, 0 if i%2==0 else 180,
                  (0, -1.6) if i==0 else (2.95, 2))
        place("R21", usb+12.9, 13.55, 0, (1.85, -1.3))
        place("R34", usb+12.9, 15.4, 0, (0, 1.35))
        place("D50", usb+17.5, 14.55, 180, (2.45, -1.9))
        silk("USB PD", usb, 6.1)

    x, y = (64.85 if left else 72.85), 24.5
    place("U1", x, y, 0, (-7.15, 4))
    # RP2350B Minimal R4, adjusted for the KiCad QFN courtyard. Keep the
    # gaps in CIN and COUT centred on pin 63 and L3's dot on the COUT side.
    place("C28", x+3, y-6.15, 0, (0, 4.65))
    place("C29", x+3, y-7.09, 0, (0, 4.19))
    place("L3", x+3, y-8.74, 0, (0.95, -1.65))
    place("R35", x+5.05, y-8.5, -90, (2.1, 0))
    place("C40", x+5.05, y-6.56, -90, (2.1, 0))
    # Leave an uninterrupted ring around U1 for its local bypasses.
    for n, dx, dy, angle in (
        (1, -7, -2.2, 180), (9, -7, -0.2, 180), (2, -7, 1.8, 180),
        (5, 7, 4.1, 0), (6, 7, 0.45, 0), (7, 7, -4.1, 0),
        (11, 7, -1.05, 0), (27, 7, -2.6, 0),
    ):
        place(f"C{n}", x+dx, y+dy, angle, (2.45 if dx > 0 else -2.45, 0))
    for n, dx, dy, angle in (
        (3, -2.6, 7, -90), (4, -0.9, 7, -90), (10, 0.8, 7, -90),
        (8, -2.7, -6.15, 180), (12, -0.5, -6.15, 180),
    ):
        place(f"C{n}", x+dx, y+dy, angle, (1 if n == 10 else 0, -4 if dy > 0 else 3.25))
    if left:
        place("R16", x-7, y+6, 180, (-2.95, 0))
    else:
        place("R8", x+12.6, y-0.8, 0, (2.8, 0))
        place("R9", x+12.6, y+1.6, 180, (2.8, 0))

    # CS is the corner of U2 nearest U1 pin 75. Clock components below U1.
    place("U2", x-8.55, 13.15, 180, (0, 0))
    place("C15", x-12.1, 16.9, 180, (0, 1.35))
    place("R6", x-5.6, 17.2, 0, (-2.8, 0))
    place("R7", x-13.2, 20.25, 180, (0, 1.55))
    place("Y1", x-1.6, y+10.4, -90, (0, 3.1))
    place("R5", x+1.65, y+10.1, 90, (2.1, 0))
    place("C13", x-4.8, y+10.25, 180, (-2.6, 0))
    place("C14", x+1.65, y+12.4, 0, (0, 1.45))

    # Debug, recovery and local power.
    swd_x, swd_y = (17, 24-edge) if left else (80, 40.5)
    place("J2", swd_x-2.54, swd_y, 90, (7.85, 0, 90))
    silk("SWD", swd_x if left else swd_x-7, swd_y+3.15 if left else swd_y)
    for n, label, bx, by in (
        (50, "RESET", 27 if left else 44, 12-edge if left else 39.5),
        (51, "BOOT", 27 if left else 30, -8-edge if left else 39.5),
    ):
        place(f"SW{n}", bx, by, 0, (0, 2.65))
        silk(label, bx, by-3)
    ldo_x, ldo_y = (82.5 if left else 90.5), 19.25
    if left:
        place("U3", ldo_x, ldo_y, 180, (0, 2.15))
        place("C16", ldo_x-3, ldo_y, 90, (0, 2.5))
        place("C17", ldo_x+3.4, ldo_y+1.55, 0, (3, 0))
        place("R27", ldo_x+2.5, ldo_y-1.6, 90, (0, -2.95, 90))
        place("R28", ldo_x+4.4, ldo_y-1.6, -90, (0, -2.95, 90))
    else:
        place("U3", ldo_x, ldo_y, 0, (0, 2.65))
        place("C16", ldo_x-3.65, ldo_y-0.25, -90, (0, 2.5))
        place("C17", ldo_x+3.65, ldo_y-0.25, -90, (0, 2.5))

    # Split cable, ESD and series resistors.
    link = 46 if left else 94
    place("J3", link, 3.45, 180, (6.6, -1.7))
    place("U5", link+0.625, 9.5, 90, (-3.15, 0) if left else (5.45,0))
    place("C21", link+3.4, 9.5, 90, (0, 2.6, 90))
    place("R14", link+0.625+(0.95 if left else -0.95), 13.55, 90, (0, 2.45, 90))
    place("R15", link+0.625+(-0.95 if left else 0.95), 13.55, 90, (0, 2.45, 90))
    if left:
        place("D51", link-9, 12, 90, (-1.9, 0, 90))
    silk("LINK", link-6.75 if left else link+9, 4, 90)

    # Reference the remaining positions to the board datum.
    oy -= edge
    silk("INDEX  /  L" if left else "INDEX  /  R", 105 if left else 39, 31 if left else -24, size=1.8)
    if left:
        # J7 mates to the SPI row on the left end of the display.
        x, y = LCD_HEADER
        place("J7", x, y-11.43, 0, (0, -2.35))
        place("C41", x+2.55, y-10.16, 90, (0, -2.3))
        place("U12", x+7.25, y-9, 180, (0, 2.45))
        place("C42", x+10.2, y-8, -90, (1.7, 0, 90))
        place("C43", x+6.6, y-11.7, 180, (0, -1.5))
        place("R26", x+3.45, y-8, 180, (0, 1.45))
        place("R24", x+10.2, y-11.7, 0, (3, 0))
        place("R25", x+3.4, y-1.27, 180, (2.9, 0))
        place("R23", x+3.4, y+3.81, 180, (2.9, 0))
        silk("TFT   /   SPI", x, y+15)
    else:
        place('J8', TOUCH_HEADER[0]-5.08, TOUCH_HEADER[1], 90, (-3,0))
        silk("TRACKPAD", TOUCH_HEADER[0], TOUCH_HEADER[1]+3.3)
        for n,(x,y) in CLICKS.items():
            place(f'SW{n}', x, y, 0, (0,-3.3))
            place(f'R{n+1}', x+6.6, y-1, 180, (3,0))
            place(f'C{n+3}', x+6.6, y+1, 0, (3,0))

    # The two inductors sit directly beneath opposite ends of the rocker.
    cx, cy = rocker_xy(side)
    if left:
        place("L1", cx, cy+10.5, 90, (0, 3.65))
        place("L2", cx, cy-10.5, -90, (0, -3.65))
    else:
        place("L1", cx-10.5, cy)
        place("L2", cx+10.5, cy, 180, (-2.5, -5.5))
    # Keep the bridge and both bypasses together outside the rocker flange.
    by = -21 if left else -18
    place("U6", cx, by, 180, (0, 2.15))
    place("C22", cx+2.55, by, 90, (0, -2.15))
    place("C23", cx-2.55, by, 90, (0, -2.15))
    place("R17", cx+(9 if left else -9), by, 180 if left else 0, (0, 2.85))

    if not left:
        # Keep the front annulus between radii 6.5 and 13 mm clear for
        # the motor saddle. C34 sits inside its central opening.
        place("U9", 122, -9, 90, (-4, 0))
        place("C34", 122, -14, 180, (0, -1.55))
        place("R32", 121, -4.1, 0, (0, 1.6))
        place("J6", 102, 3, 0, (10, 0))
        place("U8", 94, 1, 90, (-2.9, 0, 90))
        place("C30", 97.6, 1, -90, (0, 2.55))
        place("C31", 101, -1.5, 0, (0, -2.2))
        place("R30", 89, -2.4, 0, (-3, 0))
        place("C32", 89, -0.2, 0, (-3, 0))
        place("R31", 89, 2, 0, (-3, 0))
        place("C33", 89, 4.2, 0, (0, 1.6))
        silk("U     V     W", 105.7, 6.5)

        # Match the two acoustic paths. Keep the foam and sound bosses clear.
        for i, (x, y) in enumerate(MIC_PORTS):
            place(f"MIC{i+1}", x-MIC_OFFSET, y, 0, (0, 3.0))
            place(f"C{60+2*i}", x-4.45, y+.55, 180, (-2.45,0))
            place(f"C{61+2*i}", x-4.85, y+2.55, 180, (-3.15,0))
        # Keep the Schmitt receiver and both gate inputs together below U1.
        place("U22", 68.5, 11.6, 0, (0,-2.65))
        place("C67", 71.2, 11.6, 90, (2,0))
        for i in range(2):
            y = 6.5 + 6*i
            place(f"U{20+i}", 61.5, y, 180, (0,-2.6) if not i else (0,4.35))
            place(f"C{64+i}", 58.8, y+.75, 90, (-1.6,-1.7,90))
            place(f"R{64+i}", 65.2, y, 90, (1.7,0,90) if not i else (0,2.7,90))
            place(f"R{66+i}", 61.5, y+2.85, 0, (-3,0))
        place("R60", 80.45, -3.15, 0, (2.5,0))
        place("U19", 37, 9.5, 0, (0,-2.7))
        place("C66", 39.75, 9.5, 90, (0,2.4))
        place("R61", 33.65, 9.5, 90, (0,2.65))
        place("R62", 37.5, 5, 0, (0,-1.55))
        place("R63", 37.5, 13.5, 0, (0,1.55))
    return parts, labels, legends
