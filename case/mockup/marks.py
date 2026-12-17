"""Flush three-layer legends for the static INDEX print masters."""

from math import cos, pi, sin

from geometry import CLICKS, ROCKER_LABEL, ROCKER_SPACING, ROCKER_TEXT, keys, rocker_mark
from shell import local

INK = "#292a2f"
ACCENT = "#f15a31"
WORDS = {
    "left": "esc 1 2 3 4 5 tab Q W E R T caps A S D F G shift Z X C V B ctrl alt fn del space",
    "right": r"back 0 9 8 7 6 \ P O I U Y enter ; L K J H shift / . , M N M4 M3 M2 M1 space PTT",
}


def inlay(p, target, name, z, count, draw, color=INK):
    """Split exactly the removed volume into the second filament."""
    p.add("sketch.create", name=name+" outline", plane="XY", offset=f"{z} - inkDepth")
    draw()
    p.add("sketch.solve")
    p.add("sketch.finish")
    p.add("solid.extrude", name=name+" inlay", body_name=name, distance="inkDepth + 0.2",
          operation="cut", targets=[target], keep_removed=True)
    pieces = [name] + [f"{name} ({i})" for i in range(1, count)]
    p.add("appearance.assign", bodies=pieces, color=color)


def text(p, target, word, x, y, z, height, angle=0, spacing=0, align="center", name=None):
    def lettering():
        p.add("sketch.text", text=word, at=[x,y], height=height, align=align,
              vertical_align="middle", letter_spacing=spacing, angle=angle,
              font="Liberation Sans", bold=True)
    inlay(p, target, name or target+" type", z, len(word)+sum(c in "i;" for c in word), lettering)


def key_legends(p, side, numbers=None):
    """Inlay the legends of the keys numbered in 'numbers', or all of them."""
    p.add("parameters.add", name="inkDepth", expression="0.6 mm")
    for (n,u,v,angle),word in zip(keys(side), WORDS[side].split(), strict=True):
        if numbers is not None and n not in numbers:
            continue
        x,y = local((u,v))
        height = 4.65 if len(word)==1 else 4 if n==29 or len(word)==2 else 3.4
        text(p, f"SW{n}", word, x, y+(2.6 if n==30 else .15), "carrierGauge + capHeight",
             height, angle)
        if n == 30:
            inlay(p, "SW30", "Talk", "carrierGauge + capHeight", 2,
                  lambda: microphone(p, x, y-2.1), ACCENT)


def microphone(p, x, y):
    """Capsule and a single cradle with a 1 mm stem, sized for a 0.4 mm nozzle."""
    arc = [(cos(i*pi/12), sin(i*pi/12)) for i in range(13)]
    top = [(.94*a,.73+.94*b) for a,b in arc]
    capsule = top + [(-a,-b) for a,b in top]
    ring = [(-2.45,.1)] + [(-2.45*a,-.6-2.45*b) for a,b in arc[:6]]
    ring += [(-.5,-3),(-.5,-4),(.5,-4),(.5,-3)]
    ring += [(-2.45*a,-.6-2.45*b) for a,b in arc[7:]] + [(2.45,.1),(1.6,.1)]
    ring += [(1.6*a,-.6-1.6*b) for a,b in arc] + [(-1.6,.1)]
    for outline in [capsule,ring]:
        p.add("sketch.line", points=[[x+u,y+v] for u,v in outline], closed=True, infer=False)
    p.add("sketch.constraint.fix", fixed=True,
          entities=[f"l{i+1}" for i in range(len(capsule)+len(ring))])


def rocker_legend(p, side):
    """Outline the flag bezel and branch to its label, flush like the wordmark."""
    mark = rocker_mark(side)
    def outline():
        loops = [[[x,-y] for x,y in mark[k]] for k in ("outline", "inner")]
        for points in loops:
            p.add("sketch.line", points=points, closed=True, infer=False)
        p.add("sketch.constraint.fix", fixed=True,
              entities=[f"l{i+1}" for i in range(sum(map(len, loops)))])
    inlay(p, "Body1", "Flag outline", 21.3, 1, outline)
    x, y = mark["label"]
    # Open letter gaps keep at least one 0.4 mm extrusion between strokes.
    text(p, "Body1", ROCKER_LABEL, x, -y, 21.3, ROCKER_TEXT, spacing=ROCKER_SPACING,
         align="left", name="Flag label")


def shell_legends(p, side):
    p.add("parameters.add", name="inkDepth", expression="0.6 mm")
    rocker_legend(p, side)
    if side == "left":
        return
    for n,(x,y) in CLICKS.items():
        text(p, f"SW{n} cap", {52:"L",53:"R",54:"M"}[n], x,-y,25.4,3.8)
    text(p, "Body1", "INDEX", 80, 8, 21.3, 3.9, spacing=.65)
    def light():
        p.add("sketch.circle.center", center=[94,9], radius=.9)
        p.add("sketch.constraint.fix", entity="c1", fixed=True)
    inlay(p, "Body1", "Status light", 21.3, 1, light, ACCENT)
