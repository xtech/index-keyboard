"""Render SolidCraft's exported assembly mesh using Blender 4.5 Cycles.

Usage and appearance notes are in the assembly guide. No part is remodelled.
Legend decals, a real frame from Pip, material choices and the display pose
are for presentation. Dimensions and the print masters come from SolidCraft.
"""
import json
from math import sin, cos, radians
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'keyboard'/'tools'))
from geometry import ORIGIN, keys, LCD_ACTIVE, CLICKS, ROCKER_LABEL, ROCKER_TEXT, rocker_mark
sys.path.insert(0,str(ROOT/'case'/'assembly'))
from placement import RIGHT_X, RIGHT_Y, MIDDLE, SPLIT_X

args = sys.argv[sys.argv.index('--')+1:]
source, output, style, pixels, samples = args
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'
S.cycles.samples = int(samples)
S.cycles.use_denoising = True
S.cycles.max_bounces = 5
S.cycles.diffuse_bounces = 3
S.cycles.glossy_bounces = 3
S.render.resolution_x = int(pixels)
S.render.resolution_y = round(int(pixels)*.643)
S.render.resolution_percentage = 100
S.render.filepath = str(Path(output).resolve())
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.render.image_settings.file_format='PNG'
S.world = bpy.data.worlds.new('Studio')
S.world.use_nodes=True
S.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.82,.88,1,1)
S.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.20


def material(name, color, rough=.42, metal=0, grain=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree=m.node_tree
    b=tree.nodes.get('Principled BSDF')
    def linear(channel):
        c=int(channel,16)/255
        return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    rgb=tuple(linear(color[i:i+2]) for i in [0,2,4])+(1,)
    b.inputs['Base Color'].default_value=rgb
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    if grain:
        tc=tree.nodes.new('ShaderNodeTexCoord')
        noise=tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=6
        noise.inputs['Detail'].default_value=2
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=grain
        bump.inputs['Distance'].default_value=.05
        tree.links.new(tc.outputs['Object'],noise.inputs['Vector'])
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],b.inputs['Normal'])
    return m


ivory = material('Mineral shell','f5f4f1',.36,grain=.22)
bone = material('PBT • cotton','fcfbf9',.39,grain=.16)
fog = material('PBT • putty','eae9e6',.41,grain=.16)
ink = material('Charcoal legends','333034',.51)
charcoal = material('Graphite','303235',.38,grain=.15)
dark = material('Shadow','16181a',.5)
alloy = material('Anodised rim','46484a',.29,.70,.1)
satin = material('Turned face','34363a',.31,.53,.19)
orange = material('Vermilion','fa5036',.36,grain=.1)
glide = material('Matte polycarbonate','c0c3c0',.48,grain=.09)
red = material('Layer • coral','d32c36',.48)
teal = material('Layer • jade','13766f',.5)
mist = material('Base porcelain','e7e5df',.45,grain=.22)
screen = material('Masked lens','0b0d13',.16)
stone = material('Warm grey ground','a4a199',.75,grain=.12)


def new(name,data,mat=None):
    obj=bpy.data.objects.new(name,data)
    S.collection.objects.link(obj)
    if mat:
        data.materials.append(mat)
    return obj


def mesh(name,verts,faces,mat):
    g=bpy.data.meshes.new(name)
    g.from_pydata(verts,[],faces)
    g.update()
    return new(name,g,mat)


def stage(obj,right):
    # Rotate each complete half as a unit about the centre of its main PCB.
    pivot=Vector((RIGHT_X+72 if right else 72,-64,0))
    a=radians((1 if right else -1)*(8 if style=='hero' else 0))
    x,y,z=obj.location-pivot
    obj.location=pivot+Vector((x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),z))
    obj.rotation_euler.z+=a


font=bpy.data.fonts.load('/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Bold.ttf')
icons=bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')


def mark(legend,x,y,z,size,mat=ink,angle=0,spacing=1.0,face=font,align='CENTER'):
    g=bpy.data.curves.new(legend,'FONT')
    g.body=legend
    g.size=size
    g.font=face
    g.align_x=align
    g.align_y='CENTER'
    g.space_character=spacing
    g.resolution_u=6
    o=new(legend,g,mat)
    o.location=x,y,z+.016
    o.rotation_euler.z=radians(angle)
    stage(o,x>SPLIT_X)


def mic_legend(x,y,z):
    """Printed capsule and cradle below the PTT key legend."""
    arc = np.linspace(0,np.pi,17)
    capsule = [(.79*cos(t),.67+.79*sin(t)) for t in arc]
    capsule += [(-u,-v) for u,v in capsule]
    cradle = [(-1.68,-.15)] + [(-1.68*cos(t),-.67-1.68*sin(t)) for t in arc]
    cradle += [(1.68,-.15),(1.28,-.15)] + [(1.28*cos(t),-.67-1.28*sin(t)) for t in arc]
    cradle += [(-1.28,-.15)]
    stem = [(-.22,-3.02),(.22,-3.02),(.22,-2.31),(-.22,-2.31)]
    for outline in (capsule,cradle,stem):
        obj=mesh('Microphone',[(u,v,0) for u,v in outline],[tuple(range(len(outline)))],red)
        obj.location=x,y,z+.016
        stage(obj,True)


labels={
    'left':'esc 1 2 3 4 5 tab Q W E R T caps A S D F G shift Z X C V B ctrl alt fn del space'.split(),
    'right':'back 0 9 8 7 6 \\ P O I U Y enter ; L K J H shift / . , M N M4 M3 M2 M1 space PTT'.split()
}
# Small secondary legends follow the number pad and navigation groups.
# These are an example keymap for the studio views.
numpad = dict(zip("UIOJKLM,.", "789456123"))
numpad.update({"M1":"0", "M2":".", "Y":"■", "H":"◀", "N":"▶", "B":"−"})
layer = {"Q":"!", "W":"@", "E":"#", "R":"$", "T":"%", "A":"~", "S":"^",
         "D":"·", "F":"[", "G":"]", "Z":"<", "X":">", "C":"=", "V":"÷",
         "B":"+", "Y":"^", "U":"&", "I":"*", "O":"(", "P":")",
         ";":":", "/":"?", ".":">", ",":"<", "M3":"{", "M4":"}"}
caps=[]
for side in ('left','right'):
    for i,x,y,a in keys(side):
        caps.append((x-ORIGIN[0]+(RIGHT_X if side=='right' else 0),ORIGIN[1]-y+(RIGHT_Y if side=="right" else 0),a,labels[side][i-1],
                     bone))

parts=json.loads(Path(source).read_text())['bodies']
for b in parts:
    name=b['name']
    if name.startswith('Pip '):
        continue
    xyz=np.array(b['positions'])
    lo,hi=xyz.min(axis=0),xyz.max(axis=0)
    x,y,z=(lo+hi)*.5
    k=name.split(' (')[0]
    m=dark
    if k=='Keycap':
        item=min(caps,key=lambda p:(p[0]-x)**2+(p[1]-y)**2)
        assert abs(item[0]-x)<.05 and abs(item[1]-y)<.05,(name,item,x,y)
        caps.remove(item)
        cx,cy,a,label,m=item
        small=len(label)>1
        def legend(label,dx,dy,size,color,face=font):
            c,s=cos(radians(a)),sin(radians(a))
            mark(label,cx+c*dx-s*dy,cy+s*dx+c*dy,hi[2],size,color,a,1.0,face)
        legend(label,0,2.1 if label!="space" else .45,6.2 if not small else 4.55,ink)
        if label=="PTT":
            mic_legend(cx,cy-2.35,hi[2])
        if label in numpad:
            legend(numpad[label],3.75,-3.6,5.1,red,icons if label in ["Y","H","N"] else font)
        if label in layer:
            legend(layer[label],-3.75,-3.6,4.45,teal,font)
    elif k=='plate':
        m=charcoal
    elif k=='fascia':
        m=ivory
    elif k in ('cap','Gimbal rotor'):
        m=alloy
    elif k=='face':
        m=satin
    elif k=='LCD lens':
        m=screen
        display=(x,y,hi[2]+.025)
    elif k=='Touch cover':
        m=glide
    elif k=='tray':
        m=mist
    elif k=='shroud':
        m=charcoal
    elif k in ('Painted index','dot'):
        m=orange
    elif k=='bar':
        m=bone
    elif k=='button':
        m=fog
        number=min(CLICKS, key=lambda n:(x-RIGHT_X-CLICKS[n][0])**2+(y-RIGHT_Y+CLICKS[n][1])**2)
        mark({52:'L',53:'R',54:'M'}[number],x,y,hi[2],4.6,teal)
    faces=[tri for f in b['faces'] for tri in f['triangles']]
    obj=mesh(name,b['positions'],faces,m)
    stage(obj,x>SPLIT_X)
assert not caps
del parts

# The wire frame is top-left first, RGB565, most significant byte first.
# Convert to scene-linear RGBA and map the actual pixel area onto the lens.
music = style in ('detail','hero')
pixels565=np.fromfile(ROOT/('build/music.bin' if music else 'build/pip.bin'),dtype='>u2').reshape(240,320)[::-1]
rgba=np.ones((240,320,4),dtype=np.float32)
for channel,shift,maximum in [(0,11,31),(1,5,63),(2,0,31)]:
    srgb=((pixels565>>shift)&maximum)/maximum
    rgba[:,:,channel]=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
frame=bpy.data.images.new('Pip RGB565',width=320,height=240,float_buffer=True)
frame.pixels.foreach_set(rgba.ravel())
frame.update()
panel=material('HS32B01A','020306',.17)
nodes=panel.node_tree.nodes
tex=nodes.new('ShaderNodeTexImage')
tex.image=frame
tex.interpolation='Closest'
shader=nodes.get('Principled BSDF')
panel.node_tree.links.new(tex.outputs['Color'],shader.inputs['Emission Color'])
shader.inputs['Emission Strength'].default_value=2.2
x,y,z=display
uv=[(0,0),(1,0),(1,1),(0,1)]
corners=[(x+(u-.5)*LCD_ACTIVE[0],y+(v-.5)*LCD_ACTIVE[1],z) for u,v in uv]
owl=mesh('Pip • music' if music else 'Pip • curious',corners,[(0,1,2,3)],panel)
layer=owl.data.uv_layers.new()
for i,coord in enumerate(uv):
    layer.data[i].uv=coord
stage(owl,False)
mark('INDEX',RIGHT_X+80,RIGHT_Y+8,21.3,7,ink,spacing=1.16)
# Printed outline around each flag bezel, branching to the same label.
for side,(dx,dy) in (('left',(0,0)),('right',(RIGHT_X,RIGHT_Y))):
    m=rocker_mark(side)
    def place(points,z):
        return [(dx+u,dy-v,z) for u,v in points]
    n=len(m['outer'])
    ring=mesh('Flag outline',place(m['outer'],21.316)+place(m['inner'],21.316),
              [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],ink)
    stage(ring,side=='right')
    # The round branch arrives as convex pieces, one face each.
    verts,faces=[],[]
    for piece in m['branch']:
        faces.append(tuple(range(len(verts),len(verts)+len(piece))))
        verts+=place(piece,21.317)
    stage(mesh('Flag branch',verts,faces,ink),side=='right')
    u,v=m['label']
    # SolidCraft sizes capitals, Blender the em. Roboto Bold capitals are 0.711 em.
    # About 0.4 mm of extra tracking, matching ROCKER_SPACING in the inlay.
    mark(ROCKER_LABEL,dx+u,dy-v,21.3,ROCKER_TEXT/.711,ink,spacing=1.17,align='LEFT')
mark('5 9    /    S P L I T',RIGHT_X+80,RIGHT_Y+2,21.3,2.25,ink)
mark('●',RIGHT_X+94,RIGHT_Y+9,21.3,3.3,orange,face=icons)

# Matte cyclorama and large area softboxes, with all coordinates in millimetres.
mesh('Seamless',[(-1500,-1500,-.05),(1500,-1500,-.05),(1500,1500,-.05),
                 (-1500,1500,-.05)],[(0,1,2,3)],stone)
def aim(o,position,target):
    o.location=position
    o.rotation_euler=(Vector(target)-Vector(position)).to_track_quat('-Z','Y').to_euler()


def softbox(name,at,w,h,power,color):
    b=bpy.data.lights.new(name,'AREA')
    b.shape='RECTANGLE'
    b.size=w
    b.size_y=h
    b.energy=power
    b.color=color
    aim(new(name,b),at,(MIDDLE,-70,0))


softbox('Window',(-170,100,475),270,365,4150000,(1,.939,.858))
softbox('Card',(540,-235,295),380,260,910000,(.845,.899,1))
softbox('Strip',(240,230,210),490,64,715000,(1,.95,.89))
cam=bpy.data.cameras.new('Studio camera')
S.camera=new('View',cam)
cam.clip_end=5000
cam.lens=81
if style=='pointer':
    aim(S.camera,(RIGHT_X-27,-271,227),(RIGHT_X+25,-119,21))
    cam.lens=58
elif style=='detail':
    aim(S.camera,(108,-154,245),(65,-8,20))
    cam.lens=65
elif style=='top':
    cam.type='ORTHO'
    cam.ortho_scale=421
    aim(S.camera,(MIDDLE,-68.5,1100),(MIDDLE,-68.5,0))
else:
    aim(S.camera,(MIDDLE-37,-707,825),(MIDDLE+2,-65,14))
bpy.ops.render.render(write_still=True)
