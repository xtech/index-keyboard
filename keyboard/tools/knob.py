"""Fixed right-hand haptics, three half-bridges and a magnetic position sensor."""

from copy import deepcopy
from schematic import ROOT, Sheet, library
from sexpr import Q, dump, many, one

QFN = "Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm"
MOTOR = "Connector_Wire:SolderWire-0.127sqmm_1x03_P3.7mm_D0.48mm_OD1mm"
ANGLE = "Package_SO:TSSOP-14_4.4x5mm_P0.65mm"
R = "Resistor_SMD:R_0603_1608Metric"
C = "Capacitor_SMD:C_0603_1608Metric"
ENCODER = 'https://datasheet.lcsc.com/datasheet/pdf/f756e23b78f013a17a23aa4fb991cabd.pdf?productCode=C55112284'


def encoder_library():
    """Adapt KiCad's pin-compatible AS5047D drawing for AS5047P in 3.3 V mode.

    The stock symbol treats VDD3V3 as a regulator output in 5 V operation.
    In 3.3 V mode both supply pins are inputs. See the AS5047P data sheet, p. 11.
    """
    symbol = deepcopy(library('Sensor_Magnetic')['AS5047D'])
    symbol[1] = Q('AS5047P')
    fields = {p[1]:p for p in many(symbol,'property')}
    fields['Value'][2] = Q('AS5047P')
    fields['Datasheet'][2] = Q(ENCODER)
    fields['Description'][2] = Q('14-bit SPI magnetic encoder in 3.3 V mode, TSSOP-14')
    for part in many(symbol,'symbol'):
        part[1] = Q(part[1].replace('AS5047D','AS5047P'))
        for pin in many(part,'pin'):
            if one(pin,'number')[1]=='12':
                pin[1] = 'power_in'
                one(pin,'at')[1:] = [-3.81,12.7,270]
    data = ['kicad_symbol_lib', ['version',20251024], ['generator',Q('index')], symbol]
    (ROOT/'Angle.kicad_sym').write_text(dump(data)+'\n',encoding='utf-8')


def draw_knob(s: Sheet):
    def part(lib, ref, val, fp, x, y, tx, ty):
        return s.part(lib, ref, val, fp, x, y, ref_at=(tx, ty, 'left'),
                      value_at=(tx, ty + 2.54, 'left'))

    def vertical(kind, ref, value, fp, x, y):
        return part('Device:' + kind, ref, value, fp, x, y, x + 3.81, y - 1.27)

    s.rectangle((17.78, 16.51), (278.13, 106.68))
    s.text("01    Torque drive    /    Three-phase voltage mode", (22.86, 22.86), 2.03, True)
    u = part('Driver_Motor:STSPIN233', 'U8', 'STSPIN233', QFN, 121.92, 63.5, 125.73, 40.64)
    s.wire(u['5'], (121.92, 31.75))
    s.power('+5V', (121.92, 31.75))
    s.power('GND', u['6'])
    for n, value, fp, x in [(30, '2.2u / 16V', 'C_0805_2012Metric', 144.78),
                             (31, '22u / 16V', 'C_1206_3216Metric', 167.64)]:
        cap = vertical('C', f'C{n}', value, 'Capacitor_SMD:' + fp, x, 38.1)
        s.wire((121.92, 34.29), cap['1'])
        s.power('GND', cap['2'])

    # STBY is the master gate. Hold the three phase enables high during PWM.
    for p in ('2', '16', '12'):
        s.wire(u[p], (93.98, u[p][1]))
    s.wire((93.98, 45.72), (93.98, 66.04))
    s.power('+3V3', (93.98, 45.72))
    for p, signal in [('1', 'PWM_U'), ('15', 'PWM_V'), ('11', 'PWM_W'), ('14', 'BLDC_EN')]:
        xy = (53.34, u[p][1])
        s.hlabel(signal, xy, 180)
        s.wire(xy, u[p])
    standby = vertical('R', 'R30', '10k', R, 58.42, 87.63)
    filt = vertical('C', 'C32', '1n', C, 76.2, 87.63)
    for x, p in ((58.42, standby), (76.2, filt)):
        s.wire((x, 76.2), p['1'])
        s.power('GND', p['2'])
    fault = vertical('R', 'R31', '18k', R, 81.28, 38.1)
    fcap = vertical('C', 'C33', '10n', C, 93.98, 87.63)
    s.power('+3V3', fault['1'])
    s.wire(fault['2'], (81.28, 73.66), u['13'])
    s.wire((93.98, 73.66), fcap['1'])
    s.power('GND', fcap['2'])
    for p in ('4', '8', '9'):
        s.wire(u[p], (144.78, u[p][1]))
    s.wire((144.78, 71.12), (144.78, 81.28))
    s.power('GND', (144.78, 81.28))

    j = part('Connector_Generic:Conn_01x03', 'J6', 'ROB-20441', MOTOR, 182.88, 58.42,
             179.07, 49.53)
    for seq, p in enumerate(('3', '7', '10'), 1):
        m = j[str(seq)]
        s.wire(u[p], (160.02, u[p][1]), (160.02, m[1]), m)
        s.label('PHASE_' + 'UVW'[seq-1], (148.59, u[p][1]))
    s.text("Start with all PWM duties equal.", (203.2, 38.1), 1.524, True)
    s.text("Raise BLDC_EN only after the 5 V PD", (203.2, 45.72))
    s.text("contract and encoder checks pass.", (203.2, 50.8))
    s.text("The grounded sense returns omit", (203.2, 63.5))
    s.text("phase-current measurement. Limit", (203.2, 68.58))
    s.text("drive voltage and stall time in firmware.", (203.2, 73.66))
    s.text("Calibrate the phase order at low drive.", (203.2, 88.9))

    s.rectangle((17.78, 110.49), (278.13, 161.29))
    s.text("02    Position    /    SPI", (22.86, 116.84), 1.905, True)
    encoder_library()
    a = part('Angle:AS5047P', 'U9', 'AS5047P', ANGLE, 121.92, 138.43,
             127, 120.65)
    s.wire(a['12'], (118.11, 121.92), (121.92, 121.92), a['11'])
    s.power('+3V3', (121.92, 121.92))
    for p, signal in [('4', 'KNOB_MOSI'), ('1', 'KNOB_CS_N'), ('2', 'KNOB_SCK'), ('3', 'KNOB_MISO')]:
        xy = (53.34, a[p][1])
        s.hlabel(signal, xy, 180)
        s.wire(xy, a[p])
    pull = vertical('R', 'R32', '10k', R, 87.63, 125.73)
    s.power('+3V3', pull['1'])
    s.wire(pull['2'], (87.63, 138.43))
    for p in ('6', '7', '8', '9', '10', '14'):
        s.nc(a[p])
    for p in ('5', '13'):
        s.power('GND', a[p])
    cap = vertical('C', 'C34', '100n', C, 148.59, 137.16)
    s.power('+3V3', cap['1'])
    s.power('GND', cap['2'])
    s.text("Center U9 below the diametric rotor magnet.", (170.18, 123.19), 1.524, True)
    s.text("Read angle register 0x3FFF. Check DIAAGC at 0x3FFC before enabling drive.", (170.18, 130.81))
    s.text("Ignore the first response. Check parity and error on each subsequent frame.", (170.18, 135.89))
    s.text("Verify a 35–70 mT field across one turn with both rocker positions.", (170.18, 146.05))
    s.write()
