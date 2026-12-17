# Hardware review

INDEX has **59 hot-swap MX keys**, 29 on the [left](schematics/left.pdf) and 30 on the [right](schematics/right.pdf), including the dedicated microphone key. Each half has a magnetic status flag. The left PCB carries the 3.2″ color TFT. The right PCB carries the haptic dial electronics, three independent click switches and a fixed [capacitive trackpad](schematics/touchpad.pdf) on a raised PCB. All three boards are at the placement stage. Routing, fabrication and electrical validation are still ahead.

A single right USB-C port carries USB 2.0 data and powers both halves. The left has a keyed split connector and SWD programming pads.

Each half has a bare [RP2350B](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf), 4 MiB QSPI flash, 12 MHz crystal and the MCU’s internal buck converter for the 1.1 V core rail. U3 supplies 3.22 V on the left with a TLV75801PDRVR and 3.3 V on the right with an AP2112K-3.3. Use the [RP2350 hardware design guide](https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf) when routing. Preserve local bypasses, the crystal return and a continuous USB reference plane. Confirm the final board stack with the fabricator before setting USB differential dimensions.

The [low-volume build](bom/cost.md) uses a four-layer 1.6 mm stack on all three boards. Plan a continuous ground reference under USB and the crystal. Recalculate the differential pair for the actual dielectric and copper thicknesses. Verify the QFN escape, bypass loops and impedance. Keep high-current returns away from the sensor and microphones.

Positions below use the local PCB coordinates in [geometry.py](../keyboard/tools/geometry.py), in millimetres. Viewed from above with the keys facing up, positive X points right and positive Y points toward the operator. Heights are measured from the desk.

Align the key fields at SW4. It sits at local Y = 47 mm on the left and Y = 27 mm on the right. The left board reaches 75 mm behind SW4 to accommodate the TFT, 18 mm farther than the right board. Both halves use a 19.05 mm pitch. From the number row down, the four six-key rows shift to the right by 0, ¼, ½ and 1 key on each hand.

## Power and cable

### PC ports and USB Power Delivery

**Use one data-capable USB-C cable to right J1.** A PC or laptop port can supply 5 V and carry keyboard and microphone traffic at the same time. A laptop’s charging rating describes what the laptop can receive. Check what that specific port can **source**. If it cannot supply enough power, use a self-powered data hub whose downstream port advertises sufficient current. Avoid a passive power splitter. A standalone charger cannot enumerate a USB device.

[USB Type-C current advertisement](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf#page=34) can supply more than default USB current at 5 V without any PD negotiation. INDEX only uses 5 V. The following is the intended power policy for the full keyboard. The audio test image does not implement it.

| Source indication | Behavior to implement and verify |
| --- | --- |
| Explicit 5 V PD contract with at least 1.25 A | Enable optional loads within the measured system budget. Keep the 0.90 A provisional ceiling below U17’s nominal limit. |
| Non-PD Type-C advertising 1.5 A or 3 A at 5 V | Use the same board ceiling only after verifying U7 detects and tracks the advertisement. Recheck it during operation and shed load on downgrade. |
| USB default current, including a typical USB-A data port | Design for at most 100 mA before configuration and no more than the granted descriptor current afterwards, up to 500 mA for this USB 2.0 device. Disable haptics, rocker pulses and the TFT until a measured budget allows them. |
| Missing, stale or contradictory power status | Keep optional loads off. Check input voltage, attachment and current again. |

Right [U7](https://cdn-learn.adafruit.com/assets/assets/000/125/150/original/husb238_datasheet_full.pdf#page=9) is a HUSB238_002DD. Grounded VSET and ISET select a 5 V, 1.25 A request. Never request higher voltages. J1 data goes through U4 to U1. Leave U7’s DP and DM pins open. Its CC pins have internal sink terminations.

Read [Hynetek’s status registers](https://www.hynetek.com/uploadfiles/site/219/news/c029350d-8b4c-4568-9b63-dea15f5fdf0f.pdf#page=3) on I²C1 at 0x08. Check PD_STATUS0 (0x00) for the actual PD voltage and current. SRC_PDO_5V (0x02) describes the source offer. For Type-C fallback, verify ATTACH and 5V in PD_STATUS1 (0x01) and interpret bits 1–0. Codes 01 and 11 indicate 1.5 A and 3 A. Treat default and the legacy 2.4 A indication conservatively. Confirm this behavior with a programmable source and both plug orientations before relying on it.

**Power validation is open.** U17 starts from VBUS before software can shed loads. Measure inrush, both processors at startup and the minimum load. The [USB 2.0 suspend budget](https://www.usb.org/document-library/usb-20-specification) is particularly tight at default power. U7 and the always-powered angle sensor alone could exceed 2.5 mA. Measure suspend and wake on actual hardware. If necessary, switch peripheral rails or revise the input power design before routing. Default-current compatibility is unproven.

### Protected feed and programming

Right [U17](https://www.ti.com/lit/ds/symlink/tps2596.pdf) feeds the local Schottky and J3. R21 and R34 in parallel (1 kΩ and 10 kΩ) give 909.1 Ω for about 1 A nominal. The divider runs from VBUS through R18 + R22 (30 + 2.4 kΩ) to EN/UVLO, then R19 + R33 (3.3 kΩ + 820 Ω) to OVLO and R20 (10 kΩ) to ground. These 1% parts preserve the nominal 3.95 V turn-on and 5.58 V overvoltage cutoff. The local rail called +5V is downstream of a Schottky on each board. Expect a diode drop and additional cable loss on the left. Confirm startup, transients, cable drop, LDO temperature and dropout with both halves loaded.

Use a straight-through five-position JST GH cable between J3 connectors. Pin numbers refer to the contacts, independent of how each housing looks from behind. Verify continuity before applying power. Disconnect USB power before attaching or removing the split cable.

Power the left through J3. Program it with a compatible SWD probe on J2. Pins 1–3 are SWCLK, ground and SWDIO. The header has no target voltage pin. Provide a separate target reference from the left logic rail if the probe requires one. Use temporary contacts and leave J2 empty on both assembled halves. Only the right has USB recovery. Hold BOOT, tap RESET and release BOOT to enter it.

| J3 | Right | Left |
| ---: | --- | --- |
| 1 | Ground | Ground |
| 2 | UART TX | UART RX |
| 3 | UART RX | UART TX |
| 4 | Ground | Ground |
| 5 | Protected 5 V out | 5 V in through D51 |

Treat 0.90 A as a provisional combined design ceiling when the 1.25 A PD contract is present. Use the lower of the verified hardware margin and actual source allowance. The request alone does not grant current. Measure both halves, then subtract that load and a transient margin before budgeting haptics. Keep the drive off during rocker pulses. Reserve up to 270 mA for one rocker and never pulse both together. Also check power-up draw before negotiation and suspend draw. Compliance has not been tested.

### Left logic supply

The [TLV75801PDRVR](https://www.ti.com/lit/ds/symlink/tlv758p.pdf#page=6) powers the left MCU and its peripherals, including the switched display supply. R27 and R28 set **0.55 V × (1 + 7.87 kΩ / 1.62 kΩ) ≈ 3.222 V**. Fit 0.1% low-drift resistors. Keep the feedback trace short, connect the exposed pad to a ground plane and check effective capacitance at C16 and C17 under bias.

The estimated static range is **3.176–3.268 V** through 85 °C junction temperature. This includes ±1% regulator accuracy, opposite resistor tolerance extremes, 100 nA feedback current in either direction and 7.5 mV line variation. Keep the input at U3 pin 6 above 3.722 V after D51 and cable losses for the line specification. The 500 mA rating applies to the logic rail. The rocker coils draw from +5V separately.

Check the remaining margin on the bench. The estimate excludes resistor drift, load changes, trace losses and transients. TI gives typical load regulation of 30 mV/A and allows ±1.5% regulator error above 85 °C through 125 °C. Measure U1 pins 61 and 68 against the **3.135 V minimum** for VREG_AVDD and USB_OTP_VDD. R35 drops about 7.3 mV at the 220 µA USB boot idle current in Table 1693. This leaves about 34 mV at pin 61 at the estimated low end, before additional losses or transients. Check J7 pin 2 against the TFT’s **3.3 V maximum**, including at light load and during shutdown.

Both halves use FT pads on GP0 and GP1. The [RP2350 data sheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) gives a 2.0 V minimum high input, 0.8 V maximum low input and 2.62 V minimum high output at nominal 3.3 V I/O. See tables 1683, 1688 and 1693 for logic levels, supply ranges and example currents. Verify UART levels at both receivers with the actual rails, cable and ground drop under load.

### Core supply and boot

Both halves use the 1.1 V buck converter in U1. See [RP2350 §6.3.8, Figures 25–27](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf#page=411) and the [RP2350B Minimal KiCad design](https://pip.raspberrypi.com/categories/1214-rp2350). U3 feeds VIN (pin 64) directly and VREG_AVDD (pin 61) through the 33 Ω R35 and 4.7 µF C40 filter. L3 connects LX (pin 63) to +1V1, which supplies DVDD pins 10, 32 and 51. The marked end of [Abracon AOTA-B201610S3R3-101-T](https://abracon.com/datasheets/AOTA-B201610S3R3-101-T.pdf#page=4) goes to **+1V1**. Match the white dot to the silkscreen. Reversing L3 can affect regulation under load.

C10, C28, C29 and C40 use [Samsung CL05A475MP5NRNC](https://jlcpcb.com/partdetail/24469-CL05A475MP5NRNC/C23733) on both halves (0402, 4.7 µF ±20%, 10 V, X5R). [Samsung’s typical curves](https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL05A475MP5NRNC_Char.pdf) suggest roughly 4 µF at 1.1 V and 2 µF at 3.3 V. Typical ESR is a few milliohms around 1 MHz. These curves give no worst-case guarantee. In particular, C28 alone cannot guarantee 4.7 µF under bias. [Raspberry Pi’s guide leaves derating open](https://github.com/raspberrypi/pico-feedback/issues/492). Before release, check input ripple and DVDD during startup and load steps on both supplies. Allow for more local input capacitance if needed.

The boards are still unrouted. Preserve these features when routing the buck.

- Keep LX short on the top layer. The 0.62 mm gaps in C28 (input) and C29 (output) leave room for a 0.20 mm trace with at least 0.20 mm clearance on each side. Keep extra top copper away from LX and preserve the In1.Cu keepout below LX and L3.
- Keep the C28 and C29 returns tight to PGND (pin 62). Connect the high-current return to the exposed pad through one pair of adjacent ground vias. Give C40 its own short ground return and keep VREG_AVDD away from LX.
- Sense the output at C29 with a separate trace to FB (pin 65) clear of LX. Keep the second 4.7 µF capacitor C10 by DVDD pin 32 on the opposite edge. Check effective capacitance under bias and parasitics against §6.3.8.2.

For bring-up, check the following on each half.

- Leave the buck enabled at its 1.1 V reset setting. **Do not flash older firmware that sets `VREG.HIZ`.** It would disconnect the core supply.
- Check cold start, brownout recovery and load steps. Verify 1.05–1.16 V steady-state DVDD and keep the buck load within 200 mA. Measure U3 temperature and input current with the display, haptics and USB active. Recheck USB suspend current.
- U2 uses [PUYA PY25Q32HB](https://www.puyasemi.com/download_path/%E6%95%B0%E6%8D%AE%E6%89%8B%E5%86%8C/Flash/PY25Q32HB_Datasheet_V1.5.pdf) in a 208 mil SOIC-8. Configure 4 MiB. Start with standard SPI reads (03h, at most 55 MHz). Confirm JEDEC ID 85 20 16, preserve protection bits and verify QE (S9, bit 1 of the 35h status read) before enabling quad reads. Test cold start, brownout recovery, BOOTSEL, erase and write.
- Y1 uses [Abracon ABM8-272-T3](https://abracon.com/datasheets/ABM8-272-T3.pdf). The [reference circuit](https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf#page=14) uses 15 pF C0G capacitors and 1 kΩ R5. Verify crystal startup and drive across temperature, especially on the left at 3.22 V. Adjust R5 if needed.

## GPIO map

Each half scans five rows and six columns. SW1–24 fill four staggered rows of six. In the fifth row, SW25–28 take 1u caps. **SW29 is a 1.75u Space key on both halves**, and left SW19 is a 1.75u Shift. Each uses one centered MX switch without a stabilizer. Both SW29 keys connect to ROW4/COL4 (GP8/GP13) through D29. Shift stays on ROW3/COL0 through D19. ROW4/COL5 is empty on both sides. SW30 operates the independent PTT gate. SW52–54 connect directly to the right MCU.

Drive one row low at a time, leave inactive rows high impedance and read pulled-up columns. The cathode stripe on each 1N4148W faces its row. Key references count from the outside inward on both halves.

| GPIO | Left | Right |
| --- | --- | --- |
| 0, 1 | UART0 TX, RX | UART0 TX, RX |
| 2, 3 | Spare | SW53 right click, SW54 middle click |
| 4–8 | ROW0–4 | ROW0–4 |
| 9–14 | COL0–5 | COL0–5 |
| 15 | 10 kΩ pull-up for side identification | 10 kΩ pull-down and motor STBY |
| 16–19 | TFT reset, CS_N, SPI0 SCK, MOSI | Trackpad I²C0 SDA, SCL, PAD_RDY_N (INT), spare |
| 20 | TFT data/command | SW52 left click |
| 21, 22 | TFT backlight, display power enable | Motor phase U, V PWM |
| 23 | Spare | Motor phase W PWM |
| 24–27 | Spare | Encoder SPI1 MISO, CS_N, SCK, MOSI |
| 28, 29 | Rocker RESET, SET | Rocker RESET, SET |
| 30, 31 | Spare | USB PD SDA, SCL |
| 32, 33 | Spare | Gated PDM_A and PDM_B inputs |
| 34, 35 | Spare | PDM_CLK output and PTT_N sense |
| 36–42 | Spare | Spare |
| 43 | Spare | Protected input divided by two |
| 44–47 | Spare | Spare |

Read GP15 with pulls disabled before assigning its output role. Keep it low on the right until motor initialization. Disable right GP43 pulls before sampling the ADC. The right controller can use [hardware I²C1 on GP30 and GP31](https://github.com/raspberrypi/pico-sdk/blob/master/src/rp2_common/hardware_gpio/include/hardware/gpio.h) for U7.

## Push to talk and beamforming

The [voice schematic](schematics/right.pdf#page=4) places **SW30 one key pitch left of Y**. It uses a normal MX switch and the same underside socket as the other keys. There is no D30 or row/column connection. A matrix scan cannot open the microphone path.

| Signal | Electrical path |
| --- | --- |
| Physical switch | R61 holds TALK_SW_N high. SW30 pulls it to ground when pressed. |
| Gate control | U19A drives MIC_OE_N on U20 and U21. R62 pulls the enables high if undriven. Neither net reaches an MCU pin. |
| State indication | U19B feeds GP35 through 1 kΩ R63. Configure GP35 as an active-low input. |
| Clock | GP34 drives both microphones through R60. No switch or gate interrupts CLK. |
| Inner channel | MIC1 DOUT passes through U22A and U20 to GP32. R66 holds the MCU input low when muted. |
| Outer channel | MIC2 DOUT passes through U22B and U21 to GP33. R67 holds the MCU input low when muted. |

The two [MSM261DGT003 microphones](https://dfimg.dfrobot.com/5d57611a3416442fa39bffca/wiki/d2c58ceeebf0ab6a527b0c37c0ef525e.pdf#page=7) use **separate data lines**. Both LR pins are grounded so they report the same low clock phase. Each DOUT floats during the other half-cycle. R64 and R65 bias those nodes low. [U22’s Schmitt inputs](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf) condition slow transitions before the [tri-state buffers](https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf). Keep raw data short and separate from the gated nets, USB, motor phases and flag pulses. Keep the clock return plane continuous.

The 4 × 2 mm packages sit 1.10 mm left of their port centers. Use the six-pad MSM261DGT003 footprint and the [updated gasket](../case/right/mic-gasket.svg). Each microphone has 100 nF and 10 µF bypass capacitors. Recheck startup, inrush and the 3.3 V rail with this extra 18 µF nominal bulk capacitance. The [capture firmware](../firmware/audio/README.md) discards the first 31 ms after clock start or resume.

While the USB device is configured and awake, PTT release leaves power and clock running. The buffers disconnect both outputs independently of firmware. Audio remains present on the microphone side. The [bench firmware](../firmware/audio/README.md) clears capture history and returns PCM zeros on release. A stream of low PDM bits would decode as a large DC offset. Hardware gating cannot recall any samples already sent to USB or stored by the host.

The [top ports](../case/README.md#push-to-talk-and-microphones) are at (55, 10) and (95, 10) mm. Seal the two paths separately. A 40 mm baseline gives about 117 µs maximum delay in air. The example uses fractional delay and averaging, initially aimed perpendicular to the baseline. Two microphones cannot distinguish front from back. Expect ambiguous directions above roughly 4.3 kHz. Calibrate channel gain and steering for the actual desk angle and speaker position.

Before routing or production, validate the following on a test fixture.

1. Check both raw logic levels against U22 thresholds at the intended 3.3 V, loading and temperature. DS-042 specifies typical test conditions of 1.8 V and 2.4 MHz. Measure the margins at 3.3 V and 2.048 MHz. Measure both clock edges and data setup at GP32 and GP33.
2. With the clock running, probe each raw and gated pair while pressing and releasing SW30. Verify idle lows, boot behavior, bounce, immediate hardware blocking, and the last USB packet after release.
3. Test the final foam seals, response near the top of the speech band and noise from the keys, motor and flags. Compare gain and phase before applying the steering delay.

## Fixed left display

The [HS32B01A, JLCPCB C19632786](https://jlcpcb.com/partdetail/HS-HS32B01A/C19632786) mounts in landscape with **320 × 240 pixels**. The [left display sheet](schematics/left.pdf#page=5) connects J7 to the ten-pin **CN2** port. [LCSC lists SPI and ST7789](https://www.lcsc.com/product-detail/C19632786.html). The [module drawing, schematic and pin table on pages 5–8](https://datasheet.lcsc.com/datasheet/pdf/798806118a92f0706b77a84ff597984b.pdf?productCode=C19632786#page=5) distinguish CN2 from the 24-pin parallel CN1 described on page 4. Set the module’s M0, M1 and M2 straps to **low, high, high** for four-wire SPI. Leave CN1 empty.

Verify the supplied module’s straps, pin order, controller and initialization sequence before routing. Page 4 names ST7789, while page 10 refers to ILI9341. Use a sample to confirm the driver, SPI timing, landscape rotation and RGB order. The [Pip preview](../preview/README.md) produces 153,600 bytes per RGB565 frame. Send events over UART and draw locally on the left.

| J7 → CN2 | Module signal | Left controller |
| ---: | --- | --- |
| 1 | GND | Ground, square pad at the rear |
| 2 | VCC | LCD_VCC from U12, C41 bypass |
| 3 | SCL | GP18, SPI0 clock |
| 4 | SDA | GP19, SPI0 MOSI, write only |
| 5 | RES | GP16 through 330 Ω R25, active low |
| 6 | DC | GP20, low for commands and high for data |
| 7 | CS | GP17, active low, R23 pulls up to LCD_VCC |
| 8 | BLK | GP21, high enables the onboard backlight switch |
| 9, 10 | FSO, FCS | Open for the standard module without font ROM |

### Power and startup

[U12, a TPS22917DBV](https://www.ti.com/lit/ds/symlink/tps22917.pdf#page=4), switches the [3.22 V logic rail](#left-logic-supply) to the entire display. R24 pulls GP22 low at reset. C43 between CT and VIN slows the ramp. R26 sets the discharge rate with U12’s internal resistance. Allow **80 mA for the LEDs plus the uncharacterized logic current** when calculating the split cable and U3 loads. Measure inrush, brightness, U3 temperature and rail droop with the motor and flags operating within their budgets.

1. With U12 off, leave display signals low or high impedance with pulls disabled. Driving high may backfeed the module.
2. Wait for a power grant from the right half. Hold RES and BLK low and leave CS high impedance. Raise GP22 and let LCD_VCC settle. R23 holds the display deselected.
3. Drive CS high, complete the reset and initialization sequence, then raise BLK. Confirm the backlight current and PWM response on the sample.
4. On suspend, link timeout or loss of the power grant, blank the display, stop transfers, return the signals to their unpowered states and lower GP22.

### Mounting

The 89.4 × 56 mm carrier centers at (78, 2) mm. Its 64.8 × 48.6 mm active area centers near (80.95, 2) mm. Both rectangles are on the left PCB’s Dwgs.User layer. The active-area offset and CN2 row center at (35.3, 2) mm are estimates from the drawing. Measure both on the actual module. Check the 83.4 × 50 mm mounting pattern against H2 and H10–12.

Use a [XFCN PZ254V-11-10P](https://jlcpcb.com/partdetail/C492409) straight 2.54 mm strip at J7. Seat the insulator on the controller and fit the four 5.8 mm spacers before soldering both ends. The 1.2 mm carrier sits at 15.2 mm above the desk, leaving 1.6 mm of each upper post above the carrier. Keep solder within another 0.2 mm. The [left BOM](bom/left.csv) lists the display separately as LCD1. Inspect the joints and verify clearance around the flex socket, link connector and fascia before closing the case.

## Fixed right trackpad

The [right thumb controls](schematics/right.pdf#page=6) connect to a [54 × 50 mm four-layer PCB](../keyboard/touchpad/touchpad.kicad_pcb) centered at (3, 115) mm. Both KiCad boards share the right-hand datum. The controller and passives sit on the underside along the rear margin, clear of the electrodes. One [XFCN PZ254V-21-05-A60-1500 strip](https://jlcpcb.com/partdetail/XFCN-PZ254V_21_05_A601500/C46971099) passes through both boards. J8 on the [right BOM](bom/right.csv) accounts for this part. J1 and the printed electrodes E1 are omitted from the [trackpad BOM](bom/touchpad.csv).

| Right J8 → trackpad J1 | Signal | Right controller | Trackpad |
| ---: | --- | --- | --- |
| 1 | GND | Ground | Ground, square pad at the left |
| 2 | +3V3 | U3 output | U1 pin 17, C1 and C2 |
| 3 | PAD_SDA | GP16 | U1 pin 12, R2 |
| 4 | PAD_SCL | GP17 | U1 pin 11, R1 |
| 5 | PAD_RDY_N | GP18 | U1 pin 8 (INT), R3 |

### Assembly

1. Fit the short 3 mm tails of J8 through the right controller. Seat the 6 mm tall double insulator on top with the 6 mm posts pointing up. Pin 1 is at (7.92, 93.5) mm. The five 2.54 mm pitch holes run left to right. The stock KiCad header model illustrates pitch and orientation only.
2. Fit four 8.2 mm spacers between the PCBs. Align H13–16 on the right board with H1–4 on the trackpad, respectively. Use low-head M2 screws on the 48 × 44 mm pattern. Leave a 5 mm diameter seat around each unplated hole clear of copper and components on both boards.
3. Lower the 1.6 mm trackpad PCB over the posts onto the spacers. The posts extend 2.2 mm above the upper board. Trim them and solder both ends with the boards parallel. Keep leads and fillets within 0.65 mm of the top surface for clearance under the fascia. Inspect the joints and verify continuity before fitting the fascia.
4. Bond the 44 × 38 × 2 mm dielectric cover to the solder mask using a continuous 0.1 mm adhesive layer without air gaps. The electrode plane is 19.2 mm above the desk and the touch surface is at 21.3 mm.

### Sensor and firmware

The [MTCH6102-I/MV circuit](schematics/touchpad.pdf) tracks **one finger** by measuring the self-capacitance of seven columns and six rows. The [Microchip reference circuit](https://ww1.microchip.com/downloads/en/DeviceDoc/40001750A.pdf#page=6) uses 1.8 kΩ pull-ups on SCL and SDA, 4.7 kΩ on the active-low INT output and 20 kΩ on RESET. C1 is the 100 nF bypass by pins 16 and 17. C2 provides 10 µF bulk capacitance. Check effective capacitance under bias. The 4 × 4 mm UQFN has a different [pinout](https://ww1.microchip.com/downloads/en/DeviceDoc/40001750A.pdf#page=5) from the SSOP version. Check the center pad and stencil against the [Microchip land drawing](https://ww1.microchip.com/downloads/en/DeviceDoc/40001750A.pdf#page=41) before release.

E1 contains 97 full and clipped diamond lands. The **42 × 36 mm copper field** centers at (3, 116) mm. Its outer sensing centers span 36 × 30 mm. The pitch is 6 mm with a 0.30 mm diagonal gap. Each island has a net assignment and still needs routing. Connect each row and column separately. A four-layer keepout blocks copper pours behind the field. Keep switching traces clear when routing. Test with the [insulating overlay](https://ww1.microchip.com/downloads/en/DeviceDoc/40001750A.pdf#page=10) bonded, including during tuning.

Use the 7-bit I²C address **0x25**. The electrode order is RX0–6 from left to right and RX7–12 from rear to front. Leave RX13 and RX14 open. The factory configuration expects nine columns, so [set the layout at startup](https://ww1.microchip.com/downloads/en/DeviceDoc/40001750A.pdf#page=26) before reporting motion.

1. Enter standby by writing 0 to MODE (0x05). Write 7 to 0x20 and 6 to 0x21. Set CFG in CMD (0x04, bit 5) and let the controller establish its baseline with the surface clear.
2. Select touch mode (MODE = 2) or touch and gesture mode (MODE = 3). Read [touch registers 0x10–0x13](https://ww1.microchip.com/downloads/en/DeviceDoc/40001750A.pdf#page=28) together when INT falls. A register read or the next frame releases INT. Poll if an edge is missed.
3. Check the touch bit before using the [448 × 384 coordinate range](https://ww1.microchip.com/downloads/en/DeviceDoc/40001750A.pdf#page=11). Verify direction, edge response, lift-off and false touches during motor and rocker activity.

### Click switches

The two buttons on H’s row place **left click beside H** and **right click one more pitch to the left**. Middle click is beside N. All three use a [Panasonic EVQP2P02W](https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evqp2p02w). Face the shield tab toward the rear edge. Route all three lands numbered 2 to ground, including the tab. Check that each plunger leaves its switch open at rest and releases after the nominal 0.25 mm stroke.

| Switch | Action | Center (mm) | Input | Pull-up and filter |
| --- | --- | --- | --- | --- |
| SW52 | Left click | (25.225, 65.1) | GP20 · LEFT_N | R53, C55 |
| SW53 | Right click | (6.175, 65.1) | GP2 · RIGHT_N | R54, C56 |
| SW54 | Middle click | (34.75, 84.15) | GP3 · MIDDLE_N | R55, C57 |

Closing a switch grounds its input and draws 0.33 mA through 10 kΩ. Each 10 nF capacitor gives a release time constant of 100 µs. Debounce both edges in firmware and measure actual bounce on the assembled buttons.

## Firmware and mechanical validation

The [standalone UAC2 example](../firmware/audio/README.md) exercises the right audio path only. USB HID, power budgeting, key scanning, pointing, display and motor control, flag pulses and UART communication between halves have no integrated firmware.

The [fixed knob](../case/knob/README.md) uses an [STSPIN233](https://www.st.com/resource/en/datasheet/stspin233.pdf) and [AS5047P](https://datasheet.lcsc.com/datasheet/pdf/f756e23b78f013a17a23aa4fb991cabd.pdf?productCode=C55112284). U9 uses a 3.3 V supply on both pins 11 and 12. Read 14-bit angle via SPI1 (0x3FFF compensated, 0x3FFE raw). Discard the first pipelined response. Check parity, error flags, DIAAGC (0x3FFC) and MAG (0x3FFD) before enabling torque. Verify 35–70 mT throughout rotation.

U8 drives the three motor phases through J6 pins 1–3 (U, V, W) in voltage mode with grounded sense returns. It has no closed-loop phase-current sensing. Start with equal duties and low drive, calibrate electrical zero, phase order and pole pairs, then check field diagnostics and SPI errors. Test the actual [ROB-20441 motor](https://cdn.sparkfun.com/assets/e/b/2/8/3/OT-EM3215_DC_Brushless_Gimbal_Motor_3_Phase_Datasheet.pdf) at the available voltage, below its specified 6–8 V operating range. Measure braking and hand-driven regeneration on the local rail because D50 blocks current returning to the input. Verify the need for a clamp, additional capacitance or current sensing before routing.

Firmware can set equally spaced volume detents or two stable positions by changing the target torque as a function of angle. Limit drive, temperature and stall time. Disable on loss of the PD budget, stale angle data, encoder faults or watchdog expiry. Neither torque nor timing has been measured.

The [rocker](../case/rocker/README.md) sits at (15, 2) mm on the left and at (39, −6) mm on the right. The left rocker runs front to back alongside the TFT, with L1 toward the operator. The right rocker runs left to right. Each half uses two opposed [Sunltech SLP0810R-102MTT](https://datasheet.lcsc.com/datasheet/pdf/4b756dbd54e165f40c57e50071dd33fe.pdf?productCode=C364093) 1 mH coils, a DRV8837 bridge and a 20 Ω, 1%, 2 W ballast resistor. Begin with brief 5 ms pulses on a current-limited test fixture. Return both inputs low. Verify opposite core polarities, operating air gap, reliable travel, audible impact, heating and retention with power removed. Treat the mechanism as experimental until those tests pass.
