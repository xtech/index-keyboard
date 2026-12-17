"""Audit all three board outlines, electrical interfaces and mechanical clearances."""

from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import json
import math
import os
import struct
import subprocess
import zipfile

import bom
import jlc
import joined
from geometry import (DIODE, FIXED_LCD, LCD_HEADER, LCD_MOUNTS, LCD_SIZE, MX,
                      LEFT_SPACE_XY, ORIGIN, PITCH, SPACE_XY, TOUCH_BOARD_XY,
                      TOUCH_BOARD_SIZE, deck_shift, keys, key_width, holes,
                      outline, rear, rocker_xy)
from touchpad import outline as touch_outline
from pcb import ROOT, TOOLS, placement_zones, rotate
from sexpr import load, many, one

BASE = ROOT.parent
REPORTS = BASE / 'build' / 'checks'
HALVES = ('left', 'right')
KEY_COUNT = {"left":29, "right":30}


def require(ok, desc):
    if not ok:
        raise ValueError(desc)


def call(*args):
    subprocess.run([TOOLS / 'kicad-cli', *args], env=dict(os.environ, LC_ALL='C.UTF-8'),
                   check=True, stdout=subprocess.DEVNULL)


def read_board(name):
    pcb = load(ROOT / name / (name + '.kicad_pcb'))
    for tag in ('segment','arc','via'):
        require(not many(pcb,tag), f'{name} already contains {tag} copper')
    require(many(pcb,'zone') == placement_zones(name), f'{name} unexpected zones or missing keepout')
    jlc.factory_parts(name, pcb)
    expected = touch_outline() if name == 'touchpad' else outline(name)
    def line(a,b):
        return tuple(sorted(tuple(round(float(i),4) for i in p) for p in (a,b)))
    edges = [line(one(e,'start')[1:],one(e,'end')[1:]) for e in many(pcb,'gr_line')
             if one(e,'layer')[1]=='Edge.Cuts']
    require(sorted(edges)==sorted(line(a,b) for a,b in zip(expected,expected[1:]+expected[:1])),
            name+' edge geometry')
    fps = {next(p[2] for p in many(fp,'property') if p[1]=='Reference'): fp
           for fp in many(pcb, 'footprint')}
    require(len(fps)==len(many(pcb, 'footprint')), f'{name} duplicate reference')
    return fps


def pose(fp):
    xy = list(map(float, one(fp, 'at')[1:]))
    return xy + [0.] * (3-len(xy))


def pads(fp):
    x,y,a = pose(fp)
    result = {}
    for p in many(fp,'pad'):
        if not p[1]:
            continue
        dx,dy = rotate(*pose(p)[:2], a)
        result[p[1]] = (x+dx,y+dy)
    return result


def net(fp, number):
    pad = next(p for p in many(fp,'pad') if p[1] == str(number))
    return one(pad,'net')[-1]


def local(fp):
    return tuple(value-offset for value,offset in zip(pose(fp), ORIGIN))


def bounds(fp, layer="F.CrtYd"):
    """Project the courtyard onto board X and Y, including rotated parts."""
    x,y = local(fp)
    angle = pose(fp)[2]
    points = []
    for g in fp:
        if not isinstance(g,list) or one(g,'layer',['',''])[1]!=layer:
            continue
        end = tuple(map(float,one(g,'end')[1:]))
        if g[0]=='fp_circle':
            center = tuple(map(float,one(g,'center')[1:]))
            radius = math.dist(center,end)
            cx,cy = rotate(*center,angle)
            points.extend([(cx-radius,cy-radius),(cx+radius,cy+radius)])
        else:
            start = tuple(map(float,one(g,'start')[1:]))
            corners = [start,end]
            if g[0]=='fp_rect':
                corners.extend([(start[0],end[1]),(end[0],start[1])])
            points.extend(rotate(*p,angle) for p in corners)
    require(points, fp[1]+' needs a courtyard on '+layer)
    px,py = zip(*points)
    return x+min(px), x+max(px), y+min(py), y+max(py)


def check_rear_clearance(side, board):
    """Keep front courtyards clear of the rocker and service controls accessible."""
    cx,cy = rocker_xy(side)
    # The 35.6 × 13.8 mm tapered flange gets 0.6 mm extra at front and rear.
    rx,ry = (7.5,17.8) if side=='left' else (17.8,7.5)
    for ref,fp in board.items():
        if one(fp,'layer')[1]!='F.Cu':
            continue
        x0,x1,y0,y1 = bounds(fp)
        if ref in ('L1','L2'):
            offset = -8 if ref=='L1' else 8
            center = (cx,cy-offset) if side=='left' else (cx+offset,cy)
            require(math.dist(((x0+x1)/2,(y0+y1)/2),center)<.001,
                    f'{side} {ref} rocker alignment')
            continue
        require(x1<=cx-rx or x0>=cx+rx or y1<=cy-ry or y0>=cy+ry,
                f'{side} {ref} obstructs the rocker frame')
        if ref in ('J2','SW50','SW51'):
            require(y1<=40+deck_shift(side), f'{side} plate covers {ref}')
            if side=='left':
                ox,oy = FIXED_LCD
                w,h = LCD_SIZE
                require(x1<=ox-w/2 or x0>=ox+w/2 or y0>=oy+h/2 or y1<=oy-h/2,
                        ref+' obstructs the TFT')
    require('dnp' in one(board['J2'],'attr'), side+' SWD header must be unpopulated')


def key_distance(point, key, width):
    """Distance from a point to the full rectangular pitch of a rotated key."""
    x,y,a = pose(key)
    dx,dy = rotate(point[0]-x,point[1]-y,-a)
    return math.hypot(max(abs(dx)-width*PITCH/2,0), max(abs(dy)-PITCH/2,0))


def separated(a, b):
    """Check all four separating axes of two rectangles, including a rotated thumb key."""
    x,y,alpha,w,h = a
    u,v,beta,s,t = b
    def extent(width, height, angle):
        c,d = rotate(1,0,angle)
        return (width*abs(c) + height*abs(d))/2
    for theta in (alpha,beta,alpha+90,beta+90):
        spacing = abs(rotate(x-u,y-v,-theta)[0])
        if spacing >= extent(w,h,alpha-theta) + extent(s,t,beta-theta)-.001:
            return True
    return False


def check_keycaps(side, board):
    numbers = range(1,KEY_COUNT[side]+1)
    caps = {n:(*pose(board[f'SW{n}']),key_width(side,n)*PITCH,PITCH) for n in numbers}
    for i,j in combinations(numbers,2):
        require(separated(caps[i], caps[j]), f'{side} SW{i} and SW{j} keycaps overlap')
    for n in numbers:
        for i in range(1,len(holes(side))+1):
            require(key_distance(pose(board[f'H{i}']),board[f'SW{n}'],key_width(side,n)) >= 2.5,
                    f'{side} H{i} touches the SW{n} keycap')
        if side=='right':
            x,y = (a+b for a,b in zip(ORIGIN,TOUCH_BOARD_XY))
            require(separated(caps[n],(x,y,0,*TOUCH_BOARD_SIZE)), f'SW{n} obstructs the trackpad')


def check_socket(switch, ref):
    """HanElectricity CPG151101S11-16, viewed through the PCB from the switch side."""
    lands = many(switch, 'pad')
    bores = {tuple(pose(p)[:2]):float(one(p,'drill')[1]) for p in lands if p[2]=='np_thru_hole'}
    require(len(lands)==7 and bores=={(0,0):4, (-5.08,0):1.7, (5.08,0):1.7,
                                     (2.54,-5.08):3, (-3.81,-2.54):3}, ref+' MX holes')
    pads_by_pin = {p[1]:p for p in lands if p[2]=='smd'}
    # Each 2.55 mm land starts at the edge of the 10.90 mm socket body.
    offset = (10.90 + 2.55 - 6.35)/2
    for pin,x,y in (('1',2.54+offset,-5.08), ('2',-3.81-offset,-2.54)):
        pad = pads_by_pin.get(pin)
        require(pad and math.dist(pose(pad)[:2],(x,y))<.001 and
                list(map(float,one(pad,'size')[1:]))==[2.55,2.5] and
                set(one(pad,'layers')[1:])=={'B.Cu','B.Paste','B.Mask'},
                f'{ref}.{pin} underside socket land')


def check_left_supply(b):
    """Power the left board from J3 alone and retain SWD access through J2."""
    require(not {'J1','U4','C18','R1','R2','R3','R4','R8','R9','F1','D50'}.intersection(b),
            'left board has no USB port or local VBUS supply')
    require(net(b['J3'],5)==net(b['D51'],2)=='/LINK_5V'
            and net(b['D51'],1)==net(b['U6'],1)=='+5V', 'left split feed through D51')
    require(net(b['J2'],1)==net(b['U1'],33)=='/SWCLK' and net(b['J2'],2)=='GND'
            and net(b['J2'],3)==net(b['U1'],34)=='/SWDIO', 'left J2 programming pads')
    require(all(net(b['U1'],pin).startswith('unconnected-') for pin in (54,66,67)),
            'left GP43, USB_DM and USB_DP must stay open')
    require(net(b['U1'],68)==net(b['C12'],1)=='+3V22' and net(b['C12'],2)=='GND',
            'left USB_OTP_VDD remains powered and bypassed')
    for ref,value in (('U3','TLV75801PDRVR'),('R27','7.87k 0.1%'),('R28','1.62k 0.1%')):
        require(any(p[1:3]==['Value',value] for p in many(b[ref],'property')),
                f'{ref} left regulator needs {value}')
    reg = b['U3']
    require(net(reg,6)==net(reg,4)==net(b['C16'],1)=='+5V', 'left U3 input and enable')
    require(net(reg,3)==net(reg,7)==net(b['R28'],2)==net(b['C17'],2)=='GND',
            'left U3 exposed pad, ground and divider return')
    require(net(reg,5).startswith('unconnected-'), 'left U3.5 must stay open')
    require(net(reg,2)==net(b['R27'],2)==net(b['R28'],1), 'left U3 feedback divider')
    for ref,pin in (('U3',1),('R27',1),('C17',1),('U2',8),('U5',5),('U6',8)):
        require(net(b[ref],pin)=='+3V22', f'{ref}.{pin} left logic rail')


def check_core_supply(side, b):
    """Check the internal buck against RP2350 Figures 25 and 26."""
    logic = '+3V22' if side=='left' else '+3V3'
    chip, coil = b['U1'], b['L3']
    require('U18' not in b and net(chip,62)==net(chip,81)=='GND', side+' buck and PGND')
    for pin in (5,15,24,29,41,50,59,60,64,68,69,76):
        require(net(chip,pin)==logic, f'{side} U1.{pin} supply')
    for rail,expected in (
            ('/VREG_LX', 'U1.63 L3.2'),
            ('/VREG_AVDD', 'U1.61 R35.2 C40.1'),
            ('+1V1', 'U1.10 U1.32 U1.51 U1.65 L3.1 C29.1 C9.1 C10.1 C11.1')):
        pins = {f'{ref}.{p[1]}' for ref,fp in b.items() for p in many(fp,'pad')
                if one(p,'net',['',''])[-1]==rail}
        require(pins==set(expected.split()), f'{side} {rail} connections: {sorted(pins)}')
    require(net(b['R35'],1)==logic and
            any(p[1:3]==['Value','33'] for p in many(b['R35'],'property')),
            side+' VREG_AVDD needs a 33 ohm filter')
    require(any(p[1:3]==['JLC','C42411119'] for p in many(coil,'property'))
            and any(one(dot,'layer')[1]=='F.SilkS' and float(one(dot,'center')[1])<0
                    for dot in many(coil,'fp_circle')), side+' L3 Abracon part and dot on pad 1')
    for ref,pin,value,rail in (
            ('C28',64,'4.7u',logic), ('C29',65,'4.7u','+1V1'), ('C40',61,'4.7u','/VREG_AVDD'),
            ('C9',10,'100n','+1V1'), ('C10',32,'4.7u','+1V1'), ('C11',51,'100n','+1V1')):
        cap = b[ref]
        require(net(cap,1)==net(chip,pin)==rail and net(cap,2)=='GND'
                and any(p[1:3]==['Value',value] for p in many(cap,'property')),
                f'{side} {ref} bypass on {rail}')
        require(math.dist(pads(cap)['1'],pads(chip)[str(pin)])<2.5,
                f'{side} {ref} bypass placement')
    lx, pin_y = pads(chip)['63']
    require(pads(coil)['1'][0] < lx < pads(coil)['2'][0] and
            math.dist(pads(coil)['1'],pads(b['C29'])['1']) < 1.8,
            side+' L3 dot must face C29 output')
    require(pose(coil)[1] < pose(b['C29'])[1] < pose(b['C28'])[1] < pin_y,
            side+' expected L3, COUT, CIN, U1 in order')
    require(math.dist(pads(b['R35'])['2'],pads(b['C40'])['1'])<1.1,
            side+' AVDD filter placement')
    for ref in ('C28','C29'):
        # Reserve a 0.20 mm trace and 0.20 mm clearance on each side.
        cap = b[ref]
        for pad in many(cap,'pad'):
            x = pads(cap)[pad[1]][0]
            margin = (x-lx) * (-1 if pad[1]=='1' else 1) - float(one(pad,'size')[1])/2
            require(margin >= .30, f'{side} {ref} blocks the LX path')


def check_efuse(b):
    """Keep the original TPS259631 divider taps and current limit with Basic values."""
    for ref, value in {'R18':'30k', 'R22':'2.4k', 'R19':'3.3k', 'R33':'820',
                       'R20':'10k', 'R21':'1k', 'R34':'10k'}.items():
        require(any(p[1:3]==['Value',value] for p in many(b[ref],'property')),
                f'{ref} must be {value} in the eFuse network')
    u = b['U17']
    require(net(u,4)==net(b['R18'],1)==net(b['C25'],1)=='VBUS', 'eFuse supply')
    require(net(b['R18'],2)==net(b['R22'],1) and net(u,3)==net(b['R22'],2)==net(b['R19'],1),
            'eFuse 32.4k to EN/UVLO')
    require(net(b['R19'],2)==net(b['R33'],1) and net(u,8)==net(b['R33'],2)==net(b['R20'],1),
            'eFuse 4.12k to OVLO')
    require(net(u,7)==net(b['R21'],1)==net(b['R34'],1)
            and net(b['R20'],2)==net(b['R21'],2)==net(b['R34'],2)=='GND',
            'eFuse divider return and parallel 909.1 ohm current limit')
    require(len({net(u,3), net(u,8), net(u,7), net(b['R18'],2), net(b['R19'],2),
                 'VBUS', 'GND'}) == 7, 'shorted eFuse settings')


def check_display(b):
    """Audit the HS32B01A's CN2 SPI pinout independently of the sheet generator."""
    header = b['J7']
    require(header[1]=='Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical'
            and one(header,'layer')[1]=='F.Cu'
            and any(p[1:3]==['Value','PZ254V-11-10P'] for p in many(header,'property')),
            'left HS32B01A display header')
    cx,cy = FIXED_LCD
    require(math.dist(LCD_HEADER, (cx-42.7,cy))<.001, 'CN2 along left module edge')
    for pin,pos in pads(header).items():
        expected = (ORIGIN[0]+LCD_HEADER[0], ORIGIN[1]+cy+(int(pin)-5.5)*2.54)
        require(math.dist(pos,expected)<.001, f'J7.{pin} CN2 position')
    require({(round(x-cx,2),round(y-cy,2)) for x,y in LCD_MOUNTS.values()} ==
            {(x,y) for x in (-41.7,41.7) for y in (-25,25)}, 'HS32B01A hole pattern')
    for n,center in LCD_MOUNTS.items():
        hole = b[f'H{n}']
        pad = one(hole,'pad')
        require(pad[2]=='np_thru_hole' and float(one(pad,'drill')[1])==2.2
                and math.dist(local(hole),center)<.001, f'H{n} TFT support')
    # GP16–22 use the matching QFN-80 pin numbers. Reset crosses R25.
    for pin,gp,signal in ((3,18,'SCK'), (4,19,'MOSI'), (6,20,'DC'),
                          (7,17,'CS_N'), (8,21,'BLK')):
        require(net(header,pin)==net(b['U1'],gp)=='/LCD_'+signal, f'J7.{pin} {signal}')
    require(net(b['U1'],16)==net(b['R25'],1)=='/LCD_RST_N'
            and net(b['R25'],2)==net(header,5), 'J7.5 reset')
    require(all(net(header,p).startswith('unconnected-') for p in (9,10)), 'font IC unused')
    require(net(b['R23'],2)==net(header,7), 'LCD chip select pull-up')
    require(net(b['U1'],22)==net(b['U12'],3)==net(b['R24'],1)=='/LCD_EN', 'LCD enable')
    for ref,value in (('U12','TPS22917DBV'),('C43','1n / 16V'),('R24','2.2k')):
        require(any(p[1:3]==['Value',value] for p in many(b[ref],'property')),
                f'{ref} LCD power control needs {value}')
    for rail,terminals in (
            ('+3V22', (('U12',1),('C42',1),('C43',1))),
            ('/Landscape TFT/LCD_VCC', (('U12',6),('C41',1),('J7',2),('R23',1),('R26',2))),
            ('GND', (('U12',2),('C41',2),('C42',2),('J7',1),('R24',2)))):
        for ref,pin in terminals:
            require(net(b[ref],pin)==rail, f'{ref}.{pin} expected {rail}')
    require(net(b['U12'],4)==net(b['C43'],2) and net(b['U12'],5)==net(b['R26'],1),
            'U12 controlled ramp and output discharge')
    require(math.dist(pads(b['C41'])['1'],pads(header)['2'])<3, 'J7 bypass placement')


def check_voice(b):
    """Check the complete pin set on every path crossing the physical PTT gate."""
    from collections import defaultdict
    pins = defaultdict(set)
    for ref, footprint in b.items():
        for pad in many(footprint, 'pad'):
            if n := one(pad, 'net'):
                pins[n[-1]].add(f'{ref}.{pad[1]}')

    def only(name, members):
        actual = pins[name]
        expected = set(members.split())
        require(actual == expected, f'{name} missing {expected-actual}, extra {actual-expected}')

    def value(ref, expected):
        require(any(p[1:3]==['Value',expected] for p in many(b[ref],'property')),
                f'{ref} must be {expected}')

    def near(ref, pin, other, limit):
        require(math.dist(pads(b[ref])[str(pin)],pads(b[other])['1'])<=limit,
                f'{other} too far from {ref}.{pin}')

    # No spare pins, test headers or GPIOs on the switch, enables or raw audio.
    page = '/Voice and PTT/'
    only(page+'TALK_SW_N', 'SW30.1 R61.2 U19.1 U19.3')
    only(page+'MIC_OE_N', 'U19.6 R62.2 U20.1 U21.1')
    only(net(b['U19'],4), 'U19.4 R63.1')
    only('/PTT_N', 'R63.2 U1.44')
    only('/PDM_CLK', 'U1.43 R60.1')
    only(page+'MIC_CLK', 'R60.2 MIC1.4 MIC2.4')
    near('U1',43,'R60',3)
    value('U19','SN74LVC2G17')
    value('U22','SN74LVC2G17')
    require(net(b['U22'],2)=='GND' and net(b['U22'],5)=='+3V3','PDM receiver supply')
    require(net(b['SW30'],2)==net(b['U19'],2)=='GND', 'PTT ground')
    require(net(b['R61'],1)==net(b['R62'],1)==net(b['U19'],5)=='+3V3',
            'default to disconnected microphones')
    for n,v in enumerate(('27','10k','10k','1k','100k','100k','4.7k','4.7k'),60):
        value(f'R{n}', v)
    for n in range(60,68):
        ref = f'C{n}'
        value(ref,'10u' if n in (61,63) else '100n')
        require(net(b[ref],1)=='+3V3' and net(b[ref],2)=='GND',f'{ref} voice bypass')
    near('U19',5,'C66',2.5)
    near('U22',5,'C67',2.5)
    for i, (lane, pin) in enumerate((('A',40),('B',42))):
        mic, gate = f'MIC{i+1}', f'U{20+i}'
        value(mic, 'MSM261DGT003')
        value(gate,'SN74LVC1G125')
        only(page+'RAW_'+lane, f'{mic}.3 U22.{1+2*i} R{64+i}.1')
        only(net(b[gate],2), f'U22.{6-2*i} {gate}.2')
        only('/PDM_'+lane, f'{gate}.4 R{66+i}.1 U1.{pin}')
        require(net(b[mic],1)==net(b[gate],5)=='+3V3',f'{mic} must have continuous power')
        require(net(b[mic],2)==net(b[mic],5)==net(b[mic],6)==net(b[gate],3)==net(b[f'R{64+i}'],2)
                ==net(b[f'R{66+i}'],2)=='GND', f'{mic} LR, ground and pulldowns')
        near(mic,1,f'C{60+i*2}',2.5)
        near(mic,1,f'C{61+i*2}',3.5)
        near(gate,5,f'C{64+i}',2.5)
        # DS-042 p.9 shows the bottom view. Mirror it, then turn the port right.
        lands = many(b[mic],'pad')
        require(len(lands)==6 and all(p[2]=='smd' for p in lands),f'{mic} LGA lands')
        for n in range(1,7):
            pad = next(p for p in lands if p[1]==str(n))
            x = -2 + .743 + .64/2 + .94*min(n-1,6-n)
            y = (.60+.57)/2 if n <= 3 else -(.60+.57)/2
            require(math.dist(pose(pad)[:2],(x,y)) < .001 and
                    list(map(float,one(pad,'size')[1:]))==[.64,.57], f'{mic}.{n} contact')


def verify_interface(boards):
    from verify_touch import check_touchpad
    check_touchpad(boards['touchpad'],boards['right'])
    check_left_supply(boards['left'])
    check_display(boards['left'])
    check_efuse(boards['right'])
    check_voice(boards['right'])
    for side in HALVES:
        b = boards[side]
        left = side=='left'
        check_core_supply(side,b)
        numbers = range(1,KEY_COUNT[side]+1)
        matrix = range(1,30)
        require(len(keys(side))==KEY_COUNT[side], side+' MX key count')
        require({r for r,fp in b.items() if fp[1]==MX}=={f'SW{n}' for n in numbers},
                side+' MX switch population')
        require({r for r,fp in b.items() if fp[1]==DIODE}=={f'D{n}' for n in matrix},
                side+' key diode population')
        if not left:
            x,y = local(b['SW12'])
            require(math.dist(local(b['SW30']),(x-PITCH,y))<.001 and
                    pose(b['SW30'])[2]==0 and key_width(side,30)==1,
                    'PTT must be one pitch left of Y')
        require(local(b['SW29'])==(LEFT_SPACE_XY if left else SPACE_XY) and
                pose(b['SW29'])[2]==(-12 if left else 12) and key_width(side,29)==1.75,
                side+' 1.75u thumb key')
        # In both hands the four six-key rows shift right by 0, ¼, ½ and 1 key.
        for n in range(1,25):
            row,col = divmod(n-1,6)
            x = (14 if left else 130) + PITCH*((col if left else -col)+(0,.25,.5,1)[row])
            y = (47 if left else 27) + row*PITCH
            # A wide row key grows outward, keeping its inner edge on the stagger.
            x -= PITCH*(key_width(side,n)-1)/2 * (1 if left else -1)
            require(math.dist(local(b[f'SW{n}']),(x,y))<.001, f'{side} SW{n} row stagger')
        check_keycaps(side,b)
        check_rear_clearance(side,b)
        unused = (79,80,40,42) if left else (19,45,46,47,48)
        require(all(net(b['U1'],i).startswith('unconnected-') for i in unused), side+' free inputs')
        connectors = {'J2','J3','J7'} if left else {'J1','J2','J3','J6','J8'}
        require({r for r in b if r.startswith('J')}==connectors, side+' connectors')
        if not left:
            require(math.dist(local(b['J1']),(72,rear(side)+4.3))<.001, 'right J1 cutout')
        for ref, pos in [('J2',(14.46,24) if left else (77.46,10.5)),
                         ('J3',(46 if left else 94,rear(side)+3.45)),
                         ('SW50',(27,12) if left else (44,9.5)),
                         ('SW51',(27,-8) if left else (30,9.5))]:
            require(math.dist(local(b[ref]),pos)<.001, f'{side} {ref} cutout')
        for ref, positions in [('H', holes(side)), ('SW', [k[1:3] for k in keys(side)])]:
            for i, pos in enumerate(positions,1):
                require(math.dist(pose(b[ref+str(i)])[:2],pos)<.001, f'{side} {ref}{i} position')
        for n, x, y, angle in keys(side):
            delta = pose(b[f'SW{n}'])[2] - angle
            require(abs(math.remainder(delta, 360)) < .001, f'{side} SW{n} angle')
        for n in numbers:
            check_socket(b[f'SW{n}'], f'{side} SW{n}')
        for n in matrix:
            switch, diode = b[f'SW{n}'], b[f'D{n}']
            row,col = divmod(n-1,6)
            require(net(switch,1)==f'/Keys/COL{col}' and net(diode,1)==f'/Keys/ROW{row}'
                    and net(switch,2)==net(diode,2), f'{side} switch {n} scan path')
        require(len({net(b[f'SW{i}'],2) for i in matrix})==len(matrix), side+' switch isolation')
        link = ('GND','/Split link/RIGHT_TX','/Split link/LEFT_TX','GND','/LINK_5V')
        for i, value in enumerate(link,1):
            require(net(b['J3'],i)==value, f'{side} J3.{i} expected {value}')
        require(net(b['R14'],1)==net(b['U1'],77)=='/UART_TX', f'{side} UART TX pin')
        require(net(b['R15'],1)==net(b['U1'],78)=='/UART_RX', f'{side} UART RX pin')
        require(net(b['R14'],2)==net(b['U5'],3 if left else 1), f'{side} UART TX')
        require(net(b['R15'],2)==net(b['U5'],1 if left else 3), f'{side} UART RX')
        require(net(b['L1'],2)==net(b['L2'],2) and net(b['L1'],1)!=net(b['L2'],1),
                f'{side} opposing coils')
        if not left:
            require(net(b['U17'],5)==net(b['J3'],5)==net(b['D50'],2), 'right protected split feed')
            require(net(b['U9'],4)==net(b['U1'],28)=='/KNOB_MOSI', 'encoder diagnostics')
            require(net(b['U8'],14)==net(b['R30'],1) and net(b['R30'],2)=='GND', 'standby pull-down')
            require(not {'U12','R23','R24','R25','R26','C41','C42','C43'}.intersection(b),
                    'display power and control belong on the left half')
        else:
            require(not {'U8','U9','J8','SW52','SW53','SW54'}.intersection(b),
                    'dial and trackpad belong on the right half')


def check_kicad(name, exports):
    design = ROOT / name / name
    sch = design.with_suffix('.kicad_sch')
    pcb = design.with_suffix('.kicad_pcb')
    erc = REPORTS / (name+'-erc.json')
    drc = REPORTS / (name+'-drc.json')
    call('sch','erc','--format','json','-o',erc,sch)
    call('pcb','drc','--format','json','--schematic-parity','-o',drc,pcb)
    e,d = json.loads(erc.read_text()),json.loads(drc.read_text())
    violations = sum(len(sheet['violations']) for sheet in e['sheets'])
    require(violations==0, f'See {erc}')
    require(not d['violations'] and not d['schematic_parity'], f'See {drc}')
    require(len(d['unconnected_items'])>0, name+' unexpectedly has no open nets')
    if exports:
        for folder in ['schematics','bom']:
            (BASE/'docs'/folder).mkdir(exist_ok=True,parents=True)
        # KiCad's popup scripts turn hierarchical net names into local file URLs.
        call('sch','export','pdf','--exclude-pdf-property-popups',
             '-o',BASE/'docs/schematics'/(name+'.pdf'),sch)
    call('sch','export','bom','--group-by','Value,Footprint,JLC,MPN','--exclude-dnp',
         '--fields','Reference,Value,Footprint,QUANTITY,JLC,MPN','--labels',bom.COLUMNS,
         '--ref-range-delimiter','','-o',REPORTS/(name+'.csv'),sch)
    return (len(e['sheets']), len(d['unconnected_items']))


def closed(path):
    require(path.with_suffix('.sc').is_file(), f'Missing SolidCraft source for {path}')
    with zipfile.ZipFile(path.with_suffix('.sc')) as archive:
        require(archive.testzip() is None, f'Damaged archive for {path}')
    data = path.read_bytes()
    n, = struct.unpack_from('<I',data,80)
    require(n and len(data)==84+50*n, f'Invalid binary STL {path}')
    edges = Counter()
    for i in range(n):
        face = [struct.unpack_from('<3f',data,96+i*50+j*12) for j in range(3)]
        require(len(set(face))==3, f'Collapsed triangle in {path}')
        for a,b in zip(face,face[1:]+face[:1]):
            edges[a,b] += 1
    require(all(v==1 and edges[b,a]==1 for (a,b),v in edges.items()),f'Open mesh {path}')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--export',action='store_true',help='Also update PDF schematics and BOMs')
    mode.add_argument('--no-kicad',action='store_true',
                      help='Check PCB files, committed BOMs and meshes without running KiCad')
    parser.add_argument('--refresh-stock',action='store_true',help='Check JLCPCB online and save build/checks/stock.csv')
    parser.add_argument('--sets',type=int,help='Check stock for N keyboards using --refresh-stock or a local report')
    args = parser.parse_args()
    names = HALVES+('touchpad',)
    boards = {n:read_board(n) for n in names}
    verify_interface(boards)
    joined.verify()
    print('Outlines, 58 matrix keys, PTT gate, PDM pair, TFT, split link, rockers, dial, trackpad and three clicks verified.')
    if not args.no_kicad or args.refresh_stock:
        REPORTS.mkdir(exist_ok=True,parents=True)
    if args.no_kicad:
        print('Using committed BOMs. Skipping KiCad ERC, DRC and schematic parity checks.')
    else:
        with ThreadPoolExecutor(max_workers=3) as pool:
            tasks = {n:pool.submit(check_kicad,n,args.export) for n in names}
            for name, result in tasks.items():
                sheets, unconnected = result.result()
                unit = 'sheet' if sheets==1 else 'sheets'
                print(f'{name:<10} {sheets} {unit}, {len(boards[name]):3} placements, ERC 0, '
                      f'DRC 0, parity 0, {unconnected:3} unrouted connections',flush=True)
    bom.verify(boards,REPORTS,args.export,args.refresh_stock,args.sets,from_csv=args.no_kicad)
    meshes = [p for p in (BASE/'case').rglob('*.stl') if 'assembly' not in p.parts]
    require(len(meshes)==19,'Unexpected number of print masters')
    for mesh in meshes:
        closed(mesh)
    print(f'{len(meshes)} SolidCraft archives and closed STL meshes verified.')
