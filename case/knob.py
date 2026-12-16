"""Rebuild the right-side motor cap and stator spacer using SolidCraft."""

from math import cos, radians, sin
from shell import HERE, Part, save

OUT = HERE / "knob"


def radial(distance, angle, z):
    a = radians(angle)
    return [f"({distance}) * ({v:.10f})" for v in (cos(a), sin(a))] + [z]


def cap():
    p = Part(diameter=36.8, thickness=4, rotorPCD=21, screw=1.9, head=3.7, recess=1.85,
             groove=1.55, bite=0.51)
    p.add("solid.cylinder", name="Rotor cover", diameter="diameter", height="thickness",
          base=[0, 0, 0], operation="new")
    # The drawing shows three threaded rotor holes and two unthreaded holes.
    # Only the three M1.6 threads belong to the bolt pattern.
    for i, angle in enumerate((30, 150, 270), 1):
        p.add("solid.hole", name=f"Rotor M1.6 {i}", diameter="screw", type="counterbore",
              cb_diameter="head", cb_depth="recess",
              position=radial("rotorPCD / 2", angle, "thickness"))
    for i in range(48):
        p.cut(f"Grip flute {i+1}", radial("diameter / 2 + groove / 2 - bite", 7.5*i + 3.75, -1),
              "groove", "thickness + 2")
    return p


def face():
    # A thin removable face conceals the fasteners and provides a visual index.
    p = Part(diameter=35.6, thickness=1.8)
    p.add("solid.cylinder", name="Dial face", diameter="diameter", height="thickness",
          base=[0, 0, 0], operation="new")
    p.add("solid.fillet", name="Rolled rim", edges=[[17.8,0,1.8]], radius=1.2)
    p.add("solid.box", name="Index mark", operation="cut", length=1.4,
          width=5.0, height=1.4, corner=[-0.7,10.5,"thickness - 0.55"])
    p.add("solid.fillet", name="Index corners", radius=0.67,
          edges=[[x,y,1.5] for x in (-0.7,0.7) for y in (10.5,15.5)])
    return p


def spacer():
    p = Part(outer=26, opening=13, height=4.4, statorPCD=20.5, screw=1.9, leadSlot=6.4)
    p.add("solid.cylinder", name="Stator seat", diameter="outer", height="height",
          base=[0, 0, 0], operation="new")
    p.cut("Sensor and magnet clearance", [0, 0, -0.5], "opening", "height + 1")
    # X right, Y away from the typist. H10..12 map to KiCad by reversing Y.
    for i, angle in enumerate((180, 60, -60), 10):
        p.cut(f"H{i} stator M1.6", radial("statorPCD / 2", angle, -0.5), "screw", "height + 1")
    # A full-depth opening faces the phase wire exit, opposite H11.
    a = radians(-120)
    slot = []
    for r, sign in ((0, -1), ("outer", -1), ("outer", 1), (0, 1)):
        slot.append([f"{r} * ({v:.10f}) + leadSlot * ({sign*w/2:.10f})"
                     for v, w in zip((cos(a), sin(a)), (-sin(a), cos(a)))])
    p.prism("Cable opening", [slot], "height + 1", "cut", base=-0.5)
    return p


if __name__ == "__main__":
    save(spacer(), OUT, "spacer")
    save(cap(), OUT, "cap")
    save(face(), OUT, "face")
