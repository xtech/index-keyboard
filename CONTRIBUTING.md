# Working on INDEX

Run commands from the repository root in a POSIX shell. For a first look, the [preview, drawings and printable parts](README.md#start-here) work without rebuilding anything.

## Quick checks

`make check` runs all three targets below offline. You can run them separately with only the listed tools.

| Command | Tools | Coverage |
| --- | --- | --- |
| `make check-design` | Python 3.12, standard library | PCB outlines, placements, nets, parts lists, supplier parser and 19 STL meshes |
| `make check-preview` | Node.js | Browser simulation, input, audio and RGB565 frames |
| `make check-audio` | C11 compiler and math library | Microphone filtering, steering, push-to-talk release and fault handling |

To run the design checks directly, use `python3 keyboard/tools/test_bom.py` and `python3 keyboard/tools/check.py --no-kicad`. The optional [Linux player bridge](preview/README.md#follow-a-linux-music-player) uses PyGObject. Run `python3 preview/test_desktop.py` with that package installed. See the [firmware guide](firmware/audio/README.md) for the RP2350B cross-build.

## Hardware checks

Install KiCad 10 with its symbols and footprints. Verify the [CLI wrapper](keyboard/tools/kicad-cli) can find a native installation or Linux Flatpak. Create an isolated Python environment for the mechanical checks.

```sh
keyboard/tools/kicad-cli version
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
make check-hardware
```

You can also run each check separately.

| Command | Requires | Checks |
| --- | --- | --- |
| `python3 keyboard/tools/check.py` | KiCad 10 | Exports temporary BOMs, compares them with the committed CSVs and runs ERC, DRC and schematic parity checks. Reports go to `build/checks/`. |
| `python3 case/verify_fit.py` | NumPy | Compares PCB placements, key travel and hardware clearances against the STL surfaces. |
| `python3 case/mockup/check.py` | NumPy and Shapely | Checks all six 3MF files for closed meshes, color groups, layer support, insert clearance and the deck between the key and Space pockets. |

The board checker expects **unrouted** boards. It counts open connections separately from DRC violations. All three projects should report zero ERC findings, DRC violations and parity differences. [Power, thermal and mechanical measurements](docs/hardware.md) still require physical prototypes.

## KiCad CI

The [CI workflow](.github/workflows/kibot-commit-check.yaml) builds **left, right and touchpad** on branch pushes, pull requests and manual runs. Both jobs discover source boards under `keyboard/<board>/<board>.kicad_pcb` with matching project and root schematic files. The [joined layout](keyboard/joined/README.md) is a derived board. It has no separate schematic. After all three exports pass, CI regenerates the joined board directly from those source files. The saved joined PCB is a local review copy.

| Artifact | How to use it |
| --- | --- |
| `JLCPCB.zip` | Extract once for a single four-layer, top-side assembly job. Use `joined-JLCPCB.zip` for Gerbers and drills, `joined_bom_jlc.csv` for parts and `joined_cpl_jlc.csv` for placements. Keep `joined-hand.csv` for hand assembly. Read `README.txt` before quoting. |
| `kibot-outputs` | Open `joined/joined.kicad_pcb` for the combined layout or each source board's `index.html` for standalone exports. Each source folder includes separate JLCPCB files, individual plots, schematic PDF, interactive BOM, top and bottom views, 3D render and STEP model. |
| `kibot-drc` | Open the design rule report for each board. CI checks schematic parity and ignores open connections during placement. DRC errors fail the build after the export attempts. |
| `pcb-diff.html` | On a PR, download and open this file offline. Select a board, then compare PCB layers, schematics or BOMs. **2D renders** shows both sides even when nothing changed. |
| `kibot-diffs` | Extract the PR comparison PDFs, plots, per-board viewers and BOM changes. The PR comment links the viewer and both ZIPs. |

**Use these outputs for review only.** The boards are unrouted. Verify component centers, sides and rotations in the assembly preview before ordering. The 3D exports include only available models.

The JLCPCB BOM, CPL and paste layers cover only reflow parts. The [purchasing BOM](docs/bom/README.md) includes every installed component. Codes in [stock.HAND](keyboard/tools/stock.py) get the hidden field `Assembly=Hand` and appear in [hand.csv](docs/bom/hand.csv). Run `python3 keyboard/tools/cost.py` for the [one-off estimate](docs/bom/cost.md).

The separate right job adds the [USB handling rail](keyboard/tools/rail.py) to a temporary copy of the right board. The actual case outline stays in KiCad. KiBot applies [package rotations](.kibot/jlcpcb_rotation_filter.yaml), then [checks the exports](keyboard/tools/jlc.py) against the original board. Checks include assembly side, stencil openings, archive layers and matching BOM/CPL references. Use the build script for the complete package.

Run `python3 keyboard/tools/plot_joined.py build/kibot-outputs` to repeat just the joined export after KiBot. It writes `build/JLCPCB.zip` after checking the regenerated layout, four copper layers, single top stencil, BOM/CPL agreement and all four guide segments on each face. The joined job omits the handling rail. L/R/T prefixes identify the source boards. KiBot already inverts the bottom-side touchpad angles. The merge preserves those angles while turning the pad over and rotates the right placements by −90°.

With the KiCad 10 and KiBot environment from the workflow, run `python3 .github/scripts/kicad.py build` from the repository root. To compare committed changes locally on Linux with Docker, use the [renderer](https://github.com/xtech/kicad-diff-action) revision pinned in the workflow. Both revisions must contain the boards.

```sh
python3 .github/scripts/kicad.py diff ../kicad-diff-action origin/main
```

Find the build in `build/kibot-outputs/` and the viewer in `build/pcb-diff.html`.

## Where to edit

| Change | Source |
| --- | --- |
| Layout, mounts or shared dimensions | [geometry.py](keyboard/tools/geometry.py) supplies coordinates to both KiCad and SolidCraft generators. |
| Circuits and key matrix | [circuit.py](keyboard/tools/circuit.py), [matrix.py](keyboard/tools/matrix.py), [knob.py](keyboard/tools/knob.py) and [touchpad.py](keyboard/tools/touchpad.py) |
| Placements and footprints | [pcb_layout.py](keyboard/tools/pcb_layout.py), [touchpad.py](keyboard/tools/touchpad.py), [electrodes.py](keyboard/tools/electrodes.py) and [Keyboard.pretty](keyboard/Keyboard.pretty) |
| Joined assembly | [joined.py](keyboard/tools/joined.py) creates the placement copy with its own references, isolated nets and cut allowance. The analysis and diff jobs use the individual source projects. |
| Component selection | [parts.csv](keyboard/parts.csv) maps value and footprint to exact part numbers. See [sourcing](docs/bom/README.md). |
| Printed parts or assemblies | [Enclosure generators](case/README.md#rebuild), [assembly and renders](case/assembly/README.md#reproduce-the-images) and [static mockup](case/mockup/README.md#verification-and-rebuild) |
| Display or audio | [Browser app](preview/index.html) and [microphone example](firmware/audio/README.md) |

## Regeneration

**Save manual edits before regenerating.** The generators overwrite the corresponding design files. The PCB generator refuses to replace boards with routed copper. Keep shared geometry changes in sync across the boards, enclosure, mockup and paper templates.

For custom KiCad library locations set `KICAD10_SYMBOL_DIR` and `KICAD10_FOOTPRINT_DIR`. The paper template also needs Pycairo, Roboto and DejaVu Sans Mono. On systems with distro-provided Pycairo, run `fit.py` with the system Python outside the virtual environment.

```sh
python3 keyboard/tools/circuit.py
python3 keyboard/tools/pcb.py
python3 keyboard/tools/fit.py
python3 keyboard/tools/check.py --export
```

These commands rebuild sheets and generated libraries, board placements, the A4 guide, both cover templates, schematic PDFs and parts lists. The [live supplier check](docs/bom/README.md#check-stock) is optional. Rebuild the [mechanical parts](case/README.md#rebuild) separately when dimensions change.

## Sharing changes

Explain what changed and which checks you ran. Include updated current design files and exports when their inputs change. Keep scratch builds, supplier reports, slicer output and test images in `build/`. For fit reports include the part, printer settings and measured clearance. Distinguish bench measurements from simulation results.
