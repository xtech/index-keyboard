# Cost to finish one INDEX keyboard

**Budget $224.40 for the [joined four-layer board](../../keyboard/joined/joined.kicad_pcb) if JLCPCB accepts it as one Economic job.** That covers $204.07 at JLCPCB and $20.33 in loose parts. Five copies are fabricated, two receive factory parts and one gets the hand-installed parts. The other populated copy is a spare. Freight, tax, cutting and non-PCB hardware are extra.

The joined layout saves **$89.88** against three separate four-layer jobs before cutting costs and any extra fees. **Confirm single-board eligibility first.** The outline exceeds JLCPCB's panel limit. The KiCad files still need routing, electrical checks and manufacturer review.

## Four-layer estimate

The [calculator](../../keyboard/tools/cost.py) uses the source board placements, [JLCPCB part prices](prices-2026-12-17.csv) and [loose part prices](loose-2026-12-17.csv). Prices are in USD as of 17 December 2026. Only the bare board dimensions and specifications were entered in the [public calculator](https://jlcpcb.com/quote). The assembly figures use [published fees](https://jlcpcb.com/help/article/pcb-assembly-price). No design files were uploaded.

| Cost for the run | All three joined | Halves joined, pad separate | Three separate |
| --- | ---: | ---: | ---: |
| Five bare copies per job | $70.00 | $81.70 | $111.90 |
| Setup and stencils | $9.71 | $19.42 | $29.13 |
| Extended feeder loads | $61.40 | $61.40 | $76.75 |
| Factory parts for two, including losses | $44.25 | $44.76 | $50.90 |
| SMT placement | $2.31 | $2.31 | $2.31 |
| X-ray allowance | $16.40 | $18.04 | $22.96 |
| **JLCPCB subtotal** | **$204.07** | **$227.63** | **$293.95** |
| One hand kit | $20.33 | $20.33 | $20.33 |
| **Total** | **$224.40** | **$247.96** | **$314.28** |
| Saving over three jobs | $89.88 | $66.32 | — |

The first column is the current bundle. The other columns compare alternative fabrication plans. Separate bare prices are $46.90 for the 145 × 181 mm left, $51.90 for the 188 × 181 mm right with handling rail and $13.10 for the 54 × 50 mm touchpad. Adding the pad to the previous 320 × 188 mm joined halves increases the bare price from $68.60 to $70.00 and saves **$23.56** overall by eliminating a second job.

### Quote settings

- Use five **four-layer** boards, green FR-4 TG135, white silkscreen, 1.6 mm, standard stackup, 1 oz outer and 0.5 oz inner copper. The regular Web Price assumes plugged vias and 0.30 mm minimum via drills. Requote if routing requires smaller holes.
- Select **LeadFree HASL**, then **Economic**, **Top Side** and **PCBA Qty 2** for the joined assembly. These settings worked in the [public demo](https://cart.jlcpcb.com/quote?fromDemo=yes). The default OSP finish disabled Economic in the earlier demo check. [JLCPCB's Economic specifications](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) allow the four-layer configuration. The demo cannot verify this board's outline.
- Confirm the final board dimensions. The **320 × 194.5 mm** bounding box is **622.4 cm²**, below the $57.46 assembly surcharge above 650 cm². Extra rails can change that calculation.

## Is one saw cut worthwhile?

The [joined layout](../../keyboard/joined/README.md) rotates the right half 90° clockwise and flips the touchpad into the space above it. This puts all factory placements on top. A 2 mm open gap separates the pad from the right half. The internal cutout follows the new left frame recess and leaves a 1.5 × 18 mm offcut beside USB-C. One straight vertical pass with a **1 mm kerf** separates all three from each other.

**Declare all three circuits and ask JLCPCB to review the outline.** Its [single-board example](https://jlcpcb.com/help/article/different-design-in-your-pcb-files) uses a solid rectangle with silkscreen guides and no routed separation features. The [irregular profile](https://jlcpcb.com/help/article/pcb-dimensions) and internal cutout here increase the risk of panel classification. Get approval for both before relying on this estimate. The board fits the [470 × 500 mm Economic single-PCB limit](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). Selecting three designs in the calculator switched the order to a customer panel and raised fabrication to $103.08. A panel this wide exceeds the 250 × 250 mm limit, so adding two $8.18 assembly fees alone cannot establish eligibility.

If accepted as a single PCB, the $89.88 saving must cover tooling, cleanup, any price adjustments and the risk of damaging a populated set. JLCPCB [recommends cutting before assembly](https://jlcpcb.com/help/article/pcb-panelization). Check alignment, kerf and case fit on a spare bare copy first. Protect the microphone ports from debris and follow the [handling restrictions](README.md#factory-assembly). If JLCPCB requires panel processing or the cut is impractical, budget for separate fabrication and assembly.

## Parts and fee assumptions

- **One reflow side.** Moving the diodes and support circuitry to the top and hand-fitting the sockets avoids double-sided Standard assembly. Setup and stencils cost $8.18 + $1.53 for one Economic job. Two double-sided Standard jobs for the halves alone would cost 2 × ($51.12 + $16.42) for those items.
- **Basic parts.** 176 of 207 factory placements use 29 Basic codes. Another 31 use [20 Extended codes](extended.md). Pooling five shared codes reduces [feeder charges](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) from 25 to 20 loads at $3.07 each. For each code per job, buy the larger of the listing minimum and twice the placement count plus the listed loss. The estimate uses first-tier prices.
- **Diodes.** All 58 matrix diodes use [Basic C81598](https://jlcpcb.com/partdetail/C81598). At $0.0123 versus $0.0065 for [Extended C7420318](https://jlcpcb.com/partdetail/1N4148W/C7420318), buying 130 costs $0.75 extra at equal quantities but avoids one $3.07 load. The joined job saves **$2.32**.
- The [eFuse network](../hardware.md#protected-feed-and-programming) adds three placements but removes three Extended loads ($9.21). Keep 27 Ω R1/R2 on the right USB pair and share their part number with R60. Keep the left 0.1% divider to protect the [display supply margins](../hardware.md#left-logic-supply).
- The [RP2350 buck](../hardware.md#core-supply-and-boot) uses the marked [Abracon inductor](https://jlcpcb.com/partdetail/C42411119) and [Basic Samsung 4.7 µF capacitors](https://jlcpcb.com/partdetail/24469-CL05A475MP5NRNC/C23733). The joined job buys 26 capacitors for $0.16 including assembly loss. Choosing Basic saves $3.24 across two populated boards, including one $3.07 feeder.
- Keep the [RP2350 reference crystal](https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf#page=14). The Basic [12 MHz C9002](https://jlcpcb.com/partdetail/C9002) specifies 20 pF load and 80 Ω ESR. The selected circuit assumes 10 pF and 50 Ω. Changing crystals requires a new load network and startup testing.
- [C2688664](https://jlcpcb.com/partdetail/MP34DT05TR-A/C2688664) was Standard Only. [C48227730](https://jlcpcb.com/partdetail/MEMS-MSM261DGT003/C48227730) allows Economic and reduces the four microphones from $7.61 to $3.56. Use the revised footprint, gasket and [audio timing](../../firmware/audio/README.md).
- **Placement and inspection.** Count 1,446 numbered SMD lands across both copies at $0.0016 each, excluding USB shield stakes. Allow [X-ray inspection](https://jlcpcb.com/help/article/pcb-assembly-price) for left U1/U3/U6, right U1/U6/U7/U8/MIC1/MIC2 and pad U1. The model assumes tiers per job. Twenty devices at $0.82 cost $16.40. At $1.64 each they cost $32.80. Actual package selection and grouping depend on review.
- **Hand assembly.** Installing U2, J3, R17, D50/D51 and the service and click switches by hand avoids six Extended loads ($18.42) for the joined job. The [hand list](hand.csv) also keeps the display, headers, coils and sockets off the factory invoice. The [shopping list](loose-2026-12-17.csv) covers one keyboard including the LCD, 60 sockets for 59 positions and supplier minimums. It uses indexed LCSC price tiers from roughly one to three months earlier and [DigiKey cut tape for R17](https://www.digikey.com/en/products/detail/yageo/RC2512FK-7W20RL/17013342). Check [LCSC for the same 2 W R17](https://www.lcsc.com/product-detail/C2936637.html) to avoid a second shipping charge. J8 uses the [long-strip option](README.md#hand-assembly).

Component comparisons above use different baselines and are already reflected in the totals. Check for [keyboard milling surcharges](https://jlcpcb.com/help/article/in-what-cases-will-there-be-charged-extra) of $16.41 plus $49.25/m². The switch openings here are drilled holes. The square switch cutouts are in the printed plate. The estimate also excludes delivery, import charges, tax, assembly options, possible USB shield soldering, cutting, labor, case hardware, motor, keys and cables.

## Historical two-layer study

These totals apply the current parts list to the earlier bare board prices for tented vias and two layers. They do not price the current four-layer bundle. L, R and T denote left, right and touchpad. A plus sign combines designs in one job.

| Historical jobs | Combined blank in mm | Five bare per job, total | Including one hand kit |
| --- | --- | ---: | ---: |
| L, R, T | Separate | $45.90 | $248.28 |
| L+R, T | 320 × 188 | $40.70 | $206.96 |
| L+T, R | 198 × 181 | $45.50 | $238.13 |
| L, R+T | 241 × 181 | $45.50 | $236.02 |
| L+R+T | [306 × 196 nesting study](nesting.svg) | $35.40 | $189.80 |

The last three were hypothetical rectangular layouts. Joining the rear edges of the halves instead took 356 × 188 mm (669.28 cm²). The old $40.40 bare price plus the $57.46 large-board fee bring that alternative to $269.32 including the separate pad and hand kit.

## Recalculate

Run from the repository root. The first three commands work offline. The second substitutes a new fabrication total for five joined boards. The last two refresh and reuse public JLC part listings. Update fees and the loose basket separately if they change.

```sh
python3 keyboard/tools/cost.py
python3 keyboard/tools/cost.py --joined-bare 70.00
python3 keyboard/tools/cost.py --historical-2layer
python3 keyboard/tools/check.py --no-kicad --refresh-stock --sets 2
python3 keyboard/tools/cost.py --prices build/checks/stock.csv
```
