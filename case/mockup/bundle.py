"""Pack the portable SolidCraft project and slicer files for a print workstation."""

import struct
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np

from check import HERE, Plate
from plates import COLORS


def stl(triangles):
    """Preserve the common XYZ datum across all material volumes in a print."""
    records = np.zeros(len(triangles), dtype=[("normal","<f4",3),("tri","<f4",(3,3)),("tag","<u2")])
    records["tri"] = triangles
    t = records["tri"].astype(float)
    normals = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    sizes = np.linalg.norm(normals,axis=1)
    if sizes.min() <= 0:
        raise ValueError("STL precision collapsed a face")
    records["normal"] = normals/sizes[:,None]
    return struct.pack("<80sI",b"INDEX color volume in mm",len(t)) + records.tobytes()


if __name__ == "__main__":
    path = HERE.parents[1]/"build"/"mockup"/"INDEX-print.zip"
    path.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(path,"w",ZIP_DEFLATED) as out:
        out.write(HERE.parents[1]/"LICENSES"/"CC-BY-NC-4.0.txt", "LICENSE.txt")
        for name in ("INDEX-mockup.sc","README.md","assembled.png","parts.png"):
            out.write(HERE/name, name)
        for side in ("left","right"):
            for part in ("shell","keys","space"):
                stem = side+"-"+part
                for ext in (".sc",".3mf"):
                    out.write(HERE/(stem+ext),stem+ext)
                plate = Plate(stem)
                for i,(tri,lo,hi) in enumerate(plate.meshes):
                    label = list(COLORS.values())[i].replace(" ","-")
                    out.writestr(f"color-volumes/{stem}/{i+1}-{label}.stl",stl(tri))
    print(path)
