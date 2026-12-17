# INDEX · 59-key split keyboard

INDEX is a wired split keyboard with hot-swap MX switches, a color display, a thumb trackpad and a haptic dial. A dedicated push-to-talk key controls two microphones in hardware.

**Design status — unrouted prototype.** The three PCBs have schematics, outlines and component placements. Do not send them to fabrication. There is no integrated keyboard firmware yet. The case and electronics still need physical testing.

[![INDEX split keyboard with a display and magnetic flag on the left, dial and trackpad on the right](case/assembly/overview.png)](case/assembly/README.md)

[Top view](case/assembly/top.png) · [Thumb controls](case/assembly/pointer.png) · [Display close-up](case/assembly/instruments.png) · [Assembly cutaways](case/assembly/README.md#inspect-the-mechanism)

## Start here

Download and extract the repository ZIP or clone it. Keep the folders together so the CAD assemblies can find their parts.

| Try this | What you need | First step |
| --- | --- | --- |
| Play with the display | A browser | Open [preview/index.html](preview/index.html) **locally**, press **Play**, then try Space or Enter. [Pip controls and demo](preview/README.md) |
| Check your reach | A4 printer | Print [both templates](docs/fit-guide.pdf) at 100%. Measure the 50 mm scale, then try the thumb keys and buttons. |
| Try a full-size model | 3D printer | Print the [six-piece mockup](case/mockup/README.md). The controls are fixed. No electronics or fasteners needed. |
| Inspect the enclosure | SolidCraft | Open [INDEX.sc](case/assembly/INDEX.sc) and try the saved sections. The [case guide](case/README.md) links all 19 STL files. |
| Test the microphones in software | C11 compiler and Make | Run `make check-audio` from the repository root. The [bench example](firmware/audio/README.md) uses simulated signals for the host test. |

## Electronics

Each half has 29 matrix keys at 19.05 mm pitch. Both Space keys use 1.75u caps on single switches angled 12° in opposite directions. The left Shift is also 1.75u on a single switch. The 59th key sits immediately left of Y. It gates both microphone data lines independently of the scan matrix.

The right half has the only USB-C port. A keyed five-wire cable carries power and UART between the RP2350B controllers. The left controller drives a 3.2″, 320 × 240 display. Each side has a magnetic status flag.

Open the `.kicad_pro` files in KiCad 10 to load the project libraries. The PDFs and parts lists work without KiCad.

| Board | Project and placement | Schematic | Parts |
| --- | --- | --- | --- |
| Right · USB-C, audio, dial and clicks | [Project](keyboard/right/right.kicad_pro) · [PCB](keyboard/right/right.kicad_pcb) | [8 sheets](docs/schematics/right.pdf) | [CSV](docs/bom/right.csv) |
| Left · display and split link | [Project](keyboard/left/left.kicad_pro) · [PCB](keyboard/left/left.kicad_pcb) | [5 sheets](docs/schematics/left.pdf) | [CSV](docs/bom/left.csv) |
| Trackpad · single-finger sensor | [Project](keyboard/touchpad/touchpad.kicad_pro) · [PCB](keyboard/touchpad/touchpad.kicad_pcb) | [1 sheet](docs/schematics/touchpad.pdf) | [CSV](docs/bom/touchpad.csv) |

See the [hardware guide](docs/hardware.md) for the GPIO map, power limits, connector pinouts and bench checks. The [combined bill of materials](docs/bom/combined.csv) covers all three boards. The [sourcing guide](docs/bom/README.md) lists separate purchases and explains how to check live stock.

The [joined PCB](keyboard/joined/README.md) combines both halves and the flipped touchpad on a **320 × 194.5 mm four-layer board**. All 205 factory placements face up. White silkscreen marks on both faces guide one straight cut. [CI](CONTRIBUTING.md#kicad-ci) exports one JLCPCB review bundle. See the [one-keyboard cost comparison](docs/bom/cost.md) for JLCPCB Economic assembly and hand finishing.

## Run the offline checks

Run from the repository root with Make, Python 3.12, Node.js and a C11 compiler. No hardware, network, CAD tools or Python packages are needed for this check.

```sh
make check
```

This checks PCB placements and connections, parts lists, STL meshes, the audio simulation and the display preview. It writes the host test to `build/audio/`. For KiCad ERC and DRC, case fit, 3MF checks, or regeneration, see the [contributor guide](CONTRIBUTING.md).

## License

- **Hardware designs, print files, documentation, artwork, animations and music** use [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt).
- **Software, firmware and build tools** use [GNU GPLv3 only](LICENSES/GPL-3.0-only.txt).

See [LICENSE.md](LICENSE.md) for the scope of each license, attribution and third-party terms.
