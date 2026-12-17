"""RP2350B controller sheets. Coordinates are in 50 mil (1.27 mm) units.

References, pin choices and physical packages are shared by the two boards.
The clock, boot strap and internal buck follow Raspberry Pi's reference design.
"""

from schematic import Sheet
import touchpad

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
BUCK_CAP = "Keyboard:C_0402_RP2350"
ESD_DATA = "https://www.umw-ic.com/static/pdf/11154cb83b537a74e5feca7846c16027.pdf"
SOT6 = "Package_TO_SOT_SMD:SOT-23-6"
TACT = "Button_Switch_SMD:SW_Push_SPST_NO_Alps_SKRK"
RP2350B = "Package_DFN_QFN:QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm"
USB = "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"
FLASH = "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm"
XTAL = "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"
SWD = "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical"

# QFN-80 physical pin numbers, indexed by GPIO number.
GPIO = (77, 78, 79, 80, 1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14,
        16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27, 28, 36, 37, 38, 39,
        40, 42, 43, 44, 45, 46, 47, 48, 49, 52, 53, 54, 55, 56, 57, 58)
IO_PORTS = {0: "UART_TX", 1: "UART_RX"}
FLASH_PINS = (
    ("75", "1", "QSPI_CS_N"), ("71", "6", "QSPI_CLK"),
    ("72", "5", "QSPI_D0"), ("74", "2", "QSPI_D1"),
    ("73", "3", "QSPI_D2"), ("70", "7", "QSPI_D3"),
)
ROCKER = {28: "FLAG_RESET", 29: "FLAG_SET"}
KNOB = {15: "BLDC_EN", 21: "PWM_U", 22: "PWM_V", 23: "PWM_W",
        24: "KNOB_MISO", 25: "KNOB_CS_N", 26: "KNOB_SCK", 27: "KNOB_MOSI"}
PD = {30: "PD_SDA", 31: "PD_SCL"}
VOICE = {32: "PDM_A", 33: "PDM_B", 34: "PDM_CLK", 35: "PTT_N"}
LCD = {16: "LCD_RST_N", 17: "LCD_CS_N", 18: "LCD_SCK", 19: "LCD_MOSI",
       20: "LCD_DC", 21: "LCD_BLK", 22: "LCD_EN"}


def logic_rail(s):
    return "+3V22" if s.side == "left" else "+3V3"


def pt(x, y, *alignment):
    return round(x * 1.27, 4), round(y * 1.27, 4), *alignment


def stub(sheet, pin, signal, length=5, method=None):
    """Draw a labelled wire projecting left (negative) or right."""
    end = round(pin[0] + length * 1.27, 4), pin[1]
    sheet.wire(pin, end)
    (method or sheet.label)(signal, end, angle=180 if length < 0 else 0)


def panel(s, x, y, right, bottom, title):
    s.rectangle(pt(x, y), pt(right, bottom))
    s.text(title, pt(x + 4, y + 5), size=1.85, bold=True)


def capacitor(s, num, x, y, value="100n", footprint=C0402):
    return s.part("Device:C", f"C{num}", value, footprint, *pt(x, y),
                  ref_at=pt(x + 2.5, y - 1, "left"), value_at=pt(x + 2.5, y + 1, "left"))


def resistor(s, num, x, y, value, *, vertical=False, below=False, footprint=R0603):
    if vertical:
        ref, val = pt(x + 2, y - 1, "left"), pt(x + 2, y + 1, "left")
    else:
        offset = 2.5 if below else -2.5
        ref, val = pt(x - 2.5, y + offset), pt(x + 2.5, y + offset)
    return s.part("Device:R", f"R{num}", value, footprint, *pt(x, y),
                  angle=0 if vertical else 90, ref_at=ref, value_at=val)


def usb(s):
    panel(s, 14, 15, 110, 75, "01    USB-C  /  Full-speed device")
    s.text("U7 presents both sink terminations and requests a 5 V contract.", pt(18, 24))
    j = s.part("Connector:USB_C_Receptacle_USB2.0_16P", "J1", "TYPE-C-31-M-12",
               USB, *pt(32, 49), ref_at=pt(19, 28, "left"), value_at=pt(23, 28, "left"))
    # J1 has stacked pins for the four VBUS and four GND contacts, but
    # individual D+ and D− contacts for the two insertion orientations.
    s.wire(j["A4"], pt(46, 37), pt(46, 34))
    s.wire(pt(46, 37), pt(51, 37))
    s.power("PWR_FLAG", pt(51, 37))
    s.power("VBUS", pt(46, 34))
    s.wire(j["A1"], pt(32, 69), pt(26, 69), j["SH"])
    s.power("GND", pt(32, 69))
    s.wire(pt(32, 69), pt(41, 69))
    s.power("PWR_FLAG", pt(41, 69))
    for pin in ("A8", "B8"):
        s.nc(j[pin])
    stub(s, j["A5"], "PD_CC1", 25)
    stub(s, j["B5"], "PD_CC2", 25)

    esd = s.part("Power_Protection:USBLC6-2SC6", "U4", "USBLC6-2SC6", SOT6, *pt(66, 54),
                 datasheet=ESD_DATA,
                 ref_at=pt(70, 47, "left"), value_at=pt(70, 49, "left"))
    s.wire(esd["5"], pt(66, 47), pt(62, 47))
    s.label("LINK_5V", pt(62, 47), angle=180)
    s.power("GND", esd["2"])
    s.wire(j["A7"], pt(52, 47), pt(52, 49), pt(57, 49), pt(57, 54), esd["1"])
    s.wire(j["B7"], pt(52, 49))
    s.wire(j["A6"], pt(52, 51), pt(52, 53), pt(52, 56), esd["3"])
    s.wire(j["B6"], pt(52, 53))
    for n, pin, y, signal in ((1, "6", 54, "USB_DM"), (2, "4", 56, "USB_DP")):
        r = resistor(s, n, 83, y, "27", below=n == 2)
        s.wire(esd[pin], r["1"])
        stub(s, r["2"], signal, 6)

    c = capacitor(s, 18, 91, 37)
    stub(s, c["1"], "LINK_5V", -5)
    s.power("GND", c["2"])
    s.text("U4 beside J1   •   90 Ω differential", pt(48, 65), bold=True)
    s.text("Keep both 27 Ω resistors close to U1 pins 66 and 67.", pt(48, 69))


def swd(s, x, y):
    prog = connector(s, "J2", "SWD", 3, SWD, x, y, dnp=True)
    stub(s, prog["1"], "SWCLK", -5)
    stub(s, prog["3"], "SWDIO", -5)
    s.wire(prog["2"], pt(x-16, y))
    s.power("GND", pt(x-16, y))


def left_service(s):
    panel(s, 14, 15, 110, 75, "01    Programming  /  Serial Wire Debug")
    s.text("Power the left board through J3. Program U1 through the three pads at J2.", pt(18, 24))
    swd(s, 42, 42)
    for row, labels in enumerate((("J2", "Signal", "U1 pin"), ("1", "SWCLK", "33"),
                                  ("2", "GND", "Ground"), ("3", "SWDIO", "34"))):
        for x, label in zip((60, 72, 91), labels):
            s.text(label, pt(x, 32+6*row), bold=row == 0)
    s.text("Leave J2 unpopulated.", pt(18, 58), bold=True)
    s.text("Use temporary contacts and a 3.3 V SWD probe with a common ground.", pt(18, 63))
    s.text("Connect the split cable before applying power at the right half.", pt(18, 68))


def local_power(s, side):
    voltage = "3.22" if side == "left" else "3.3"
    panel(s, 14, 79, 110, 141, f"02    Power  /  5 V input and {voltage} V logic")
    s.text("J1 supplies both halves through U17 and the keyed link." if side == "right" else
           "J3 is the only power input. D51 blocks reverse current into the cable.", pt(18, 88))
    diode = "D50" if side == "right" else "D51"
    d = s.part("Diode:PMEG2010AEH", diode, "PMEG2010AEH", "Diode_SMD:D_SOD-123F",
               *pt(52, 103), angle=180, ref_at=pt(52, 98), value_at=pt(52, 100))
    stub(s, d["2"], "LINK_5V", -20)
    s.text("From U17 to J3 pin 5" if side == "right" else "From J3 pin 5", pt(23, 110))

    if side == "left":
        # Set the entire left I/O domain below the TFT's 3.3 V maximum.
        # The WSON ground and exposed pad share a stacked symbol terminal.
        reg = s.part("Regulator_Linear:TLV75801PDRV", "U3", "TLV75801PDRVR",
                     "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
                     *pt(80, 105), ref_at=pt(80, 96), value_at=pt(80, 98),
                     datasheet="https://www.ti.com/lit/ds/symlink/tlv758p.pdf")
        vin, en, out, ground = "6", "4", "1", "3"
        output_x, return_y = 101, 120
        upper = resistor(s, 27, 89, 108, "7.87k 0.1%", vertical=True)
        lower = resistor(s, 28, 89, 116, "1.62k 0.1%", vertical=True)
        s.wire(upper["1"], pt(89, 103))
        s.wire(upper["2"], pt(89, 112), lower["1"])
        s.wire(reg["2"], pt(87, 107), pt(87, 112), pt(89, 112))
        s.wire(lower["2"], pt(89, return_y))
    else:
        reg = s.part("Regulator_Linear:AP2112K-3.3", "U3", "AP2112K-3.3",
                     "Package_TO_SOT_SMD:SOT-23-5", *pt(80, 105),
                     ref_at=pt(80, 96), value_at=pt(80, 98),
                     description="TECH PUBLIC AP2112K-3.3TRG1, 3.3 V LDO, operating VIN up to 5.5 V",
                     datasheet="https://datasheet.lcsc.com/datasheet/pdf/6334215d19505e864d16d9e12e383172.pdf?productCode=C23380830")
        vin, en, out, ground = "1", "3", "5", "2"
        output_x, return_y = 94, 116
    s.wire(d["1"], pt(59, 103), pt(66, 103), pt(71, 103), reg[vin])
    s.wire(reg[en], pt(71, 105), pt(71, 103))
    s.wire(reg[out], pt(output_x, 103), pt(output_x, 99))
    s.power(logic_rail(s), pt(output_x, 99))
    s.power("PWR_FLAG", pt(59, 103))
    s.wire(pt(66, 103), pt(66, 99))
    s.power("+5V", pt(66, 99))
    for n, x in ((16, 66), (17, output_x)):
        c = capacitor(s, n, x, 111, "2.2u", C0805)
        s.wire(c["1"], pt(x, 103))
        s.wire(c["2"], pt(x, return_y))
    s.wire(pt(66, return_y), pt(80, return_y), pt(output_x, return_y))
    s.wire(reg[ground], pt(80, return_y))
    s.power("GND", pt(80, return_y))
    if side == "left":
        s.text("Check voltage at full load.", pt(18, 125), bold=True)
        s.text("Keep U3 pin 6 above 3.722 V after cable and diode losses.", pt(18, 130))
        s.text("U1 pin 68 powers OTP memory even when the USB data pins are unused.", pt(18, 135))
        return

    # Sense the protected input ahead of D50 on the right half.
    upper = resistor(s, 8, 35, 131, "10k")
    lower = resistor(s, 9, 55, 131, "10k")
    s.label("LINK_5V", pt(22, 131), angle=180)
    s.wire(pt(22, 131), upper["1"])
    s.wire(upper["2"], pt(45, 131), lower["1"])
    s.wire(pt(45, 131), pt(45, 124), pt(49, 124))
    s.label("USB_SENSE", pt(49, 124))
    s.wire(lower["2"], pt(62, 131))
    s.power("GND", pt(62, 131))
    s.text("GP43 reads half the local input voltage.", pt(68, 128))
    s.text("Disable GP43 pulls before ADC sampling.", pt(68, 132))


def flash(s):
    if s.side == "left":
        panel(s, 14, 145, 110, 216, "03    Flash  /  Quad SPI and boot selection")
        s.text("BOOT pulls the flash select line low at reset. Use J2 for recovery.", pt(18, 154))
    else:
        panel(s, 14, 145, 110, 216, "03    Flash  /  Quad SPI and USB recovery")
        s.text("Hold BOOT, tap RESET and release BOOT to enter the ROM loader.", pt(18, 154))
    # PUYA SU shares KiCad's 208 mil W25Q32 pinout. Use PUYA's QE setup.
    q = s.part("Memory_Flash:W25Q32JVSS", "U2", "PY25Q32HB-SUH-IR", FLASH, *pt(61, 180),
               description="PUYA 32 Mbit SPI NOR flash, 208 mil SOIC-8",
               datasheet="https://www.puyasemi.com/download_path/%E6%95%B0%E6%8D%AE%E6%89%8B%E5%86%8C/Flash/PY25Q32HB_Datasheet_V1.5.pdf",
               ref_at=pt(66, 166, "left"), value_at=pt(66, 168, "left"))
    s.power(logic_rail(s), q["8"])
    s.power("GND", q["4"])
    for _, pin, name in FLASH_PINS:
        stub(s, q[pin], name, -12)
    c = capacitor(s, 15, 91, 179)
    s.power(logic_rail(s), c["1"])
    s.power("GND", c["2"])
    pullup = resistor(s, 6, 46, 167, "10k", vertical=True)
    s.power(logic_rail(s), pullup["1"])
    s.wire(pullup["2"], pt(46, 174))
    limit = resistor(s, 7, 52, 205, "1k")
    stub(s, limit["1"], "QSPI_CS_N", -8)
    btn = s.part("Switch:SW_Push", "SW51", "BOOT", TACT, *pt(74, 205),
                 ref_at=pt(74, 199), value_at=pt(74, 201))
    s.wire(limit["2"], btn["1"])
    s.wire(btn["2"], pt(82, 205))
    s.power("GND", pt(82, 205))
    s.text("4 MiB", pt(88, 192), bold=True)
    s.text("Verify QE before quad reads.", pt(18, 211))


def crystal(s):
    panel(s, 235, 149, 315, 196, "06    Reference clock  /  12 MHz")
    s.text("Abracon ABM8-272-T3   •   10 pF load   •   C0G capacitors", pt(239, 158))
    xt = s.part("Device:Crystal_GND24", "Y1", "12 MHz", XTAL, *pt(272, 168),
                datasheet="https://abracon.com/datasheets/ABM8-272-T3.pdf",
                ref_at=pt(272, 162), value_at=pt(272, 164))
    r = resistor(s, 5, 292, 168, "1k")
    stub(s, xt["1"], "XIN", -18)
    s.wire(xt["3"], pt(281, 168), r["1"])
    stub(s, r["2"], "XOUT", 6)
    for num, x in ((13, 263), (14, 281)):
        c = capacitor(s, num, x, 177, "15p")
        s.wire(c["1"], pt(x, 168))
        s.wire(c["2"], pt(x, 184))
    s.wire(pt(263, 184), pt(272, 184), pt(281, 184))
    s.wire(xt["2"], pt(272, 184))
    s.power("GND", pt(272, 184))


def bypass(s):
    panel(s, 114, 145, 231, 216, "05    U1 bypass  /  Logic and core supplies")
    s.text("C12 serves USB and QSPI. Place C10 at the DVDD pin opposite the buck converter.", pt(118, 154))

    def bank(rail, x, y, caps):
        s.power(rail, pt(x, y - 6))
        s.power("GND", pt(x, y + 6))
        for index, (num, pin) in enumerate(caps):
            xpos = x + index * 13
            if num == 10:
                c = capacitor(s, num, xpos, y, "4.7u", BUCK_CAP)
            else:
                c = capacitor(s, num, xpos, y)
            for sign, terminal in ((-1, "1"), (1, "2")):
                bus = y + sign * 6
                s.wire(c[terminal], pt(xpos, bus))
                if index:
                    s.wire(pt(xpos - 13, bus), pt(xpos, bus))
            s.text(f"Pin {pin}", pt(xpos + 2, y + 10), size=1.05)

    bank(logic_rail(s), 122, 171, list(enumerate((5, 15, 24, 29, 41, 50, 60, 76), 1)))
    bank(logic_rail(s), 122, 196, [(12, "68/69"), (27, 59)])
    bank("+1V1", 187, 196, [(9, 10), (10, 32), (11, 51)])


def connector(s, ref, value, count, footprint, x, y, *, dnp=False):
    return s.part(f"Connector_Generic:Conn_01x{count:02d}", ref, value, footprint, *pt(x, y),
                  ref_at=pt(x + 3, y - 1, "left"), value_at=pt(x + 3, y + 1, "left"), dnp=dnp)


def io_sheet(s, side):
    """The UART cable is wired straight through. Swap TX and RX at the remote board."""
    voltage = "3.22" if side == "left" else "3.3"
    panel(s, 14, 14, 219, 66, f"01    Split link  /  {voltage} V UART and shared supply")
    s.text("Straight-through, keyed five-way cable. Power off before disconnecting.", pt(18, 24))
    esd = s.part("Power_Protection:USBLC6-2SC6", "U5", "USBLC6-2SC6", SOT6, *pt(89, 39),
                 datasheet=ESD_DATA,
                 ref_at=pt(93, 34, "left"), value_at=pt(93, 36, "left"))
    s.power(logic_rail(s), esd["5"])
    s.power("GND", esd["2"])
    directions = ("UART_TX", "UART_RX") if side == "right" else ("UART_RX", "UART_TX")
    for signal, pin, y in zip(directions, ("1", "3"), (39, 41)):
        r = resistor(s, 14 if signal == "UART_TX" else 15, 58, y, "100", below=y == 41)
        s.wire(r["2"], esd[pin])
        stub(s, r["1"], signal, -22, s.hlabel)
    c = capacitor(s, 21, 174, 40)
    s.power(logic_rail(s), c["1"])
    s.power("GND", c["2"])
    j = connector(s, "J3", "JST GH 5", 5,
                  "Connector_JST:JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal", 141, 41)
    s.wire(esd["6"], j["2"])
    s.wire(esd["4"], j["3"])
    s.label("RIGHT_TX", pt(103, 39))
    s.label("LEFT_TX", pt(103, 41))
    s.wire(j["1"], pt(130, 37), pt(130, 32), pt(157, 32), pt(157, 49))
    s.power("GND", pt(157, 49))
    if side == "left":
        s.wire(pt(157, 49), pt(165, 49))
        s.power("PWR_FLAG", pt(165, 49))
    s.wire(j["4"], pt(113, 43), pt(113, 48))
    s.power("GND", pt(113, 48))
    stub(s, j["5"], "LINK_5V", -12, s.hlabel)
    s.text("Pins 1 and 4 are ground returns. Pin 5 feeds the left half from U17 on the right.", pt(18, 55))
    s.text("Pin 2 transmits right to left. Pin 3 transmits left to right.", pt(18, 60))

    panel(s, 14, 71, 110, 128, "02    Cable assignment")
    for x, label in ((18, "J3"), (34, "Signal"), (61, "Connection")):
        s.text(label, pt(x, 83), bold=True)
    for i, (name, role) in enumerate((
        ("GND", "Ground return"),
        ("RIGHT_TX", "Right GP0 to left GP1"),
        ("LEFT_TX", "Left GP0 to right GP1"),
        ("GND", "Ground return"),
        ("LINK_5V", "Protected supply to left"),
    ), 1):
        for x, label in ((18, str(i)), (34, name), (61, role)):
            s.text(label, pt(x, 84+8*i))

    panel(s, 115, 71, 219, 128, "03    " + ("Right half" if side=="right" else "Left half"))
    notes = (
        "J1 receives USB data and supplies both halves.",
        "U17 protects the keyboard and feeds J3 pin 5.",
        "Account for both halves in the negotiated current.",
        "Wait for a suitable 5 V contract before motor drive.",
    ) if side=="right" else (
        "J3 pin 5 supplies the left half through D51.",
        "Pins 1 and 4 carry the shared ground.",
        "Keep J3 connected during SWD programming.",
        "The probe uses J2 for clock, ground and data.",
    )
    for i,line in enumerate(notes):
        s.text(line, pt(119, 85+i*6))
    s.text(f"UART0    /    {voltage} V logic", pt(119, 115), bold=True)
    s.text("R14 and R15 limit edge ringing. U5 protects both lines.", pt(119, 123))


def rocker(s):
    panel(s, 14, 14, 219, 80, "01    Bistable rocker  /  Reversing pulse drive")
    s.text("Current enters terminal 1 of L1 and terminal 2 of L2 during SET. RESET reverses that path.",
           pt(18, 24))
    bridge = s.part("Driver_Motor:DRV8837", "U6", "DRV8837",
                    "Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm",
                    *pt(71, 51), ref_at=pt(76, 35, "left"), value_at=pt(76, 38, "left"))
    s.wire(bridge["8"], pt(69, 37), pt(62, 37))
    s.power(logic_rail(s), pt(62, 37))
    s.wire(bridge["1"], pt(71, 35))
    s.power("+5V", pt(71, 35))
    s.wire(bridge["7"], pt(55, 53))
    s.power(logic_rail(s), pt(55, 53))
    s.power("GND", bridge["4"])
    for pin, signal in (("6", "FLAG_SET"), ("5", "FLAG_RESET")):
        stub(s, bridge[pin], signal, -30, s.hlabel)
    ballast = resistor(s, 17, 100, 47, "20R", footprint="Resistor_SMD:R_2512_6332Metric")
    s.wire(bridge["2"], ballast["1"])
    coils = []
    for ref, x, angle in (("L1", 130, 90), ("L2", 165, 270)):
        coils.append(s.part("Device:L", ref, "SLP0810R-102MTT",
                            "Inductor_THT:L_Radial_D8.7mm_P5.00mm_Fastron_07HCP",
                            *pt(x, 47), angle=angle, ref_at=pt(x, 41), value_at=pt(x, 44),
                            datasheet="https://datasheet.lcsc.com/datasheet/pdf/4b756dbd54e165f40c57e50071dd33fe.pdf?productCode=C364093"))
        s.text("1 mH", pt(x - 2, 51), size=1.2)
    s.wire(ballast["2"], coils[0]["1"])
    s.wire(coils[0]["2"], coils[1]["2"])
    s.wire(coils[1]["1"], pt(185, 47), pt(185, 57), pt(87, 57), pt(87, 49), bridge["3"])
    s.text("1%   2 W", pt(96, 51), size=1.2)
    for num, x, rail in ((22, 107, "+5V"), (23, 138, logic_rail(s))):
        c = capacitor(s, num, x, 69)
        s.power(rail, c["1"])
        s.power("GND", c["2"])
    s.text("C22 at VM, pin 1", pt(160, 67))
    s.text("C23 at VCC, pin 8", pt(160, 71))

    panel(s, 14, 85, 110, 122, "02    Pulse sequence")
    for y, a, b, result in ((96, "SET", "RESET", "Result"),
                            (102, "0", "0", "Idle, outputs high impedance"),
                            (107, "1", "0", "Pulse toward the marked face"),
                            (112, "0", "1", "Pulse toward the reverse face")):
        s.text(a, pt(21, y), bold=y == 96)
        s.text(b, pt(32, y), bold=y == 96)
        s.text(result, pt(45, y), bold=y == 96)
    s.text("Return both controls low after each pulse.", pt(21, 117))
    panel(s, 115, 85, 219, 122, "03    Commissioning")
    s.text("Check coil polarity with a compass before fitting the rocker.", pt(119, 96))
    s.text("The two upper faces must present opposite poles.", pt(119, 101))
    s.text("Swap the leads of one inductor if both poles are alike.", pt(119, 106))
    s.text("Begin with 5 ms pulses and verify travel on the bench.", pt(119, 111))
    s.text("Budget 270 mA for a pulse. Fire one rocker at a time.", pt(119, 116))
    s.text("Check pulse polarity before assigning controls.", pt(15, 131), bold=True)
    s.text("Verify throw and retention before fitting the cover.", pt(15, 137))


def power_delivery(s):
    panel(s, 14, 14, 219, 65, "01    USB Power Delivery  /  5 V sink")
    s.text("Grounded VSET and ISET select 5 V and 1.25 A. U7 contains both CC pull-downs.",
           pt(18, 23))
    sink = s.part("Interface_USB:HUSB238_xxxDD", "U7", "HUSB238_002DD",
                  "Package_DFN_QFN:WDFN-10-1EP_3x3mm_P0.5mm_EP1.8x2.5mm",
                  *pt(76, 44), ref_at=pt(81, 31, "left"), value_at=pt(81, 33, "left"))
    s.power("VBUS", sink["1"])
    s.power("GND", sink["11"])
    for pin in ("10", "2", "3"):
        s.nc(sink[pin])
    for pin, signal in (("4", "PD_CC1"), ("5", "PD_CC2")):
        stub(s, sink[pin], signal, -36, s.hlabel)
    for pin, name, num, x in (("7", "PD_SCL", 13, 118), ("6", "PD_SDA", 12, 104)):
        stub(s, sink[pin], name, 56, s.hlabel)
        r = resistor(s, num, x, 36, "4.7k", vertical=True)
        s.wire(r["1"], pt(x, 31))
        s.wire(r["2"], (pt(x, 0)[0], sink[pin][1]))
    s.wire(pt(104, 31), pt(118, 31))
    s.power(logic_rail(s), pt(118, 31))
    s.wire(sink["8"], pt(94, 48), pt(94, 50), sink["9"])
    s.wire(pt(94, 50), pt(94, 54))
    s.power("GND", pt(94, 54))
    local = capacitor(s, 24, 178, 42, "1u / 35V", C0805)
    s.power("VBUS", local["1"])
    s.power("GND", local["2"])
    s.text("Leave U7 data pins open. J1 data goes to the USB transceiver.", pt(18, 60))
    s.text("Read contract status at 0x08. Never override VSET over I²C.", pt(117, 60))

    panel(s, 14, 69, 219, 123, "02    Input protection  /  1 A nominal limit and controlled ramp")
    fuse = s.part("Power_Management:TPS2596xx", "U17", "TPS259631",
                  "Package_SO:TI_SO-PowerPAD-8", *pt(111, 94),
                  ref_at=pt(111, 81), value_at=pt(111, 83))
    s.wire(fuse["4"], pt(74, 88), pt(74, 81), pt(30, 81))
    s.power("VBUS", pt(30, 81))
    s.power("GND", fuse["1"])
    s.nc(fuse["6"])
    stub(s, fuse["5"], "LINK_5V", 48, s.hlabel)
    local = capacitor(s, 25, 30, 98, "100n / 50V", C0603)
    s.wire(local["1"], pt(30, 81))
    s.power("GND", local["2"])
    # U17 comparators trip at 1.2 V nominal. Keep the two sense nodes at
    # opposite ends of R19 + R33, which sets the width of the accepted window.
    # Series pairs preserve the 32.4 kΩ and 4.12 kΩ legs with Basic parts.
    top = resistor(s, 18, 54, 85, "30k", vertical=True)
    upper = resistor(s, 22, 54, 92, "2.4k", vertical=True)
    middle = resistor(s, 19, 54, 100, "3.3k", vertical=True)
    lower = resistor(s, 33, 54, 107, "820", vertical=True)
    bottom = resistor(s, 20, 54, 115, "10k", vertical=True)
    s.wire(pt(54, 81), top["1"])
    s.wire(top["2"], upper["1"])
    s.wire(upper["2"], pt(54, 96), middle["1"])
    s.wire(pt(54, 96), pt(74, 96), pt(74, 92), fuse["3"])
    s.wire(middle["2"], lower["1"])
    s.wire(lower["2"], pt(54, 111), bottom["1"])
    s.wire(pt(54, 111), pt(81, 111), pt(81, 96), fuse["8"])
    s.power("GND", bottom["2"])
    ramp = capacitor(s, 26, 94, 110, "47n", C0603)
    s.wire(fuse["2"], pt(94, 100), ramp["1"])
    s.power("GND", ramp["2"])
    # 1 kΩ in parallel with 10 kΩ gives 909.09 Ω at ILIM.
    s.wire(fuse["7"], pt(144, 100))
    for ref, x, value in ((21, 134, "1k"), (34, 144, "10k")):
        limit = resistor(s, ref, x, 108, value, vertical=True)
        s.wire(pt(x, 100), limit["1"])
        s.power("GND", limit["2"])
    s.text("Use 1% resistors.", pt(152, 100), bold=True)
    s.text("Typical turn-on at 3.95 V", pt(152, 105))
    s.text("Typical cut-off at 5.58 V", pt(152, 110))
    s.text("Nominal ramp time 5.3 ms at 5 V", pt(152, 115))
    s.text("Keep motor drive off until a valid 5 V contract", pt(15, 131), bold=True)
    s.text("provides enough current for the attached loads.", pt(15, 137))


def display(s):
    """Fixed left HS32B01A. CN2 is the 10-pin SPI connector on pp. 5, 6 and 8."""
    panel(s, 14, 14, 219, 66, "01    Display power  /  Switched 3.22 V")
    s.text("Wait for the right controller to grant a power budget before asserting GP22.", pt(18, 24))
    switch = s.part("Power_Management:TPS22917DBV", "U12", "TPS22917DBV", SOT6, *pt(84, 43),
                    ref_at=pt(84, 34), value_at=pt(84, 36))
    # TPS22917 needs CT connected to VIN. R26 sets the output discharge rate.
    s.wire(switch["1"], pt(73, 41), pt(73, 33), pt(61, 33), pt(35, 33))
    s.power(logic_rail(s), pt(35, 33))
    cin = capacitor(s, 42, 35, 38, "1u", C0603)
    s.wire(pt(35, 33), cin["1"])
    s.power("GND", cin["2"])
    ct = capacitor(s, 43, 61, 38, "1n / 16V")
    s.wire(pt(61, 33), ct["1"])
    s.wire(ct["2"], pt(61, 43), switch["4"])
    s.power("GND", switch["2"])
    pull = resistor(s, 24, 49, 51, "2.2k", vertical=True)
    s.wire(pull["1"], pt(49, 45))
    s.power("GND", pull["2"])
    stub(s, switch["3"], "LCD_EN", -41, s.hlabel)
    discharge = resistor(s, 26, 104, 45, "100", below=True)
    s.wire(switch["5"], discharge["1"])
    s.wire(discharge["2"], pt(112, 45), pt(112, 41))
    stub(s, switch["6"], "LCD_VCC", 32)
    bypass = capacitor(s, 41, 118, 49)
    s.wire(pt(118, 41), bypass["1"])
    s.power("GND", bypass["2"])
    s.text("R24 holds the rail off during reset. Fit C41 at J7 pins 1 and 2.", pt(18, 61))
    s.text("Bring-up", pt(140, 32), bold=True)
    for i, line in enumerate((
        "Avoid driving high into an unpowered panel.",
        "Hold RESET and BLK low during power-up.",
        "Release RESET after the rail settles.",
        "Initialize the display before raising BLK.",
        "Allow 80 mA for the LEDs plus logic current.",
        "Measure inrush and verify the 3.3 V limit.")):
        s.text(line, pt(140, 37+i*4.5))

    panel(s, 14, 71, 125, 124, "02    CN2  /  Write-only SPI0")
    j = s.part("Connector_Generic:Conn_01x10", "J7", "PZ254V-11-10P",
               "Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical", *pt(86, 96),
               ref_at=pt(90, 95, "left"), value_at=pt(90, 97, "left"),
               datasheet="https://jlcpcb.com/partdetail/C492409")
    s.wire(j["1"], pt(76, 88), pt(76, 83), pt(109, 83), pt(109, 90))
    s.power("GND", pt(109, 90))
    s.wire(j["2"], pt(73, 90), pt(73, 82), pt(66, 82))
    for pin, gp in ((3, 18), (4, 19), (6, 20), (7, 17), (8, 21)):
        x, y = 53 + abs(pin-5)*2, 96 + (pin-5)*5
        s.wire(pt(35, y), pt(x, y), pt(x, 96 + (pin-5)*2), j[str(pin)])
        s.hlabel(LCD[gp], pt(35, y), 180)
    # Limit the GPIO transient when driving the module's reset capacitor.
    rst = resistor(s, 25, 46, 96, "330")
    stub(s, rst["1"], LCD[16], -8, s.hlabel)
    s.wire(rst["2"], j["5"])
    pull = resistor(s, 23, 66, 85, "10k", vertical=True)
    stub(s, pull["1"], "LCD_VCC", -6)
    s.wire(pull["2"], pt(66, 100))
    for pin in ("9", "10"):
        s.nc(j[pin])
    s.text("9   FSO", pt(90, 104))
    s.text("10   FCS", pt(90, 106.5))
    s.text("J7 pin 1 faces the rear. Leave CN1 and the font pins open.", pt(18, 116))
    s.text("H2 and H10–12 support the display above the left board.", pt(18, 120))

    panel(s, 130, 71, 219, 124, "03    Display module  /  C19632786")
    # J7 carries all electrical connections. LCD1 sits on spacers, with no second PCB placement.
    s.part("Mechanical:Mechanical_Shape", "LCD1", "HS32B01A", "", *pt(136, 84),
           ref_at=pt(140,83,"left"), value_at=pt(140,85,"left"), on_board=False,
           description="3.2 inch SPI TFT on spacers, solder CN2 to J7",
           datasheet="https://datasheet.lcsc.com/datasheet/pdf/798806118a92f0706b77a84ff597984b.pdf?productCode=C19632786")
    s.text("3.2 inch TFT   •   320 × 240 landscape", pt(159, 84), bold=True)
    for i, line in enumerate((
        "Fit a module configured for four-wire SPI.",
        "Check M0 / M1 / M2 = low / high / high.",
        "CN2 pin 3 is SCK and pin 4 is MOSI.",
        "Drive pin 6 low for commands and high for data.",
        "Pin 8 controls the onboard backlight switch.",
        "Verify straps, controller ID and pinout on a sample",
        "before routing. The data sheet also describes CN1.")):
        s.text(line, pt(134, 89+i*4.5))
    s.text("J7   /   XFCN PZ254V-11-10P   •   2.54 mm pitch", pt(15, 131), bold=True)
    s.text("Support the module on 5.8 mm spacers before soldering.", pt(15, 137))


def draw_voice(s):
    """Two parallel data paths. Only the mechanical contact can assert both enables."""
    from geometry import MX

    panel(s, 14, 14, 315, 160, "01    Voice input   /   Two synchronous microphones and a hardware data gate")
    s.text("SW30 is independent of the key matrix. Press to connect both data lines. Clock and power stay on while muted.", pt(18, 25))
    s.text("40 mm aperture    •    top ports", pt(240, 20), bold=True)

    def schmitt(ref, unit, x, y):
        return s.part("74xGxx:74LVC2G17", ref, "SN74LVC2G17", SOT6, *pt(x, y), unit=unit,
                      ref_at=pt(x, y-8), value_at=pt(x, y-6),
                      datasheet="https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf")

    # Two distinct outputs. GP35 is separated by a resistor and has no path to either OE.
    sw = s.part("Switch:SW_Push", "SW30", "MX", MX, *pt(34, 57), angle=180,
                ref_at=pt(34, 50), value_at=pt(34, 52))
    s.wire(sw["2"], pt(24, 57), pt(24, 61))
    s.power("GND", pt(24, 61))
    r = resistor(s, 61, 52, 43, "10k", vertical=True)
    s.power("+3V3", r["1"])
    a, b = schmitt("U19", 1, 81, 40), schmitt("U19", 2, 81, 74)
    s.wire(sw["1"], pt(60, 57), pt(60, 40), a["1"])
    s.wire(r["2"], pt(52, 57))
    s.wire(pt(60, 57), pt(60, 74), b["3"])
    s.label("TALK_SW_N", pt(41, 57))
    s.text("Hold to talk", pt(28, 64), bold=True)
    r = resistor(s, 62, 115, 35, "10k", vertical=True)
    s.power("+3V3", r["1"])
    s.wire(r["2"], pt(115, 40))
    s.wire(a["6"], pt(266, 40), pt(266, 105))
    s.label("MIC_OE_N", pt(130, 40))
    r = resistor(s, 63, 106, 74, "1k")
    s.wire(b["4"], r["1"])
    s.wire(r["2"], pt(121, 74))
    s.hlabel("PTT_N", pt(121, 74))
    s.text("GP35 reads the switch through U19B.", pt(24, 85), bold=True)
    s.text("U19A alone enables U20 and U21. High disconnects the microphones.", pt(24, 90))

    for ref, n, x in (("U19", 66, 48), ("U22", 67, 102)):
        supply = s.part("74xGxx:74LVC2G17", ref, "SN74LVC2G17", SOT6, *pt(x, 113),
                        unit=3, ref_at=pt(x+7, 112, "left"), value_at=pt(x+7, 114, "left"),
                        datasheet="https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf")
        bypass = capacitor(s, n, x-17, 113)
        for pin, terminal, rail in (("5", "1", "+3V3"), ("2", "2", "GND")):
            s.wire(bypass[terminal], (pt(x-17, 0)[0], supply[pin][1]), supply[pin])
            s.power(rail, supply[pin])

    # The fan-out is ahead of the gates. Same LR strap, same sampling edge.
    r = resistor(s, 60, 118, 148, "27")
    s.hlabel("PDM_CLK", pt(99, 148), 180)
    s.wire(pt(99, 148), r["1"])
    s.wire(r["2"], pt(139, 148), pt(139, 66))
    s.label("MIC_CLK", pt(126, 148))
    s.text("Fit R60 near U1.", pt(102, 154))
    s.text("Continuous clock", pt(24, 137), bold=True)
    s.text("Both LR pins low. Sample both lanes late in CLK low.", pt(24, 143))
    s.text("Keep clock running through press and release.", pt(24, 148))

    for i, y in enumerate((68, 130)):
        lane = "AB"[i]
        mic = s.part("Microphone:MSM261DGT003", f"MIC{i+1}", "MSM261DGT003",
                     "Keyboard:MSM261DGT003", *pt(179, y),
                     ref_at=pt(182, y-11, "left"), value_at=pt(182, y-9, "left"))
        s.wire(pt(139, y-2), mic["4"])
        s.wire(mic["6"], pt(162, y+2), pt(162, y+8), mic["2"], mic["5"])
        s.power("GND", mic["5"])
        s.wire(mic["1"], pt(179, y-18), pt(150, y-18))
        s.power("+3V3", pt(179, y-18))
        for n,x,value,fp in ((60+2*i, 161, "100n", C0402), (61+2*i, 150, "10u", C0805)):
            c = capacitor(s, n, x, y-13, value, fp)
            s.wire(c["1"], pt(x, y-18))
            s.power("GND", c["2"])

        gate = s.part("74xGxx:74LVC1G125", f"U{20+i}", "SN74LVC1G125",
                      "Package_TO_SOT_SMD:SOT-23-5", *pt(245, y),
                      ref_at=pt(249, y-8, "left"), value_at=pt(249, y-6, "left"),
                      datasheet="https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf")
        # DOUT is high impedance on the other half-cycle. Schmitt inputs
        # keep the slow decay through R64/R65 away from the /OE buffers.
        receiver = schmitt("U22", 1+i, 214, y)
        s.wire(mic["3"], receiver["3" if i else "1"])
        s.wire(receiver["4" if i else "6"], gate["2"])
        s.label("RAW_"+lane, pt(190, y))
        if i:
            s.wire(gate["1"], pt(245, 105), pt(266, 105))
        else:
            s.wire(gate["1"], pt(245, 40))
        c = capacitor(s, 64+i, 226, y-13)
        s.wire(gate["5"], pt(241, y-18), pt(226, y-18), c["1"])
        s.power("+3V3", pt(241, y-18))
        s.power("GND", c["2"])
        s.power("GND", gate["3"])
        s.wire(gate["4"], pt(299, y))
        s.hlabel("PDM_"+lane, pt(299, y))
        for n,x,value in ((64+i, 198, "100k"), (66+i, 278, "4.7k")):
            r = resistor(s, n, x, y+8, value, vertical=True)
            s.wire(r["1"], pt(x, y))
            s.power("GND", r["2"])
        s.text("Inner microphone" if not i else "Outer microphone", pt(171, y+17), bold=True)
        s.text(f"GP{32+i}   /   lane {lane}", pt(273, y+17), bold=True)

    panel(s, 14, 166, 315, 192, "02    Audio path   /   RP2350B, right half")
    s.text("Use one PIO state machine and DMA for both lanes. Decimate before steering and summing. Send mono PCM over USB.", pt(18, 178))
    s.text("On release, discard queued capture and clear the filters. Send silent PCM frames. A constant low PDM stream is not digital silence.", pt(18, 184))


def core_buck(s, chip):
    """RP2350 §6.3.8, Figure 25. Pin 1 of L3 is the marked output end."""
    for pin, x in (("68", 145), ("59", 147), ("69", 151), ("5", 153), ("64", 157)):
        s.wire(chip[pin], pt(x, 34))
    s.wire(pt(145, 34), pt(157, 34))
    s.power(logic_rail(s), pt(153, 34))
    s.wire(chip["61"], pt(141, 32))
    s.label("VREG_AVDD", pt(141, 32), angle=180)

    coil = s.part("Device:L_Polarized", "L3", "3.3uH", "Keyboard:L_Abracon_AOTA-B201610S3R3-101-T",
                  *pt(173, 24), angle=270, ref_at=pt(173, 21), value_at=pt(177.5, 21),
                  datasheet="https://abracon.com/datasheets/AOTA-B201610S3R3-101-T.pdf",
                  description="Abracon AOTA-B201610S3R3-101-T, dot on DVDD")
    s.wire(chip["63"], pt(159, 24), coil["2"])
    s.label("VREG_LX", pt(160, 24))
    s.wire(coil["1"], pt(179, 24), pt(184, 24))
    s.wire(chip["65"], pt(161, 32), pt(165, 32), pt(179, 32), pt(179, 24))
    s.wire(chip["10"], pt(165, 32))
    s.power("PWR_FLAG", pt(179, 24))
    s.power("+1V1", pt(184, 24))
    for num, x in ((29, 184), (28, 196)):
        c = capacitor(s, num, x, 30, "4.7u", BUCK_CAP)
        s.wire(c["1"], pt(x, 24))
        s.power("GND", c["2"])
    s.power(logic_rail(s), pt(196, 24))

    # Filter only the analogue supply. VIN takes the full switching current.
    r = resistor(s, 35, 213, 24, "33", footprint="Resistor_SMD:R_0402_1005Metric")
    c = capacitor(s, 40, 221, 30, "4.7u", BUCK_CAP)
    s.wire(r["1"], pt(206, 24))
    s.power(logic_rail(s), pt(206, 24))
    s.wire(r["2"], pt(221, 24), pt(236, 24))
    s.wire(c["1"], pt(221, 24))
    s.power("GND", c["2"])
    s.power("PWR_FLAG", pt(221, 24))
    s.label("VREG_AVDD", pt(236, 24), angle=180)
    s.text("L3 dot faces +1V1. Sense at C29.", pt(210, 36.5), bold=True)


def controller(s, side, control_ports):
    panel(s, 114, 15, 245, 141, "04    Controller  /  Key scanning and service")
    chip = s.part("MCU_RaspberryPi:RP2350B", "U1", "RP2350B", RP2350B, *pt(155, 82),
                  ref_at=pt(136, 39, "right"), value_at=pt(136, 41, "right"))
    s.text("Pull columns high and sink one row at a time.", pt(118, 24))
    s.wire(chip["62"], pt(153, 131), pt(155, 131), chip["81"])
    s.power("GND", pt(155, 131))

    core_buck(s, chip)

    reset = s.part("Switch:SW_Push", "SW50", "RESET", TACT, *pt(127, 56),
                   ref_at=pt(127, 51), value_at=pt(127, 53))
    s.wire(reset["2"], chip["35"])
    s.wire(reset["1"], pt(119, 56))
    s.power("GND", pt(119, 56))
    if side == "right":
        stub(s, chip["66"], "USB_DM", -6)
        stub(s, chip["67"], "USB_DP", -6)
    else:
        s.nc(chip["66"])
        s.nc(chip["67"])
    for pin, name in (("30", "XIN"), ("31", "XOUT"), ("33", "SWCLK"), ("34", "SWDIO")):
        stub(s, chip[pin], name, -6)
    for pin, _, signal in FLASH_PINS:
        stub(s, chip[pin], signal, -6)
    if side == "right":
        swd(s, 135, 131)

    # Order the GPIO allocation so the bus can fan out without crossings.
    rows = [f"ROW{i}" for i in range(5)]
    cols = [f"COL{i}" for i in range(6)]
    matrix = s.matrix(*pt(204, 38))
    for index, name in enumerate(rows + cols):
        source = chip[str(GPIO[4 + index])]
        dest = matrix[name]
        bend = pt(202 - 2 * abs(5 - index), 0)[0]
        if dest[1] == source[1]:
            s.wire(source, dest)
        else:
            s.wire(source, (bend, source[1]), (bend, dest[1]), dest)
    # Bring the two nearby actuator controls straight into their sheet.
    status, signals = s.child("rocker", "Status rocker", *pt(204, 96),
                              ports=list(ROCKER.values()), width=pt(36, 0)[0], paper="A4")
    for gp, name in ROCKER.items():
        pin = chip[str(GPIO[gp])]
        port = signals[name]
        bend = pt(194, 0)[0]
        s.wire(pin, (bend, pin[1]), (bend, port[1]), port)
        s.label(name, (pt(181, 0)[0], pin[1]))
    rocker(status)
    status.write()
    ports = IO_PORTS | control_ports
    if side == "left":
        strap = resistor(s, 16, 215, 116, "10k")
        stub(s, strap["1"], "SIDE_L", -7)
        s.wire(strap["2"], pt(229, 116))
        s.power(logic_rail(s), pt(229, 116))
        s.text("GP15 is strapped high", pt(204, 125))
        s.text("on the left half.", pt(204, 129))
        ports[15] = "SIDE_L"
    else:
        ports[43] = "USB_SENSE"
        voice, pins = s.child("voice", "Voice and PTT", *pt(204, 114),
                              ports=list(VOICE.values()), width=pt(36, 0)[0], pitch=3*1.27)
        for i, (gp, name) in enumerate(VOICE.items()):
            source, dest = chip[str(GPIO[gp])], pins[name]
            bend = pt(200 - 2*i, 0)[0]
            s.wire(source, (bend,source[1]), (bend,dest[1]), dest)
            s.label(name, (pt(181, 0)[0],source[1]))
        draw_voice(voice)
        voice.write()
        s.text("Read GP15 before motor enable.", pt(204, 134))
        s.text("Low identifies the right half.", pt(204, 138))
    for gp, pin in enumerate(GPIO):
        if gp in ports:
            stub(s, chip[str(pin)], ports[gp], -6 if gp >= 40 else 6)
        elif gp not in ROCKER and not 4 <= gp <= 14 and not (side == "right" and gp in VOICE):
            s.nc(chip[str(pin)])


def build(side):
    """Write all controller sheets for one half. Matrix content is supplied separately."""
    s = Sheet(side, "Controller and USB-C" if side == "right" else "Controller and SWD", paper="A3")
    if side == "left":
        left_service(s)
    else:
        usb(s)
    local_power(s, side)
    flash(s)
    crystal(s)
    bypass(s)

    def subpage(filename, title, x, y, signals, pitch=4):
        child, pins = s.child(filename, title, *pt(x, y), ports=signals,
                              width=pt(36, 0)[0], paper='A4', pitch=1.27*pitch)
        for signal in signals:
            stub(s, pins[signal], signal, -5)
        return child

    controller(s, side, KNOB | PD | touchpad.PORTS if side == "right" else LCD)
    panel(s, 249, 15, 315, 146, "07    Peripheral interfaces")
    link = subpage("ports", "Split link", 274, 24, [*IO_PORTS.values(), "LINK_5V"])
    io_sheet(link, side)
    link.write()
    if side == "right":
        from knob import draw_knob
        pointer = subpage("pointer", "Thumb controls", 274, 47, list(touchpad.PORTS.values()), pitch=3)
        touchpad.draw_host(pointer)
        pointer.write()
        pd = subpage("pd", "5 V negotiation", 274, 76,
                     ["PD_CC1", "PD_CC2", *PD.values(), "LINK_5V"])
        power_delivery(pd)
        pd.write()
        draw_knob(subpage("knob", "Haptic control", 274, 106, list(KNOB.values())))
    else:
        lcd = subpage("display", "Landscape TFT", 274, 47, list(LCD.values()))
        display(lcd)
        lcd.write()
        s.text("Left half    /    Secondary", pt(254, 89), size=1.65, bold=True)
        for i,line in enumerate((
                "Send key events over UART.",
                "Draw status locally via SPI0.",
                "Enable U12 only after the right",
                "half grants a power budget.")):
            s.text(line, pt(254, 96+i*5))
        s.text("UART0", pt(254, 122), size=1.65, bold=True)
        s.text("GP0 transmits via J3 pin 3.", pt(254, 130))
        s.text("GP1 receives via J3 pin 2.", pt(254, 135))
    s.write()


if __name__ == "__main__":
    for hand in ("left", "right"):
        build(hand)
    touchpad.build()
