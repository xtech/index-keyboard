"""Common dimensional contract. Millimetres, +Y toward the operator, CCW angles."""

ORIGIN = (72, 50)
WIDTH = 144
PITCH = 19.05
MATRIX_COUNT = 29
PTT = 30  # Right only. The physical microphone switch is outside the scan matrix.
# Controller coordinates, in millimetres. The fixed sensor sits above
# the right PCB so the overlay can bond directly to the electrode face.
TOUCH_BOARD_XY = (3,115)
TOUCH_BOARD_SIZE = (54,50)
TOUCH_XY = (3,116)
TOUCH_SIZE = (42,36)
TOUCH_HEADER = (13,93.5)
TOUCH_MOUNTS = {13:(-21,93), 14:(27,93), 15:(-21,137), 16:(27,137)}
SPACE_XY = (50,111.5)
MIC_PORTS = ((55,10), (95,10))  # Acoustic centers on the right, front of PCB.
MIC_OFFSET = 1.1               # MSM261DGT003 port lies to the right of package center.
LEFT_SPACE_XY = (101,131.5)
BAR_UNITS = 1.75
SHIFT = 19  # Left shift matches the thumb bars. Its inner edge stays beside Z.
ROW_SHIFT = (0, .25, .5, 1)
# HS32B01A in landscape with CN2 at the left. The active area is offset
# towards CN1. Dimensions and scaled offsets from the vendor drawing, p. 5.
FIXED_LCD = (78, 2)
LCD_SIZE = (89.4, 56)
LCD_ACTIVE = (64.8, 48.6)
LCD_OFFSET = (2.95, 0)
LCD_HEADER = (FIXED_LCD[0]-42.7, FIXED_LCD[1])  # Center of the 10-pin row
LCD_MOUNTS = {n: (FIXED_LCD[0]+dx, FIXED_LCD[1]+dy)
              for n,dx,dy in ((2,41.7,-25),(10,-41.7,-25),(11,-41.7,25),(12,41.7,25))}
MX = "Keyboard:MX_HanElectricity_CPG151101S11-16"
DIODE = "Diode_SMD:D_SOD-123"


def xy(side, x, y):
    return (round(ORIGIN[0] + (x if side == 'left' else WIDTH - x), 4),
            round(ORIGIN[1] + y, 4))


def rear(side):
    return -28 if side=="left" else -30


def rear_ports(side):
    """Cable openings along the rear edge, with X measured from the PCB datum."""
    return (("Link",46),) if side == "left" else (("USB-C",72),("Link",94))


def deck_shift(side):
    """Shift the complete key field toward its half's connectors."""
    return -6.5 if side == "left" else -26.5


def rocker_xy(side):
    return (15,2) if side == "left" else (39,-6)


ROCKER_LABEL = "mute"
ROCKER_TEXT = 2.7  # Capital height of the label in mm, below the 3.4 mm key legends.
ROCKER_SPACING = 0.4  # Extra letter spacing in mm, so gaps stay printable.


def rocker_mark(side):
    """Printed outline around a flag bezel, branching to the bezel's label.

    Local millimetres, +Y toward the operator. The 0.8 mm line, sized for a
    0.4 mm nozzle, keeps 1.2 mm from the 41 x 20 mm, R6 bezel. The branch
    leaves the rear edge through small fillets, bends rearward in a round
    elbow and runs in +X to a round end: toward the LCD on the left half and
    outward, toward the INDEX wordmark, on the right. Returns the plain ring
    loops `outer` and `inner`; `outline`, the outer loop with the branch
    spliced in, which with `inner` as its hole is one printed region;
    `branch`, the same branch as convex polygons wound like `outer`, which
    overlap the ring by half a line, for mesh decals; and `label`, the
    left-middle anchor of the text.
    """
    from math import cos, pi, sin
    x, y = rocker_xy(side)
    w, d = (20, 41) if side == "left" else (41, 20)
    gap, line, radius = 1.2, .8, 6
    h = line/2
    # Elbow radius and stem fillet radius, both on the centerline side.
    bend, fillet = 2.5, .6
    # Spacing scales with ROCKER_TEXT, from 4.5, 5 and 1 mm at 3.4 mm text.
    # The label keeps 0.8 mm clear of the arm's round end.
    drop, reach, space = 4, 4.5, .8 + h
    lx = x if side == "left" else x + 11
    rear_edge = y - d/2 - gap - line
    ly = rear_edge - drop
    ex, ey = lx + bend, ly + bend  # Elbow center.

    def arc(cx, cy, r, t0, t1, n):
        return [(round(cx + r*cos(t0 + (t1-t0)*i/n), 4),
                 round(cy + r*sin(t0 + (t1-t0)*i/n), 4)) for i in range(n+1)]

    def wind(points):
        area = sum(u0*v1 - u1*v0 for (u0, v0), (u1, v1) in zip(points, points[1:] + points[:1]))
        return points if area < 0 else points[::-1]

    right_fillet = arc(lx+h+fillet, rear_edge-fillet, fillet, pi/2, pi, 6)
    inner_bend = arc(ex, ey, bend-h, pi, 3*pi/2, 8)
    cap = arc(lx+reach, ly, h, pi/2, -pi/2, 8)
    outer_bend = arc(ex, ey, bend+h, 3*pi/2, pi, 8)
    left_fillet = arc(lx-h-fillet, rear_edge-fillet, fillet, 0, pi/2, 6)
    # Walk the rear edge right to left around the branch.
    detour = right_fillet + inner_bend + cap + outer_bend + left_fillet

    def loop(grow, splice=False, steps=12):
        a, b, r = w/2-radius, d/2-radius, radius+grow
        points = []
        for k, (cx, cy) in enumerate(((x+a, y-b), (x-a, y-b), (x-a, y+b), (x+a, y+b))):
            points += arc(cx, cy, r, -pi/2*k, -pi/2*(k+1), steps)
            if k == 0 and splice:
                points += detour
        return points

    stem = [(lx-h, ey), (lx+h, ey), (lx+h, rear_edge+h), (lx-h, rear_edge+h)]
    arm = [(ex, ly-h), (lx+reach, ly-h), (lx+reach, ly+h), (ex, ly+h)]
    elbow = [[inner_bend[i], inner_bend[i+1], outer_bend[-2-i], outer_bend[-1-i]]
             for i in range(len(inner_bend)-1)]
    corners = [(lx+h, rear_edge), (lx-h, rear_edge)]
    fans = [[corner, u, v] for corner, curve in zip(corners, (right_fillet, left_fillet))
            for u, v in zip(curve, curve[1:])]
    branch = [wind(p) for p in [stem, *elbow, arm, cap, *fans]]
    return dict(outer=loop(gap+line), inner=loop(gap), branch=branch,
                outline=loop(gap+line, True), label=(lx+reach+space, ly))


def key_width(side, n):
    """SW29 is Space on both hands, centered on one unstabilized MX switch.
    The left shift, SW19, has the same width and also needs no stabilizer."""
    return BAR_UNITS if n == 29 or (side == "left" and n == SHIFT) else 1


def keys(side):
    # Keep numbering from the outside inward on both hands. The horizontal
    # stagger, unlike the numbering direction, goes rightward on both hands.
    first_x, sign = (14,1) if side == "left" else (130,-1)
    first_y = 53.5 + deck_shift(side)
    field = [(first_x + PITCH*(sign*c + dx), first_y + r*PITCH, 0)
             for r,dx in enumerate(ROW_SHIFT) for c in range(6)]
    base = 14 if side == "left" else 137.15
    field.extend((base + sign*c*PITCH, first_y + 4*PITCH, 0) for c in range(4))
    field.append((*LEFT_SPACE_XY,-12) if side == "left" else (*SPACE_XY,12))
    if side == "left":
        # Grow the wide shift outward and center its switch under the cap.
        x,y,a = field[SHIFT-1]
        field[SHIFT-1] = (x-PITCH*(BAR_UNITS-1)/2,y,a)
    if side == "right":
        x,y,a = field[11]  # Y, SW12
        field.append((x-PITCH,y,a))
    return [(n, round(ORIGIN[0]+x,4), round(ORIGIN[1]+y,4), a)
            for n,(x,y,a) in enumerate(field, 1)]


def click_xy(ref, offset):
    _, x, y, _ = keys("right")[ref-1]
    return round(x-ORIGIN[0]-offset*PITCH,4), round(y-ORIGIN[1],4)


# Left and right clicks share H's row. Middle click follows N's stagger.
CLICKS = {52:click_xy(18,1), 53:click_xy(18,2), 54:click_xy(24,1)}


def holes(side):
    if side == "left":
        local = [(5,-23), LCD_MOUNTS[2], (5,32.5), (121,34.5),
                 (12,138), (41,138), (66,138), (141.5,100), (112,147)]
        local.extend(LCD_MOUNTS[n] for n in (10,11,12))
    else:
        local = [(138,-23), (25,-25), (139,13.5), (23,14.5),
                 (136,119), (114,119), (84,119), (157,65), (54,128)]
        # EM3215 stator bolt circle (20.50 mm), separate from the rotor.
        local.extend((122+dx,-9+dy) for dx,dy in
                     ((-10.25,0),(5.125,-8.87676),(5.125,8.87676)))
        local.extend(TOUCH_MOUNTS[n] for n in (13,14,15,16))
    return [(round(ORIGIN[0]+x,5),round(ORIGIN[1]+y,5)) for x,y in local]


def outline(side):
    r = rear(side)
    if side == "left":
        points = [(0,r+4),(4,r),(122,r),(126,r+4),(126,43),(145,81),
                  (145,111),(123,133),(119,149),(115,153),(89,153),
                  (71,143),(4,143),(0,139),
                  # A 3 mm indent runs beside the tab, caps and shift rows.
                  (0,115.5),(3,112),(3,58),(0,54.5)]
    else:
        # The inner edge breaks into alternating steep and shallow facets.
        # It reaches full width only where it leaves the trackpad the same
        # border as the case's other sides.
        points = [(144,r+4),(140,r),(22,r),(18,r+4),(18,28),(6,40),(-3.5,44.5),
                  (-9.5,73.5),(-27.5,84),(-27.5,140),(-23.5,144),(29,144),
                  (48,134),(63,134),(80,124),(148,124),(160.5,112),
                  (160.5,64),(144,32)]
    return [(ORIGIN[0]+x,ORIGIN[1]+y) for x,y in points]
