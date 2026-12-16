"""Generate one printable INDEX rocker set, used on each half.

World X follows the line between the two cores. The frame prints upright.
The flag prints face down, with the magnet pockets upward. The axle bores
have 45 degree roofs for support-free printing.
"""

from math import asin, atan, cos, degrees, hypot, radians, sin
from shell import HERE, Part, save, rounded_box

OUT = HERE / "rocker"
PIVOT = 14.8
STOP = 13.25
LENGTH = 31.2
WING = 1.75
AXIS_DEPTH = 2.5
TILE = 0.6
COIL_RADIUS = 8.5 / 2  # SLP0810R-102MTT maximum body envelope
COIL_HEIGHT = 12.0
COIL_CENTER = 8
COIL_HOLE = 10.2


def axle_cut(p, axis):
    # The XZ sketch uses -Z for its vertical coordinate. The crown is at
    # sqrt(2) radii above the shaft, tangent to the circular bearing surface.
    section = [[0, f"-{axis} - bore * 0.7071067812"]]
    for i in range(37):
        a = radians(135 + 7.5*i)
        section.append([f"bore * ({cos(a)/2:.10f})", f"-{axis} - bore * ({sin(a)/2:.10f})"])
    p.add("sketch.create", name="Axle section", plane="XZ", offset=-8)
    p.add("sketch.line", points=section, closed=True, infer=False)
    p.add("sketch.solve")
    p.add("sketch.finish")
    p.add("solid.extrude", name="Axle clearance", distance=16, operation="cut")


def frame():
    p = Part(web=1.6, pivot=PIVOT, stop=STOP, bore=2.1, coilHole=COIL_HOLE,
             halfSpan=17.8, halfWidth=6.9)
    # Taper both ends so the frame clears the plate's H3 ear on the right.
    perimeter = [["-halfSpan", -4], [-9.5, "-halfWidth"], [9.5, "-halfWidth"],
                 ["halfSpan", -4], ["halfSpan", 4], [9.5, "halfWidth"],
                 [-9.5, "halfWidth"], ["-halfSpan", 4]]
    p.prism("Bonding flange", [perimeter], "web", "new")
    for x, name in ((-COIL_CENTER, "L1"), (COIL_CENTER, "L2")):
        p.cut(f"{name} opening", [x, 0, -0.5], "coilHole", "web + 1")
    for y, name in (("-halfWidth", "Front"), (4.7, "Rear")):
        p.add("solid.box", name=f"{name} bearing", length=5.6, width="halfWidth - 4.7",
              corner=[-2.8, y, "web"], height="pivot + 2.5 - web", operation="join")
    for x, name in ((-16.9, "Left"), (14, "Right")):
        p.add("solid.box", name=f"{name} stop", length=2.9, width=4.8,
              corner=[x, -2.4, "web"], height="stop - web", operation="join")
    axle_cut(p, "pivot")
    return p


def flag():
    p = Part(span=LENGTH, wing=WING, faceDepth=AXIS_DEPTH, bore=2.3,
             magnetSeat=4.2, pocketDepth=1.1)
    p.add("solid.box", name="Flag", length="span", width=8.8, height="wing",
          corner=["-span / 2", -4.4, 0], operation="new")
    p.add("solid.fillet", name="Rounded tips", radius=1.1,
          edges=[[x, y, WING/2] for x in (-LENGTH/2, LENGTH/2) for y in (-4.4, 4.4)])
    p.add("solid.box", name="Axle hub", length=5.6, width=8.8, height="faceDepth + 2.5 - wing",
          corner=[-2.8, -4.4, "wing"], operation="join")
    for x, name in ((-COIL_CENTER, "L1"), (COIL_CENTER, "L2")):
        p.cut(name+" magnet seat", [x, 0, "wing - pocketDepth"], "magnetSeat", "pocketDepth + 1")
    axle_cut(p, "faceDepth")
    return p


def tile(on):
    p = Part(stock=TILE)
    p.add("solid.box", name="Colour insert", length=14, width=7.6, height="stock",
          corner=[-7, -3.8, 0], operation="new")
    p.add("solid.fillet", name="Round corners", radius=0.85,
          edges=[[x, y, TILE/2] for x in (-7, 7) for y in (-3.8, 3.8)])
    if on:
        p.add("solid.box", name="Bar", length=1.8, width=4.4, height="stock + 1",
              corner=[-0.9, -2.2, -0.5], operation="cut")
    else:
        p.cut("Dot", [0, 0, -0.5], 3.2, "stock + 1")
    return p


def shroud():
    # Print the visible face on the bed. The cavity widens above it,
    # leaving a thin lip around the flag without a bridge over the axle.
    p = Part(height=6.8, lip=1)
    rounded_box(p,"left","Indicator surround",-20.5,20.5,-10,10,6,0,"height",3.4,"new")
    p.add("solid.chamfer", name="Face-down print lead", edges=[[0,10,0]], distance=1.5)
    p.add("solid.fillet", name="Soft shoulder", edges=[[0,10,1.5]], radius=1.8)
    rounded_box(p,"left","Inside",-17.95,17.95,-7.55,7.55,3.8,"lip","height",4)
    rounded_box(p,"left","Flag slot",-16.5,16.5,-5.1,5.1,1.8,-1,3,0.5)
    p.add("solid.chamfer", name="Bezel", edges=[[0,5.1,0]], distance=0.4)
    return p


def check_motion():
    # Solve z(tip) = STOP. Both stops are identical. Check the lowest point
    # over a centered, maximum-size coil at that angle.
    arm, height = LENGTH/2, AXIS_DEPTH-WING
    tilt = atan(height/arm) + asin((PIVOT-STOP)/hypot(arm, height))
    contact = arm*cos(tilt) + height*sin(tilt)
    radial_gap = COIL_HOLE/2 - COIL_RADIUS
    center_gap = PIVOT + (height - COIL_CENTER*sin(tilt))/cos(tilt) - COIL_HEIGHT
    coil_gap = center_gap - COIL_RADIUS*sin(tilt)/cos(tilt)
    high = PIVOT + 15*sin(tilt) + (AXIS_DEPTH + TILE)*cos(tilt)
    assert 14 < contact < 16.9 and radial_gap > 0.5 and coil_gap > 0.5 and high < 20.5
    print(f"Tilt ±{degrees(tilt):.2f}°, radial clearance {radial_gap:.2f} mm, "
          f"wing clearance {coil_gap:.2f} mm at coil edge and {center_gap:.2f} mm "
          f"at center, height {high:.2f} mm")


if __name__ == "__main__":
    check_motion()
    save(shroud(), OUT, "shroud")
    save(frame(), OUT, "frame")
    save(flag(), OUT, "flag")
    save(tile(False), OUT, "dot")
    save(tile(True), OUT, "bar")
