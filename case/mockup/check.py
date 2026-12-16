"""Verify the shipped 3MF files independently of the CAD kernel.

Run with Python, NumPy and Shapely 2.1. All coordinates are in millimetres.
"""

from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from shell import local, LENS_XY, TOUCH_XY
from geometry import keys, CLICKS
from plates import COLORS, MODEL, CORE


class Plate:
    def __init__(self, title):
        self.title = title
        with ZipFile(HERE/(title+".3mf")) as data:
            doc = ET.fromstring(data.read(MODEL))
            cfg = ET.fromstring(data.read("Metadata/Slic3r_PE_model.config"))
            types = ET.fromstring(data.read("[Content_Types].xml"))
            defined = {tag.get("Extension") for tag in types}
            assert all(p.split(".")[-1] in defined for p in data.namelist()
                       if p != "[Content_Types].xml")
        for node in doc.iter():
            node.tag = node.tag.removeprefix("{"+CORE+"}")
        assert doc.attrib["unit"] == "millimeter"
        assert len(doc.findall("build/item")) == len(doc.findall("resources/object")) == 1
        verts = np.array([[v.attrib[k] for k in "xyz"] for v in doc.iter("vertex")], float)
        faces = [(int(t.attrib["v1"]),int(t.attrib["v2"]),int(t.attrib["v3"]),
                  int(t.attrib["p1"])) for t in doc.iter("triangle")]
        f = np.array(faces, dtype=np.int64)
        mats = [e.attrib["displaycolor"] for e in doc.iter("base")]
        assert mats == list(COLORS)[:len(mats)]
        assert len(mats) == {"left-keys":2,"right-keys":3,"left-shell":3,"right-shell":4}[title]
        self.meshes = []
        first = 0
        for color,vol in enumerate(cfg.findall("object/volume")):
            assert first == int(vol.attrib["firstid"])
            end = int(vol.attrib["lastid"])+1
            assert np.all(f[first:end,3] == color)
            assert int(vol.find("metadata[@key='extruder']").attrib["value"]) == color+1
            geom = f[first:end,:3]
            # Each edge must be paired exactly once with its reverse.
            edges = np.vstack([geom[:,[k,(k+1)%3]] for k in range(3)])
            a,b = edges.T
            ids = np.sort(a*len(verts)+b)
            assert (np.diff(ids)>0).all() and np.array_equal(ids,np.sort(b*len(verts)+a))
            tri = verts[geom]
            normal = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
            assert (np.linalg.norm(normal, axis=1)>1e-10).all()
            assert (tri[:,0]*normal).sum()>0
            self.meshes.append((tri,tri[:,:,2].min(axis=1),tri[:,:,2].max(axis=1)))
            first = end
        assert first == len(f) and len(self.meshes) == len(mats)
        self.h = verts[:,2].max()
        self.span = np.ptp(verts,axis=0)
        assert abs(verts[:,2].min()) < .0001 and max(self.span[:2]) <= 198.01

    def section(self, z):
        """Intersect the active facets with the horizontal plane. Join all colors."""
        shapes = []
        for mesh,lo,hi in self.meshes:
            a = mesh[(lo <= z) & (hi > z)]
            if not len(a):
                continue
            b = np.roll(a, -1, axis=1)
            use = (a[:,:,2] <= z) != (b[:,:,2] <= z)
            u = a[use]
            d = b[use]-u
            pts = u[:,:2] + d[:,:2]*((z-u[:,2])/d[:,2])[:,None]
            lines = sh.linestrings(pts.round(6).reshape(-1,2,2))
            shapes.append(sh.build_area(sh.multilinestrings(lines)))
        return sh.union_all(shapes, grid_size=.0001)

    def supports(self):
        # Slice just shy of each mid-layer to avoid vertices on the plane.
        last = None
        layers = np.arange(.09997,self.h,.2)
        for z in layers:
            area = self.section(z)
            assert not area.is_empty, (self.title,z)
            if last is None:
                assert area.geom_type == "Polygon" and area.area > 10000
            else:
                # A 45 degree overhang grows .2 per layer. Allow .02 for facets.
                excess = area.difference(last.buffer(.22))
                assert excess.area < .01, (self.title,z,excess.area,excess.bounds)
            last = area
        print(self.title, self.span.round(3), len(layers), "supported layers", flush=True)


def insertion_gap(caps, tray, plane):
    """Project the full carrier edge and everything above the pocket floor."""
    carrier = np.concatenate([t[hi < 1.6001] for t,lo,hi in caps.meshes])
    walls = np.concatenate([t[hi > 17.3001] for t,lo,hi in tray.meshes])
    neighborhood = plane.boundary.buffer(.35)

    def edges(tri):
        ends = np.stack((tri,np.roll(tri,1,axis=1)),axis=2).reshape(-1,2,3)[:,:,:2]
        lines = sh.linestrings(ends[np.linalg.norm(ends[:,0]-ends[:,1],axis=1)>1e-8])
        return lines

    a = edges(carrier)
    obstacles = edges(walls)
    sh.prepare(plane)
    assert not sh.intersects(plane,obstacles).any()
    a = a[sh.intersects(neighborhood,a)]
    b = obstacles[sh.intersects(neighborhood,obstacles)]
    return sh.distance(a,b[sh.STRtree(b).nearest(a)]).min()


def check(side):
    tray, caps = Plate(side+"-shell"), Plate(side+"-keys")
    for plate in [tray,caps]:
        plate.supports()
    size = [155,190,29.468] if side == "left" else [198,183,32.4]
    assert np.allclose(tray.span,size,atol=.01) and abs(caps.h-10.5)<.001
    plane = caps.section(.8)
    base = tray.section(17.29)
    rim = tray.section(17.31)
    assert base.covers(plane)
    gap = insertion_gap(caps,tray,plane)
    assert .28 < gap < .31 and plane.buffer(.28).disjoint(rim)
    skirt = caps.section(1.61)
    assert len(skirt.geoms) == len(keys(side))
    assert plane.covers(skirt)
    top = caps.section(10.49)
    for n,u,v,angle in keys(side):
        x,y = local((u,v))
        foot, = [g for g in skirt.geoms if g.contains(sh.Point(x,y))]
        assert foot.centroid.distance(sh.Point(x,y)) < .01
        assert top.contains(sh.Point(x,y))
        assert abs(foot.area - (584.5 if n==29 else 324.5)) < 1
    print(side, len(skirt.geoms), "key skirts. Minimum mesh gap", round(gap,3), flush=True)
    deck = tray.section(21.29)
    x,y = LENS_XY if side=="left" else TOUCH_XY
    assert deck.contains(sh.Point(x,-y))
    if side=="right":
        for x,y in CLICKS.values():
            assert tray.section(25.39).contains(sh.Point(x,-y))
            assert not tray.section(25.41).contains(sh.Point(x,-y))
        assert tray.section(32.39).contains(sh.Point(122,9))


if __name__ == "__main__":
    for hand in ("left","right"):
        check(hand)
