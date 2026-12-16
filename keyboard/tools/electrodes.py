"""Generate the mask-covered diamond lands of the MTCH6102 touch surface.

F.Cu only. The land numbers identify the future matrix connections.
No tracks, bridges, vias, paste, mask openings or internal net ties.
"""
from math import sqrt
from pcb import ROOT
from sexpr import Q, dump

NAME = 'Touch_7x6_P6mm'
PITCH = 6.0
GAP = .3
CLIP = .40                  # land tip to crossing, leaving a bridge corridor
X_CHANNELS = 7
Y_CHANNELS = 6


def land(pin, x, y):
    # Clip alternate half diamonds at the four perimeter lines. Move the
    # anchor inside a clipped land so KiCad's solid anchor stays within it.
    r = PITCH/2 - GAP/sqrt(2)
    a = PITCH/2 - CLIP
    b = r-a
    poly = [(a,b),(b,a),(-b,a),(-a,b),(-a,-b),(-b,-a),(b,-a),(a,-b)]
    if abs(x)==21:
        poly = [(u,v) for u,v in poly if x*u<0]+[(0,-a),(0,a)]
    if abs(y)==18:
        poly = [(u,v) for u,v in poly if y*v<0]+[(-a,0),(a,0)]
    ox = -x/21 if abs(x)==21 else 0
    oy = -y/18 if abs(y)==18 else 0
    from math import atan2
    poly.sort(key=lambda pt: atan2(pt[1]-oy,pt[0]-ox))
    vertices = [['xy',u-ox,v-oy] for u,v in poly]
    return ['pad',Q(str(pin)),'smd','custom',['at',x+ox,y+oy],['size',.6,.6],
            ['layers',Q('F.Cu')],['options',['clearance','outline'],['anchor','circle']],
            ['primitives',['gr_poly',['pts',*vertices],['width',0],['fill','yes']]]]


def make():
    fp = ['footprint',Q(NAME),['version',20260206],['generator',Q('index')],
          ['layer',Q('F.Cu')],['descr',Q('7 X and 6 Y self-capacitance channels. Covered copper only. Bond dielectric directly to mask.')],
          ['property',Q('Reference'),Q('E**'),['at',0,-19.5],['layer',Q('F.Fab')],
           ['effects',['font',['size',1,1],['thickness',.15]]]],
          ['property',Q('Value'),Q(NAME),['at',0,19.5],['layer',Q('F.Fab')],
           ['hide','yes'],['effects',['font',['size',1,1],['thickness',.15]]]],
          ['attr','smd','exclude_from_pos_files','exclude_from_bom']]
    # Column and row centers interleave. The half-diamonds at the edges give
    # the outer channels the same total nominal copper area as inner channels.
    for i in range(X_CHANNELS):
        for y in range(-18,19,6):
            fp.append(land(i+1, 6*i-18, y))
    for j in range(Y_CHANNELS):
        for x in range(-21,22,6):
            fp.append(land(j+X_CHANNELS+1, x, 6*j-15))
    target = ROOT/'Keyboard.pretty'/(NAME+'.kicad_mod')
    target.write_text(dump(fp)+'\n')


if __name__ == '__main__':
    make()
