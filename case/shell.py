"""Generate INDEX switch plates and trays with the SolidCraft command-line tool.

The local PCB origin is the rear left of the unextended outline. To assemble the
printable solids with the PCB top at z=0, move the tray down 9.4 mm and plate up
3.5 mm. Viewed from above, positive Y runs away from the typist.
"""

from pathlib import Path
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "keyboard" / "tools"))
from geometry import ORIGIN, WIDTH, PITCH, holes, keys, key_width, outline, rear, rear_ports, CLICKS, rocker_xy
from geometry import TOUCH_BOARD_XY, TOUCH_BOARD_SIZE, TOUCH_XY, TOUCH_MOUNTS, TOUCH_SIZE
from geometry import FIXED_LCD, LCD_OFFSET, LCD_MOUNTS, LCD_SIZE, MIC_PORTS

LCD_STANDOFF = 5.8
LENS_XY = tuple(a+b for a,b in zip(FIXED_LCD, LCD_OFFSET))
LENS = (72, 56, 1.5)
LENS_RADIUS = 4.5
TOUCH_STANDOFF = 8.2
TOUCH_COVER = (TOUCH_SIZE[0]+2, TOUCH_SIZE[1]+2, 2)
TOUCH_RADIUS = 2.5
TOUCH_BOND = .1
MIC_SEAT = 1.6  # Above PCB. Allow 1.1 mm package height and 0.5 mm compressed foam.
MIC_SIZE = (4, 2, 1.1)  # MSM261DGT003, long axis parallel to the rear edge.
MIC_GASKET = (3.2, 1.1, .7)  # Outside diameter, bore and free thickness including adhesive.


def local(p):
    return round(p[0] - ORIGIN[0], 5), round(ORIGIN[1] - p[1], 5)


def offset_polygon(points, distance):
    """Offset each straight edge; miter adjacent edges at their intersection."""
    def normal(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        scale = math.hypot(dx, dy)
        return -dy / scale, dx / scale

    # 'points' runs clockwise in the SolidCraft XY plane.
    ns = [normal(a, b) for a, b in zip(points, points[1:] + points[:1])]
    result = []
    for i, vertex in enumerate(points):
        a, b = ns[i-1], ns[i]
        divisor = 1 + a[0]*b[0] + a[1]*b[1]
        result.append([f"{p} + ({(u+v)/divisor:.10f}) * ({distance})"
                       for p, u, v in zip(vertex, a, b)])
    return result


class Part:
    def __init__(self, **parameters):
        self.commands = []
        for name, mm in parameters.items():
            self.add("parameters.add", name=name, expression=f"{mm} mm")

    def add(self, command, **params):
        self.commands.append(dict(command=command, params=params))

    def prism(self, name, profiles, height, operation, base=0):
        self.add("sketch.create", plane="XY", name=name+" outline", offset=base)
        for points in profiles:
            self.add("sketch.line", points=points, closed=True, infer=False)
        self.add("sketch.solve")
        self.add("sketch.finish")
        self.add("solid.extrude", distance=height, operation=operation, name=name)

    def cut(self, name, base, diameter, height, axis=(0, 0, 1)):
        self.add("solid.cylinder", name=name, diameter=diameter, base=base,
                 axis=axis, height=height, operation="cut")


def board_x(side, x):
    return x if side == "left" else WIDTH - x


def contour(side, points):
    """Convert physical XY coordinates to the handed convention of fit.py."""
    return [(board_x(side,x),y,r) for x,y,r in points]


def outer(side):
    top=rear(side)-4
    if side=="left":
        points=[(-5,top,6),(131,top,6),(131,42,10),(150,80,10),(150,113,7),
                (127.5,135.5,6),(122,158,7),(88,158,7),(70,148,8),(-5,148,7),
                (-5,113.5,5),(-2,110,5),(-2,60,5),(-5,56.5,5)]
    else:
        points=[(13,top,6),(149,top,6),(149,31,9),(165.5,63,10),(165.5,114,7),
                (150,129,7),(81,129,6),(64,139,7),(49,139,7),(30,149,7),
                (-32.5,149,7),(-32.5,81,5),(-14,70,4),(-8,41,4),(3,36,4),(13,26,5)]
    return contour(side,points)


def wells(side):
    """Follow the outside of each horizontal row and the angled thumb key."""
    rows = {}
    for n,x,y,a in keys(side):
        x,y = x-ORIGIN[0],y-ORIGIN[1]
        if n == 29:
            thumb = x,y,a
        else:
            # The right PTT switch is outside the matrix but shares Y's well.
            # A wide key adds its extra half-width on both sides of its switch.
            extra=PITCH*(key_width(side,n)-1)/2
            rows.setdefault(y,[]).extend((x-extra,x+extra))
    half=9.8   # 0.7 mm radial clearance past each 18.2 mm key skirt.
    left,right=[],[]
    for y,row in sorted(rows.items()):
        for edge,x in ((left,min(row)-half), (right,max(row)+half)):
            if edge:
                prev=edge[-1][0]
                wider=(x<prev) if edge is left else (x>prev)
                step=y-half if wider else y-PITCH+half
                edge += [(prev,step,1.1 if wider else 1.9),(x,step,1.9 if wider else 1.1)]
            else:
                edge.append((x,y-half,1.9))
            if y==max(rows):
                edge.append((x,y+half,1.9))
    x,y,a=thumb
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    w=half+PITCH*(key_width(side,29)-1)/2
    bar=[(x+c*u+s*v,y-s*u+c*v,1.9) for u,v in
         ((-w,-half),(w,-half),(w,half),(-w,half))]
    return [contour(side,right+left[::-1]),contour(side,bar)]


def mounts(side):
    # H10 through H12 on the right fasten only the stator to its PCB.
    for i, point in enumerate(holes(side), 1):
        if side == "left" or i not in (10, 11, 12):
            yield i, point


def rounded_profile(part, side, title, contour, height, operation, base, pick):
    points = [[board_x(side, x), -y] for x, y, _ in contour]
    part.add("sketch.create", plane="XY", name=title+" outline", offset=base)
    part.add("sketch.line", points=points, closed=True, infer=False)
    part.add("sketch.constraint.fix", entities=[f"l{i+1}" for i in range(len(points))], fixed=True)
    part.add("sketch.solve")
    part.add("sketch.finish")
    part.add("solid.extrude", name=title, distance=height, operation=operation)
    for r in dict.fromkeys(p[2] for p in contour):
        edges = [[*pt, pick] for pt, (_, _, radius) in zip(points,contour) if radius == r]
        if r:
            part.add("solid.fillet", name=f"{title} R{r}", edges=edges, radius=r)


def box(part, side, name, x0, x1, y0, y1, base, height, op="cut"):
    part.add("solid.box", name=name, operation=op, length=x1-x0, width=y1-y0,
             corner=[min(board_x(side,x0), board_x(side,x1)), -y1, base], height=height)


def board_pocket(part, side, base, depth):
    contour = list(map(local, outline(side)))
    if side == "right":
        contour.reverse()
    part.prism("Board pocket", [offset_polygon(contour, "pcbGap")],
               depth, "cut", base=base)


def plugs(part, side, base):
    # The upper and lower halves meet midway up the cable strain relief.
    for name,x in rear_ports(side):
        width,drop = (16,3.2) if name=="USB-C" else (14,2.4)
        box(part, "left", name+" plug relief", x-width/2, x+width/2,
            rear(side)-6, rear(side)+1, -1 if base else 9.4-drop, 7.7 if base else drop+1)


def tray(side):
    part = Part(floorThickness=2.4, pcbGap=0.5, cavity=7, board=1.6, post=5, pilot=1.65)
    rounded_profile(part, side, "Lower shell", outer(side), "floorThickness + cavity", "new", 0, 4.7)
    part.add("solid.chamfer", name="Print lead", edges=[[55,4-rear(side),0]], distance=2)
    part.add("solid.fillet", name="Underside roll", edges=[[55,4-rear(side),2]], radius=2.2)
    board_pocket(part, side, "floorThickness", "cavity + 1")
    plugs(part, side, False)
    # H10 through H12 are dedicated to the right-hand motor stator.
    for i, point in mounts(side):
        x, y = local(point)
        part.add("solid.cylinder", name=f"H{i} support", base=[x, y, "floorThickness"],
                 diameter="post", height="cavity - board", operation="join")
        part.cut(f"H{i} M2 pilot", [x, y, "floorThickness + 0.4"], "pilot", "cavity")
    return part


def rounded_box(p, side, title, x0, x1, y0, y1, r, base, height, pick, op="cut"):
    box(p, side, title, x0, x1, y0, y1, base, height, op)
    edges = [[board_x(side,x),-y,pick] for x in (x0,x1) for y in (y0,y1)]
    p.add("solid.fillet", name=title+" corners", edges=edges, radius=r)


def fascia(side):
    # The removable shell sits on the rim, spanning the switch plate.
    # All Z positions here are relative to the main PCB's top surface.
    microphones = dict(micSeat=MIC_SEAT, micBoss=4.8, micBore=1.8) if side=="right" else {}
    p = Part(pcbGap=0.5, rise=11.9, crown=2.8, headRelief=7.6, **microphones)
    rounded_profile(p, side, "Surround", outer(side), "rise", "new", 0, 5)
    p.add("solid.chamfer", name="Face-down print lead", edges=[[55,4-rear(side),11.9]], distance=2)
    p.add("solid.fillet", name="Shoulder roll", edges=[[55,4-rear(side),9.9]], radius="crown")
    titles = ("Key well","Space well")
    for title,profile in zip(titles,wells(side)):
        rounded_profile(p, side, title, profile, "rise + 2", "cut", -1, 8)
        x,y,_=profile[0]
        u,v,_=profile[1]
        p.add("solid.chamfer", name=title+" lip", distance=.30,
              edges=[[board_x(side,(x+u)/2),-(y+v)/2,11.9]])
    # The relieved underside clears the electronics, spacers, plate and
    # low-profile screw heads. The perimeter is the bonding surface.
    board_pocket(p, side, -1, "headRelief + 1")
    plugs(p, side, True)
    cx,cy = rocker_xy(side)
    rx,ry = (7.9,18.2) if side=="left" else (18.2,7.9)
    rounded_box(p, "left", "Indicator window", cx-rx,cx+rx,cy-ry,cy+ry,4.7,7,6,9.5)
    p.add("solid.chamfer", name="Window lip", edges=[[cx,-cy-ry,11.9]], distance=0.7)
    if side == "right":
        # A separate vertical tube follows each top port. The foam closes
        # the last 0.5 mm of the path without rigid contact with the PCB.
        for n,(x,y) in enumerate(MIC_PORTS,1):
            p.add("solid.cylinder", name=f"MIC{n} gasket seat", operation="join",
                  base=[x,-y,"micSeat"], diameter="micBoss", height="headRelief - micSeat + 0.1")
            p.cut(f"MIC{n} sound port", [x,-y,"micSeat - 0.5"], "micBore", "rise - micSeat + 1")
        p.cut("Dial throat", [122,9,7], 33.4, 6)
        p.add("solid.chamfer", name="Dial reveal", edges=[[122,25.7,11.9]], distance=.55)
        for n,(x,y) in CLICKS.items():
            rounded_box(p,"left",f"SW{n} guide",x-4.1,x+4.1,y-2.3,y+2.3,1.1,7,6,9.5)
            box(p,"left",f"SW{n} shoulders",x-5.8,x+5.8,y-1.6,y+1.6,7,3.75)
        # The riser and flush cover stay on the main board when removing
        # the fascia. The underside relief leaves 1.2 mm above the fixings.
        x,y = TOUCH_BOARD_XY
        a,b = (d/2+.6 for d in TOUCH_BOARD_SIZE)
        rounded_box(p,"left","Trackpad board relief",x-a,x+a,y-b,y+b,1.2,7,3.7,9)
        x,y = TOUCH_XY
        a,b = (d/2+.35 for d in TOUCH_COVER[:2])
        rounded_box(p,"left","Touch surface",x-a,x+a,y-b,y+b,TOUCH_RADIUS+.35,10,3,11)
        p.add("solid.chamfer",name="Touch lip",distance=.30,edges=[[x,b-y,11.9]])
        # Shallow, face-down dimples stop just above the PTT skirt.
        for column in range(3):
            for row in range(4):
                x,y = 17 + 3.1*column, -24 - 3.1*row
                p.cut(f"Dimples {column+1}.{row+1}", [x,y,11.4], 1.6, 1)
    else:
        # With the visible face on the bed, both steps widen upwards.
        # The lens is edge-bonded flush. No bridge spans the display.
        x,y = FIXED_LCD
        a,b = (d/2+.8 for d in LCD_SIZE)
        rounded_box(p,side,"HS32B01A relief",x-a,x+a,y-b,y+b,1.2,7,3.3,9)
        x,y = LENS_XY
        a,b = (d/2+.3 for d in LENS[:2])
        rounded_box(p,side,"Cover glass",x-a,x+a,y-b,y+b,LENS_RADIUS+.3,10,3,11)
    return p


def plate(side):
    part = Part(sheet=1.5, clip=14, screw=2.4)
    if side=="left":
        profile=[(1,29.5),(9,29.5),(13,33.5),(115,33.5),(117,31.5),
                 (125,31.5),(125,43),(144,81),(144,110),(122,132),
                 (118,148),(114,152),(90,152),(71,142),(5,142),(1,138),
                 (1,116),(4,112.5),(4,57.5),(1,54)]
    else:
        # Keep the SW54 passage above the sensor header and clear H14.
        profile=[(19,11.5),(26,11.5),(29,14.5),(134,14.5),(137,11),
                 (143,11),(143,32.5),(159.5,64.5),(159.5,111.5),
                 (147.5,123),(80,123),(62,133),(48,133),(31,124),
                 (31,89.8),(26,89.8),(-5,74),(-4.5,55),(19,31)]
    profile=[[x,-y] for x,y in profile]
    part.add("sketch.create", plane="XY", name="Plate perimeter")
    part.add("sketch.line", points=profile, closed=True, infer=False)
    part.add("sketch.constraint.fix", entities=[f"l{i+1}" for i in range(len(profile))], fixed=True)
    part.add("sketch.solve")
    part.add("sketch.finish")
    part.add("solid.extrude", distance="sheet", operation="new", name="Switch plate")

    apertures = []
    for _, x, y, angle in keys(side):
        x, y = local((x, y))
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        apertures.append([[f"{x} + ({u*c-v*s:.10f}) * clip / 2",
                           f"{y} + ({u*s+v*c:.10f}) * clip / 2"]
                          for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    part.prism("MX clip apertures", apertures, "sheet + 1", "cut", base=-0.5)
    if side == "right":
        for n,(x,y) in CLICKS.items():
            box(part,"left",f"SW{n} plunger passage",x-6.5,x+6.5,y-4.5,y+4.5,-.5,3)
    for i, point in mounts(side):
        if i < 3 or i in (LCD_MOUNTS if side=="left" else TOUCH_MOUNTS):
            continue
        part.cut(f"H{i} M2 clearance", [*local(point), -0.5], "screw", "sheet + 1")
    return part


def spacer(height=3.5):
    part = Part(height=height, clearance=2.4, diameter=5)
    part.add("solid.cylinder", name="Plate standoff", diameter="diameter", height="height",
             base=[0, 0, 0], operation="new")
    part.cut("M2 clearance", [0, 0, -0.5], "clearance", "height + 1")
    return part


def save(part, destination, name):
    """Write one printable, closed solid only after the whole feature tree builds."""
    part.add("inspect.measure")
    destination.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        spec, result = folder / "part.json", folder / "results.json"
        spec.write_text(json.dumps({"commands": part.commands}))
        command = [os.environ.get("SOLIDCRAFT_CLI","solidcraft-cli"), "run", spec, "--results", "--json-out", result,
                   "--save", folder / f"{name}.sc", "--out", folder / f"{name}.stl",
                   "--chord", "0.015", "--quiet", "--param-check", "strict"]
        run = subprocess.run(command, env={**os.environ, "APPIMAGE_EXTRACT_AND_RUN": "1"})
        stats = json.loads(result.read_text())
        if run.returncode:
            raise RuntimeError(stats.get("error", run.returncode))
        for item in stats:
            if "planar_dof" in item and (item["dof"] or item["status"] != "solved"):
                raise RuntimeError(item)
        measurement = stats[-1]
        if len(measurement["bodies"]) != 1 or not measurement["bodies"][0]["closed"]:
            raise RuntimeError(measurement)
        print(destination.name, name, measurement["bodies"][0]["bbox"], flush=True)
        for ext in (".sc", ".stl"):
            path = folder / (name + ext)
            (destination / path.name).write_bytes(path.read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--side", choices=["left", "right"])
    split_parts = {"tray":tray, "plate":plate, "fascia":fascia}
    parser.add_argument("--part", choices=[*split_parts, "spacer", "lcd_spacer", "touch_spacer"])
    args = parser.parse_args()
    for hand in ([args.side] if args.side else ["left", "right"]):
        for kind, factory in split_parts.items():
            if args.part in (None,kind):
                save(factory(hand), HERE / hand, kind)
    if args.part in (None, "spacer"):
        save(spacer(), HERE, "spacer")
    if args.part in (None, "lcd_spacer") and args.side != "right":
        save(spacer(LCD_STANDOFF), HERE / "left", "lcd_spacer")
    if args.part in (None, "touch_spacer") and args.side != "left":
        save(spacer(TOUCH_STANDOFF), HERE / "pointer", "spacer")
