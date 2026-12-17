"""INDEX static keys. Print each carrier and its caps upright as one object."""

from math import hypot

from shell import Part, board_x, local, rounded_profile, wells
from geometry import PITCH, key_width, keys

SEAT = 17.3
PLANE = 1.6
GAP = .30
SKIRT = 18.2
HEIGHT = 8.9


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
    """Cut both fascia wells from the carrier seat through the top.

    Each insert drops straight in. The deck between the wells stays solid.
    """
    for title, profile in zip(("Key well", "Space well"), wells(side)):
        rounded_profile(p, side, title, profile, 5, "cut", SEAT, SEAT+2)
        (x,y,_), (u,v,_) = profile[:2]
        p.add("solid.chamfer", name=title+" lip", distance=.30,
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


def _carrier(side, profile):
    p = Part(carrierGauge=PLANE, capHeight=HEIGHT)
    rounded_profile(p, side, "Key carrier", _inset(side, profile),
                    "carrierGauge", "new", 0, PLANE/2)
    p.add("body.rename", body="Body1", name="Carrier")
    p.add("appearance.assign", bodies=["Carrier"], color="#292a2f")
    return p


def insert(side):
    """Keep the color change on one horizontal plane with full-face contact."""
    p = _carrier(side, wells(side)[0])
    caps = []
    for n, u, v, angle in keys(side):
        if n == 29:
            continue
        x,y = local((u,v))
        name = f"SW{n}"
        caps.append(name)
        if n == 1:
            x0,y0 = x,y
            _cap(p, name, x, y, SKIRT)
        elif angle or key_width(side,n) != 1:
            _cap(p, name, x, y, SKIRT + PITCH*(key_width(side,n)-1))
            if angle:
                p.add("solid.move", name=name+" yaw", bodies=[name],
                      angle=angle, origin=[x,y,0])
        else:
            p.add("solid.move", name=name+" cap", body_name=name, bodies=["SW1"],
                  translate=[x-x0,y-y0,0], copy=True)
    p.add("appearance.assign", bodies=caps, color="#f6f3eb")
    return p


def space(side):
    """Seat the angled thumb key on its own carrier in the separate space well."""
    p = _carrier(side, wells(side)[1])
    (_, u, v, angle), = [k for k in keys(side) if k[0] == 29]
    x,y = local((u,v))
    _cap(p, "SW29", x, y, SKIRT + PITCH*(key_width(side,29)-1))
    if angle:
        p.add("solid.move", name="SW29 yaw", bodies=["SW29"], angle=angle, origin=[x,y,0])
    p.add("appearance.assign", bodies=["SW29"], color="#f6f3eb")
    return p
