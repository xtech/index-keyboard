"""INDEX review assembly. Rebuild after the individual SolidCraft parts."""

from concurrent.futures import ThreadPoolExecutor
import json
from math import atan2, cos, pi, radians, sin
import os
from pathlib import Path
import subprocess
import sys
import tempfile

OUT = Path(__file__).resolve().parent
CASE = OUT.parent
sys.path[:0] = [str(CASE), str(CASE.parent / "keyboard" / "tools")]
from shell import Part, local, mounts, LCD_STANDOFF, LENS_XY, LENS, LENS_RADIUS
from shell import TOUCH_STANDOFF, TOUCH_COVER, TOUCH_RADIUS, TOUCH_BOND
from shell import MIC_SEAT, MIC_SIZE, MIC_GASKET
from geometry import TOUCH_BOARD_XY, TOUCH_BOARD_SIZE, TOUCH_XY, TOUCH_HEADER, TOUCH_MOUNTS
from geometry import keys, key_width, PITCH, outline, rear, rear_ports, CLICKS, rocker_xy
from geometry import FIXED_LCD, LCD_SIZE, LCD_HEADER, LCD_MOUNTS, MIC_OFFSET, MIC_PORTS
from button import CAP_Z, STEM_Z
from placement import RIGHT_X, RIGHT_Y, MIDDLE

CLI = os.environ.get("SOLIDCRAFT_CLI", "solidcraft-cli")
SLATE = "#333336"
MID = "#5c5b5e"
PALE = "#dbd9d4"
CHARCOAL = "#444447"
STONE = "#f2f1ed"
PAPER = "#fcfbf7"
ORANGE = "#ec5728"
GOLD = "#c59245"
PCB = "#164847"
BLACK = "#1d1d20"
TOP = 9.4


def compile_design(p, path):
    with tempfile.TemporaryDirectory() as tmp:
        result = Path(tmp) / "report.json"
        status = subprocess.run([CLI, "run", "-", "--results", "--json-out", result,
                                 "--save", path, "--param-check", "strict", "--quiet"],
                                input=json.dumps({"commands": p.commands}), text=True,
                                cwd=OUT, env={**os.environ, "APPIMAGE_EXTRACT_AND_RUN": "1"})
        data = json.loads(result.read_text())
        if status.returncode:
            raise RuntimeError(f"{path}: {data.get('error')}")
        for item in data:
            if "planar_dof" in item and item["dof"] != 0:
                raise RuntimeError(f"{path}: {item}")
        path.with_suffix(".sc.bak").unlink(missing_ok=True)
        print(path.name, "ready", flush=True)
        return data


def shade(p, name, color):
    p.add("appearance.assign", bodies=[name], color=color)


def prism(p, shape, height, bottom, name, color, openings=()):
    p.add("sketch.create", name=name+" outline", plane="XY", offset=bottom)
    for contour in (shape,*openings):
        p.add("sketch.line", points=contour, closed=True, infer=False)
    count=sum(map(len,(shape,*openings)))
    p.add("sketch.constraint.fix", entities=[f"l{i+1}" for i in range(count)], fixed=True)
    p.add("sketch.solve")
    p.add("sketch.finish")
    p.add("solid.extrude", distance=height, name=name, operation="new", body_name=name)
    shade(p, name, color)


def box(p, name, center, size, color):
    p.add("solid.box", name=name, body_name=name, center=center, operation="new",
          length=size[0], width=size[1], height=size[2])
    shade(p, name, color)


def cylinder(p, name, base, diameter, height, color, axis=(0, 0, 1)):
    p.add("solid.cylinder", name=name, body_name=name, base=base, diameter=diameter,
          axis=axis, height=height, operation="new")
    shade(p, name, color)


def key_envelope(color, units=1):
    p = Part()
    box(p, "MX body", [0,0,4.75], [13.7,13.7,9.5], BLACK)
    width = 18.2 + PITCH*(units-1)
    box(p, "Keycap", [0,0,13.95], [width,18.2,8.9], color)
    p.add("solid.fillet", body="Keycap", name="Skirt corners", radius=2.8,
          edges=[[u*width/2,v*9.1,13.95] for u in (-1,1) for v in (-1,1)])
    p.add("solid.chamfer", body="Keycap", name="Key shoulders", distance=1.45,
          edges=[[0,-9.1,18.4]])
    p.add("solid.fillet", body="Keycap", name="Top lip", radius=1.5,
          edges=[[0,-7.65,18.4]])
    return p


def transform(x, y, z, angle=0, axis="z", yaw=0):
    c, s = cos(radians(angle)), sin(radians(angle))
    if axis == "y":
        a,b = cos(radians(yaw)), sin(radians(yaw))
        return [a*c,-b,a*s,x, b*c,a,b*s,y, -s,0,c,z]
    return [c,-s,0,x, s,c,0,y, 0,0,1,z]


class Scene(Part):
    def __init__(self):
        super().__init__()
        self.loaded = {}

    def put(self, source, name, x, y, z, angle=0, color=None, axis="z", yaw=0):
        path = source if source.startswith("envelopes/") else "../"+source
        self.add("component.insert_design", path=path+".sc", name=name,
                 matrix=transform(x,y,z,angle,axis,yaw), reuse=path in self.loaded)
        if path not in self.loaded and color:
            self.add("appearance.assign", components=[name], color=color)
        self.loaded[path] = name

    def key(self, style, ref, x, y, z, a):
        self.put("envelopes/"+style, ref, x,y,z,a)

    def half(self, side, ox, oy=0):
        left = side == "left"
        title = side.capitalize()
        self.put(side+"/tray", title+" tray", ox,oy,0,color=PALE)
        fixings=LCD_MOUNTS if left else TOUCH_MOUNTS
        openings=[]
        for x,y in fixings.values():
            openings.append([(ox+x+1.1*cos(i*pi/12),oy-y+1.1*sin(i*pi/12)) for i in range(24)])
        prism(self, [[ox+x,oy+y] for x,y in map(local,outline(side))], 1.6, TOP-1.6,
              title+" PCB", PCB, openings)
        self.put(side+"/plate", title+" plate", ox,oy,TOP+3.5,color=STONE)
        self.put(side+"/fascia", title+" fascia", ox,oy,TOP,color=STONE)
        for i, point in mounts(side):
            if i < 3 or i in fixings:
                continue
            x,y = local(point)
            self.put("spacer", f"{title} sleeve {i}", ox+x,oy+y,TOP,color=BLACK)
        for n,x,y,angle in keys(side):
            x,y=local((x,y))
            family = ("accent" if n==29 else "wide" if key_width(side,n)!=1 else
                      "thumb" if n>=27 else
                      "secondary" if n%6==1 or n>=25 else "primary")
            self.key(family, f"{title} SW{n}", ox+x,oy+y,TOP,angle)
        rx,ry = rocker_xy(side)
        self.rocker(title, ox+rx, oy-ry, 8.44 if left else -8.44, 90 if left else 0)
        if left:
            self.display(ox,oy)
        else:
            x,y=ox+122,oy+9
            self.put("knob/spacer", "Stator seat", x,y,TOP,color=BLACK)
            cylinder(self,"Encoder magnet envelope",[x,y,TOP+2.2],11.5,2.2,BLACK)
            box(self,"AS5047P",[x,y,TOP+0.6],[5,6.4,1.2],BLACK)
            cylinder(self,"Gimbal stator",[x,y,TOP+4.4],32,3.5,BLACK)
            cylinder(self,"Gimbal rotor",[x,y,TOP+8.2],32,9,SLATE)
            self.put("knob/cap", "Haptic dial", x,y,TOP+17.2,color=SLATE)
            self.put("knob/face", "Dial face", x,y,TOP+21.2,color=CHARCOAL)
            box(self,"Painted index",[x,y+13,TOP+22.62],[1.1,4.4,.34],ORANGE)
            self.trackpad(ox,oy)
            self.microphones(ox,oy)
            self.buttons(ox,oy)
        edge=oy-rear(side)
        for label,x in rear_ports(side):
            w,d,h = (8.94,7.3,3.2) if label=="USB-C" else (9.5,4.05,4.35)
            box(self,title+" "+label,[ox+x,edge-(4.3 if label=="USB-C" else 3.025),TOP+h/2],
                [w,d,h], MID if label=="USB-C" else BLACK)
        switches = [(27,-8),(27,12)] if left else [(30,9.5),(44,9.5)]
        for label,(x,y) in zip(("BOOT","RESET"),switches):
            cylinder(self,title+" "+label,[ox+x,oy-y,TOP],3.2,2,BLACK)

    def display(self,ox,oy):
        x,y = ox+FIXED_LCD[0],oy-FIXED_LCD[1]
        z = TOP+LCD_STANDOFF
        w,d = LCD_SIZE
        bores=[]
        for n,(u,v) in LCD_MOUNTS.items():
            a,b = ox+u,oy-v
            bores.append([(a+1.5*cos(i*pi/12), b+1.5*sin(i*pi/12)) for i in range(24)])
            self.put("left/lcd_spacer", f"LCD sleeve {n}", a,b,TOP,color=STONE)
            cylinder(self,f"LCD washer {n}",[a,b,z+1.2],4.5,.3,MID)
            cylinder(self,f"LCD head {n}",[a,b,z+1.5],3.8,1.6,SLATE)
            # Below the washer the thread root stops inside the pilot.
            cylinder(self,f"LCD thread {n}",[a,b,z+1.5-12],1.6,11.7,MID)
        corners=[(x+i*w/2,y+j*d/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        prism(self,corners,1.2,z,"HS32B01A carrier",PCB,bores)
        hx,hy = ox+LCD_HEADER[0],oy-LCD_HEADER[1]
        box(self,"J7 CN2 header",[hx,hy,TOP+LCD_STANDOFF/2],[2.54,25.4,LCD_STANDOFF],SLATE)
        # Rear connector envelope from the profile and rear photograph.
        box(self,"LCD flex socket",[x-1.25,y,z-1],[5,26,2],BLACK)
        box(self,"HS32B01A panel",[x,y,z+1.2+2.71/2],[77.7,55.04,2.71],BLACK)
        x,y = ox+LENS_XY[0],oy-LENS_XY[1]
        glass_z = TOP+11.9-LENS[2]/2
        box(self,"LCD lens",[x,y,glass_z],LENS,"#131821")
        self.add("solid.fillet",body="LCD lens",name="Lens corners",radius=LENS_RADIUS,
                 edges=[[x+i*LENS[0]/2,y+j*LENS[1]/2,glass_z] for i in (-1,1) for j in (-1,1)])
        # Graphic marks only. The studio render maps a real RGB565 frame here.
        for label,dx in (("L",-12),("R",12)):
            cylinder(self,"Pip iris "+label,[x+dx,y,21.30],18,.01,"#58dfd8")
            cylinder(self,"Pip pupil "+label,[x+dx+1,y,21.31],12,.01,"#152136")
            cylinder(self,"Pip glint "+label,[x+dx-1,y+2,21.32],4,.01,PAPER)

    def rocker(self,title,x,y,tilt,yaw):
        ax,ay = cos(radians(yaw)),sin(radians(yaw))
        def place(u):
            return x+ax*u,y+ay*u
        self.put("rocker/frame", title+" rocker base", x,y,TOP,yaw,color=SLATE)
        self.put("rocker/shroud", title+" indicator bezel", x,y,28.1,180,SLATE,axis="y",yaw=yaw)
        pivot=TOP+14.8
        self.put("rocker/flag", title+" flag", *place(2.5*sin(radians(tilt))),
                 pivot+2.5*cos(radians(tilt)),180+tilt,color=BLACK,axis="y",yaw=yaw)
        for dx,tile,color in [(-8,"dot",ORANGE),(8,"bar",PAPER)]:
            c,s=cos(radians(tilt)),sin(radians(tilt))
            self.put("rocker/"+tile,title+" "+tile, *place(dx*c+2.5*s),pivot+2.5*c-dx*s,
                     tilt,color,axis="y",yaw=yaw)
            cylinder(self,title+" core "+tile,[*place(dx),TOP],8.5,12,SLATE)
        cylinder(self,title+" pivot",[x+ay*6.75,y-ax*6.75,pivot],2,13.5,GOLD,[-ay,ax,0])

    def microphones(self,ox,oy):
        outer,inner,_ = MIC_GASKET
        height = MIC_SIZE[2]
        circle = [(cos(i*pi/24),sin(i*pi/24)) for i in range(48)]
        for n,(x,y) in enumerate(MIC_PORTS,1):
            port,y = ox+x,oy-y
            center = port-MIC_OFFSET
            box(self,f"MIC{n}",[center,y,TOP+height/2],MIC_SIZE,MID)
            outline = [(port+outer*c/2,y+outer*s/2) for c,s in circle]
            bore = [(port+inner*c/2,y+inner*s/2) for c,s in circle]
            prism(self,outline,MIC_SEAT-height,TOP+height,f"MIC{n} gasket",BLACK,[bore])

    def trackpad(self, ox, oy):
        x,y = ox+TOUCH_BOARD_XY[0],oy-TOUCH_BOARD_XY[1]
        z = TOP+TOUCH_STANDOFF
        w,d = TOUCH_BOARD_SIZE
        bores=[]
        for n,(u,v) in TOUCH_MOUNTS.items():
            a,b = ox+u,oy-v
            bores.append([(a+1.1*cos(i*pi/12), b+1.1*sin(i*pi/12)) for i in range(24)])
            self.put("pointer/spacer", f"Touch sleeve {n}", a,b,TOP,color=STONE)
            cylinder(self,f"Touch head {n}",[a,b,z+1.6],4,.6,SLATE)
            cylinder(self,f"Touch thread {n}",[a,b,z+1.6-14],1.6,14,MID)
        corners=[(x+i*w/2,y+j*d/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        prism(self,corners,1.6,z,"Touch PCB",PCB,bores)
        box(self,"J8 header",[ox+TOUCH_HEADER[0],oy-TOUCH_HEADER[1],TOP+TOUCH_STANDOFF/2],
            [12.7,2.54,TOUCH_STANDOFF],SLATE)
        box(self,"MTCH6102",[ox-6,oy-95.2,z-.25],[4,4,.5],BLACK)
        x,y = ox+TOUCH_XY[0],oy-TOUCH_XY[1]
        w,d,h = TOUCH_COVER
        z+=1.6
        for label,height,color in [("Touch adhesive",TOUCH_BOND,MID),("Touch cover",h,"#cbc9c4")]:
            box(self,label,[x,y,z+height/2],[w,d,height],color)
            self.add("solid.fillet",body=label,name=label+" corners",radius=TOUCH_RADIUS,
                     edges=[[x+i*w/2,y+j*d/2,z+height/2] for i in (-1,1) for j in (-1,1)])
            z+=height

    def buttons(self, ox, oy):
        for number,(x,y) in CLICKS.items():
            a,b=ox+x,oy-y
            ref=f"SW{number}"
            travel=f"press{number}"
            self.add("parameters.add", name=travel, expression="0 mm", favorite=True,
                     comment=f"{ref} travel, 0 mm released to 0.25 mm pressed")
            box(self,ref+" body",[a,b,10.225],[4.7,3.5,1.65],BLACK)
            box(self,ref+" actuator",[a,b,f"11.475 mm - {travel} / 2"],
                [2.6,2,f"0.85 mm - {travel}"],ORANGE)
            self.put("pointer/click",ref+" plunger",a,b,f"{STEM_Z} mm - {travel}",180,BLACK,axis="y")
            self.put("pointer/button",ref+" cap",a,b,f"{CAP_Z} mm - {travel}",180,PALE,axis="y")


def review_sections(scene):
    """Keep the saved cut planes and matching views with the editable model."""
    sections = {}
    # A diagonal through H13 and H16 shows the bonded film and both fasteners.
    x0,y0=TOUCH_MOUNTS[13]
    x1,y1=TOUCH_MOUNTS[16]
    diagonal=atan2(y1-y0,x1-x0)
    for name,(px,py),z,yaw,fov in [
            ("LCD mounting",LCD_MOUNTS[12],12,0,.087),
            ("Microphone port",MIC_PORTS[0],14.5,0,.043),
            ("Trackpad stack",TOUCH_BOARD_XY,13,diagonal,.14),
            ("Click travel",CLICKS[52],18,0,.068)]:
        x,y=(px,-py) if name=="LCD mounting" else (RIGHT_X+px,RIGHT_Y-py)
        camera = dict(target=[x,y,z],yaw=yaw,pitch=0,distance=400,fov=fov)
        cut = dict(plane={"origin":[x,y,0],"normal":[-sin(yaw),-cos(yaw),0]},slice=.15,hatch=True)
        scene.add("view.save",name=name,camera=camera)
        scene.add("inspect.section",save=name,**cut)
        sections[name]=cut
    scene.add("inspect.section",clear=True)
    return sections


def check_clicks(report, pose):
    """Resolve reused linked parts by axis and check both moving contacts."""
    for n,(x,y) in CLICKS.items():
        press=pose[n]
        expected={f"SW{n} actuator":(11.05,11.9-press),
                  "click":(11.9-press,STEM_Z-press),
                  "button":(22.2-press,CAP_Z-press)}
        for body in report["bodies"]:
            name=body["name"].split(" (")[0]
            if name not in expected:
                continue
            low,high=body["bbox"]["min"],body["bbox"]["max"]
            if (abs((low[0]+high[0])/2-(RIGHT_X+x))>1e-5 or
                abs((low[1]+high[1])/2-(RIGHT_Y-y))>1e-5):
                continue
            bottom,top=expected.pop(name)
            if abs(low[2]-bottom)>1e-5 or abs(high[2]-top)>1e-5:
                raise RuntimeError(f"SW{n} {name} lost contact at {press} mm")
        if expected:
            raise RuntimeError(f"SW{n} missing components {list(expected)}")


if __name__=="__main__":
    if (OUT/".~INDEX.sc.lock").exists():
        raise SystemExit("Close INDEX.sc in SolidCraft before rebuilding the assembly.")
    (OUT/"envelopes").mkdir(exist_ok=True)
    styles={"primary":PAPER,"secondary":"#f8f8f5","thumb":PAPER,"accent":STONE,
            "wide":"#f8f8f5"}
    def envelope(item):
        style,color=item
        units=key_width("left",29) if style in ("accent","wide") else 1
        return compile_design(key_envelope(color,units),OUT/"envelopes"/(style+".sc"))
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(envelope,styles.items()))
    scene=Scene()
    scene.half("left",0)
    scene.half("right",RIGHT_X,RIGHT_Y)
    sections=review_sections(scene)
    # Exercise each switch independently, then all at overtravel, then save at rest.
    poses = [dict.fromkeys(CLICKS,0) | {n:.25} for n in CLICKS]
    poses += [dict.fromkeys(CLICKS,press) for press in (.30,0)]
    for pose in poses:
        scene.add("parameters.change",changes={f"press{n}":f"{v} mm" for n,v in pose.items()})
        scene.add("inspect.interference")
        scene.add("inspect.measure")
    results=compile_design(scene,OUT/"INDEX.sc")[-3*len(poses):]
    for i,pose in enumerate(poses):
        clashes,report=results[i*3+1:i*3+3]
        if any(clashes[k] for k in ("count", "pairs_not_checked", "pairs_excluded",
                                    "budget_exceeded", "truncated", "unchecked")):
            raise RuntimeError(f"Assembly interference test failed: {clashes}")
        check_clicks(report,pose)
        print(f"Press {pose} mm.",clashes["checked"],"bodies checked",flush=True)
        print(report["body_count"], "solids", report["total"]["open_bodies_skipped"], "open")
        if report["total"]["open_bodies_skipped"]:
            raise RuntimeError("Open bodies in assembly")

    camera={"target":[MIDDLE-5,-72,15],"yaw":-0.09,"pitch":1.04,"distance":650,"fov":0.404}
    subprocess.run([CLI,"snapshot",OUT/"INDEX.sc","--camera",json.dumps(camera),
                    "--no-grid","--no-axes","--quality","fine","--width","2500",
                    "--height","1500","--out",OUT/"INDEX.png"],check=True,cwd=OUT,
                   env={**os.environ,"APPIMAGE_EXTRACT_AND_RUN":"1"})

    for name,cut in sections.items():
        dest=OUT/{"LCD mounting":"lcd.png", "Trackpad stack":"pad.png",
                  "Microphone port":"microphone.png", "Click travel":"click.png"}[name]
        subprocess.run([CLI,"snapshot",OUT/"INDEX.sc","--view",name,"--section",json.dumps(cut),
                        "--no-grid","--no-axes","--quality","fine","--width","1550",
                        "--height","1080","--out",dest],check=True,cwd=OUT,
                       env={**os.environ,"APPIMAGE_EXTRACT_AND_RUN":"1"})
