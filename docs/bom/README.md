# INDEX parts and sourcing

[One-keyboard cost and panel comparison](cost.md) · [Extended parts review](extended.md) · [Hand assembly](hand.csv) · [Loose shopping list](loose-2026-12-17.csv) · [Combined BOM](combined.csv) · [Left](left.csv) · [Right](right.csv) · [Trackpad](touchpad.csv) · [Part selections](../../keyboard/parts.csv)

**Review only.** All three boards are unrouted. The [joined PCB](../../keyboard/joined/README.md) combines both halves and the flipped trackpad on four layers. The [cost estimate](cost.md) is about $224 if JLCPCB accepts the outline as one Economic job, or $314 for three separate jobs. Both include five bare copies per job, two assembled copies and one hand kit. Shipping, tax and other hardware are extra.

| Board | Standalone reflow side | Basic placements | Extended placements | Hand-fitted | Installed |
| --- | --- | ---: | ---: | ---: | ---: |
| Left | Top | 67 | 9 | 39 | 115 |
| Right | Top | 103 | 21 | 42 | 166 |
| Trackpad | Bottom | 6 | 1 | 0 | 7 |
| **One keyboard** | | **176** | **31** | **81** | **288** |

The 60 distinct part numbers include 49 factory codes and 11 hand codes. All 73 capacitors use Basic parts. The [Extended parts review](extended.md) explains the 20 factory codes and 11 hand codes. Each board CSV gives the references, values and footprints. `JLC` identifies the assembly listing and `MPN` identifies the manufacturer part number.

## Factory assembly

**If the calculator flags unsupported PCB specs**, check **Surface Finish** first. Choose **LeadFree HASL** explicitly if the form defaults to OSP. Then click **Economic PCBA**. Changing the finish can leave Standard selected. Confirm the price breakdown says Economic. The [supported combinations](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) include lead-free HASL for this board. The Gerber ZIP does not select the finish.

**Joined order.** Extract `JLCPCB.zip` once. The inner `joined-JLCPCB.zip` covers the **320 × 194.5 mm** board. Choose **Top only** for all 207 placements, including the seven on the flipped touchpad. Use the joined BOM and CPL. Select white silkscreen on green. Follow the [cut guide](../../keyboard/joined/README.md#cut-location). Declare the three circuits and confirm single-board eligibility. The 320 mm width exceeds the 250 mm panel limit. The right rail instructions in steps 4 and 5 apply only to separate boards.

**Check L3 orientation.** Fit [Abracon C42411119](https://jlcpcb.com/partdetail/C42411119) on each half. The white dot must match the silkscreen on the +1V1 end. In the top view it sits at the lower left on each standalone board. On the joined board it sits at the lower left of LL3 and upper left of RL3. KiBot already applies the 180° correction for the supplier footprint. Verify both dots in the assembly preview before ordering.

**Separate orders.** Use the `left`, `right` and `touchpad` folders in `kibot-outputs` if separate orders are needed. The right Gerber measures **188 × 181 mm** including its removable rear rail. A quote showing **188 × 191 mm** is consistent with the [two 5 mm tooling rails added by Standard PCBA](https://jlcpcb.com/help/article/common-pcba-after-sales-issues-and-faq). Check the assembly selection before changing dimensions. Keep the original outline.

1. After routing and validation, regenerate the [CI outputs](../../CONTRIBUTING.md#kicad-ci). Use each board's matching Gerber ZIP, `_bom_jlc.csv` and `_cpl_jlc.csv`. The placement file, assembly BOM and paste layers exclude hand parts. Keep the full purchasing list and hand list out of the assembly upload.
2. Quote four-layer 1.6 mm FR-4, green solder mask, 1 oz outer and 0.5 oz inner copper, plugged vias, 0.30 mm via drill, LeadFree HASL and one assembly side as above. Verify the [Economic limits](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) for 0402 passives, 0.4 mm pitch ICs and the final board options. Check stock again.
3. Review pin 1, diode polarity, pickup points, rotation and touchpad orientation in the assembler's preview. The controller goes on top in the joined job and underneath in a standalone order. Check J1 USB-C and its four through-hole shield anchors. Finish those joints by hand if omitted. Keep pickup suction clear of the two [microphone ports](https://jlcpcb.com/partdetail/MEMS-MSM261DGT003/C48227730).
4. Confirm the right board's removable rear rail against the [2.5 mm body clearance rule](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service). J1 sits 7.65 mm from the outside handling edge but only 0.65 mm from the routed slot. Obtain approval of that detail before ordering. If the slot counts as an edge, revise the rail to leave solid material behind J1 and repeat the manufacturing checks. The left and trackpad boards have at least 5.75 and 2.52 mm respectively from reflow courtyards to the outline.
5. The right manufacturing copy is 188 × 181 mm. Support the PCB while separating the two perforated tabs of the 5 mm rail across its 2 mm slot. Trim the tabs to the 188 × 174 mm finished profile before fitting the case. Protect the microphone ports. [DS-042](https://dfimg.dfrobot.com/5d57611a3416442fa39bffca/wiki/d2c58ceeebf0ab6a527b0c37c0ef525e.pdf#page=10) prohibits washing or brushing the reflowed board and applying pressure or suction to a port.

## Hand assembly

Use the exported `joined-hand.csv` for the joined layout or [hand.csv](hand.csv) for separate halves. Both cover **one set**. Add the L, R or T prefix to the references below when working on the joined board. Buy loose components separately. JLCPCB's assembly prices do not cover loose delivery. Inspect parts and solder joints before stacking the boards.

- Start with SOIC-8 U2 (1.27 mm pitch), J3 (1.25 mm JST GH), R17 (20 Ω, 1%, 2 W), D51 on the left and D50 on the right, RESET/BOOT and the three right click switches. Check flash pin 1 and diode orientation. Fit both pairs of rocker coils. The factory fits all fine-pitch and exposed-pad devices, 0402/0603 passives, crystals and the USB-C connector.
- Fit the underside HanElectricity sockets at SW1–29 on each half and right SW30. Check the two angled thumb keys and all 118 joints before inserting switches. Leave both J2 debug headers empty.
- Fit [LCD1](https://jlcpcb.com/partdetail/C19632786) on J7 and spacers. It has no separate board footprint. Solder a single J8 strip through the right PCB and the trackpad J1 holes. Follow the [stacking and trimming instructions](../../case/README.md#left-display).
- The specified [XFCN J8](https://jlcpcb.com/partdetail/XFCN-PZ254V_21_05_A601500/C46971099) lacked a verified loose quote. The budget allows five [ZHOURI C5156621 strips](https://www.lcsc.com/product-detail/Pin-Headers_ZHOURI-2-54-1-40L-15MM_C5156621.html). Cut one to five positions. Its 2.54 mm insulator and 9.5 mm posts give 12.04 mm above the board versus 12 mm for XFCN. Both specify 3 mm tails. Dry-fit for pin width, seating and clearance with the 8.2 mm spacers before soldering.
- The printed E1 electrodes and right J6 motor wire pads require no part. Buy the [dial motor](../../case/knob/README.md), [Blue switches](#blue-switches), keycaps, cables, magnets, [two foam seals](../../case/right/mic-gasket.svg), printed parts, covers, adhesives and fasteners separately.
- Match the manufacturer and JLC number, even when several suppliers use the same value. Right U4 and both U5 devices use the [UMW USBLC6-2SC6](https://www.umw-ic.com/static/pdf/11154cb83b537a74e5feca7846c16027.pdf). The [right AP2112K](https://datasheet.lcsc.com/datasheet/pdf/6334215d19505e864d16d9e12e383172.pdf?productCode=C23380830) comes from TECH PUBLIC.

## Blue switches

Buy **60 [HanElectricity CPG151101D13 Blue switches from LCSC](https://www.lcsc.com/product-detail/C49234235.html)** for one keyboard. Fit 29 on the left and 30 on the right, including push-to-talk. Keep one spare. At the listed 50+ price of $0.0854 each, budget $5.12 before shipping and tax, separate from the PCB and hand kit estimates.

[JLCPCB C49234235](https://jlcpcb.com/partdetail/HanElectricity-CPG151101D13/C49234235) is assembly inventory only. Keep the switches off the factory BOM and placement list. Solder the C41430893 hot-swap sockets underneath, then plug the switches in from above.

The [manufacturer drawing on page 8](https://atta.szlcsc.com/upload/public/pdf/source/20250618/D1C12809F8EDF275373534C56A4C291D.pdf#page=8) specifies a clicky MX stem, 50 ± 10 gf operating force, 2.2 mm nominal pretravel and 4 mm total travel. The 13.95 ± 0.05 mm housing can use the full 14 mm plate opening. Test one switch in the printed plate before fitting the rest.

## Check stock

Normal checks and exports run offline. Run the following from the repository root to verify listed prices and availability for two sets.

```sh
python3 keyboard/tools/check.py --no-kicad --refresh-stock --sets 2
python3 keyboard/tools/cost.py --prices build/checks/stock.csv
```

The check sends only part numbers to public JLCPCB listings. It verifies manufacturer part numbers, positive prices, inventory, placement allowances and factory part eligibility for Economic assembly. It writes `build/checks/stock.csv` only after all listings pass. Check `CheckedUTC` before using a report. A failed lookup leaves the last successful report in place.

Omit `--refresh-stock` and keep `--sets` to test another quantity against the saved report. The stock report covers every listed item including hand parts. Its `Qty` and `SetUSD` describe one keyboard. Use the separate cost calculator for the actual purchasing split, fees and minimum quantities.

To change a selected part, check its pinout, land pattern, ratings and case fit. Edit [parts.csv](../../keyboard/parts.csv) and [regenerate the sheets, boards and BOMs](../../CONTRIBUTING.md#regeneration). The KiCad symbols store `JLC`, `MPN` and hand assembly designations as hidden fields.
