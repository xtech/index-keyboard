# INDEX parts and sourcing

[Combined BOM](combined.csv) · [Left](left.csv) · [Right](right.csv) · [Trackpad](touchpad.csv) · [Part selections](../../keyboard/parts.csv)

One keyboard uses **283 installed items across 58 part numbers**. The combined list gives quantities per board and per keyboard. Each board CSV also gives the schematic references, values and footprints. `JLC` identifies the JLCPCB listing and `MPN` identifies the manufacturer part number.

| Board | Items | Included |
| --- | ---: | --- |
| Left | 114 | 29 sockets, [HS32B01A display](https://jlcpcb.com/partdetail/C19632786) and J7 |
| Right | 162 | 30 sockets including PTT, three click switches, J8, motor driver, encoder, microphones and hardware gate |
| Trackpad | 7 | [MTCH6102](https://jlcpcb.com/partdetail/C637766) and passives |

The boards are unrouted. Use these purchasing lists for design review. The [CI artifacts](../../CONTRIBUTING.md#kicad-ci) provide separate assembly BOMs, component placement lists (CPLs) and Gerber ZIPs for each board.

## Assembly notes

- SW1–29 on each half and right SW30 use underside HanElectricity sockets. The footprint origin is the top switch axis. The CI placement file uses the bottom layer and rotates the local offset (−0.635, −3.81) mm by each footprint angle in KiCad’s top view. Confirm pickup point, orientation and holes in the assembler’s preview, including both angled thumb keys.
- Fit LCD1 by hand to J7 on spacers. It has no separate board footprint. Solder the J8 strip through both the right and trackpad PCBs. The upper J1 is the other end of the same strip. See the [assembly instructions](../../case/README.md#left-display) for clearance and trimming.
- Leave both J2 debug headers empty. The holes, printed E1 electrodes and right J6 motor wire pads require no part. The [dial motor](../../case/knob/README.md), 59 MX switches, keycaps, cables, magnets, [two foam seals](../../case/right/mic-gasket.svg), printed parts, covers, adhesives and fasteners are separate purchases.
- Match the manufacturer and JLC number, even when several suppliers use the same value. Right U4 and both U5 devices use the [UMW USBLC6-2SC6](https://www.umw-ic.com/static/pdf/11154cb83b537a74e5feca7846c16027.pdf). The [right AP2112K](https://datasheet.lcsc.com/datasheet/pdf/6334215d19505e864d16d9e12e383172.pdf?productCode=C23380830) comes from TECH PUBLIC.
- Keep the top ports of [MIC1 and MIC2](https://jlcpcb.com/partdetail/C2688664) clear during placement, reflow and cleaning. Fit [foam seals](../../case/README.md#push-to-talk-and-microphones) after inspection.

## Check stock

Normal checks and exports run offline. To request current prices and stock for one keyboard, run this from the repository root. Change `--sets` to check a different quantity.

```sh
python3 keyboard/tools/check.py --no-kicad --refresh-stock --sets 1
```

The check sends only part numbers to public JLCPCB listings. It verifies the manufacturer part numbers, positive prices, inventory and per-board placement allowances. It writes `build/checks/stock.csv` only after all listings pass. Check `CheckedUTC` before using a report. A failed lookup leaves the last successful report in place.

Omit `--refresh-stock` and keep `--sets` to check a different quantity against that local report. `Qty` and `SetUSD` describe one keyboard. The estimate for separate board orders applies each placement minimum and feeder loss separately. It excludes price breaks, PCB costs, assembly, fees, shipping, tax and hardware sourced separately. Confirm availability and final pricing at checkout.

To change a selected part, check its pinout, land pattern, ratings and case fit. Edit [parts.csv](../../keyboard/parts.csv) and [regenerate the sheets, boards and BOMs](../../CONTRIBUTING.md#regeneration). The KiCad symbols store `JLC` and `MPN` as hidden fields.
