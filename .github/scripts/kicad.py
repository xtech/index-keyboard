"""Build INDEX boards or combine their standalone KiCad diff viewers."""

import argparse
from html import escape
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


BUILD = Path("build")
CONFIG = ".kibot.yaml"


def projects():
    """Use the same project list for exports and PR comparisons."""
    # The derived assembly board has no source schematic.
    boards = sorted(p for p in Path("keyboard").rglob("*.kicad_pcb")
                    if p != Path("keyboard/joined/joined.kicad_pcb"))
    missing = {"left", "right", "touchpad"} - {pcb.stem for pcb in boards}
    if missing:
        raise SystemExit(f"Missing boards: {', '.join(sorted(missing))}")
    for pcb in boards:
        if pcb.parent != Path("keyboard") / pcb.stem:
            raise SystemExit(f"Expected keyboard/<board>/<board>.kicad_pcb, found {pcb}")
        for suffix in (".kicad_pro", ".kicad_sch"):
            if not pcb.with_suffix(suffix).is_file():
                raise SystemExit(f"Missing {pcb.with_suffix(suffix)}")
    return [pcb.with_suffix("") for pcb in boards]


def check_files(directory, names):
    for name in names:
        path = directory / name
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f"Missing or empty output: {path}")


def build(project):
    board = project.name
    directory = BUILD / "kibot-outputs" / board
    # KiBoM's update_xml preflight writes next to the schematic.
    with tempfile.TemporaryDirectory() as temp:
        shutil.copytree("keyboard", Path(temp) / "keyboard")
        source = Path(temp) / project
        if board == "right":
            # Only the manufacturing copy carries the USB handling rail.
            subprocess.run([sys.executable, "keyboard/tools/rail.py",
                            source.with_suffix(".kicad_pcb")], check=True)
        args = ["kibot", "-c", CONFIG, "-d", directory,
                "-b", source.with_suffix(".kicad_pcb"), "-e", source.with_suffix(".kicad_sch")]
        # Run DRC separately so violations don't suppress the review outputs.
        drc = subprocess.run([*args, "-i", "-s", "update_xml"])
        subprocess.run([*args, "-s", "drc"], check=True)
    check_files(directory, [
        "index.html", f"{board}-drc.html", f"{board}-schematic.pdf",
        f"{board}_bom_jlc.csv", f"{board}_cpl_jlc.csv", f"{board}-JLCPCB.zip",
        f"{board}-ibom.html", f"{board}.step", f"{board}-3D_top.png",
        f"{board}-top.svg", f"{board}-top.png", f"{board}-bottom.svg", f"{board}-bottom.png",
    ])
    subprocess.run([sys.executable, "keyboard/tools/jlc.py", project.with_suffix(".kicad_pcb"),
                    directory], check=True)
    drc.check_returncode()


def render(project, renderer, base):
    board = project.name
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "output"
        env = dict(os.environ, GITHUB_OUTPUT=str(output), RUNNER_TEMP=temp)
        # Use KiCad's built-in BOM for a base that predates the KiBot project setup.
        if subprocess.check_output(["git", "ls-tree", base, "--", CONFIG]):
            env.update(BOM_CONFIG=CONFIG, BOM_FILE=f"{board}_bom_jlc.csv")
        subprocess.run(["bash", renderer / "run.sh", str(project), base], env=env, check=True)
        result = Path(output.read_text().strip().removeprefix("directory="))
        check_files(result / "diff", [
            f"pcb/{board}-diff_pcb.pdf", f"pcb_no_fills/{board}-diff_pcb.pdf",
            f"sch/{board}-diff_sch.pdf", "renders/top.svg", "renders/bottom.svg",
            "renders/top.png", "renders/bottom.png", "bom_base.csv", "bom_proposed.csv",
        ])
        check_files(result, ["pcb-diff.html"])
        dest = BUILD / "kibot-diffs" / board
        shutil.copytree(result / "diff", dest, dirs_exist_ok=True)
        shutil.copyfile(result / "pcb-diff.html", dest / "pcb-diff.html")


def combine(boards):
    # Keep each upstream viewer independent, including its zoom and selected layer.
    diffs = BUILD / "kibot-diffs"
    changes = []
    start, end = Path(__file__).with_name("boards.html").read_text().split("<!-- BOARDS -->")
    with (BUILD / "pcb-diff.html").open("w") as page:
        page.write(start)
        for index, project in enumerate(boards):
            board = project.name
            bom = (diffs / board / "bom_diff.txt").read_text()
            if bom:
                changes.append(f"{board}\n{bom}")
            viewer = (diffs / board / "pcb-diff.html").read_text()
            # Show the proposed board immediately when there are no changed layers.
            if not any((diffs / board / "pcb").glob("page-*.svg")):
                viewer = viewer.replace("</body>", '<script>document.getElementById("mode-renders").click()</script></body>')
            label = escape(board.title())
            checked = " checked" if index == 0 else ""
            page.write(f'<input type="radio" name="board" id="board-{index}"{checked}>'
                       f'<label for="board-{index}">{label}</label>'
                       f'<iframe sandbox="allow-scripts" title="{label} diff" srcdoc="{escape(viewer)}"></iframe>\n')
        page.write(end)
    # The PR comment action expects one file at the ZIP root, empty if unchanged.
    (diffs / "bom_diff.txt").write_text("\n".join(changes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build")
    diff = commands.add_parser("diff")
    diff.add_argument("renderer", type=Path)
    diff.add_argument("base")
    args = parser.parse_args()
    boards = projects()
    if args.command == "build":
        directory = BUILD / "kibot-outputs"
        directory.mkdir(parents=True, exist_ok=True)
        shutil.copyfile("docs/bom/hand.csv", directory / "hand.csv")
        (directory / "README.txt").write_text(
            "INDEX is unrouted. Do not send these files to fabrication.\n"
            "The joined folder combines all three PCBs into one four-layer assembly job.\n"
            "Read joined/README.txt and use the joined Gerber ZIP, BOM and CPL together.\n"
            "Open index.html in each source board folder to review a standalone board.\n"
            "If quoting separate jobs, use the unprefixed hand.csv. The standalone right\n"
            "board includes its handling rail and the standalone touchpad assembles on Bottom.\n"
            "3D views include only components with available models.\n"
        )
    failed = []
    for project in boards:
        print(f"::group::{args.command} {project.name}", flush=True)
        try:
            if args.command == "build":
                build(project)
            else:
                render(project, args.renderer, args.base)
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            print(f"::error::{project.name}: {error}", flush=True)
            failed.append(project.name)
        finally:
            print("::endgroup::", flush=True)
    if failed:
        raise SystemExit(f"Failed boards: {', '.join(failed)}")
    if args.command == "diff":
        combine(boards)
    else:
        subprocess.run([sys.executable, "keyboard/tools/plot_joined.py", directory,
                        "--bundle", BUILD / "JLCPCB.zip"], check=True)


if __name__ == "__main__":
    main()
