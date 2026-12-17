"""Verify the assembled split keyboard against KiCad and the exported STLs.

Run `python3 case/verify_fit.py` from the repository root with NumPy installed.
All dimensions are in mm. Each half is evaluated at its own origin in desk
coordinates, with +Y away from the typist and +Z up. The printed surfaces and
the three inspection controls come from the assembly generator. No CAD process
or temporary files are required.

The checks allow touching. Switches, screws and other purchased parts use
simplified envelopes. Finger probes model a straight press. Confirm friction,
off-axis binding, print and solder tolerances, pad sensitivity and return forces on
a physical sample.
"""
from functools import lru_cache
from itertools import product
from math import cos, radians, sin
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "assembly"), str(HERE.parent / "keyboard" / "tools")]
from assembly.build import Scene
from assembly.placement import RIGHT_X, RIGHT_Y
from check import KEY_COUNT, bounds, pads, pose, read_board
from geometry import CLICKS, LEFT_SPACE_XY, ORIGIN, PITCH, SPACE_XY, key_width, rear, rocker_xy
from geometry import TOUCH_XY, TOUCH_SIZE, TOUCH_BOARD_XY, TOUCH_BOARD_SIZE, TOUCH_MOUNTS
from shell import MIC_GASKET, TOUCH_COVER, TOUCH_RADIUS
from geometry import LCD_ACTIVE, LCD_MOUNTS, MIC_PORTS
from sexpr import many, one
from verify_touch import clearance


TOL = 0.0002    # mm, tolerance for STL float32 coordinates
ZERO = np.zeros(3)
PCB_TOP = 9.4


def turn(angle):
    """Local axes expressed in the case frame, with +Y away from the typist."""
    c, s = cos(radians(angle)), sin(radians(angle))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


@lru_cache(maxsize=None)
def triangles(name):
    data = np.fromfile(HERE / (name + ".stl"), offset=84,
                       dtype=[("normal", "<f4", 3), ("points", "<f4", (3, 3)), ("tag", "<u2")])
    if not len(data):
        raise ValueError(f"{name} has no triangles")
    return data["points"].astype(float)


def box(x, y, z0, z1, w, d):
    return np.array([[[x - w/2, y - d/2, z0], [x + w/2, y + d/2, z1]]])


def separated(moving, fixed, offset, radius):
    """Separating-axis test for pairs of triangles swept by an axis-aligned box.

    The relative Minkowski sum has edges from either triangle and the XYZ
    travel box. Face normals and all pairwise edge crosses give the axes.
    """
    a = np.roll(moving, 1, axis=1) - moving
    b = np.roll(fixed, 1, axis=1) - fixed
    xyz = np.broadcast_to(np.eye(3), a.shape)

    def crosses(u, v):
        return np.cross(u[:, :, None], v[:, None, :]).reshape(len(u), 9, 3)

    axes = np.concatenate([xyz, np.cross(a, np.roll(a, 1, axis=1)),
                           np.cross(b, np.roll(b, 1, axis=1)),
                           crosses(a, b), crosses(a, xyz), crosses(b, xyz)], axis=1)
    lengths = np.linalg.norm(axes, axis=2)
    axes /= np.maximum(lengths, 1e-10)[:, :, None]
    a_proj = (moving + offset) @ axes.transpose(0, 2, 1)
    b_proj = fixed @ axes.transpose(0, 2, 1)
    margin = abs(axes) @ radius
    gaps = np.maximum(b_proj.min(axis=1) - a_proj.max(axis=1),
                      a_proj.min(axis=1) - b_proj.max(axis=1)) - margin
    return ((lengths > 1e-10) & (gaps >= -TOL)).any(axis=1)


def clear(moving, fixed, offset=ZERO, radius=ZERO):
    """Cull by swept bounds. Treat a two-corner box as a conservative envelope."""
    m0 = moving.min(axis=1) + offset - radius
    m1 = moving.max(axis=1) + offset + radius
    f0, f1 = fixed.min(axis=1), fixed.max(axis=1)
    m = np.flatnonzero(((m0 < f1.max(axis=0) - TOL) & (m1 > f0.min(axis=0) + TOL)).all(axis=1))
    if not len(m):
        return True
    f = np.flatnonzero(((f0 < m1[m].max(axis=0) - TOL) & (f1 > m0[m].min(axis=0) + TOL)).all(axis=1))
    for start in range(0, len(m), 128):
        chunk = m[start:start+128]
        pairs = ((m0[chunk, None] < f1[f] - TOL) & (m1[chunk, None] > f0[f] + TOL)).all(axis=2)
        i, j = np.where(pairs)
        if not len(i):
            continue
        if fixed.shape[1] == 2:
            return False
        if moving.shape[1] == 2:
            # A point swept over the expanded box gives its exact volume.
            point = np.zeros((len(i), 3, 3))
            center = (m1[0] + m0[0])/2
            half = (m1[0] - m0[0])/2
            if not separated(point, fixed[f[j]], center, half).all():
                return False
        elif not separated(moving[chunk[i]], fixed[f[j]], offset, radius).all():
            return False
    return True


def surface_distance(mesh, point):
    """Shortest distance from a point to the faces or edges of a mesh."""
    p = mesh - point
    q = np.roll(p, -1, axis=1)
    edges = q-p
    t = -(p*edges).sum(axis=2) / (edges*edges).sum(axis=2)
    edge_distance = np.linalg.norm(p + edges*t.clip(0, 1)[:, :, None], axis=2)
    cross = np.cross(p, q)
    normal = cross.sum(axis=1)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    inside = ((cross * normal[:, None]).sum(axis=2) >= -1e-10).all(axis=1)
    face_distance = abs((p[:, 0]*normal).sum(axis=1))
    return min(edge_distance.min(), face_distance[inside].min(initial=np.inf))


def levels(mesh, xy):
    """Intersections of a vertical gauge line with the STL surface."""
    a, b, c = mesh.transpose(1, 0, 2)
    ab, ac = b-a, c-a
    dx, dy = (xy-a[:, :2]).T
    det = ab[:, 0]*ac[:, 1] - ac[:, 0]*ab[:, 1]
    det[abs(det) < 1e-10] = np.nan  # skip vertical faces
    u = (dx*ac[:, 1] - dy*ac[:, 0]) / det
    v = (dy*ab[:, 0] - dx*ab[:, 1]) / det
    hits = (u >= -1e-8) & (v >= -1e-8) & (u+v <= 1+1e-8)
    return np.unique(np.round((a[:, 2]+u*ab[:, 2]+v*ac[:, 2])[hits], 4))


def axis_distance(mesh, xy):
    """Minimum horizontal distance to a vertical probe outside a solid."""
    if levels(mesh, xy).size:
        return 0
    p = mesh[:, :, :2] - xy
    edges = np.roll(p, 1, axis=1) - p
    t = -(p*edges).sum(axis=2) / np.maximum((edges*edges).sum(axis=2), 1e-15)
    return np.linalg.norm(p + edges*t.clip(0, 1)[:, :, None], axis=2).min()


def prism(outline, base, height):
    """Triangulate a convex extrusion with vertical sides."""
    low = np.column_stack((outline, np.full(len(outline), base)))
    high = low + [0, 0, height]
    low_next, high_next = np.roll(low, -1, axis=0), np.roll(high, -1, axis=0)
    return np.concatenate([np.stack(vertices, axis=1) for vertices in (
        (low, low_next, np.broadcast_to(low.mean(axis=0), low.shape)),
        (high, high_next, np.broadcast_to(high.mean(axis=0), high.shape)),
        (low, high, high_next), (low, low_next, high_next))])


def match(actual, expected, what):
    if np.shape(actual) != np.shape(expected) or not np.allclose(actual, expected, atol=TOL, rtol=0):
        raise ValueError(f"{what} mismatch: {actual} vs {expected}")


def extent(mesh):
    points = mesh.reshape(-1, 3)
    return np.array([points.min(axis=0), points.max(axis=0)])


def at(fp):
    x, y, _ = pose(fp)
    return np.array([x-ORIGIN[0], ORIGIN[1]-y])


def assembly(side, press=None, origin=(0, 0)):
    """Apply the transforms and linear dimensions in the actual build recipe."""
    controls = {f"press{n}": (press or {}).get(n, 0) for n in CLICKS}

    def length(value):
        if not isinstance(value, str):
            return value
        base, motion = value.split(" mm")
        if not motion:
            return float(base)
        name, _, divisor = motion.removeprefix(" - ").partition(" / ")
        return float(base) - controls[name]/float(divisor or 1)

    scene = Scene()
    scene.half(side, *origin)
    parts, transforms, defaults = {}, {}, {}
    for operation in scene.commands:
        p, cmd = operation["params"], operation["command"]
        name = p.get("name", "")
        if cmd == "parameters.add" and name in controls:
            defaults[name] = length(p["expression"])
        elif cmd == "component.insert_design":
            m = np.array(list(map(length, p["matrix"]))).reshape(3, 4)
            transforms[name] = m
            if not p["path"].startswith("envelopes/"):
                stl = triangles(p["path"].removeprefix("../").removesuffix(".sc"))
                parts[name] = stl @ m[:, :3].T + m[:, 3]
        elif cmd == "sketch.create":
            base, contours = length(p["offset"]), []
        elif cmd == "sketch.line":
            contours.append(np.array(p["points"]))
        elif cmd == "solid.extrude":
            for i, points in enumerate(contours):
                mesh = prism(points, base, length(p["distance"]))
                # Only the sides of the non-convex PCB outline meet the case.
                if name in ("Left PCB", "Right PCB") and not i:
                    mesh = mesh[2*len(points):]
                parts[name if not i else f"{name} opening {i}"] = mesh
        elif cmd in ("solid.sphere", "solid.box", "solid.cylinder") and p.get("operation") != "cut":
            center = np.array(list(map(length, p.get("center", p.get("base")))), dtype=float)
            if cmd == "solid.box":
                size = [p["length"], p["width"], length(p["height"])]
            else:
                size = np.full(3, p["diameter"], dtype=float)
                if cmd == "solid.cylinder":
                    axis = np.array(p["axis"])
                    center += axis*p["height"]/2
                    size[abs(axis) > .5] = p["height"]
            half = np.array(size)/2
            parts[name] = np.array([[center-half, center+half]])
        elif cmd == "solid.fillet" and p["body"] in ("Touch adhesive", "Touch cover"):
            label = p["body"]
            lower, upper = extent(parts[label])
            r = p["radius"]
            match(r, TOUCH_RADIUS, "Overlay radius")
            arc = np.linspace(0,np.pi/2,13)
            loop = []
            for i,(dx,dy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                corner = (lower+upper)[:2]/2 + ((upper-lower)[:2]/2-r)*[dx,dy]
                a = arc+i*np.pi/2
                loop.extend(corner + r*np.column_stack((np.cos(a),np.sin(a))))
            parts[label] = prism(loop,lower[2],upper[2]-lower[2])
    if defaults != (dict.fromkeys(controls, 0) if side == "right" else {}):
        raise ValueError(f"{side}: expected three released buttons on the right")
    return parts, transforms


def check_poses(parts):
    """Move the complete right half to its desk position and vary each stroke."""
    origin = (RIGHT_X, RIGHT_Y)
    press = {52: .25, 53: .30, 54: .15}
    posed, transforms = assembly("right", press, origin)
    for name in parts:
        expected = extent(parts[name]) + [*origin, 0]
        for n,stroke in press.items():
            if name in (f"SW{n} plunger", f"SW{n} cap"):
                expected[:, 2] -= stroke
            elif name == f"SW{n} actuator":
                expected[1, 2] -= stroke
        match(extent(posed[name]), expected, name+" inspection pose")
    # Check the home rows in the presentation pose as well as local switch fit.
    left = read_board("left")
    for n in range(13, 19):
        ref = f"SW{n}"
        match(transforms["Right "+ref][1, 3], at(left[ref])[1], ref+" home row alignment")


def check_rocker(parts, title, pcb, keys):
    pivot = extent(parts[title+" pivot"]).mean(axis=0)
    match(pivot[:2], np.array(rocker_xy(title.lower()))*[1, -1], title+" rocker center")
    arm,axle = (1,0) if title=="Left" else (0,1)
    for ref, dx in (("L1", -8), ("L2", 8)):
        center = np.mean(list(pads(pcb[ref]).values()), axis=0)
        match((center-ORIGIN)*[1, -1], pivot[:2]+dx*np.eye(2)[arm], title+" "+ref+" core")
    # Rotation preserves both the radius about the axle and the axial span.
    vertices = np.concatenate([parts[title+" "+k] for k in ("flag", "bar", "dot")])-pivot
    reach = np.linalg.norm(vertices[:, :, [arm, 2]], axis=2).max()
    half_width = abs(vertices[:, :, axle]).max()
    size = 2*reach*np.eye(2)[arm] + 2*half_width*np.eye(2)[axle]
    envelope = box(*pivot[:2], pivot[2]-reach, pivot[2]+reach, *size)
    for fixture in ("indicator bezel", "fascia"):
        if not clear(envelope, parts[title+" "+fixture]):
            raise ValueError(f"{title} rocker swept envelope reaches the {fixture}")
    for item in (envelope, parts[title+" indicator bezel"], parts[title+" rocker base"]):
        if not clear(item, keys) or not clear(item, parts[title+" plate"]):
            raise ValueError(title+" rocker reaches the plate or keys")
        if title == "Left" and not clear(item, parts["HS32B01A carrier"]):
            raise ValueError("Left rocker reaches the display")
    # Lower the fascia over the frame, then fit the flag, pin and shroud.
    motion = np.array([0, 0, 13])
    if not clear(parts[title+" rocker base"], parts[title+" fascia"], -motion, motion):
        raise ValueError(title+" rocker frame obstructs fascia installation")
    for label in ("rocker base", "pivot", "flag", "bar", "dot"):
        if not clear(parts[title+" "+label], parts[title+" indicator bezel"], -motion, motion):
            raise ValueError(f"{title} {label} obstructs shroud installation")


def covered(mesh, xy, radius=1.9):
    """Sample direct top sight lines on a fastening head."""
    lo, hi = mesh[:, :, :2].min(axis=1), mesh[:, :, :2].max(axis=1)
    nearby = mesh[((lo <= xy+radius) & (hi >= xy-radius)).all(axis=1)]
    theta = np.arange(32)*np.pi/16
    points = np.column_stack((np.cos(theta), np.sin(theta)))
    return all(levels(nearby, p).size for p in (xy, *(xy+radius*points)))


def check_keyboard(side, pcb, parts, transforms):
    title = side.capitalize()
    tray, plate, fascia = (parts[title+" "+name] for name in ("tray", "plate", "fascia"))
    outline = parts[title+" PCB"]
    match(extent(outline)[:, 2], [7.8, PCB_TOP], title+" PCB stack")
    if not clear(outline, tray) or not clear(outline, fascia):
        raise ValueError(title+" PCB perimeter intersects enclosure")
    if not clear(plate, fascia):
        raise ValueError(title+" switch plate intersects enclosure")
    # Gauge the rear seam through the cable mouths and the solid left wall.
    seam_y = 1.5-rear(side)
    if side == "left":
        if "Left USB-C" in parts or "J1" in pcb:
            raise ValueError("Unexpected USB connector on the left")
        for x in (57,64,71):
            match(levels(tray,[x,seam_y])[-1],PCB_TOP,"Closed left tray rim")
            match(levels(fascia,[x,seam_y])[0],PCB_TOP,"Closed left fascia rim")
    for label,ref,depth in (("Link","J3",2.4),("USB-C","J1",3.2)):
        if label=="USB-C" and side=="left":
            continue
        x = at(pcb[ref])[0]
        match(extent(parts[title+" "+label]).mean(axis=0)[0],x,title+" "+label)
        match(levels(tray,[x,seam_y])[-1],PCB_TOP-depth,title+" "+label+" tray opening")
        match(levels(fascia,[x,seam_y])[0],PCB_TOP+6.7,title+" "+label+" fascia opening")
    for ref, label in (("SW50", "RESET"), ("SW51", "BOOT")):
        body = parts[title+" "+label]
        match(extent(body).mean(axis=0)[:2], at(pcb[ref]), title+" "+ref)
        if not clear(body, plate) or not clear(body, parts[title+" rocker base"]):
            raise ValueError(f"{title} {ref} obstructed by plate or rocker")
    cover = fascia
    heads = {}
    mounts = list(range(1, 10))
    if side == "right":
        mounts.extend(TOUCH_MOUNTS)
    else:
        mounts.extend((10,11,12))
    for n in mounts:
        xy = at(pcb[f"H{n}"])
        drill = one(pcb[f"H{n}"], "pad")
        if drill[2] != "np_thru_hole" or float(one(drill, "drill")[1]) < 2.2:
            raise ValueError(f"{title} H{n} lacks an M2 clearance hole")
        if abs(surface_distance(tray, [*xy, 5])-.825) > .03:
            raise ValueError(f"{title} H{n} tray pilot size or alignment")
        # M2 × 12 through the LCD washer, × 6 at the PCB, × 10 through the plate.
        lcd = side=="left" and n in LCD_MOUNTS
        touch = side=="right" and n in TOUCH_MOUNTS
        seat, length = ((19.2,14) if touch else (16.7,12) if lcd else
                        (9.4,6) if n < 3 else (14.4,10))
        if levels(tray, xy)[-1]+.5 > seat-length:
            raise ValueError(f"{title} H{n} screw reaches the end of its pilot")
        h,d = (.6,4) if touch else (2,3.8)
        heads[n] = box(*xy, seat, seat+h, d, d)
        if not covered(cover, xy, d/2):
            raise ValueError(f"{title} H{n} head visible through enclosure")
        if touch:
            name = f"Touch sleeve {n}"
            match(transforms[name][:, 3], [*xy, PCB_TOP], name)
            match(extent(parts[name])[:, 2], [PCB_TOP, 17.6], name+" height")
            if axis_distance(parts[name],xy)<1.1:
                raise ValueError(f"{title} H{n} touch spacer blocked")
            match(extent(parts[f"Touch thread {n}"])[:,2],[seat-length,seat],name+" thread")
            match(extent(parts[f"Touch head {n}"]),heads[n][0],name+" head")
        elif lcd:
            name = f"LCD sleeve {n}"
            match(transforms[name][:, 3], [*xy, PCB_TOP], name)
            match(extent(parts[name])[:, 2], [PCB_TOP, 15.2], name+" height")
            if axis_distance(parts[name], xy)<1.1:
                raise ValueError(f"{title} H{n} LCD spacer blocked")
            match(extent(parts[f"LCD thread {n}"])[:,2],[seat-length,16.4],name+" thread")
            match(extent(parts[f"LCD head {n}"]).mean(axis=0),[*xy,17.5],name+" head")
        elif n >= 3:
            name = f"{title} sleeve {n}"
            match(transforms[name][:, 3], [*xy, PCB_TOP], name)
            match(extent(parts[name])[:, 2], [PCB_TOP, 12.9], name+" height")
            if min(axis_distance(m, xy) for m in (plate, parts[name])) < 1.1:
                raise ValueError(f"{title} H{n} plate hole blocked")
            for direction in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                match(levels(plate, xy+1.65*np.array(direction)), [12.9, seat],
                      f"{title} H{n} screw seat")
    if side == "right":
        throat_radius=axis_distance(fascia,[122,9])
        if not 16.67 < throat_radius < 16.71:
            raise ValueError(f"Unexpected dial opening radius {throat_radius}")
        for n in range(10, 13):
            xy = at(pcb[f"H{n}"])
            if axis_distance(parts["Stator seat"], xy) < .85 or not covered(parts["Haptic dial"], xy):
                raise ValueError(f"Stator fixing H{n} exposed or obstructed")
    square = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
    keys = []
    fixtures = {0: (plate, fascia, tray)}
    for n in range(1, KEY_COUNT[side]+1):
        ref = f"SW{n}"
        key = pcb[ref]
        xy, angle = at(key), pose(key)[2]
        rotation = turn(angle)
        matrix = transforms[f"{title} {ref}"]
        match(matrix[:, 3], [*xy, PCB_TOP], title+" "+ref)
        match(matrix[:, :3], rotation, title+" "+ref+" rotation")
        # Test solid boxes in switch coordinates, including material entirely
        # inside the 4 mm downstroke. Rotate the fixtures for angled keys.
        if angle not in fixtures:
            fixtures[angle] = (plate @ rotation, fascia @ rotation, tray @ rotation)
        sheet, surround, base = fixtures[angle]
        center = rotation[:2, :2].T @ xy
        housing = box(*center, PCB_TOP, 18.9, 13.7, 13.7)
        w = 18.2 + PITCH*(key_width(side,n)-1)
        if n == 29:
            target = LEFT_SPACE_XY if side=="left" else SPACE_XY
            match(xy, np.array(target)*[1,-1], title+" thumb position")
            match(w, 32.4875, title+" 1.75u bar")
        if n == 30:
            match(xy, at(pcb["SW12"])-[PITCH,0], "PTT beside Y")
            match(w, 18.2, "PTT 1u cap")
        cap = box(*center, 14.9, 27.8, w, 18.2)
        if not clear(housing, sheet) or not clear(cap, surround):
            raise ValueError(f"{title} {ref} switch body or key travel obstructed")
        # A missing section of plate could clear the housing but leave no
        # material under a retaining clip. Gauge all four sides of the cut.
        corners = square @ rotation[:2, :2].T
        for midpoint in (corners + np.roll(corners, 1, axis=0))/2:
            match(levels(plate, xy+7.5*midpoint), [12.9, 14.4], f"{title} {ref} clip seat")
        # Reserve 3.5 mm below the board across the socket's KiCad courtyard.
        rect = next(r for r in many(key, "fp_rect") if one(r, "layer")[1] == "B.CrtYd")
        a, b = np.array([one(rect, tag)[1:] for tag in ("start", "end")], float)*[1, -1]
        socket = box(*(center+(a+b)/2), 4.3, 7.8, *abs(b-a))
        if not clear(socket, base):
            raise ValueError(f"{title} {ref} socket obstructed by tray")
        skirt = (square*[w/2,9.1]) @ rotation[:2,:2].T
        keys.append(prism(xy+skirt, 14.9, 12.9))
    if side == "right":
        # SW30 is held through an entire transmission. Gauge a finger
        # through the downstroke, keeping clear of Y and the mouse buttons.
        ptt = at(pcb["SW30"])
        adjacent = [np.concatenate(keys[:29]),*(parts[f"SW{n} cap"] for n in CLICKS)]
        for r, point in ((9,ptt), (10,ptt-[1,0])):
            if min(axis_distance(m,point) for m in adjacent) <= r:
                raise ValueError(f"PTT has no vertical approach for Ø{2*r} mm probe")
    keys = np.concatenate(keys)
    for n, head in heads.items():
        if not clear(head, keys) or not clear(head, cover):
            raise ValueError(f"{title} H{n} screw head reaches keys or cover")
    check_rocker(parts, title, pcb, keys)
    print(f"{title}: PCB perimeter, {len(mounts)} mounts, {KEY_COUNT[side]} switch seats, "
          "sockets, key travel envelopes and rocker clear")
    return keys


def check_display(parts, pcb, keys):
    """Verify carrier, plugs, mounting, viewing aperture and assembly path."""
    fascia,plate = parts["Left fascia"],parts["Left plate"]
    match(np.ptp(extent(fascia),axis=0),[155,190,11.9],"Left outside envelope")
    case = parts["HS32B01A carrier"]
    panel = parts["HS32B01A panel"]
    lens = parts["LCD lens"]
    match(extent(case),[[33.3,-30,15.2],[122.7,26,16.4]],"Module PCB")
    match(extent(panel),[[39.15,-29.52,16.4],[116.85,25.52,19.11]],"Backlight envelope")
    match(extent(lens),[[44.95,-30,19.8],[116.95,26,21.3]],"Flush lens")
    header = parts["J7 CN2 header"]
    cn2 = (np.array([pads(pcb["J7"])[str(i)] for i in range(1,11)])-ORIGIN)*[1,-1]
    match(cn2[0],[35.3,9.43],"CN2 pin 1")
    match(extent(header).mean(axis=0),[*cn2.mean(axis=0),12.3],"CN2 center")
    for i,n in enumerate(LCD_MOUNTS,1):
        center = at(pcb[f"H{n}"])
        for name,r in (("HS32B01A carrier",1.5),("Left PCB",1.1)):
            bore=extent(parts[f"{name} opening {i}"])[:,:2]
            match(bore,[center-r,center+r],f"H{n} {name} bore")
    # Check the sight line even at the four active-area corners and
    # verify the edge bond and underside relief against the printed mesh.
    for a,b in product((-1,0,1),repeat=2):
        xy=[80.95,-2]+np.array([a,b])*LCD_ACTIVE/2
        if levels(fascia,xy).size:
            raise ValueError("LCD aperture clips active area")
    for pt in ([117.55,-2],[44.35,-2],[80.95,26.6],[80.95,-30.6]):
        match(levels(fascia,pt),[19.7,21.3],"Lens surround thickness")
    for pt in ([117.15,-2],[44.75,-2],[80.95,26.2],[80.95,-30.2]):
        if levels(fascia,pt).size:
            raise ValueError("No lens bond gap")
    # Use solid rectangular envelopes even where the board model has holes.
    lift=np.array([0,0,12])
    # XFCN PZ254V-11-10P has a 2.5 mm shoulder and 6.1 mm posts.
    # Allow another 0.2 mm for solder above the ten tips.
    tips = box(*cn2.mean(axis=0),16.4,PCB_TOP+2.5+6.1+.2,2.54,25.4)
    if not clear(tips,panel) or not clear(tips,lens):
        raise ValueError("J7 posts interfere with the LCD")
    for part in (box(78,-2,15.2,16.4,89.4,56),panel,header,tips,parts["LCD flex socket"]):
        for fixed in (plate,keys,parts["Left Link"],parts["Left rocker base"]):
            if not clear(part,fixed,lift,lift):
                raise ValueError("LCD installation obstructed")
        if not clear(part,fascia,-lift,lift):
            raise ValueError("Fascia catches on the LCD")
    print("Left HS32B01A: 4 mounts, CN2, full active area, 0.69 mm lens gap and insertion clear")


def check_microphones(parts, pcb):
    """Follow both independent acoustic paths from the KiCad ports through the fascia."""
    fascia = parts["Right fascia"]
    match(MIC_PORTS,[(55,10),(95,10)],"Microphone axes")
    match(MIC_GASKET,[3.2,1.1,.7],"Microphone foam dimensions")
    for i,point in enumerate(MIC_PORTS,1):
        ref = f"MIC{i}"
        mic = pcb[ref]
        if mic[1]!="Keyboard:MSM261DGT003" or one(mic,"layer")[1]!="F.Cu" or pose(mic)[2]!=0:
            raise ValueError(f"{ref} top port orientation")
        center = at(mic)
        axis = np.array(point)*[1,-1]
        inlet, = (c for c in many(mic,"fp_circle") if one(c,"layer")[1]=="F.Fab")
        offset = np.array(one(inlet,"center")[1:],float)
        match(offset,[1.1,0],ref+" offset from package")
        match(np.linalg.norm(np.array(one(inlet,"end")[1:],float)-offset),.325,ref+" inlet radius")
        match(center+offset*[1,-1],axis,ref+" inlet alignment")
        match(extent(parts[ref]),box(*center,PCB_TOP,10.5,4,2)[0],ref+" body")
        foam = ref+" gasket"
        match(extent(parts[foam]),box(*axis,10.5,11,3.2,3.2)[0],ref+" compressed gasket")
        opening = parts[foam+" opening 1"]
        match(extent(opening),box(*axis,10.5,11,1.1,1.1)[0],ref+" foam hole")
        # Allow 0.15 mm radial alignment error around a maximum Ø0.70 mm inlet.
        walls = opening[np.ptp(opening[:,:,2],axis=1) > TOL]
        if axis_distance(walls,axis) < .35+.15:
            raise ValueError(f"{ref} foam obstructs the inlet")
        if not clear(parts[ref],fascia) or axis_distance(parts["Right plate"],axis)<3:
            raise ValueError(f"{ref} blocked by housing")
        for item,fp in pcb.items():
            if item!=ref and one(fp,"layer")[1]=="F.Cu" and clearance(point,bounds(fp))<3:
                raise ValueError(f"{item} inside {ref} Ø6 mm keepout")
        # A tessellated Ø1.8 mm cylinder may lose 0.015 mm to chord error.
        if not .884 < axis_distance(fascia,axis) < .901:
            raise ValueError(f"{ref} sound port obstructed")
        for t in np.arange(16)*np.pi/8:
            direction = np.array([cos(t),sin(t)])
            for r in (.93,2.36):
                match(levels(fascia,axis+r*direction),[11,21.3],ref+" tube wall")
            match(levels(fascia,axis+2.45*direction),[17,21.3],ref+" outer clearance")
    print("Right microphones: two Ø1.8 mm bores, 40 mm apart, 0.50 mm gasket seats clear")


def check_trackpad(parts, pcb, keys):
    """Verify the two boards, fasteners, overlay bond and vertical installation path."""
    card = read_board("touchpad")
    fascia = parts["Right fascia"]
    match(np.ptp(extent(fascia),axis=0),[198,183,11.9],"Right outside envelope")
    xy = np.array(TOUCH_XY)*[1,-1]
    match(at(card["E1"]),xy,"Active area")
    match(extent(parts["Touch PCB"]),box(*(np.array(TOUCH_BOARD_XY)*[1,-1]),
          17.6,19.2,*TOUCH_BOARD_SIZE)[0],"Touch board")
    match(extent(parts["MTCH6102"]),box(*at(card["U1"]),17.1,17.6,4,4)[0],"Touch controller")
    header = parts["J8 header"]
    p1 = np.array([pads(pcb["J8"])[str(i)] for i in range(1,6)])
    p2 = np.array([pads(card["J1"])[str(i)] for i in range(1,6)])
    match(p1,p2,"Touch header pin alignment")
    match(extent(header),box(*((p1.mean(axis=0)-ORIGIN)*[1,-1]),PCB_TOP,17.6,12.7,2.54)[0],
          "Touch header")
    for i,n in enumerate(TOUCH_MOUNTS,1):
        center = at(pcb[f"H{n}"])
        match(at(card[f"H{i}"]),center,f"Touch H{i} stack")
        for name in ("Touch PCB","Right PCB"):
            bore = extent(parts[f"{name} opening {i}"])[:,:2]
            match(bore,[center-1.1,center+1.1],f"H{n} {name} bore")
    for label,lo,hi in (("Touch adhesive",19.2,19.3), ("Touch cover",19.3,21.3)):
        match(extent(parts[label]),box(*xy,lo,hi,*TOUCH_COVER[:2])[0],label)
    near = xy+np.array(list(product((-1,0,1),repeat=2)))*TOUCH_SIZE/2
    for pt in near:
        if levels(fascia,pt).size:
            raise ValueError("Fascia clips active trackpad area")
        match(levels(parts["Touch cover"],pt),[19.3,21.3],"Trackpad surface")
        match(levels(parts["Touch adhesive"],pt),[19.2,19.3],"Continuous pad bond")
    lift = np.array([0,0,12])
    # The header is soldered before the fascia drops on. Reserve space
    # for the clipped pin ends and solder on the electrode side.
    tips = box(*extent(header).mean(axis=0)[:2],19.2,19.85,12.7,2.54)
    for part in (parts["Touch PCB"],parts["MTCH6102"],header,tips,
                 parts["Touch adhesive"],parts["Touch cover"]):
        if not clear(part,fascia,-lift,lift):
            raise ValueError("Fascia catches on the trackpad")
        if not clear(part,keys,lift,lift) or not clear(part,parts["Right plate"],lift,lift):
            raise ValueError("Trackpad cannot pass plate or caps")
    print("Right trackpad: 4 mounts, J8/J1, full 42 × 36 mm field, flush cover and insertion clear")


def check_button(parts, pcb, keys, n):
    """Check actuator contact, axial assembly, catch retention and finger access."""
    ref = f"SW{n}"
    switch, actuator = parts[ref+" body"], parts[ref+" actuator"][0]
    stem, cap = parts[ref+" plunger"], parts[ref+" cap"]
    guide = parts["Right fascia"]
    xy = at(pcb[ref])
    anchor = at(pcb["SW24" if n==54 else "SW18"])
    match(xy, anchor-[(2 if n==53 else 1)*PITCH,0],ref+" pitch")
    match(switch[0].mean(axis=0)[:2], xy, ref+" body")
    match(actuator.mean(axis=0)[:2], xy, "actuator axis")
    match(switch[0, :, 2], [PCB_TOP, 11.05], "switch body height")
    match(actuator[:, 2], [11.05, 11.90], "2.50 mm switch stack")
    for contact in (xy, *product(actuator[:, 0], actuator[:, 1])):
        match(levels(stem, contact), [11.9, 24.0], "actuator to plunger")
        match(levels(cap, contact), [24.0, 25.4], "plunger to button")
    for direction in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        match(levels(cap, xy+5.5*np.array(direction)), [22.2, 25.4], "button face")

    def travel(body, obstacle, low, high):
        return clear(body, obstacle, np.array([0, 0, (high+low)/2]),
                     np.array([0, 0, (high-low)/2]))

    # Insert the plunger through the underside and fit the cap from above.
    if (not travel(stem, guide, -16, 0) or not travel(cap, stem, 0, 8)
            or not travel(stem, parts["Right plate"], 0, 26)):
        raise ValueError("Plunger or button cannot be installed")
    if travel(stem, guide, 0, .35):
        raise ValueError("Plunger can pull through its catches")
    # EVQP2P02W nominal travel 0.25 mm. Exercise 0.30 mm, plus an
    # independent ±0.20 mm switch height allowance about the seated pose.
    low, high = -.50, .20
    neighbors = [parts[f"SW{i} cap"] for i in CLICKS if n != i]
    housing = (parts["Touch PCB"], parts["Touch cover"], parts["J8 header"], *neighbors)
    for body in (stem, cap):
        if extent(body)[0, 2]+low <= PCB_TOP:
            raise ValueError("Button reaches PCB")
        for obstacle in (guide, switch, parts["Right plate"], keys, *housing):
            if not travel(body, obstacle, low, high):
                raise ValueError("Button travel obstructed")

    # For a 20 mm probe move 1 mm left, diagonally toward the operator
    # at SW52 to clear both H and the PTT cap immediately behind it.
    offset = np.array([1,1])/np.sqrt(2) if n==52 else np.array([1,0])
    for r, point in ((9,xy), (10,xy-offset)):
        match(levels(cap, point)[-1], 25.4, "finger contact surface")
        distance = min(axis_distance(m, point) for m in (*neighbors,keys))
        if distance <= r:
            raise ValueError(f"{ref} has no vertical approach for Ø{2*r} mm probe")
    print(f"{ref}: captive, 0.30 mm travel at ±0.20 mm height, Ø18 centered and Ø20 offset clear")


if __name__ == "__main__":
    for side in ("left", "right"):
        pcb = read_board(side)
        parts, transforms = assembly(side)
        keys = check_keyboard(side, pcb, parts, transforms)
        if side == "right":
            check_poses(parts)
            check_microphones(parts, pcb)
            check_trackpad(parts, pcb, keys)
            for n in CLICKS:
                check_button(parts, pcb, keys, n)
        else:
            check_display(parts, pcb, keys)
