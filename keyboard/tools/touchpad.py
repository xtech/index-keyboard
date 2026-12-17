"""INDEX thumb pad. MTCH6102 with a 7 by 6 self-capacitance electrode array.

Microchip DS40001750A, UQFN table 3-1, Fig. 4-1 and sections 6.2 and 15.
The raised PCB shares the right board datum. Coordinates use a 1.27 mm schematic grid.
"""
from schematic import ROOT, Sheet, field, font
from sexpr import Q, dump
from electrodes import X_CHANNELS, Y_CHANNELS, make as make_electrodes

HEADER = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
SIGNALS = ('PAD_SDA', 'PAD_SCL', 'PAD_RDY_N')
BUTTONS = ((52, 20, 'LEFT_N'), (53, 2, 'RIGHT_N'), (54, 3, 'MIDDLE_N'))
PORTS = dict(enumerate(SIGNALS,16)) | {gp:name for _,gp,name in BUTTONS}
MOUNT = 'MountingHole:MountingHole_2.2mm_M2'
TACT = 'Keyboard:SW_EVQP2P02W'
SWITCH = 'https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evqp2p02w'


DATASHEET = 'https://ww1.microchip.com/downloads/en/DeviceDoc/40001750A.pdf'
CHIP = 'MTCH6102-I/MV'
QFN = 'Package_DFN_QFN:UQFN-28-1EP_4x4mm_P0.4mm_EP2.35x2.35mm'
TOUCH = 'Keyboard:Touch_7x6_P6mm'
# The first seven contiguous inputs form X and the next six form Y.
CHANNELS = (13,14,15,18,19,20,21,22,23,27,28,1,2)
assert len(CHANNELS)==X_CHANNELS+Y_CHANNELS


def pt(x, y, *alignment):
    return round(1.27*x, 5), round(1.27*y, 5), *alignment


def pin(n, label, kind, x, y, direction):
    return ['pin', kind, 'line', ['at', *pt(x, y), direction], ['length', 5.08],
            ['name', Q(label), font()], ['number', Q(str(n)), font()]]


def shape():
    """A small diamond diagram distinguishes the PCB electrodes from a connector."""
    for r in range(6):
        for c in range(7):
            x, y = 4+(c-3)*5, (2.5-r)*5
            corners = [pt(x+dx, y+dy) for dx,dy in ((0,2),(2,0),(0,-2),(-2,0),(0,2))]
            yield ['polyline', ['pts', *[['xy', *p] for p in corners]],
                   ['stroke', ['width', 0.254], ['type', 'default']], ['fill', ['type', 'none']]]
    for y, msg in ((21,'7 X   ×   6 Y'), (-21,'6 mm pitch')):
        yield ['text', Q(msg), ['at', *pt(4, y), 0], font(1.524)]


def symbol(name, ref, fp, url, desc, width, pins, artwork=()):
    return ['symbol', Q(name), ['pin_names', ['offset', 1.27]],
            ['exclude_from_sim', 'no'], ['in_bom', 'no' if ref=='E' else 'yes'],
            ['on_board', 'yes'], ['in_pos_files', 'no' if ref=='E' else 'yes'],
            ['duplicate_pin_numbers_are_jumpers', 'no'],
            field('Reference', ref, pt(0, 35)), field('Value', name, pt(0, 33)),
            field('Footprint', fp, pt(0,0), False), field('Datasheet', url, pt(0,0), False),
            field('Description', desc, pt(0,0), False),
            ['symbol', Q(name+'_0_1'),
             ['rectangle', ['start', *pt(-width,30)], ['end', *pt(width,-30)],
              ['stroke', ['width', 0.254], ['type', 'default']], ['fill', ['type', 'background']]],
             *artwork],
            ['symbol', Q(name+'_1_1'), *pins]]


def write_library():
    """Microchip DS40001750A table 3-1, UQFN pin numbers (different from SSOP)."""
    controller = [
        pin(17, 'VDD', 'power_in', 0, 34, 270),
        pin(5, 'VSS', 'power_in', -3, -34, 90),
        pin(16, 'VSS', 'power_in', 0, -34, 90),
        pin(29, 'EP', 'passive', 3, -34, 90),
        pin(11, 'SCL', 'bidirectional', -20, 16, 0),
        pin(12, 'SDA', 'bidirectional', -20, 10, 0),
        pin(8, '~{INT}', 'open_collector', -20, 4, 0),
        pin(26, '~{RESET}', 'input', -20, -6, 0),
        pin(9, 'SYNC', 'output', -20, -14, 0),
        pin(4, 'RX13', 'bidirectional', -20, -20, 0),
        pin(10, 'RX14', 'bidirectional', -20, -26, 0)]
    for n,x in ((3,-13),(6,-10),(7,-7),(24,9),(25,12)):
        controller.append(pin(n,'NC','no_connect',x,-34,90))
    sensor = []
    for i, pad in enumerate(CHANNELS):
        y = 26-4*i-(4 if i>=X_CHANNELS else 0)
        name = f'X{i}' if i<X_CHANNELS else f'Y{i-X_CHANNELS}'
        controller.append(pin(pad, f'RX{i}', 'bidirectional', 20, y, 180))
        sensor.append(pin(i+1, name, 'passive', -36, y, 0))
    data = ['kicad_symbol_lib', ['version', 20251024], ['generator', Q('index')],
            symbol(CHIP, 'U', QFN, DATASHEET, 'Microchip single-touch capacitive controller, UQFN-28',
                   16, controller),
            symbol('Touch_7x6', 'E', TOUCH, DATASHEET+'#page=10',
                   'Printed self-capacitance electrodes on the touchpad PCB', 32, sensor, shape())]
    (ROOT/'Touchpad.kicad_sym').write_text(dump(data)+'\n', encoding='utf-8')


def draw_sensor(s):
    """Self-capacitance electrodes follow Microchip's continuous RX numbering."""
    s.rectangle(pt(88,14), pt(315,193))
    s.text('02    Single-touch trackpad    /    MTCH6102', pt(93,20), 2.032, True)
    s.text('J1 supplies 3.3 V. Read status and coordinates over I²C at 0x25 when INT goes low.',
           pt(93,27), 1.524)
    u = s.part('Touchpad:'+CHIP, 'U1', CHIP, QFN, *pt(176,82),
               ref_at=pt(181,46,'left'), value_at=pt(181,48,'left'))
    e = s.part('Touchpad:Touch_7x6', 'E1', 'PCB electrodes', TOUCH, *pt(272,82),
               ref_at=pt(272,46), value_at=pt(272,48))
    for i,pad in enumerate(CHANNELS):
        a,b = u[str(pad)],e[str(1+i)]
        assert a[1] == b[1]
        s.wire(a,b)
        s.label(f'RX{i}',(pt(212,0)[0],a[1]))

    for pad in (9,4,10):
        s.nc(u[str(pad)])
    for pad,x in ((5,173),(16,176),(29,179)):
        s.wire(u[str(pad)],pt(x,118))
    s.wire(pt(173,118),pt(179,118))
    s.power('GND',pt(176,118))

    s.wire(u['17'],pt(176,38),pt(126,38))
    s.power('+3V3',pt(176,38))
    for n,x,value,package in ((1,144,'100n','0402_1005'),(2,126,'10u','0805_2012')):
        c=s.part('Device:C',f'C{n}',value,f'Capacitor_SMD:C_{package}Metric',*pt(x,43),
                 ref_at=pt(x+3,42,'left'),value_at=pt(x+3,44,'left'))
        s.wire(pt(x,38),c['1'])
        s.wire(c['2'],pt(x,48))
    s.wire(pt(126,48),pt(144,48))
    s.power('GND',pt(126,48))

    # INT is open collector. The host calls this active-low data-ready line PAD_RDY_N.
    for i,(signal,pad,value,y) in enumerate((
            ('PAD_SCL',11,'1.8k',66),('PAD_SDA',12,'1.8k',72),
            ('PAD_RDY_N',8,'4.7k',78),('RESET_N',26,'20k',88))):
        x=114+i*10
        r=s.part('Device:R',f'R{i+1}',value,'Resistor_SMD:R_0603_1608Metric',*pt(x,59),
                 ref_at=pt(x+3,58,'left'),value_at=pt(x+3,60,'left'))
        s.wire(pt(x,54),r['1'])
        s.wire(r['2'],pt(x,y),u[str(pad)])
        if pad==26:
            s.label(signal,pt(x+2,y))
        else:
            s.wire(pt(106,y),pt(x,y))
            s.label(signal,pt(106,y),180)
    s.wire(pt(114,54),pt(144,54))
    s.power('+3V3',pt(114,54))
    for i,line in enumerate(('Place C1 beside pins 16 and 17.',
                             'R4 holds RESET high at startup.',
                             'Leave SYNC, RX13 and RX14 open.',
                             'Bond the exposed pad to ground.')):
        s.text(line,pt(96,92+6*i))

    s.rectangle(pt(93,128),pt(199,188))
    s.text('04    Channel map    /    Firmware',pt(98,135),1.778,True)
    for i,line in enumerate((
        'Use 7 X channels and 6 Y channels, starting at RX0 without gaps.',
        'X increases to the right. Y increases toward the operator.',
        'In standby, write 7 to 0x20 and 6 to 0x21. Set CFG in CMD (0x04).',
        'Enable touch mode. Read 0x10–0x13 together on a falling INT.',
        'A read or the next frame releases INT. Poll if an edge is missed.',
        'Check the touch bit before using the 448 × 384 coordinate range.')):
        s.text(line,pt(98,142+5*i))
    s.text('X0–6    /    columns    /    RX0–6',pt(98,176),1.27,True)
    s.text('Y0–5    /    rows           /    RX7–12',pt(98,181),1.27,True)
    s.rectangle(pt(204,128),pt(310,188))
    s.text('05    Electrode and assembly notes',pt(209,135),1.778,True)
    for i,line in enumerate((
        'E1 is copper on this board. Fit the controller and passives underneath.',
        'Bond the dielectric cover directly to the sensing area without air gaps.',
        'Keep metal, solid planes and digital lines clear of the electrode field.',
        'The 97 lands need routing. Connect each row and column separately.',
        'Check bridge clearances and sensor capacitance before fabrication.',
        'Tune thresholds with the bonded cover in place.',
        'Check both axes, edges and false touches with the motor active.')):
        s.text(line,pt(209,142+i*5))
    s.text('Microchip DS40001750A    /    Fig. 4-1, sections 5, 6, 15 and 17',pt(209,181),1.27,True)


def header(s, ref, x, y):
    """One straight strip, soldered through the lower and upper boards."""
    host = ref == 'J8'
    j = s.part('Connector_Generic:Conn_01x05',ref,'PZ254V-21-05-A60-1500' if host else 'To J8',
               HEADER,*pt(x,y),ref_at=pt(x+4,y-1,'left'),value_at=pt(x+4,y+1,'left'),
               datasheet='https://jlcpcb.com/partdetail/XFCN-PZ254V_21_05_A601500/C46971099')
    ground_x = x + (30 if host else 20)
    s.wire(j['1'],pt(x-9,y-4),pt(x-9,y-10),pt(ground_x,y-10),pt(ground_x,y+8))
    s.power('GND',pt(ground_x,y+8))
    s.wire(j['2'],pt(x-22,y-2),pt(x-22,y-10))
    s.power('+3V3',pt(x-22,y-10))
    if not host:
        s.wire(pt(x-22,y-6),pt(x-29,y-6))
        s.power('PWR_FLAG',pt(x-29,y-6))
        s.wire(pt(x+20,y+8),pt(x+13,y+8))
        s.power('PWR_FLAG',pt(x+13,y+8))
    for i,signal in enumerate(SIGNALS):
        end = pt(x-29,y+2*i)
        s.wire(j[str(3+i)],end)
        (s.hlabel if host else s.label)(signal,end,180)


def mount(s, n, x, y):
    s.part('Mechanical:MountingHole',f'H{n}','M2',MOUNT,*pt(x,y),
           ref_at=pt(x,y+5),value_at=pt(x,y+7))


def draw_host(s):
    """Right controller interface and three independent active-low inputs."""
    from geometry import CLICKS
    s.rectangle(pt(14,14),pt(111,65))
    s.text('01    Fixed trackpad    /    I²C0',pt(18,19),1.85,True)
    header(s,'J8',72,40)
    s.text('Solder J8 to J1 on the raised board. Pin 1 faces left.',pt(18,55))
    s.text('Pull-ups on the upper PCB    /    I²C 1.8 kΩ, INT 4.7 kΩ.',pt(18,60))
    s.rectangle(pt(115,14),pt(219,65))
    s.text('02    Thumb controls    /    Assembly',pt(119,19),1.85,True)
    for i,line in enumerate((
        'GP16 and GP17 carry SDA and SCL. Read the MTCH6102 at 0x25.',
        'GP18 receives active-low INT. Read touch status before coordinates.',
        'H13–16 align with H1–4 of the raised PCB in order. Fit M2 screws.')):
        s.text(line,pt(119,26+i*5))
    for i in range(4):
        mount(s,13+i,134+22*i,47)
    s.text('Check for free movement and release of all three plungers.',pt(119,60))
    for i,(n,gp,signal) in enumerate(BUTTONS):
        x = 14+i*70
        s.rectangle(pt(x,70),pt(x+65,124))
        s.text(f'0{i+3}    {("Left","Right","Middle")[i]} click    /    GP{gp}',pt(x+4,75),1.85,True)
        r=s.part('Device:R',f'R{53+i}','10k','Resistor_SMD:R_0603_1608Metric',*pt(x+24,88),
                 ref_at=pt(x+26,87,'left'),value_at=pt(x+26,89,'left'))
        s.power('+3V3',r['1'])
        c=s.part('Device:C',f'C{55+i}','10n','Capacitor_SMD:C_0603_1608Metric',*pt(x+33,102),
                 ref_at=pt(x+36,101,'left'),value_at=pt(x+36,103,'left'))
        k=s.part('Switch:SW_Push',f'SW{n}','EVQP2P02W',TACT,*pt(x+46,95),
                 ref_at=pt(x+46,87),value_at=pt(x+46,90),datasheet=SWITCH)
        s.wire(pt(x+16,95),k['1'])
        s.hlabel(signal,pt(x+16,95),180)
        s.wire(r['2'],pt(x+24,95))
        s.wire(c['1'],pt(x+33,95))
        s.wire(k['2'],pt(x+56,95),pt(x+56,108),pt(x+33,108),c['2'])
        s.power('GND',pt(x+56,108))
        u,v = CLICKS[n]
        s.text(f'SW{n} at X {u:g}, Y {v:g} mm',pt(x+4,116))
        s.text('Active low   •   0.25 mm travel   •   Tab to GND',pt(x+4,120))
    s.text('Debounce both edges in firmware.',pt(15,131),1.27,True)
    s.text('The 100 µs RC filters do not cover contact bounce.',pt(15,137))


def build():
    """Generate the separate fixed upper PCB project schematic and local library."""
    make_electrodes()
    write_library()
    s = Sheet('touchpad','Fixed thumb trackpad')
    s.rectangle(pt(14,14),pt(83,116))
    s.text('01    Soldered header',pt(18,20),2.032,True)
    s.text('To J8 on the right controller',pt(18,27),1.524)
    header(s,'J1',58,48)
    s.text('Pin 1 faces left on both boards.',pt(18,65))
    s.text('One shared strip   /   2.54 mm pitch',pt(18,70))
    for i,(pin,sig,role) in enumerate((
            ('J1','Signal','Right board'),
            ('1','GND','Ground'),
            ('2','+3V3','Logic supply'),
            ('3','PAD_SDA','GP16'),
            ('4','PAD_SCL','GP17'),
            ('5','PAD_RDY_N','GP18'))):
        for x,txt in ((18,pin),(29,sig),(55,role)):
            s.text(txt,pt(x,80+5.5*i),1.27,i==0)
    s.rectangle(pt(14,121),pt(83,193))
    s.text('03    M2 supports',pt(18,128),2.032,True)
    for i in range(4):
        mount(s,1+i,32+31*(i%2),139+16*(i//2))
    s.text('Match H1–4 to right H13–16.',pt(18,172))
    s.text('Keep all four spacer seats clear.',pt(18,177))
    s.text('Trim solder tails below the cover.',pt(18,182))
    draw_sensor(s)
    s.write()


def outline():
    from geometry import ORIGIN, TOUCH_BOARD_XY, TOUCH_BOARD_SIZE
    cx,cy = (a+b for a,b in zip(ORIGIN,TOUCH_BOARD_XY))
    w,h = TOUCH_BOARD_SIZE
    return [(cx+i*w/2,cy+j*h/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]


def layout():
    """Keep the controller, all bypasses and bus pull-ups behind the sensing area."""
    from geometry import ORIGIN, TOUCH_BOARD_XY, TOUCH_HEADER, TOUCH_MOUNTS, TOUCH_XY
    positions,labels = {},{}
    def place(ref,x,y,angle=0,label=None,back=False):
        positions[ref] = (ORIGIN[0]+x, ORIGIN[1]+y, angle, back)
        if label:
            labels[ref]=label
    cx,cy = TOUCH_BOARD_XY
    place('E1',*TOUCH_XY)
    place('J1',TOUCH_HEADER[0]-5.08,TOUCH_HEADER[1],90,(-3,0))
    for n,(x,y) in TOUCH_MOUNTS.items():
        place(f'H{n-12}',x,y,0,(3.8 if x<cx else -3.8,0))
    # Orient pins 16 and 17 toward C1, with the I²C bus facing the rear
    # routing margin to J1. Fit C1 beside U1 to clear the electrode field
    # while keeping all assembled courtyards 2.5 mm from the board edge.
    x,y = cx-9,cy-21
    place('U1',x,y+1.2,0,(0,-3.3),True)
    place('C1',x+3.35,y+.6,90,(0,2.1),True)
    place('C2',x-4.5,y+2.6,180,(-3.3,0),True)
    place('R4',x-4.5,y-.4,0,(-3.3,0),True)
    for i in range(3):
        place(f'R{i+1}',x+5+i*2,y,90,(0,-2.6,90),True)
    return positions, labels, [('INDEX   /   TOUCH',ORIGIN[0]+cx-7,ORIGIN[1]+cy-21,0,1.05)]
