# INDEX joined assembly

**Placement review only. The three source boards still need routing.** Open [joined.kicad_pcb](joined.kicad_pcb) in KiCad 10. The [left](../left/left.kicad_pcb), [right](../right/right.kicad_pcb) and [touchpad](../touchpad/touchpad.kicad_pcb) projects remain the electrical sources.

[![KiCad top view with a vertical white cut guide. The touchpad fits above the rotated right board.](top.png)](top.png)

The **320 × 194.5 mm** four-layer board has one outside perimeter and one internal cutout. In the top view the right half sits on the left, rotated 90° clockwise. The touchpad flips over into the space above it. A 2 mm open gap separates the two. Both attach along the flat portions of the upright left half. A routed cutout preserves the 3 mm recess beside the wider Shift key. All **207 factory placements** now face up. The touch electrodes face down until the pad is separated and turned over.

Check the [buck inductors](../../docs/hardware.md#core-supply-and-boot) in the top assembly preview. The white dot must face +1V1. Match the silkscreen at the lower left of LL3 and the upper left of RL3.

## Cut location

- The four **0.30 mm white marks** on each face share one straight cut. Center a **1.00 mm saw kerf** at **174.5 mm from the leftmost extent in the top view**. In the KiCad sheet coordinates that is X = 224.5 mm. The marks span Y = 58–93, 100–135.5, 141–158 and 197.5–217 mm. Continue along the same axis through the gaps. There are no scores, tabs or perforations.
- The 2 mm copper keepout leaves 0.5 mm per finished edge on all four layers. The routed cutout narrows to 1.5 mm beside USB-C. This leaves 3.15 mm between the connector body and the milled edge during assembly. Secure the **1.5 × 18 mm offcut** alongside USB-C before cutting and remove it after separation. After separation the left measures 145 × 181 mm, right 188 × 174 mm and touchpad 54 × 50 mm.
- Check the actual kerf, alignment and case fit on a spare bare copy first. Measure from the edge because silkscreen can shift. A different kerf changes the final edges. The right USB-C shell sits only **0.65 mm** behind the finished edge. Check clearance for the entire tool and fixture.
- [JLCPCB recommends cutting before assembly](https://jlcpcb.com/help/article/pcb-panelization). If separating a populated board, support all three pieces independently and keep debris away from the microphone ports. Follow the [microphone handling restrictions](../../docs/bom/README.md#factory-assembly). Separate the boards before fitting hand parts.
- Turn the touchpad over so the copper electrodes face the dielectric cover and the controller faces the right PCB. Follow the [assembly guide](../../case/README.md).

## Assembly quote

Download and extract **JLCPCB.zip** from [CI](../../CONTRIBUTING.md#kicad-ci). Use the inner `joined-JLCPCB.zip` for the board and `joined_bom_jlc.csv` with `joined_cpl_jlc.csv` for top assembly. Use `joined-hand.csv` for separate purchasing. The L, R and T prefixes identify the source board. Check LU1, RU1, TU1, RJ1, both microphones, diode polarity and pin 1 in the assembly preview.

Select green FR-4, white silkscreen, **four layers**, 1.6 mm, 1 oz outer and 0.5 oz inner copper. The estimate assumes 0.30 mm via drills, plugged vias, LeadFree HASL and Economic PCBA on **Top only**. Quote five bare copies and two assembled.

**Declare all three circuits and confirm eligibility with JLCPCB.** The 320 mm width fits the [single-board size limit but exceeds the 250 mm panel limit](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). Ask JLCPCB to check the [irregular outline](https://jlcpcb.com/help/article/pcb-dimensions) and [internal cutout](https://jlcpcb.com/help/article/different-design-in-your-pcb-files) before relying on single-board pricing. The [cost comparison](../../docs/bom/cost.md) includes the separate-board fallback.

## Regeneration

Run `python3 keyboard/tools/joined.py` from the repository root to regenerate the KiCad snapshot. Rebuilding any source board also refreshes this file. Keep edits in the three source projects. The [CI exporter](../tools/plot_joined.py) generates a fresh copy from the sources, applies the checked KiBot placements, merges by JLC part number and strips hand-part stencil apertures on a temporary plotting copy. It rejects unsupported geometry and stops if a source outline differs from the dimensions in the generators. After an intentional outline change, also check the joins, kerf, USB clearance and case fit.
