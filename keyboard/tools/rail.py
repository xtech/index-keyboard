"""Add a removable 5 mm handling rail to a temporary right-board assembly copy."""

from copy import deepcopy
from pathlib import Path
import sys

from geometry import ORIGIN, rear
from pcb import ROOT, library_part, uid
from sexpr import Q, dump, load, many, one


def mouse_bites(ref, x, y):
    name = "Keyboard:MouseBites_6x0.6mm_P1mm"
    source = deepcopy(library_part(name))
    fp = ["footprint", Q(name), ["layer", Q("F.Cu")], uid(ref), ["at", x, y]]
    for i, item in enumerate(source[2:]):
        if item[0] in ("version", "generator", "layer"):
            continue
        if item[0] == "property" and item[1] == "Reference":
            item[2] = Q(ref)
        if item[0] in ("property", "pad"):
            item.append(uid(f"{ref}/{i}"))
        fp.append(item)
    return fp


def add_rail(path):
    if path.name != "right.kicad_pcb" or path.samefile(ROOT / "right" / path.name):
        raise ValueError("Use a temporary manufacturing copy of right.kicad_pcb")
    pcb = load(path)
    ox, oy = ORIGIN
    y = oy + rear("right")
    left, right = ox + 22, ox + 140
    edges = [g for g in many(pcb, "gr_line") if one(g, "layer")[1] == "Edge.Cuts"
             and {tuple(map(float, one(g, tag)[1:])) for tag in ("start", "end")}
             == {(left, y), (right, y)}]
    if len(edges) != 1:
        raise ValueError("Expected the original straight rear edge before adding the rail")
    pcb.remove(edges[0])

    def line(a, b, mid=None):
        curve = [["mid", *mid]] if mid else []
        pcb.append(["gr_arc" if mid else "gr_line", ["start", *a], *curve, ["end", *b],
                    one(edges[0], "stroke"), ["layer", Q("Edge.Cuts")], uid(f"rail/{a}/{b}")])

    # Two 6 mm tabs. Semicircular ends match the 2 mm router path.
    gap, width, tab = 2, 5, 6
    inner, outer = y - gap, y - gap - width
    radius = gap / 2
    offset = tab / 2 + radius
    a, b = ox + 50, ox + 110
    line((left, outer), (right, outer))
    for end, center, sign in ((left, a, -1), (right, b, 1)):
        line((end, outer), (end, inner))
        for level in (inner, y):
            line((end, level), (center + sign*offset, level))
    for level in (inner, y):
        line((a + offset, level), (b - offset, level))
    for i, center in enumerate((a, b), 1):
        for sign in (-1, 1):
            x = center + sign*offset
            line((x, y), (x, inner), (x - sign*radius, y - radius))
        # A hole tangent to the final edge leaves the case outline intact after trimming.
        pcb.append(mouse_bites(f"MB{i}", center, y - .3))
    path.write_text(dump(pcb) + "\n", encoding="utf-8")


if __name__ == "__main__":
    add_rail(Path(sys.argv[1]))
