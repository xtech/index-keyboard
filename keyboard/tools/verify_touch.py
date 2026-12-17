"""Verify the assembled touchpad board against the MTCH6102 channel plan and UQFN pinout."""

from itertools import product
from math import dist, hypot, sqrt

from geometry import (CLICKS, ORIGIN, PITCH, TOUCH_BOARD_SIZE, TOUCH_BOARD_XY, TOUCH_HEADER,
                      TOUCH_MOUNTS, TOUCH_XY, TOUCH_SIZE, key_width)
from sexpr import many, one


def value(fp):
    return next(v[2] for v in many(fp, 'property') if v[1] == 'Value')


def clearance(point, box):
    x,y = point
    left,right,top,bottom = box
    return hypot(max(left-x,x-right,0), max(top-y,y-bottom,0))


def check_controls(b):
    from check import KEY_COUNT, key_distance, local, net, pose, require
    cx,cy = TOUCH_BOARD_XY
    w,h = TOUCH_BOARD_SIZE
    for i,(pin,line) in enumerate(((20,'/LEFT_N'),(79,'/RIGHT_N'),(80,'/MIDDLE_N'))):
        n = 52+i
        sw,r,c = b[f'SW{n}'],b[f'R{53+i}'],b[f'C{55+i}']
        ref = 24 if n==54 else 18  # N or H
        x,y = local(b[f'SW{ref}'])
        offset = 2 if n==53 else 1
        require(dist(local(sw),(x-PITCH*offset,y))<.001, f'SW{n} relative to SW{ref}')
        require(sw[1]=='Keyboard:SW_EVQP2P02W' and
                value(sw)=='EVQP2P02W' and one(sw,'layer')[1]=='F.Cu' and
                dist(local(sw),CLICKS[n])<.001 and pose(sw)[2]==0, f'SW{n} click plunger')
        # Panasonic drawing 4, rotated clockwise. The tab is separate from the contacts.
        lands = {(x,-.85): ('1',line) for x in (-2.575,2.575)}
        lands.update({(x,.85): ('2','GND') for x in (-2.575,2.575)})
        lands[0,-2.025] = ('2','GND')
        require(len(many(sw,'pad'))==5 and
                {tuple(pose(p)[:2]): (p[1],one(p,'net')[-1]) for p in many(sw,'pad')}==lands,
                f'SW{n} contact pairs and grounded shield tab')
        require(net(b['U1'],pin)==net(sw,1)==net(r,2)==net(c,1)==line and
                net(sw,2)==net(c,2)=='GND' and net(r,1)=='+3V3' and
                value(r)=='10k' and value(c)=='10n', f'SW{n} active-low input')
        for m in range(1,KEY_COUNT['right']+1):
            require(key_distance(pose(sw),b[f'SW{m}'],key_width('right',m))>=7,
                    f'SW{m} obstructs the SW{n} cap')
        require(clearance(local(sw),(cx-w/2,cx+w/2,cy-h/2,cy+h/2))>=7,
                f'SW{n} obstructs the trackpad')
        for other in range(52,n):
            require(dist(local(sw),local(b[f'SW{other}']))>=14, f'SW{other} and SW{n} caps')


def check_stack(host, upper):
    from check import bounds, local, net, pads, require
    lower,top = host['J8'],upper['J1']
    require(value(lower)=='PZ254V-21-05-A60-1500' and 'exclude_from_bom' in one(top,'attr'),
            'one soldered 5-way strip')
    for pin,line in enumerate(('GND','+3V3','/PAD_SDA','/PAD_SCL','/PAD_RDY_N'),1):
        target = (ORIGIN[0]+TOUCH_HEADER[0]+2.54*(pin-3),ORIGIN[1]+TOUCH_HEADER[1])
        for row in (lower,top):
            require(row[1]=='Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical' and
                    dist(pads(row)[str(pin)],target)<.001 and net(row,pin)==line,
                    f'J8 to J1 shared pad {pin} {line}')
    x,y = TOUCH_XY
    w,h = TOUCH_SIZE
    require((w,h)==(42,36) and TOUCH_BOARD_SIZE==(54,50), 'trackpad dimensions')
    field = (x-w/2,x+w/2,y-h/2,y+h/2)
    cx,cy = TOUCH_BOARD_XY
    width,height = TOUCH_BOARD_SIZE
    for index,board in enumerate((host,upper)):
        for n,pos in TOUCH_MOUNTS.items():
            ref = f'H{n-12*index}'
            hole = one(board[ref],'pad')
            require(hole[2]=='np_thru_hole' and float(one(hole,'drill')[1])==2.2
                    and dist(local(board[ref]),pos)<.001, f'{ref} trackpad mount')
            require(clearance(pos,field)>=2.5, ref+' intersects electrode field')
        for ref,fp in board.items():
            if ref.startswith('H') or ref=='E1':
                continue
            layer = one(fp,'layer')[1]
            box = bounds(fp,layer[0]+'.CrtYd')
            require(all(clearance(pos,box)>=2.5 for pos in TOUCH_MOUNTS.values()),
                    ref+' obstructs a trackpad spacer')
            if index:
                require(box[3]<field[2], ref+' intrudes into electrode field')
                if ref != 'J1':  # J1 only takes the tails of the hand-fitted J8 strip.
                    x0,x1,y0,y1 = box
                    require(min(x0-(cx-width/2), cx+width/2-x1,
                                y0-(cy-height/2), cy+height/2-y1) >= 2.5,
                            ref+' violates the assembly edge clearance')


def check_touchpad(b, host):
    from check import net, pads, pose, require
    check_controls(host)
    check_stack(host,b)

    def placement(ref, x, y, angle, layer='B.Cu'):
        require(one(b[ref], 'layer')[1] == layer and
                dist(pose(b[ref]), (x + ORIGIN[0], y + ORIGIN[1], angle)) < .001,
                f'touchpad {ref} placement')

    u, e = b['U1'], b['E1']
    x,y = TOUCH_BOARD_XY[0]-9,TOUCH_BOARD_XY[1]-19.8
    placement('E1', *TOUCH_XY, 0, 'F.Cu')
    placement('U1', x, y, 0)
    require('exclude_from_bom' in one(e,'attr'), 'E1 is printed copper')
    require(value(u)=='MTCH6102-I/MV' and
            u[1]=='Package_DFN_QFN:UQFN-28-1EP_4x4mm_P0.4mm_EP2.35x2.35mm',
            'touchpad MTCH6102 UQFN controller')

    # DS40001750A table 3-1. The first seven contiguous RX pins are the
    # X columns, followed by six rows. Pins 4 and 10 (RX13/14) stay open.
    channels = [f'/RX{n}' for n in range(13)]
    for channel, pin in zip(channels, (13,14,15,18,19,20,21,22,23,27,28,1,2)):
        require(net(u,pin)==channel, f'touchpad U1 pad {pin} must sense {channel}')
    for pin in (3,4,6,7,9,10,24,25):
        require(net(u,pin).startswith('unconnected-'), f'touchpad U1.{pin} must be open')
    require(net(u,17)=='+3V3' and net(u,5)==net(u,16)==net(u,29)=='GND',
            'touchpad U1 VDD, VSS pins and exposed pad')
    for ref,capacitance in (('C1','100n'),('C2','10u')):
        require(value(b[ref])==capacitance and net(b[ref],1)=='+3V3' and net(b[ref],2)=='GND'
                and one(b[ref],'layer')[1]=='B.Cu', f'touchpad {ref} bypass')
    for n,pin in (('1','17'),('2','16')):
        require(dist(pads(u)[pin],pads(b['C1'])[n])<1.6, f'C1.{n} next to U1.{pin}')
    for ref,line,pin,gp,resistance in (
            ('R1','/PAD_SCL',11,17,'1.8k'),('R2','/PAD_SDA',12,16,'1.8k'),
            ('R3','/PAD_RDY_N',8,18,'4.7k'),('R4','/RESET_N',26,None,'20k')):
        require(net(u,pin)==net(b[ref],2)==line and net(b[ref],1)=='+3V3' and
                value(b[ref])==resistance and one(b[ref],'layer')[1]=='B.Cu',
                f'touchpad {line} and pull-up')
        if gp:
            require(net(host['U1'],gp)==line,f'right U1 GP{gp} trackpad interface')

    def size(pad):
        return tuple(map(float, one(pad, 'size')[1:]))

    # Check every island, including the half diamonds. The anchor moves 1 mm
    # inward on the perimeter but the outermost copper must still span 42 × 36.
    expected = {(n+1, 6*n-18, y) for n in range(7) for y in range(-18, 19, 6)}
    expected.update((n+8, x, 6*n-15) for n in range(6) for x in range(-21, 22, 6))
    for p in many(e, 'pad'):
        n = int(p[1])
        ax, ay, angle = pose(p)
        x = ax*21/20 if abs(ax) == 20 else ax
        y = ay*18/17 if abs(ay) == 17 else ay
        require((n, x, y) in expected, f'E1 pin {n} misplaced or duplicate land at {(x,y)}')
        expected.remove((n, x, y))
        require(one(p, 'net')[1] == channels[n-1] and one(p, 'layers')[1:] == ['F.Cu']
                and p[2:4] == ['smd', 'custom'] and angle == 0 and size(p) == (.6, .6),
                f'E1 pin {n} net or covered copper')
        primitives = one(p, 'primitives')
        poly = one(primitives, 'gr_poly')
        require(len(primitives) == 2 and one(poly, 'fill')[1] == 'yes' and
                float(one(poly, 'width')[1]) == 0, f'E1 pin {n} solid polygon')
        # A 0.30 mm normal gap on the diagonal, with tips clipped 0.40 mm.
        a = 2.6
        d = round(3-.3/sqrt(2)-a, 6)
        wanted = {(i*u, j*v) for i,j in product((-1,1), repeat=2) for u,v in ((a,d), (d,a))}
        if abs(x) == 21:
            wanted = {(u,v) for u,v in wanted if u*x < 0} | {(0,-a), (0,a)}
        if abs(y) == 18:
            wanted = {(u,v) for u,v in wanted if v*y < 0} | {(-a,0), (a,0)}
        corners = [(round(ax-x+float(u), 6), round(ay-y+float(v), 6))
                   for _,u,v in many(one(poly, 'pts'), 'xy')]
        require(sorted(corners) == sorted(wanted), f'E1 diamond at {(x,y)}')
    require(not expected, f'E1 missing {len(expected)} lands')
