"""INDEX static keys. Print each carrier and its caps upright as one object."""

from math import hypot

from shell import Part, board_x, local, rounded_profile, wells
from geometry import PITCH, key_width, keys

SEAT = 17.3
PLANE = 1.6
GAP = .30
WEB = 8
SKIRT = 18.2
HEIGHT = 8.9


def _outline(side):
    """Splice the two fascia wells across the gap between SW28 and SW29."""
    field, bar = wells(side)
    # In the handed coordinates of wells(), the thumb is always to the right.
    y = (max(b for _, b, _ in field) + min(b for _, b, _ in bar)) / 2
    half = WEB / 2 + GAP

    def crossing(profile, pick):
        hits = []
        for i, (x, v, _) in enumerate(profile):
            u, w, _ = profile[(i+1) % len(profile)]
            if min(v,w) < y-half and max(v,w) > y+half:
                # The bridge meets an angled wall on the thumb side.
                a, b = sorted((y-half, y+half), reverse=w < v)
                hits.append((x, i, [(x + (u-x)*(h-v)/(w-v), h, .8) for h in (a,b)]))
        _, i, (entry, exit) = pick(hits)
        return i, entry, exit

    i, start, end = crossing(field, max)
    j, leave, enter = crossing(bar, min)
    return (field[:i+1] + [start, enter] + bar[j+1:] + bar[:j+1]
            + [leave, end] + field[i+1:])


def _inset(side, profile):
    """Move the edges inward, keeping every arc concentric with its pocket."""
    normals = []
    hand = 1 if side == "left" else -1
    for (x,y,_), (u,v,_) in zip(profile, profile[1:] + profile[:1]):
        scale = hand / hypot(u-x, v-y)
        normals.append(((y-v)*scale, (u-x)*scale))
    result = []
    for i, (x,y,r) in enumerate(profile):
        a,b = normals[i-1]
        c,d = normals[i]
        shift = GAP / (1 + a*c + b*d)
        radius = r - GAP if hand*(a*d-b*c) > 0 else r + GAP
        result.append((x + shift*(a+c), y + shift*(b+d), round(radius, 5)))
    return result


def pocket(p, side):
    """Cut from the carrier seat through the top so the insert drops straight in."""
    profile = _outline(side)
    rounded_profile(p, side, "Key well", profile, 5, "cut", SEAT, SEAT+2)
    (x,y,_), (u,v,_) = profile[:2]
    p.add("solid.chamfer", name="Key well lip", distance=.30,
          edges=[[board_x(side,(x+u)/2), -(y+v)/2, 21.3]])


def _cap(p, name, x, y, width):
    """Use the skirt, shoulder and soft top of the review assembly."""
    z = PLANE + HEIGHT
    p.add("solid.box", name=name+" skirt", body_name=name, operation="new",
          corner=[x-width/2, y-SKIRT/2, "carrierGauge"], length=width, width=SKIRT,
          height="capHeight")
    p.add("solid.fillet", body=name, name=name+" corners", radius=2.8,
          edges=[[x+i*width/2, y+j*SKIRT/2, PLANE+HEIGHT/2]
                 for i in (-1,1) for j in (-1,1)])
    p.add("solid.chamfer", body=name, name=name+" shoulder", distance=1.45,
          edges=[[x,y-SKIRT/2,z]])
    p.add("solid.fillet", body=name, name=name+" lip", radius=1.5,
          edges=[[x,y-SKIRT/2+1.45,z]])


def insert(side):
    """Keep the color change on one horizontal plane with full-face contact."""
    p = Part(carrierGauge=PLANE, capHeight=HEIGHT)
    rounded_profile(p, side, "Key carrier", _inset(side, _outline(side)),
                    "carrierGauge", "new", 0, PLANE/2)
    p.add("body.rename", body="Body1", name="Carrier")
    p.add("appearance.assign", bodies=["Carrier"], color="#292a2f")
    caps = []
    for n, u, v, angle in keys(side):
        x,y = local((u,v))
        name = f"SW{n}"
        caps.append(name)
        if n == 1:
            x0,y0 = x,y
            _cap(p, name, x, y, SKIRT)
        elif angle:
            _cap(p, name, x, y, SKIRT + PITCH*(key_width(side,n)-1))
            p.add("solid.move", name=name+" yaw", bodies=[name],
                  angle=angle, origin=[x,y,0])
        else:
            p.add("solid.move", name=name+" cap", body_name=name, bodies=["SW1"],
                  translate=[x-x0,y-y0,0], copy=True)
    p.add("appearance.assign", bodies=caps, color="#f6f3eb")
    return p
