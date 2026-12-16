"""Preserve SolidCraft's mesh coordinates, grouping volumes by filament."""

from collections import defaultdict
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MODEL = "3D/3dmodel.model"
COLORS = {
    "#F6F3EB": "Warm white",
    "#292A2F": "Black",
    "#F15A31": "Orange",
    "#BDBDB7": "Light grey",
}


def package(source, dest):
    """Emit one build item. Independent build items can fall onto the bed on import."""
    with ZipFile(source) as raw:
        xml = ET.fromstring(raw.read(MODEL))
        keep = {f: raw.read(f) for f in raw.namelist() if f != MODEL}
    for node in xml.iter():
        node.tag = node.tag.removeprefix("{"+CORE+"}")
    xml.set("xmlns", CORE)
    resources, build = xml.find("resources"), xml.find("build")
    palette = resources.find("basematerials")
    assert len(build) == len(resources)-1 and not any("transform" in item.attrib for item in build)
    groups = defaultdict(list)
    for obj in resources.findall("object"):
        color = palette[int(obj.attrib["pindex"])].attrib["displaycolor"].upper()
        assert color in COLORS
        groups[color].append(obj.find("mesh"))
    resources.clear()
    bases = ET.SubElement(resources, "basematerials", id="1")
    names = [c for c in COLORS if c in groups]
    title = "INDEX "+dest.stem.replace("-", " ")
    obj = ET.SubElement(resources, "object", id="2", type="model", name=title, pid="1", pindex="0")
    mesh = ET.SubElement(obj, "mesh")
    points = ET.SubElement(mesh, "vertices")
    faces = ET.SubElement(mesh, "triangles")

    # PrusaSlicer 2.7 places each 3MF component on the bed separately. Supply
    # volume ranges in one mesh instead, alongside the standard face colors.
    xml.set("xmlns:slic3rpe", "http://schemas.slic3r.org/3mf/2017/06")
    tag = ET.Element("metadata", name="slic3rpe:Version3mf")
    tag.text = "1"
    xml.insert(0, tag)
    cfg = ET.Element("config")
    item = ET.SubElement(cfg, "object", id="2", instances_count="1")
    ET.SubElement(item, "metadata", type="object", key="name", value=title)
    for i, color in enumerate(names):
        label = COLORS[color]
        ET.SubElement(bases, "base", name=label, displaycolor=color)
        first = len(faces)
        for piece in groups[color]:
            start = len(points)
            points.extend(piece.find("vertices"))
            for face in piece.find("triangles"):
                for v in ("v1","v2","v3"):
                    face.set(v, str(start+int(face.attrib[v])))
                face.set("pid", "1")
                face.set("p1", str(i))
                faces.append(face)
        volume = ET.SubElement(item, "volume", firstid=str(first), lastid=str(len(faces)-1))
        for key, value in (("name",label), ("volume_type","ModelPart"), ("extruder",str(i+1))):
            ET.SubElement(volume, "metadata", type="volume", key=key, value=value)
    build.clear()
    ET.SubElement(build, "item", objectid=obj.attrib["id"])
    ET.indent(xml, " ")
    ET.indent(cfg, " ")
    types = ET.fromstring(keep["[Content_Types].xml"])
    for node in types.iter():
        node.tag = node.tag.split("}")[-1]
    types.set("xmlns", "http://schemas.openxmlformats.org/package/2006/content-types")
    ET.SubElement(types, "Default", Extension="config", ContentType="application/xml")
    ET.indent(types, " ")
    keep["[Content_Types].xml"] = ET.tostring(types, encoding="utf-8", xml_declaration=True)
    keep["Metadata/Slic3r_PE_model.config"] = ET.tostring(cfg, encoding="utf-8", xml_declaration=True)
    keep[MODEL] = ET.tostring(xml, encoding="utf-8", xml_declaration=True)
    with ZipFile(dest, "w") as out:
        for path, data in keep.items():
            out.writestr(ZipInfo(path), data, compress_type=ZIP_DEFLATED)
