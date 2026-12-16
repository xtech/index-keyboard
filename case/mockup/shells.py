"""Solid, flat-bottomed INDEX body mockups in the assembly's local coordinates."""

from math import cos, radians, sin

import shell
from button import CAP_Z
from keys import pocket
from rocker import AXIS_DEPTH, LENGTH, PIVOT, TILE

WHITE = "#f6f3eb"
DARK = "#292a2f"
ORANGE = "#f15a31"
GREY = "#bdbdb7"
DECK = 21.3


def shade(p, name, color):
    p.add("appearance.assign", bodies=[name], color=color)


def rounded(p, name, x, y, w, d, radius, bottom, top, color=None, cut=None):
    """Make an insert or the matching socket, with vertical rounded corners."""
    op = dict(operation="cut", targets=[cut]) if cut else dict(operation="new", body_name=name)
    p.add("solid.box", name=name, corner=[x-w/2, y-d/2, bottom], length=w, width=d,
          height=top-bottom, **op)
    p.add("solid.fillet", body=cut or name, name=name+" corners", radius=radius,
          edges=[[x+i*w/2, y+j*d/2, (bottom+top)/2] for i in (-1, 1) for j in (-1, 1)])
    if color:
        shade(p, name, color)


def cylinder(p, name, x, y, d, bottom, top, color):
    p.add("solid.cylinder", name=name, body_name=name, operation="new",
          base=[x, y, bottom], diameter=d, height=top-bottom)
    shade(p, name, color)


def panel(p, side):
    if side == "left":
        name, (x, y) = "Display", shell.LENS_XY
        w, d, _ = shell.LENS
        radius, gap, color = shell.LENS_RADIUS, .30, DARK
    else:
        name, (x, y) = "Touch surface", shell.TOUCH_XY
        w, d, _ = shell.TOUCH_COVER
        radius, gap, color = shell.TOUCH_RADIUS, .35, GREY
    # A narrow reveal around the flush insert remains visible in a single colour.
    rounded(p, name+" bed", x, -y, w+2*gap, d+2*gap, radius+gap, DECK-1.2, DECK+1,
            cut="Body1")
    if side == "right":
        p.add("solid.chamfer", body="Body1", name="Touch lip", distance=.30,
              edges=[[x, d/2+gap-y, DECK]])
    rounded(p, name, x, -y, w, d, radius, DECK-1.2, DECK, color)


def pointer(p):
    for n, (x, y) in shell.CLICKS.items():
        name = f"SW{n} cap"
        cylinder(p, name, x, -y, 14, DECK, CAP_Z, GREY)
        p.add("solid.chamfer", name=name+" shoulder", body=name,
              distance=1.05, edges=[[x+7, -y, CAP_Z]])
        p.add("solid.fillet", name=name+" roll", body=name,
              radius=.65, edges=[[x+7, -y, CAP_Z-1.05]])
    for i, (x, y) in enumerate(shell.MIC_PORTS, 1):
        name = f"Mic {i}"
        p.cut(name+" port", [x, -y, DECK-2.4], 1.8, 3)
        cylinder(p, name, x, -y, 1.8, DECK-2.4, DECK-1.8, DARK)
    for col in range(3):
        for row in range(4):
            p.cut(f"Dimple {col+1}.{row+1}", [17+3.1*col, -24-3.1*row, DECK-.5], 1.6, 1)


def dial(p):
    x, y = 122, 9
    # The 32 mm motor envelope flares at 45 degrees into the fluted ring.
    cylinder(p, "Dial", x, y, 36.8, DECK, 30.6, DARK)
    p.add("solid.chamfer", name="Dial foot", body="Dial", distance=2.4,
          edges=[[x+18.4, y, DECK]])
    for i in range(48):
        a = radians(7.5*i+3.75)
        r = 18.4+1.55/2-.51
        p.cut(f"Grip flute {i+1}", [x+r*cos(a), y+r*sin(a), DECK+.1], 1.55, 10)
    p.add("solid.cylinder", name="Dial face", operation="join", targets=["Dial"],
          base=[x, y, 30.6], diameter=35.6, height=1.8)
    p.add("solid.fillet", name="Dial rim", body="Dial", radius=1.2,
          edges=[[x+17.8, y, 32.4]])
    rounded(p, "Index channel", x, y+13, 1.4, 5, .65, 31.6, 33, cut="Dial")
    rounded(p, "Dial index", x, y+13, 1.4, 5, .65, 31.6, 32.2, ORANGE)


def prism(p, name, origin, x_dir, y_dir, loops, height, color):
    p.add("sketch.create", name=name+" profile",
          plane=dict(origin=origin, x_dir=x_dir, y_dir=y_dir))
    for points in loops:
        p.add("sketch.line", points=points, closed=True, infer=False)
    count = sum(map(len, loops))
    p.add("sketch.constraint.fix", entities=[f"l{i+1}" for i in range(count)], fixed=True)
    p.add("sketch.solve")
    p.add("sketch.finish")
    p.add("solid.extrude", name=name, operation="new", body_name=name, distance=height)
    shade(p, name, color)


def rocker(p, side):
    x, y = shell.rocker_xy(side)
    y = -y
    left = side == "left"
    w, d = (20, 41) if left else (41, 20)
    top, floor = 28.1, 23
    rounded(p, "Bezel", x, y, w, d, 6, DECK, top, DARK)
    p.add("solid.chamfer", name="Bezel bevel", body="Bezel", distance=1.5,
          edges=[[x, y+d/2, top]])
    p.add("solid.fillet", name="Bezel roll", body="Bezel", radius=1.8,
          edges=[[x, y+d/2, top-1.5]])
    w, d = (10.2, 33) if left else (33, 10.2)
    rounded(p, "Flag slot", x, y, w, d, 1.8, floor, top+1, cut="Bezel")
    p.add("solid.chamfer", name="Slot lip", body="Bezel", distance=.4,
          edges=[[x, y+d/2, top]])

    # Keep the as-assembled tilt, with a solid wedge in place of the moving hub.
    ax, ay = (0, 1) if left else (1, 0)
    tilt = radians(8.44 if left else -8.44)
    c, s = cos(tilt), sin(tilt)

    def point(u, v=0, h=0):
        run = u*c + (AXIS_DEPTH+h)*s
        z = 9.4 + PIVOT - u*s + (AXIS_DEPTH+h)*c
        return [x+ax*run-ay*v, y+ay*run+ax*v, z]

    a, b = [u*c+AXIS_DEPTH*s for u in (-LENGTH/2, LENGTH/2)]
    profile = [[a, -floor], [b, -floor], [b, -point(LENGTH/2)[2]], [a, -point(-LENGTH/2)[2]]]
    prism(p, "Flag", [x+ay*4.4, y-ax*4.4, 0], [ax, ay, 0], [0, 0, -1], [profile], 8.8, DARK)
    p.add("solid.fillet", name="Flag corners", body="Flag", radius=1.1,
          edges=[[x+ax*u-ay*v, y+ay*u+ax*v, floor+.5] for u in (a, b) for v in (-4.4, 4.4)])
    p.add("solid.combine", name="Fixed flag", operation="join", target="Bezel", tools=["Flag"])

    tile = [[-7, -3.8], [7, -3.8], [7, 3.8], [-7, 3.8]]
    bar = [[-.9, -2.2], [.9, -2.2], [.9, 2.2], [-.9, 2.2]]
    for name, u, color in (("Dot", -8, ORANGE), ("Bar", 8, WHITE)):
        prism(p, name, point(u), [ax*c, ay*c, -s], [-ay, ax, 0],
              [tile, bar] if name == "Bar" else [tile], TILE, color)
        p.add("solid.fillet", name=name+" corners", body=name, radius=.85,
              edges=[point(u+i, j, TILE/2) for i, j in tile])
        if name == "Dot":
            p.add("solid.cylinder", name="Dot opening", operation="cut", targets=[name],
                  base=point(u, h=-.1), axis=[ax*s, ay*s, c], height=TILE+.2, diameter=3.2)


def enclosure(side):
    p = shell.Part()
    shell.rounded_profile(p, side, "Enclosure", shell.outer(side), DECK, "new", 0, 10)
    rear = 4-shell.rear(side)
    for name, z, direction, radius in (("Base", 0, 1, 2.2), ("Crown", DECK, -1, 2.8)):
        p.add("solid.chamfer", name=name+" bevel", edges=[[55, rear, z]], distance=2)
        p.add("solid.fillet", name=name+" roll", edges=[[55, rear, z+direction*2]], radius=radius)
    shade(p, "Body1", WHITE)
    pocket(p, side)
    panel(p, side)
    rocker(p, side)
    if side == "right":
        pointer(p)
        dial(p)
    return p
