"""Combine the three INDEX boards, with one top assembly and a common saw line."""

import math

from geometry import ORIGIN, TOUCH_BOARD_SIZE, TOUCH_BOARD_XY, outline
from jlc import check_stack
from pcb import ROOT, flip_layers, mirror, uid
from sexpr import Q, dump, load, many, one, parse
from touchpad import outline as touch_outline


BOARD = ROOT/'joined/joined.kicad_pcb'
SIDES = ('left', 'right', 'touchpad')
# Right rotates clockwise, west of left. Flip the touchpad around a horizontal
# axis into the pocket above right, leaving a 2 mm open gap for the router.
KERF = 1.0
MARGIN = 50  # offset on the KiCad A3 drawing sheet
REAR = MARGIN + 174
OUTER = REAR + KERF
CENTRE = REAR + KERF/2
START, END = MARGIN + 49.5, MARGIN + 167.5
TOUCH_END = MARGIN + 45.5 - 2
TOUCH_START = MARGIN + 7.5
RECESS_TOP, RECESS_BOTTOM = MARGIN+86, MARGIN+147
GUIDES = ((TOUCH_START+.5, TOUCH_END-.5), (START+.5, RECESS_TOP-.5),
          (141,158), (RECESS_BOTTOM+.5, END-.5))
ANGLE = {'left': 0, 'right': -90, 'touchpad': 0}


def place(side, x, y):
    x, y = float(x)-ORIGIN[0], float(y)-ORIGIN[1]
    if side == 'left':
        return OUTER+x, MARGIN+31.5+y
    if side == 'right':
        return REAR-30-y, MARGIN+27.5+x
    if side == 'touchpad':
        w, h = TOUCH_BOARD_SIZE
        return REAR+x-TOUCH_BOARD_XY[0]-w/2, TOUCH_END-y+TOUCH_BOARD_XY[1]-h/2
    raise ValueError(f'Unknown source {side}')


def reference(side, ref):
    return side[0].upper() + ref


def move(item, side):
    # Footprint elements use local XY but absolute pad and text angles. Turn
    # every element over, including custom electrode polygons and silk text.
    at = one(item, 'at')
    xy = place(side, *at[1:3])
    flip = side == 'touchpad'
    if flip:
        if item[0] == 'gr_text':
            mirror(item)
        else:
            flip_layers(item)
    at[1:3] = xy
    for child in [item] + [e for e in item[1:] if isinstance(e, list)]:
        if flip and child is not item and (child[0] in ('pad','property') or child[0].startswith('fp_')):
            mirror(child)
        if pos := one(child, 'at'):
            angle = float(pos[3]) if len(pos)>3 else 0
            pos[3:] = [((-angle if flip else angle) + ANGLE[side]) % 360]


def isolate(item, side):
    net = one(item, 'net')
    if net and net[1]:
        net[1] = Q(side+'/'+net[1].lstrip('/'))


def transform_footprint(item, side):
    move(item, side)
    # Do not link the assembly copy back to any source schematic.
    item[2:] = [e for e in item[2:] if e[0] not in ('path','sheetfile','sheetname')]
    field = next(p for p in many(item,'property') if p[1]=='Reference')
    # Preserve the width of existing labels after adding the side prefix.
    size = one(one(one(field,'effects'),'font'),'size')
    size[2] = float(size[2])*len(field[2])/(len(field[2])+1)
    field[2] = Q(reference(side, field[2]))
    if field[2]=='RR2':
        one(field,'at')[2] = 1.78  # clear the QSPI pull-up
    for pad in many(item,'pad'):
        isolate(pad, side)


def transform_board_item(item, side):
    """Move board-space coordinates. Never silently omit unsupported copper."""
    kind = item[0]
    if kind == 'footprint':
        transform_footprint(item, side)
    elif kind == 'gr_text':
        move(item, side)
    elif kind == 'zone':
        # Carry existing fills along with their outlines. Refilling in this
        # layout could pour past a finished edge where there is now a joint.
        fills = many(item,'filled_polygon')
        if not one(item,'keepout') and not fills:
            raise ValueError(f'{side}: refill copper zones before merging')
        for polygon in many(item,'polygon') + fills:
            for pt in one(polygon,'pts')[1:]:
                if pt[0] != 'xy':
                    raise ValueError(f'{side}: unsupported zone vertex {pt[0]}')
                pt[1:] = place(side, *pt[1:])
            if side == 'touchpad':
                flip_layers(polygon)
        if side == 'touchpad':
            flip_layers(item)
        isolate(item, side)
    elif kind in ('gr_rect', 'gr_line', 'gr_arc', 'segment', 'arc', 'via'):
        for tag in ('at','start','mid','end'):
            if point := one(item,tag):
                point[1:3] = place(side, *point[1:3])
        if side == 'touchpad':
            flip_layers(item)
            if kind == 'via':
                layers = one(item,'layers')
                layers[1:] = reversed(layers[1:])
        isolate(item, side)
    else:
        raise ValueError(f'{side}: cannot transform {kind}. Never drop routing from a joined board.')


def source_board(side, pcb):
    check_stack(side, pcb)
    expected = touch_outline() if side == 'touchpad' else outline(side)
    pairs, items = [], []
    for item in pcb[1:]:
        if item[0] in ('version','generator','generator_version','general','paper','title_block',
                       'layers','setup') or item == ['embedded_fonts','no']:
            continue
        if one(item,'layer',['',''])[1]=='Edge.Cuts':
            if item[0] != 'gr_line':
                raise ValueError(f'{side}: unexpected {item[0]} on Edge.Cuts')
            pairs.append(tuple(tuple(map(float, one(item,tag)[1:])) for tag in ('start','end')))
            continue
        transform_board_item(item, side)
        items.append(item)
    # KiCad reorders drawings on save. Compare the undirected segments
    # before walking the joined profile in its known order.
    expected_edges = zip(expected, expected[1:]+expected[:1])
    if sorted(map(sorted,pairs)) != sorted(map(sorted,expected_edges)):
        raise ValueError(f'{side}: check finished outline and joining edges')
    return [place(side, x, y) for x,y in expected], items


def line(layer, a, b, width, name, mid=None):
    arc = [['mid',*mid]] if mid else []
    return ['gr_arc' if mid else 'gr_line',['start',*a],*arc,['end',*b],
            ['stroke',['width',width],['type','solid']],['layer',Q(layer)],uid('joined/'+name)]


def recess(vertices):
    """Keep the new frame's 3 mm indent and support USB-C during assembly.

    The cutter enters the saw waste at each end of the indent. A short
    widening of the west wall backs the connector. The 1 mm saw pass
    releases that strip, leaving the right PCB's original flat rear edge.
    """
    a,b = RECESS_TOP, RECESS_BOTTOM
    if vertices != [(OUTER,b),(OUTER+3,b-3.5),(OUTER+3,a+3.5),(OUTER,a)]:
        raise ValueError('Left frame recess changed. Recheck cutout and USB-C clearance.')
    radius = KERF/(1+3.5/math.hypot(3,3.5))
    dy = radius*3/math.hypot(3,3.5)
    # Tangent arcs join the sloped ends of the recess to the right PCB.
    # 0.75 mm fillets leave a 1.5 mm routing channel alongside the support.
    x = REAR
    d = .75/math.sqrt(2)
    points = vertices + [(x,a+dy), (x,139.75), (x+.75,140.5), (x+1.75,140.5),
                         (x+2.5,141.25), (x+2.5,157.75), (x+1.75,158.5),
                         (x+.75,158.5), (x,159.25), (x,b-dy)]
    mids = {
        (OUTER,a): (x+radius,a+dy-radius),
        (x,139.75): (x+.75-d,139.75+d),
        (x+1.75,140.5): (x+1.75+d,141.25-d),
        (x+2.5,157.75): (x+1.75+d,157.75+d),
        (x+.75,158.5): (x+.75-d,159.25-d),
        (x,b-dy): (x+radius,b-dy+radius),
    }
    for i, point in enumerate(points):
        yield line('Edge.Cuts',point,points[(i+1)%len(points)],.1,f'recess/{i}',mids.get(point))


def perimeter(left, right, touch):
    """Walk the outer boundary and the closed cutout at the left frame recess."""
    yield from recess(left[-4:])
    left = left[:-4]
    if not (left[0]==(OUTER,TOUCH_START) and left[-1][0]==OUTER and END<left[-1][1]
            and right[1:3]==[(REAR,END),(REAR,START)]
            and touch[1:3]==[(REAR,TOUCH_END),(REAR,TOUCH_END-TOUCH_BOARD_SIZE[1])]
            and right[3][1]==TOUCH_END+2):
        raise ValueError('The flat edges or touchpad clearance no longer align')
    # Three 45 degree chamfers and one square corner meet the common cut.
    offset = (math.sqrt(2)-1)*KERF
    edges = left + [(OUTER,END+offset)] + right[1::-1] + right[:1:-1] + [
        (OUTER,START-offset), (OUTER,TOUCH_END+KERF), *touch[1::-1], touch[3], touch[2],
        (REAR,TOUCH_START-offset)]
    mids = {
        (OUTER,END+offset): (REAR+offset,END+2*offset-KERF),
        (REAR,START): (REAR+offset,START-2*offset+KERF),
        (OUTER,TOUCH_END+KERF): (REAR+KERF/math.sqrt(2),TOUCH_END+KERF-KERF/math.sqrt(2)),
        (REAR,TOUCH_START-offset): (OUTER-offset,TOUCH_START-2*offset+KERF),
    }
    for i, a in enumerate(edges):
        yield line('Edge.Cuts',a,edges[(i+1)%len(edges)],.1,f'edge/{i}',mids.get(a))


def generate():
    source = load(ROOT/'left/left.kicad_pcb')
    left, first = source_board('left',source)
    right, second = source_board('right',load(ROOT/'right/right.kicad_pcb'))
    touch, third = source_board('touchpad',load(ROOT/'touchpad/touchpad.kicad_pcb'))
    data = ['kicad_pcb',one(source,'version'),one(source,'generator'),one(source,'general'),
            one(source,'paper'),['title_block',['title',Q('INDEX / JOINED')],
            ['comment',1,Q('Placement only. White line marks centre of 1 mm kerf.')]],
            one(source,'layers'),one(source,'setup'), *first, *second, *third,
            *perimeter(left,right,touch)]
    for layer in ('F.SilkS','B.SilkS'):
        for i, (start,end) in enumerate(GUIDES):
            data.append(line(layer,(CENTRE,start),(CENTRE,end),.30,f'{layer}/{i}'))
    # Protect 0.5 mm on each finished edge through the entire stack.
    y1, y2 = TOUCH_START-.5, END+.5
    data.append(parse(f'''(zone (net "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu")
        {dump(uid("joined/cut"))} (name "Saw kerf and edge clearance")
        (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.1)
        (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed)
                 (copperpour not_allowed) (footprints allowed))
        (polygon (pts (xy {REAR-.5} {y1}) (xy {OUTER+.5} {y1})
                      (xy {OUTER+.5} {y2}) (xy {REAR-.5} {y2}))))'''))
    return dump(data)+'\n'


def verify():
    if BOARD.read_text(encoding='utf-8') != generate():
        raise ValueError('Joined PCB is stale. Run python3 keyboard/tools/joined.py')
    print('Joined placement, frame recess, silkscreen guides and copper keepout verified.')


def build():
    if BOARD.exists():
        old = load(BOARD)
        if any(one(old,k) for k in ('segment','arc','via')) or any(
                not one(z,'keepout') for z in many(old,'zone')):
            raise ValueError('Refusing to overwrite routing on the joined board')
    BOARD.write_text(generate(), encoding='utf-8')
    print(f'{BOARD.name}: {319+KERF:g} x 194.5 mm, {KERF:g} mm kerf')


if __name__ == '__main__':
    build()
