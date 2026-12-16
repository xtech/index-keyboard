"""Generate the two actual-size paper templates with Pycairo, in millimetres."""
from math import pi, radians, cos, sin, hypot, atan2, tan
from pathlib import Path
import sys
import cairo

from geometry import ORIGIN, keys, LCD_ACTIVE, CLICKS, MIC_PORTS, TOUCH_XY, PITCH, key_width, rear, rear_ports, rocker_xy
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'case'))
from shell import outer, board_x, LENS_XY, LENS, LENS_RADIUS
from shell import TOUCH_COVER, TOUCH_RADIUS

ROOT = Path(__file__).resolve().parents[2]
SCALE = 72/25.4
INK = '202D2A'
GRAY = '62736F'
FAINT = 'D3DCD7'
DECK = 'EEF1EA'
PAPER = 'FFFFFF'
CLAY = 'EC6736'
AQUA = 'A1BCB6'


def color(hexrgb):
    c.set_source_rgb(*[int(hexrgb[i:i+2],16)/255 for i in (0,2,4)])


def txt(x, y, value, size=3, ink=INK, bold=False, align=0, mono=False):
    c.select_font_face('DejaVu Sans Mono' if mono else 'Roboto', cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    color(ink)
    c.move_to(x-c.text_extents(value).x_advance*align, y)
    c.show_text(value)


def fill(bg, edge=None, w=.25):
    if bg:
        color(bg)
        c.fill_preserve()
    if edge:
        color(edge)
        c.set_line_width(w)
        c.stroke()
    else:
        c.new_path()


def circle(x, y, r, bg=None, edge=None, w=.25):
    c.new_path()
    c.arc(x,y,r,0,2*pi)
    fill(bg,edge,w)


def line(x,y,u,v,ink=INK,w=.25):
    c.move_to(x,y)
    c.line_to(u,v)
    fill(None,ink,w)


def rect(x,y,w,h,bg=None,edge=None,r=0,pen=.25):
    if r:
        c.new_path()
        for i,(cx,cy) in enumerate([(x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r)]):
            c.arc(cx,cy,r,(i-1)*pi/2,i*pi/2)
        c.close_path()
    else:
        c.rectangle(x,y,w,h)
    fill(bg,edge,pen)


def key(side,x,y,angle,n,bg):
    c.save()
    c.translate(x,y)
    c.rotate(-radians(angle))
    w = 18.2 + (key_width(side,n)-1)*PITCH
    rect(-w/2,-9.1,w,18.2,bg,INK,2.1,.3)
    rect(-w/2+1.8,-7.75,w-3.6,14.1,None,GRAY,1.5,.18)
    txt(0,.27,str(n).zfill(2),3.1,INK,True,.5,True)
    if n==29:
        txt(0,4.7,"NAV" if side=="left" else "SPACE",2.5,INK,True,.5,True)
    right = {12:"Y",18:"H",24:"N",30:"PTT"}
    if side=="right" and n in right:
        txt(0,4.7,right[n],2.5,INK,True,.5,True)
    c.restore()


def page(i, title, detail):
    txt(15,16,'INDEX',5,INK,True)
    circle(31.7,15.2,.88,CLAY)
    txt(195,16,f'FIT STUDY     /     0{i}   OF   02',2.8,GRAY,False,1,True)
    line(15,20,195,20)
    txt(15,32,title,8,INK,True)
    txt(15,39,detail,3.55)
    line(15,270,195,270,GRAY)
    txt(15,278,'Print A4 at 100%. Disable page scaling.',3.5,INK,True)
    txt(15,284,'Check the 50 mm line before testing reach.',3.2,GRAY)
    line(145,280,195,280)
    for x in range(145,196,10):
        line(x,278,x,282)
    txt(170,276,'50 mm',2.75,INK,False,.5,True)


def shell(side):
    # Tangencies of the same circular arcs that form the SolidCraft surround.
    path = [(board_x(side,x),y,r) for x,y,r in outer(side)]
    def unit(dx,dy):
        return dx/hypot(dx,dy),dy/hypot(dx,dy)
    c.new_path()
    for i,(x,y,r) in enumerate(path):
        ax,ay,_ = path[i-1]
        bx,by,_ = path[(i+1)%len(path)]
        u,v = unit(x-ax,y-ay)
        a,b = unit(bx-x,by-y)
        angle = atan2(u*b-v*a,u*a+v*b)
        d = r*tan(abs(angle)/2)
        q = 1 if angle>0 else -1
        cx,cy = x-d*u-q*r*v,y-d*v+q*r*u
        start = atan2(-q*u,q*v)
        arc = c.arc if q>0 else c.arc_negative
        arc(cx,cy,r,start,start+angle)
    c.close_path()
    fill(DECK,INK,.4)


def pointer():
    x,y = TOUCH_XY
    w,d,_ = TOUCH_COVER
    rect(x-w/2,y-d/2,w,d,FAINT,GRAY,TOUCH_RADIUS)
    txt(x,y-.8,'TRACKPAD',3.1,INK,True,.5,True)
    txt(x,y+3.8,'42 × 36 mm field',2.45,GRAY,False,.5,True)
    for n,label in [(52,'LEFT'),(53,'RIGHT'),(54,'MID')]:
        x,y = CLICKS[n]
        circle(x,y,7,GRAY,INK)
        txt(x,y+.8,label,2.3,PAPER,True,.5,True)


def display():
    x,y = LENS_XY
    w,h,_ = LENS
    rect(x-w/2,y-h/2,w,h,INK,None,LENS_RADIUS)
    w,h = LCD_ACTIVE
    rect(x-w/2,y-h/2,w,h,GRAY)
    for dx in (-12,12):
        circle(x+dx,y-2,9,AQUA)
        circle(x+dx+1,y-2,6,INK)
        circle(x+dx-1,y-4,2,PAPER)
    txt(x,y+17,'HS32B01A   /   320 × 240',2.45,PAPER,True,.5,True)


def lens_template():
    """The outside path cuts the clear sheet. The inner path defines the ink mask."""
    w,h,_ = LENS
    a,b = LCD_ACTIVE
    r = LENS_RADIUS
    x,y = (w-a)/2-1,(h-b)/2-1
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">
  <title>INDEX · HS32B01A cover · outside contour and rear ink mask</title>
  <desc>Cut only the outer contour from 1.5 mm clear sheet. Print the black border on the back.</desc>
  <path fill="#101216" fill-rule="evenodd"
        d="M {r},0 H {w-r} a {r},{r} 0 0 1 {r},{r} V {h-r} a {r},{r} 0 0 1 -{r},{r}
           H {r} a {r},{r} 0 0 1 -{r},-{r} V {r} a {r},{r} 0 0 1 {r},-{r} Z
           M {x:g},{y:g} H {w-x:g} V {h-y:g} H {x:g} Z"/>
</svg>
'''
    (ROOT/'case/left/lens.svg').write_text(svg)


def main(side):
    left = side=='left'
    page(1 if left else 2,side.title()+' hand',
         'Cut around the case. Place your fingers on the shaded row and try the orange keys.')
    c.save()
    c.translate(32.5 if left else 38.5,92)
    shell(side)
    if not left:
        pointer()
    for port,x in rear_ports(side):
        name = 'LINK' if port=='Link' else 'USB PD'
        rect(x-6,rear(side)-4,12,1.2,INK)
        txt(x,rear(side)-5,name,2.4,GRAY,True,.5,True)
    c.save()
    c.translate(*rocker_xy(side))
    if left:
        c.rotate(-pi/2)
    rect(-20.5,-10,41,20,INK,None,6)
    rect(-15,-3.8,14,7.6,CLAY,None,.8)
    rect(1,-3.8,14,7.6,PAPER,None,.8)
    circle(-8,0,1.6,INK)
    line(8,-2.2,8,2.2,INK,1.8)
    c.restore()
    if not left:
        txt(80,-6,'INDEX',6,INK,True,.5)
        for x,y in MIC_PORTS:
            circle(x,y,.9,INK)
        circle(92,-7,.88,CLAY)
        txt(80,-1,'59   /   SPLIT',2.4,GRAY,False,.5,True)
        circle(122,-9,18.4,GRAY,INK,.45)
        for j in range(48):
            a = j*pi/24
            line(122+17.6*cos(a),-9+17.6*sin(a),122+18.4*cos(a),-9+18.4*sin(a),INK,.26)
        line(122,-24,122,-19,CLAY,1.3)
    else:
        display()
    for n,x,y,angle in keys(side):
        key(side,x-ORIGIN[0],y-ORIGIN[1],angle,n,CLAY if n>26 else AQUA if 13<=n<=18 else PAPER)
    c.restore()
    if left:
        txt(15,258,'Place both halves at a comfortable distance. Keep your wrists straight while checking thumb reach.',3.1)
    else:
        txt(15,258,'Try swiping the pad with your thumb. Check all three clicks while resting your fingers on the home row.',3.1)
    txt(15,264,'SW1–SW29 follow the PCB references. This template shows horizontal reach only.' if left else
        'SW30 beside Y is the independent push-to-talk key. Check your reach while holding it down.',3.1)
    c.show_page()


if __name__ == '__main__':
    lens_template()
    w,d,_ = TOUCH_COVER
    (ROOT/'case/pointer/cover.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{d}mm" viewBox="0 0 {w} {d}">
  <title>INDEX · thumb trackpad cover · cut 2 mm matte polycarbonate</title>
  <rect width="{w}" height="{d}" rx="{TOUCH_RADIUS}" fill="#cbc9c4"/>
</svg>
''')
    pdf = cairo.PDFSurface(str(ROOT/'docs/fit-guide.pdf'),210*SCALE,297*SCALE)
    pdf.set_metadata(cairo.PDF_METADATA_TITLE,'INDEX  /  Full-scale reach study')
    c = cairo.Context(pdf)
    c.scale(SCALE,SCALE)
    main('left')
    main('right')
    pdf.finish()
