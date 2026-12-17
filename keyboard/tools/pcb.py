"""Rebuild the unrouted KiCad 10 boards from the actual schematic netlists."""

from collections import defaultdict
from functools import cache
from pathlib import Path
import argparse
import copy
import math
import os
import subprocess
import tempfile
import uuid

from sexpr import Q, dump, load, many, one, parse


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
LAYERS = parse("""(layers
    (0 "F.Cu" signal) (4 "In1.Cu" signal) (6 "In2.Cu" signal) (2 "B.Cu" signal)
    (9 "F.Adhes" user "F.Adhesive") (11 "B.Adhes" user "B.Adhesive")
    (13 "F.Paste" user) (15 "B.Paste" user)
    (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen")
    (1 "F.Mask" user) (3 "B.Mask" user)
    (17 "Dwgs.User" user "User.Drawings") (19 "Cmts.User" user "User.Comments")
    (21 "Eco1.User" user "User.Eco1") (23 "Eco2.User" user "User.Eco2")
    (25 "Edge.Cuts" user) (27 "Margin" user)
    (31 "F.CrtYd" user "F.Courtyard") (29 "B.CrtYd" user "B.Courtyard")
    (35 "F.Fab" user) (33 "B.Fab" user)
)""")


def uid(name):
    return ["uuid", Q(str(uuid.uuid5(uuid.NAMESPACE_URL, "index/" + name)))]


@cache
def library_part(name):
    lib, part = name.split(":")
    roots = [
        ROOT,
        Path(os.getenv("KICAD10_FOOTPRINT_DIR", "/usr/share/kicad/footprints")),
        Path("/usr/local/share/kicad/footprints"),
    ]
    for base in (Path.home() / ".local/share/flatpak", Path("/var/lib/flatpak")):
        roots.extend(base.glob("runtime/org.kicad.KiCad.Library.Footprints/*/stable/active/files/footprints"))
    for root in roots:
        path = root / (lib + ".pretty") / (part + ".kicad_mod")
        if path.is_file():
            return load(path)
    raise FileNotFoundError(f"{name} missing. Set KICAD10_FOOTPRINT_DIR to the stock footprint directory.")


def netlist(schematic):
    # KiCad's native export keeps path separators distinct from literal
    # slashes in pin-derived net names (e.g. GPIO42{slash}ADC1).
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "design.net"
        subprocess.run([TOOLS / "kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr",
                        "-o", target, schematic], check=True)
        design = load(target)
    components = {one(c, "ref")[1]: c for c in many(one(design, "components"), "comp")}
    pins = defaultdict(dict)
    for net in many(one(design, "nets"), "net"):
        for node in many(net, "node"):
            fields = [["net", one(net, "name")[1]]]
            for key in ("pinfunction", "pintype"):
                if item := one(node, key):
                    fields.append(item)
            pins[one(node, "ref")[1]][one(node, "pin")[1]] = fields
    return components, pins


def flip_layers(item):
    """Turn a four-layer board over, including surface layers and inner copper."""
    for layer in many(item, "layer") + many(item, "layers"):
        for i, value in enumerate(layer[1:], 1):
            if value.startswith(("F.", "B.")):
                layer[i] = Q(("B" if value[0] == "F" else "F") + value[1:])
            elif value in ("In1.Cu", "In2.Cu"):
                layer[i] = Q("In2.Cu" if value == "In1.Cu" else "In1.Cu")


def mirror(item):
    """Flip a local footprint element across its X axis, before rotation."""
    flip_layers(item)
    if corners := one(item, "chamfer"):
        flipped = {"top_left":"bottom_left", "bottom_left":"top_left",
                   "top_right":"bottom_right", "bottom_right":"top_right"}
        corners[1:] = [flipped[corner] for corner in corners[1:]]
    for tag in ("at", "start", "end", "center", "mid", "xy"):
        for point in many(item, tag):
            point[2] = -float(point[2])
    if effects := one(item, "effects"):
        justify = one(effects, "justify")
        if not justify:
            effects.append(["justify", "mirror"])
        elif "mirror" in justify:
            justify.remove("mirror")
            if len(justify) == 1:
                effects.remove(justify)
        else:
            justify.append("mirror")
    for pts in many(item, "pts"):
        mirror(pts)
    if primitives := one(item, "primitives"):
        for shape in primitives[1:]:
            mirror(shape)


def rotate(x, y, angle):
    """KiCad's positive angles are counterclockwise, with Y pointing down."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return c*x + s*y, c*y - s*x


def footprint(component, pads, pose, label, side):
    ref = one(component, "ref")[1]
    name = one(component, "footprint")[1]
    source = copy.deepcopy(library_part(name))
    x, y, angle, *back = pose
    bottom = bool(back and back[0])
    identity = f"{side}/{ref}"
    fp = ["footprint", Q(name), ["layer", Q("B.Cu" if bottom else "F.Cu")],
          uid(identity), ["at", x, y, angle]]
    for tag in ("descr", "tags"):
        if info := one(source, tag):
            fp.append(info)
    sheet = one(component, "sheetpath")
    path = one(sheet, "tstamps")[1] + one(component, "tstamps")[1]
    fields = {one(p, "name")[1]: one(p, "value", ["value", ""])[1]
              for p in many(component, "property")}
    fp.extend([["path", Q(path)], ["sheetname", one(sheet, "names")[1]],
               ["sheetfile", Q(Path(fields["Sheetfile"]).name)]])
    if units := one(component, "units"):
        fp.append(["units", *[["unit", one(u, "name"),
                               ["pins", *[one(p, "num")[1] for p in many(one(u, "pins"), "pin")]]]
                             for u in many(units, "unit")]])

    # Some stock footprints omit empty fields. Carry the schematic fields
    # across even in those cases, and respect its BOM settings.
    names = {one(f, "name")[1]: f[2] if len(f) > 2 else Q("")
             for f in many(one(component, "fields"), "field")}
    names.pop("Footprint", None)
    names.update(Reference=ref, Value=one(component, "value")[1])
    existing = {p[1] for p in many(source, "property")}
    for key in names:
        if key not in existing and names[key]:
            source.append(["property", Q(key), names[key], ["at", 0, 0],
                           ["layer", Q("F.Fab")], ["hide", "yes"],
                           ["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]]])
    if attr := one(source, "attr"):
        for flag in ("exclude_from_bom", "dnp"):
            if flag in attr:
                attr.remove(flag)
            if flag in fields:
                attr.append(flag)
    remaining = set(pads)
    for i, item in enumerate(source[2:]):
        tag = item[0]
        if side == 'touchpad' and ref == 'J1' and tag == 'model':
            # Only the solder tails pass through J1. The insulator sits on J8.
            continue
        if tag in {"version", "generator", "generator_version", "layer", "descr", "tags"}:
            continue
        if tag == "pad" or tag == "property" or tag.startswith("fp_"):
            if old := one(item, "uuid"):
                item.remove(old)
            item.append(uid(f"{identity}/{tag}/{i}"))
            if bottom:
                mirror(item)
            # Unlike coordinates, pad and text angles in the board are absolute.
            if at := one(item, "at"):
                local = float(at[3]) if len(at) > 3 else 0
                at[3:] = [(angle + (-local if bottom else local)) % 360]
        if tag == "pad" and item[1]:
            pin = item[1]
            if pin in pads:
                item.extend(pads[pin])
                remaining.discard(pin)
            elif pin != "MP":
                raise ValueError(f"{ref} pad {pin} missing from schematic")
        if tag == "property":
            if item[1] in names:
                item[2] = Q(names[item[1]])
            if item[1] == "Value" and not one(item, "hide"):
                item.append(["hide", "yes"])
            if item[1] == "Reference" and label:
                dx, dy, *rotation = label
                one(item, "at")[1:] = [*rotate(dx, dy, -angle), *(rotation or [0])]
                font = one(one(item, "effects"), "font")
                font[1:] = [["size", 0.8, 0.8], ["thickness", 0.12]]
        fp.append(item)
    if remaining:
        raise ValueError(f"{ref} on {name} has no pads for {sorted(remaining)}")
    return fp


def placement_zones(side):
    """Reserve the buck switch node and keep pours out of the touch field."""
    if side != "touchpad":
        from pcb_layout import layout
        # RP2350 Figure 27. Remove inner-plane copper directly under L3
        # and LX. Leave room on either side for the future return vias.
        positions, _, _ = layout(side)
        x, y = positions["L3"][:2]
        pin = positions["U1"][1] - 4.5
        outline = [(x-1.2, y-1), (x+1.2, y-1), (x+1.2, y+1), (x+.35, y+1.85),
                   (x+.35, pin), (x-.85, pin), (x-.85, y+1), (x-1.2, y+1)]
        points = ' '.join(f'(xy {px:.3f} {py:.3f})' for px,py in outline)
        return [parse(f'''(zone (net "") (layer "In1.Cu")
            {dump(uid(side+"/buck"))} (name "{side} VREG_LX")
            (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.1)
            (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed)
                     (copperpour not_allowed) (footprints allowed))
            (polygon (pts {points})))''')]
    from geometry import ORIGIN, TOUCH_XY, TOUCH_SIZE
    x, y = (a+b for a,b in zip(ORIGIN, TOUCH_XY))
    w, h = TOUCH_SIZE
    return [parse(f'''(zone (net "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu")
        {dump(uid("touchpad/field"))} (name "E1 sensing field")
        (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.1)
        (keepout (tracks allowed) (vias allowed) (pads allowed)
                 (copperpour not_allowed) (footprints allowed))
        (polygon (pts (xy {x-w/2} {y-h/2}) (xy {x+w/2} {y-h/2})
                      (xy {x+w/2} {y+h/2}) (xy {x-w/2} {y+h/2}))))''')]


def board(side, components, pins, positions, refs, edges, legends):
    missing = components.keys() - positions.keys()
    extra = positions.keys() - components.keys()
    if missing or extra:
        raise ValueError(f"{side}: missing placements {sorted(missing)}, extra placements {sorted(extra)}")
    data = ["kicad_pcb", ["version", 20260206], ["generator", Q("index")],
            ["general", ["thickness", 1.6]], ["paper", Q("A3")],
            ["title_block", ["title", Q(f"INDEX / {side.upper()}")], ["comment", 1, Q("Placement only")]],
            LAYERS, ["setup", ["pad_to_mask_clearance", 0]]]
    for ref, comp in components.items():
        data.append(footprint(comp, pins[ref], positions[ref], refs.get(ref), side))
    if side == "left":
        from geometry import FIXED_LCD, LCD_ACTIVE, LCD_OFFSET, LCD_SIZE, xy
        x,y = xy(side, *FIXED_LCD)
        rectangles = [("lcd/module", LCD_SIZE, (0,0)), ("lcd/active", LCD_ACTIVE, LCD_OFFSET)]
    else:
        from geometry import ORIGIN, TOUCH_BOARD_SIZE, TOUCH_BOARD_XY, TOUCH_SIZE, TOUCH_XY
        x,y = ORIGIN
        rectangles = [("touch/field", TOUCH_SIZE, TOUCH_XY)]
        if side == 'right':
            rectangles.append(("touch/board", TOUCH_BOARD_SIZE, TOUCH_BOARD_XY))
    for name, (w,h), (dx,dy) in rectangles:
        data.append(["gr_rect", ["start", x+dx-w/2, y+dy-h/2], ["end", x+dx+w/2, y+dy+h/2],
                     ["stroke", ["width", 0.12], ["type", "dash"]], ["fill", "no"],
                     ["layer", Q("Dwgs.User")], uid(f"{side}/{name}")])
    for i, (start, end) in enumerate(zip(edges, edges[1:] + edges[:1])):
        data.append(["gr_line", ["start", *start], ["end", *end],
                     ["stroke", ["width", 0.1], ["type", "solid"]],
                     ["layer", Q("Edge.Cuts")], uid(f"{side}/edge/{i}")])
    for text, x, y, angle, size in legends:
        data.append(["gr_text", Q(text), ["at", x, y, angle],
                     ["layer", Q("F.SilkS")], uid(f"{side}/legend/{text}"),
                     ["effects", ["font", ["size", size, size], ["thickness", size * 0.15]]]])
    data.extend(placement_zones(side))
    return dump(data) + "\n"


def build(side):
    from geometry import outline
    from pcb_layout import layout
    base = ROOT / side / side
    target = base.with_suffix(".kicad_pcb")
    if target.exists():
        previous = load(target)
        zones = many(previous, "zone")
        if (any(one(previous, tag) for tag in ("segment", "arc", "via"))
                or zones and zones != placement_zones(side)):
            raise ValueError(f"{target} already has copper features. Refusing to overwrite routing.")
    components, pins = netlist(base.with_suffix(".kicad_sch"))
    if side == 'touchpad':
        import touchpad
        positions, refs, legends = touchpad.layout()
        edges = touchpad.outline()
    else:
        positions, refs, legends = layout(side)
        edges = outline(side)
    data = board(side, components, pins, positions, refs, edges, legends)
    target.write_text(data, encoding="utf-8")
    print(f"{target.name}: placed {len(positions)} footprints")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    projects = ("left", "right", "touchpad")
    parser.add_argument("side", nargs="?", choices=projects)
    args = parser.parse_args()
    for side in ([args.side] if args.side else projects):
        build(side)
    import joined
    joined.build()
