"""Render the actual 3MF triangles and colors in Blender without extra decals."""
from math import cos, radians, sin
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from assembly.placement import MIDDLE, RIGHT_X, RIGHT_Y

view, output, pixels, samples = sys.argv[sys.argv.index("--")+1:]
parts = view == "parts"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(samples)
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.render.resolution_x = int(pixels)
scene.render.resolution_y = round(int(pixels)*(.86 if parts else .59))
scene.render.resolution_percentage = 100
scene.render.filepath = str(Path(output).resolve())
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Sky")
scene.world.use_nodes = True
sky = scene.world.node_tree.nodes["Background"]
sky.inputs["Color"].default_value = (.86,.91,1,1)
sky.inputs["Strength"].default_value = .24


def material(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    rgb = [int(color[i:i+2],16)/255 for i in [1,3,5]]
    b.inputs["Base Color"].default_value = tuple(((c+.055)/1.055)**2.4 for c in rgb)+(1,)
    b.inputs["Roughness"].default_value = .49
    return m


def add(name, data):
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    return ob


def plate(side, kind):
    title = side+"-"+kind
    with ZipFile(HERE/(title+".3mf")) as data:
        xml = ET.fromstring(data.read("3D/3dmodel.model"))
    for n in xml.iter():
        n.tag = n.tag.split("}")[-1]
    points = [tuple(float(n.get(k)) for k in "xyz") for n in xml.iter("vertex")]
    indices = [tuple(int(n.get(k)) for k in ("v1","v2","v3")) for n in xml.iter("triangle")]
    g = bpy.data.meshes.new(title)
    g.from_pydata(points,[],indices)
    for n in xml.iter("base"):
        g.materials.append(material(n.get("name"),n.get("displaycolor")))
    g.polygons.foreach_set("material_index", [int(n.get("p1")) for n in xml.iter("triangle")])
    g.update()
    ob = add(title,g)
    right = side == "right"
    x,y = (RIGHT_X,RIGHT_Y) if right else (0,0)
    if parts:
        ob.location = x, y-(0 if kind=="shell" else 142), 0
    else:
        a = radians(6 if right else -6)
        px,py = 72,-64-y
        ob.location = x+px-px*cos(a)+py*sin(a), y+py-px*sin(a)-py*cos(a), 0 if kind=="shell" else 17.3
        ob.rotation_euler.z = a


def aim(ob, at, target):
    ob.location = at
    ob.rotation_euler = (Vector(target)-Vector(at)).to_track_quat("-Z","Y").to_euler()


for hand in ("left","right"):
    for kind in ("shell","keys","space"):
        plate(hand,kind)

bpy.ops.mesh.primitive_plane_add(size=3500, location=(0,0,-.015))
bpy.context.object.data.materials.append(material("Ground","#929899"))
focus = (MIDDLE,-128,13) if parts else (MIDDLE,-69,14)
for name,at,w,d,power,color in [
        ("Window",(-130,30,485),320,340,3800000,(1,.94,.87)),
        ("Card",(500,-210,320),350,240,850000,(.83,.9,1)),
        ("Strip",(250,280,195),480,50,720000,(1,.93,.84))]:
    lamp = bpy.data.lights.new(name,"AREA")
    lamp.shape = "RECTANGLE"
    lamp.size,lamp.size_y,lamp.energy,lamp.color = w,d,power,color
    aim(add(name,lamp),at,focus)
cam = bpy.data.cameras.new("Camera")
scene.camera = add("View",cam)
cam.clip_end = 5000
cam.type = "ORTHO"
cam.ortho_scale = 430 if parts else 445
aim(scene.camera,(MIDDLE,-130,900) if parts else (MIDDLE-100,-734,759),focus)
bpy.ops.render.render(write_still=True)
