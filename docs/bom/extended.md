# Extended parts in the INDEX bill of materials

**20 factory part numbers account for $39.25 in components and up to $61.40 in feeder fees.** Another 11 Extended numbers are hand-fitted and incur no JLCPCB feeder fees. All 73 capacitor placements use Basic parts.

The [cost estimate](cost.md) covers two populated copies of the joined board and one [hand kit](hand.csv). **Fit** counts parts installed in one keyboard. **Buy** includes minimum orders and loss allowances. Prices use the [17 December 2026 snapshot](prices-2026-12-17.csv). Totals use unrounded amounts.

## Factory assembly

Each row shows the component cost for both copies plus one $3.07 feeder allowance. The rows exclude setup, placement and X-ray. Removing a part may require a replacement or redesign, so the cost column is not a forecast of savings. References match the [left](left.csv), [right](right.csv) and [trackpad](touchpad.csv) boards.

| Part and JLC code | Location | Fit | Buy | Cost | Why this design uses it |
| --- | --- | ---: | ---: | ---: | --- |
| AS5047P-ATST [C55112284](https://jlcpcb.com/partdetail/C55112284) | Right U9 | 1 | 2 | $12.20 | Reads the knob magnet angle over SPI for motor control and virtual detents. A different encoder needs matching timing, magnet alignment and firmware. |
| RP2350B [C42415655](https://jlcpcb.com/partdetail/C42415655) | Both U1 | 2 | 4 | $8.17 | Scans keys and runs each half. The right uses GPIO32–35 for audio and GPIO43 for voltage sensing. A smaller MCU would require a new pin map, PCB and firmware. |
| MTCH6102-I/MV [C637766](https://jlcpcb.com/partdetail/C637766) | Pad U1 | 1 | 2 | $7.48 | Scans seven columns and six rows of capacitive electrodes and sends touch data over I²C. Changing controllers affects the electrode layout, calibration and driver. |
| MSM261DGT003 [C48227730](https://jlcpcb.com/partdetail/C48227730) | Right MIC1, MIC2 | 2 | 4 | $6.63 | Two PDM microphones provide separate channels for directional audio. Different port placement would affect the 40 mm spacing, gaskets and acoustic response. |
| ABM8-272-T3 [C20625731](https://jlcpcb.com/partdetail/C20625731) | Both Y1 | 2 | 5 | $5.04 | Provides the 12 MHz startup clock. Basic [C9002](https://jlcpcb.com/partdetail/C9002) specifies 20 pF and 80 Ω. The reference network assumes 10 pF and 50 Ω. Keep it until startup can be retested. |
| AOTA-B201610S3R3-101-T [C42411119](https://jlcpcb.com/partdetail/C42411119) | Both L3 | 2 | 5 | $5.03 | Stores energy for the 1.1 V buck. The [RP2350 design](../hardware.md#core-supply-and-boot) calls for a marked, shielded 3.3 µH part with the correct saturation behavior. The dot faces +1V1. |
| TPS22917DBVR [C2681320](https://jlcpcb.com/partdetail/C2681320) | Left U12 | 1 | 5 | $4.90 | Powers the entire TFT down, controls its supply ramp and discharges the rail. Switching only the backlight leaves the controller powered. |
| TPS259631DDAR [C2155778](https://jlcpcb.com/partdetail/C2155778) | Right U17 | 1 | 2 | $4.80 | Limits current and disconnects both halves outside the intended USB voltage window. A fuse alone would lose the voltage cutoffs and controlled startup. |
| TLV75801PDRVR [C2876308](https://jlcpcb.com/partdetail/C2876308) | Left U3 | 1 | 5 | $4.57 | Supplies the 3.22 V rail shared by the RP2350 and TFT. A fixed 3.3 V regulator leaves no positive tolerance margin at the display’s 3.3 V limit. |
| SN74LVC2G17DBVR [C10429](https://jlcpcb.com/partdetail/C10429) | Right U19, U22 | 2 | 8 | $4.50 | U19 separates push-to-talk gate control from MCU sensing. U22 conditions the two raw microphone signals before gating. Check input thresholds and timing for any substitute. |
| HUSB238_002DD [C7471904](https://jlcpcb.com/partdetail/C7471904) | Right U7 | 1 | 2 | $4.24 | Requests 5 V at 1.25 A and reports source capability over I²C. Passive USB-C pull-downs alone cannot negotiate the contract or report the available budget. |
| STSPIN233 [C2653468](https://jlcpcb.com/partdetail/C2653468) | Right U8 | 1 | 2 | $4.14 | Drives the haptic knob’s three motor phases from PWM. The flag driver has only one H-bridge and cannot drive this motor. |
| DRV8837DSGR [C39159](https://jlcpcb.com/partdetail/C39159) | Both U6 | 2 | 5 | $4.11 | Reverses the current through each magnetic flag’s coil pair for set and reset pulses. A single transistor cannot reverse the field. |
| RT0603BRD071K62L [C705742](https://jlcpcb.com/partdetail/C705742) | Left R28 | 1 | 20 | $3.77 | The 1.62 kΩ lower feedback resistor sets the divider ratio with R27. Its 0.1% tolerance limits output error. Hand-fitting the same part keeps the ratio. |
| SN74LVC1G125DBVR [C23654](https://jlcpcb.com/partdetail/C23654) | Right U20, U21 | 2 | 8 | $3.69 | Disconnects both microphone data lines when push-to-talk is released, independent of firmware. A dual buffer could replace both after checking enables and pinout, but both already share one feeder. |
| RT0603BRD077K87L [C861565](https://jlcpcb.com/partdetail/C861565) | Left R27 | 1 | 20 | $3.65 | The 7.87 kΩ upper feedback resistor sets the 3.22 V output with R28. Keep the 0.1% tolerance, including if hand-fitted. |
| AP2112K-3.3TRG1 [C23380830](https://jlcpcb.com/partdetail/C23380830) | Right U3 | 1 | 5 | $3.62 | Converts local +5 V to 3.3 V for the MCU, trackpad and peripherals. Basic [C5446](https://jlcpcb.com/partdetail/C5446) is a 200 mA three-pin device. Recheck peak load, dropout and layout before changing. |
| USBLC6-2SC6 [C2687116](https://jlcpcb.com/partdetail/C2687116) | Right U4 and both U5 | 3 | 10 | $3.55 | Protects USB D+/D− at U4 and both UART lines at each split connector. A replacement must match the pinout, clamps and USB line capacitance. |
| TYPE-C-31-M-12 [C165948](https://jlcpcb.com/partdetail/C165948) | Right J1 | 1 | 2 | $3.44 | Carries USB data and all input power. The opening, anchor holes, contact pattern and board edge match this receptacle. A generic USB-C part may require PCB and case changes. |
| 0603WAF270JT5E [C25190](https://jlcpcb.com/partdetail/C25190) | Right R1, R2, R60 | 3 | 20 | $3.10 | R1 and R2 provide the 27 Ω USB series resistance. R60 damps the microphone clock. Changing R60 alone saves no feeder. Check the Preferred status below. |

### Where to look for savings

- **Check C25190 first.** [JLCPCB](https://jlcpcb.com/partdetail/25933-0603WAF270JT5E/C25190) lists it as Extended. A [third-party index](https://lrks.github.io/jlcpcb-economic-parts/active.html) flags it as Preferred. [Economic assembly waives the fee for Preferred parts](https://jlcpcb.com/help/article/pcb-assembly-faqs). If the quote confirms this, the joined estimate falls from **$224.40 to $221.33** without changing a resistor.
- **R27 and R28 account for two feeder fees.** Hand-fitting the same 0603 parts could avoid $6.14 in fees before loose purchases and labor. Keep both at 0.1%. Under the [left rail assumptions](../hardware.md#left-logic-supply), using 1% at both positions widens the estimated static range from 3.176–3.268 V to 3.129–3.317 V. That crosses the RP2350 minimum and the TFT maximum.
- **Keep the clock and buck parts.** Changing Y1 or L3 puts startup and regulation back under review. The haptic encoder has the largest factory line cost, but it supplies the angle feedback for the knob.

## Hand assembly

These 81 placements use one [loose kit](loose-2026-12-17.csv) costing **$20.33**. Each row gives the cost of the purchased quantity for one finished keyboard. Changing these parts cannot reduce factory feeder fees.

| Part and JLC code | Location | Fit | Buy | Cost | Why this design uses it |
| --- | --- | ---: | ---: | ---: | --- |
| HS32B01A [C19632786](https://jlcpcb.com/partdetail/C19632786) | Left LCD1 | 1 | 1 | $8.88 | The 3.2″, 320 × 240 display defines the case window, mounting holes, CN2 wiring and supply limit. Another panel needs mechanical and driver checks. |
| CPG151101S11-16 [C41430893](https://jlcpcb.com/partdetail/C41430893) | Left SW1–29, right SW1–30 | 59 | 60 | $2.69 | Underside sockets make 58 matrix keys and push-to-talk hot-swappable. Hand soldering keeps factory reflow on one side. The MX switches are a separate purchase. |
| EVQP2P02W [C512395](https://jlcpcb.com/partdetail/C512395) | Right SW52–54 | 3 | 3 | $1.69 | Provides left, right and middle click. The case buttons depend on the switch height, travel and pad pattern. |
| RC2512FK-7W20RL [C2936637](https://jlcpcb.com/partdetail/C2936637) | Both R17 | 2 | 2 | $1.38 | Limits current through the flag coils. The 20 Ω, 2 W ballast must tolerate the drive pulses. Small signal resistors of the same resistance have different power ratings. |
| PY25Q32HB-SUH-IR [C22439000](https://jlcpcb.com/partdetail/C22439000) | Both U2 | 2 | 2 | $1.26 | Stores the firmware for each RP2350B. Another 4 MiB flash must fit the 208 mil SOIC-8 footprint and support the boot read mode and command set. |
| SM05B-GHS-TB(LF)(SN) [C189896](https://jlcpcb.com/partdetail/C189896) | Both J3 | 2 | 5 | $1.02 | Keyed five-pin connector for the split cable carrying power, UART and two grounds. Both halves, the cable and case openings must match. |
| PZ254V-21-05-A60-1500 [C46971099](https://jlcpcb.com/partdetail/C46971099) | Right J8 | 1 | 5 | $0.97 | Stacks the trackpad above the right PCB and carries power, I²C and interrupt. The budget uses [C5156621](README.md#hand-assembly) cut to five pins. Verify insulator and tail lengths. |
| SKRKAHE020 [C202388](https://jlcpcb.com/partdetail/C202388) | Both SW50, SW51 | 4 | 5 | $0.74 | Provides physical RESET and BOOT controls. Pads could replace the switches if tool-free access is unnecessary. The left still uses SWD for programming. |
| PZ254V-11-10P [C492409](https://jlcpcb.com/partdetail/C492409) | Left J7 | 1 | 10 | $0.61 | Connects the display’s ten-pin CN2 to the left board. Use a matching 2.54 mm strip with the right post length for the display spacers. |
| SLP0810R-102MTT [C364093](https://jlcpcb.com/partdetail/C364093) | Both L1, L2 | 4 | 5 | $0.55 | Two opposed 1 mH coils actuate each magnetic flag. Core position and field strength matter. These are separate from the buck inductors. |
| PMEG2010AEH,115 [C110921](https://jlcpcb.com/partdetail/C110921) | Left D51, right D50 | 2 | 5 | $0.54 | Blocks reverse current from each local +5 V rail into the split feed, including motor regeneration on the right. Check forward drop and surge rating before substituting. |
